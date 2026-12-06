# Nodefront

Website for Nodefront, Leo's web design business: simple, fast websites for Chicago small businesses.

Live at https://nodefront.com.co (GitHub Pages from `main`; the `CNAME` file holds the domain).

- `index.html`: the business site. The mockup form emails `CONTACT_EMAIL` (set near the bottom).
- `demos/barber/`, `demos/lawn/`: example sites for made-up businesses, labeled as examples.
- `demos/diner/`: restaurant example; its dashboard has a specials editor that saves to the browser and shows on the demo site.
- `demos/auto/`: auto shop example (Torque & Tread) with a noise checker, repair tracker and booking; dark dashboard with a live bay board.
- `demos/taqueria/`: taquería example (Cielo Rojo) with a taco builder and order-ahead cart; its dashboard's sold-out switches (localStorage `tcr-86`) and site orders (`tcr-orders`) connect the two pages in the same browser.
- `demos/*/dashboard/`: sample owner dashboards for those demos (all made-up data).
- `mockup/`: instant mockup builder for walk-in sales. Type a business's public info, get a themed homepage link to show or text them. Nothing is stored; it all lives in the link. Not linked from the site.
- `demos/assets/dash.js`, `dash.css`: the small chart kit the dashboards share (no libraries).
- `404.html`, `robots.txt`, `sitemap.xml`: not-found page and search engine files.
- Founder photo: add `leo.jpg` and swap the placeholder in the "Meet the founder" section (see the comment there).

Formerly "Greystone Web Co." at leojerome108-lab.github.io/greystone/.
