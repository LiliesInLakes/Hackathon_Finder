"""Hackathon + conference scraper.  pip install requests beautifulsoup4 pyyaml
CLI: python scraper.py [--fast]   |  Also imported by server.py (run()).  Writes data.js for index.html."""
import json, re, os, sys, html, datetime as dt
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


def item(src, title, url, start, end, mode, prize=0, cur="", topics="", org="", deadline=None, region="", desc="", kind="hackathon"):
    title = text_of(title); org = text_of(org); full = text_of(desc)
    return dict(source=src, kind=kind, title=title, url=url, start=iso(start), end=iso(end), startTime=tm(start), endTime=tm(end),
                deadline=iso(deadline), mode=mode, prize=prize, cur=cur, org=org, region=region, desc=cut(full, 1500),
                iit=iit_of(org, title, url), company=(BIGRX.search(f"{org} {title} {url}") or [""])[0].strip() if BIGRX.search(f"{org} {title} {url}") else "",
                _topics=topics or "", _text=f"{title} {full} {topics}")


def ended(h):
    e = h["end"] or h["deadline"]
    return e < TODAY if e else bool(h["start"] and h["start"] < TODAY)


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
        evs = soup.select("div.event, div.event-wrapper, div[itemtype*='Event']")
        n0 = len(out)
        for ev in evs:
            s, e = pdate(meta(ev, "startDate")), pdate(meta(ev, "endDate"))
            if e and e < NOW: continue
            a, name = ev.select_one("a.event-link, a[href]"), ev.select_one(".event-name, [itemprop=name], h3")
            if not name: continue
            note = ev.get_text(" ", strip=True)
            online = bool(re.search(r"digital|online|virtual", note, re.I))
            city, state = ev.select_one("span[itemprop=city]"), ev.select_one("span[itemprop=state]")
            parts = [x.get_text(strip=True) for x in (city, state) if x]
            out.append(item("MLH", name.get_text(strip=True), a and a.get("href"), s, e, "Online" if online else "Offline",
                            region="" if online else norm_region(parts)))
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
    out = []
    try:
        soup = BeautifulSoup(requests.get("https://reskilll.com/allhacks", headers=H, timeout=20).text, "html.parser")
        for a in soup.select("a[href*='/hack']"):
            t = a.get_text(" ", strip=True)
            if len(t) > 8:
                out.append(item("Reskilll", t[:90], requests.compat.urljoin("https://reskilll.com", a["href"]), None, None, "Online", topics=t))
    except Exception as e:
        log("reskilll", e)
    return out


def manual():
    """Hand-added finds in manual.json: [{"title","url","start","end","mode","region","prize","cur","desc","kind","tags":[]}]
    Put big-company programs here too (Imagine Cup, Solution Challenge, Hacker Cup, NVIDIA/HF events...)."""
    if not os.path.exists("manual.json"): return []
    base = dict(source="Manual", kind="hackathon", prize=0, cur="", org="", region="", desc="", deadline=None, start=None, end=None,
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
DATE = (r"(?:\d{1,2}(?:st|nd|rd|th)?[\s,]+(?:of\s+)?[A-Za-z]{3,9}\.?,?\s+\d{4}|[A-Za-z]{3,9}\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})")


def tdate(x):
    x = re.sub(r"(?<=\d)(st|nd|rd|th)", "", str(x).replace(",", " ").replace(".", " "))
    x = re.sub(r"\s+", " ", re.sub(r"\bof\b", "", x)).strip()
    for f in ("%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y"):
        try: return dt.datetime.strptime(x, f)
        except ValueError: pass


def page_dates(htm, text):
    ms, me = re.search(r'"startDate"\s*:\s*"([^"]+)"', htm), re.search(r'"endDate"\s*:\s*"([^"]+)"', htm)
    s, e = pdate(ms and ms.group(1)), pdate(me and me.group(1))
    if not s:
        m = re.search(r"(?:start(?:s|ing)? date|(?:hackathon|event) (?:begins|starts)|begins? on|starts? on)\W{0,15}(" + DATE + ")", text, re.I)
        s = tdate(m.group(1)) if m else None
    if not e:
        m = re.search(r"(?:end(?:s|ing)? date|(?:hackathon|event) ends|ends? on)\W{0,15}(" + DATE + ")", text, re.I)
        e = tdate(m.group(1)) if m else None
    if not s:
        m = re.search(r"dates?\W{0,6}(\d{1,2})(?:st|nd|rd|th)?\s*(?:-|–|to)\s*(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})", text, re.I)
        if m: s, e = tdate(f"{m[1]} {m[3]} {m[4]}"), tdate(f"{m[2]} {m[3]} {m[4]}")
    return s, e


def enrich(h):
    if not h["url"] or h["source"] in ("Manual", "CCF-Deadlines"): return h
    url = h["url"].rstrip("/") + ("/amp" if h["source"] == "Unstop" else "")
    try:
        htm = requests.get(url, headers=H, timeout=15).text
        soup = BeautifulSoup(htm, "html.parser"); text = unesc(soup.get_text(" ", strip=True))
        ps, pe = page_dates(htm, text)
        if not h["start"] and ps: h["start"], h["startTime"] = iso(ps), tm(ps)
        if not h["end"] and pe: h["end"], h["endTime"] = iso(pe), tm(pe)
        if h["start"] and h["end"] and h["end"] < h["start"]: h["start"], h["end"] = h["end"], h["start"]
        if not h["desc"]:
            m = soup.find("meta", attrs={"property": "og:description"}) or soup.find("meta", attrs={"name": "description"})
            if m and m.get("content"): h["desc"] = cut(text_of(m["content"]), 1500)
        h["_text"] += " " + text[:8000]
    except Exception:
        pass
    return h


BOILER = re.compile(r"registration process|important:|step \d|participants must|register on|how to (apply|register)|eligibility|terms and conditions|click (here|on)|^note", re.I)


def brief_of(h):
    """One-line topic description: first substantive sentence, boilerplate skipped."""
    sents = re.split(r"(?<=[.!?])\s+", h["desc"])
    for s in sents:
        if 35 <= len(s) and not BOILER.search(s): return cut(s, 140)
    t = [x for x in h["tags"] if x != "General"]
    return (", ".join(t) + " " if t else "") + ("conference" if h["kind"] == "conference" else "hackathon")


def finalize(h):
    full = h.pop("_text"); topics = h.pop("_topics")
    h["tags"] = h.get("tags") or tags(f"{h['title']} {h['desc']} {topics}")
    h["freeTravel"] = bool(re.search(TRAVEL, full, re.I))
    if h["prize"] and not h["cur"]: h["cur"] = "$"
    h["brief"] = brief_of(h)
    if not h["desc"]: h["desc"] = h["brief"]
    return h


def run(fast=False):
    global NOW, TODAY
    NOW = dt.datetime.now(); TODAY = NOW.date().isoformat()
    STATUS.update(running=True, log=[])
    try:
        allh, seen = [], set()
        for fn in (unstop, devpost, devpost_companies, mlh, devfolio, reskilll, conferences, manual):
            log(f"fetching {fn.__name__} ...")
            rows = fn(); log(f"{fn.__name__}: {len(rows)}")
            for h in rows:
                k = (h["title"].lower(), h["end"])
                if h["title"] and k not in seen and not ended(h): seen.add(k); allh.append(h)
        if not fast:
            log("opening each hackathon page for dates/descriptions ...")
            with ThreadPoolExecutor(8) as ex: allh = list(ex.map(enrich, allh))
        allh = [finalize(h) for h in allh if not ended(h)]
        for src in sorted({h["source"] for h in allh}):
            r = [h for h in allh if h["source"] == src]
            log(f"  {src}: {len(r)} kept | start {sum(bool(h['start']) for h in r)} | end {sum(bool(h['end']) for h in r)} | deadline {sum(bool(h['deadline']) for h in r)}")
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
