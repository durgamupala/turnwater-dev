// Evaluate a JS expression in the running game page: node tools/game/probe.mjs "<query>" "<expr>"
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
const [q, expr] = process.argv.slice(2);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 320, height: 200 } });
await p.goto(`http://localhost:5173/?${q}&shot`); await p.waitForFunction(() => window.__ready, null, { timeout: 120000 });
console.log(JSON.stringify(await p.evaluate(expr)));
await b.close();
