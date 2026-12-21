// Chapter 7 check (iPhone size): the storm builds (fast-forwarded in-page: headless frames are slow); each gust, press HOLD
// (finger 1) and tap every loose thing's pin (finger 2); at the storm's turn tap STAY, then catch the tent. Expects
// tw:complete with 'stay-<n>-0' (nothing lost), the choice recorded, no page errors.
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 390, height: 844 } }); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto('http://localhost:5173/?view=world&ch=7&time=storm_green&q=0.2&scatter=0&nostory');
await p.waitForFunction(() => window.__ready, null, { timeout: 240000 });
await p.waitForFunction(() => !document.querySelector('#ld.on'), null, { timeout: 60000 });
await p.evaluate(() => { window.__done = null; addEventListener('tw:complete', (e) => { window.__done = e.detail; }); });
const ff = (s) => p.evaluate(async (s) => { const c = window.__ch7; for (let i = 0; i < s * 5 && !window.__done; i++) { c.update(c.powers.scale * 0.2, 0.2); if (i % 5 === 0) await new Promise((r) => setTimeout(r, 15)); } }, s);
const hold = await p.locator('button', { hasText: 'Hold' }).boundingBox(); let stay = false;
for (let k = 0; k < 120; k++) {
  const st = await p.evaluate(() => { const c = window.__ch7; return { loose: c.things.filter((t) => t.state === 'shake' || t.state === 'fly').map((t) => t.id), card: !!c.paused, done: window.__done }; });
  if (st.done) break;
  if (st.card && !stay) { await p.waitForTimeout(600); await p.locator('button', { hasText: 'STAY AND GUARD' }).click({ noWaitAfter: true, timeout: 60000 }); stay = true; continue; }
  if (st.loose.length) {
    await p.mouse.move(hold.x + hold.width / 2, hold.y + hold.height / 2); await p.mouse.down(); await p.waitForTimeout(300);
    await p.evaluate(() => { const c = window.__ch7; c.powers.update(0.5); for (const t of c.things) if (t.state === 'shake' || t.state === 'fly') t.pin.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 7, bubbles: true })); });
    await p.mouse.up(); await ff(2);
  } else await ff(1.5);
}
const r = await p.evaluate(() => { const c = window.__ch7; return { done: window.__done, choice: c.choice, things: c.things.map((t) => t.id + ':' + t.state) }; });
console.log(JSON.stringify(r), errs.join('; '));
await b.close(); process.exit(r.done?.id === 'ch7' && r.choice === 'stay' && /^stay-\d+-0$/.test(r.done.outcome) && !errs.length ? 0 : 1);
