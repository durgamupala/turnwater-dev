// Battlefield prop captures in the GAME renderer (hall view) at the distances the player sees them: 50 m up (FARZ-style
// far views, as tools/factory/hall_far_gun.mjs), a 25 m swoop, 10 m, 5 m and 2.5 m close-ups.
//   node views.mjs OUTDIR id1,id2 [size=768]       (vite on :5173 in game/; stage.py first)
// Camera distance is set in metres: zoom = hall framing distance / wanted distance.
import { createRequire } from 'module'; import fs from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [out, idsArg, S = 768] = process.argv.slice(2); const ids = idsArg.split(',');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +S, height: +S }, deviceScaleFactor: 1 });
const errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
await p.goto(`http://localhost:5173/?view=hall&id=${ids[0]}&shot`, { waitUntil: 'load' });
await p.waitForFunction(() => window.__ready && window.__factoryShow, null, { timeout: 300000 });
const frames = (n) => p.evaluate((n) => new Promise((r) => { let k = 0; const f = () => (++k >= n ? r() : requestAnimationFrame(f)); requestAnimationFrame(f); }), n);
const V = (process.env.VIEWS || 'far50_a:30:58:50,far50_b:205:52:50,mid25:120:38:25,swoop10:40:28:10,low5:330:14:5,close:20:16:2.6,end:95:10:4.5').split(',').map((s) => s.split(':'));
for (const id of ids) {
  const d = `${out}/${id}`; fs.mkdirSync(d, { recursive: true });
  let info; try { info = await p.evaluate((id) => window.__factoryShow(id), id); } catch (e) { console.log('FAIL', id, e.message); continue; }
  await frames(3);
  const base = await p.evaluate(() => { const c = window.__cam; const m = window.__model; const r = m.size.length() / 2; return r / Math.tan(c.fov * Math.PI / 360) / 0.62; });
  for (const [n, y, e, D, ox = 0, oy = 0, oz = 0] of V) {
    await p.evaluate(([y, e, z, o]) => window.__factoryView(y, e, z, o), [+y, +e, base / +D, [+ox, +oy, +oz]]);
    await frames(4); await p.screenshot({ path: `${d}/${n}.jpg`, type: 'jpeg', quality: 90, timeout: 240000 });
  }
  fs.writeFileSync(`${d}/info.json`, JSON.stringify({ id, ...info, base, errors: errs.splice(0) }));
  console.log('DONE', id, info.size.map((v) => v.toFixed(2)).join('x'));
}
await b.close();
