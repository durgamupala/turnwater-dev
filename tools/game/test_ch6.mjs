// Chapter 6 check (iPhone size): crane shot ends in the strategy view; real taps pick needs (chips) and mark the ground; the
// family card and the last-day card are answered by tapping their buttons; time is fast-forwarded in-page (headless frames are
// slow); the snow test fires tw:complete. Expects things built, both choices recorded, an outcome, no page errors.
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 390, height: 844 } }); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto('http://localhost:5173/?view=world&ch=6&time=partly_cloudy&q=0.2&scatter=0&nostory');
await p.waitForFunction(() => window.__ready, null, { timeout: 240000 });
await p.evaluate(() => { window.__done = null; addEventListener('tw:complete', (e) => { window.__done = e.detail; }); });
const ff = (s) => p.evaluate(async (s) => { const c = window.__ch6; for (let i = 0; i < s * 4; i++) { c.update(0.25, 0.25); if (i % 8 === 0) await new Promise((r) => setTimeout(r, 20)); } }, s);
await ff(6);   // crane shot
await p.waitForFunction(() => !document.querySelector('#ld.on'), null, { timeout: 60000 });   // the loading screen has faded
console.log('phase after crane', await p.evaluate(() => window.__ch6.phase));
const chip = async (n) => { await p.getByRole('button', { name: n, exact: true }).dispatchEvent('pointerdown'); };
// a finger tap on the canvas: down + up dispatched together (headless frames take seconds, so real mouse down/up would arrive
// seconds apart and read as a long press, not a tap)
const tapAt = (x, y) => p.evaluate(([x, y]) => { const el = document.querySelector('canvas'); const o = { pointerId: 5, pointerType: 'touch', clientX: x, clientY: y, bubbles: true, isPrimary: true };
  el.dispatchEvent(new PointerEvent('pointerdown', o)); el.dispatchEvent(new PointerEvent('pointerup', o)); }, [x, y]);
await chip('SHELTER'); for (const [x, y] of [[120, 420], [270, 430], [200, 520]]) await tapAt(x, y);
await chip('WARMTH'); await tapAt(195, 470);
await chip('FOOD'); await tapAt(90, 500); await tapAt(300, 510);
console.log('jobs', await p.evaluate(() => [window.__ch6.jobs.map((j) => j.id), document.body.innerText.slice(0, 300)]));
await ff(40);   // family card comes up at 38 s
await p.waitForTimeout(800); await p.locator('button', { hasText: 'TAKE THEM IN' }).click({ noWaitAfter: true, timeout: 60000 });
await chip('SHELTER'); for (const [x, y] of [[150, 380], [240, 380], [330, 450]]) await tapAt(x, y);
await chip('FOOD'); await tapAt(60, 430);
await ff(75);
await p.waitForTimeout(800); await p.locator('button', { hasText: 'GATHER FOOD' }).click({ noWaitAfter: true, timeout: 60000 });
await ff(45);
for (let k = 0; k < 30 && !(await p.evaluate(() => window.__done)); k++) await ff(2);
const r = await p.evaluate(() => { const c = window.__ch6; return { done: window.__done, family: c.family, lastDay: c.lastDay, built: c.jobs.filter((j) => j.state === 'done').map((j) => j.id), counts: ['warmth', 'shelter', 'food'].map((n) => c.count(n)) }; });
console.log(JSON.stringify(r), errs.join('; '));
await b.close(); process.exit(r.done?.id === 'ch6' && r.family === true && r.lastDay === 'food' && r.built.length >= 6 && !errs.length ? 0 : 1);
