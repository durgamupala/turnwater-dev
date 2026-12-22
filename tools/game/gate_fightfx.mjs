// Gate for the Hollow Night hit effects (game/src/fight/fightfx.ts), iPhone size. Drives the real fight (fight.ts) with
// the page loop held (__ffx.manual; __ffx.step advances fight + effects together): stages a Hollow in front of you and
// strikes it (f_hit), two at once (heavy), kills one (f_kill), freezes and shatters one (f_shatter), lets one land a blow
// on you (f_hurt) and lets one take the ember (f_snatch). For each: effect pixels on screen within 2 frames (the frame
// with effects vs the same frame with them hidden), and 2.5 s later nothing left (no live particles or shards, no
// no effect mesh drawn, light out, no screen overlay). Then a stress burst (12 kills + 12 shatters + 30 hits in one frame) must stay under the
// particle budget (< 3000 live) and 3 effect meshes + 1 light. No page errors, no console errors.
// Needs the dev server: cd game && npx vite --port 5181   then   node tools/game/gate_fightfx.mjs [port]
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const port = process.argv[2] ?? '5181';
const Q = 'view=world&ch=f1&time=dusk&echo=0&scatter=0&blades=0&litter=0&reeds=0&csm=0&water=0&nostory&shot';
const lib = `window.__fl = {
  async boot() { for (let i = 0; i < 600 && !(window.__ffx && window.__f1); i++) await new Promise((r) => setTimeout(r, 200)); __ffx.manual = true; window.__ev = []; addEventListener('tw:fx', (e) => __ev.push(e.detail.id));
    for (let i = 0; i < 140 && __f1.units.filter((u) => u.state !== 'spawn').length < 2; i++) __ffx.step(0.05); return __f1.units.length; },
  run(sec, dt = 1 / 60) { for (let t = 0; t < sec - 1e-6; t += dt) __ffx.step(dt); },
  fwd() { const y = __f1.ctl.yaw; return [-Math.sin(y), -Math.cos(y)]; },
  park(u, x, z) { u.state = 'recover'; u.st = -1e4; u.vel.set(0, 0); u.root.position.set(x, __f1.terrain.heightAt(x, z), z); u.root.rotation.y = Math.atan2(__f1.pos.x - x, __f1.pos.z - z); u.frozen = 0; u.u.uIce.value = 0; u.u.uCut.value = 0; u.root.visible = true; },
  stage(d = 1.75, side = 0.45) { const f = __f1, [fx, fz] = this.fwd(); const all = f.units.filter((u) => u.state !== 'spawn' && u.state !== 'dying');
    all.forEach((u, i) => { if (i) this.park(u, f.pos.x - fx * 40 + i * 3, f.pos.z - fz * 40); });
    const u = all[0]; this.park(u, f.pos.x + fx * d - fz * side, f.pos.z + fz * d + fx * side); u.hp = 9; return u; },
  stage2(d = 1.7) { const u = this.stage(d, 0.42), f = __f1, [fx, fz] = this.fwd(); const v = f.units.filter((x) => x !== u && x.state !== 'spawn' && x.state !== 'dying')[0]; this.park(v, f.pos.x + fx * d + fz * 0.38, f.pos.z + fz * d - fx * 0.38); v.hp = 9; return [u, v]; },
  to(id, max = 120) { for (let i = 0; i < max && !__ev.includes(id); i++) __ffx.step(1 / 60); return __ev.includes(id); },
  strike(id = 'f_hit') { __ev.length = 0; __f1.strike(); return this.to(id, 40); },
  settle() { const f = __f1, [fx, fz] = this.fwd(); f.units.forEach((u, i) => { if (u.state !== 'dead' && u.state !== 'dying' && u.state !== 'spawn' && u.st > -100) this.park(u, f.pos.x - fx * 40 + i * 3, f.pos.z - fz * 40); });
    if (f.emberBy) { f.emberBy.carrying = false; f.emberBy = null; f.ember.position.copy(f.emberHome); }
    this.run(2.5, 0.05); __f1.hp = 100; __ev.length = 0; },
  frame() { return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); },
  grab() { const c = document.querySelector('canvas'), w = c.width >> 1, h = c.height >> 1; const t = this.cv ??= document.createElement('canvas'); t.width = w; t.height = h;
    const x = t.getContext('2d', { willReadFrequently: true }); x.drawImage(c, 0, 0, w, h); return x.getImageData(0, 0, w, h).data; },
  /** pixels the effects change: this frame with them vs without */
  async fxPixels() { await this.frame(); const a = this.grab(); __ffx.hidden = true; await this.frame(); const b = this.grab(); __ffx.hidden = false; await this.frame(); const c = this.grab();
    // effect pixels: the same in both frames with effects (a, c), different without them (b); whatever moved on its own between frames is not counted
    const d = (x, y, i) => Math.max(Math.abs(x[i] - y[i]), Math.abs(x[i + 1] - y[i + 1]), Math.abs(x[i + 2] - y[i + 2]));
    let n = 0; for (let i = 0; i < a.length; i += 4) if (d(a, c, i) < 14 && d(a, b, i) > 24 && d(c, b, i) > 24) n++; return n; },
  overlay() { const c = document.querySelector('canvas'); const ed = __ffx.edge; return { edge: +(ed.style.opacity || 0), filter: c.style.filter || '' }; },
  live() { return { p: __ffx.liveParticles(), s: __ffx.liveShards() }; },
  drawn() { let n = 0; __ffx.group.traverse((o) => { if (o.isMesh && o.visible) n++; }); return { meshes: n, light: +__ffx.light.intensity.toFixed(4) }; },
};`;
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
const errs = []; p.on('pageerror', (e) => errs.push('ERR ' + e.message)); p.on('console', (m) => { if (m.type() === 'error' || /fightfx/.test(m.text())) errs.push(m.type() + ': ' + m.text()); });
await p.goto(`http://localhost:${port}/?${Q}`);
await p.waitForFunction(() => window.__ready, null, { timeout: 300000, polling: 1000 });
await p.evaluate(lib); await p.evaluate('__fl.boot()');
const ev = (s) => p.evaluate(`(async () => { ${s} })()`);
const res = {}; let ok = true; const fail = (m) => { ok = false; console.log('FAIL', m); };
const cases = [
  ['hit', `__fl.stage(); __fl.settle(); __fl.stage(); return __fl.strike();`],
  ['heavy', `__fl.settle(); __fl.stage2(); return __fl.strike();`],
  ['kill', `__fl.settle(); const u = __fl.stage(); u.hp = 1; return __fl.strike('f_kill');`],
  ['shatter', `__fl.settle(); const u = __fl.stage(); u.frozen = 3; __fl.run(0.25); u.hp = 1; return __fl.strike('f_shatter');`],
  ['hurt', `__fl.settle(); const u = __fl.stage(1.5, 0.5); u.state = 'windup'; u.st = 0.6; return __fl.to('f_hurt');`],
  ['snatch', `__fl.settle(); const f = __f1, e = f.emberHome; f.ctl.yaw = Math.atan2(-(e.x - f.pos.x), -(e.z - f.pos.z)); const u = __fl.stage(); __fl.park(u, e.x + 0.5, e.z + 0.3); u.state = 'grab'; u.st = 0.55; return __fl.to('f_snatch');`],
];
for (const [name, setup] of cases) {
  // the same staging before the event (camera given 6 frames to settle): what the frame does on its own
  const noise = await ev(`${setup.split('return')[0]} for (let i = 0; i < 6; i++) await __fl.frame(); return __fl.fxPixels()`);
  const fired = await ev(setup); if (!fired) { fail(`${name}: event never fired`); continue; }
  await ev('__fl.run(2 / 60)');   // two frames after the event
  const px = await ev('return __fl.fxPixels()'), ov = await ev('return __fl.overlay()'), live = await ev('return __fl.live()');
  // 2.5 s later: gone (a Snatcher still carrying the ember keeps a thin spark trail: drop it first)
  await ev(`if (__f1.emberBy) { __f1.emberBy.carrying = false; __f1.emberBy = null; __f1.ember.position.copy(__f1.emberHome); } __fl.run(2.5, 0.05)`);
  const px2 = await ev('return __fl.fxPixels()'), ov2 = await ev('return __fl.overlay()'), live2 = await ev('return __fl.live()'), dr2 = await ev('return __fl.drawn()');
  res[name] = { noise, px, ov, live, after: { px: px2, ov: ov2, live: live2, drawn: dr2 } };
  if (name === 'hurt') { if (!(ov.edge > 0.3 && /ffx-ca/.test(ov.filter))) fail(`hurt: no edge pulse / chromatic smear (${JSON.stringify(ov)})`); }
  else if (px < Math.max(150, 3 * noise)) fail(`${name}: only ${px} effect pixels 2 frames after the event`);
  // left over: nothing live, no effect mesh drawn, the light out, no overlay (pixels are reported, but what the page moves on its own between frames shows there too)
  if (live2.p || live2.s || dr2.meshes || dr2.light || ov2.edge > 0.01 || ov2.filter) fail(`${name}: left over after 2.5 s ${JSON.stringify({ live2, dr2, ov2 })}`);
}
// budget: everything at once
const stress = await ev(`let m = 0; const f = __f1; for (let i = 0; i < 12; i++) { const x = f.pos.x + Math.sin(i) * 3, z = f.pos.z + Math.cos(i) * 3, y = f.terrain.heightAt(x, z);
    dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'f_kill', x, y, z } })); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'f_shatter', x, y, z } })); }
  for (let i = 0; i < 30; i++) dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'f_hit', x: 0, y: 0, z: 0, n: 2 } }));
  for (let i = 0; i < 40; i++) { __ffx.step(1 / 60); const l = __fl.live(); m = Math.max(m, l.p + l.s); }
  const meshes = []; __ffx.group.traverse((o) => { if (o.isMesh) meshes.push(o.type); }); const lights = []; __ffx.group.traverse((o) => { if (o.isLight) lights.push(o.type); });
  return { maxLive: m, meshes: meshes.length, lights: lights.length };`);
res.stress = stress;
if (stress.maxLive >= 3000) fail(`budget: ${stress.maxLive} live`); if (stress.meshes > 3 || stress.lights > 1) fail(`draw budget: ${stress.meshes} meshes, ${stress.lights} lights`);
await ev('__fl.run(3, 0.05)'); const end = await ev('return __fl.live()'); if (end.p || end.s) fail(`stress left ${JSON.stringify(end)}`);
if (errs.length) fail('console: ' + errs.slice(0, 5).join(' | '));
console.log(JSON.stringify(res));
console.log(ok ? 'PASS gate_fightfx' : 'FAIL gate_fightfx');
await b.close(); process.exit(ok ? 0 : 1);
