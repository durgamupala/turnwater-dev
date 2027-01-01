// Every part of a mission, two pictures of each (after A and B seconds): node tour.cjs N OUT.png part,part,...   A=3 B=12
const { chromium } = require('playwright'), { execSync } = require('child_process'); const [N, OUT, L] = process.argv.slice(2), A = +(process.env.A || 3), B = +(process.env.B || 12);
(async () => { const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 393, height: 671 } }); p.on('pageerror', (e) => console.log('ERR', e.stack.slice(0, 300)));
  await p.goto('http://127.0.0.1:5210/first.html?hand&dpr=1&skip&seed=4' + (process.env.Q || '')); await p.waitForFunction(() => window.ready, null, { timeout: 160000 }); await p.evaluate(() => { first.go(false); first.open.end(); first.go(true); }); await p.evaluate((n) => first.goTo(n), +N); const f = [];
  for (const q of L.split(',')) for (const [k, s] of [[0, A], [1, B - A]]) { const r = await p.evaluate(async ([q, k, s]) => { const F = first, S = F.sim; if (!k) try { S.start(q); } catch (e) { return "error " + e.message; } S.you.god = 1e9; const d = F.film.draw, c = F.view.draw; F.film.draw = F.view.draw = () => {}; for (let i = 0; i < s * 30; i++) F.run(1 / 30); F.film.draw = d; F.view.draw = c; F.run(1 / 30); F.run(1 / 30); return S.phase; }, [q, k, s]); const g = `${process.env.OD||'/tmp'}/tour_${N}_${f.length}.png`; await p.screenshot({ path: g }); f.push(g); if (r !== q) console.log(q, 'became', r); }
  await b.close(); execSync(`python3 -c "
from PIL import Image
f='${f}'.split(',');c=8;s=Image.new('RGB',(393*c//2,336*-(-len(f)//c)))
for i,g in enumerate(f): s.paste(Image.open(g).convert('RGB').resize((196,335),3),((i%c)*196,(i//c)*336))
s.save('${OUT}')"`); })();
