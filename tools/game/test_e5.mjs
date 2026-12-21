// Era V "The Unbuilt Machine" check: choose a design, the test pilot (window.__e5.auto) flies her to the meadow at 4x
// sim speed; expects a landing (rewinds allowed), tw:complete with the chosen outcome, and no page or console errors.
//   node tools/game/test_e5.mjs [daring|safe] [port]
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const d = process.argv[2] ?? 'safe', port = process.argv[3] ?? '5173';
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();   const errs = [];   // a phone: touch, coarse pointer
p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
await p.goto(`http://localhost:${port}/?s=e5&nostory&q=0.2&scatter=0&blades=0&litter=0&reeds=0&norefl&csm=0`);
await p.waitForFunction(() => window.__ready, null, { timeout: 240000 });
await p.evaluate((d) => { window.__done = null; addEventListener('tw:complete', (e) => { window.__done = e.detail; }); const c = window.__e5; c.warp = 4; c.choose(d); c.auto = true; }, d);
await p.waitForFunction(() => window.__done || window.__e5.rewinds > 4, null, { timeout: 900000, polling: 1000 });
const r = await p.evaluate(() => ({ done: window.__done, state: window.__e5.state }));
console.log(JSON.stringify(r), errs.join('; '));
await b.close(); process.exit(r.done?.id === 'e5' && r.done.outcome === d && !errs.length ? 0 : 1);
