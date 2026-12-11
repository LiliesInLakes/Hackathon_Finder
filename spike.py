"""Step 0 cloud spike: which sources work from this machine? Writes spike_report.md. Does not touch data.js."""
import collections, json, os, time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
import requests
import scraper

SOURCES = ("unstop", "devpost", "devpost_companies", "mlh", "devfolio", "reskilll",
           "hack2skill", "hackerearth", "kaggle", "luma", "conferences")
BLOCK = {401, 403, 429, 503}
_get, _post = requests.get, requests.post
calls, robots = [], {}          # calls: (status or exception name, url) for the current source


def tracked(fn):
    def f(url, *a, **k):
        try:
            r = fn(url, *a, **k)
        except Exception as e:
            calls.append((type(e).__name__, url)); raise
        calls.append((r.status_code, url)); return r
    return f


requests.get, requests.post = tracked(_get), tracked(_post)


def allowed(url):
    """robots.txt verdict for one URL: yes / NO / unknown."""
    p = urlsplit(url); base = f"{p.scheme}://{p.netloc}"
    if base not in robots:
        try:
            r = _get(base + "/robots.txt", headers=scraper.H, timeout=15)
            rp = RobotFileParser()
            if r.status_code == 200: rp.parse(r.text.splitlines())
            elif r.status_code in (404, 410): rp.parse([])
            else: rp = None
            robots[base] = rp
        except Exception:
            robots[base] = None
    rp = robots[base]
    return "unknown" if rp is None else "yes" if rp.can_fetch(scraper.H["User-Agent"], url) else "NO"


def baseline():
    try:
        t = open("data.js", encoding="utf-8").read()
        rows, _ = json.JSONDecoder().raw_decode(t, t.index("=") + 1)
        return collections.Counter(h["source"].lower() for h in rows)
    except Exception:
        return {}


def main():
    base, table, notes = baseline(), [], []
    for name in SOURCES:
        calls.clear(); t = time.time(); err = ""
        try: rows = getattr(scraper, name)()
        except Exception as e: rows, err = [], repr(e)
        secs = time.time() - t
        listing = list(calls); calls.clear()
        page = "-"
        link = next((h["url"] for h in rows if h["url"]), None)
        if link:
            if name == "unstop": link = link.rstrip("/") + "/amp"
            try: page = requests.get(link, headers=scraper.H, timeout=15).status_code
            except Exception as e: page = type(e).__name__
        codes = collections.Counter(str(c) for c, _ in listing)
        rob = sorted({allowed(u) for _, u in listing} | ({allowed(link)} if link else set()))
        bad = any(c in BLOCK or isinstance(c, str) for c, _ in listing) or page in BLOCK
        verdict = ("BLOCKED" if bad and not rows else "PARTLY BLOCKED" if bad
                   else "EMPTY (parser or block page)" if not rows else "OK")
        n = lambda k: sum(bool(h[k]) for h in rows)
        table.append(f"| {name} | {verdict} | {len(rows)} | {base.get(name, '-')} | {n('start')}/{n('end')}/{n('deadline')} | "
                     f"{', '.join(f'{c}x{v}' for c, v in codes.items()) or '-'} | {page} | {', '.join(rob) or '-'} | {secs:.0f}s |")
        if err: notes.append(f"- {name}: {err}")
        print(table[-1], flush=True)
    report = "\n".join([
        f"## Spike {scraper.TODAY}",
        "| source | verdict | items now | in data.js (after filters) | start/end/deadline | listing HTTP | item page | robots.txt | time |",
        "|---|---|---|---|---|---|---|---|---|", *table, "", *notes,
        "", "robots.txt only. Each site's terms of use still need a manual read.",
        "", "### Scraper log", "```", *scraper.STATUS["log"], "```", ""])
    open("spike_report.md", "w", encoding="utf-8").write(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(report)


if __name__ == "__main__":
    main()
