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
- Brief per card (bullets): topic one-liner, prize, organiser, start->end (with time if known), online/offline + region. Direct concise summary without Read more.
- Big companies wanted: Google, Microsoft, Amazon, Meta, Flipkart, Razorpay, Zomato, NVIDIA, Hugging Face, Samsung + other big AI cos (list BIGCOS in scraper.py). Done by (a) Devpost search per company, (b) tagging items whose org/title/url match BIGCOS (`company` field, "Big companies only" filter), (c) manual.json for recurring programs.

## Design
Follow `DESIGN.md` exactly (Direction A "Timetable": Archivo + IBM Plex Mono, ink/paper/one signal red, rows not cards). Do not restyle without asking the user. Do not add Read-more, pills, cards, gradients.

## NOTE: scraper.py edited outside the session
Between sessions the working scraper.py gained (not by Claude): Ollama small-model briefs (brief_cache.json, env OLLAMA_URL/BRIEF_MODEL, default qwen2.5:1.5b; extractive fallback), `ticket` (student price) for conferences, `valid()` (drop if start < registration deadline), college-exclusive + foreign-not-open-to-India filters, `loose_dates()`, card-based Reskilll parsing, manual.json with ROSCon entries. Always read the CURRENT scraper.py before patching; never overwrite from memory.

## Bugs fixed (from user screenshot)
- Region showed a raw Python dict: Unstop `address.country` is a dict -> now read `.name` and normalised.
- `&ndash;` etc. appeared: Unstop descriptions are double HTML-escaped -> `unesc()` unescapes twice.
- Descriptions were cut mid-sentence at 240 chars -> full text clean extractive/SLM briefs with no Read more.
- "United" matched the college regex ("nit") and dropped countries -> word boundaries.

## Status / TODO (update me)
- DONE:
  - Removed all Read more references in UI, scraper, and documentation.
  - Reset filters button fixed to explicitly clear date inputs (`valueAsDate = null`) and trigger re-render on input + change.
  - "Starts on or after" filter properly checks `h.start || h.deadline || h.end`.
  - Ended logic updated: any event that concluded before today (including 2025/past dates) is filtered out in both UI and scraper.
  - Fixed brief generation: enhanced `BOILER` and `GOOD_SIGNAL` regexes to prevent logistical notices from becoming the brief sentence.
  - Added scrapers for Hack2skill, HackerEarth, Kaggle, and Luma.
  - MLH scraper upgraded with season event selectors, date parsing, location parsing, and card fallbacks.
  - Seeded manual.json with ROSCon (global + India with student ticket prices) and big company flagship hackathons (Google Solution Challenge, Microsoft Imagine Cup, Meta Hacker Cup, Amazon ML Challenge, Flipkart GRiD).
  - Search input updated to explicitly support searching by hackathon name or keyword.
- NOTES:
  - To enable SLM briefs via Ollama: `ollama run qwen2.5:1.5b` (or set `OLLAMA_URL` and `BRIEF_MODEL`). If Ollama is not active, high-precision extractive sentence fallback is automatically used.
