// Gate for the Deadstill impact kinds (game/src/next/fxkit.ts through view.blast/clang/launched), iPhone size 390x844.
// Plays into a real battle, then holds the page loop and steps only the effects (particles, rings, pieces, light, screen
// flash) with a fixed dt, so every other pixel stays put. For each blast kind at a typical hit point, and again for every
// kind at size 5 close in (the worst case): effect pixels on screen within 2 frames (this frame vs the same frame before
// the blast); the effect covers < 25% of the frame at 0.3 s and < 10% at 1.0 s; the target ring drawn over the hit still
// shows; clang and launch kick draw. Then draw calls and triangles in play, with all of it going off at once, stay under
// budget (< 130 calls, or at most 1 more than the same burst in the default look: the battle alone is already ~139; < 0.7 M triangles). No page or console errors.
//   cd game && npx vite --port 5187     then     node tools/game/gate_blast.mjs [port] [--strips DIR] [--wide]
import { createRequire } from 'module';
import { execFileSync } from 'child_process';
import fs from 'fs';
const req = (() => { for (const f of [new URL('../../game/x.js', import.meta.url).pathname, '/opt/node-tools/x.js']) { try { createRequire(f).resolve('playwright'); return createRequire(f); } catch { /* next */ } } throw new Error('playwright not found'); })();
const { chromium } = req('playwright');
const args = process.argv.slice(2), port = args.find((a) => /^\d+$/.test(a)) ?? '5187', si = args.indexOf('--strips'), strips = si >= 0 ? args[si + 1] : null, wide = args.includes('--wide');
const W = wide ? 1920 : 390, H = wide ? 1080 : 844;
const TIMES = [0, 0.1, 0.3, 0.6, 1.0, 1.5];
const lib = `window.__gb = {
  hold() { const d = __d; d.cine.renderer.setAnimationLoop(null); this.view = d.view; this.fx = null; },
  step(dt) { const v = this.view, d = __d; v.puffs.update(dt); v.bits.update(dt); v.shards.update(dt); v.rings.update(dt); v.flashL.intensity *= Math.exp(-dt * 13); const h = d.cine.hit; h.x *= Math.exp(-dt * 7); h.y *= Math.exp(-dt * 8); h.z *= Math.exp(-dt * 2.6); h.w *= Math.exp(-dt * 14); v.shake = 0; },
  render() { return { ...__d.draw() }; },
  clean() { const v = this.view; v.puffs.clear(); v.rings.clear(); v.bits.clear(); v.shards.clear(); window.__fxkit?.clear(); v.flashL.intensity = 0; __d.cine.hit.set(0, 0, 0, 0); for (let i = 0; i < 4; i++) this.step(1 / 60); this.render(); },
  ring(p, on) { const s = __d.sim; __d.hud.draw({ show: 1, t: 1, panes: s.panes, gate: s.gate, refill: 1, call: '', stars: 0, left: s.left, across: 0.2, threats: on ? [{ p, eta: 2.4, size: 22 }] : [], stroke: null, end: null, hint: null }); },
  grab(which = 'gl') { const c = __d.cine.renderer.domElement, w = c.width, h = c.height, t = this.cv ??= document.createElement('canvas'); t.width = w; t.height = h; const x = t.getContext('2d', { willReadFrequently: true }); x.clearRect(0, 0, w, h); x.drawImage(c, 0, 0, w, h); if (which === 'all') x.drawImage(__d.hud.c, 0, 0, w, h); return x.getImageData(0, 0, w, h).data; },
  hudOnly() { const c = __d.cine.renderer.domElement, t = this.hv ??= document.createElement('canvas'); t.width = c.width; t.height = c.height; const x = t.getContext('2d', { willReadFrequently: true }); x.clearRect(0, 0, t.width, t.height); x.drawImage(__d.hud.c, 0, 0, t.width, t.height); return x.getImageData(0, 0, t.width, t.height).data; },
  diff(a, b) { let n = 0; for (let i = 0; i < a.length; i += 4) if (Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i + 1] - b[i + 1]), Math.abs(a[i + 2] - b[i + 2])) > 24) n++; return n / (a.length / 4); },
  /** ring pixels (HUD alpha > 200) that still show the ring's colour in the composite */
  ringSeen() { const hd = this.hudOnly(), all = this.grab('all'); let n = 0, ok = 0; for (let i = 0; i < hd.length; i += 4) if (hd[i + 3] > 200 && hd[i] + hd[i + 1] + hd[i + 2] > 300) { n++; if (Math.abs(all[i] - hd[i]) + Math.abs(all[i + 1] - hd[i + 1]) + Math.abs(all[i + 2] - hd[i + 2]) < 90) ok++; } return n ? ok / n : 0; },
  /** one case: blast, then the frames the strip wants; returns coverage per frame and the first two frames' pixels */
  run(c) { const T = __d.THREE, p = new T.Vector3(...c.p), dir = new T.Vector3(...(c.dir ?? [0, 1, 0])); this.clean(); this.ring(p, false); this.render(); const base = this.grab();
    const t0 = performance.now(); if (c.what === 'clang') this.view.clang(p); else if (c.what === 'kick') this.view.launched({ kind: c.mk ?? 'boulder', p, v: new T.Vector3(0, 30, -60), id: -1 }); else this.view.blast(p, c.size, dir, true, c.kind === 'default' ? undefined : c.kind); const ms = performance.now() - t0;
    const out = { ms: +ms.toFixed(2), f: [], cover: {}, planned: window.__fxkit ? { ...window.__fxkit.last } : null }; let t = 0;
    for (let f = 1; f <= 2; f++) { this.step(1 / 60); t += 1 / 60; this.render(); out.f.push(this.diff(this.grab(), base)); }
    return out; },
  /** go on to time T (seconds after the blast, fixed 1/60 steps); coverage there */
  to(T, at) { let t = at; while (t < T - 1e-6) { this.step(1 / 60); t += 1 / 60; } this.render(); return t; },
  cover(base) { return this.diff(this.grab(), base); },
};`;
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const pg = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const errs = []; pg.on('pageerror', (e) => errs.push('ERR ' + e.message)); pg.on('console', (m) => { if (m.type() === 'error') errs.push('console: ' + m.text().slice(0, 300)); });
await pg.goto(`http://127.0.0.1:${port}/deadstill.html?shot&dpr=1`); await pg.waitForFunction(() => window.__ready, null, { timeout: 180000, polling: 500 });
await pg.evaluate(lib);
const ev = (s) => pg.evaluate(s);
// ---- budget: the battle as it plays, then the same battle with everything going off at once ----
await ev('__d.run(6)'); const info = (s) => ev(`(() => { ${s}; __d.frame(1/30); __d.frame(1/30); const i = __d.draw(); return { calls: i.calls, tris: i.triangles }; })()`);
const burst = (kinds) => `const v = __d.view, T = __d.THREE; for (const [k, x] of [['stone', -30], ['steel', -15], ['ground', 0], ['airship', 15], ['glass', 30], ['default', 45]]) v.blast(new T.Vector3(x, 1, -120), 3, new T.Vector3(0, 1, 0), true, ${kinds} && k !== 'default' ? k : undefined); v.clang(new T.Vector3(0, 12, -385)); v.launched({ kind: 'boulder', p: new T.Vector3(10, 0, -20), v: new T.Vector3(0, 30, -60), id: -2 })`;
const before = await info(''); const peakDef = await info(burst(false)); await info('__d.run(3)'); const peak = await info(burst(true));
const after = await info('__d.run(3)');
await ev('__gb.hold()');
const g = await ev('[__d.GATE.x, __d.GATE.y, __d.GATE.z]'), ship = await ev('(() => { const a = __d.sim.bodies.find((b) => b.kind === "airship"); return a ? [a.p.x, a.p.y - 4, a.p.z] : [-13, 52, -176]; })()'), pane = await ev('(() => { const p = __d.st.panes[7].position; return [p.x, p.y + 0.5, p.z]; })()');
const typical = [
  { name: 'default', kind: 'default', p: [0, 1, -100], size: 3 },
  { name: 'stone', kind: 'stone', p: [g[0] + 4, g[1] - 2, g[2] + 8], size: 4.6, dir: [0, 0.4, 1] },
  { name: 'steel', kind: 'steel', p: [-8, 3, -150], size: 2.5, dir: [0, 0.6, 0.4] },
  { name: 'ground', kind: 'ground', p: [10, 0, -120], size: 2.5 },
  { name: 'airship', kind: 'airship', p: ship, size: 5 },
  { name: 'glass', kind: 'glass', p: pane, size: 2 },
];
const worst = ['stone', 'steel', 'ground', 'airship', 'glass'].map((k) => ({ name: k + '_close5', kind: k, p: [6, 1, -32], size: 5 }));
const extra = [{ name: 'clang_far', what: 'clang', p: [0, 12, -385] }, { name: 'clang_near', what: 'clang', p: [6, 4, -40] }, { name: 'kick', what: 'kick', p: [10, 0, -20] }, { name: 'kick_train', what: 'kick', mk: 'train', p: [3, 1, -62] }];
let ok = true; const fail = (m) => { ok = false; console.log('FAIL', m); }; const res = {};
if (strips) fs.mkdirSync(strips, { recursive: true });
for (const c of [...typical, ...worst, ...extra]) {
  const r = await ev(`__gb.run(${JSON.stringify(c)})`); const shots = [];
  // coverage frames: replay the case to each checkpoint (the base frame is re-taken by run())
  const row = await ev(`(() => { const c = ${JSON.stringify(c)}, T = __d.THREE, p = new T.Vector3(...c.p), dir = new T.Vector3(...(c.dir ?? [0, 1, 0])); __gb.clean(); __gb.ring(p, false); __gb.render(); const base = __gb.grab();
    if (c.what === 'clang') __gb.view.clang(p); else if (c.what === 'kick') __gb.view.launched({ kind: c.mk ?? 'boulder', p, v: new T.Vector3(0, 30, -60), id: -1 }); else __gb.view.blast(p, c.size, dir, true, c.kind === 'default' ? undefined : c.kind);
    const out = []; let t = 0; for (const T2 of ${JSON.stringify(TIMES)}) { t = __gb.to(Math.max(T2, 1 / 60), t); out.push(+__gb.cover(base).toFixed(4)); } __gb.ring(p, true); const ring = +__gb.ringSeen().toFixed(3); __gb.ring(p, false); return { out, ring }; })()`);
  res[c.name] = { first2: r.f.map((x) => +x.toFixed(4)), cover: Object.fromEntries(TIMES.map((t, i) => [t, row.out[i]])), ring: row.ring, ms: r.ms, plan: r.planned && c.kind && c.kind !== 'default' ? { c03: +r.planned.cover1.toFixed(3), c10: +r.planned.cover2.toFixed(3), s03: +r.planned.scale1.toFixed(2), s10: +r.planned.scale2.toFixed(2), n: r.planned.puffs, pieces: r.planned.pieces } : undefined };
  const R = res[c.name]; console.log(c.name.padEnd(15), JSON.stringify(R));
  if (Math.max(...R.first2) < 0.0015) fail(`${c.name}: nothing on screen in the first 2 frames (${R.first2})`);
  if (c.kind !== 'default') { if (R.cover[0.3] >= 0.25) fail(`${c.name}: covers ${(R.cover[0.3] * 100).toFixed(1)}% at 0.3 s`); if (R.cover[1] >= 0.1) fail(`${c.name}: covers ${(R.cover[1] * 100).toFixed(1)}% at 1.0 s`); }
  if (R.ring < 0.95) fail(`${c.name}: target ring shows on only ${(R.ring * 100).toFixed(0)}% of its pixels`);
  if (strips && (c.kind || c.what) && !c.name.includes('close')) { // photograph the strip with the target ring drawn over the hit
    await ev(`(() => { const c = ${JSON.stringify(c)}, T = __d.THREE, p = new T.Vector3(...c.p), dir = new T.Vector3(...(c.dir ?? [0, 1, 0])); __gb.clean(); window.__p = p; window.__q = p.clone().add(new T.Vector3(p.distanceTo(__d.cam.position) * 0.1, p.distanceTo(__d.cam.position) * 0.07, 0)); window.__scr = __d.hud.at(p); if (c.what === 'clang') __gb.view.clang(p); else if (c.what === 'kick') __gb.view.launched({ kind: c.mk ?? 'boulder', p, v: new T.Vector3(0, 30, -60), id: -1 }); else __gb.view.blast(p, c.size, dir, true, c.kind === 'default' ? undefined : c.kind); window.__t = 0; })()`);
    for (const T2 of TIMES) { await ev(`(() => { window.__t = __gb.to(Math.max(${T2}, 1 / 60), window.__t); __gb.ring(window.__q, true); })()`); const f = `${strips}/${c.name}${wide ? '_wide' : ''}_${String(T2.toFixed(1)).replace('.', 'p')}.jpg`; await pg.screenshot({ path: f, type: 'jpeg', quality: 86 }); shots.push(f); }
    const scr = await ev('[window.__scr.x, window.__scr.y]'); fs.writeFileSync(`${strips}/${c.name}${wide ? '_wide' : ''}_at.json`, JSON.stringify(scr));
    if (fs.existsSync('/usr/bin/python3')) try { execFileSync('python3', ['-I', '-c', `import sys\nfrom PIL import Image, ImageDraw\nfs=sys.argv[2:]; ims=[Image.open(f) for f in fs]; w,h=ims[0].size; s=Image.new('RGB',(w*len(ims),h+28),(10,12,16)); d=ImageDraw.Draw(s)\nfor i,(im,t) in enumerate(zip(ims,${JSON.stringify(TIMES)})): s.paste(im,(i*w,28)); d.text((i*w+8,7),sys.argv[1]+'  t=%.1f s'%t,fill=(230,230,230))\ns.save(sys.argv[1+0] and fs[0].rsplit('_',1)[0]+'_sheet.jpg',quality=85)`, c.name, ...shots]); } catch (e) { console.log('sheet failed', e.message.slice(0, 200)); }
  }
}
const extraCalls = peak.calls - peakDef.calls;
console.log('budget', JSON.stringify({ battle: before, burstAllDefault: peakDef, burstKinds: peak, after, extraCalls }));
// the battle alone is already ~139 calls (look thread); the kinds may add at most the one pieces mesh over the same burst done the old way
if (!(peak.calls < 130 || extraCalls <= 1)) fail(`draw calls ${peak.calls} vs ${peakDef.calls} for the same burst in the default look`); if (peak.tris >= 7e5) fail(`triangles ${peak.tris}`);
if (errs.length) fail('errors: ' + errs.slice(0, 5).join(' | '));
await b.close(); console.log(ok ? 'PASS gate_blast' : 'FAIL gate_blast'); process.exit(ok ? 0 : 1);
