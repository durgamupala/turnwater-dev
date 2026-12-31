// node lab/first/probe.cjs out.jpg "page js making things" cam1 cam2 ... : pictures of the parts, side by side
const { chromium } = require('playwright'), { execSync } = require('child_process'); (async () => { const [out, js, ...cams] = process.argv.slice(2); const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 393, height: 760 } }); p.on('pageerror', (e) => console.log('ERR', e.message.slice(0, 300))); p.on('console', (m) => { if (m.type() === 'error') console.log('CON', m.text().slice(0, 300)); });
  await p.goto('http://127.0.0.1:5210/' + (process.env.PAGE || 'first_probe.html') + (process.env.Q || '')); await p.waitForFunction(() => window.ready || window.failed, null, { timeout: 90000 }); const f = await p.evaluate(() => window.failed); if (f) { console.log(f); process.exit(1); } console.log('loaded', await p.evaluate(() => Math.round(ms)));
  if (js) console.log(JSON.stringify(await p.evaluate(js))); let i = 0; for (const c of cams) { const t = Date.now(); console.log(c, await p.evaluate((c) => { shot(c); return shot(c); }, c.split(',').map(Number)), Date.now() - t, 'ms'); await p.screenshot({ path: `/tmp/pr${i++}.png` }); }
  await b.close(); execSync(`cd /tmp && python3 -c "
from PIL import Image
im=[Image.open(f'/tmp/pr{i}.png').convert('RGB') for i in range(${i})]
s=Image.new('RGB',(393*${i},760))
for i,m in enumerate(im): s.paste(m,(i*393,0))
s.save('${out}')"`); })();
