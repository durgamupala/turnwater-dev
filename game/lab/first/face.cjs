// node lab/first/face.cjs OUT.png steps.json : close pictures of people taken straight from the canvas (see.cjs hangs on them)
const { chromium } = require('playwright'), fs = require('fs'); (async () => { const l = JSON.parse(fs.readFileSync(process.argv[3])), b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 480, height: 480 } }); p.on('pageerror', (e) => console.log('ERR', e.message.slice(0, 200)));
await p.goto('http://127.0.0.1:5210/first.html?hand&dpr=1' + (process.env.Q || '')); await p.waitForFunction(() => window.ready, null, { timeout: 120000 }); let i = 0;
await p.evaluate(() => { first.go(true); window.F = first; window.S = F.sim; window.requestAnimationFrame = () => 0; });
for (const [js] of l) { const r = await p.evaluate((js) => { const t = performance.now(); new Function(js)(); { const d = F.film.draw; F.film.draw = () => {}; for (let i = 0; i < 30; i++) F.run(1 / 30); F.film.draw = d; F.run(1 / 30); } const u = F.film.gl.domElement.toDataURL('image/png'); return [u, (S.dbg ?? '') + S.phase + ' ' + ((performance.now() - t) | 0) + ' ms ' + S.foes.length]; }, js); console.log(r[1]); fs.writeFileSync(`/tmp/face_${i++}.png`, Buffer.from(r[0].split(',')[1], 'base64')); } await b.close();
require('child_process').execSync(`python3 -c "
from PIL import Image
im=[Image.open(f'/tmp/face_{i}.png').convert('RGB') for i in range(${i})]
w,h=im[0].size;s=Image.new('RGB',(w*3,h*((len(im)+2)//3)))
for i,m in enumerate(im): s.paste(m,(i%3*w,i//3*h))
s.save('${process.argv[2]}')"`); })();
