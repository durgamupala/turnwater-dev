// Renders the arms battle's sound (firefight.html?arms) offline, the way the game drives it: node tools/audio/arms_render.mjs OUTDIR [NAME] [BASE]
// Needs the Vite dev server (cd game && npx vite --port 5196). Imports ArmSound (/src/next/armsound.ts) into a page on that origin and drives its
// public API through an OfflineAudioContext, one frame every 1/30 s (field, ring, early are called every frame, as firefight.ts does):
//   NAME.wav        a scripted battle (69 s: 61 s of fight, then the win and their cannon dragged home) that uses every cue
//   NAME_bed.wav    the same frames with only field() called (the bed, the whistle, the gallop, the holds): what "over the bed" is measured against
//   NAME_warn.wav   the whole battle again, with only the warning bus heard (each warning as the battle played it: waits, boosts and ducks included)
//   NAME_drag.wav / NAME_rest.wav  the battle again with only the captured cannon's drag, and with everything but it (ArmSound.stem)
//   NAME_cues.wav   every cue alone, 3 s apart, bed muted, for the weapon and ready-cue spectra
//   NAME.json       the moments of the battle (what, when, which class) and of the cue sheet, and each warning's threat time
// Math.random is seeded (SEED=n to change). NOSFX=1 blocks the recordings (the synthesis fallback alone). 48 kHz stereo float WAV.
import { createRequire } from 'module'; import fs from 'fs';
const req = createRequire(new URL('../../game/x.js', import.meta.url)); let pw; try { pw = req('playwright'); } catch { pw = createRequire('/opt/node-tools/node_modules/')('playwright'); }
const [out = '/tmp/arms_render', name = 'arms', base = 'http://localhost:5196'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const SR = 48000;

// ---------------- the battle script ----------------
// [t, method, ...args]. Frames supply field/ring/early from the windows below.
// The calm battle (turnwater-dev 088fe3b2, ?arms without ?fast): volleys fly at 60% speed (3.2 s), their gun aims 3 s and its shell flies 6 s,
// the riders take ~9.7 s to reach you, no volley starts while their shell is up or their riders run; a win drags their cannon home (2.6 s).
const VF = 3.2, AIM = 3.0, SF = 6.0, RF = 9.7;
const E = [], M = [], RINGS = [], HOLDS = [], VOL = [], GUN = [], SHELLS = [], RIDE = [];
const mom = (t, what, cls, extra = {}) => M.push({ t: +t.toFixed(3), what, cls, ...extra });
const own = (t, i, land = {}) => { const fly = [0.25, 0.15, 1.1][i]; E.push([t, 'fire', i]); mom(t, `fire${i}`, 'own'); E.push([t + fly, 'event', { k: 'land', w: i, n: land.n ?? 2, gun: !!land.gun, broke: !!land.broke }]); mom(t + fly, land.gun ? 'gunhit' : land.broke ? 'ridersdown' : `land${i}`, 'ownblow');
  const r = t + [1.8, 6, 9][i]; if (r < 61) { E.push([r, 'ready', i]); mom(r, `ready${i}`, 'ready'); } };
/** their volley fired at v; caught: [tap, hold, perfect, n] or 'soon' (a tap too soon at v+0.6, then it lands) */
const volley = (v, catchIt = null, n = 3) => { VOL.push(v); E.push([v, 'event', { k: 'fire', x: 0 }]); mom(v, 'foefire', 'enemy'); mom(v, 'warn_volley', 'warn', { threat: v, kind: 'volley' });
  if (catchIt && catchIt !== 'soon') { const [tap, hold, perfect, hn] = catchIt; RINGS.push([v, tap, VF]); HOLDS.push([tap, tap + hold]); E.push([tap, 'event', { k: 'stop', perfect }]); mom(tap, perfect ? 'perfect' : 'stop', 'hold'); E.push([tap + hold, 'event', { k: 'throw' }]); mom(tap + hold, 'throw', 'own'); E.push([tap + hold + 0.5, 'event', { k: 'hit', n: hn, power: perfect ? 1.6 : 1 }]); mom(tap + hold + 0.5, 'hit', 'ownblow'); }
  else { RINGS.push([v, v + VF, VF]); if (catchIt === 'soon') { E.push([v + 0.6, 'tooSoon']); mom(v + 0.6, 'tooSoon', 'catch'); } E.push([v + VF, 'event', { k: 'landed', n }]); mom(v + VF, 'landed', 'enemy'); }
  mom(v + VF * 0.53, 'now', 'catch'); };
/** their gun fires at g after its aim; held: [tap, hold] sends it back into their gun */
const gun = (g, held = null) => { GUN.push(g); mom(g, 'warn_gun', 'warn', { threat: g, kind: 'gun' }); E.push([g, 'event', { k: 'theirgun' }]); mom(g, 'theirgun', 'enemy');
  if (held) { const [tap, hold] = held; SHELLS.push([g, tap]); RINGS.push([g, tap, SF]); HOLDS.push([tap, tap + hold]); E.push([tap + hold + 0.5, 'event', { k: 'shellback', n: 6, gun: true }]); mom(tap + hold + 0.5, 'shellback', 'ownblow'); }
  else { SHELLS.push([g, g + SF]); E.push([g + SF, 'event', { k: 'shell', n: 6 }]); mom(g + SF, 'shell', 'enemy'); } };
/** riders charge at r, reach you at r+RF unless stopped at `end` (broken by fire) or held there [hold] and thrown back */
const riders = (r, end, how) => { E.push([r, 'early', 'riders', RF]); mom(r, 'warn_riders', 'warn', { threat: r + RF, kind: 'riders' }); RIDE.push([r, end]);
  if (how === 'crash') { E.push([end, 'event', { k: 'crash', n: 10 }]); mom(end, 'crash', 'enemy'); }
  else if (Array.isArray(how)) { HOLDS.push([end, end + how[0]]); E.push([end + how[0] + 1.0, 'event', { k: 'ridersback', n: 12 }]); mom(end + how[0] + 1.0, 'ridersback', 'ownblow'); } };

own(2.0, 0);
volley(4.0, null, 3);
own(8.0, 1, { n: 4 }); E.push([9.0, 'dry', 1]); mom(9.0, 'dry1', 'dry'); own(9.75, 2, { n: 3 });   // a cannon shot just before their next line makes ready (and landing inside the warning): the warning must stand over it
volley(11.5, [13.6, 1.0, false, 9]);
own(16.0, 0);
gun(22.0);
own(23.0, 2, { gun: true });
volley(29.5, 'soon', 4);
riders(34.0, 38.25, 'broken'); own(36.0, 1, { n: 0 }); own(38.0, 0, { broke: true });
volley(40.0, [43.0, 1.2, true, 12]);
own(45.3, 0);
gun(49.0, [50.6, 1.0]);
own(50.0, 2, { n: 5 });
volley(53.5, null, 5); E.push([54.6, 'dry', 2]); mom(54.6, 'dry2', 'dry'); E.push([57.0, 'early', 'breaking', 0]); mom(57.0, 'warn_breaking', 'warn', { kind: 'breaking' });
riders(57.5, 59.0, [1.0]); own(57.8, 1, { n: 0 });
E.push([61.0, 'event', { k: 'end', won: true }], [61.0, 'event', { k: 'captured' }]); mom(61.0, 'end_won', 'end'); mom(61.0, 'captured', 'end');
const battle = { len: 69, E, RINGS, HOLDS, VOL, GUN, SHELLS, RIDE, frames: true };

// ---------------- every cue alone ----------------
const C = [], CM = []; { let t = 0.5; const add = (what, calls, len = 2.6) => { for (const [d, ...c] of calls) C.push([t + d, ...c]); CM.push({ t: +t.toFixed(3), what, len }); t += len + 0.4; };
  for (let r = 0; r < 3; r++) for (const i of [0, 1, 2]) add(`fire${i}`, [[0, 'fire', i]]);
  for (let r = 0; r < 2; r++) for (const i of [0, 1, 2]) add(`ready${i}`, [[0, 'ready', i]], 1.4);
  for (const i of [0, 1, 2]) add(`dry${i}`, [[0, 'dry', i]], 0.8);
  add('now', [[0, 'now']], 1.0); add('tooSoon', [[0, 'tooSoon']], 1.0);
  add('warn_volley', [[0, 'early', 'volley', 1.1]], 1.2); for (let k = 0; k < 6; k++) add('order', [[0, 'order']], 1.0); add('warn_gun', [[0, 'early', 'gun', 3]], 3.2); add('warn_riders', [[0, 'early', 'riders', 9.7]], 3.0); add('warn_breaking', [[0, 'early', 'breaking', 0]], 1.8);
  add('foefire', [[0, 'event', { k: 'fire' }]]); add('theirgun', [[0, 'event', { k: 'theirgun' }]]); add('landed', [[0, 'event', { k: 'landed', n: 3 }]]); add('hit', [[0, 'event', { k: 'hit', n: 9, power: 1 }]]); add('captured', [[0, 'event', { k: 'captured' }]], 4.6); }
const sheet = { len: CM.at(-1).t + CM.at(-1).len + 0.5, E: C, frames: false };

const b = await pw.chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }), p = await (await b.newContext()).newPage(), errs = [];
p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if ((m.type() === 'error' || m.type() === 'warning') && !(process.env.NOSFX && m.text().includes('ERR_FAILED'))) errs.push(m.text()); });
await p.addInitScript((seed) => { let s = seed; Math.random = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }, Number(process.env.SEED ?? 0x3a71c5));
if (process.env.NOSFX) await p.route('**/arms_sfx/**', (r) => r.abort());
await p.goto(base + '/manifest.webmanifest');

const render = (script, mode) => p.evaluate(async ({ SR, script, mode }) => {
  const { ArmSound } = await import('/src/next/armsound.ts'); const T = script.len, c = new OfflineAudioContext(2, Math.ceil(T * SR), SR), s = new ArmSound(); if (mode === 'drag' || mode === 'rest' || mode === 'warn') s.stem = mode; s.build(c, c.destination); await s.loaded;
  if (mode === 'sheet') s.bed.gain.value = 0;   // the cue sheet: no bed
  const ev = script.E.slice().sort((a, b) => a[0] - b[0]); let i = 0; const DT = 1 / 30, inn = (t, a, b2) => t >= a && t < b2;
  const tick = (t) => {
    if (mode === 'full' || mode === 'sheet' || mode === 'drag' || mode === 'rest' || mode === 'warn') while (i < ev.length && ev[i][0] <= t + 1e-6) { const [, f, ...a] = ev[i++]; s[f](...a); }
    if (!script.frames) { if (mode === 'sheet') s.field(DT, { held: false, shell: -1, riders: -1, over: false }); return; }
    const held = script.HOLDS.some(([a, b2]) => inn(t, a, b2)), over = t >= 61;
    const sh = script.SHELLS.find(([g, e]) => inn(t, g, e)), rd = script.RIDE.find(([r, e]) => inn(t, r, e));
    s.field(DT, { held, shell: sh ? (t - sh[0]) / 6 : -1, riders: rd ? Math.min(1, (t - rd[0]) / 9.7) : -1, over });
    if (mode === 'bed') return;
    const rg = script.RINGS.filter(([a, e]) => inn(t, a, e)).map(([a, e, d]) => (t - a) / d).sort((x, y) => y - x)[0];
    if (mode !== 'warn') s.ring(rg === undefined || held ? -1 : rg, rg !== undefined && rg >= 0.53);
    const nv = script.VOL.find((v) => v > t); s.early('volley', over ? 99 : nv === undefined ? 99 : nv - t);
    const ng = script.GUN.find((g) => g > t); s.early('gun', ng !== undefined && ng - t < 3 ? ng - t : 99);   // the calm battle aims 3 s
  };
  for (let t = DT; t < T - DT; t += DT) { const tt = Math.round(t * SR / 128) * 128 / SR; c.suspend(tt).then(() => { try { tick(tt); } catch (e) { console.error(String(e && e.stack || e)); } c.resume(); }); }
  tick(0); const buf = await c.startRendering(); const enc = (x) => { const u = new Uint8Array(x.buffer); let r = ''; for (let k = 0; k < u.length; k += 0x8000) r += String.fromCharCode.apply(null, u.subarray(k, k + 0x8000)); return btoa(r); };
  return { ch: [enc(buf.getChannelData(0)), enc(buf.getChannelData(1))], calls: s.calls, drag: s.dragAt, warned: s.warned, shouts: s.shouts };
}, { SR, script, mode });

const wav = (file, [l, r]) => { const L = new Float32Array(Buffer.from(l, 'base64').buffer.slice(0)), R = new Float32Array(Buffer.from(r, 'base64').buffer.slice(0)), n = L.length, h = Buffer.alloc(44), d = Buffer.alloc(n * 8);
  h.write('RIFF', 0); h.writeUInt32LE(36 + n * 8, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(3, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(SR, 24); h.writeUInt32LE(SR * 8, 28); h.writeUInt16LE(8, 32); h.writeUInt16LE(32, 34); h.write('data', 36); h.writeUInt32LE(n * 8, 40);
  for (let k = 0; k < n; k++) { d.writeFloatLE(L[k], k * 8); d.writeFloatLE(R[k], k * 8 + 4); } fs.writeFileSync(file, Buffer.concat([h, d])); };

const only = (process.env.ONLY ?? 'full,drag,rest,bed,warn,sheet').split(','), go = async (sc, mode, file) => { if (!only.includes(mode)) return null; const r = await render(sc, mode); wav(`${out}/${name}${file}.wav`, r.ch); return r; };   // ONLY=full,sheet: a quick look (the gate wants them all)
const full = await go(battle, 'full', ''); await go(battle, 'drag', '_drag'); await go(battle, 'rest', '_rest'); await go(battle, 'bed', '_bed'); await go(battle, 'warn', '_warn'); const cues = await go(sheet, 'sheet', '_cues');
fs.writeFileSync(`${out}/${name}.json`, JSON.stringify({ seed: process.env.SEED ?? 'default', nosfx: !!process.env.NOSFX, len: battle.len, moments: M.sort((a, b) => a.t - b.t), holds: HOLDS, volleys: VOL, guns: GUN, cues: CM, calls: full?.calls, drag: full?.drag, warned: full?.warned, shouts: full?.shouts, sheet_shouts: cues?.shouts }, null, 1));
await b.close(); if (errs.length) { console.error('page errors:\n' + errs.join('\n')); process.exit(1); }
console.log(`wrote ${out}/${name}{,_drag,_rest,_bed,_warn,_cues}.wav and ${name}.json; calls: ${JSON.stringify(full?.calls)}`);
