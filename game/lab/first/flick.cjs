// node lab/first/flick.cjs OUT.png : what flickers? The town stands still, the eye goes on by 3 mm six times at each place; every point that jumps is counted and drawn white. MEN=1 with people going on
const { chromium } = require('playwright'), fs = require('fs'), { execSync } = require('child_process');
const AT = JSON.parse(process.env.AT || 'null') || [[4,.05,0,-1.57,0],[20,.05,1,1.57,0],[36,.05,-1,-1.2,.05],[12,.05,-14.5,-1.57,0],[-6,5,2,1.57,-.15],[-6,5,-1,-1.57,-.05],[15.2,.3,-9,3.1,0],[50,.05,0,-1.9,.1]];
(async () => { const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), out = process.argv[2] || '/tmp/flick.png', men = !!process.env.MEN;
  const N = Number(process.env.N || 3), res = [];
  await Promise.all([...Array(N)].map(async (_, w) => { const JS = process.env.JS; const p = await b.newPage({ viewport: { width: 671, height: 393 }, deviceScaleFactor: 1 }); p.on('pageerror', (e) => console.log('ERR', e.message.slice(0, 300)));
    await p.goto((process.env.URL || 'http://127.0.0.1:5210/first.html') + '?hand&dpr=1' + (process.env.Q || '')); await p.waitForFunction(() => window.ready || window.failed, null, { timeout: 170000 });
    for (let i = w; i < AT.length; i += N) { const a = AT[i]; await p.evaluate(([a, men, place]) => { const F = first, S = F.sim; if (!window.gone) { window.gone = 1; F.go(true); S.start(place); S.you.gun = 'rifle'; for (const e of document.querySelectorAll('body > *')) if (!e.querySelector('canvas') && e.tagName !== 'CANVAS') e.style.opacity = 0; for (let k = 0; k < 20; k++) F.run(1 / 30); } window.go = (d) => { S.you.god = 9; S.hint = ''; Object.assign(S.you, { x: a[0] + Math.sin(a[3]) * d, y: a[1], z: a[2] + Math.cos(a[3]) * d, vy: 0 }); F.set(a[3], a[4]); if (!men) { S.hooks = []; S.part = null; S.foes.length = 0; S.pals.length = 0; S.shots.length = 0; S.bullets.length = 0; } F.run(men ? 1 / 60 : 0.00001); }; for (let k = 0; k < 12; k++) window.go(0); }, [a, men, process.env.PART || 'wall']); if (JS) { console.log(await p.evaluate(JS)); await p.evaluate(() => { for (let k = 0; k < 4; k++) window.go(0); }); }
      for (let k = 0; k < 7; k++) { await p.evaluate((d) => window.go(d), k * Number(process.env.STEP || 0.003)); await p.screenshot({ path: `/tmp/fl${process.pid}_${i}_${k}.png` }); } } }));
  await b.close(); console.log(execSync(`cd /tmp && python3 - <<'P'
from PIL import Image
import numpy as np
n=${AT.length}; W=[]
for i in range(n):
  a=np.stack([np.asarray(Image.open(f'/tmp/fl${process.pid}_{i}_{k}.png').convert('RGB')).astype(int) for k in range(7)])
  j=np.abs(a[1:]-a[:-1]).max(3); m=(j>40).sum(0); print(i, 'jumping points', int((m>0).sum()), 'often', int((m>2).sum()), 'mean', round(float(j.mean()),2))
  h=np.clip(m*60+j.max(0),0,255).astype('uint8'); W.append(np.hstack([a[0].astype('uint8'), np.dstack([h]*3)]))
c=2; H=W[0].shape; s=Image.new('RGB',(H[1]*c,H[0]*((n+c-1)//c)))
for i,w in enumerate(W): s.paste(Image.fromarray(w),(i%c*H[1],i//c*H[0]))
s.save('${out}')
P
${process.env.KEEP ? 'true' : 'rm -f /tmp/fl' + process.pid + '_*'}`).toString()); })();
