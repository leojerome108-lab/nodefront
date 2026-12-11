// Records scroll-driven segments of pages as PNG frames for an Instagram Reel (1080x1920), on a controlled clock,
// so an entrance that plays by itself is captured at a true 30 fps however slow the screenshots are.
// usage: node reel2.js OUTDIR SEGMENTS.json   (segment: {url, from, to, sec, hold, wait, label, intro})
const { chromium } = require('playwright');
const fs = require('fs');
const [out, segFile] = process.argv.slice(2);
const segs = JSON.parse(fs.readFileSync(segFile, 'utf8'));
const FPS = 30, STEP = 1000 / FPS;
const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  // 864 css px wide keeps the desktop-size frames and the stacked text layout
  const ctx = await browser.newContext({ viewport: { width: 864, height: 1536 }, deviceScaleFactor: 1.25 });
  let n = 0;
  const shot = async page => page.screenshot({ path: `${out}/${String(n++).padStart(5, '0')}.png` });
  for (const s of segs) {
    const page = await ctx.newPage();
    if (s.intro) { // only pages with an entrance run on the controlled clock; the rest play in real time as before
      await page.clock.install({ time: new Date('2026-12-11T15:00:00Z') });
      await page.clock.pauseAt(new Date('2026-12-11T15:00:01Z'));
    }
    const tick = ms => s.intro ? page.clock.runFor(ms) : page.waitForTimeout(ms);
    await page.goto(s.url, { waitUntil: 'load' });
    await new Promise(r => setTimeout(r, s.wait || 6000)); // real time: let every frame of the show arrive
    if (s.label) await page.evaluate(t => { // a fixed note so every demo clip reads as an example
      const d = document.createElement('div'); d.textContent = t;
      d.style.cssText = 'position:fixed;left:50%;bottom:36px;transform:translateX(-50%);z-index:99;padding:12px 20px;border-radius:980px;background:rgba(29,29,31,.86);color:#fff;font:500 17px/1 Inter,system-ui,sans-serif;white-space:nowrap';
      document.body.append(d); document.querySelectorAll('.sticky').forEach(e => e.style.display = 'none');
    }, s.label);
    const geo = await page.evaluate(() => { const el = document.querySelector('.show'); return { top: el.offsetTop, h: el.offsetHeight, vh: innerHeight }; });
    const span = geo.h - geo.vh;
    await page.evaluate(y => window.scrollTo({ top: y, behavior: 'instant' }), Math.round(geo.top + s.from * span));
    await tick(900);
    for (let i = 0; i < Math.round((s.intro || 0) * FPS); i++) { await shot(page); await page.clock.runFor(STEP); }
    const frames = Math.round(s.sec * FPS), hold = Math.round((s.hold || 0) * FPS);
    for (let i = 0; i < frames + hold; i++) {
      const t = Math.min(1, i / Math.max(1, frames - 1));
      const p = s.from + (s.to - s.from) * ease(t);
      await page.evaluate(y => window.scrollTo({ top: y, behavior: 'instant' }), Math.round(geo.top + p * span));
      await tick(60);
      await shot(page);
    }
    await page.close();
    console.log(s.url, 'total frames', n);
  }
  await browser.close();
})();
