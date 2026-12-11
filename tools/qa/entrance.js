// node entrance.js URL OUTPREFIX WxH ms,ms,... [mobile]  -> screenshots at times after navigation start
const { chromium, devices } = require('playwright');
(async () => {
  const [url, out, size, times, mobile] = process.argv.slice(2);
  const [w, h] = size.split('x').map(Number);
  const b = await chromium.launch();
  const ctx = await b.newContext(mobile ? { ...devices['iPhone 13'] } : { viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
  const t0 = Date.now();
  await p.goto(url, { waitUntil: 'commit' });
  let i = 0;
  for (const t of times.split(',').map(Number)) {
    const wait = t - (Date.now() - t0); if (wait > 0) await p.waitForTimeout(wait);
    await p.screenshot({ path: `${out}-${String(i++).padStart(2, '0')}.png` });
  }
  console.log('errors:', errs.length ? errs.slice(0, 5) : 'none');
  await b.close();
})();
