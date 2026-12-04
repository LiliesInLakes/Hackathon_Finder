# DESIGN.md — visual identity for Hackathon Finder (future sessions: follow, do not drift)

Informed by pbakaus/impeccable (anti "AI slop" rules) and the frontend-design skill. Run `npx impeccable install` + `/impeccable critique` / `audit` on `index.html` if the tooling is available.

## Directions that were considered
A. **Timetable (Swiss editorial grid)** — CHOSEN. Archivo (800 display / 500 text) + IBM Plex Mono for dates and labels. Ink #0c0d0f on cool white #f4f5f6; one signal colour #e5321b. Rows separated by hairlines, a heavy 3px/2px rule at the top of header and list. 8px rhythm, 132px date rail, 22px gutter.
B. Warm print / riso zine — Fraunces + Work Sans, ink blue #1d3fbb + fluorescent pink on paper #efe6d6, offset-overlap blocks, thick outlines. Rejected: cream+serif is the generic "tasteful default"; weak for scanning 300 items.
C. Dense instrument panel — Barlow Condensed + Chivo Mono, near-black #0c0f0d, phosphor amber #ffb000, 40px rows, LED status dots. Rejected: too much density for 5 bullets per item; fatiguing in daylight.

## Why A
The product is a scannable schedule. The date is the primary key, so it gets the left rail in big tabular numerals; everything else is a short, aligned label/value list. No boxes: structure comes from rules and alignment.

## Tokens (only these; light + dark via prefers-color-scheme)
--paper #f4f5f6 / #0d0e10 · --ink #0c0d0f / #ecebe8 · --mute #5d646c / #979ea6 · --rule #cdd1d6 / #2a2d32 · --sig #e5321b / #ff5a3c · --ok #0b6b3a / #6fdc9b

## Rules
- One accent (--sig), used for: active tab underline, active topic chip underline, IIT tag, link hover underline, focus ring. Nothing else.
- Type: Archivo for words, IBM Plex Mono for dates/labels/meta. No Inter. Sizes: 60/22/16/15.5/12.5. Tight tracking only on display.
- No cards, no nested boxes, no pill chips, no icon tiles above headings, no gradients, no drop shadows, no emoji, no all-caps labels, no gray text on coloured fills.
- Each item = date rail + title + exactly these bullets: hackathon: topic, prize, by, when, where; conference: topic, rank, student ticket, when, where. Straight to the point; no "Read more", no truncated text.
- Motion: none by default (hover underline only). Respect prefers-color-scheme. Controls stay keyboard-reachable with a visible focus ring.
- Copy: plain, specific ("Not listed. Check the site"), no marketing voice.
