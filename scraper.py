"""Hackathon scraper.  pip install requests beautifulsoup4 ; python scraper.py [--fast]
Writes data.js for index.html. --fast skips opening each hackathon page (faster, but fewer descriptions and weaker travel detection)."""
import json, re, os, sys, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import requests
from bs4 import BeautifulSoup

H = {"User-Agent": "Mozilla/5.0 (hackathon-finder personal use)"}
NOW = dt.datetime.now(); TODAY = NOW.date().isoformat()
TOPICS = {
    "AI/ML": r"\b(ai|ml|machine learning|genai|generative|llm|deep learning|computer vision|nlp)\b",
    "Web3": r"blockchain|web3|crypto|ethereum|solana|defi",
    "Web/App": r"\b(web|app|apps|mobile|frontend|full.?stack|saas)\b",
    "IoT/Hardware": r"\b(iot|hardware|robotics|embedded|drone|arduino)\b",
    "Cybersecurity": r"cyber|security|\bctf\b",
    "Fintech": r"fintech|finance|banking|payments",
    "Health": r"health|medical|biotech",
    "Climate": r"climate|sustainab|green|energy|agri",
    "Gaming": r"\bgam(e|es|ing)\b|unity|unreal",
    "Open Source": r"open.?source",
    "Data": r"\bdata\b|analytics|big data",
}
# travel/accommodation must be explicitly stated; "no travel ..." / "not ..." are ignored
TRAVEL = (r"(?<!no )(?<!not )(?<!without )(travel (reimburse\w*|grants?|stipends?|support|covered|allowance|free|and accommodation)"
          r"|free travel|free accommodation|accommodation (provided|covered|free)|fully funded)")
SYM = {"₹": "₹", "inr": "₹", "rs": "₹", "rupee": "₹", "$": "$", "usd": "$", "dollar": "$",
       "€": "€", "eur": "€", "euro": "€", "£": "£", "gbp": "£", "pound": "£"}


def sym_of(x):
    s = str(x or "").lower()
    return next((v for k, v in SYM.items() if k in s), "")


def prize_of(raw, default):
    s = re.sub(r"<[^>]+>", "", str(raw or ""))
    m = re.search(r"(₹|\$|€|£|\b(?:INR|USD|EUR|GBP|Rs)\b|rupee|dollar|euro|pound)", s, re.I)
    nums = [int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", s) if n.replace(",", "").isdigit()]
    return (max(nums) if nums else 0), (sym_of(m.group(1)) if m else default)


def clean(s, n=240):
    s = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(s or ""))).strip()
    return s[:n].rsplit(" ", 1)[0] + "…" if len(s) > n else s


def tags(text):
    t = (text or "").lower()
    return [k for k, rx in TOPICS.items() if re.search(rx, t)] or ["General"]


def pdate(s):
    if not s: return None
    s = str(s).replace("Z", "")[:19]
    for f in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try: return dt.datetime.strptime(s, f)
        except ValueError: pass


iso = lambda d: d.date().isoformat() if d else None


def item(src, title, url, start, end, mode, prize=0, cur="", topics="", org="", deadline=None, region="", desc=""):
    return dict(source=src, title=(title or "").strip(), url=url, start=iso(start), end=iso(end), deadline=iso(deadline),
                mode=mode, prize=prize, cur=cur, org=org, region=(region or "").strip(", "), desc=clean(desc),
                _topics=topics or "", _text=f"{title} {desc} {topics}")


def ended(h):
    """End date if known, else registration deadline; with neither, a start date in the past counts as finished."""
    e = h["end"] or h["deadline"]
    return e < TODAY if e else bool(h["start"] and h["start"] < TODAY)


def unstop():
    out = []
    for p in range(1, 8):
        try:
            r = requests.get("https://unstop.com/api/public/opportunity/search-result",
                             params={"opportunity": "hackathons", "page": p, "per_page": 18, "oppstatus": "open"},
                             headers=H, timeout=20).json()
            rows = r.get("data", {}).get("data", [])
        except Exception as e:
            print("unstop", e); break
        if not rows: break
        for o in rows:
            dl = pdate((o.get("regnRequirements") or {}).get("end_regn_dt"))
            s = e = None   # Unstop's list API only carries REGISTRATION dates; event dates are read from the page in enrich()
            if dl and dl < NOW: continue
            tot, cur = 0, ""
            for pz in o.get("prizes") or []:
                if isinstance(pz, dict):
                    try: tot += int(float(pz.get("cash") or pz.get("amount") or 0))
                    except (TypeError, ValueError): pass
                    cur = cur or sym_of(pz.get("currency"))
            a = o.get("address_with_country_logo") or {}
            region = ", ".join(str(a[k]) for k in ("city", "state", "country") if a.get(k)) if isinstance(a, dict) else ""
            topics = " ".join(f.get("name", "") for f in o.get("filters", []) if isinstance(f, dict))
            mode = "Online" if "online" in str(o.get("region", "")).lower() else "Offline"
            url = o.get("public_url"); url = url and "https://unstop.com/" + url.lstrip("/")
            out.append(item("Unstop", o.get("title"), url, s, e, mode, tot, cur or "₹", topics,
                            (o.get("organisation") or {}).get("name", ""), dl, region,
                            o.get("short_description") or o.get("details") or o.get("description") or ""))
    return out


def devpost_dates(s):
    """Returns (start, end). A lone date is treated as the END only; start stays unknown."""
    s = s or ""
    m = re.search(r"(\d{4})", s); y = m.group(1) if m else str(NOW.year)
    ds = []
    for part in re.split(r"\s+-\s+", s):
        mm = re.search(r"([A-Z][a-z]{2})\w* (\d{1,2})(?:, (\d{4}))?", part)
        if mm: ds.append([mm.group(1), mm.group(2), mm.group(3) or y])
        else:
            dd = re.search(r"(\d{1,2})", part)
            if dd and ds: ds.append([ds[0][0], dd.group(1), ds[0][2]])     # "Nov 01 - 30, 2026"
    try: c = [dt.datetime.strptime(" ".join(d), "%b %d %Y") for d in ds]
    except ValueError: return None, None
    return (c[0], c[1]) if len(c) > 1 else (None, c[0] if c else None)


def devpost():
    out = []
    for p in range(1, 8):
        try:
            r = requests.get("https://devpost.com/api/hackathons",
                             params={"status[]": ["upcoming", "open"], "page": p}, headers=H, timeout=20).json()
        except Exception as e:
            print("devpost", e); break
        rows = r.get("hackathons", [])
        if not rows: break
        for o in rows:
            s, e = devpost_dates(o.get("submission_period_dates"))
            if e and e < NOW: continue
            loc = (o.get("displayed_location") or {}).get("location", "")
            online = "online" in loc.lower()
            prize, cur = prize_of(o.get("prize_amount"), "$")
            out.append(item("Devpost", o.get("title"), o.get("url"), s, e, "Online" if online else "Offline", prize, cur,
                            " ".join(t.get("name", "") for t in o.get("themes", [])), o.get("organization_name", ""),
                            region="" if online else loc, desc=o.get("tagline", "")))
    return out


def mlh():
    out = []
    meta = lambda ev, p: (ev.select_one(f"meta[itemprop={p}]") or {}).get("content")
    for yr in (NOW.year, NOW.year + 1):
        try:
            soup = BeautifulSoup(requests.get(f"https://mlh.io/seasons/{yr}/events", headers=H, timeout=20).text, "html.parser")
        except Exception as e:
            print("mlh", e); continue
        for ev in soup.select("div.event"):
            s, e = pdate(meta(ev, "startDate")), pdate(meta(ev, "endDate"))
            if e and e < NOW: continue
            note = (ev.select_one(".event-hybrid-notes") or ev).get_text(" ", strip=True)
            online = bool(re.search(r"digital", note, re.I))
            city, state = ev.select_one("span[itemprop=city]"), ev.select_one("span[itemprop=state]")
            region = ", ".join(x.get_text(strip=True) for x in (city, state) if x)
            a, name = ev.select_one("a.event-link"), ev.select_one(".event-name")
            out.append(item("MLH", name and name.get_text(strip=True), a and a.get("href"), s, e,
                            "Online" if online else "Offline", region="" if online else region))
    return out


def devfolio():
    try:
        r = requests.post("https://api.devfolio.co/api/search/hackathons", headers=H, timeout=20,
                          json={"type": "application_open", "from": 0, "size": 50}).json()
        rows = [h["_source"] for h in r.get("hits", {}).get("hits", [])]
    except Exception as e:
        print("devfolio", e); return []
    out = []
    for o in rows:
        e = pdate(o.get("ends_at"))
        if e and e < NOW: continue
        online = bool(o.get("is_online")) or "online" in str(o.get("location", "")).lower()
        region = o.get("location") or ", ".join(str(o[k]) for k in ("city", "country") if o.get(k))
        out.append(item("Devfolio", o.get("name"), f"https://{o.get('slug')}.devfolio.co", pdate(o.get("starts_at")), e,
                        "Online" if online else "Offline", region="" if online else region,
                        desc=o.get("tagline") or o.get("desc") or ""))
    return out


def reskilll():
    out = []
    try:
        soup = BeautifulSoup(requests.get("https://reskilll.com/allhacks", headers=H, timeout=20).text, "html.parser")
        for a in soup.select("a[href*='/hack']"):
            t = a.get_text(" ", strip=True)
            if len(t) > 8:
                out.append(item("Reskilll", t[:90], requests.compat.urljoin("https://reskilll.com", a["href"]),
                                None, None, "Online", topics=t))
    except Exception as e:
        print("reskilll", e)
    return out


def manual():
    """Instagram/LinkedIn finds, by hand in manual.json: [{"title","url","start","end","mode","region","prize","cur","desc","tags":[]}]"""
    if not os.path.exists("manual.json"): return []
    base = dict(source="Manual", prize=0, cur="", org="", region="", desc="", deadline=None, start=None, end=None, _topics="")
    return [dict(base, _text=f"{x.get('title','')} {x.get('desc','')}", **x) for x in json.load(open("manual.json", encoding="utf-8"))]


DATE = (r"(?:\d{1,2}(?:st|nd|rd|th)?[\s,]+(?:of\s+)?[A-Za-z]{3,9}\.?,?\s+\d{4}"
        r"|[A-Za-z]{3,9}\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})")


def tdate(x):
    x = re.sub(r"(?<=\d)(st|nd|rd|th)", "", str(x).replace(",", " ").replace(".", " "))
    x = re.sub(r"\s+", " ", re.sub(r"\bof\b", "", x)).strip()
    for f in ("%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y"):
        try: return dt.datetime.strptime(x, f)
        except ValueError: pass


def page_dates(html, text):
    """Event start/end from a hackathon's own page: JSON-LD first, then 'Start Date: 18th April 2026' style text."""
    ms, me = re.search(r'"startDate"\s*:\s*"([^"]+)"', html), re.search(r'"endDate"\s*:\s*"([^"]+)"', html)
    s, e = pdate(ms and ms.group(1)), pdate(me and me.group(1))
    if not s:
        m = re.search(r"(?:start(?:s|ing)? date|(?:hackathon|event) (?:begins|starts)|begins? on|starts? on)\W{0,15}(" + DATE + ")", text, re.I)
        s = tdate(m.group(1)) if m else None
    if not e:
        m = re.search(r"(?:end(?:s|ing)? date|(?:hackathon|event) ends|ends? on)\W{0,15}(" + DATE + ")", text, re.I)
        e = tdate(m.group(1)) if m else None
    if not s:   # "Date: 11th-12th April 2025"
        m = re.search(r"dates?\W{0,6}(\d{1,2})(?:st|nd|rd|th)?\s*(?:-|–|to)\s*(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})", text, re.I)
        if m: s, e = tdate(f"{m[1]} {m[3]} {m[4]}"), tdate(f"{m[2]} {m[3]} {m[4]}")
    return s, e


def enrich(h):
    """Open the hackathon's own page: fill missing event dates, description, and scan text for travel/accommodation."""
    if not h["url"] or h["source"] == "Manual": return h
    url = h["url"].rstrip("/") + ("/amp" if h["source"] == "Unstop" else "")    # Unstop's /amp page is plain server-rendered HTML
    try:
        html = requests.get(url, headers=H, timeout=15).text
        soup = BeautifulSoup(html, "html.parser"); text = soup.get_text(" ", strip=True)
        ps, pe = page_dates(html, text)
        if not h["start"] and ps: h["start"] = iso(ps)
        if not h["end"] and pe: h["end"] = iso(pe)
        if h["start"] and h["end"] and h["end"] < h["start"]: h["start"], h["end"] = h["end"], h["start"]
        if not h["desc"]:
            m = soup.find("meta", attrs={"property": "og:description"}) or soup.find("meta", attrs={"name": "description"})
            if m and m.get("content"): h["desc"] = clean(m["content"])
        h["_text"] += " " + text[:8000]
    except Exception:
        pass
    return h


def finalize(h):
    full = h.pop("_text"); topics = h.pop("_topics")
    h.setdefault("tags", None)
    h["tags"] = h["tags"] or tags(f"{h['title']} {h['desc']} {topics}")      # topics come from title + description
    h["freeTravel"] = bool(re.search(TRAVEL, full, re.I))                      # not mentioned => False (no travel)
    if h["prize"] and not h["cur"]: h["cur"] = "$"
    if not h["desc"]:
        h["desc"] = (f"{h['mode']} hackathon" + (f" in {h['region']}" if h["region"] else "") +
                     (f" by {h['org']}" if h["org"] else "") +
                     (f" on {', '.join(h['tags'])}" if h["tags"] != ["General"] else "") + ".")
    return h


if __name__ == "__main__":
    allh, seen = [], set()
    for fn in (unstop, devpost, mlh, devfolio, reskilll, manual):
        rows = fn(); print(f"{fn.__name__}: {len(rows)}")
        for h in rows:
            k = (h["title"].lower(), h["end"])
            if h["title"] and k not in seen and not ended(h):
                seen.add(k); allh.append(h)
    if "--fast" not in sys.argv:
        print("opening each hackathon page for descriptions (use --fast to skip)...")
        with ThreadPoolExecutor(8) as ex: allh = list(ex.map(enrich, allh))
    allh = [finalize(h) for h in allh if not ended(h)]      # dates learned from pages can reveal finished events
    for src in sorted({h["source"] for h in allh}):
        r = [h for h in allh if h["source"] == src]
        print(f"  {src}: {len(r)} kept | with start date: {sum(bool(h['start']) for h in r)} | with end date: {sum(bool(h['end']) for h in r)} | with deadline: {sum(bool(h['deadline']) for h in r)}")
    open("data.js", "w", encoding="utf-8").write("window.HACKATHONS=" + json.dumps(allh, ensure_ascii=False) +
                                                 ";window.UPDATED=" + json.dumps(NOW.isoformat()) + ";")
    print("saved", len(allh), "hackathons to data.js")
