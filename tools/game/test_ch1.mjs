// Chapter 1 play-through check: walk the walker onto each fire site (by teleport) and expect all three found.
//   node tools/game/test_ch1.mjs   (vite on :5173)
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 320, height: 240 } }); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto('http://localhost:5173/?view=world&ch=1&q=0.2&time=noon&scatter=0');
await p.waitForFunction(() => window.__ready, null, { timeout: 240000 });
const r = await p.evaluate(async () => { const c = window.__ch1; const out = [];
  for (const s of c.states) { const pos = s.site.pos.clone(); for (let k = 0; k < 5; k++) c.update(pos, 0.1, 0.1); out.push([s.site.kind, s.found]); }
  return { out, done: c.done }; });
console.log(JSON.stringify(r), errs.length ? 'ERRORS ' + errs.join('; ') : '');
await b.close(); process.exit(r.done && !errs.length ? 0 : 1);
