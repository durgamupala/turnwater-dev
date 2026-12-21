// Chapter "Green Fire" check (iPhone size): wait for Ama, let her drop the green stone in; press HOLD (finger 1) and tap
// each thing's pin (finger 2); release; fast-forward while she fetches them; then tap the canvas in time with her bellows
// squeezes. Expects tw:complete with 'bead-3-<n>', Ama kept >= 11 m from the player, no page errors.
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 390, height: 844 } }); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto('http://localhost:5173/?view=world&ch=8&time=night&q=0.2&scatter=0&nostory');
await p.waitForFunction(() => window.__ready, null, { timeout: 240000 });
await p.waitForFunction(() => !document.querySelector('#ld.on'), null, { timeout: 60000 });
await p.waitForFunction(() => window.__tribe && window.__tribe.ama(), null, { timeout: 240000 });
await p.evaluate(() => { window.__done = null; addEventListener('tw:complete', (e) => { window.__done = e.detail; }); });
const ff = (s) => p.evaluate(async (s) => { const c = window.__ch8; for (let i = 0; i < s * 10 && !window.__done; i++) { c.update(c.powers.scale * 0.1, 0.1); if (i % 10 === 0) await new Promise((r) => setTimeout(r, 15)); } }, s);
await ff(8);
const st0 = await p.evaluate(() => ({ s: window.__ch8.amaState, stone: window.__ch8.stoneIn }));
const hold = await p.locator('button', { hasText: 'Hold' }).boundingBox();
await p.mouse.move(hold.x + hold.width / 2, hold.y + hold.height / 2); await p.mouse.down(); await p.waitForTimeout(300);
await p.evaluate(() => { const c = window.__ch8; c.powers.update(0.5); for (const l of c.levers) l.pin.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 7, bubbles: true })); });
await p.evaluate(() => { const c = window.__ch8; for (let i = 0; i < 14; i++) c.update(0, 0.1); });
await p.mouse.up(); await p.evaluate(() => { window.__ch8.powers.update(2); });
await ff(30);
const mid = await p.evaluate(() => ({ s: window.__ch8.amaState, lev: window.__ch8.levers.map((l) => l.id + ':' + l.state), pumping: window.__ch8.pumping }));
// breaths: one tap per squeeze, right on the beat
await p.evaluate(async () => { const c = window.__ch8, cv = document.querySelector('canvas'); let last = 0;
  for (let i = 0; i < 1400 && !window.__done; i++) { c.update(0.05, 0.05);
    if (c.pumping && c.beatT < last) cv.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 9, bubbles: true, clientX: 195, clientY: 500 }));
    last = c.beatT; if (i % 20 === 0) await new Promise((r) => setTimeout(r, 10)); } });
await ff(7);
const r = await p.evaluate(() => { const c = window.__ch8, a = window.__tribe.ama(); return { done: window.__done, heat: Math.round(c.heat), good: c.good, clock: Math.round(c.clock), amaDist: +a.root.position.distanceTo(c.camera.position).toFixed(1) }; });
console.log(JSON.stringify({ st0, mid, r }), errs.join('; '));
await b.close(); process.exit(r.done?.id === 'ch8' && /^bead-3-\d+$/.test(r.done.outcome) && r.amaDist >= 11 && !errs.length ? 0 : 1);
