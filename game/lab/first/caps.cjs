// node lab/first/caps.cjs OUT.png : an iPhone's exp2() is a hair off; are the men's caps still there when ours is made to be off too? The old shader loses them all
const { chromium } = require('playwright'), { execSync } = require('child_process'); (async () => { const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let n = 0;
  for (const off of ['1.0', '1.0000004', '0.9999996']) { const p = await b.newPage({ viewport: { width: 500, height: 400 } }); p.on('pageerror', (e) => console.log('ERR', e.message.slice(0, 200))); p.on('console', (m) => { if (m.type() === 'error') console.log('CON', m.text().slice(0, 300)); });
    await p.route('**/next/crowd.ts*', async (r) => { const a = await r.fetch(), t = await a.text(), q = t.replace(/exp2\((kit|n \+ 1\.0)\)/g, `(exp2($1) * ${off})`).replace(/\/ (\d+)\.0(?=[),])/g, `/ ($1.0 * ${off})`); if (q === t) console.log('nothing changed'); await r.fulfill({ response: a, body: q }); });
    await p.goto('http://127.0.0.1:5210/first_probe.html'); await p.waitForFunction(() => window.ready || window.failed, null, { timeout: 90000 }); const f = await p.evaluate(() => window.failed); if (f) console.log(f);
    await p.evaluate(() => { for (let i = 0; i < 12; i++) { const id = crowd.add('soldier', { coat: 0x7d8794, gear: 0x5b4a36, man: i % 3, tone: i % 4, hat: i < 9 ? 'cap' : 'slouch', beard: i % 5 === 0 ? 2 : 0 }); crowd.set(id, 20 + (i % 6) * 0.7, 0, (i / 6 | 0) * 1.2, 0, i % 2 ? 'IdleA' : 'AimA', 1); } for (let i = 0; i < 4; i++) shot([21.8, 1.7, 4.2, 21.8, 1.2, 0]); }); await p.screenshot({ path: `/tmp/cap${n++}.png` }); await p.close(); }
  await b.close(); execSync(`cd /tmp && python3 -c "
from PIL import Image
im=[Image.open(f'/tmp/cap{i}.png').convert('RGB') for i in range(${n})]
s=Image.new('RGB',(500*${n},400))
for i,m in enumerate(im): s.paste(m,(i*500,0))
s.save('${process.argv[2]}')"`); })();
