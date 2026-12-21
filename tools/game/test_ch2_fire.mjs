// Ch2 lesson one: hold the long spark, drag tinder under it (API ray from above), release, it catches for one breath.
// node tools/game/test_ch2.mjs   (vite on :5173)
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 480, height: 270 } });
await p.goto('http://localhost:5173/?view=world&ch=2&q=0.3&scatter=0&hold&fly=0.4&fire=catch&shot');
await p.waitForFunction(() => window.__ready, null, { timeout: 180000 });
await p.waitForTimeout(1500);
const r1 = await p.evaluate(() => { const c = window.__ch2, V = c.L.constructor; const t = c.tinder.find((k) => k.id === 'wood_shavings');
  const down = (x, z) => ({ origin: new V(x, c.L.y + 3, z), direction: new V(0, -1, 0), distanceToPoint(q) { return Math.hypot(q.x - x, q.z - z); } });
  const grabbed = c.grabAt(down(t.m.root.position.x, t.m.root.position.z)); c.dragTo(down(c.L.x + 0.03, c.L.z)); c.drop();
  return { state: c.state, grabbed, d: Math.hypot(t.m.root.position.x - c.L.x, t.m.root.position.z - c.L.z) }; });
await p.evaluate(() => { window.__ch2.powers.holding = false; });
await p.waitForFunction(() => window.__ch2.state !== 'frozen', null, { timeout: 90000 }).catch(() => {});   // swiftshader frames are slow
await p.waitForTimeout(4000); const r2 = await p.evaluate(() => ({ state: window.__ch2.state, on: window.__ch2.caughtOn, fire: window.__fire?.level })); await p.screenshot({ path: '/tmp/shots/ch2_catch.png' });
console.log(JSON.stringify({ r1, r2 }));
const ok = r1.state === 'frozen' && r1.grabbed && r1.d < 0.1 && r2.state === 'caught' && r2.on === 'wood_shavings';
console.log(ok ? 'PASS' : 'FAIL'); await b.close(); process.exit(ok ? 0 : 1);
