// Measure each title-screen scene's download (bytes until the view is ready) -> game/public/ui/loadsize.json,
// which the loading bar divides by. node tools/game/measure_load.mjs [base=http://localhost:5173/]
import { createRequire } from 'module'; import fs from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const base = process.argv[2] ?? 'http://localhost:5173/';
const scenes = ['highward', 'ch1', 'ch2', 'ch4', 'valley', 'orbit']; const out = {};
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
for (const s of scenes) {
  const p = await b.newPage({ viewport: { width: 390, height: 844 } });
  await p.goto(`${base}?s=${s}`); await p.waitForFunction(() => window.__ready, null, { timeout: 400000 });
  out[s] = await p.evaluate(() => window.__loadedAtReady ?? window.__loaded()); console.log(s, (out[s] / 1e6).toFixed(1), 'MB'); await p.close();
}
await b.close(); fs.writeFileSync(new URL('../../game/public/ui/loadsize.json', import.meta.url), JSON.stringify(out) + '\n');
