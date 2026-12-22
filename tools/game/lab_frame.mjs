// One page load, many frames: node tools/game/lab_frame.mjs PORT OUT_DIR SCENE NAME[=js] [NAME=js ...]
//   SCENE  valley | valley2 | highward | night | a raw query; each NAME is one picture, its js runs first (window.__look, __scene...)
//   DUMP=1 also writes NAME.f32 (scene-linear RGBA + depth) through src/dev/framedump.ts. W, H, EXTRA env vars.
import { createRequire } from 'module'; import { mkdirSync, writeFileSync } from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [port, out, scene, ...shots] = process.argv.slice(2); mkdirSync(out, { recursive: true });
const S = { valley: ['view=world&at=camp&q=0.35&tribe=0&echo=0&nostory&day=0', 640, 360],
  valley2: ['view=world&at=camp&q=0.35&tribe=0&echo=0&nostory&day=0&look=-60,-4', 640, 360],
  highward: ['view=highward&nointro&nostory&fight&q=0.4', 390, 844], night: ['view=world&ch=f1&time=night&echo=0&nostory&q=0.35', 390, 844] };
const [q, w0, h0] = S[scene] ?? [scene, 640, 360]; const w = +(process.env.W ?? w0), h = +(process.env.H ?? h0);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => { if (m.type() === 'error' || /LAB/.test(m.text())) console.log(m.text().slice(0, 1500)); });
const t0 = Date.now(), lap = () => ((Date.now() - t0) / 1000).toFixed(0) + 's';
await p.goto(`http://127.0.0.1:${port}/?${q}${process.env.EXTRA ?? ''}&shot`); 
await p.waitForFunction(() => window.__ready, null, { timeout: 420000, polling: 500 }); await p.evaluate(() => { window.__manual = true; }); console.log('ready', lap());
await p.addStyleTag({ content: 'body > *:not(canvas) { display: none !important; }' });
if (scene === 'highward' || scene === 'night') await p.evaluate(async (hw) => { for (let i = 0; i < 600 && !(window.__f1 && (!hw || window.__streamed()) && window.__f1.has('t_man6.glb')); i++) await new Promise((r) => setTimeout(r, 200));
  const f = window.__f1; f.started || [...Array(90)].forEach(() => f.update(1 / 30)); if (hw) { f.between = -1; f.startWave(1, false); } for (let i = 0; i < 75; i++) { f.hp = 100; f.update(1 / 30); } for (let i = 0; i < 4; i++) window.__frame.update(1 / 30); }, scene === 'highward');
else await p.evaluate(() => { for (let i = 0; i < 6; i++) window.__frame.update(1 / 30); });
if (process.env.PRE) await p.evaluate(process.env.PRE);
for (const s of shots) { const i = s.indexOf('='), name = i < 0 ? s : s.slice(0, i), js = i < 0 ? '' : s.slice(i + 1);
  await p.evaluate(`(async () => { ${js}; window.__frame.update(0.0001); window.__look.frame = 0; window.__frame.render(); })()`);
  const url = await p.evaluate(() => document.querySelector('canvas').toDataURL('image/png')); writeFileSync(`${out}/${name}.png`, Buffer.from(url.split(',')[1], 'base64'));
  if (process.env.DUMP) { const d = await p.evaluate(async () => { const m = await import('/src/dev/framedump.ts'); const c = window.__f1?.camera ?? window.__camera; return { ...m.dump(window.__look.renderer, window.__look), proj: c ? c.projectionMatrix.elements.slice() : null, sun: window.__sky?.sunDir?.toArray?.() }; });
    writeFileSync(`${out}/${name}.rgb.f32`, Buffer.from(d.rgb, 'base64')); writeFileSync(`${out}/${name}.z.f32`, Buffer.from(d.depth, 'base64')); writeFileSync(`${out}/${name}.json`, JSON.stringify({ w: d.w, h: d.h, ev: d.ev, proj: d.proj, sun: d.sun })); }
  console.log(name, lap()); }
await b.close();
