/* whole screens with the buttons, as on the phone: node lab/first/phone.cjs OUT.png STEPS.json ; each step a list with one JS string (F = first, S = F.sim). W, H = size, Q='&m=3', URL */
const { chromium } = require('playwright'), fs = require('fs'); (async () => { const l = JSON.parse(fs.readFileSync(process.argv[3])), W = +(process.env.W || 393), H = +(process.env.H || 671), T = process.argv[2].replace(/\W/g, '_'); const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: W, height: H } }); p.setDefaultTimeout(100000); p.on('pageerror', (e) => console.log('ERR', e.message.slice(0, 300)));
await p.goto((process.env.URL || 'http://127.0.0.1:5210/first.html') + '?hand&dpr=1' + (process.env.Q || '')); await p.waitForFunction(() => window.ready || window.failed, null, { timeout: 100000 }); await p.evaluate(() => { first.go(true); window.F = first; window.S = F.sim; window.requestAnimationFrame = () => 0; });
let i = 0; for (const [js] of l) { const d = await p.evaluate((js) => { S.dbg = ''; new Function(js)(); const d = F.film.draw; F.film.draw = () => {}; for (let i = 0; i < 24; i++) F.run(1 / 30); F.film.draw = d; F.run(1 / 30); return S.dbg + ' ' + S.phase; }, js); console.log(i, d); await p.screenshot({ path: `/tmp/ph${T}_${i++}.png` }); } await b.close();
require('child_process').execSync(`python3 -c "
from PIL import Image
im=[Image.open('/tmp/ph${T}_%d.png'%i).convert('RGB') for i in range(${i})];w,h=im[0].size;c=min(${process.env.C || 5},len(im));r=-(-len(im)//c);s=Image.new('RGB',(w*c,h*r))
for i,q in enumerate(im):s.paste(q,(i%c*w,i//c*h))
s.save('${process.argv[2]}')"`); })();
