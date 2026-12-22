// Drives BANNERFALL with real touch input; a simple "thumb" policy chooses drag directions. Freezes the world for each shot.
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const OUT = process.argv[2] || '/tmp/bft/shots2/', PRE = process.env.PRE || 'r2_';
const fs = require('fs'); fs.mkdirSync(OUT, { recursive: true });
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  const errs = [];
  p.on('console', m => { if (m.type() === 'error') { errs.push(m.text()); console.log('CONSOLE', m.text()); } });
  p.on('pageerror', e => { errs.push(e.message); console.log('PAGEERR', e.message); });
  await p.goto('http://localhost:4190/?step=' + (process.env.STEP || 4));
  await p.waitForFunction(() => window.G && G.frames > 3, null, { timeout: 120000 });
  await p.waitForTimeout(2500);
  const cdp = await ctx.newCDPSession(p);
  const info = () => p.evaluate(() => `t=${G.t.toFixed(2)} n=${G.armies[0].n} drawn=${G.units} fps=${G.fps.toFixed(1)}`);
  const shot = async (name) => { await p.screenshot({ path: OUT + PRE + name, type: 'jpeg', quality: 84 }); console.log('shot', name, await info()); };
  await shot('00_start.jpg');
  const touch = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y, id: 1 }] });
  const X0 = 195, Y0 = 640;
  await touch('touchStart', X0, Y0); let down = true;
  const marks = [[3, '01_t03.jpg'], [30, '04_t30.jpg'], [75, '05_t75_fog.jpg']];
  let lastR = true, lx = 9, lz = 9, mi = 0, lastLog = 0, clashShot = false, choiceShot = false;
  await p.evaluate((m) => { G.snapAt = m; G.snapClash = true; }, marks[0][0]);
  for (let it = 0; it < 8000; it++) {
    const s = await p.evaluate(() => {
      const P = G.armies[0]; if (G.over || !P.alive) return { over: true, t: G.t };
      const choice = document.getElementById('choice').classList.contains('show');
      let tx = 0, tz = 0, best = 1e9, hold = false, why = 'vill';
      if (G.fogR < 200 && Math.hypot(P.x, P.z) > G.fogR * 0.6) { const l = Math.hypot(P.x, P.z) || 1; return { t: G.t, dx: -P.x / l, dz: -P.z / l, hold: l < 3, why: 'fog', n: P.n, freeze: G.freeze, choice, clashT: G.clashT }; }
      for (const A of G.armies) { if (A === P || !A.alive) continue; const d = Math.hypot(A.x - P.x, A.z - P.z);
        if (A.n > P.n * 1.2 + 3 && d < 22) { tx = P.x + (P.x - A.x) - P.x * 0.3; tz = P.z + (P.z - A.z) - P.z * 0.3; best = -1; why = 'flee ' + A.name; break; }
        if (A.n * 1.3 + 2 < P.n && d < 35 && d < best) { best = d; tx = A.x; tz = A.z; why = 'chase ' + A.name; } }
      if (best === 1e9 && P.n >= 18) for (const c of G.camps) { if (c.owner === 0) continue; const d = Math.hypot(c.x - P.x, c.z - P.z);
        if (d < 55 && d < best) { best = d; tx = c.x; tz = c.z; why = 'camp'; if (d < 3) hold = true; } }
      if (best === 1e9) { const v = G.nearVill(P.x, P.z); tx = v[0]; tz = v[1]; }
      const dx = tx - P.x, dz = tz - P.z, l = Math.hypot(dx, dz) || 1;
      return { t: G.t, dx: dx / l, dz: dz / l, hold: hold || l < 0.8, why, n: P.n, freeze: G.freeze, choice, clashT: G.clashT };
    });
    if (s.over) break;
    if (s.choice && !choiceShot) { choiceShot = true; if (down) { await touch('touchEnd'); down = false; } await p.evaluate(() => { G.norender = false; }); lastR = true; await p.waitForTimeout(1500); await shot('03_t20_choice.jpg');
      await p.tap(process.env.PICK === 'pike' ? '#cPike' : '#cMusket'); await p.waitForTimeout(200); continue; }
    if (s.freeze) {
      if (!clashShot && s.t < 15 && s.t - s.clashT < 0.5) { clashShot = true; await shot('02_clash.jpg'); }
      else if (mi < marks.length) { await shot(marks[mi][1]); mi++; }
      await p.evaluate((m) => { G.freeze = false; if (m) G.snapAt = m; }, mi < marks.length ? marks[mi][0] : 0);
      continue;
    }
    { const wantR = s.t < 6 || (s.t > 18.5 && s.t < 21) || (s.t > 28.5 && s.t < 31) || (s.t > 73 && s.t < 76) || s.t > 87.5; // draw only around the shots
      if (wantR !== lastR) { lastR = wantR; await p.evaluate((r) => { G.norender = !r; }, wantR); } }
    if (s.t - lastLog > 5) { lastLog = s.t; console.log(s.t.toFixed(1), s.why, s.n); }
    if (s.hold) { if (down) { await touch('touchEnd'); down = false; } }
    else {
      if (!down) { await touch('touchStart', X0, Y0); down = true; lx = 9; }
      if (Math.abs(s.dx - lx) + Math.abs(s.dz - lz) > 0.15) { lx = s.dx; lz = s.dz; await touch('touchMove', X0 + s.dx * 50, Y0 + s.dz * 50); }
    }
    await p.waitForTimeout(30);
  }
  await p.waitForTimeout(1500);
  await shot('06_end.jpg');
  const res = await p.evaluate(() => ({ log: G.log.join(' | '), place: G.place, t: G.t, text: document.getElementById('miss').textContent, armies: G.armies.map(a => a.name + ':' + a.n + (a.alive ? '' : 'x') + (a.weapon ? '/' + a.weapon[0] : '')).join(' ') }));
  console.log('RESULT', JSON.stringify(res), 'clashShot', clashShot);
  await p.tap('#again'); await p.waitForTimeout(1500);
  console.log('after restart', await p.evaluate(() => `over=${G.over} t=${G.t} n=${G.armies[0].n}`));
  console.log('errors', errs.length);
  await b.close();
})();
