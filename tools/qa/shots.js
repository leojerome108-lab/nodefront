// usage: node shots.js URL OUTPREFIX WxH [fractions comma list] [scale]
const { chromium } = require('playwright');
(async () => {
  const [url, out, size, fr = '0,.1,.3,.5,.7,.9,1', scale = '1'] = process.argv.slice(2);
  const [w, h] = size.split('x').map(Number);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: +scale });
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  p.on('console', m => { if (m.type() === 'error' && !/404/.test(m.text())) errs.push(m.text()); });
  await p.goto(url, { waitUntil: 'networkidle' });
  await p.waitForTimeout(800);
  const show = await p.evaluate(() => {
    const s = document.querySelector('.show'); if (!s) return null;
    const r = s.getBoundingClientRect();
    return { top: r.top + scrollY, h: s.offsetHeight };
  });
  const fracs = fr.split(',').map(Number);
  let i = 0;
  for (const f of fracs) {
    let y;
    if (f <= 1 && show) y = show.top + f * Math.max(0, show.h - h);
    else y = f; // absolute px when > 1
    await p.evaluate(y => window.scrollTo({top: y, behavior: 'instant'}), y);
    await p.waitForTimeout(900);
    await p.screenshot({ path: `${out}-${String(i++).padStart(2, '0')}.png` });
  }
  if (process.env.FULL) {
    await p.evaluate(() => window.scrollTo({top: 0, behavior: 'instant'}));
    await p.screenshot({ path: `${out}-full.png`, fullPage: true });
  }
  console.log('errors:', errs.length ? errs.join(' | ') : 'none', 'show:', JSON.stringify(show), 'docH:', await p.evaluate(() => document.documentElement.scrollHeight));
  await b.close();
})();
