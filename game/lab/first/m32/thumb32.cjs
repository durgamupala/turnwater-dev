// node lab/first/m32/thumb32.cjs portrait|wide a|b [name] : mission 32 with real touches: every button of every part; and that no two buttons lie on each other
const { chromium } = require('playwright'); (async () => { const [w, k] = process.argv[2] === 'wide' ? [844, 340] : [393, 671], b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), c = await b.newContext({ viewport: { width: w, height: k }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 }), p = await c.newPage(), s = await c.newCDPSession(p); p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log('CON', m.text().slice(0, 200)); }); await p.goto('http://127.0.0.1:5210/first.html?hand&dpr=1&m=32&seed=4'); await p.waitForFunction(() => window.ready || window.failed, null, { timeout: 100000 }); await p.tap('#go');
  await p.evaluate(() => { const F = first, S = F.sim; window.S = S; window.D = m32.M; const d = F.film.draw, c = F.view.draw; window.run = (s, still) => { const n = Math.round(s * 30); for (let i = 0; i < n; i++) { S.you.hp = 100; if (still || i < n - 1) { F.film.draw = F.view.draw = () => {}; F.run(1 / 30); F.film.draw = d; F.view.draw = c; } else F.run(1 / 30); } }; run(0.1); });
  const T = (type, pts) => s.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y, id]) => ({ x, y, id })) }), run = (t) => p.evaluate((t) => run(t), t), btn = () => p.evaluate(() => [...document.querySelectorAll('#stop.word, #use button')].filter((q) => getComputedStyle(q).display !== 'none' && q.getBoundingClientRect().width > 0).map((q) => { const r = q.getBoundingClientRect(); return [q.textContent, r.x + r.width / 2, r.y + r.height / 2]; })), tap = async (x, y) => { await T('touchStart', [[x, y, 5]]); await run(0.07); await T('touchEnd', []); await run(0.07); }, press = async (re) => { const l = await btn(), q = l.find((o) => re.test(o[0])); if (q) await tap(q[1], q[2]); return q ? q[0] : 'NO BUTTON ' + l.map((o) => o[0]); }, say = (n, v) => console.log(w + 'x' + k, n, JSON.stringify(v)), mid = (id) => p.evaluate((id) => { const r = document.getElementById(id).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, id), ev = (f) => p.evaluate(f);
  const over = async (n) => say('buttons ' + n, await ev(() => { const l = ['fire', 'stop', 'duck', 'stick', 'pz', 'hp', 'far', 'aim', ...document.querySelectorAll('#use button')].map((e) => (typeof e === 'string' ? document.getElementById(e) : e)).filter((e) => e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 0).map((e) => [e.id || e.textContent, e.getBoundingClientRect()]), o = []; for (const [n, r] of l) if (r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight) o.push(n + ' off'); for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) { const a = l[i][1], b = l[j][1]; if (Math.hypot(a.x + a.width / 2 - b.x - b.width / 2, a.y + a.height / 2 - b.y - b.height / 2) < (Math.min(a.width, a.height) + Math.min(b.width, b.height)) / 2) o.push(l[i][0] + ' x ' + l[j][0]); } return o; })), pic = (n) => p.screenshot({ path: `/tmp/t32_${w}_${n}.png` });
  const drag = async (dx, dy, t) => { const [x, y] = await mid('stick'); await T('touchStart', [[x, y, 1]]); await T('touchMove', [[x + dx, y + dy, 1]]); await run(t); await T('touchEnd', []); };
  const ONLY = process.argv[4] ? new RegExp(process.argv[4]) : null, Q = process.argv[3] || 'ab', FACE = (x, z) => `first.set(Math.atan2(${x}-S.you.x,${z}-S.you.z),-0.1);`, MINE = (x, z) => `{const m=D.H.mine;m.x=${x};m.z=${z};m.v=0;S.you.x=m.x;S.you.z=m.z;}`, C = "S.foes.find(f=>f.own==='captain28')";
  /** name, what is set up, seconds, the button, seconds, what must be true */ const L = {
    a: [
      ['catch', `D.put(14.6,0.2,1.57)`, 1.7, 'CATCH', 0.3, 'S.coins'],
      ['look at him', `run(14,1);{const e=D.eight.find(q=>!q.found);window.e=e;}`, 0.1, null, 0, 'S.goal.s'],
      ['ask', `S.start('p_32_ask');{const q=S.part.spots(S)[0].p;D.put(q.x,q.z>0?3:-3,q.z>0?0:3.14)}`, 0.8, 'ASK', 0.5, '[S.coins,S.part.note()]'],
      ['is it you', `S.start('p_32_ask');for(let k=0;k<2;k++){const q=S.part.spots(S)[0].p;D.put(q.x,q.z>0?3:-3,q.z>0?0:3.14);run(.4,1);S.offers.find(o=>/ASK/.test(o.s)).go()};{const i=D.ask.men.find(q=>q.real).i,g=D.g,z=g.z[i];D.put(g.x[i],z-Math.sign(z)*2,z>0?0:3.14);first.set(z>0?0:3.14,-0.1)}`, 1, 'IS IT', 0.5, 'S.goal.s'],
      ['walk', `S.start('p_32_tail')`, 1, 'STICK', 1, 'S.you.x'],
      ['stop him', `S.start('p_32_hunt')`, 0.8, 'STOP', 0.5, 'S.offers.map(o=>o.s)'],
      ['grab him', `S.start('p_32_hunt');run(5,1);{const i=D.bag.i,a=D.g.yaw[i];S.you.x=D.g.x[i]-Math.sin(a)*1.0;S.you.z=D.g.z[i]-Math.cos(a)*1.0;first.set(a,0)}`, 0.07, 'GRAB', 0.3, 'S.goal.n'],
      ['jump the gap', `S.start('p_32_roofs');D.put(2009,0,1.57);S.you.y=8;first.set(1.57,0)`, 0.6, 'RUNJUMP', 0.9, '[S.you.x,S.you.y]'],
      ['buy a hat', `S.start('p_32_tail');run(1,1);{const q=D.shops.list[0];S.coins=60;D.put(q.at.x,q.at.z,q.at.z>0?0:3.14)}`, 1, 'BUY', 0.4, '[S.coins,S.offers.map(o=>o.s)]'],
    ], b: [
      ['dance', `S.start('p_32_wedding');D.put(2093.2,1.4,1.57)`, 0.7, 'DANCE', 1, 'S.offers.map(o=>o.s)'],
      ['step', ``, 0.7, 'LEFT|RIGHT|TURN', 0.2, '[D.feast.good,D.feast.miss]'],
      ['cake', `S.start('p_32_wedding');D.put(2091.5,8.6,0)`, 0.7, 'CAKE', 0.5, 'D.feast.by'],
      ['crawl', `S.start('p_32_wedding');D.put(2090.2,-8.6,1.57);first.set(1.57,0)`, 0.7, 'CRAWL', 0.5, 'D.feast.by'],
      ['crawl on', ``, 0.1, 'STICK', 2, 'S.you.x'],
      ['pie', `S.start('p_32_brawl')`, 6, 'PIE', 1, 'S.foes.map(f=>f.hp)'],
      ['begin', `S.start('p_32_steps');D.put(-2.2,0.2,1.57);first.set(1.57,0)`, 0.7, 'BEGIN', 0.5, 'S.goal.s'],
      ['steps', ``, 0.1, 'STICK', 3, 'D.n'],
      ['stop here', ``, 0.2, 'STOP', 0.5, 'S.goal.s'],
      ['come', `S.start('p_32_eight');run(2,1);{const q=S.goal.at;D.put(28.4,2.4,1.3,'rifle')}`, 0.5, 'COME', 0.5, 'S.coins'],
      ['shoot', ``, 0.2, 'FIRE', 0.3, 'S.you.ammo'],
      ['hold a shell', `S.shots.length=0;{const y=S.you,q={x:y.x+70,y:9,z:0};S.shots.push({p:{...q},o:q,v:{x:0,y:0,z:0},held:false,sent:false,t:0,T:3.7,from:0,seat:{x:0,y:0,z:0},dead:false,to:{x:y.x+2,y:1,z:y.z},arc:12})}first.set(1.57,0.1)`, 2.6, 'HOLD', 0, 'S.shots.map(s=>s.held)'],
      ['tie', `S.start('p_32_last');D.put(-1.3,5.3,-1.57)`, 0.5, 'TIE', 0.4, 'D.line'],
      ['wrong count', `S.start('p_32_last');D.put(-1.3,5.3,-1.57);run(.5,1);{const o=S.offers.find(o=>/TIE/.test(o.s));o&&o.go()};D.put(2,3,-1.57)`, 0.5, 'WRONG', 5, 'S.goal.s'],
      ['open it', `{const p=D.plan;p&&D.put(p.x,p.z,0)}`, 0.5, 'OPEN', 3, 'D.paper'],
      ['hit', `S.start('p_32_last');D.put(-6.6,0,-1.57);S.you.y=5;`, 1, 'KNOW', 0.5, 'S.offers.map(o=>o.s)'],
    ], c: [
      ['that one', `S.start('p_32_watch');run(7,1);{const g=D.g,y=S.you;let b=0,m=9;for(let i=0;i<g.n;i++){const d=Math.abs(Math.hypot(g.x[i]-y.x,g.z[i]-y.z)-25);if(d<m&&Math.abs(g.z[i])<2){m=d;b=i}}const X=g.x[b]-y.x,Z=g.z[b]-y.z;first.set(Math.atan2(X,Z),Math.atan2(1.3-6.6,Math.hypot(X,Z)))}`, 0.2, 'THAT ONE', 0.3, 'S.goal.s'],
      ['hammer', `S.start('p_32_flour');S.coins=30;run(1,1);D.put(61.5,3.3,0)`, 0.5, 'HAMMER|HIT|RING', 0.6, '[S.coins,S.offers.map(o=>o.s)]'],
      ['tins', `D.put(65.1,1.8,0)`, 0.5, 'THREE BALLS', 0.4, '[S.coins,S.offers.map(o=>o.s)]'],
      ['throw', `first.set(0,-0.08)`, 0.2, 'THROW', 0.5, 'S.hint'],
      ['cups', `D.put(45.6,-3.1,3.14)`, 0.5, 'CUP|NUT', 3, 'S.offers.map(o=>o.s)'],
      ['trick', `S.start('p_32_ready');run(0.5,1);{const q=S.goal.at||S.part.spots(S)[0].p;window.q=q;D.put(q.x,q.z-Math.sign(q.z||1)*1.1,q.z>0?0:3.14)}`, 0.6, '.', 3, '[[...D.got],S.offers.map(o=>o.s)]'],
      ['pin', `S.start('p_32_wagon');run(1,1);for(const f of S.foes)f.hp=1,f.st='dead';D.wagon.on=0;D.put(D.wagon.x,1.9,3.14)`, 0.3, 'PIN', 2.2, 'D.wagon.pins'],
      ['knock', `D.put(D.wagon.x,0,-1.57);S.you.y=2.1`, 0.1, 'KNOCK', 0.5, 'D.wagon.hatch'],
    ] };
  const hold = async (id, t) => { const [x, y] = await mid(id); await T('touchStart', [[x, y, 3]]); await run(t); await T('touchEnd', []); await run(0.1); };
  for (const q of Q) for (const [n, set, t, b2, t2, chk] of L[q]) { if (ONLY && !ONLY.test(n)) continue; if (set) await ev(`(()=>{${set}})()`); if (t) await run(t); await over(n); let r = ''; if (b2 === 'STICK') await drag(0, -45, t2); else if (b2 === 'STICK2') await drag(45, 0, t2); else if (b2 === 'STICKN') await drag(0, -5, t2); else if (b2 === 'RUNJUMP') { const [x, y] = await mid('stick'); await T('touchStart', [[x, y, 1]]); await T('touchMove', [[x, y - 45, 1]]); await run(0.42); const d = await mid('duck'); await T('touchStart', [[x, y - 45, 1], [...d, 4]]); await run(0.1); await T('touchEnd', [[x, y - 45, 1]]); await run(t2); await T('touchEnd', []); } else if (b2 === 'JUMP') { await hold('duck', 0.1); await run(t2); } else if (b2 === 'FIRE') await hold('fire', t2); else if (b2 === 'HOLD') { const [x, y] = await mid('stop'); await T('touchStart', [[x, y, 2]]); await run(0.4); } else if (b2) { r = await press(new RegExp(b2)); if (t2) await run(t2); } say(n, [r, await ev(chk)]); if (b2 === 'HOLD') { await T('touchEnd', []); await run(0.3); } await pic(q + n.replace(/\W+/g, '_')); }
  await b.close(); })();
