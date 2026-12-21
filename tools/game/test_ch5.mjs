// Chapter 5 check (iPhone size): each wave, press HOLD (finger 1) and tap every fading thing's pin (finger 2); at the last cut keep
// the bone flute. Expects: every wave kept, the flute kept and the knapping stones lost, tw:complete with 'songs-6', no page errors.
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 390, height: 844 } }); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto('http://localhost:5173/?view=world&ch=5&time=dusk&q=0.2&scatter=0&nostory');
await p.waitForFunction(() => window.__ready, null, { timeout: 240000 });
await p.evaluate(() => { window.__done = null; addEventListener('tw:complete', (e) => { window.__done = e.detail; }); });
const hold = await p.locator('button', { hasText: 'Hold' }).boundingBox();
const t0 = Date.now();
for (let k = 0; k < 200; k++) {
  const st = await p.evaluate(() => { const c = window.__ch5; return { wave: c.wave, fading: c.items.filter((i) => i.state === 'fading').map((i) => i.id), done: window.__done }; });
  if (st.done) break;
  if (st.fading.length) {
    await p.mouse.move(hold.x + hold.width / 2, hold.y + hold.height / 2); await p.mouse.down(); await p.waitForTimeout(600);
    await p.evaluate((final) => { const c = window.__ch5; for (const it of c.items) if (it.state === 'fading' && (!final || it.id === 'bone_flute'))
      it.pin.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 7, bubbles: true })); }, st.wave === 3);
    await p.waitForTimeout(400); await p.mouse.up();
  }
  await p.waitForTimeout(500);
}
const r = await p.evaluate(() => ({ done: window.__done, items: window.__ch5.items.map((i) => i.id + ':' + i.state) }));
console.log(JSON.stringify(r), ((Date.now() - t0) / 1000).toFixed(0) + ' s', errs.join('; '));
await b.close(); process.exit(r.done?.outcome === 'songs-6' && !errs.length ? 0 : 1);
