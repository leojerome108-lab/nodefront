// node elshot.js URL SELECTOR OUT WxH  -> screenshot of one element (scrolled into view, after 2.5 s)
const { chromium } = require('playwright');
(async () => {
  const [url, sel, out, size] = process.argv.slice(2);
  const [w, h] = size.split('x').map(Number);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: w, height: h } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(url, { waitUntil: 'load' });
  const el = await p.$(sel); await el.scrollIntoViewIfNeeded(); await p.waitForTimeout(2500);
  await el.screenshot({ path: out });
  console.log(out, 'errors:', errs.length);
  await b.close();
})();
