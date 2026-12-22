// node tools/game/retex.mjs views <id> <outdir>   |   bake <id> <albedo_grid.png> <outdir>   (vite on 5185; see game/src/dev/retex.ts)
import { createRequire } from 'module'; import fs from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright'); const [cmd, id, a, out] = process.argv.slice(2);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); const p = await b.newPage(); p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log(m.text()); });
await p.goto('http://localhost:5185/retex.html'); await p.waitForFunction(() => window.__ready); p.setDefaultTimeout(400000); const dec = (u) => Buffer.from(u.split(',')[1], 'base64');
const v = await p.evaluate((i) => window.retex.views(i), id);
if (cmd === 'views') { fs.mkdirSync(a, { recursive: true }); for (const k of ['beauty', 'shade', 'base']) fs.writeFileSync(`${a}/${id}_${k}.png`, dec(v[k])); console.log(id, v.size); }
else { const r = await p.evaluate((g) => window.retex.bake(g), 'data:image/png;base64,' + fs.readFileSync(a).toString('base64')); fs.mkdirSync(out, { recursive: true }); for (const [k, v] of Object.entries(r)) { fs.writeFileSync(`${out}/${id}__${k.replace(/\W+/g, '_')}.jpg`, dec(v.png)); console.log(id, k, 'texels seen', v.seen.toFixed(3), 'gain', v.gain.map((x) => x.toFixed(2)).join(' ')); } }
await b.close();
