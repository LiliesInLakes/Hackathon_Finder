"""Hackathon scraper. Run:  pip install requests beautifulsoup4 && python scraper.py
Writes data.js (loaded by index.html). Ended hackathons are dropped here AND in the site.
Add Instagram/LinkedIn finds by hand in manual.json (see README note at bottom)."""
import json, re, os, datetime as dt
import requests
from bs4 import BeautifulSoup

H = {"User-Agent": "Mozilla/5.0 (hackathon-finder personal use)"}
NOW = dt.datetime.now()
TOPICS = {
    "AI/ML": r"\b(ai|ml|machine learning|genai|llm|deep learning|computer vision|nlp)\b",
    "Web3": r"blockchain|web3|crypto|ethereum|solana|defi",
    "Web/App": r"\b(web|app|mobile|frontend|full.?stack|saas)\b",
    "IoT/Hardware": r"\b(iot|hardware|robotics|embedded|drone|arduino)\b",
    "Cybersecurity": r"cyber|security|\bctf\b",
    "Fintech": r"fintech|finance|banking|payments",
    "Health": r"health|medical|biotech",
    "Climate": r"climate|sustainab|green|energy|agri",
    "Gaming": r"\bgam(e|ing)\b|unity|unreal",
    "Open Source": r"open.?source",
    "Data": r"\bdata\b|analytics|big data",
}
TRAVEL = r"travel (reimburse|grant|stipend|support|covered|free)|free travel|travel allowance|accommodation (provided|covered|free)|fully funded"


def tags(text):
    t = (text or "").lower()
    return [k for k, rx in TOPICS.items() if re.search(rx, t)] or ["General"]


def pdate(s):
    if not s:
        return None
    s = str(s).replace("Z", "")[:19]
    for f in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(s, f)
        except ValueError:
            pass


def money(text):
    """Largest number in a prize string, e.g. '$10,000' or 'INR 1,00,000' -> 100000."""
    nums = [int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", str(text or "")) if n.replace(",", "").isdigit()]
    return max(nums) if nums else 0


def item(src, title, url, start, end, mode, prize=0, text="", org="", deadline=None):
    return dict(source=src, title=(title or "").strip(), url=url, start=start and start.date().isoformat(),
                end=end and end.date().isoformat(), deadline=deadline and deadline.date().isoformat(),
                mode=mode, prize=prize, org=org, tags=tags(f"{title} {text}"),
                freeTravel=bool(re.search(TRAVEL, text or "", re.I)))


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
            reg = (o.get("regnRequirements") or {})
            dl = pdate(reg.get("end_regn_dt"))
            end = pdate(o.get("end_date")) or dl
            if (end or dl) and (end or dl) < NOW: continue          # drop finished
            prizes = " ".join(str(x) for x in (o.get("prizes") or []))
            blob = " ".join([o.get("title", ""), " ".join(f.get("name", "") for f in o.get("filters", []) if isinstance(f, dict))])
            mode = "Online" if "online" in str(o.get("region", "")).lower() else "Offline"
            out.append(item("Unstop", o.get("title"), o.get("public_url") and "https://unstop.com/" + o["public_url"].lstrip("/"),
                            pdate(o.get("start_date")), end, mode, money(prizes), blob + " " + prizes,
                            (o.get("organisation") or {}).get("name", ""), dl))
    return out


def devpost_dates(s):
    m = re.findall(r"([A-Z][a-z]{2}) (\d{1,2})(?:, (\d{4}))?", s or "")
    yr = re.search(r"(\d{4})", s or "")
    y = int(yr.group(1)) if yr else NOW.year
    try:
        d = [dt.datetime.strptime(f"{a} {b} {c or y}", "%b %d %Y") for a, b, c in m]
        if len(d) == 1:
            rng = re.search(r"([A-Z][a-z]{2}) (\d{1,2}) - (\d{1,2}),", s)
            if rng: d.append(dt.datetime.strptime(f"{rng.group(1)} {rng.group(3)} {y}", "%b %d %Y"))
        return d[0], d[-1]
    except Exception:
        return None, None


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
            mode = "Online" if "online" in loc.lower() else "Offline"
            themes = " ".join(t.get("name", "") for t in o.get("themes", []))
            prize = money(re.sub(r"<[^>]+>", "", o.get("prize_amount", "")))
            out.append(item("Devpost", o.get("title"), o.get("url"), s, e, mode, prize, themes, o.get("organization_name", "")))
    return out


def mlh():
    out = []
    for yr in (NOW.year, NOW.year + 1):
        try:
            soup = BeautifulSoup(requests.get(f"https://mlh.io/seasons/{yr}/events", headers=H, timeout=20).text, "html.parser")
        except Exception as e:
            print("mlh", e); continue
        for ev in soup.select("div.event"):
            g = lambda sel: (ev.select_one(sel) or {}).get("content") if ev.select_one(sel) else None
            s, e = pdate(g("meta[itemprop=startDate]")), pdate(g("meta[itemprop=endDate]"))
            if e and e < NOW: continue
            note = (ev.select_one(".event-hybrid-notes") or ev).get_text(" ", strip=True)
            mode = "Online" if re.search(r"digital", note, re.I) else "Offline"
            a = ev.select_one("a.event-link")
            name = ev.select_one(".event-name")
            out.append(item("MLH", name and name.get_text(strip=True), a and a.get("href"), s, e, mode,
                            text=ev.get_text(" ", strip=True)))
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
        mode = "Online" if o.get("is_online") or "online" in str(o.get("location", "")).lower() else "Offline"
        out.append(item("Devfolio", o.get("name"), f"https://{o.get('slug')}.devfolio.co", pdate(o.get("starts_at")), e,
                        mode, text=f"{o.get('desc','')} {o.get('tagline','')}"))
    return out


def reskilll():
    out = []
    try:
        soup = BeautifulSoup(requests.get("https://reskilll.com/allhacks", headers=H, timeout=20).text, "html.parser")
        for a in soup.select("a[href*='/hack']"):
            t = a.get_text(" ", strip=True)
            if len(t) > 8:
                out.append(item("Reskilll", t[:90], requests.compat.urljoin("https://reskilll.com", a["href"]),
                                None, None, "Online", text=t))   # dates not exposed in markup; site treats undated as "check link"
    except Exception as e:
        print("reskilll", e)
    return out


def manual():
    """Instagram/LinkedIn finds you paste by hand: [{"title","url","start","end","mode","prize","tags":[]}]"""
    if not os.path.exists("manual.json"): return []
    return [dict(source="Manual", freeTravel=False, prize=0, org="", tags=["General"], deadline=None, **x)
            for x in json.load(open("manual.json", encoding="utf-8"))]


if __name__ == "__main__":
    allh, seen = [], set()
    for fn in (unstop, devpost, mlh, devfolio, reskilll, manual):
        rows = fn(); print(f"{fn.__name__}: {len(rows)}")
        for h in rows:
            k = (h["title"].lower(), h["end"])
            if h["title"] and k not in seen:
                seen.add(k); allh.append(h)
    open("data.js", "w", encoding="utf-8").write("window.HACKATHONS=" + json.dumps(allh, ensure_ascii=False) + ";window.UPDATED=" + json.dumps(NOW.isoformat()) + ";")
    print("saved", len(allh), "hackathons to data.js")
