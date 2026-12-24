// Renders Turnwater's score the way the game plays it: node tools/audio/score_render.mjs OUTDIR
// Bundles src/audio/score.ts (rolldown, as build_town.sh does), serves it with public/audio/score/ on a local port, and in headless Chromium
// drives the real Score class through an OfflineAudioContext at 32 kHz (the shell's rate), mono. Its calls are placed on the audio clock with
// ctx.suspend(t), and every 0.25 s the clock waits for the score's own loading and scheduling (Score.idle), as a real context would give it time.
//   mood_<m>.wav   each mood alone from its start, 6 min for the long ones; battle at several dangers; win and loss after 6 s of battle at 0.8
//   journey.wav    kitchen -> the street (the hit, battle at 0.6, then 0.4 rising to 1, shots duck it) -> win -> the square -> Old Tove -> evening
//   *_probe.wav    the same calls with every phrase file replaced by 1 over its bars (0 over its ring-out): the output is the score's own gain,
//                  and any gap or overlap between phrases shows as a step
//   duck.wav / duck_probe.wav  calm, ducked -10 dB for 800 ms at 10 s
//   render.json    the calls, the score's own log (phrases, variants, stingers, times), peak decoded memory, the manifest
import { createRequire } from 'module'; import fs from 'fs'; import http from 'http'; import path from 'path'; import { execFileSync } from 'child_process';
const R = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../..'), G = R + '/game';
const req = createRequire(G + '/x.js'); let pw; try { pw = req('playwright'); } catch { pw = createRequire('/opt/node22/lib/node_modules/')('playwright'); }
const out = path.resolve(process.argv[2] ?? '/tmp/score_render'); fs.mkdirSync(out, { recursive: true }); const SR = 32000, only = process.argv.slice(3);
execFileSync('npx', ['rolldown', 'src/audio/score.ts', '--format', 'iife', '--name', 'TownScore', '-o', out + '/score.js'], { cwd: G, stdio: 'ignore' });
const AUD = G + '/public/audio/score/';
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); let f = null;
  if (u === '/score.js') f = out + '/score.js'; else if (u === '/') { r.writeHead(200, { 'content-type': 'text/html' }); return r.end('<!doctype html><script src="/score.js"></script>'); } else if (u.startsWith('/audio/score/')) f = AUD + path.basename(u);
  if (!f || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': f.endsWith('.js') ? 'text/javascript' : f.endsWith('.json') ? 'application/json' : 'audio/mpeg' }); fs.createReadStream(f).pipe(r); });
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}`;

// [t, method, ...args]
const J = [[0, 'page', 'open'], [24, 'page', 'street'], [34, 'set', 'battle', 0.4]];  // the fight page then says how the fight goes
for (let k = 1; k <= 20; k++) J.push([34 + 2 * k, 'set', 'battle', +(0.4 + 0.03 * k).toFixed(3)]);
J.push([51.5, 'duck', -9, 500], [63.1, 'duck', -6, 300], [80, 'set', 'win'], [92, 'page', 'home'], [130, 'page', 'tove'], [170, 'page', 'evening']);
const RENDERS = [
  ['mood_calm', 360, [[0, 'set', 'calm']]], ['mood_mystery', 360, [[0, 'set', 'mystery']]], ['mood_evening', 360, [[0, 'set', 'evening']]], ['mood_tension', 360, [[0, 'set', 'tension']]],
  ['mood_kitchen', 100, [[0, 'set', 'kitchen']]],
  ['mood_battle20', 360, [[0, 'set', 'battle', 0.2]]], ['mood_battle55', 360, [[0, 'set', 'battle', 0.55]]], ['mood_battle90', 360, [[0, 'set', 'battle', 0.9]]],
  ...[0, 35, 50, 70, 100].map((d) => [`mood_battle${d}`, 90, [[0, 'set', 'battle', d / 100]]]),
  ['mood_win', 22, [[0, 'set', 'battle', 0.8], [6, 'set', 'win']]], ['mood_loss', 22, [[0, 'set', 'battle', 0.8], [6, 'set', 'loss']]],
  ['journey', 220, J], ['journey_probe', 220, J, true], ['duck', 20, [[0, 'set', 'calm'], [10, 'duck', -10, 800]]], ['duck_probe', 20, [[0, 'set', 'calm'], [10, 'duck', -10, 800]], true],
].filter((r) => !only.length || only.includes(r[0]));
const b = await pw.chromium.launch(); const p = await b.newPage(); p.on('console', (m) => { if (m.type() === 'error') console.log('page:', m.text()); }); p.on('pageerror', (e) => console.log('pageerror', e.message));
await p.goto(base + '/'); const info = fs.existsSync(out + '/render.json') && only.length ? JSON.parse(fs.readFileSync(out + '/render.json')) : { sr: SR, renders: {} };
for (const [name, dur, calls, probe] of RENDERS) {
  const res = await p.evaluate(async ({ dur, calls, probe, SR }) => {
    const ctx = new OfflineAudioContext(1, Math.round(dur * SR), SR), s = new TownScore.Score({ ctx, base: '/audio/score/', seed: 7 });
    const M = await (await fetch('/audio/score/score.json')).json();
    if (probe) {  // every phrase: 1 over its bars, 0 over its ring-out; stingers 1 over their length; no rests (they would step the probe)
      const len = {}; for (const g of Object.values(M.groups)) { g.rest = []; for (const S of Object.values(g.sections)) for (const fs of Object.values(S.stems)) for (const f of fs) len[f] = [S.len, S.len + g.tail]; }
      for (const st of Object.values(M.stingers)) len[st.file] = [st.len, st.len];
      s.M = M; s.manifest = Promise.resolve(M);
      s.buf = (f) => { const [a, t] = len[f]; const buf = ctx.createBuffer(1, Math.ceil(t * SR), SR); buf.getChannelData(0).fill(1, 0, Math.round(a * SR)); s.got.set(f, buf); return Promise.resolve(buf); };
    }
    const log = [], run = (c) => { const [, m, ...a] = c; s[m](...a); log.push([+ctx.currentTime.toFixed(4), m, ...a]); };
    for (const c of calls) if (c[0] === 0) run(c);  // what the first page asks, before loading may begin (as in the shell)
    s.allow(); await s.idle(); const ok = await s.load(...Object.keys(M.groups)); await s.idle();
    let mem = 0; const STEP = 0.25, times = new Map();
    for (let k = 1; k * STEP < dur; k++) times.set(Math.round(k * STEP * SR / 128) * 128, []);
    for (const c of calls) if (c[0] > 0) { const f = Math.round(c[0] * SR / 128) * 128; if (!times.has(f)) times.set(f, []); times.get(f).push(c); }
    for (const [f, cs] of times) ctx.suspend(f / SR).then(async () => { for (const c of cs) run(c); await s.idle(); await new Promise((r) => setTimeout(r, 0)); await s.idle(); mem = Math.max(mem, s.memory()); ctx.resume(); });
    const buf = await ctx.startRendering(); const x = buf.getChannelData(0), u8 = new Uint8Array(x.buffer); let str = ''; for (let i = 0; i < u8.length; i += 0x8000) str += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
    return { ok, log, data: btoa(str), manifest: M, events: s.log, mem };
  }, { dur, calls, probe: !!probe, SR });
  const pcm = Buffer.from(res.data, 'base64'), h = Buffer.alloc(44); h.write('RIFF', 0); h.writeUInt32LE(36 + pcm.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(3, 20); h.writeUInt16LE(1, 22); h.writeUInt32LE(SR, 24); h.writeUInt32LE(SR * 4, 28); h.writeUInt16LE(4, 32); h.writeUInt16LE(32, 34); h.write('data', 36); h.writeUInt32LE(pcm.length, 40);
  fs.writeFileSync(`${out}/${name}.wav`, Buffer.concat([h, pcm])); info.renders[name] = { dur, loaded: res.ok, calls: res.log, probe: !!probe, events: res.events, mem_bytes: res.mem };
  if (!probe) info.manifest = res.manifest; console.log(name, dur, 's', res.ok ? 'loaded' : 'NOT LOADED', 'phrases', res.events.filter((e) => e.what === 'phrase').length, 'peak decoded', (res.mem / 2 ** 20).toFixed(1), 'MiB');
}
fs.writeFileSync(out + '/render.json', JSON.stringify(info, null, 1)); await b.close(); srv.close();
