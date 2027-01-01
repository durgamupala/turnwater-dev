// node lab/first/m28/thumb28.cjs portrait|wide a|b [name] : mission 28 with real touches: every button of every part; and that no two buttons lie on each other
const { chromium } = require('playwright'); (async () => { const [w, k] = process.argv[2] === 'wide' ? [844, 340] : [393, 671], b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), c = await b.newContext({ viewport: { width: w, height: k }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 }), p = await c.newPage(), s = await c.newCDPSession(p); p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log('CON', m.text().slice(0, 200)); }); await p.goto('http://127.0.0.1:5210/first.html?hand&dpr=1&m=28&seed=4'); await p.waitForFunction(() => window.ready || window.failed, null, { timeout: 100000 }); await p.tap('#go');
  await p.evaluate(() => { const F = first, S = F.sim; window.S = S; window.D = m28.D; const d = F.film.draw, c = F.view.draw; window.run = (s, still) => { const n = Math.round(s * 30); for (let i = 0; i < n; i++) { S.you.hp = 100; if (still || i < n - 1) { F.film.draw = F.view.draw = () => {}; F.run(1 / 30); F.film.draw = d; F.view.draw = c; } else F.run(1 / 30); } }; run(0.1); });
  const T = (type, pts) => s.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y, id]) => ({ x, y, id })) }), run = (t) => p.evaluate((t) => run(t), t), btn = () => p.evaluate(() => [...document.querySelectorAll('#stop.word, #use button')].filter((q) => getComputedStyle(q).display !== 'none' && q.getBoundingClientRect().width > 0).map((q) => { const r = q.getBoundingClientRect(); return [q.textContent, r.x + r.width / 2, r.y + r.height / 2]; })), tap = async (x, y) => { await T('touchStart', [[x, y, 5]]); await run(0.07); await T('touchEnd', []); await run(0.07); }, press = async (re) => { const l = await btn(), q = l.find((o) => re.test(o[0])); if (q) await tap(q[1], q[2]); return q ? q[0] : 'NO BUTTON ' + l.map((o) => o[0]); }, say = (n, v) => console.log(w + 'x' + k, n, JSON.stringify(v)), mid = (id) => p.evaluate((id) => { const r = document.getElementById(id).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, id), ev = (f) => p.evaluate(f);
  const over = async (n) => say('buttons ' + n, await ev(() => { const l = ['fire', 'stop', 'duck', 'stick', 'pz', 'hp', 'far', 'aim', ...document.querySelectorAll('#use button')].map((e) => (typeof e === 'string' ? document.getElementById(e) : e)).filter((e) => e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 0).map((e) => [e.id || e.textContent, e.getBoundingClientRect()]), o = []; for (const [n, r] of l) if (r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight) o.push(n + ' off'); for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) { const a = l[i][1], b = l[j][1]; if (Math.hypot(a.x + a.width / 2 - b.x - b.width / 2, a.y + a.height / 2 - b.y - b.height / 2) < (Math.min(a.width, a.height) + Math.min(b.width, b.height)) / 2) o.push(l[i][0] + ' x ' + l[j][0]); } return o; })), pic = (n) => p.screenshot({ path: `/tmp/t28_${w}_${n}.png` });
  const drag = async (dx, dy, t) => { const [x, y] = await mid('stick'); await T('touchStart', [[x, y, 1]]); await T('touchMove', [[x + dx, y + dy, 1]]); await run(t); await T('touchEnd', []); };
  const ONLY = process.argv[4] ? new RegExp(process.argv[4]) : null, Q = process.argv[3] || 'ab', FACE = (x, z) => `first.set(Math.atan2(${x}-S.you.x,${z}-S.you.z),-0.1);`, MINE = (x, z) => `{const m=D.H.mine;m.x=${x};m.z=${z};m.v=0;S.you.x=m.x;S.you.z=m.z;}`, C = "S.foes.find(f=>f.own==='captain28')";
  /** name, what is set up, seconds, the button, seconds, what must be true */ const L = {
    a: [
      ['walk', '', 1, 'STICK', 1, 'S.you.z'],
      ['buy', `{const q=D.shops.list[1];S.coins=60;D.put(q.at.x,q.at.z,Math.PI);}`, 1, 'BUY', 0.4, '[S.coins,S.offers.map(o=>o.s)]'],
      ['climb the steps', `S.start('p_28_pens');D.put(2006.75,-7.2,0);first.set(0,0)`, 1, 'STICK', 4, '[S.you.y,S.you.z]'],
      ['open gate', `{const g=D.gates[0];D.put(g.lever.x,g.lever.z,0);S.you.y=g.lever.y;S.you.peak=g.lever.y;}`, 1, 'OPEN', 1, 'D.gates[0].k'],
      ['shut gate', '', 1, 'SHUT', 1.5, 'D.gates[0].k'],
      ['the Judge', `{const g=D.gate(8);S.foes.length||D.soldier(2001,-20,'run',{});D.put(g.lever.x,g.lever.z,0);}`, 1, 'LET OUT', 1, '[D.bull.on,S.foes.length]'],
      ['ride', `S.start('p_28_ride')`, 1, 'STICK', 2, '[D.H.mine.v,D.H.mine.z]'],
      ['shoot', '', 0.2, 'FIRE', 0.3, 'S.mag??S.you.mag'],
      ['send', `S.start('p_28_ride')`, 17, 'SEND', 0.6, 'S.offers.map(o=>o.s)'],
      ['lookout', `S.start('p_28_scout');D.put(2000,0,0);{const k=D.way;void k;}`, 0.5, null, 0, 'S.goal.s'],
      ['jonna', `S.start('p_28_scout');D.noted.add('bog');D.noted.add('guns');D.noted.add('gorge');{const j=S.pals.find(f=>f.own==='jonna');D.put(j.x+1.4,j.z+1.2,0);${FACE('j.x', 'j.z')}}`, 0.8, 'BOG', 1, '[D.way,S.phase]'],
      ['sights', `S.start('p_28_scout');{const g=D.props.find(p=>p.kind==='gun');D.put(g.x+2,g.z-1.4,0);}`, 0.5, 'SIGHTS', 0.5, 'D.pins'],
    ],
    b: [
      ['stuck one', `D.way='bog';S.start('p_28_way');{const h=D.herd,i=5,m=D.H.mine;h.st[i]=3;h.x[i]=m.x+3;h.z[i]=m.z-2;D.stuck.push({i,x:m.x+3,z:m.z-2,t:0});}`, 1, 'ROPE', 1, '[D.stuck.length,!!D.rope]'],
      ['pull', `{const m=D.H.mine;m.yaw=0;first.set(0,0)}`, 0.2, 'STICK', 4, '[D.stuck.length,!!D.rope]'],
      ['duchess', `S.start('p_28_river');${MINE('D.herd.x[0]+2.5', 'D.herd.z[0]-3')}`, 0.4, 'ROPE', 1, '!!D.rope'],
      ['lead', `first.set(0,0)`, 0.2, 'STICK', 4, '[D.H.mine.z,D.herd.z[0]]'],
      ['hold a shell', `S.shots.length=0;D.lob({x:S.you.x,y:12,z:S.you.z+70},{x:S.you.x+1,y:1,z:S.you.z+3},3.5,{arc:14})`, 2.4, 'HOLD', 0, 'S.shots.map(s=>[s.kind,s.held])'],
      ['sing', `S.start('p_28_night');run(2,1);D.herd.shock(D.herd.cx,D.herd.cz,60,0.5)`, 0.6, 'SING', 0.5, 'D.herd.calm'],
      ['give', `S.start('p_28_ring');run(10,1);{const c=${C};${MINE('c.x', 'c.z-9')}first.set(0,0)}`, 0.3, 'GIVE', 1, 'D.head'],
      ['wake', `S.start('p_28_ring');run(10,1)`, 0.3, 'WAKE', 2, 'D.herd.panic'],
      ['slip', `S.start('p_28_ring');run(15,1);{const q=S.part.spots(S)[1].p;${MINE('q.x-(q.x-2000)*.12', 'q.z-(q.z-1035)*.12')}}`, 0.3, 'SLIP', 2, 'S.goal.s'],
      ['share', `S.start('p_28_share');run(3,1);D.put(S.part.spots(S)[0].p.x,S.part.spots(S)[0].p.z-2.4,0);`, 1, 'GIVE', 1, 'S.goal.n'],
      ['town gate', `S.start('p_28_share');D.put(2000,1389.6,0)`, 1.2, 'KNOCK', 0.5, 'S.offers.map(o=>o.s)'],
      ['thanks', `D.done&&D.done();`, 1, null, 0, `S.phase`],
    ] };
  const hold = async (id, t) => { const [x, y] = await mid(id); await T('touchStart', [[x, y, 3]]); await run(t); await T('touchEnd', []); await run(0.1); };
  for (const q of Q) for (const [n, set, t, b2, t2, chk] of L[q]) { if (ONLY && !ONLY.test(n)) continue; if (set) await ev(`(()=>{${set}})()`); if (t) await run(t); await over(n); let r = ''; if (b2 === 'STICK') await drag(0, -45, t2); else if (b2 === 'STICK2') await drag(45, 0, t2); else if (b2 === 'STICKN') await drag(0, -5, t2); else if (b2 === 'JUMP') { await hold('duck', 0.1); await run(t2); } else if (b2 === 'FIRE') await hold('fire', t2); else if (b2 === 'HOLD') { const [x, y] = await mid('stop'); await T('touchStart', [[x, y, 2]]); await run(0.4); } else if (b2) { r = await press(new RegExp(b2)); if (t2) await run(t2); } say(n, [r, await ev(chk)]); if (b2 === 'HOLD') { await T('touchEnd', []); await run(0.3); } await pic(q + n.replace(/\W+/g, '_')); }
  await b.close(); })();
