// Gate for the Hollow Night's time-power looks (game/src/fight/timefx.ts + the time block in look.ts).
// For FREEZE, REWIND, DYING (slow motion) and LOOP: the power must change the frame within 2 frames of its trigger
// (measured against the same frame rendered with the time effects bypassed), the frame must be back to normal within
// 1 s of the power's end (no time effect live, bypass diff ~0), the cost of the time pass is measured (ms per frame,
// active vs bypassed, same frame), and the page must log no errors.
//   node tools/game/gate_timefx.mjs [port=5173] [WxH=390x844]
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const port = process.argv[2] ?? '5173', [W, H] = (process.argv[3] ?? '390x844').split('x').map(Number);
const Q = 'view=world&ch=f1&time=dusk&echo=0&scatter=0&blades=0&litter=0&reeds=0&csm=0&water=0&nostory&shot';
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 }); const errs = [];
p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
await p.goto(`http://localhost:${port}/?${Q}`); await p.waitForFunction(() => window.__ready && window.__f1, null, { timeout: 300000 });
await p.evaluate(() => {
  const real = performance.now.bind(performance); let T = real(); performance.now = () => T;   // fixed-step clock
  const frame = async () => { const n = window.__frames; while (window.__frames === n) await new Promise((r) => setTimeout(r, 10)); };
  const f = window.__f1, tf = window.__timefx, cv = document.querySelector('canvas'), c2 = document.createElement('canvas'); c2.width = 96; c2.height = Math.round(96 * cv.height / cv.width); const g = c2.getContext('2d', { willReadFrequently: true });
  const grab = () => { g.drawImage(cv, 0, 0, c2.width, c2.height); return g.getImageData(0, 0, c2.width, c2.height).data; };
  const render = (sc = window.__scene) => { tf.look.frame = 0; tf.look.render(sc, f.camera); };   // fixed grain seed: frames compare exactly
  const empty = new window.__scene.constructor();
  // the effect's own visible change on this exact frame: fraction of pixels moved > 12/255, and the mean change
  const fxDiff = () => { tf.look.time.bypass = true; render(); const a = grab(); tf.look.time.bypass = false; render(); const z = grab(); let n = 0, s = 0;
    for (let i = 0; i < a.length; i += 4) { const d = (Math.abs(a[i] - z[i]) + Math.abs(a[i + 1] - z[i + 1]) + Math.abs(a[i + 2] - z[i + 2])) / 3; s += d; if (d > 12) n++; } return { frac: n / (a.length / 4), mean: s / (a.length / 4) }; };
  // cost of the time pass itself: the Look's passes over an empty scene (the world's own draw cost left out), active vs bypassed
  const sync = () => { const gl = tf.look.renderer.getContext(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); };
  const bench = (n = 4) => { const one = (by) => { tf.look.time.bypass = by; render(empty); sync(); const t0 = real(); for (let i = 0; i < n; i++) render(empty); sync(); return (real() - t0) / n; };
    one(false); const off = one(true), on = one(false); tf.look.time.bypass = false; render(); return { off: +off.toFixed(1), on: +on.toFixed(1), cost: +(on - off).toFixed(1) }; };
  const setup = (d) => { for (let t = 0; t < 3.2; t += 0.05) f.update(0.05); f.hp = 100; f.rewindCharge = 1; f.freezeCd = 0;
    const P = f.pos, yaw = f.ctl.yaw, fx = -Math.sin(yaw), fz = -Math.cos(yaw);
    f.units.forEach((u) => { u.root.position.x += 200; }); for (let i = 0; i < 40; i++) { P.x += 0.07 * Math.cos(yaw); P.z -= 0.07 * Math.sin(yaw); f.update(0.05); } f.hp = 100;
    f.units.forEach((u, i) => { if (i === 0) { u.root.position.set(P.x + fx * d, 0, P.z + fz * d); u.root.position.y = window.__terrain.heightAt(u.root.position.x, u.root.position.z); u.state = 'chase'; u.st = 0; u.frozen = 0; u.u.uCut.value = 0; u.root.visible = true; u.root.rotation.y = Math.atan2(P.x - u.root.position.x, P.z - u.root.position.z); } });
    for (let i = 0; i < 4; i++) f.update(0.02); };
  // fight.ts at 368b3b22 pushes an Echo with unit null and startWave then reads its .root (a crash on any loop with a
  // recorded life): shimmed here so the gate tests the look, and reported as shimmed
  const push = f.echoes.push; window.__shim = 0; const shim = () => { f.echoes.push = function (e) { if (!e.unit) { e.unit = { root: {} }; window.__shim++; } return Array.prototype.push.call(this, e); }; };
  const upd = f.update.bind(f); f.update = (dt) => { if (f.echoes.push === push || f.echoes.push === Array.prototype.push) shim(); return upd(dt); };
  window.__g = { adv: async (s) => { T += s * 1000; await frame(); }, fxDiff, bench, setup, f, tf };
});
const run = (js) => p.evaluate(js);
const adv = async (s, n = 1) => { for (let i = 0; i < n; i++) await run(`window.__g.adv(${s})`); };
const res = {}; let ok = true;
async function check(name, trigger, endWhen, extra = async () => {}) {
  await run(`(async () => { window.__g.setup(${name === 'freeze' ? 3.2 : 2.4}); await window.__g.adv(0.02); await window.__g.adv(0.02); })()`);
  await run(trigger); await adv(1 / 30, 2);
  const on = await run('window.__g.fxDiff()'); const cost = await run('window.__g.bench()');
  await extra();
  let w = 0; while (!(await run(endWhen)) && w++ < 80) await adv(0.05);
  const tEnd = await run('window.__g.f.t'); await adv(0.1, 10);
  const st = await run('window.__g.tf.state()'); const after = await run('window.__g.fxDiff()');
  const r = { change2f: on, cost, after1s: after, liveAfter: st.active || st.on > 0, endedAt: +tEnd.toFixed(2) };
  r.pass = on.mean >= 0.4 && on.frac >= 0.0005 && !r.liveAfter && after.mean < 0.05 && after.frac < 0.0002; ok &&= r.pass; res[name] = r;
  console.log(name.padEnd(7), r.pass ? 'PASS' : 'FAIL', `changed ${(on.frac * 100).toFixed(1)}% of px (mean ${on.mean.toFixed(1)}) in 2 frames | Look passes ${cost.on} vs ${cost.off} ms bypassed = +${cost.cost} ms | 1 s after end: live=${r.liveAfter} changed ${(after.frac * 100).toFixed(2)}% (mean ${after.mean.toFixed(2)})`);
}
await check('freeze', `window.__g.f.freeze()`, `window.__g.f.units[0].frozen <= 0`, async () => { await run('window.__g.f.units[0].frozen = 0.05'); });
await check('rewind', `window.__g.f.rewind()`, `window.__g.f.rewinding < 0`);
await check('dying', `(() => { const f = window.__g.f; f.hurt(999, f.units[0].root.position); })()`, `window.__g.f.dying < 0 && window.__g.f.rewinding < 0`, async () => { await adv(0.1, 3); await run('window.__g.f.rewind()'); });
await check('loop', `(() => { const f = window.__g.f; f.rewindCharge = 0; f.hurt(999, f.units[0].root.position); })()`, `window.__g.tf.state().loop[0] < 0`);
console.log('echo-null shim used:', await run('window.__shim'), '(fight.ts loop() bug, lead)');
console.log('console errors:', errs.length ? errs.slice(0, 5).join(' | ') : 'none'); ok &&= errs.length === 0;
console.log(ok ? 'GATE PASS' : 'GATE FAIL');
await b.close(); process.exit(ok ? 0 : 1);
