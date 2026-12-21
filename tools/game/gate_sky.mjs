// Sky exposure gate: loads the six sky views (phone size, q=0.3) and fails if the sky is burned (top-third mean luma over
// the view's ceiling) or the ground is black (lower-third mean luma under 12). Run against a dev server:
//   node tools/game/gate_sky.mjs [http://localhost:5173] [--out dir]   (exit 1 on failure)
import { createRequire } from 'module'; import fs from 'fs';
const req = createRequire(import.meta.url);
const { chromium } = req('playwright');
const args = process.argv.slice(2); const base = (args.find((a) => /^https?:/.test(a)) ?? 'http://localhost:5173').replace(/\/$/, '');
const out = args.includes('--out') ? args[args.indexOf('--out') + 1] : null; if (out) fs.mkdirSync(out, { recursive: true });
const VIEWS = [
  { name: 'dawn', q: 'view=world&clock=6.8', top: 200 },
  { name: 'dusk', q: 'view=world&clock=19.66', top: 200 },
  { name: 'night', q: 'view=world&clock=22.5', top: 60 },
  { name: 'noon', q: 'view=world&clock=12', top: 255 },
  { name: 'ch4', q: 'view=world&ch=4', top: 140 },
  { name: 'ch7', q: 'view=world&ch=7&time=storm&rain', top: 140 },
];
const GROUND_MIN = 12;
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
let fail = 0;
for (const v of VIEWS) {
  let r = null, err = '';
  // a renderer killed for memory (shared machine) is retried, a measured frame never is
  for (let att = 0; att < 3 && !r; att++) {
  const p = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
  try {
    await p.goto(`${base}/?${v.q}&q=0.3&nostory&shot`, { waitUntil: 'load' });
    await p.waitForFunction(() => window.__ready, null, { timeout: 300000 });
    await p.waitForTimeout(4000);
    // the canvas as drawn (preserveDrawingBuffer under ?shot), sRGB luma by thirds
    r = await p.evaluate(() => {
      const c = document.querySelector('canvas'); const t = document.createElement('canvas'); t.width = 130; t.height = Math.round(130 * c.height / c.width);
      const g = t.getContext('2d'); g.drawImage(c, 0, 0, t.width, t.height); const d = g.getImageData(0, 0, t.width, t.height).data;
      const third = (k) => { let s = 0, n = 0; for (let y = Math.floor(t.height * k / 3); y < Math.floor(t.height * (k + 1) / 3); y++) for (let x = 0; x < t.width; x++) { const i = (y * t.width + x) * 4; s += 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]; n++; } return s / n; };
      return { top: third(0), mid: third(1), low: third(2) };
    });
    if (out) await p.screenshot({ path: `${out}/${v.name}.jpg`, type: 'jpeg', quality: 88 });
  } catch (e) { err = e.message.split('\n')[0]; r = null; }
  await p.close().catch(() => {});
  }
  const ok = r && r.top <= v.top && r.low >= GROUND_MIN; if (!ok) fail++;
  console.log(`${ok ? 'PASS' : 'FAIL'} ${v.name.padEnd(5)} ` + (r ? `sky top-third ${r.top.toFixed(1)} (ceiling ${v.top})  middle ${r.mid.toFixed(1)}  ground lower-third ${r.low.toFixed(1)} (min ${GROUND_MIN})` : `no frame: ${err}`));
}
await b.close();
console.log(fail ? `gate_sky: FAIL (${fail} of ${VIEWS.length})` : `gate_sky: PASS (${VIEWS.length} views)`);
process.exit(fail ? 1 : 0);
