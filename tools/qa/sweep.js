// node sweep.js URL... : sideways overflow, elements past the edge, dead #anchors, dead relative links, broken images
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const linkSeen = new Map();
  for (const url of process.argv.slice(2)) {
    for (const w of [1440, 1024, 768, 390, 320]) {
      const p = await b.newPage({ viewport: { width: w, height: w > 800 ? 900 : 760 } });
      await p.goto(url, { waitUntil: 'load' });
      await p.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 40)); } scrollTo(0, 0); });
      await p.waitForTimeout(400);
      const r = await p.evaluate(() => {
        const W = innerWidth, out = [];
        if (document.documentElement.scrollWidth > W + 1) out.push('SIDEWAYS SCROLL ' + document.documentElement.scrollWidth + '>' + W);
        const clipped = el => { for (let a = el.parentElement; a; a = a.parentElement) { const s = getComputedStyle(a); if (/(hidden|clip|auto|scroll)/.test(s.overflowX)) return true; } return false; };
        const wide = [];
        for (const el of document.querySelectorAll('body *')) {
          const q = el.getBoundingClientRect(); if (!q.width || !q.height) continue;
          if ((q.right > W + 1 || q.left < -1) && !clipped(el) && getComputedStyle(el).position !== 'fixed') wide.push(el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '') + ' ' + Math.round(q.left) + '..' + Math.round(q.right));
        }
        if (wide.length) out.push('PAST EDGE: ' + wide.slice(0, 4).join(' | '));
        for (const a of document.querySelectorAll('a[href^="#"]')) { const id = a.getAttribute('href').slice(1); if (id && !document.getElementById(id)) out.push('DEAD ANCHOR #' + id); }
        for (const i of document.querySelectorAll('img')) if (i.complete && !i.naturalWidth && i.getAttribute('loading') !== 'lazy') out.push('BROKEN IMG ' + i.getAttribute('src'));
        const links = [...document.querySelectorAll('a[href]')].map(a => a.href).filter(h => h.startsWith(location.origin) && !h.includes('#'));
        return { out: [...new Set(out)], links: [...new Set(links)] };
      });
      if (r.out.length) console.log(url.replace(/^http:\/\/[^/]+/, ''), w, '\n  ' + r.out.join('\n  '));
      for (const l of r.links) if (!linkSeen.has(l)) linkSeen.set(l, null);
      await p.close();
    }
  }
  const p = await b.newPage();
  for (const l of linkSeen.keys()) { const res = await p.request.get(l).catch(e => ({ status: () => 'ERR' })); if (res.status() >= 400 || res.status() === 'ERR') console.log('DEAD LINK', l, res.status()); }
  console.log('checked links:', linkSeen.size);
  await b.close();
})();
