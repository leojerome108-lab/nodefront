---
name: high-end-site
description: Nodefront's process for building a client or demo website that looks high-end, from intake to launch. Use when starting, redesigning or polishing any real business site, or when Leo asks for "high end", "premium", "Apple-style" or "not AI slop".
---

# High-end site process (Nodefront)

Goal: a small Chicago business site that looks like it cost $5,000, built for $349.
What makes a site look cheap: stock or clip-art images, more than two fonts, crowded
sections, animation on everything, jank on phones, filler copy, template layouts.
What makes it look expensive: real photos, big calm type, lots of white space, one
accent colour, one memorable moment, and everything fast and steady on a phone.

Work through the steps in order. Do not skip step 1 or step 7.

## 1. Intake (before any code)
Get from the client, using `Nodefront/Sales/New client checklist and intake form.pdf`:
- 10 to 30 real photos: storefront, inside, owner/staff at work, the 5 best products or jobs.
  Phone photos are fine if taken in daylight, landscape, lens wiped. If they have none,
  book a 20-minute shoot yourself (or a local photographer) before building. Never fake it.
- Logo files (SVG or the biggest PNG they have), hours, address, phone, menu or price list,
  booking/ordering links, Google Business Profile link, 3 to 5 real reviews with names they OK.
- One sentence: "What do regulars love that a stranger wouldn't know?" That becomes the headline.
- Their 2 favourite competitor or "dream" sites, to learn their taste.

## 2. Pick the one idea
Write one line before designing: the single thing the site shows off (the steaming coffee,
the fade, the trompo, the engine bay). Every page decision serves that line.
Pick: one accent colour from their sign/logo, one hero object, one headline.

## 3. Type and layout
- Start from the shared system the demos use: `demos/assets/apple.css` (white, Inter / Inter Tight,
  `--accent`, `--pad`, `--r-l`, `--line`, `--mute`). Copy it into the client repo; set `--accent`.
- Max two font families. Headlines 48 to 96px desktop, tight letter-spacing (-0.02 to -0.03em).
  Body 17 to 19px, line length under 70 characters.
- One idea per section, big gaps between sections (clamp 80 to 160px). Left-align body text.
- Prices with `font-variant-numeric: tabular-nums`. Real hours table, real map link, tap-to-call.
- Copy: plain words in the owner's voice. Run the humanize-writing skill on all copy.
  No "elevate", "seamless", "unleash", no emoji, no made-up reviews or stats.

## 4. Images
- Real client photos first. Crop tight, consistent colour (same warmth on all), export
  WebP at 2x the shown size, `loading="lazy"` below the fold, `width`/`height` set.
- Only use stock for textures or backgrounds, and only from a paid licence or CC0 source.
  Never stock "people smiling at laptop" or AI-generated people or food.
- No clip art, no icon packs as decoration. Icons only where they help scanning (hours, phone).

## 5. The hero moment (3D or motion), only when it fits
Use the proven Nodefront method from the demo redesign, not live WebGL:
- Model or buy a realistic object (Blender, or a CC0/CC-BY model; credit CC-BY in the footer).
- Render a frame sequence in Blender: desktop `d/` and phone `m/` folders, `001.webp`...,
  plus `poster.webp` and `bounds.json` (object box per frame). Opaque render on a flat
  colour if there is smoke/steam (transparent film makes volumes grainy).
- Use enough frames that scrubbing looks smooth (the diner uses 216). Renders take hours on
  the cloud box; queue them by frame list so a reboot can resume.
- Drop in `demos/assets/show.js` and a `<section class="show" data-show=".../seq/NAME/"
  data-count=N data-fit data-lift data-fit-m data-lift-m>` with text beats
  `<div class="beat top|left|right" data-beat="start,end">`. Optional `data-intro=".22"` plays
  the opening frames on load. Copy the markup from `demos/diner/index.html`.
- Reduced motion or no JS must show the poster plus stacked text. Preload frame 001 only.
- Everything else on the page: small fades/rises on scroll at most, 200 to 400ms, ease-out.
  No bouncing, no typing effects, no cursor followers, no parallax on text.
  Check motion with the emil-design-eng and animation-performance skills.
- If the client has no good hero object, skip 3D. A great full-bleed photo beats a weak render.

## 6. Build
- Start from the `client-template` repo; plain HTML/CSS/JS, no framework.
- Every page: title, meta description, Open Graph image, LocalBusiness JSON-LD with real
  hours and address, favicon from their logo.
- Contact: tap-to-call, tap-to-text, map link, booking/order button visible without scrolling on phones.

## 7. QA (must pass before showing the client)
Run with Playwright (pre-installed) at 390x844 (phone), 768x1024 and 1440x900:
- Screenshot every page at each size and look at them. Nothing overlaps, no sideways scroll,
  text never sits on top of the hero object, buttons at least 44px tall.
- Scroll the hero on the phone size: smooth, no blank frames, no layout jump.
- Design scanner: `sh .claude/skills/impeccable/scripts/impeccable detect <page>.html`
  (fallback `npx -y impeccable detect`). Fix every finding or write down why not.
- Lighthouse mobile (`npx -y lighthouse <url> --chrome-flags="--headless --no-sandbox"`
  with Chrome at /opt/pw-browsers/chromium): Performance 90+, Accessibility 95+.
- Colour contrast passes (4.5:1 body text). All images have alt text. Links all work.
- Read every line of copy once out loud: real facts only, no typos, no placeholder text.

## 8. Launch
Follow `Nodefront/Websites/Client site launch checklist.md` (Cloudflare Pages, domain, email,
Google Business Profile link). Send the client phone screenshots, not a desktop link.

## Quick "does it look high-end?" test
Show the phone screenshot for 5 seconds to someone who doesn't know the business.
They should name what the business sells and say it looks "legit" or "expensive".
If they mention a template, an animation glitch, or can't tell what it is, fix that first.
