// Chapter 4 check: hold time, aim the frozen bolt at the clay pit, release -> it strikes there and fired bowls appear.
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 320, height: 240 } }); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto('http://localhost:5173/?view=world&ch=4&q=0.2&scatter=0');
await p.waitForFunction(() => window.__ready, null, { timeout: 240000 });
const r = await p.evaluate(async () => { const c = window.__ch4; c.bolt.play(); c.powers.holding = true; c.powers.scale = 0; c.update(0, 0.016);
  c.setAim('clay_pit'); c.powers.holding = false; c.powers.scale = 1; c.update(0.001, 0.016); for (let k = 0; k < 60 && !c.fired; k++) await new Promise((r) => setTimeout(r, 1000)); return { struck: c.struck, fired: c.fired }; });
console.log(JSON.stringify(r), errs.join('; '));
await b.close(); process.exit(r.struck === 'clay_pit' && r.fired && !errs.length ? 0 : 1);
