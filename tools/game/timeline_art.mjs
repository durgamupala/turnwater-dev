// Loading and share art for the Daily Rift and the timeline, shot from the timeline screen itself (planet only):
//   node tools/game/timeline_art.mjs     (dev server on 5173) -> game/public/ui/art_daily.webp, art_timeline.webp
import { createRequire } from 'module';
import { writeFileSync } from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const D = 20809, base = { archive: ['hand_axe', 'bone_flute', 'reed_basket'], taken: [], streak: 2, topStreak: 2, first: D - 9, settled: D, day: D, dayBest: 0, best: 0, bestDay: null, news: null };
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
for (const [name, held] of [['daily', D - 1], ['timeline', D]]) {
  const c = await b.newContext({ viewport: { width: 540, height: 675 }, deviceScaleFactor: 2 });
  await c.addInitScript((v) => { localStorage.setItem('tw.rift', v); const iv = setInterval(() => { if (window.__ready && window.__step) { window.__ui.paused = true; clearInterval(iv); } }, 5); }, JSON.stringify({ ...base, held }));
  const p = await c.newPage(); await p.clock.setFixedTime(new Date((D * 24 + 23) * 3600e3)); await p.goto('http://localhost:5173/?s=timeline'); await p.waitForFunction(() => window.__ready, null, { timeout: 60000, polling: 100 });
  const d = await p.evaluate(() => { window.__step(0.05, 80); return document.querySelector('canvas').toDataURL('image/webp', 0.84); });
  writeFileSync(new URL(`../../game/public/ui/art_${name}.webp`, import.meta.url), Buffer.from(d.split(',')[1], 'base64')); await c.close();
}
await b.close();
