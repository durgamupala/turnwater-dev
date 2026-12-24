// Renders game/src/audio/steps.ts offline in headless Chromium, driven the way a page drives it (one frame every 1/30 s):
//   node tools/audio/steps_render.mjs OUTDIR
// No dev server: steps.ts is transpiled with TypeScript and run in a blank page whose fetches of /audio/steps/* are served from
// game/public/audio/steps/. Each scene is its own OfflineAudioContext (48 kHz stereo) -> OUTDIR/<scene>.wav (float) + <scene>.json (the
// scheduled events, steps.trace). Scenes: main (the 62 s listening script) and the gate's stems (hero per ground, run, marches of
// 10/100/400 approaching 60 -> 10 m on cobble and mud, 300 men standing off at 20 m, civilians, vault/dive one-shots, horses). Math.random is seeded (SEED=n).
import { createRequire } from 'module'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.resolve(here, '../..');
const req = createRequire(new URL('../../game/x.js', import.meta.url));
const need = (m) => { try { return req(m); } catch { return createRequire('/opt/node-tools/node_modules/')(m); } };
const pw = need('playwright'), ts = need('typescript');
const out = process.argv[2] || '/tmp/stp/render'; fs.mkdirSync(out, { recursive: true });
const only = process.argv[3] ? process.argv[3].split(',') : null;
const SR = 48000, SEED = +(process.env.SEED || 7);

const src = fs.readFileSync(path.join(root, 'game/src/audio/steps.ts'), 'utf8');
const js = ts.transpileModule(src, { compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS } }).outputText;

// ---------------- the scenes ----------------
// hero: [t0, t1, speed, ground, pan]; ev: [t, 'stop'|'turn'|'land', ground, arg]; groups: {t0, t1, fn:'march'|'crowd'|'hooves', n, speed|gait, ground, d0, d1, pan, o}
const G = ['cobble', 'mud', 'gravel', 'grass', 'wood', 'stone', 'snow', 'boards', 'dirt'];
const S = {};
S.main = { dur: 62, hero: [], ev: [], groups: [] };
G.forEach((g, i) => S.main.hero.push([0.3 + i * 3.0, 0.3 + i * 3.0 + 2.5, 1.4, g, 0]));
S.main.hero.push([27.3, 30.8, 4.2, 'cobble', 0]); S.main.ev.push([31.3, 'turn', 'cobble'], [31.8, 'vault', 'cobble'], [33.0, 'dive', 'dirt', 'sandbags']);
S.main.groups.push({ t0: 34.2, t1: 40, fn: 'march', n: 10, speed: 1.6, ground: 'cobble', d0: 60, d1: 10, pan: -0.3, o: { key: 'ten' } });
S.main.groups.push({ t0: 40, t1: 46, fn: 'march', n: 100, speed: 1.6, ground: 'mud', d0: 60, d1: 10, pan: 0.2, o: { key: 'hundred' } });
S.main.groups.push({ t0: 46, t1: 53, fn: 'march', n: 400, speed: 1.4, ground: 'cobble', d0: 60, d1: 10, pan: 0, o: { key: 'column', inStep: true } });
S.main.groups.push({ t0: 53, t1: 57.3, fn: 'hooves', n: 6, gait: 'trot', ground: 'cobble', d0: 50, d1: 12, pan: 0.3, o: 'trot' });
S.main.groups.push({ t0: 57.3, t1: 62, fn: 'hooves', n: 8, gait: 'gallop', ground: 'mud', d0: 45, d1: 10, pan: -0.2, o: 'gallop' });
for (const g of G) S[`hero_${g}`] = { dur: 16, hero: [[0.2, 16, 1.4, g, 0]], ev: [], groups: [] };
S.hero_run = { dur: 16, hero: [[0.2, 16, 4.2, 'cobble', 0]], ev: [], groups: [] };
S.hero_runmud = { dur: 16, hero: [[0.2, 16, 4.2, 'mud', 0]], ev: [], groups: [] };
S.hero_runboards = { dur: 16, hero: [[0.2, 16, 4.2, 'boards', 0]], ev: [], groups: [] };
S.oneshots = { dur: 12, hero: [], ev: [[0.5, 'vault', 'cobble'], [2.5, 'dive', 'dirt', 'sandbags'], [4.5, 'dive', 'boards', 'boards'], [6.5, 'vault', 'boards'], [8.5, 'dive', 'mud', 'ground'], [10.3, 'land', 'gravel', 1]], groups: [] };
for (const n of [10, 100, 400]) for (const g of ['cobble', 'mud']) S[`march_${n}_${g}`] = { dur: 12, hero: [], ev: [], groups: [{ t0: 0, t1: 12, fn: 'march', n, speed: 1.5, ground: g, d0: 60, d1: 10, pan: 0, o: { key: 'm' } }] };
S.march_400_cobble_step = { dur: 12, hero: [], ev: [], groups: [{ t0: 0, t1: 12, fn: 'march', n: 400, speed: 1.4, ground: 'cobble', d0: 60, d1: 10, pan: 0, o: { key: 'm', inStep: true } }] };
for (const n of [10, 100, 400]) S[`fixed_${n}`] = { dur: 8, hero: [], ev: [], groups: [{ t0: 0, t1: 8, fn: 'march', n, speed: 1.5, ground: 'cobble', d0: 20, d1: 20, pan: 0, o: { key: 'm' } }] };
S.fixed_300 = { dur: 8, hero: [], ev: [], groups: [{ t0: 0, t1: 8, fn: 'march', n: 300, speed: 1.5, ground: 'cobble', d0: 20, d1: 20, pan: 0, o: { key: 'm' } }] };
S.fixed_300_step = { dur: 12, hero: [], ev: [], groups: [{ t0: 0, t1: 12, fn: 'march', n: 300, speed: 1.4, ground: 'cobble', d0: 20, d1: 20, pan: 0, o: { key: 'm', inStep: true } }] };
S.fixed_300_mud = { dur: 8, hero: [], ev: [], groups: [{ t0: 0, t1: 8, fn: 'march', n: 300, speed: 1.5, ground: 'mud', d0: 20, d1: 20, pan: 0, o: { key: 'm' } }] };
S.crowd_cobble = { dur: 10, hero: [], ev: [], groups: [{ t0: 0, t1: 10, fn: 'crowd', n: 30, speed: 1.2, ground: 'cobble', d0: 12, d1: 12, pan: 0, o: 'c' }] };
S.crowd_few = { dur: 10, hero: [], ev: [], groups: [{ t0: 0, t1: 10, fn: 'crowd', n: 3, speed: 1.2, ground: 'stone', d0: 6, d1: 6, pan: 0, o: 'c' }] };
S.horses_trot = { dur: 10, hero: [], ev: [], groups: [{ t0: 0, t1: 10, fn: 'hooves', n: 6, gait: 'trot', ground: 'cobble', d0: 20, d1: 20, pan: 0, o: 'h' }] };
S.horses_gallop = { dur: 10, hero: [], ev: [], groups: [{ t0: 0, t1: 10, fn: 'hooves', n: 8, gait: 'gallop', ground: 'mud', d0: 20, d1: 20, pan: 0, o: 'h' }] };
S.horses_charge_cobble = { dur: 10, hero: [], ev: [], groups: [{ t0: 0, t1: 10, fn: 'hooves', n: 20, gait: 'gallop', ground: 'cobble', d0: 60, d1: 12, pan: 0, o: 'h' }] };
S.muted = { dur: 6, hero: [[0.2, 6, 1.4, 'cobble', 0]], ev: [[3.0, 'mute']], groups: [{ t0: 0, t1: 6, fn: 'march', n: 50, speed: 1.5, ground: 'cobble', d0: 15, d1: 15, pan: 0, o: { key: 'm' } }] };   // steps.muted = true at 3 s
S.horse_one_walk = { dur: 8, hero: [], ev: [], groups: [{ t0: 0, t1: 8, fn: 'hooves', n: 1, gait: 'walk', ground: 'cobble', d0: 8, d1: 8, pan: 0, o: 'h' }] };
S.horse_one_walk_dirt = { dur: 8, hero: [], ev: [], groups: [{ t0: 0, t1: 8, fn: 'hooves', n: 1, gait: 'walk', ground: 'dirt', d0: 8, d1: 8, pan: 0, o: 'h' }] };

// ---------------- in the page ----------------
const runner = async ({ sc, SR, SEED }) => {
  let s = SEED >>> 0; Math.random = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const c = new OfflineAudioContext(2, Math.ceil(sc.dur * SR), SR), st = new window.S.Steps(); let T = 0; st.clock = () => T; st.trace = [];
  await st.build(c, c.destination, { base: '/audio/steps/' });
  const dt = 1 / 30, ev = [...sc.ev];
  for (let f = 0; f * dt < sc.dur - 0.6; f++) {
    T = f * dt;
    let sp = 0, gr = 'cobble', pn = 0; for (const [a, b, v, g, p] of sc.hero) if (T >= a && T < b) { sp = v; gr = g; pn = p; } else if (T >= b && T < b + 0.6) gr = g;
    if (sc.hero.length) st.walk(dt, sp, gr, pn);
    while (ev.length && ev[0][0] <= T) { const [, k, g, a] = ev.shift(); if (k === 'land') st.land(g, a); else if (k === 'dive') st.dive(g, 0, a); else if (k === 'mute') st.muted = true; else st[k](g); }
    for (const g of sc.groups) { if (T < g.t0 || T >= g.t1) continue; const u = (T - g.t0) / (g.t1 - g.t0), d = g.d0 + (g.d1 - g.d0) * u;
      if (g.fn === 'hooves') st.hooves(dt, g.n, g.gait, g.ground, d, g.pan, g.o); else if (g.fn === 'crowd') st.crowd(dt, g.n, g.speed, g.ground, d, g.pan, g.o); else st.march(dt, g.n, g.speed, g.ground, d, g.pan, g.o); }
  }
  const b = await c.startRendering(), enc = (a) => { const u = new Uint8Array(a.buffer); let r = ''; for (let i = 0; i < u.length; i += 0x8000) r += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(r); };
  return { L: enc(b.getChannelData(0)), R: enc(b.getChannelData(1)), trace: st.trace };
};

function wav(file, L, R) {
  const n = L.length, buf = Buffer.alloc(44 + n * 8); buf.write('RIFF', 0); buf.writeUInt32LE(36 + n * 8, 4); buf.write('WAVEfmt ', 8); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(3, 20); buf.writeUInt16LE(2, 22);
  buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 8, 28); buf.writeUInt16LE(8, 32); buf.writeUInt16LE(32, 34); buf.write('data', 36); buf.writeUInt32LE(n * 8, 40);
  for (let i = 0; i < n; i++) { buf.writeFloatLE(L[i], 44 + i * 8); buf.writeFloatLE(R[i], 48 + i * 8); } fs.writeFileSync(file, buf);
}

const browser = await pw.chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage(); const dir = path.join(root, 'game/public/audio/steps');
await page.route('http://steps.local/**', (r) => { const u = new URL(r.request().url()); if (u.pathname === '/') return r.fulfill({ body: '<!doctype html><title>steps</title>', contentType: 'text/html' });
  const f = path.join(dir, path.basename(u.pathname)); return fs.existsSync(f) ? r.fulfill({ body: fs.readFileSync(f), contentType: f.endsWith('.json') ? 'application/json' : 'audio/mpeg' }) : r.fulfill({ status: 404 }); });
await page.goto('http://steps.local/');
await page.addScriptTag({ content: `window.S = {}; (function (exports) { ${js} })(window.S);` });
for (const [name, sc] of Object.entries(S)) {
  if (only && !only.includes(name)) continue;
  const t0 = Date.now(), r = await page.evaluate(runner, { sc, SR, SEED });
  const L = new Float32Array(Buffer.from(r.L, 'base64').buffer.slice(0)), R = new Float32Array(Buffer.from(r.R, 'base64').buffer.slice(0));
  wav(path.join(out, name + '.wav'), L, R); fs.writeFileSync(path.join(out, name + '.json'), JSON.stringify({ scene: sc, trace: r.trace }));
  console.log(name, sc.dur + 's', r.trace.length, 'events', Date.now() - t0, 'ms');
}
await browser.close();
