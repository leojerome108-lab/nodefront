// usage: node errs.js URL... ; prints page errors, console errors and 4xx/5xx requests per page
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  for (const url of process.argv.slice(2)) for (const vp of [[1440,900],[390,844]]) {
    const p = await b.newPage({ viewport: { width: vp[0], height: vp[1] } });
    const out = [];
    p.on('pageerror', e => out.push('PAGEERROR ' + e.message));
    p.on('console', m => m.type() === 'error' && out.push('CONSOLE ' + m.text()));
    p.on('response', r => r.status() >= 400 && out.push(r.status() + ' ' + r.url()));
    await p.goto(url, { waitUntil: 'load' }).catch(e => out.push('GOTO ' + e.message));
    await p.mouse.wheel(0, 3000); await p.waitForTimeout(1500);
    await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await p.waitForTimeout(1500);
    console.log(url.replace('http://127.0.0.1:8765', ''), vp[0], out.length ? '\n  ' + [...new Set(out)].join('\n  ') : 'ok');
    await p.close();
  }
  await b.close();
})();
