// node lab/first/m11/thumb11.cjs portrait|wide a|b|c|d : mission 11 with real touches: basket, pen, potatoes, pipe, window, machine gun, shell, wheel, throwing, the inn (gate, well, pail, radiator, beam), stock, cells, lane, gap; and that no two buttons lie on each other
const { chromium } = require('playwright'); (async () => { const [w, k] = process.argv[2] === 'wide' ? [844, 340] : [393, 671], b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), c = await b.newContext({ viewport: { width: w, height: k }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 }), p = await c.newPage(), s = await c.newCDPSession(p); p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log('CON', m.text().slice(0, 200)); }); await p.goto('http://127.0.0.1:5210/first.html?hand&dpr=1&m=11&seed=4'); await p.waitForFunction(() => window.ready || window.failed, null, { timeout: 100000 }); await p.tap('#go');
  await p.evaluate(() => { const F = first, S = F.sim; window.S = S; const d = F.film.draw, c = F.view.draw; window.run = (s, still) => { const n = Math.round(s * 30); for (let i = 0; i < n; i++) { S.you.hp = 100; if (still || i < n - 1) { F.film.draw = F.view.draw = () => {}; F.run(1 / 30); F.film.draw = d; F.view.draw = c; } else F.run(1 / 30); } }; run(0.1); });
  const T = (type, pts) => s.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y, id]) => ({ x, y, id })) }), run = (t) => p.evaluate((t) => run(t), t), btn = () => p.evaluate(() => [...document.querySelectorAll('#stop.word, #use button')].filter((q) => getComputedStyle(q).display !== 'none' && q.getBoundingClientRect().width > 0).map((q) => { const r = q.getBoundingClientRect(); return [q.textContent, r.x + r.width / 2, r.y + r.height / 2]; })), tap = async (x, y) => { await T('touchStart', [[x, y, 5]]); await run(0.07); await T('touchEnd', []); await run(0.07); }, press = async (re) => { const l = await btn(), q = l.find((o) => re.test(o[0])); if (q) await tap(q[1], q[2]); return q ? q[0] : 'NO BUTTON ' + l.map((o) => o[0]); }, say = (n, v) => console.log(w + 'x' + k, n, JSON.stringify(v)), mid = (id) => p.evaluate((id) => { const r = document.getElementById(id).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, id), ev = (f) => p.evaluate(f);
  const over = async (n) => say('buttons ' + n, await ev(() => { const l = ['fire', 'stop', 'duck', 'stick', 'pz', 'hp', 'far', 'aim', ...document.querySelectorAll('#use button')].map((e) => (typeof e === 'string' ? document.getElementById(e) : e)).filter((e) => e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 0).map((e) => [e.id || e.textContent, e.getBoundingClientRect()]), o = []; for (const [n, r] of l) if (r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight) o.push(n + ' off'); for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) { const a = l[i][1], b = l[j][1]; if (Math.hypot(a.x + a.width / 2 - b.x - b.width / 2, a.y + a.height / 2 - b.y - b.height / 2) < (Math.min(a.width, a.height) + Math.min(b.width, b.height)) / 2) o.push(l[i][0] + ' x ' + l[j][0]); } return o; })), pic = (n) => p.screenshot({ path: `/tmp/t11_${w}_${n}.png` });
  const drag = async (dx, dy, t) => { const [x, y] = await mid('stick'); await T('touchStart', [[x, y, 1]]); await T('touchMove', [[x + dx, y + dy, 1]]); await run(t); await T('touchEnd', []); };
  const Q = process.argv[3] || 'abcd', put = (u, v, yaw, y = 0) => `Object.assign(S.you,{x:${2000 + u},z:${v},y:${y},vy:0,air:0,climb:null,duck:0});first.set(${yaw},-0.1);`;
  /** name, what is set up, seconds, the button, seconds, what must be true */ const L = {
    a: [
      ['market starts', '', 0.4, null, 0, 'S.phase'],
      ['sell', `m11.M.pot.st='down';S.foes=S.foes.filter(f=>0);window.c0=S.coins;{const f=S.pals.find(f=>f.own==='wants')||m11.M.folk.find(q=>q.want>0)?.f||m11.M.folk[0].f;const q=m11.M.folk.find(e=>e.f===f);q.want=9;q.wait=9;f.mind=()=>{m11.M.stand(f);return true};Object.assign(S.you,{x:f.x-1.3,z:f.z});first.set(Math.PI/2,-0.1)}`, 0.4, 'SELL|LOAF', 0.6, '[S.coins>c0,m11.M.loaves]'],
      ['pen', `S.foes=S.foes.filter(f=>0);m11.M.ways=['geese'];m11.M.known=['geese'];Object.assign(S.you,{x:2000-26.2,z:-15});first.set(3.14,-0.1)`, 0.4, 'PEN', 0.4, 'm11.M.penOpen'],
      ['yard, sit and peel', `S.start('p_11_yard');m11.M.coat=true;S.foes=S.foes.filter(f=>f.own!=='watch');` + put(12.7, -42.6, -1.5), 6, 'SIT', 1.5, 'm11.M.talkers.length'],
      ['peel', '', 0.6, 'PEEL', 0.8, 'm11.M.peel.n'],
      ['pipe', `m11.M.at=m11.M.hers;S.start('p_11_window');m11.M.watch.length=0;S.foes.length=0`, 0.4, 'STICK', 1.5, 'S.you.y>0.6'],
      ['window', '', 0.2, 'STICK', 5, '[S.you.y.toFixed(1),S.offers.map(o=>o.s)]'],
      ['in', '', 0.3, 'CLIMB', 9, 'S.offers.map(o=>o.s)'],
    ],
    b: [
      ['roofs', `S.start('p_11_roofs');S.foes.length=0`, 0.5, 'JUMP', 0.3, 'S.you.air>0||S.you.y'],
      ['truck: the gun', `S.start('p_11_truck')`, 3, 'FIRE', 0.6, '[S.you.heat,S.bullets.length,S.you.gun,S.you.cool]'],
      ['truck: hold a shell', `S.shots.push({p:{x:2000,y:6,z:380},o:{x:2000,y:6,z:372},v:{x:0,y:0,z:0},to:{x:2000,y:1,z:399},T:1.6,t:0.6,held:false,sent:false,from:0,seat:{x:0,y:0,z:0},dead:false,r:3,arc:4});first.set(Math.PI,0.1)`, 0.1, 'HOLD', 0, 'S.shots.map(s=>[s.held,s.sent])'],
      ['fists', `S.start('p_11_plain')`, 1, null, 0, 'S.goal.s'],
      ['fists: hit', '', 0.1, 'TRY', 0, 'S.foes.map(f=>f.hp)'],
      ['wheel', `m11.M.drive(S,300)`, 1, 'STICK2', 1, 'm11.M.road.u'],
      ['throw', `m11.M.drive(S,2120)`, 11, 'THROW', 0.5, 'm11.M.sacks.length+m11.M.passed'],
    ],
    c: [
      ['inn: gate', `S.start('p_11_inn');` + put(0, 387.5, 3.14), 0.4, 'SHUT', 0.8, 'm11.M.inn.rear'],
      ['inn: wind', put(-8.6, 410.4, -0.7), 0.3, 'WIND', 3.4, 'm11.M.inn.pail.st'],
      ['inn: shoot puts it down', '', 0.2, 'FIRE', 0.3, 'm11.M.inn.pail.st'],
      ['inn: take', '', 0.2, 'TAKE', 0.3, 'm11.M.inn.pail.st'],
      ['inn: pour', put(-1.7, 406.4, 2.4), 0.3, 'POUR', 1.5, 'm11.M.inn.water'],
      ['inn: plums', `S.you.hp=40;` + put(15.4, 415.4, 0), 0.3, 'PLUMS', 0.3, 'S.you.hp'],
      ['inn: tin', `window.c0=S.coins`, 0.3, 'TIN', 0.3, 'S.coins-c0'],
      ['inn: beam', `S.foes.length=0;m11.M.inn.water=4;` + put(0, 416.2, 0), 0.3, 'BEAM', 0.8, 'm11.M.inn.front'],
      ['inn: get in', `S.foes.length=0;` + put(2.2, 402.6, -1.5), 0.4, 'GET', 4, '[S.phase,m11.M.road.drive]'],
    ],
    d: [
      ['stock', `S.start('p_11_cellar')`, 1.5, null, 0, 'S.goal.s'],
      ['soup', '', 6, 'SOUP|NAIL', 1, 'S.goal.s'],
      ['cells', `m11.M.to(S,'cells');S.foes.length=0;{const c=m11.D.cells[1];Object.assign(S.you,{x:c.x,z:c.z+(c.z>76.5?-1.2:1.2)});first.set(c.z>76.5?0:Math.PI,-0.1)}`, 0.5, 'CELL', 1.2, 'm11.M.free'],
      ['tap', `m11.M.to(S,'works');S.foes.length=0;m11.M.watch.length=0;first.set(0,0);window.TP=0`, 0.3, null, 0, 'S.goal.s'],
      ['lane, loud', `m11.M.to(S,'lane',true,6)`, 1, 'FIRE', 0.3, 'S.you.ammo'],
      ['gap', `m11.M.to(S,'lane');S.foes.length=0;m11.M.watch.length=0;m11.M.loud=false;` + put(-27, 86.4, 0), 0.5, null, 0, 'S.offers.map(o=>o.s)'],
      ['gap: through', `{const g=m11.D.gap;Object.assign(S.you,{x:g.x,z:g.z-1.6});first.set(0,0)}`, 0.5, 'GO THROUGH', 1, 'S.goal.s'],
      ['the end', '', 14, null, 0, `document.body.innerText.slice(0,160)`],
    ] };
  const hold = async (id, t) => { const [x, y] = await mid(id); await T('touchStart', [[x, y, 3]]); await run(t); await T('touchEnd', []); await run(0.1); };
  for (const q of Q) for (const [n, set, t, b2, t2, chk] of L[q]) { if (set) await ev(`(()=>{${set}})()`); if (t) await run(t); await over(n); let r = ''; if (b2 === 'STICK') await drag(0, -45, t2); else if (b2 === 'STICK2') await drag(45, 0, t2); else if (b2 === 'JUMP') await hold('duck', 0.1); else if (b2 === 'FIRE') await hold('fire', t2); else if (b2 === 'HOLD') { const [x, y] = await mid('stop'); await T('touchStart', [[x, y, 2]]); await run(0.4); } else if (b2 === 'TRY') { for (let i = 0; i < 60 && !/HIT/.test(r); i++) { r = await press(/HIT/); await run(0.25); } } else if (b2) { r = await press(new RegExp(b2)); if (t2) await run(t2); } say(n, [r, await ev(chk)]); if (b2 === 'HOLD') { await T('touchEnd', []); await run(0.3); } await pic(q + n.replace(/\W+/g, '_')); }
  await b.close(); })();
