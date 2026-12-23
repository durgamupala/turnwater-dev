// Factory audit captures: 8 sides + 2 high views + 4 close-ups per item, in the GAME renderer (hall view).
// node tools/factory/hall_audit.mjs OUTDIR id1,id2,... [size=1024]   (vite on :5173 in game/ first)
// Each item -> OUTDIR/<id>/s000..s315.jpg, hi045/hi225.jpg, c_base_f/c_base_b/c_top/c_mid.jpg + sheet built later.
import { createRequire } from 'module'; import fs from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [out, idsArg, S = 1024] = process.argv.slice(2); const ids = idsArg.split(',');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +S, height: +S }, deviceScaleFactor: 1 });
const errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
await p.goto(`http://localhost:5173/?view=hall&id=${ids[0]}&shot`, { waitUntil: 'load' });
await p.waitForFunction(() => window.__ready && window.__factoryShow, null, { timeout: 300000 });
const frames = (n) => p.evaluate((n) => new Promise((r) => { let k = 0; const f = () => (++k >= n ? r() : requestAnimationFrame(f)); requestAnimationFrame(f); }), n);
for (const id of ids) {
  const d = `${out}/${id}`; fs.mkdirSync(d, { recursive: true });
  let info; try { info = await p.evaluate((id) => window.__factoryShow(id), id); } catch (e) { console.log('FAIL', id, e.message); continue; }
  const [sx, sy, sz] = info.size; const views = [];
  for (let a = 0; a < 360; a += 45) views.push([`s${String(a).padStart(3, '0')}`, a, 12, 1, [0, 0, 0]]);
  views.push(['hi045', 45, 55, 1, [0, 0, 0]], ['hi225', 225, 55, 1, [0, 0, 0]]);
  views.push(['c_base_f', 20, 8, 3, [0, -sy * 0.4, 0]], ['c_base_b', 200, 8, 3, [0, -sy * 0.4, 0]], ['c_top', 110, 35, 3, [0, sy * 0.4, 0]], ['c_mid', 290, 15, 3.5, [0, 0, 0]]);
  for (const [n, y, e, z, o] of views.filter((v) => !process.env.VIEWS || process.env.VIEWS.split(",").includes(v[0]))) {
    await p.evaluate(([y, e, z, o]) => window.__factoryView(y, e, z, o), [y, e, z, o]);
    await frames(4); await p.screenshot({ path: `${d}/${n}.jpg`, type: 'jpeg', quality: 88, timeout: 240000 });
  }
  fs.writeFileSync(`${d}/info.json`, JSON.stringify({ id, ...info, errors: errs.splice(0) }));
  console.log('DONE', id, info.size.map((v) => v.toFixed(2)).join('x'));
}
await b.close();
