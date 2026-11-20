# CONTEXT.md — memory for future Claude sessions (read this FIRST, update it LAST)

## Standing rules from the user (follow automatically)
1. Don't assume. If uncertain about something that changes the build, ask (use ask_user_input_v0 / short questions) BEFORE building.
2. If you are about to run out of tokens, STOP and return what is done so far, and update the "Status / TODO" section below so the next session continues.
3. At the end of every session, update this file (status, decisions, known issues).
4. Keep answers short, straight to the point.

## Project
Personal hackathon + conference finder. Files: `scraper.py` (scrape -> data.js), `server.py` (local server, port 8000, /api/refresh, /api/status), `index.html` (UI), `data.js` (generated), `manual.json` (optional hand-added entries), `requirements.txt`.
Run: `pip install -r requirements.txt && python server.py`. Page has a Refresh button that re-scrapes (`--fast` in scraper skips opening each page).

## Decisions (user-confirmed)
- Runs as a local server with a Refresh button.
- Conferences (ML/SWE cons) = separate tab. Source: ccfddl/ccf-deadlines YAML on raw.githubusercontent.com (explicit file list in CONFS; add names there).
- Relevance: when ANY filter/keyword/topic is set, show only items matching at least one keyword (semantic via synonym groups in index.html SYN + scraper TOPICS). With no filter, everything shows.
- Regions: India -> state/UT only; college names replaced by the college's place; outside India -> "City, Country".
- IIT-hosted events get an IIT badge (e.g. "IIT Bombay").
- Brief per card (bullets): topic one-liner, prize, organiser, start->end (with time if known), online/offline + region. Full text behind "Read more".
- Big companies wanted: Google, Microsoft, Amazon, Meta, Flipkart, Razorpay, Zomato, NVIDIA, Hugging Face, Samsung + other big AI cos (list BIGCOS in scraper.py). Done by (a) Devpost search per company, (b) tagging items whose org/title/url match BIGCOS (`company` field, "Big companies only" filter), (c) manual.json for recurring programs.

## Bugs fixed (from user screenshot)
- Region showed a raw Python dict: Unstop `address.country` is a dict -> now read `.name` and normalised.
- `&ndash;` etc. appeared: Unstop descriptions are double HTML-escaped -> `unesc()` unescapes twice.
- Descriptions were cut mid-sentence at 240 chars -> now full text (<=1500, cut at sentence) with Read more toggle.
- "United" matched the college regex ("nit") and dropped countries -> word boundaries.

## Status / TODO (update me)
- DONE: all items above written; helpers + conference source tested in sandbox (40 conference rows parsed).
- NOT VERIFIED (sandbox had no access to Unstop/Devpost/MLH/Devfolio): live scraping of those sites, MLH selectors (has JSON-LD fallback; check log line "mlh <year>: N (HTTP .., blocks found)"), Devpost `search` param, "global hackathons missing" fix. First thing next session: run `python scraper.py`, read the per-source counts, fix any source that returns 0.
- TODO: manual.json seed for big-company programs (Google Solution Challenge, Microsoft Imagine Cup, Meta Hacker Cup, NVIDIA/Hugging Face events, Amazon ML Challenge, Flipkart GRiD) — URLs/dates must be confirmed with the user or web, not guessed.
- TODO: scrape big-company career/event pages directly (only search + tagging exists now). Ask user which pages if unclear.
- TODO: true semantic matching (embeddings) is NOT implemented; synonym groups only.
- Unstop list API gives only registration dates; event dates come from each page's /amp (enrich()). Needs checking that regexes still match.
