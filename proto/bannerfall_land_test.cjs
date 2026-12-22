const { chromium } = require('/opt/node-tools/node_modules/playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await b.newContext({ viewport: { width: 844, height: 390 }, isMobile: true, hasTouch: true, deviceScaleFactor: 1 });
  const p = await ctx.newPage(); let errs = 0;
  p.on('pageerror', e => { errs++; console.log('PAGEERR', e.message); }); p.on('console', m => { if (m.type() === 'error') { errs++; console.log('CONSOLE', m.text()); } });
  await p.goto('http://localhost:4190/?step=4');
  await p.waitForFunction(() => window.G && G.frames > 3, null, { timeout: 120000 }); await p.waitForTimeout(1500);
  const cdp = await ctx.newCDPSession(p);
  const touch = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y, id: 1 }] });
  await touch('touchStart', 422, 300); await touch('touchMove', 422, 250);
  await p.evaluate(() => { G.snapAt = 7; });
  await p.waitForFunction(() => G.freeze, null, { timeout: 300000, polling: 500 });
  await p.screenshot({ path: process.argv[2], type: 'jpeg', quality: 84 });
  console.log('land shot', await p.evaluate(() => `t=${G.t.toFixed(1)} n=${G.armies[0].n}`), 'errors', errs);
  await b.close();
})();
