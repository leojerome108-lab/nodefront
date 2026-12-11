# Nodefront

Website for Nodefront, Leo's web design business: simple, fast websites for Chicago small businesses.

Live at https://nodefront.com.co (GitHub Pages from `main`; the `CNAME` file holds the domain).

- `index.html`: the business site. Motion (scroll reveals, section rail, how-it-works strip, hover previews) is at the end of its CSS and script and switches off for visitors who ask for reduced motion. The mockup form emails `CONTACT_EMAIL` (set near the bottom).
- `assets/stipple.js`: the hero logo, the node-dots mark made of separate stippled dots, cream on dark green (still fallback `assets/logo.png`). `assets/engrave.js` draws the demo shelf emblems. Brand mark `assets/mark.png`, favicon `assets/favicon.png`. Source and rebuild steps in `tools/bust/README.md`. The L map sits beside "Meet the founder".
- `demos/barber/`, `demos/diner/`, `demos/taqueria/`, `demos/auto/`: example sites for made-up businesses, labeled as examples.
- `demos/diner/`: restaurant example; its dashboard has a specials editor that saves to the browser and shows on the demo site.
- `demos/auto/`: auto shop example (Torque & Tread) with a noise checker, repair tracker and booking; dark dashboard with a live bay board.
- `demos/taqueria/`: taquería example (Cielo Rojo) with a taco builder and order-ahead cart; its dashboard's sold-out switches (localStorage `tcr-86`) and site orders (`tcr-orders`) connect the two pages in the same browser.
- `demos/*/dashboard/`: sample owner dashboards for those demos (all made-up data).
- `mockup/`: instant mockup builder for walk-in sales. Type a business's public info, get a themed homepage link to show or text them. Nothing is stored; it all lives in the link. Not linked from the site.
- `demos/assets/dash.js`, `dash.css`: the small chart kit the dashboards share (no libraries).
- `examples/`: one Examples page with the full example sites, their owner dashboards and the gallery's sample designs (filters by kind and by business, `?kind=` and `?biz=` in the link, and a "Try it" phone/computer preview). Cards come from `gallery/options.json`.
- `gallery/`: data and pages behind the Examples page. Each sample design is a page in `gallery/options/<id>/`. A nightly Claude task adds one per run by pull request (rules in `gallery/LOOP.md`, history in `gallery/loop-log.md`). `gallery/index.html` only forwards old links to `/examples/`. "Ask for this" links to `/?ask=<name>#contact`, which fills in the request.
- `barbershop-websites/`, `restaurant-websites/`, `auto-repair-websites/`, `home-service-websites/`, `areas/`: Google landing pages (one per kind of business, plus neighborhoods), styled by `assets/page.css`. Add new ones to `sitemap.xml`.
- `404.html`, `robots.txt`, `sitemap.xml`: not-found page and search engine files.
- Founder photo: add `leo.jpg` and swap the placeholder in the "Meet the founder" section (see the comment there).

Formerly "Greystone Web Co." at leojerome108-lab.github.io/greystone/.
