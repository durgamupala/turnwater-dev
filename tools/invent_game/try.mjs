// The home page with the inventions on the lawn, played by script at phone size.   node try.mjs PORT OUT SHELF_FOLDER
import { createRequire } from 'module'; import fs from 'fs'; const { chromium } = createRequire('/home/user/turnwater-dev/game/x.js')('playwright');
const [port = '5179', out = '/tmp/try', shelf = 'invent/try/', dpr = '1', only = ''] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await (await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: +dpr, hasTouch: true })).newPage(), bad = [];
p.on('pageerror', (e) => bad.push('ERR ' + e.message)); p.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text())) bad.push(m.text().slice(0, 200)); });
await p.goto(`http://127.0.0.1:${port}/live.html?manual&shot&dpr=${dpr}&inventions=${encodeURIComponent(shelf)}`); await p.waitForFunction('window.__ok', null, { timeout: 90000 }); const t0 = Date.now(); await p.waitForFunction('window.__inventions', null, { timeout: 60000 }).catch(() => bad.push('no inventions object'));
const inv = await p.evaluate('window.__inventions'); console.log(JSON.stringify(inv), 'arrived', Date.now() - t0, 'ms after the house');
let n = 0; const shot = (k) => p.screenshot({ path: `${out}/${String(n++).padStart(2, '0')}_${k}.jpg`, type: 'jpeg', quality: 90 });
await p.evaluate(`(()=>{const L=__live;L.me.feet.copy(L.at(-4.2,0,-14.2));L.me.yaw=-0.35;L.me.pitch=-0.12;L.run(0.6);L.tick(1/30)})()`); await shot('lawn');
for (const id of (inv?.out ?? []).filter((x) => x.includes(only))) for (let k = 0; k < 2; k++) {
  const u = 'inv:' + id; console.log(await p.evaluate((i) => __live.uses.find((x) => x.id === i).say(), u)); await p.evaluate((i) => __live.do(i, 40), u); await p.evaluate('__live.run(0.8);__live.tick(1/30)'); await shot(id + (k ? '_used' : '_met')); console.log('  said:', await p.evaluate(`document.querySelector('.lv .say').textContent`)); }
console.log('problems', bad.length, bad.slice(0, 6)); await b.close();
