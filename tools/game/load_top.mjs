// Top files each scene fetches before it is ready (bytes): node tools/game/load_top.mjs [scenes...] > out.json
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const scenes = process.argv.slice(2).length ? process.argv.slice(2) : ['highward', 'ch1', 'ch2', 'ch4'];
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); const out = {};
for (const s of scenes) {
  const p = await b.newPage({ viewport: { width: 390, height: 844 } }); const files = {}; let ready = false;
  p.on('response', async (r) => { if (ready) return; try { const body = await r.body(); if (r.url().startsWith('blob:')) return; files[r.url().replace(/^https?:\/\/[^/]+\//, '').replace(/\?.*/, '')] = body.length; } catch {} });
  await p.goto(`http://localhost:5173/?s=${s}`); await p.waitForFunction(() => window.__ready, null, { timeout: 400000 }); ready = true;
  const top = Object.entries(files).sort((a, b) => b[1] - a[1]); const tot = top.reduce((a, [, v]) => a + v, 0);
  out[s] = { total_mb: +(tot / 1e6).toFixed(1), top: top.slice(0, 30).map(([f, v]) => [f, +(v / 1e6).toFixed(2)]) }; console.error(s, out[s].total_mb); await p.close();
}
await b.close(); console.log(JSON.stringify(out, null, 1));
