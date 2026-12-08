# Gallery improvement loop

> **Dec 7 2026 change:** the gallery is now part of the **Examples** page at `/examples/` (`examples/index.html`). `/gallery/` only forwards there. The data still lives in `gallery/options.json` and new pages still go in `gallery/options/<id>/`, so the steps below are the same apart from the notes marked *(Examples)*.

A scheduled Claude task runs this once a night (about 1:40 AM Chicago time). Each run adds ONE new sample design to the gallery and suggests small fixes, then opens a pull request. Leo merges it; the run never touches `main` directly.

## Each run

1. **Start fresh.** Fetch `origin/main` and make a new branch `claude/gallery-YYYY-MM-DD` from it.
2. **Read.** `gallery/options.json`, this file, `index.html`, `examples/index.html`, the newest 2 gallery option pages, and the open PRs on the repo (`gh api repos/leojerome108-lab/nodefront/pulls?state=open`). If an earlier loop PR is still open, build on top of nothing it touches and don't repeat its idea.
3. **Critique (short).** Write 3 to 5 bullets: what's weak about the newest option and about the main site, judged against Leo's rules below. Pick at most ONE small, safe fix to the Examples page (`examples/index.html`) or an earlier gallery option page (not the main site) and make it. Put the other main-site ideas in the PR description only.
4. **Pick a new option.** Rotate the type so the gallery stays balanced: count only entries with `source: "gallery"`, and use whichever of `layout`, `colors`, `feature`, `dashboard` has the fewest (ties: the one used longest ago). *(Examples)* Type `site` is reserved for the full example sites in `demos/`; never add or edit `site` entries or any entry with `source: "demo"`. It must be clearly different from every existing entry (name, look and purpose). Aim it at the current target niches: restaurants and auto shops first, then barbers/salons, home services, shops.
5. **Build it** as one standalone page at `gallery/options/<id>/index.html`:
   - plain HTML/CSS/JS in one file, no libraries, no build step, no external calls except Google Fonts
   - yellow "Sample design" bar at the top naming the made-up business, linking to `/examples/` (text: "Nodefront examples")
   - `<meta name="robots" content="noindex">`
   - footer link `/?ask=<name>#contact` ("Ask for this on your site")
   - works on a phone (check at 390px wide) and looks good in the gallery's 1280px-wide preview (top ~880px)
   - only made-up businesses, people and numbers. No fake reviews, testimonials, star ratings, client logos or "trusted by" claims. No real business names.
6. **Add it** to the end of `options.json` with `id`, `name`, `type`, `date` (today, Chicago), `preview`, `description` (one or two plain sentences a shop owner understands), `fits`, `niches`, `source: "gallery"`. *(Examples)* `niches` is a list using only these keys, for the "For ..." business filter: `food`, `auto`, `beauty` (barbers, salons), `home` (home services), `shop` (shops, boutiques). The home page's "More ideas" strip shows the 3 newest gallery entries automatically, so no main-site edit is needed.
7. **Self-review, then fix.** Take screenshots with Playwright (desktop 1280 and phone 390) of the new page and of `/examples/` (and the "Try it" preview of the new option on desktop), look at them, and check: no console errors, `options.json` parses, text readable (contrast), nothing cut off, the rules in step 5. Fix what you find. Repeat once.
8. **Open the PR** to `main` titled `Gallery: <name>` with: what was added (plain words), the critique bullets, the one fix made, and main-site ideas for Leo to approve. Never merge it and never push to `main`.
9. **Notes.** Append one line to `gallery/loop-log.md`: date, option added, PR link.

## Leo's rules
- Nodefront: Chicago street-sign look, Archivo font, sign green `#0b5d3b`. Gallery options may use their own colors (that's the point) but the gallery page itself keeps the brand.
- Prices (don't change them): $349 build (up to 4 pages), $39/month, add-ons page $40, booking $49, Google profile cleanup $39, gallery $29.
- Plain words. Leo is a student and clients are small shop owners.
- Don't edit `demos/`, `mockup/` or the main `index.html` in a loop run; other work happens there. Suggest instead.
- Keep `/gallery/index.html` as the forwarding page to `/examples/`.
