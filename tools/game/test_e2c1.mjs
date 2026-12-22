// Era II ch1 "The Long Road" playthrough at iPhone 14 size (swiftshader): story card -> the cut starts -> Hold stops it ->
// walk to each root and Hold until re-tied -> the wheel holds -> choose a road -> completion card. Fails on any page
// error, console error or __twErrors entry. Shots of each beat go to OUT (default /tmp/e2c1).
//   node tools/game/test_e2c1.mjs [base=http://localhost:5173/] [out] [hill|river]
import { createRequire } from 'module'; import fs from 'fs';
const { chromium, devices } = createRequire(import.meta.url)('playwright');
const [base = 'http://localhost:5173/', out = '/tmp/e2c1', pick = 'river'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const ctx = await b.newContext({ ...devices['iPhone 14'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 }); const p = await ctx.newPage();   // the full iPhone 14 screen (the device preset's viewport leaves out Safari's bars)
const errs = []; p.on('pageerror', (e) => errs.push('ERR ' + e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push('console ' + m.text()); });
const shot = async (n) => { await p.screenshot({ path: `${out}/${n}.png`, timeout: 240000 }); console.log('shot', n, ((Date.now() - T0) / 1000).toFixed(0) + 's'); };
const frames = async (n) => { const f0 = await p.evaluate(() => window.__frames ?? 0); await p.waitForFunction((f) => (window.__frames ?? 0) >= f, f0 + n, { timeout: 300000 }); };
const T0 = Date.now();
await p.goto(base + '?s=e2c1&q=0.35&e2home=30000&e2speed=3&e2fxslow&e2snap', { waitUntil: 'load' });
// the story card: tap through it (lines, then begin)
await p.waitForSelector('.fl', { timeout: 120000 }); await p.waitForTimeout(1500); await shot('0_story');
for (let i = 0; i < 4 && await p.$('.fl:not(#flEnd)'); i++) { await p.mouse.click(195, 420); await p.waitForTimeout(900); }
await p.waitForFunction(() => window.__ready && window.__e2, null, { timeout: 300000 });
await frames(3); await shot('1_open');
// let the cut start (2.6 s of world time), see the wheels go
await p.waitForFunction(() => window.__e2.cut > 0.42, null, { timeout: 300000 }); await shot('2_cut');
// Hold (the on-screen button) until the cut is held
const hold = await p.$('button:text-is("Hold")'); const hb = await hold.boundingBox();
await p.mouse.move(hb.x + hb.width / 2, hb.y + hb.height / 2); await p.mouse.down();
await p.waitForFunction(() => window.__e2.locked, null, { timeout: 300000 }); await frames(1); await shot('3_held'); await p.mouse.up();   // still holding: the frozen look
// each root: stand 3 m from it facing it, Hold until re-tied
for (const [i, name] of [[0, 'quern'], [1, 'dugout'], [2, 'hull']]) {
  await p.waitForFunction((i) => !!window.__e2.roots[i].model, i, { timeout: 300000 });
  await p.evaluate((i) => { const r = window.__e2.roots[i], P = window.__pos, C = window.__ctl; const f = i === 0 ? { x: r.pos.x + (r.pos.x - window.__camp0.x), z: r.pos.z + (r.pos.z - window.__camp0.z) } : window.__e2.plan.ford, dx = r.pos.x - f.x, dz = r.pos.z - f.z, dl = Math.hypot(dx, dz) || 1, D = i === 0 ? 3.4 : i === 2 ? 7.5 : 5.5; P.x = r.pos.x - dx / dl * D; P.z = r.pos.z - dz / dl * D;   /* the quern from outside the village (hearth behind it), the boats arriving from the ford */ C.yaw = Math.atan2(-(r.pos.x - P.x), -(r.pos.z - P.z)); C.pitch = i === 0 ? -0.34 : -0.2; }, i);
  await frames(3); await shot(`4_${i}_${name}_near`);
  // the tied beat from a step back and a little round, looking up a little so the thread of light rising from it reads
  await p.evaluate((i) => { const r = window.__e2.roots[i], P = window.__pos, C = window.__ctl; const dx = P.x - r.pos.x, dz = P.z - r.pos.z, a = Math.atan2(dz, dx) + 0.35, d = Math.hypot(dx, dz) * 1.25; P.x = r.pos.x + Math.cos(a) * d; P.z = r.pos.z + Math.sin(a) * d; C.yaw = Math.atan2(-(r.pos.x - P.x), -(r.pos.z - P.z)); C.pitch = i === 0 ? -0.16 : -0.06; }, i);
  await p.mouse.move(hb.x + hb.width / 2, hb.y + hb.height / 2); await p.mouse.down();
  await p.waitForFunction((i) => window.__e2.roots[i].tied, i, { timeout: 300000 }); await p.mouse.up();
  await frames(1); await shot(`4_${i}_${name}_tied`);
}
// back at the ford: the wheel holds, the choice comes up
// the chapter fades back to the ford by itself
await p.waitForFunction(() => window.__e2.atHome && window.__e2.cut > 0.15 && window.__e2.cut < 0.4, null, { timeout: 300000, polling: 50 }); await shot('5a_reforming');
await p.waitForFunction(() => window.__e2.restored, null, { timeout: 300000, polling: 50 }); await shot('5_restored');
await p.waitForSelector('button:has-text("OVER THE HILL")', { timeout: 120000 }); await shot('6_choice');
await p.click(`button:has-text("${pick === 'hill' ? 'OVER THE HILL' : 'DOWN TO THE RIVER'}")`, { noWaitAfter: true, timeout: 120000 });
await p.waitForFunction(() => window.__e2.rollT > 12, null, { timeout: 300000 }); await frames(6); await shot('7_roll');
await p.waitForFunction(() => window.__e2.endT < 0, null, { timeout: 300000, polling: 50 }); await shot(pick === 'river' ? '7b_at_boat' : '7b_climb');   // the road's end: the camera has caught up   // the cart arrived at the boat
await p.waitForSelector('#flEnd', { timeout: 300000 }); await p.waitForTimeout(1200); await shot('8_end');
const tw = await p.evaluate(() => ({ twErrors: window.__twErrors ?? [], choices: localStorage.getItem('tw.choices'), done: localStorage.getItem('tw.done') }));
errs.push(...tw.twErrors.map((e) => 'tw ' + e));
console.log(JSON.stringify({ ...tw, errs, secs: Math.round((Date.now() - T0) / 1000) }));
await b.close(); process.exit(errs.length ? 1 : 0);
