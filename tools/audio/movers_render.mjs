// Renders the movers (game/src/audio/movers.ts) offline, the way a game drives them: node tools/audio/movers_render.mjs OUTDIR [BASE]
// Needs the Vite dev server for game/ (cd game && npx vite --port 5197). Imports Movers into a page on that origin and drives its public
// API through an OfflineAudioContext, one frame every 1/30 s (update for every mover, then tick).
//   scene.wav          the 90 s scene: a train approaches from 300 m, whistles, passes 10 m in front and leaves; an airship drones over
//                      all along; two biplanes dive past; the land-ship starts and grinds toward you; a wagon and two riders cross;
//                      a bicycle rides by and rings; a motorcar putters past
//   stem_<kind>.wav    the same scene with only that kind; stem_biplane0/1.wav each biplane alone
//   dry_<name>.wav     biplane0/1, car, train again with Movers.doppler = false (no travel delay): the reference the gate measures Doppler against
//   soak.wav           each kind alone for 24 s at 20 m (40 m for planes, 120 m for the airship), moving at its cruising speed but held
//                      in place: the loops' and grains' long-play test, and each kind's voice
//   events.wav         starts and stops: the train starts from standing (chuffs speed up), runs, brakes to a stop; the biplane's
//                      engine catches; the car is cranked; the land-ship clanks off; the wagon stops; the bicycle rings
//   drive.wav          throttle and state: a motorcar standing (revved, then held at a fast idle) then pulling away through its gears past
//                      you; a bicycle pedalling up and coasting away; the airship overhead at 60 m; the field gun pushed past at 6 m
//   ship.wav           the land-ship up close, as in the day-7 scene: it walks up from 66 m to 15 m (a step every 1.5 s), swings its arms,
//                      fires its cannon, loses a leg and goes down sliding on its belly, charges and fires the great gun, loses plates, breaks up
//   mute.wav           a train and a motorcar running, Movers.muted = true at 3 s, a whistle called at 4 s (must stay silent)
//   tests.json         live-context test: on a real AudioContext, 20 movers are added and removed every 0.1 s for 3 s (every loop and bed
//                      starting from silence, many times over), with the curve lead as shipped and with it at 0 (the old code): the
//                      exceptions thrown by tick are counted
//   scene.json         the script: each mover's path (sampled 30/s), the events, and Movers.log
// Math.random is seeded (SEED=n). 48 kHz stereo float WAV. ONLY=scene,stems,soak,events,drive,ship,mute,test to render a part.
import { createRequire } from 'module'; import fs from 'fs';
const req = createRequire(new URL('../../game/x.js', import.meta.url)); let pw; try { pw = req('playwright'); } catch { pw = createRequire('/opt/node-tools/node_modules/')('playwright'); }
const [out = '/tmp/movers_render', base = 'http://localhost:5197'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const SR = 48000, KINDS = ['train', 'biplane', 'airship', 'landship', 'fieldgun', 'wagon', 'horse', 'car', 'bicycle'];
// an event is a Mover event name, or a LandShip / FieldGun method as 'name:arg' (step:1, slide:1, charge:1.3, fire:0, tear:0.8, push:1.2)
const every = (a, b, dt, e) => { const r = []; for (let t = a; t < b - 1e-6; t += dt) r.push([+t.toFixed(3), e]); return r; };

// A mover in a script: kind, opts, from..to (s), a path as JS source of (t) => [x, y, z, throttle, extra], events [[t, name]].
// Velocity is the path's derivative (passed to update, as a game with physics would).
const line = (pc, v, tc) => `(t) => [${pc[0]} + ${v[0]} * (t - ${tc}), ${pc[1]} + ${v[1]} * (t - ${tc}), ${pc[2]} + ${v[2]} * (t - ${tc})]`;
const SCENE = { len: 90, movers: [
  { kind: 'train', opts: { cars: 6 }, from: 0, to: 46, path: line([0, 2.5, -10], [14, 0, 0], 21.43), thr: 0.8, events: [[8, 'whistle_long'], [15, 'whistle']] },
  { kind: 'airship', opts: {}, from: 0, to: 90, path: line([0, 150, -40], [4.4, 0, 0], 45), thr: 0.7, events: [] },
  { kind: 'biplane', opts: {}, from: 26, to: 44, path: line([0, 25, -30], [55, -12, 0], 33), thr: 1, dive: 1, events: [] },
  { kind: 'biplane', opts: {}, from: 31, to: 52, path: line([0, 40, -60], [-50, -10, 5], 41), thr: 0.9, dive: 0.6, events: [] },
  { kind: 'landship', opts: { start: true }, from: 40, to: 90, path: `(t) => [6, 2, t < 42 ? -200 : -200 + 3.5 * (t - 42)]`, thr: 0.85, events: every(42.8, 90, 1.5, 'step:1') },
  { kind: 'wagon', opts: { team: 2 }, from: 40, to: 72, path: line([0, 1, -12], [4, 0, 0], 56), events: [] },
  { kind: 'horse', opts: {}, from: 43, to: 65, path: line([0, 1.5, -18], [-7.5, 0, 0], 54), events: [] },
  { kind: 'horse', opts: {}, from: 43, to: 65, path: line([2, 1.5, -20], [-7.5, 0, 0], 54.3), events: [] },
  { kind: 'bicycle', opts: {}, from: 57, to: 81, path: line([0, 1, -4], [5, 0, 0], 69), pedalFn: `(t) => t < 70 ? 1 : 0`, events: [[67, 'bell']] },
  { kind: 'car', opts: {}, from: 71, to: 89, path: line([0, 0.8, -8], [-9, 0, 0], 78.7), thr: 0.6, events: [] },
] };
const SOAK_D = { biplane: 40, airship: 120 }, CRUISE = { train: 14, biplane: 45, airship: 6, landship: 3, wagon: 3.5, horse: 3.5, car: 9, bicycle: 5 };
CRUISE.fieldgun = 1.2;
// the soak: the land-ship walks (a step every 1.5 s, as in ship), the field gun is pushed
const SOAK = { len: KINDS.length * 24, movers: KINDS.map((k, i) => ({ kind: k, opts: {}, from: i * 24, to: i * 24 + 24, path: `(t) => [0, 1, ${-(SOAK_D[k] ?? 20)}]`, hold: CRUISE[k], thr: 0.7,
  events: k === 'landship' ? every(i * 24 + 0.5, i * 24 + 24, 1.5, 'step:1') : k === 'fieldgun' ? [[i * 24, 'push:1.2']] : [] })) };
// drive: the car stands at 20 m: idle 0-2 s, revved to full 2-4 s, held 4-5, back to idle by 6, a fast idle (throttle 0.2) 7-10; then it
// pulls away at 1 m/s^2 to 14 m/s through its gears (past you at 8 m at 16.3 s); the bicycle pedals up from 40 m and passes 5 m in front at
// 38 s, coasting from 39 s; the airship crosses overhead at 60 m; the field gun is pushed past 6 m in front at 1.2 m/s
const DRIVE = { len: 82, movers: [
  { kind: 'car', opts: {}, from: 0, to: 30, path: `(t) => { const u = Math.max(0, t - 10), x = u < 14 ? 0.5 * u * u : 98 + 14 * (u - 14); return [-20 + x, 0.8, -8]; }`,
    thrFn: `(t) => t < 2 ? 0 : t < 4 ? (t - 2) / 2 : t < 5 ? 1 : t < 6 ? 6 - t : t < 7 ? 0 : t < 10 ? 0.2 : 0.9`, events: [] },
  { kind: 'bicycle', opts: {}, from: 30, to: 48, path: line([0, 1, -5], [5, 0, 0], 38), pedalFn: `(t) => t < 39 ? 1 : 0`, events: [] },
  { kind: 'airship', opts: {}, from: 48, to: 64, path: line([0, 60, -4], [6, 0, 0], 56), thr: 0.7, events: [] },
  { kind: 'fieldgun', opts: {}, from: 64, to: 82, path: `(t) => [t < 65 ? -7.2 : -7.2 + 1.2 * Math.min(t - 65, 12), 0.8, -6]`, events: [[65, 'push:1.2'], [77, 'push:0']] },
] };
// ship: the land-ship walks up from 66 m to 15 m (0-30 s, a step every 1.5 s), swings its arms, fires its cannon, loses a leg (29 s) and goes
// down sliding (30-36 s), charges (1.3 s) and fires the great gun twice, loses plates and a funnel, and breaks up at 53 s
const SHIP = { len: 64, movers: [
  { kind: 'landship', opts: {}, from: 0, to: 64, thr: 0.85,
    path: `(t) => [4, 2, t < 30 ? -66 + 51 * t / 30 : t < 36 ? -15 + 0.6 * (t - 30) : -11.4]`,
    events: [...every(0.4, 29, 1.5, 'step:1'), [8, 'arm'], [11, 'fire:0'], [14, 'arm'], [19, 'fire:0'], [22.6, 'tear:0.3'], [29, 'tear:0.9'], [30, 'slide:1'], [36, 'slide:0'],
      [40, 'charge:1.3'], [41.3, 'fire:1'], [44, 'arm'], [47, 'charge:1.3'], [48.3, 'fire:1'], [50.5, 'tear:0.6'], [53, 'breakup']].sort((a, b) => a[0] - b[0]) },
] };
// events: the train from standing, up to 12 m/s over 16 s, then braking to a stop at 2 m/s^2
const EVENTS = { len: 64, movers: [
  { kind: 'train', opts: { cars: 4 }, from: 0, to: 30, path: `(t) => { const v = t < 2 ? 0 : t < 18 ? 0.75 * (t - 2) : t < 22 ? 12 : Math.max(0, 12 - 2 * (t - 22)); const x = t < 2 ? 0 : t < 18 ? 0.375 * (t - 2) ** 2 : t < 22 ? 96 + 12 * (t - 18) : 144 + 12 * Math.min(t - 22, 6) - Math.min(t - 22, 6) ** 2; return [-60 + x * 0.5, 2.5, -15]; }`, thr: 0.9, events: [[1, 'whistle']] },
  { kind: 'biplane', opts: { start: true }, from: 30, to: 40, path: `(t) => [0, 1, -25]`, hold: 0, thrFn: `(t) => t < 31 ? 0 : t < 35 ? 0.3 : 1`, events: [] },
  { kind: 'car', opts: { start: true }, from: 40, to: 46.5, path: `(t) => [3, 0.8, -8]`, hold: 0, thrFn: `(t) => t < 41 ? 0 : 0.2`, events: [] },
  { kind: 'landship', opts: { start: true }, from: 48, to: 56, path: `(t) => [0, 2, t < 49 ? -30 : -30 + 2 * (t - 49)]`, thr: 0.8, events: [] },
  { kind: 'wagon', opts: {}, from: 56, to: 62, path: `(t) => { const u = Math.min(1.5, Math.max(0, t - 59)); return [t < 59 ? -15 + 3 * (t - 56) : -6 + 3 * u - u * u, 1, -8]; }`, events: [] },
  { kind: 'bicycle', opts: {}, from: 60, to: 64, path: `(t) => [-6 + 4 * (t - 60), 1, -5]`, events: [[61, 'bell']] },
] };

const MUTE = { len: 6, muteAt: 3, movers: [
  { kind: 'train', opts: {}, from: 0, to: 6, path: line([-40, 2.5, -12], [12, 0, 0], 3.3), thr: 0.8, events: [[4, 'whistle']] },
  { kind: 'car', opts: {}, from: 0, to: 6, path: line([10, 0.8, -6], [-6, 0, 0], 1.7), thr: 0.6, events: [] },
] };
const b = await pw.chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }), p = await (await b.newContext()).newPage(), errs = [];
p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.text()); });
await p.addInitScript((seed) => { let s = seed; Math.random = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }, Number(process.env.SEED ?? 0x5eed11));
await p.goto(base + '/manifest.webmanifest');

const SEED = Number(process.env.SEED ?? 0x5eed11);
const render = (script, only, dry = false) => p.evaluate(async ({ SR, script, only, dry, SEED }) => {
  { let s = SEED; Math.random = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }   // every render from the same seed: a dry render has the very same grains
  const { Movers } = await import('/src/audio/movers.ts'); const T = script.len, c = new OfflineAudioContext(2, Math.ceil(T * SR), SR), mv = new Movers(); mv.doppler = !dry; mv.build(c, c.destination, '/'); await mv.loaded;
  const ms = script.movers.filter((m, i) => !only || m.kind === only || `${m.kind}#${script.movers.filter((q, j) => j < i && q.kind === m.kind).length}` === only).map((m) => ({ ...m, f: eval(m.path), tf: m.thrFn ? eval(m.thrFn) : null, pf: m.pedalFn ? eval(m.pedalFn) : null, h: null, ev: m.events.slice() }));
  const fire = (h, e) => { const [nm, arg] = e.split(':'); if (nm === 'push') h.gunPush(Number(arg)); else if (arg !== undefined) h[nm](nm === 'slide' ? arg === '1' : nm === 'fire' ? arg === '1' : Number(arg)); else if (['arm', 'breakup'].includes(nm)) h[nm](); else h.event(nm); };
  const DT = 1 / 30, track = ms.map(() => []); const L = { x: 0, y: 1.6, z: 0 }, F = { x: 0, y: 0, z: -1 };
  const tick = (t) => {
    if (script.muteAt && t >= script.muteAt && !mv.muted) mv.muted = true;
    ms.forEach((m, i) => {
      if (t >= m.from && t < m.to) {
        if (!m.h) m.h = mv.add(m.kind, m.opts);
        const a = m.f(t), q = m.f(t + 0.01), v = m.hold !== undefined ? { x: m.hold, y: 0, z: 0 } : { x: (q[0] - a[0]) / 0.01, y: (q[1] - a[1]) / 0.01, z: (q[2] - a[2]) / 0.01 };
        const thr = m.tf ? m.tf(t) : m.thr; m.h.update({ x: a[0], y: a[1], z: a[2] }, v, thr, { dive: m.dive ?? 0, ...(m.pf ? { pedal: m.pf(t) } : {}) });
        while (m.ev.length && m.ev[0][0] <= t + 1e-6) fire(m.h, m.ev.shift()[1]);
        track[i].push([+t.toFixed(4), +a[0].toFixed(3), +a[1].toFixed(3), +a[2].toFixed(3), +v.x.toFixed(3), +v.y.toFixed(3), +v.z.toFixed(3)]);
      } else if (m.h && t >= m.to) { m.h.remove(); m.h = false; }
    });
    mv.tick(DT, L, F);
  };
  for (let t = DT; t < T - DT; t += DT) { const tt = Math.round(t * SR / 128) * 128 / SR; c.suspend(tt).then(() => { try { tick(tt); } catch (e) { console.error(String(e && e.stack || e)); } c.resume(); }); }
  tick(0); const buf = await c.startRendering(); const enc = (x) => { const u = new Uint8Array(x.buffer); let r = ''; for (let k = 0; k < u.length; k += 0x8000) r += String.fromCharCode.apply(null, u.subarray(k, k + 0x8000)); return btoa(r); };
  return { ch: [enc(buf.getChannelData(0)), enc(buf.getChannelData(1))], log: mv.log, track: ms.map((m, i) => ({ kind: m.kind, from: m.from, to: m.to, events: m.events, path: track[i] })) };
}, { SR, script, only, dry, SEED });

const wav = (file, [l, r]) => { const L = new Float32Array(Buffer.from(l, 'base64').buffer.slice(0)), R = new Float32Array(Buffer.from(r, 'base64').buffer.slice(0)), n = L.length, h = Buffer.alloc(44), d = Buffer.alloc(n * 8);
  h.write('RIFF', 0); h.writeUInt32LE(36 + n * 8, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(3, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(SR, 24); h.writeUInt32LE(SR * 8, 28); h.writeUInt16LE(8, 32); h.writeUInt16LE(32, 34); h.write('data', 36); h.writeUInt32LE(n * 8, 40);
  for (let k = 0; k < n; k++) { d.writeFloatLE(L[k], k * 8); d.writeFloatLE(R[k], k * 8 + 4); } fs.writeFileSync(file, Buffer.concat([h, d])); };

const only = (process.env.ONLY ?? 'scene,stems,soak,events,drive,ship,mute,test').split(','), meta = { seed: process.env.SEED ?? 'default', SR };
if (only.includes('scene')) { const r = await render(SCENE, null); wav(`${out}/scene.wav`, r.ch); meta.scene = { len: SCENE.len, log: r.log, movers: r.track }; console.log('scene'); }
if (only.includes('stems')) for (const k of [...KINDS, 'biplane#0', 'biplane#1']) { const r = await render(SCENE, k); wav(`${out}/stem_${k.replace('#', '')}.wav`, r.ch); console.log('stem', k); }
if (only.includes('stems')) for (const k of ['biplane#0', 'biplane#1', 'car', 'train']) { const r = await render(SCENE, k, true); wav(`${out}/dry_${k.replace('#', '')}.wav`, r.ch); console.log('dry', k); }
if (only.includes('soak')) { const r = await render(SOAK, null); wav(`${out}/soak.wav`, r.ch); meta.soak = { len: SOAK.len, kinds: KINDS, each: 24, dist: KINDS.map((k) => SOAK_D[k] ?? 20) }; console.log('soak'); }
if (only.includes('events')) { const r = await render(EVENTS, null); wav(`${out}/events.wav`, r.ch); meta.events = { len: EVENTS.len, log: r.log, movers: r.track.map((m) => ({ kind: m.kind, from: m.from, to: m.to })) }; console.log('events'); }
if (only.includes('drive')) { const r = await render(DRIVE, null); wav(`${out}/drive.wav`, r.ch); meta.drive = { len: DRIVE.len, log: r.log, movers: r.track }; console.log('drive'); }
if (only.includes('ship')) { const r = await render(SHIP, null); wav(`${out}/ship.wav`, r.ch); meta.ship = { len: SHIP.len, log: r.log, movers: r.track }; console.log('ship'); }
if (only.includes('mute')) { const r = await render(MUTE, null); wav(`${out}/mute.wav`, r.ch); meta.mute = { len: MUTE.len, muteAt: MUTE.muteAt, log: r.log }; console.log('mute'); }
if (only.includes('test')) {
  const live = (lead) => p.evaluate(async (lead) => {
    const { Movers, TUNE } = await import('/src/audio/movers.ts'); TUNE.lead = lead; const c = new AudioContext(); await c.resume(); const mv = new Movers(); mv.build(c, c.destination, '/'); await mv.loaded;
    const K = ['train', 'biplane', 'airship', 'landship', 'fieldgun', 'wagon', 'horse', 'car', 'bicycle']; let errs = 0, ticks = 0, first = ''; const live = [];
    const t0 = performance.now();
    while (performance.now() - t0 < 3000) {
      if (ticks % 6 === 0) { while (live.length) live.pop().remove(); for (let i = 0; i < 20; i++) live.push(mv.add(K[i % K.length], { start: i % 3 === 0 })); }
      live.forEach((m, i) => m.update({ x: -20 + i * 2, y: 1, z: -10 }, { x: 3 + (i % 5), y: 0, z: 0 }, (ticks % 12) / 12, { pedal: ticks % 2 }));
      try { mv.tick(1 / 60, { x: 0, y: 1.6, z: 0 }, { x: 0, y: 0, z: -1 }); } catch (e) { errs++; if (!first) first = String(e && e.message || e); }
      ticks++; const w = performance.now() + 2 + (ticks % 7) * 2; while (performance.now() < w) { /* a busy frame */ } await new Promise((r) => setTimeout(r, 0));
    }
    const st = c.state; await c.close(); return { lead, ticks, errs, first, state: st };
  }, lead);
  const res = { shipped: await live(0.03), lead0: await live(0) }; fs.writeFileSync(`${out}/tests.json`, JSON.stringify(res, null, 1)); console.log('test', JSON.stringify(res));
}
const old = fs.existsSync(`${out}/scene.json`) ? JSON.parse(fs.readFileSync(`${out}/scene.json`)) : {}; fs.writeFileSync(`${out}/scene.json`, JSON.stringify({ ...old, ...meta }));
await b.close(); if (errs.length) { console.error('page errors:\n' + errs.slice(0, 20).join('\n')); process.exit(1); }
