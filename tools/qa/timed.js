// node timed.js URL OUT WxH showFraction ms,ms,...  -> screenshots at times after scrolling into the show
const { chromium } = require('playwright');
(async () => {
  const [url, out, size, frac, times] = process.argv.slice(2);
  const [w, h] = size.split('x').map(Number);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: w, height: h } });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
  await p.goto(url, { waitUntil: 'load' }); await p.waitForTimeout(4500);
  await p.evaluate(f => { const el = document.querySelector('.show'); scrollTo(0, el.offsetTop + f * (el.offsetHeight - innerHeight)); }, +frac);
  const t0 = Date.now(); let i = 0;
  for (const t of times.split(',').map(Number)) { const d = t - (Date.now() - t0); if (d > 0) await p.waitForTimeout(d); await p.screenshot({ path: `${out}-${i++}.png` }); }
  console.log('errors:', errs.length, errs.slice(0, 3).map(e => e.slice(0, 90)));
  await b.close();
})();
