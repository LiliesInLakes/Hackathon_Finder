# CONTEXT.md — memory for future Claude sessions (read this FIRST, update it LAST)

## Standing rules from the user (follow automatically)
1. Don't assume. If uncertain about something that changes the build, ask (use ask_user_input_v0 / short questions) BEFORE building.
2. If you are about to run out of tokens, STOP and return what is done so far, and update the "Status / TODO" section below so the next session continues.
3. At the end of every session, update this file (status, decisions, known issues).
4. Keep answers technical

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

## PLAN v2 (agreed with user, NOTHING BUILT YET). Do these in order; tick off here as you go.

### Decisions (user-confirmed)
- **Hosting:** scraper runs in a scheduled cloud job (GitHub Actions cron, **every 4 days**; note `*/4` day-of-month cron resets at month end, so use a workflow guard or accept the small drift). Job scrapes, writes briefs, validates links, deploys a static site. Friends only see the published copy. No Refresh button on the shared copy (server.py stays as local dev tool). Browsing stays open with no login; per-person features (saved list, calendar sync) are account-only (see Addendum A).
- **Access (UPDATED, supersedes the secret-path idea):** fully public, searchable, clean URL on a free subdomain (`<name>.pages.dev`, Cloudflare Pages; Netlify is the alternative). Anyone with the link can view; no login, no secret path, no noindex. Keep the source repo private (the Actions job deploys to Pages, so the repo need not be public). Add a real `<title>`, meta description and Open Graph tags so shared links preview well (WhatsApp etc.) and the page can be indexed. Name must be unclaimed on pages.dev; check before building.
- **Public-republishing caution:** scraped listings are now public and indexed. Every item must link out to the original source page with the source named; keep briefs short and our own words; skip any source whose terms or robots.txt forbid scraping (the cloud spike should check this per source).
- **Debug mode:** localhost only (`location.hostname === 'localhost'`). The shared build strips debug fields (raw JSON, date provenance) and does not publish the health report.
- **Unknown values:** date, region and prize filters push items with a missing value into a "Not listed" group below the main list, separated by a rule, labelled with which field is unknown (e.g. "region not listed"). Count line: "12 match · 5 not listed". Other filters (currency, source, mode, ...) stay strict. Must follow DESIGN.md (no cards, no new colour).
- **Company filter:** multi-select from `companies.json` (canonical names + aliases, AWS->Amazon, Facebook->Meta). Per-item list of `{name, role}`, role = organiser | sponsor | mention. Filter matches organiser + sponsor; bare mentions ("built with Google Cloud") do NOT match (shown only in debug). Sponsor = description sentence with a cue ("sponsored by", "powered by", "in partnership with", "presented by", "supported by", "prizes from"). Ambiguous names (Meta, Apple, Intel, Uber, Cisco) need capitalisation + context. Debug shows the triggering sentence. College-specific hackathons (e.g. a GDSC chapter's internal event) are filtered out as usual. OPEN: a GDSC-type chapter event that IS open to all colleges: not yet decided; ask before choosing.
- **Topics:** add exclude. Chips cycle off -> include -> exclude. Exclude shown as strikethrough with a "not" prefix (only one accent colour allowed). Exclude uses the same synonym expansion as include. OPEN: combine includes with OR (current) or AND; ask if it matters.
- **Kaggle (UPDATED):** user will provide a free Kaggle API token. Use the official API (verify current token format when building), filtered to featured/prize competitions. Store the token as a cloud job secret, never in the repo. No-token spike no longer needed.
- **LLM:** Ollama is the runner, Qwen is a model. Production runs on a CPU-only cloud runner, so candidates are qwen2.5:1.5b and qwen2.5:3b (verify runner specs when building). Choose via an eval script on 30 real items (complete sentence, <=22 words, no dates/prizes, no invented facts, speed), reviewed side by side in debug mode. Fallback = current extractive briefs, or a free hosted API only if user approves. Brief cache persists between runs. LLM is for briefs only; never trust it for dates. If ever used to extract dates: JSON output and the date string must appear verbatim in the page text, else discard.
- **Supabase:** NOW IN (see Addendum A). Earlier "skip" verdict is reversed because of accounts.

### Findings from reading the code (root causes)
- "Ends by" filter is `!h.end || h.end <= e2`: items with no end always pass. Unstop rarely gets an end (page_dates discards JSON-LD dates that mirror the deadline); Devfolio has `ends_at`. Fix = date normalisation + unknown group.
- `pdate()` strips "Z" and treats UTC as local: probable off-by-one-day on Unstop deadlines (unverified).
- Reskilll vanishes under filters: no region set (offline items have empty region), empty cur/prize, card dates often unparsed (`undefined >= s1` is false), card text goes only to topic tagging then is dropped so keyword search misses it. Confirm by running each filter against real Reskilll data.
- `enrich()` returns immediately for source "Manual", so manual entries are never verified.
- Company regex runs over org+title+url: "Meta" matches "meta-learning", college "Google Developer Student Club" counts as Google.
- Kaggle `/competitions` is client-rendered, so the scraper likely gets ~nothing.
- GSoC is on no scraped platform: needs its own "programs" source.

### Build order (each with "done when")
0. [script ready, NOT YET RUN] **Cloud spike**: run current scraper once in the cloud job. Done when there is a per-source table of items found and which sources are blocked (datacenter IPs may be blocked: Unstop/Devfolio/Kaggle suspects). Do NOT build features before this.
1. **Schema, health report, debug mode**: per-source count, % with start/end/deadline/region, HTTP errors, duration; `dateSource` + `dateConfidence` per item; debug UI = raw JSON per card, "why hidden" count per filter, scrape log, link-check badge. Done when any card's field origins are visible on localhost.
2. **Date normalisation**: one `parse_date()` for all sources, tz-aware, output `YYYY-MM-DD` + optional `HH:MM` + `tz`. Done when all sources pass one schema check and Unstop "ends by" behaves like Devfolio.
3. **Filters**: topic exclude, company multi-select (roles above), "Not listed" group for date/region/prize, Reskilll fixes (set region + cur, keep card text searchable). Done when the filter matrix passes for every source incl. Reskilll.
4. **Data quality**: (a) `manual.json` -> only name, URL, "recurs yearly"; dates fetched from the official page, else card says "Dates not announced" (never invented dates). (b) "programs" source: GSoC, Outreachy, LFX Mentorship, MLH Fellowship, Hacktoberfest etc., timelines from official pages, auto Open Source tag. (c) Kaggle via official API with user's token. Done when GSoC shows under Open Source with real dates and no manual entry shows an unverified date.
5. **Brief eval + LLM** (above). Done when a model (or the extractive fallback) is chosen.
6. **Tests**: (a) parser fixtures per source (saved HTML/JSON, schema + min field coverage); (b) filter matrix: for each filter x each source, every row shown must satisfy the filter (this would have caught the Unstop bug); extract filtering into a pure function so it is unit-testable; (c) company-tag precision set (labelled examples); (d) link validator on every scrape: HTTP 200, not redirected to a homepage, title words present, no "closed/ended" text, stored date appears on page -> `validation.json`, badge in debug. Done when a broken source or filter fails the job loudly.
7. **Publish**: static deploy to `<name>.pages.dev` with OG/meta tags and indexable. Done when anyone can open the link on a phone with no login, the link preview shows a title and description, and the shared build contains no debug fields.

### Still needed from user
- `manual.json` (needed for steps 3 and 4). `data.js` received 2026-12-10.
- Run the spike and share `spike_report.md`.
- Answer the two OPEN items above (GDSC open-to-all events; topic include OR/AND) before building step 3.

### Session note
This session was planning only. No code was changed. Read the CURRENT scraper.py / index.html before patching.


## ADDENDUM A: accounts, calendar, CP/DSA, organiser listing (agreed direction, NOTHING BUILT)

### Decisions (user-confirmed)
- Viewing the list never needs an email. Only saving + calendar sync need an account.
- **Accounts:** real email login via Supabase (Auth + Postgres + Row Level Security). Browser talks to Supabase with the anon key; secrets/tokens only in Edge Functions or the cloud job. Needs a short privacy policy page (Google also requires one).
- **Calendar:** direct Google Calendar sync only (no ICS feed). Sync after save, and again after each scrape when dates change (job diffs saved items per user and patches events; needs server-side refresh tokens, encrypted, never readable from the browser).
- **CP/DSA contests:** separate tab; users can add contests to their calendar by choosing a company/platform.
- **Organiser listing:** organisers submit their own hackathon via a form; requires verification of an organisation email address.
- Ended hackathons are already dropped by scraper+UI; user to say which still show (probably no end date, or Manual).

### Technical constraints found
- Stable item id needed (hash of source+url, NOT dates, since dates change). Add in step 1 schema. saved_items keys on it.
- Google Calendar scope `calendar.events` is sensitive: public apps need OAuth verification, which needs a verified domain you own. pages.dev is a public suffix, so it probably cannot be verified: a custom domain is likely required. Until verified: "unverified app" warning + test-user cap (~100, added by hand) + refresh tokens expiring after ~7 days in Testing mode. CHECK FIRST whether a narrower scope (e.g. `calendar.app.created`, events only in a calendar our app creates) avoids verification; it also gives a dedicated "Hackathon Finder" calendar with its own colour. Verify against current Google docs before committing.
- Supabase free projects pause after a period of inactivity: have the 4-day scrape job touch the DB to keep it awake (verify current policy).
- Supabase built-in email sending is heavily rate-limited: use a custom SMTP provider (free tier) for login and organiser verification emails.
- Planned tables: profiles, saved_items(user_id,item_id), calendar_prefs(user_id, which dates, reminders, calendar_id), google_tokens (server-only, RLS denies browser), contest_subscriptions(user_id, platform), org_submissions(id, submitter_email, org_domain, fields, status pending|approved|rejected). Approved submissions are merged into data.json by the job as source "Organiser", dropped after end date.
- Organiser email check: verification link to an address on the organisation's domain. Many Indian college/club organisers use gmail; blocking free-mail domains would exclude them (decision pending). Moderation: pending until user approves (decision pending). Admin = Supabase dashboard table editor first; no admin UI.
- CP/DSA sources to check when building: Codeforces public API, LeetCode (unofficial GraphQL), CodeChef (unofficial), AtCoder (scrape). Contests recur, so subscriptions auto-add future contests via the job.

### Build order additions (after step 3, before Publish step 7 where they depend on it)
- 3b. **CP/DSA tab** (independent of accounts).
- 8. **Supabase + login + saved list** (needs stable ids from step 1).
- 9. **Google Calendar sync** (blocked on the verification/scope decision).
- 10. **Organiser listing** (blocked on email-policy + moderation decisions).
Publish (step 7) can ship first without 8-10; accounts are added to the live site afterwards.

### Open questions
- Google verification path: check narrow scope first / buy a domain and verify / test mode with a few hand-added friends.
- What "customized" calendar events means (which dates, reminder timing, rich description, own calendar colour).
- CP/DSA "by company": platforms, companies' own contests, or both.
- Login method: Google sign-in vs emailed link vs both. Organiser email policy. Moderation. Site name. GDSC open-to-all chapter events. Topic include OR/AND.


### Addendum A update: Google scope research + decisions
- **Researched (Google docs + forum threads):** `calendar.app.created` is a real scope ("make secondary calendars, and see/create/change/delete events on them"). Google's page does NOT say whether it is non-sensitive; a third-party summary claims every Calendar scope is sensitive, including this one. Definitive test, free, ~5 min, do it when starting step 9: add the scope on the OAuth consent screen "Data Access" page in Google Cloud Console and see which section it lands in (non-sensitive / sensitive / restricted).
- If sensitive: verification takes up to ~10 days, needs a privacy policy on the same domain as the home page, and ownership of the "top private domain" verified in Search Console. Forum threads show people on github.io / netlify.app hitting "Domain not found" / unable to verify; pages.dev likely behaves the same (not confirmed). So a custom domain is probably needed for public Google Calendar sync. In Testing mode refresh tokens expire after 7 days and users must be added by hand.
- If non-sensitive: no verification, only branding verification; still show a privacy policy.
- **Calendar event content (user-confirmed):** hackathon name (event title), link to details, event date. OPEN: which dates become events (registration deadline / start / end) and whether the description repeats the name.
- **CP/DSA "by company" = platforms** (Codeforces, LeetCode, CodeChef, AtCoder, ...). User picks platforms; future contests of those platforms are auto-added to their calendar by the job.


### Addendum A update 2: more decisions (user-confirmed)
- **Domain:** launch on `<name>.pages.dev` now, add a custom domain later (link will change). Mitigate: when the domain is added, keep the pages.dev site as a 301 redirect to it (Cloudflare Pages `_redirects`; verify). Order: ship public browsing first (steps 0-7); add accounts + Google Calendar AFTER the domain exists, because OAuth redirect URLs, Supabase Auth redirect list and Google verification all tie to the domain. Saved data lives in Supabase keyed by user, so it survives the move; users may need to re-consent to Google.
- **Login:** both Sign in with Google and emailed login link (Supabase supports both; check that identities with the same verified email link to one account). Calendar sync always needs a separate "Connect Google Calendar" consent, since email-link users have no Google grant yet (and the Google account may differ from the login email).
- **Calendar dates:** ALL important dates mentioned in the event description (registration deadline, start, end, plus milestones like round results, shortlist, demo day, finale). Consequence: items need `milestones: [{label, date, time?, tz, source: structured|text, evidence}]`. Prefer structured timelines (Unstop rounds, Devpost key dates, Devfolio schedule; verify per source). For text extraction: deterministic patterns first; any model-extracted date must appear verbatim in the description (store the evidence snippet) or be discarded. This widens the LLM role slightly (milestone labelling), still grounded, never invented. UI: when saving, show the found dates with checkboxes so the user confirms what goes to the calendar. Event = title is hackathon name, description has details link + date.

### Still OPEN (ask before the relevant step)
- Site name (pages.dev) and unclaimed check; GDSC open-to-all chapter events; topic include OR vs AND; organiser email policy (block free mail?) and moderation (manual approve?); which ended hackathons still show; whether LLM should also classify sponsor vs mention.

### Addendum A update 3: no-domain path
- Everything except Google Calendar AUTO-SYNC works on pages.dev: public browsing, CP/DSA tab, Supabase accounts (Google sign-in with basic profile/email scopes + emailed link), saved lists, organiser listing.
- Calendar auto-sync depends on the scope test (step 9). If `calendar.app.created` is non-sensitive: works on pages.dev. If sensitive: Testing mode works but needs hand-added test users and tokens expire in 7 days; going to Production likely blocked without a verifiable domain (forum evidence, unconfirmed for pages.dev).
- **Free fallback (no OAuth, no verification, any domain):** per-event "Add to Google Calendar" links (`calendar.google.com/calendar/render?action=TEMPLATE&text=<name>&dates=<start>/<end>&details=<link + dates>`). User confirms each event in one click. No auto-update when dates change. Ship this first if the scope is sensitive; add auto-sync when a domain exists.
- Free-domain notes: pages.dev/netlify.app/github.io are shared domains (cannot be verified). Free-subdomain services (e.g. eu.org) might work if the name becomes its own registrable domain with DNS control, but approval is slow/unreliable (unverified). If user is a student, check the GitHub Student Developer Pack for a free first-year domain (verify current terms). Otherwise cheap TLDs cost a few hundred rupees/year (check a registrar).

### Addendum A update 4 (user-confirmed)
- **Calendar v1 = "Add to Google Calendar" prefilled links** (user: dates rarely change, so no auto-sync needed now). Direct Google sync becomes optional/later; step 9 shrinks to link buttons + milestone checkboxes. No Google OAuth, no verification, no domain dependency.
- **Counting users:** (a) visitors: Cloudflare Web Analytics (free, cookieless; enable on the Pages project, verify setup); (b) accounts: Supabase dashboard, Authentication > Users (total + sign-up dates); (c) optional: count saves with a SQL query on saved_items (no extra tracking). Mention analytics in the privacy policy. Do not add per-user tracking beyond this.

## Session 2026-12-10
- Added `spike.py` + `.github/workflows/spike.yml` (manual trigger). No changes to scraper.py, server.py, index.html, data.js.
- Spike NOT run in the cloud yet: Claude's sandbox cannot reach the source sites (only GitHub raw). Step 0 stays open until the report exists. Do not start step 1 before that.
- Baseline from data.js (updated 2026-12-06, 330 items): Unstop 157, Reskilll 125, Devfolio 22, CCF-Deadlines 21, Manual 5.
- Known issues: no items in data.js from Devpost, MLH, Hack2skill, HackerEarth, Kaggle, Luma (cause unknown; spike should show). CONFS files returning 404, silently skipped: SE/sigsoft, DB/kdd, SC/sc, SC/osdi, SC/sosp (correct paths not checked).
