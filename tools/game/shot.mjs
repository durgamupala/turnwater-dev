// Capture the game in headless Chromium: node tools/game/shot.mjs "<query>" out.png [w] [h] [waitMs]
// (run `npx vite --port 5173` in game/ first). Waits for window.__ready, then a few frames.
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [q, out, w = 640, h = 640, wait = 2500] = process.argv.slice(2);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1 });
const logs = []; p.on('console', (m) => logs.push(m.type() + ': ' + m.text())); p.on('pageerror', (e) => logs.push('ERR ' + e.message));
await p.goto(`http://localhost:${process.env.PORT ?? 5173}/?${q}&shot`, { waitUntil: 'load' });
await p.waitForFunction(() => window.__ready, null, { timeout: 180000 }).catch(() => logs.push('TIMEOUT waiting for __ready'));
await p.waitForTimeout(+wait);
await p.screenshot({ path: out, timeout: 240000 });
const errs = logs.filter((l) => /^(error|ERR|TIMEOUT|log: SKY)/.test(l)); if (errs.length) console.log(errs.slice(0, 8).join('\n'));
await b.close();
