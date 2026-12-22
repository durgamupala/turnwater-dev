// Renders Deadstill's sound offline, the way a phone would play it: node tools/audio/deadstill_render.mjs OUTDIR NAME [MODULE] [BASE]
// Opens the Vite dev server (cd game && npx vite --port 5186), imports the Sound class (default /src/next/sound.ts) into a page on that
// origin, and drives its public API (build, stopped, launched, blast, clang, pane, end, frame) through an OfflineAudioContext:
//   NAME.wav       a scripted 60 s battle (train steal, perfect jet steal, guns, volleys on the glass, crates, clang, tower, gate, win)
//   NAME_cues.wav  every cue alone, 3.5 s apart, beds left silent (frame is never called), for per-cue phone-band measurement
//   NAME_cues.json the cue sheet: name, kind, start, window length
// Math.random is seeded (SEED=n to change) so before/after renders are reproducible. NOSFX=1 blocks the recordings; NOFLAG=1 drops the hero flags from blast() (the timing fallback decides). 48 kHz stereo float WAV.
import { createRequire } from 'module'; import fs from 'fs'; import path from 'path';
const { chromium } = createRequire(new URL('../../game/x.js', import.meta.url))('playwright');
const [out = '/tmp/ds_render', name = 'after', mod = '/src/next/sound.ts', base = 'http://localhost:5186'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const SR = 48000;

const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }), p = await (await b.newContext()).newPage(), errs = [];
p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if ((m.type() === 'error' || m.type() === 'warning') && !(process.env.NOSFX && m.text().includes('ERR_FAILED'))) errs.push(m.text()); });
await p.addInitScript((seed) => { let s = seed; Math.random = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }, Number(process.env.SEED ?? 0x2f6b1d3));
if (process.env.NOSFX) await p.route('**/next/sfx/**', (r) => r.abort());   // NOSFX=1: the synthesis fallback alone, as before the files arrive
await p.goto(base + '/manifest.webmanifest');

const render = (script) => p.evaluate(async ({ mod, SR, script }) => {
  const { Sound } = await import(mod); const T = script.len, c = new OfflineAudioContext(2, Math.ceil(T * SR), SR), s = new Sound(); s.build(c, c.destination); if (s.ready) await s.ready;
  // a stand-in for Sim, with only what Sound.frame reads
  const body = (kind, z, v) => ({ kind, p: { z }, v: { lengthSq: () => v * v } }), lerp = (a, b, k) => a + (b - a) * Math.max(0, Math.min(1, k));
  const sim = { stroke: null, pending: false, charge: 1, bodies: [] };
  const ev = script.events.slice().sort((a, b) => a[0] - b[0]); let i = 0; const DT = 1 / 30;
  const tick = (t) => { while (i < ev.length && ev[i][0] <= t + 1e-6) { const [, f, ...a] = ev[i++]; if (f === 'hold') { sim.stroke = { src: {} }; } else if (f === 'let') { sim.stroke = null; sim.pending = true; } else if (f === 'go') sim.pending = false; else if (f === 'release') { sim.stroke = null; sim.pending = false; s.frame(sim); } else s[f](...a); }
    if (!script.frames) return; if (sim.stroke) sim.charge = Math.max(0, sim.charge - DT / 1.4); else sim.charge = Math.min(1, sim.charge + DT / 2.6);
    sim.bodies = script.bodies.map(([kind, t0, t1, z0, z1, v]) => t >= t0 && t < t1 ? body(kind, lerp(z0, z1, (t - t0) / (t1 - t0)), sim.stroke ? 0 : v) : null).filter(Boolean); s.frame(sim); };
  for (let t = DT; t < T - DT; t += DT) { const tt = Math.round(t * SR / 128) * 128 / SR; c.suspend(tt).then(() => { try { tick(tt); } catch (e) { console.error(String(e && e.stack || e)); } c.resume(); }); }
  tick(0); const buf = await c.startRendering(); const enc = (x) => { const u = new Uint8Array(x.buffer); let r = ''; for (let k = 0; k < u.length; k += 0x8000) r += String.fromCharCode.apply(null, u.subarray(k, k + 0x8000)); return btoa(r); };
  return [enc(buf.getChannelData(0)), enc(buf.getChannelData(1))];
}, { mod, SR, script });

const wav = (file, [l, r]) => { const L = new Float32Array(Buffer.from(l, 'base64').buffer.slice(0)), R = new Float32Array(Buffer.from(r, 'base64').buffer.slice(0)), n = L.length, h = Buffer.alloc(44), d = Buffer.alloc(n * 8);
  h.write('RIFF', 0); h.writeUInt32LE(36 + n * 8, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(3, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(SR, 24); h.writeUInt32LE(SR * 8, 28); h.writeUInt16LE(8, 32); h.writeUInt16LE(32, 34); h.write('data', 36); h.writeUInt32LE(n * 8, 40);
  for (let k = 0; k < n; k++) { d.writeFloatLE(L[k], k * 8); d.writeFloatLE(R[k], k * 8 + 4); } fs.writeFileSync(file, Buffer.concat([h, d])); };

// ---- the battle: what a good first minute sounds like, with the game's real timings (hold <= 1.4 s, 0.08 s silence before the throw) ----
const E = [], H = [], TH = [], throwAt = (t, hold) => t + hold + 0.08, steal = (t, hold, k, perfect = false) => { H.push([t, t + hold]); E.push([t, 'hold'], [t, 'stopped', perfect], [t + hold, 'let'], [t + hold + 0.08, 'go'], [t + hold + 0.08, 'launched', k]); };
steal(5.8, 1.1, 0.95); TH.push([throwAt(5.8, 1.1), 8.6, 'train into the airship', 5.8]); E.push([8.6, 'blast', 4, 320, true], [10.4, 'blast', 5, 300, true]);                       // the train into the airship, the airship comes down
steal(14.6, 0.9, 1, true); TH.push([throwAt(14.6, 0.9), 16.9, 'jet', 14.6]); E.push([16.9, 'blast', 2.6, 180, true]);                                             // a perfect jet steal
for (let t = 18.3, k = 0; t < 31; k++) { E.push([t, 'blast', 0.8, 240, false]); t += 0.45 + ((k * 0.618) % 1) * 1.4; }   // their guns
E.push([21.0, 'blast', 0.8, 40, false], [21.02, 'pane', false], [23.5, 'blast', 0.8, 35, false], [23.52, 'pane', true], [24.0, 'pane', false], [24.03, 'pane', false], [24.4, 'pane', false]);   // volleys on the glass
steal(26, 1.0, 0.5); TH.push([throwAt(26, 1.0), 28.4, 'crates into three guns', 26]); E.push([28.4, 'blast', 1.6, 150, true], [28.45, 'blast', 1.6, 160, true], [28.5, 'blast', 1.6, 140, true]);   // crates into three guns
steal(30.2, 0.6, 0.3); E.push([31.0, 'clang']);                                                          // thrown too cold: it rings off the gate
steal(33, 1.2, 0.7); TH.push([throwAt(33, 1.2), 35.6, 'boulder', 33]); E.push([35.6, 'blast', 3.2, 220, true]);                                                   // the boulder
E.push([41.0, 'blast', 4, 30, false], [41.02, 'blast', 4, 32, false], [41.04, 'blast', 4, 34, false], [41.06, 'pane', true], [41.3, 'pane', true]);   // the tower lands on the bridge
E.push([44, 'blast', 2.5, 90, false]);
steal(48, 1.3, 1, true); TH.push([throwAt(48, 1.3), 50.6, 'powder wagon', 48]); E.push([50.6, 'blast', 4.6, 410, true], [52.5, 'blast', 5, 20, false], [52.5, 'blast', 4.6, 400, false], [52.55, 'end', true]);   // the powder wagon, the gate goes, won
if (process.env.NOFLAG) for (const e of E) if (e[1] === 'blast' && e.length > 4) e.length = 4;
const battle = { len: 60, frames: true, events: E,
  bodies: [['train', 0, 5.8, -260, -45, 34], ['train', 6.98, 8.6, -45, -320, 120], ['jet', 11, 14.6, -420, -70, 90], ['jet', 15.58, 16.9, -70, -250, 150], ['ball', 18, 31, -300, -60, 60], ['boulder', 34.2, 35.6, -40, -220, 90], ['tower', 37, 41, -300, -60, 20], ['train', 44, 48, -260, -50, 40], ['train', 49.4, 50.6, -50, -400, 160]] };

// ---- every cue alone ----
const C = [['stopped', 'stop', [false]], ['stopped perfect', 'stop', [true]], ['launched 0.4', 'launch', [0.4]], ['launched 1', 'launch', [1]], ['muzzle 0.8 @240', 'blast', [0.8, 240]], ['blast 0.8 @40', 'blast', [0.8, 40]],
  ['blast 1.6 @60', 'blast', [1.6, 60]], ['blast 1.6 @150', 'blast', [1.6, 150]], ['blast 2.6 @60', 'blast', [2.6, 60]], ['blast 2.6 @180', 'blast', [2.6, 180]], ['blast 3.2 @60', 'blast', [3.2, 60]], ['blast 4 @20', 'blast', [4, 20]], ['blast 4 @30', 'blast', [4, 30]],
  ['hit 4 @300 (own)', 'blast', [4, 300, true]], ['blast 4 @400', 'blast', [4, 400]], ['blast 5 @300', 'blast', [5, 300]], ['blast 4.6 @410', 'blast', [4.6, 410]], ['gate falls', 'blast', [5, 20]], ['clang', 'clang', []], ['pane crack', 'pane', [false]], ['pane break', 'pane', [true]]];
const cues = [], ce = []; let t = 0.5; const API = { stop: 'stopped', launch: 'launched', blast: 'blast', clang: 'clang', pane: 'pane' };
for (const [n, k, a] of C) { cues.push({ name: n, kind: n === 'gate falls' ? 'gate' : k, size: k === 'blast' ? a[0] : 0, far: k === 'blast' ? a[1] : 0, t, len: 3.0 }); ce.push([t, API[k], ...a]); if (k === 'stop') ce.push([t + 1.2, 'release']); t += 3.5; }   // the cue sheet has no frames: release the stop's scene drop as the game would
for (const [n, k, a, len] of [['end won', 'end', [true], 8], ['end lost', 'end', [false], 8]]) { cues.push({ name: n, kind: k, t, len }); ce.push([t, 'end', ...a]); t += len + 0.5; }
const reps = []; for (const [n, k, a] of [['blast 2.6 @60', 'blast', [2.6, 60]], ['launched 0.8', 'launch', [0.8]], ['pane break', 'pane', [true]]]) { const g = { name: n, ts: [] }; for (let j = 0; j < 4; j++) { g.ts.push(t); ce.push([t, API[k], ...a]); t += 1.6; } reps.push(g); t += 0.5; }
const sheet = { len: Math.ceil(t + 1), frames: false, events: ce, bodies: [] };

wav(path.join(out, name + '.wav'), await render(battle)); wav(path.join(out, name + '_cues.wav'), await render(sheet));
fs.writeFileSync(path.join(out, name + '_cues.json'), JSON.stringify({ sr: SR, cues, repeats: reps, holds: H, throws: TH, battle: E.filter((e) => !['hold', 'let', 'go'].includes(e[1])).map(([t, f, ...a]) => ({ t, f, a })) }, null, 1));
console.log(JSON.stringify({ out, name, errs })); await b.close(); process.exit(errs.length ? 1 : 0);
