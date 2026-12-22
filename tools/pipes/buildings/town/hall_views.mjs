// Town-round distance views in the GAME renderer (hall view), from tools/factory/hall_audit.mjs: the views a player gets
// of a big building (street 2-10 m, a car, the fields 50 m up) instead of the fixed sheet framing. VIEWS json: [[name, yaw, elev, zoom, [ox, oy, oz]], ...]
//   node hall_views.mjs OUTDIR id SIZE VIEWS.json   (needs playwright from tools/factory: run with NODE_PATH or from that dir)
// node tools/factory/hall_audit.mjs OUTDIR id1,id2,... [size=1024]   (vite on :5173 in game/ first)
// Each item -> OUTDIR/<id>/s000..s315.jpg, hi045/hi225.jpg, c_base_f/c_base_b/c_top/c_mid.jpg + sheet built later.
import { createRequire } from 'module'; import fs from 'fs';
const { chromium } = createRequire('/home/user/g6/tools/factory/hall_audit.mjs')('playwright');
const [out, idsArg, S = 1024, viewsJson] = process.argv.slice(2); const ids = idsArg.split(',');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +S, height: +S }, deviceScaleFactor: 1 });
const errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
await p.goto(`http://localhost:5173/?view=hall&id=${ids[0]}&shot`, { waitUntil: 'load' });
await p.waitForFunction(() => window.__ready && window.__factoryShow, null, { timeout: 300000 });
const frames = (n) => p.evaluate((n) => new Promise((r) => { let k = 0; const f = () => (++k >= n ? r() : requestAnimationFrame(f)); requestAnimationFrame(f); }), n);
for (const id of ids) {
  const d = `${out}/${id}`; fs.mkdirSync(d, { recursive: true });
  let info; try { info = await p.evaluate((id) => window.__factoryShow(id), id); } catch (e) { console.log('FAIL', id, e.message); continue; }
  const views = JSON.parse(fs.readFileSync(viewsJson, 'utf8'));
  for (const [n, y, e, z, o] of views) {
    await p.evaluate(([y, e, z, o]) => window.__factoryView(y, e, z, o), [y, e, z, o]);
    await frames(4); await p.screenshot({ path: `${d}/${n}.jpg`, type: 'jpeg', quality: 88, timeout: 240000 });
  }
  fs.writeFileSync(`${d}/info.json`, JSON.stringify({ id, ...info, errors: errs.splice(0) }));
  console.log('DONE', id, info.size.map((v) => v.toFixed(2)).join('x'));
}
await b.close();
