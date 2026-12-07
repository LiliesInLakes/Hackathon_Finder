"""Hackathon + conference scraper.  pip install requests beautifulsoup4 pyyaml
CLI: python scraper.py [--fast]   |  Also imported by server.py (run()).  Writes data.js for index.html."""
import json, re, os, sys, html, hashlib, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import requests
from bs4 import BeautifulSoup

H = {"User-Agent": "Mozilla/5.0 (hackathon-finder personal use)"}
NOW = dt.datetime.now(); TODAY = NOW.date().isoformat()
STATUS = {"running": False, "log": [], "updated": None}
def log(*a):
    m = " ".join(str(x) for x in a); print(m); STATUS["log"].append(m); STATUS["log"] = STATUS["log"][-60:]

TOPICS = {
    "AI/ML": r"\b(ai|a\.i|ml|machine learning|genai|gen ai|generative|llms?|gpt|deep learning|neural|computer vision|nlp|agents?|agentic|prompt|rag|data ?science|chatbot)\b",
    "Web3": r"blockchain|web3|crypto|ethereum|solana|defi|nft|smart contract",
    "Web/App": r"\b(web|app|apps|mobile|android|ios|frontend|backend|full.?stack|saas|software|api|devops|cloud)\b",
    "IoT/Hardware": r"\b(iot|hardware|robotics?|embedded|drones?|arduino|raspberry|vlsi|fpga)\b",
    "Cybersecurity": r"cyber|security|\bctf\b|hacking|pentest|infosec",
    "Fintech": r"fintech|finance|banking|payments|trading|upi",
    "Health": r"health|medical|biotech|medtech|pharma",
    "Climate": r"climate|sustainab|green|energy|agri|environment",
    "Gaming": r"\bgam(e|es|ing)\b|unity|unreal|esports",
    "Open Source": r"open.?source|\bfoss\b",
    "Data": r"\bdata\b|analytics|big data|visuali[sz]ation|database",
    "Software Eng": r"software engineering|programming|coding|competitive programming|algorithm|dsa",
}
BIGCOS = ["Google", "Microsoft", "Amazon", "AWS", "Meta", "Facebook", "Flipkart", "Razorpay", "Zomato", "NVIDIA", "Hugging Face",
          "Samsung", "OpenAI", "Anthropic", "Apple", "Adobe", "Intel", "IBM", "Qualcomm", "Cisco", "Salesforce", "Uber", "Swiggy",
          "PhonePe", "Paytm", "Walmart", "Goldman Sachs", "Atlassian", "Databricks", "Cohere", "Mistral", "Stability AI", "Cloudflare", "GitHub"]
BIGRX = re.compile(r"\b(" + "|".join(re.escape(c) for c in BIGCOS) + r")\b", re.I)
# explicit travel/accommodation only; "no travel ..." / "not ..." ignored
TRAVEL = (r"(?<!no )(?<!not )(?<!without )(travel (reimburse\w*|grants?|stipends?|support|covered|allowance|free|and accommodation)"
          r"|free travel|free accommodation|accommodation (provided|covered|free)|fully funded)")
SYM = {"₹": "₹", "inr": "₹", "rs": "₹", "rupee": "₹", "$": "$", "usd": "$", "dollar": "$", "€": "€", "eur": "€", "euro": "€", "£": "£", "gbp": "£", "pound": "£"}

STATES = ["Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand",
          "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan",
          "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal", "Delhi", "Jammu and Kashmir", "Ladakh",
          "Chandigarh", "Puducherry", "Andaman and Nicobar Islands", "Lakshadweep", "Dadra and Nagar Haveli and Daman and Diu"]
CITY = {"bangalore": "Karnataka", "bengaluru": "Karnataka", "mysore": "Karnataka", "mysuru": "Karnataka", "mangalore": "Karnataka", "hubli": "Karnataka", "dharwad": "Karnataka",
        "mumbai": "Maharashtra", "pune": "Maharashtra", "nagpur": "Maharashtra", "nashik": "Maharashtra", "thane": "Maharashtra", "powai": "Maharashtra", "navi mumbai": "Maharashtra",
        "chennai": "Tamil Nadu", "coimbatore": "Tamil Nadu", "madurai": "Tamil Nadu", "vellore": "Tamil Nadu", "trichy": "Tamil Nadu", "tiruchirappalli": "Tamil Nadu", "kattankulathur": "Tamil Nadu",
        "hyderabad": "Telangana", "warangal": "Telangana", "secunderabad": "Telangana", "new delhi": "Delhi", "noida": "Uttar Pradesh", "greater noida": "Uttar Pradesh", "ghaziabad": "Uttar Pradesh",
        "lucknow": "Uttar Pradesh", "kanpur": "Uttar Pradesh", "varanasi": "Uttar Pradesh", "allahabad": "Uttar Pradesh", "prayagraj": "Uttar Pradesh", "agra": "Uttar Pradesh", "gurgaon": "Haryana", "gurugram": "Haryana",
        "faridabad": "Haryana", "kurukshetra": "Haryana", "sonipat": "Haryana", "kolkata": "West Bengal", "kharagpur": "West Bengal", "durgapur": "West Bengal", "jaipur": "Rajasthan", "jodhpur": "Rajasthan", "kota": "Rajasthan",
        "pilani": "Rajasthan", "udaipur": "Rajasthan", "ahmedabad": "Gujarat", "gandhinagar": "Gujarat", "surat": "Gujarat", "vadodara": "Gujarat", "rajkot": "Gujarat", "bhopal": "Madhya Pradesh", "indore": "Madhya Pradesh",
        "gwalior": "Madhya Pradesh", "jabalpur": "Madhya Pradesh", "bhubaneswar": "Odisha", "rourkela": "Odisha", "cuttack": "Odisha", "patna": "Bihar", "ranchi": "Jharkhand", "dhanbad": "Jharkhand", "jamshedpur": "Jharkhand",
        "guwahati": "Assam", "kochi": "Kerala", "cochin": "Kerala", "thiruvananthapuram": "Kerala", "trivandrum": "Kerala", "calicut": "Kerala", "kozhikode": "Kerala", "palakkad": "Kerala", "visakhapatnam": "Andhra Pradesh",
        "vijayawada": "Andhra Pradesh", "guntur": "Andhra Pradesh", "tirupati": "Andhra Pradesh", "amravati": "Andhra Pradesh", "dehradun": "Uttarakhand", "roorkee": "Uttarakhand", "haridwar": "Uttarakhand",
        "mohali": "Punjab", "ludhiana": "Punjab", "amritsar": "Punjab", "patiala": "Punjab", "jalandhar": "Punjab", "ropar": "Punjab", "rupnagar": "Punjab", "mandi": "Himachal Pradesh", "shimla": "Himachal Pradesh",
        "raipur": "Chhattisgarh", "bhilai": "Chhattisgarh", "panaji": "Goa", "jammu": "Jammu and Kashmir", "srinagar": "Jammu and Kashmir", "silchar": "Assam", "shillong": "Meghalaya", "imphal": "Manipur", "agartala": "Tripura"}
COLLEGE = re.compile(r"institute|college|universit|school|academy|\b(iit|nit|iiit|vit|bits)\b|campus|engineering|polytechnic", re.I)
IITS = ["Bombay", "Delhi", "Madras", "Kanpur", "Kharagpur", "Roorkee", "Guwahati", "Hyderabad", "BHU", "Varanasi", "Indore", "Ropar", "Bhubaneswar", "Gandhinagar",
        "Jodhpur", "Patna", "Mandi", "Tirupati", "Palakkad", "Dharwad", "Bhilai", "Goa", "Jammu", "Dhanbad", "ISM"]
IITRX = re.compile(r"\bIIT\b|Indian Institute of Technology", re.I)


def unesc(s):
    s = str(s or "")
    for _ in range(2): s = html.unescape(s)          # &amp;ndash; style double encoding
    return s.replace("\xa0", " ")


def sym_of(x):
    s = str(x or "").lower()
    return next((v for k, v in SYM.items() if k in s), "")


def prize_of(raw, default):
    s = re.sub(r"<[^>]+>", "", unesc(raw))
    m = re.search(r"(₹|\$|€|£|\b(?:INR|USD|EUR|GBP|Rs)\b|rupee|dollar|euro|pound)", s, re.I)
    nums = [int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", s) if n.replace(",", "").isdigit()]
    return (max(nums) if nums else 0), (sym_of(m.group(1)) if m else default)


def text_of(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", unesc(s))).strip()


def cut(s, n):
    """Cut at a sentence end if possible, else a word; never mid-word."""
    if len(s) <= n: return s
    c = s[:n]; i = max(c.rfind(". "), c.rfind("! "), c.rfind("? "))
    return c[:i + 1] if i > n * .5 else c.rsplit(" ", 1)[0] + "…"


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
tm = lambda d: d.strftime("%H:%M") if d and (d.hour or d.minute) else None


def norm_region(parts, extra=""):
    """India -> state/UT only (college names replaced by the college's place). Elsewhere -> 'City, Country'."""
    parts = [text_of(p) for p in parts if p and not isinstance(p, (dict, list))]
    blob = " , ".join(parts + [text_of(extra)])
    low = blob.lower()
    st = next((s for s in STATES if re.search(r"\b" + s.lower() + r"\b", low)), None)
    if not st:
        st = next((CITY[c] for c in sorted(CITY, key=len, reverse=True) if re.search(r"\b" + c + r"\b", low)), None)
    if st: return st
    if re.search(r"\bindia\b", low): return "India"
    clean_parts = [p for p in parts if not COLLEGE.search(p)] or parts
    clean_parts = [re.sub(r"\b[A-Z]{2}\b$", "USA", p) if len(p) <= 3 else p for p in clean_parts]
    return ", ".join(dict.fromkeys(clean_parts[:2] if len(clean_parts) > 2 else clean_parts)).strip(", ")


def iit_of(*texts):
    t = " ".join(str(x or "") for x in texts)
    if not IITRX.search(t): return ""
    for p in IITS:
        if re.search(r"(IIT|Indian Institute of Technology)\W{0,6}(\(IIT\)\W{0,6})?" + p + r"\b", t, re.I): return "IIT " + p
    return "IIT"


def item(src, title, url, start, end, mode, prize=0, cur="", topics="", org="", deadline=None, region="", desc="", kind="hackathon", ticket=""):
    title = text_of(title); org = text_of(org); full = text_of(desc)
    return dict(source=src, kind=kind, title=title, url=url, start=iso(start), end=iso(end), startTime=tm(start), endTime=tm(end),
                deadline=iso(deadline), mode=mode, prize=prize, cur=cur, org=org, region=region, desc=cut(full, 1500),
                iit=iit_of(org, title, url), ticket=ticket, company=(BIGRX.search(f"{org} {title} {url}") or [""])[0].strip() if BIGRX.search(f"{org} {title} {url}") else "",
                _topics=topics or "", _text=f"{title} {full} {topics}")


def ended(h):
    e = h["end"] or h["deadline"] or h["start"]
    return e < TODAY if e else False


# ---------------- sources ----------------
def unstop():
    out = []
    for p in range(1, 10):
        try:
            r = requests.get("https://unstop.com/api/public/opportunity/search-result",
                             params={"opportunity": "hackathons", "page": p, "per_page": 18, "oppstatus": "open"}, headers=H, timeout=20).json()
            rows = r.get("data", {}).get("data", [])
        except Exception as e:
            log("unstop", e); break
        if not rows: break
        for o in rows:
            dl = pdate((o.get("regnRequirements") or {}).get("end_regn_dt"))
            if "--debug" in sys.argv and p == 1 and not out:
                os.makedirs("debug", exist_ok=True); json.dump(o, open("debug/unstop_list_item.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=str)
            if dl and dl < NOW: continue
            tot, cur = 0, ""
            for pz in o.get("prizes") or []:
                if isinstance(pz, dict):
                    try: tot += int(float(pz.get("cash") or pz.get("amount") or 0))
                    except (TypeError, ValueError): pass
                    cur = cur or sym_of(pz.get("currency"))
            a = o.get("address_with_country_logo") or {}
            c = a.get("country") if isinstance(a, dict) else None
            c = c.get("name") if isinstance(c, dict) else c           # BUG FIX: country is a dict -> was printed raw
            org = (o.get("organisation") or {}).get("name", "")
            region = norm_region([a.get("city"), a.get("state"), c] if isinstance(a, dict) else [], org)
            topics = " ".join(f.get("name", "") for f in o.get("filters", []) if isinstance(f, dict))
            mode = "Online" if "online" in str(o.get("region", "")).lower() else "Offline"
            url = o.get("public_url"); url = url and "https://unstop.com/" + url.lstrip("/")
            out.append(item("Unstop", o.get("title"), url, None, None, mode, tot, cur or "₹", topics, org, dl,
                            "" if mode == "Online" else region, o.get("short_description") or o.get("details") or o.get("description") or ""))
    return out


def devpost_dates(s):
    s = s or ""
    m = re.search(r"(\d{4})", s); y = m.group(1) if m else str(NOW.year)
    ds = []
    for part in re.split(r"\s+-\s+", s):
        mm = re.search(r"([A-Z][a-z]{2})\w* (\d{1,2})(?:, (\d{4}))?", part)
        if mm: ds.append([mm.group(1), mm.group(2), mm.group(3) or y])
        else:
            dd = re.search(r"(\d{1,2})", part)
            if dd and ds: ds.append([ds[0][0], dd.group(1), ds[0][2]])
    try: c = [dt.datetime.strptime(" ".join(d), "%b %d %Y") for d in ds]
    except ValueError: return None, None
    return (c[0], c[1]) if len(c) > 1 else (None, c[0] if c else None)


def devpost(search=None, pages=12):
    out = []
    for p in range(1, pages + 1):
        try:
            params = {"status[]": ["upcoming", "open"], "page": p}
            if search: params["search"] = search
            r = requests.get("https://devpost.com/api/hackathons", params=params, headers=H, timeout=20).json()
        except Exception as e:
            log("devpost", search or "", e); break
        rows = r.get("hackathons", [])
        if not rows: break
        for o in rows:
            s, e = devpost_dates(o.get("submission_period_dates"))
            if e and e < NOW: continue
            loc = (o.get("displayed_location") or {}).get("location", "")
            online = "online" in loc.lower()
            prize, cur = prize_of(o.get("prize_amount"), "$")
            parts = [x.strip() for x in loc.split(",")]
            out.append(item("Devpost", o.get("title"), o.get("url"), s, e, "Online" if online else "Offline", prize, cur,
                            " ".join(t.get("name", "") for t in o.get("themes", [])), o.get("organization_name", ""),
                            region="" if online else norm_region(parts), desc=o.get("tagline", "")))
        if search: break
    return out


def devpost_companies():
    out = []
    for c in ("Google", "Microsoft", "Amazon", "Meta", "NVIDIA", "Hugging Face", "Samsung", "OpenAI", "Anthropic", "IBM", "Intel", "Flipkart"):
        out += devpost(search=c, pages=1)
    return out


def mlh():
    out = []
    meta = lambda ev, p: (ev.select_one(f"meta[itemprop={p}]") or {}).get("content")
    for yr in (NOW.year, NOW.year + 1):
        try:
            res = requests.get(f"https://mlh.io/seasons/{yr}/events", headers=H, timeout=20)
            soup = BeautifulSoup(res.text, "html.parser")
        except Exception as e:
            log("mlh", e); continue
        evs = soup.select("div.event, div.event-wrapper, a.event-wrapper, div[itemtype*='Event'], .event-upcoming .row > div")
        n0 = len(out)
        for ev in evs:
            s, e = pdate(meta(ev, "startDate")), pdate(meta(ev, "endDate"))
            a = ev if ev.name == "a" else ev.select_one("a.event-link, a.event-wrapper, a[href]")
            name = ev.select_one(".event-name, [itemprop=name], h3")
            if not name: continue
            note = ev.get_text(" ", strip=True)
            if not s or not e:
                date_el = ev.select_one(".event-date")
                if date_el:
                    ds, de = loose_dates(date_el.get_text(" ", strip=True))
                    s, e = s or ds, e or de
            if e and e < NOW: continue
            online = bool(re.search(r"digital|online|virtual", note, re.I))
            city, state = ev.select_one("span[itemprop=city]"), ev.select_one("span[itemprop=state]")
            parts = [x.get_text(strip=True) for x in (city, state) if x]
            if not parts:
                loc_el = ev.select_one(".event-location")
                if loc_el: parts = [x.strip() for x in loc_el.get_text(" ", strip=True).split(",") if x.strip()]
            out.append(item("MLH", name.get_text(strip=True), a and a.get("href"), s, e, "Online" if online else "Offline",
                            region="" if online else norm_region(parts), desc=note))
        if len(out) == n0:      # fallback: JSON-LD Event blocks
            for sc in soup.select("script[type='application/ld+json']"):
                try: d = json.loads(sc.string or "")
                except Exception: continue
                for o in (d if isinstance(d, list) else [d]):
                    if isinstance(o, dict) and o.get("@type") == "Event":
                        e = pdate(o.get("endDate"))
                        if e and e < NOW: continue
                        loc = o.get("location") or {}; addr = loc.get("address", {}) if isinstance(loc, dict) else {}
                        online = "online" in json.dumps(loc).lower() or "digital" in json.dumps(loc).lower()
                        out.append(item("MLH", o.get("name"), o.get("url"), pdate(o.get("startDate")), e, "Online" if online else "Offline",
                                        region="" if online or not isinstance(addr, dict) else norm_region([addr.get("addressLocality"), addr.get("addressRegion"), addr.get("addressCountry")])))
        log(f"mlh {yr}: {len(out) - n0} (HTTP {res.status_code}, {len(evs)} blocks found)")
    return out


def devfolio():
    out = []
    for frm in (0, 50, 100):
        try:
            r = requests.post("https://api.devfolio.co/api/search/hackathons", headers=H, timeout=20,
                              json={"type": "application_open", "from": frm, "size": 50}).json()
            rows = [h["_source"] for h in r.get("hits", {}).get("hits", [])]
        except Exception as e:
            log("devfolio", e); break
        if not rows: break
        for o in rows:
            e = pdate(o.get("ends_at"))
            if e and e < NOW: continue
            online = bool(o.get("is_online")) or "online" in str(o.get("location", "")).lower()
            region = norm_region([o.get("city"), o.get("state"), o.get("country")], o.get("location") or "")
            out.append(item("Devfolio", o.get("name"), f"https://{o.get('slug')}.devfolio.co", pdate(o.get("starts_at")), e,
                            "Online" if online else "Offline", region="" if online else region, desc=o.get("desc") or o.get("tagline") or ""))
    return out


def reskilll():
    out, seen = [], set()
    try:
        soup = BeautifulSoup(requests.get("https://reskilll.com/allhacks", headers=H, timeout=20).text, "html.parser")
        for a in soup.select("a[href*='/hack']"):
            href = requests.compat.urljoin("https://reskilll.com", a["href"]); t = a.get_text(" ", strip=True)
            if len(t) <= 8 or href in seen: continue
            seen.add(href); box = a
            for _ in range(3):                                   # climb to the card that holds the dates
                if box.parent and len(box.parent.get_text(" ", strip=True)) < 600: box = box.parent
            blob = box.get_text(" ", strip=True); hd = box.find(["h1", "h2", "h3", "h4"])
            s, e = loose_dates(blob)
            out.append(item("Reskilll", hd.get_text(" ", strip=True) if hd else t[:90], href, s, e,
                            "Offline" if re.search(r"offline|in[- ]person|venue", blob, re.I) else "Online", topics=blob))
    except Exception as ex:
        log("reskilll", ex)
    log(f"reskilll: {sum(bool(h['start']) for h in out)}/{len(out)} with card dates")
    return out


def hack2skill():
    """Scrape hack2skill.com hackathon listings."""
    out = []
    try:
        soup = BeautifulSoup(requests.get("https://hack2skill.com/hackathons", headers=H, timeout=20).text, "html.parser")
        for card in soup.select("a[href*='/hack']"):
            href = requests.compat.urljoin("https://hack2skill.com", card.get("href", ""))
            t = card.get_text(" ", strip=True)
            if len(t) <= 8: continue
            blob = t
            # climb to card container
            box = card
            for _ in range(4):
                if box.parent and len(box.parent.get_text(" ", strip=True)) < 800: box = box.parent
            blob = box.get_text(" ", strip=True)
            hd = box.find(["h1", "h2", "h3", "h4"])
            s, e = loose_dates(blob)
            online = bool(re.search(r"online|virtual", blob, re.I))
            out.append(item("Hack2skill", hd.get_text(" ", strip=True) if hd else t[:90], href, s, e,
                            "Online" if online else "Offline", topics=blob))
    except Exception as ex:
        log("hack2skill", ex)
    log(f"hack2skill: {len(out)}")
    return out


def hackerearth():
    """Scrape HackerEarth challenges."""
    out = []
    try:
        r = requests.get("https://www.hackerearth.com/challenges/", headers=H, timeout=20)
        soup = BeautifulSoup(r.text, "html.parser")
        for card in soup.select(".challenge-card-modern, .challenge-card, .upcoming"):
            a = card.select_one("a[href]")
            if not a: continue
            href = requests.compat.urljoin("https://www.hackerearth.com", a.get("href", ""))
            name = card.select_one(".challenge-name, .challenge-list-title, h4, h3")
            if not name: continue
            blob = card.get_text(" ", strip=True)
            s, e = loose_dates(blob)
            online = True  # HackerEarth challenges are mostly online
            out.append(item("HackerEarth", name.get_text(" ", strip=True), href, s, e,
                            "Online" if online else "Offline", topics=blob))
    except Exception as ex:
        log("hackerearth", ex)
    log(f"hackerearth: {len(out)}")
    return out


def kaggle():
    """Scrape Kaggle active competitions."""
    out = []
    try:
        r = requests.get("https://www.kaggle.com/competitions", headers={**H, "Accept": "text/html"}, timeout=20)
        soup = BeautifulSoup(r.text, "html.parser")
        # Try JSON data embedded in page
        for sc in soup.select("script"):
            txt = sc.string or ""
            if "competitionId" in txt or "listItems" in txt:
                for m in re.finditer(r'"title"\s*:\s*"([^"]+)"', txt):
                    title = m.group(1)
                    slug = re.search(r'"slug"\s*:\s*"([^"]+)"', txt[m.start():m.start()+500])
                    dl = re.search(r'"deadline"\s*:\s*"([^"]+)"', txt[m.start():m.start()+500])
                    url = f"https://www.kaggle.com/competitions/{slug.group(1)}" if slug else "https://www.kaggle.com/competitions"
                    deadline = pdate(dl.group(1)) if dl else None
                    if deadline and deadline < NOW: continue
                    out.append(item("Kaggle", title, url, None, None, "Online", deadline=deadline,
                                    org="Kaggle", topics="data science machine learning"))
        # Fallback: parse HTML cards
        if not out:
            for card in soup.select("a[href*='/competitions/']"):
                href = requests.compat.urljoin("https://www.kaggle.com", card.get("href", ""))
                if "/competitions/" not in href or href.endswith("/competitions/"): continue
                name = card.get_text(" ", strip=True)
                if len(name) < 5 or len(name) > 200: continue
                blob = name
                box = card
                for _ in range(3):
                    if box.parent and len(box.parent.get_text(" ", strip=True)) < 500: box = box.parent
                blob = box.get_text(" ", strip=True)
                s, e = loose_dates(blob)
                out.append(item("Kaggle", name[:100], href, s, e, "Online", org="Kaggle", topics="data science machine learning"))
    except Exception as ex:
        log("kaggle", ex)
    # Deduplicate by URL
    seen = set(); out = [h for h in out if not (h["url"] in seen or seen.add(h["url"]))]
    log(f"kaggle: {len(out)}")
    return out


def luma():
    """Scrape lu.ma hackathon/tech events."""
    out = []
    for q in ("hackathon", "tech hackathon", "AI hackathon"):
        try:
            r = requests.get("https://api.lu.ma/discover/search", params={"query": q, "pagination_limit": 50}, headers=H, timeout=20)
            if r.status_code != 200: continue
            data = r.json()
            for ev in data.get("entries", []) or data.get("events", []):
                e_data = ev.get("event") or ev
                title = e_data.get("name") or ""
                url = e_data.get("url") or (f"https://lu.ma/{e_data.get('slug')}" if e_data.get("slug") else "")
                s, e = pdate(e_data.get("start_at")), pdate(e_data.get("end_at"))
                if e and e < NOW: continue
                loc = e_data.get("geo_address_info") or {}
                online = not bool(loc.get("city"))
                parts = [loc.get("city", ""), loc.get("region", ""), loc.get("country", "")]
                out.append(item("Luma", title, url, s, e, "Online" if online else "Offline",
                                region="" if online else norm_region(parts), org=e_data.get("hosts", [{}])[0].get("name", "") if e_data.get("hosts") else ""))
        except Exception as ex:
            log("luma", q, ex)
    # Deduplicate
    seen = set(); out = [h for h in out if not (h["url"] in seen or seen.add(h["url"]))]
    log(f"luma: {len(out)}")
    return out


def manual():
    """Hand-added finds in manual.json: [{"title","url","start","end","mode","region","prize","cur","desc","kind","tags":[]}]
    Put big-company programs here too (Imagine Cup, Solution Challenge, Hacker Cup, NVIDIA/HF events...)."""
    if not os.path.exists("manual.json"): return []
    base = dict(source="Manual", kind="hackathon", ticket="", prize=0, cur="", org="", region="", desc="", deadline=None, start=None, end=None,
                startTime=None, endTime=None, iit="", company="", _topics="")
    return [dict(base, _text=f"{x.get('title','')} {x.get('desc','')}", **x) for x in json.load(open("manual.json", encoding="utf-8"))]


# ---------------- conferences (ccf-deadlines YAML) ----------------
CONFS = {"AI": "aaai nips icml iclr cvpr iccv eccv acl emnlp naacl ijcai aistats uai colt".split(),
         "SE": "icse sigsoft ase issta icsme msr".split(), "DB": ["sigmod", "vldb", "kdd"], "SC": ["sc", "osdi", "sosp"], "CT": [], "NW": ["sigcomm", "nsdi"]}
SUBTAG = {"AI": "AI/ML", "SE": "Software Eng", "DB": "Data", "SC": "Systems", "NW": "Systems"}


def conf_dates(s):
    s = unesc(s)
    m = re.match(r"\s*([A-Za-z]{3,9})\.? (\d{1,2})\s*[-–]\s*(?:([A-Za-z]{3,9})\.? )?(\d{1,2}),? (\d{4})", s)
    if m: return tdate(f"{m[2]} {m[1]} {m[5]}"), tdate(f"{m[4]} {m[3] or m[1]} {m[5]}")
    m = re.match(r"\s*([A-Za-z]{3,9})\.? (\d{1,2}),? (\d{4})", s)
    return (tdate(f"{m[2]} {m[1]} {m[3]}"),) * 2 if m else (None, None)


def _conf_file(args):
    import yaml
    sub, name = args
    try:
        r = requests.get(f"https://raw.githubusercontent.com/ccfddl/ccf-deadlines/main/conference/{sub}/{name}.yml", timeout=20)
        if r.status_code != 200: return []
        docs = yaml.safe_load(r.text) or []
    except Exception: return []
    out = []
    for d in docs:
        for c in d.get("confs", []):
            if c.get("year", 0) < NOW.year: continue
            s, e = conf_dates(c.get("date", ""))
            dls = [pdate(t.get("deadline")) for t in c.get("timeline", []) if pdate(t.get("deadline"))]
            dl = next((x for x in sorted(dls) if x > NOW), None)
            place = c.get("place", "") or ""
            online = bool(re.search(r"virtual|online", place, re.I))
            rank = d.get("rank", {}) or {}
            it = item("CCF-Deadlines", f"{d.get('title')} {c['year']}", c.get("link"), s, e, "Online" if online else "Offline", org=f"CORE {rank.get('core','?')} · CCF {rank.get('ccf','?')}",
                      deadline=dl, region="" if online else norm_region([p.strip() for p in place.split(",")[-2:]]), desc=d.get("description", ""), kind="conference", topics=SUBTAG.get(sub, ""))
            it["tags"] = [SUBTAG.get(sub, "General")]
            out.append(it)
    return out


def conferences():
    jobs = [(s, n) for s, ns in CONFS.items() for n in ns]
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(_conf_file, jobs))
    return [x for r in res for x in r]


# ---------------- enrichment ----------------

MON = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
_M = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b\.?"


def loose_dates(text):
    """'11-12 Nov 2026', '28 Nov - 2 Dec', 'Nov 11, 2026', '11 Nov' -> (start, end). Missing year -> next upcoming one."""
    x = re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", text or "")
    def mk(d, m, y):
        for yy in ([int(y)] if y else [NOW.year, NOW.year + 1]):
            try: v = dt.datetime(yy, MON[m[:3].lower()], int(d))
            except ValueError: return None
            if y or v.date() >= NOW.date() - dt.timedelta(days=30): return v
    pats = [(rf"\b(\d{{1,2}})\s+{_M}\s*,?\s*(\d{{4}})?\s*(?:-|–|to)\s*(\d{{1,2}})\s+{_M}\s*,?\s*(\d{{4}})?", lambda m: (mk(m[1], m[2], m[3] or m[6]), mk(m[4], m[5], m[6] or m[3]))),
            (rf"\b(\d{{1,2}})\s*(?:-|–|to)\s*(\d{{1,2}})\s+{_M}\s*,?\s*(\d{{4}})?", lambda m: (mk(m[1], m[3], m[4]), mk(m[2], m[3], m[4]))),
            (rf"\b{_M}\s+(\d{{1,2}})\s*(?:-|–|to)\s*(\d{{1,2}})\b,?\s*(\d{{4}})?", lambda m: (mk(m[2], m[1], m[4]), mk(m[3], m[1], m[4]))),
            (rf"\b(\d{{1,2}})\s+{_M}\s*,?\s*(\d{{4}})?", lambda m: (mk(m[1], m[2], m[3]),) * 2),
            (rf"\b{_M}\s+(\d{{1,2}})\b,?\s*(\d{{4}})?", lambda m: (mk(m[2], m[1], m[3]),) * 2)]
    for rx, f in pats:
        m = re.search(rx, x, re.I)
        if m:
            s, e = f(m)
            if s: return s, e or s
    return None, None


CTX_BAD = re.compile(r"regist|round|stage|submission|appl|deadline|team|result|announce", re.I)
TICKET = re.compile(r"student[^.\n]{0,60}?((?:₹|\$|€|£|USD|EUR|GBP|INR|Rs\.?)\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*\s?(?:USD|EUR|GBP|INR|yen))", re.I)
RESTRICT = re.compile(r"(only|exclusively|solely)\s+(open\s+)?(to|for)\s+(\w+\s+){0,3}(residents|citizens)\s+(of|in)\s+(the\s+)?(?!india)\w+|\b(u\.?s\.?|uk|canadian|australian|european|eu)\s+(citizens|residents)\s+only|must\s+(be|reside|live)\s+(a\s+)?(legal\s+)?(resident|residing|living|located)\s+(of|in)\s+(the\s+)?(?!india)\w+", re.I)
COLLEGE_ONLY = re.compile(r"(only|exclusively|solely)\s+(for|to|open to|available to)\s+(the\s+)?(\w+\s+){0,3}(students|participants)\s+of\s+(this|our|the)\s+(college|institute|university|campus)|(internal|intra[- ]?college|in-?house)\s+(hackathon|competition|event)|restricted to\s+(the\s+)?(students of\s+)?(this|our)\s+(college|institute|university)", re.I)
OPEN_ALL = re.compile(r"open to all|all colleges|any college|inter[- ]?college|national[- ]level|pan[- ]india|open for all|international|anyone can|all students|across (india|colleges)", re.I)
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434"); MODEL = os.environ.get("BRIEF_MODEL", "qwen2.5:1.5b")
CACHE_F = "brief_cache.json"; CACHE = json.load(open(CACHE_F, encoding="utf-8")) if os.path.exists(CACHE_F) else {}; USE_SLM = False


def ticket_of(text):
    m = TICKET.search(text or ""); return ("Student " + m[1].strip()) if m else ""


def valid(h):
    """Registration must close on/before the event starts. Otherwise the dates were mis-read -> do not list."""
    return not (h["start"] and h["deadline"] and h["start"] < h["deadline"])

DATE = (r"(?:\d{1,2}(?:st|nd|rd|th)?[\s,]+(?:of\s+)?[A-Za-z]{3,9}\.?,?\s+\d{4}|[A-Za-z]{3,9}\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})")


def tdate(x):
    x = re.sub(r"(?<=\d)(st|nd|rd|th)", "", str(x).replace(",", " ").replace(".", " "))
    x = re.sub(r"\s+", " ", re.sub(r"\bof\b", "", x)).strip()
    for f in ("%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y"):
        try: return dt.datetime.strptime(x, f)
        except ValueError: pass


def page_dates(htm, text, deadline=None):
    """Event dates from a page: JSON-LD Event first (ignored if it just mirrors the registration deadline), then labelled text."""
    S, E = [], []
    for sc in re.findall(r"<script[^>]+ld\+json[^>]*>(.*?)</script>", htm, re.S | re.I):
        try: d = json.loads(sc)
        except Exception: continue
        for o in (d if isinstance(d, list) else [d]):
            if isinstance(o, dict) and "Event" in str(o.get("@type")):
                S.append(pdate(o.get("startDate"))); E.append(pdate(o.get("endDate")))
    S, E = [x for x in S if x], [x for x in E if x]
    s, e = (min(S) if S else None), (max(E) if E else None)
    if e and deadline and iso(e) == deadline: s = e = None           # Unstop-style: JSON-LD carries registration dates
    def labelled(rx):
        for m in re.finditer(rx, text, re.I):
            if CTX_BAD.search(text[max(0, m.start() - 30):m.start()]): continue
            a, b = loose_dates(text[m.end():m.end() + 60])
            if a: return a, b
        return None, None
    if not s:
        a, b = labelled(r"(?:hackathon|event|competition|conference)\s*(?:start(?:s|ing)?(?: date)?|begins?)\W|start(?:s|ing)? date\W|begins? on\W|starts? on\W|\b(?:hackathon|event)\s*dates?\W{1,4}")
        s, e = a, e or (b if b != a else None)
    if not e:
        a, b = labelled(r"(?:hackathon|event|competition)\s*ends?\W|end(?:s|ing)? date\W|ends? on\W")
        e = b or a
    return s, e


def enrich(h):
    """Open the item's own page: fill missing dates + description, scan for travel text, conference student price."""
    if not h["url"] or h["source"] == "Manual": return h
    url = h["url"].rstrip("/") + ("/amp" if h["source"] == "Unstop" else "")
    try:
        htm = requests.get(url, headers=H, timeout=15).text
        if "--debug" in sys.argv and h["source"] in ("Unstop", "Reskilll") and not os.path.exists(f"debug/{h['source']}_page.html"):
            os.makedirs("debug", exist_ok=True); open(f"debug/{h['source']}_page.html", "w", encoding="utf-8").write(htm)
        soup = BeautifulSoup(htm, "html.parser"); text = unesc(soup.get_text(" ", strip=True))
        if h["kind"] == "conference":
            h["ticket"] = h["ticket"] or ticket_of(text)
        else:
            ps, pe = page_dates(htm, text, h["deadline"])
            if not h["start"] and ps: h["start"], h["startTime"] = iso(ps), tm(ps)
            if not h["end"] and pe: h["end"], h["endTime"] = iso(pe), tm(pe)
            if h["start"] and h["end"] and h["end"] < h["start"]: h["start"], h["end"] = h["end"], h["start"]
        if not h["desc"]:
            m = soup.find("meta", attrs={"property": "og:description"}) or soup.find("meta", attrs={"name": "description"})
            if m and m.get("content"): h["desc"] = cut(text_of(m["content"]), 1500)
        h["_text"] += " " + text[:8000]; h["_fetched"] = True
    except Exception:
        pass
    return h


BOILER = re.compile(r"registration process|important:|step \d|participants must|register on|how to (apply|register)|eligibility|terms and conditions|click (here|on)|^note|plagiarism|must (carry|consist|submit|complete|be original)|disqualification|further details|will be (updated|shared|announced)|mandatory|fill (out|the|in)|each team|payment|only (once|when)|verifiable|certificate|^about|location:|accommodation|last date|contact|team size|members?$", re.I)


def slm_up():
    try: return requests.get(OLLAMA + "/api/tags", timeout=2).ok
    except Exception: return False


def brief_of(h):
    """One COMPLETE sentence on what it is about. Small local model (Ollama) if running; else first clean sentence; else a plain generated one."""
    key = hashlib.md5((h["title"] + h["desc"][:600]).encode()).hexdigest()
    if key in CACHE: return CACHE[key]
    out = None
    if USE_SLM and len(h["desc"]) > 40:
        try:
            p = (f"In ONE complete sentence of at most 22 words, say what this {h['kind']} is about (its theme or challenge). "
                 f"No dates, prizes, registration steps or marketing.\nTitle: {h['title']}\nText: {h['desc'][:900]}\nSentence:")
            r = requests.post(OLLAMA + "/api/generate", json={"model": MODEL, "prompt": p, "stream": False, "options": {"temperature": 0, "num_predict": 60}}, timeout=60).json()
            s = text_of(r.get("response", "")).strip(" \"'")
            if s and s[-1] not in ".!?": s += "."
            if 5 <= len(s.split()) <= 30: out = s
        except Exception: pass
    if not out:
        # Try to find a sentence that describes the theme/topic, not logistics
        GOOD_SIGNAL = re.compile(r"hackathon|challenge|competition|build|develop|create|solve|design|innovate|focus|theme|track|domain|about|aims?|seeks?", re.I)
        for s in re.split(r"(?<=[.!?])\s+", h["desc"]):
            s = s.strip()
            if 35 <= len(s) <= 170 and s[-1] in ".!?" and not BOILER.search(s):
                if GOOD_SIGNAL.search(s):
                    out = s; break
        # Fallback: any clean sentence
        if not out:
            for s in re.split(r"(?<=[.!?])\s+", h["desc"]):
                s = s.strip()
                if 35 <= len(s) <= 170 and s[-1] in ".!?" and not BOILER.search(s): out = s; break
    if not out:
        tg = [x for x in h["tags"] if x != "General"]
        out = (" and ".join(tg[:2]) + " " if tg else "") + ("conference" if h["kind"] == "conference" else "hackathon") + "."
        out = out[0].upper() + out[1:]
    if USE_SLM: CACHE[key] = out
    return out


def finalize(h):
    full = h.pop("_text"); topics = h.pop("_topics"); fetched = h.pop("_fetched", False)
    h["tags"] = h.get("tags") or tags(f"{h['title']} {h['desc']} {topics}")
    india = h["region"] == "India" or h["region"] in STATES
    if h["kind"] != "conference":
        if COLLEGE_ONLY.search(full): return None                                           # exclusive to one college
        if fetched and COLLEGE.search(h["org"]) and not h["iit"] and not OPEN_ALL.search(full): return None
        if not india and RESTRICT.search(full): return None                                 # foreign + not open to India
    h["freeTravel"] = bool(re.search(TRAVEL, full, re.I))
    if h["prize"] and not h["cur"]: h["cur"] = "$"
    return h


def run(fast=False):
    global NOW, TODAY, USE_SLM
    NOW = dt.datetime.now(); TODAY = NOW.date().isoformat()
    STATUS.update(running=True, log=[])
    try:
        USE_SLM = slm_up(); log(f"SLM briefs: {'Ollama ' + MODEL if USE_SLM else 'Ollama not running -> extractive one-sentence briefs'}")
        allh, seen = [], set()
        for fn in (unstop, devpost, devpost_companies, mlh, devfolio, reskilll, hack2skill, hackerearth, kaggle, luma, conferences, manual):
            log(f"fetching {fn.__name__} ...")
            rows = fn(); log(f"{fn.__name__}: {len(rows)}")
            for h in rows:
                k = (h["title"].lower(), h["end"])
                if h["title"] and k not in seen and not ended(h): seen.add(k); allh.append(h)
        if not fast:
            log("opening each page for dates/descriptions/ticket prices ...")
            with ThreadPoolExecutor(8) as ex: allh = list(ex.map(enrich, allh))
        n0 = len(allh)
        allh = [h for h in allh if not ended(h) and valid(h)]                 # bad dates (start before registration closes) are dropped
        log(f"dropped {n0 - len(allh)} finished / inconsistent-date items")
        allh = [x for x in map(finalize, allh) if x]
        log(f"after college-exclusive / not-open-to-India filter: {len(allh)}")
        with ThreadPoolExecutor(3 if USE_SLM else 1) as ex: briefs = list(ex.map(brief_of, allh))
        for h, b in zip(allh, briefs): h["brief"] = b
        if USE_SLM: json.dump(CACHE, open(CACHE_F, "w", encoding="utf-8"), ensure_ascii=False)
        for src in sorted({h["source"] for h in allh}):
            r = [h for h in allh if h["source"] == src]
            log(f"  {src}: {len(r)} kept | start {sum(bool(h['start']) for h in r)} | end {sum(bool(h['end']) for h in r)} | deadline {sum(bool(h['deadline']) for h in r)}")
        for h in allh: h["desc"] = h["desc"][:600]
        tmp = "data.js.tmp"
        open(tmp, "w", encoding="utf-8").write("window.HACKATHONS=" + json.dumps(allh, ensure_ascii=False) + ";window.UPDATED=" + json.dumps(NOW.isoformat()) + ";")
        os.replace(tmp, "data.js"); STATUS["updated"] = NOW.isoformat()
        log("saved", len(allh), "items to data.js")
    except Exception as e:
        log("FAILED:", repr(e))
    finally:
        STATUS["running"] = False


if __name__ == "__main__":
    run("--fast" in sys.argv)
