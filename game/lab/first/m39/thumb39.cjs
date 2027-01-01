// node lab/first/m39/thumb39.cjs portrait|wide a|b [name] : mission 39 with real touches: every button of every part; and that no two buttons lie on each other
const { chromium } = require('playwright'); (async () => { const [w, k] = process.argv[2] === 'wide' ? [844, 340] : [393, 671], b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), c = await b.newContext({ viewport: { width: w, height: k }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 }), p = await c.newPage(), s = await c.newCDPSession(p); p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log('CON', m.text().slice(0, 200)); }); await p.goto((process.env.URL || 'http://127.0.0.1:5210/first.html') + '?hand&dpr=1&m=39&seed=4'); await p.waitForFunction(() => window.ready || window.failed, null, { timeout: 100000 }); await p.tap('#go');
  await p.evaluate(() => { const F = first, S = F.sim; window.S = S; window.D = m39.M; const d = F.film.draw, c = F.view.draw; window.run = (s, still) => { const n = Math.round(s * 30); for (let i = 0; i < n; i++) { S.you.hp = 100; if (still || i < n - 1) { F.film.draw = F.view.draw = () => {}; F.run(1 / 30); F.film.draw = d; F.view.draw = c; } else F.run(1 / 30); } }; run(0.1); });
  const T = (type, pts) => s.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y, id]) => ({ x, y, id })) }), run = (t) => p.evaluate((t) => run(t), t), btn = () => p.evaluate(() => [...document.querySelectorAll('#stop.word, #use button')].filter((q) => getComputedStyle(q).display !== 'none' && q.getBoundingClientRect().width > 0).map((q) => { const r = q.getBoundingClientRect(); return [q.textContent, r.x + r.width / 2, r.y + r.height / 2]; })), tap = async (x, y) => { await T('touchStart', [[x, y, 5]]); await run(0.07); await T('touchEnd', []); await run(0.07); }, press = async (re) => { const l = await btn(), q = l.find((o) => re.test(o[0])); if (q) await tap(q[1], q[2]); return q ? q[0] : 'NO BUTTON ' + l.map((o) => o[0]); }, say = (n, v) => console.log(w + 'x' + k, n, JSON.stringify(v)), mid = (id) => p.evaluate((id) => { const r = document.getElementById(id).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, id), ev = (f) => p.evaluate(f);
  const over = async (n) => say('buttons ' + n, await ev(() => { const l = ['fire', 'stop', 'duck', 'stick', 'pz', 'hp', 'far', 'aim', ...document.querySelectorAll('#use button')].map((e) => (typeof e === 'string' ? document.getElementById(e) : e)).filter((e) => e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 0).map((e) => [e.id || e.textContent, e.getBoundingClientRect()]), o = []; for (const [n, r] of l) if (r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight) o.push(n + ' off'); for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) { const a = l[i][1], b = l[j][1]; if (Math.hypot(a.x + a.width / 2 - b.x - b.width / 2, a.y + a.height / 2 - b.y - b.height / 2) < (Math.min(a.width, a.height) + Math.min(b.width, b.height)) / 2) o.push(l[i][0] + ' x ' + l[j][0]); } return o; })), pic = (n) => p.screenshot({ path: `/tmp/t39_${w}_${n}.png` });
  const drag = async (dx, dy, t) => { const [x, y] = await mid('stick'); await T('touchStart', [[x, y, 1]]); await T('touchMove', [[x + dx, y + dy, 1]]); await run(t); await T('touchEnd', []); };
  const ONLY = process.argv[4] ? new RegExp(process.argv[4]) : null, Q = process.argv[3] || 'ab', FACE = (x, z) => `first.set(Math.atan2(${x}-S.you.x,${z}-S.you.z),-0.1);`, MINE = (x, z) => `{const m=D.H.mine;m.x=${x};m.z=${z};m.v=0;S.you.x=m.x;S.you.z=m.z;}`, C = "S.foes.find(f=>f.own==='captain28')";
  /** name, what is set up, seconds, the button, seconds, what must be true */ const AIM = `{const q=S.shots[0]?.p,e=S.eye();q&&first.set(Math.atan2(q.x-e.x,q.z-e.z),Math.atan2(q.y-e.y,Math.hypot(q.x-e.x,q.z-e.z)))}`, NEXT = (p) => `S.start('p_39_${p}');`, GO = `{const q=S.goal.at;q&&D.put(q.x,q.z-1,S.you.yaw)}`, L = {
    a: [
      ['stop the truck', NEXT('yard') + `for(let i=0;i<200&&!S.shots.some(s=>s.T-s.t<1);i++)run(.04,1);` + AIM, 0.05, 'HOLD', 0.3, '[!!D.parked,S.goal.s]'],
      ['take one', `run(.5,1);` + GO, 0.3, 'TAKE', 0.4, '[...D.fit]'],
      ['take two', GO, 0.3, 'TAKE', 0.4, '[...D.fit]'],
      ['take three', GO, 0.3, 'TAKE', 0.4, '[...D.fit]'],
      ['drive on', `D.put(2003,28,0)`, 0.5, 'DRIVE ON', 1, 'D.C.go'],
      ['halt', `run(3,1)`, 0.1, null, 0, 'D.C.head.v'],
      ['quiet', NEXT('quiet'), 0.5, 'DRIVE ON', 1, 'D.C.go'],
      ['quiet halt', ``, 0.5, 'HALT', 1, 'D.C.go'],
      ['duck', ``, 0.2, 'DUCKHOLD', 0.5, 'S.you.duck'],
      ['wake', `{const c=D.C.l[3];c.st='sleep';D.put(c.x+2,c.z+2.5,-1.5)}`, 0.2, 'WAKE', 0.3, 'D.C.l[3].st'],
      ['loaf', `{const w=S.pals.find(f=>f.own==='watch');D.put(w.x+1.2,w.z,-1.5)}`, 0.1, 'LOAF', 0.5, 'D.stock'],
      ['bread', NEXT('goran') + `{const m=S.pals.find(f=>f.own==='guard');D.put(m.x,m.z-1.2,0)}`, 0.3, 'GIVE BREAD', 0.5, 'D.stock'],
      ['talk', `D.put(D.goran.x,D.goran.z-1.5,0)`, 0.1, 'TALK', 2.6, 'S.offers.map(o=>o.s)'],
      ['answer', ``, 0.1, '.', 2.6, '[S.goal.s,S.goal.n]'],
      ['fists', NEXT('goran') + `run(.3,1);D.put(D.goran.x,D.goran.z-1.5,0)`, 0.2, 'FISTS', 1, 'S.foes.length'],
      ['hit', `{const f=S.foes[0];D.put(f.x,f.z-1,0)}`, 0.3, 'HIT', 0.6, 'S.foes[0]&&S.foes[0].hp'],
    ], b: [
      ['shoot', NEXT('field'), 1, 'FIRE', 0.3, 'S.you.ammo'],
      ['field on', ``, 0.1, 'DRIVE ON', 0.3, 'D.C.go'],
      ['planks', `{const h=D.holes[0];D.put(h.z&&2000+h.z*0+ (S.goal.at?S.goal.at.x:0)-2000+2.5,h.z,-1.5)}`, 0.2, 'LAY PLANKS', 3.4, 'D.holes[0].k'],
      ['knock', `{const c=D.C.l[1];c.st='scared';D.put(c.x+2,c.z+2.5,-1.5)}`, 0.2, 'KNOCK', 0.3, 'D.C.l[1].st'],
      ['shell', `for(let i=0;i<400&&!S.shots.some(s=>s.T-s.t<1);i++)run(.05,1);` + AIM, 0.05, 'HOLD', 0, 'S.shots.map(s=>s.held)'],
      ['turn gun', NEXT('ring') + `D.put(D.guns[0].x,D.guns[0].z+2.3,3.14);S.foes=[]`, 0.3, 'TURN IT', 3.6, 'D.guns[0].spiked'],
      ['light', NEXT('smoke') + 'run(0.3);' + GO, 0.3, 'LIGHT', 0.3, 'D.pots.length'],
      ['throw', NEXT('throw'), 1, 'THROW', 0.3, '[D.stock,D.loaves.length]'],
      ['fetch', `D.stock=0;{const c=D.C.l[0];D.put(c.x+2.2,c.z+1.5,-1.5)}`, 0.8, 'FETCH', 0.3, 'D.stock'],
      ['give', NEXT('share') + `for(let i=0;i<80&&!S.offers.length;i++)run(.1,1)`, 0.1, 'BREAD', 0.3, 'S.goal.n'],
      ['milk', `for(let i=0;i<80&&!S.offers.length;i++)run(.1,1)`, 0.1, 'MILK', 0.3, 'S.goal.n'],
      ['not you', `for(let i=0;i<80&&!S.offers.length;i++)run(.1,1)`, 0.1, 'NOT YOU', 0.3, 'S.goal.n'],
      ['night gun', NEXT('night'), 1, 'FIRE', 0.3, 'S.you.ammo'],
      ['line on', NEXT('line'), 0.5, 'DRIVE ON', 1, '[D.C.go,D.C.l[0].z]'],
      ['patch', `{const c=D.C.l[5];c.hp=1;D.put(c.x+2,c.z+2.5,-1.5)}`, 0.1, 'PATCH', 0.3, 'D.C.l[5].hp'],
      ['soup', NEXT('table') + `D.put(1993.5,585,0)`, 0.3, 'SOUP', 0.5, 'S.goal.n'],
      ['hands', `D.put(2007.5,591,0)`, 0.3, 'SHAKE', 0.5, 'S.goal.n'],
      ['drawing', `D.put(1993,602,0)`, 0.3, 'LOOK', 0.5, 'S.goal.n'],
      ['judge', `D.put(2007,615,0)`, 0.3, 'COUNT', 0.5, 'S.goal.n'],
      ['sit', `D.put(D.goran.x,D.goran.z-1.6,0)`, 0.3, 'SIT', 0.5, 'S.busy&&S.busy.z'],
    ] };
  const hold = async (id, t) => { const [x, y] = await mid(id); await T('touchStart', [[x, y, 3]]); await run(t); await T('touchEnd', []); await run(0.1); };
  for (const q of Q) for (const [n, set, t, b2, t2, chk] of L[q]) { if (ONLY && !ONLY.test(n)) continue; if (set) await ev(`(()=>{${set}})()`); if (t) await run(t); await over(n); let r = ''; if (b2 === 'STICK') await drag(0, -45, t2); else if (b2 === 'STICK2') await drag(45, 0, t2); else if (b2 === 'STICKN') await drag(0, -5, t2); else if (b2 === 'RUNJUMP') { const [x, y] = await mid('stick'); await T('touchStart', [[x, y, 1]]); await T('touchMove', [[x, y - 45, 1]]); await run(0.42); const d = await mid('duck'); await T('touchStart', [[x, y - 45, 1], [...d, 4]]); await run(0.1); await T('touchEnd', [[x, y - 45, 1]]); await run(t2); await T('touchEnd', []); } else if (b2 === 'JUMP') { await hold('duck', 0.1); await run(t2); } else if (b2 === 'DUCKHOLD') await hold('duck', 0.5); else if (b2 === 'FIRE') await hold('fire', t2); else if (b2 === 'HOLD') { const [x, y] = await mid('stop'); await T('touchStart', [[x, y, 2]]); await run(0.4); } else if (b2) { r = await press(new RegExp(b2)); if (t2) await run(t2); } say(n, [r, await ev(chk)]); if (b2 === 'HOLD') { await T('touchEnd', []); await run(0.3); } await pic(q + n.replace(/\W+/g, '_')); }
  await b.close(); })();
