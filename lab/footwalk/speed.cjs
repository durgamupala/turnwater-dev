/* The speed limit. node speed.cjs [URL] [SLOWER=4]: the way of the first minute (house, door, street, fight to its end) on a processor made SLOWER times slower,
   which stands for a phone that saves its battery. What the game reckons for each picture has to be done in time, and no single step may stand still.
   LIMITS in ms on the slowed machine: MID half of all steps, HIGH 95 of 100, STOP any one step. Exit 1 when one is broken. The slowest steps say what they were busy with. */
const { chromium } = require('playwright'), LIMIT = { MID: 16, HIGH: 33, STOP: 120 };
(async () => { const slower = +(process.argv[3] ?? 4), b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 200, height: 400 } }); p.on('pageerror', (e) => console.log('ERR', e.message));
  await p.goto(process.argv[2] || 'http://127.0.0.1:5195/?manual&shot&dpr=.1'); await p.waitForFunction(() => window.__ok, null, { timeout: 400000 }); const cs = await p.context().newCDPSession(p); let bad = 0;
  const part = async (name, steps, each) => {
    await cs.send('Emulation.setCPUThrottlingRate', { rate: slower }); await cs.send('Profiler.enable'); await cs.send('Profiler.setSamplingInterval', { interval: 1000 }); await cs.send('Profiler.start');
    const r = await p.evaluate(async ([n, each]) => { const F = window.__foot, f = new Function('F', 'i', each), a = []; for (let i = 0; i < n; i++) { f(F, i); const t = performance.now(); F.step(1 / 30, false); const e = performance.now(); a.push([e - t, t, e]); if (i % 10 === 9) await 0; } return { a, now: performance.now() }; }, [steps, each]);
    const { profile: q } = await cs.send('Profiler.stop'); await cs.send('Emulation.setCPUThrottlingRate', { rate: 1 });
    const ms = r.a.map((x) => x[0]), o = [...ms].sort((x, y) => x - y), mid = o[o.length >> 1], high = o[Math.floor(o.length * 0.95)], stop = o.at(-1), broken = mid > LIMIT.MID || high > LIMIT.HIGH || stop > LIMIT.STOP; if (broken) bad++;
    console.log(`${broken ? 'TOO SLOW' : 'fine    '} ${name}: half ${mid.toFixed(1)}, 95 of 100 ${high.toFixed(1)}, longest ${stop.toFixed(0)} ms`);
    if (!broken && !process.env.WHY) return; const id = new Map(q.nodes.map((n) => [n.id, n])), par = new Map(); for (const n of q.nodes) for (const c of n.children ?? []) par.set(c, n.id); const T = []; let t = q.startTime; q.samples.forEach((s, i) => { t += q.timeDeltas[i]; T.push(t / 1000); }); const shift = q.endTime / 1000 - r.now;
    for (const [name2, pick] of [...r.a.map((x, i) => [`step ${i}, ${x[0].toFixed(0)} ms`, x]).filter(([, x]) => x[0] > LIMIT.STOP * 0.6).sort((x, y) => y[1][0] - x[1][0]).slice(0, 5), ['all steps together', [0, r.a[0][1], r.now]]]) { const tot = {}; q.samples.forEach((s, i) => { const at = T[i] - shift; if (at < pick[1] || at > pick[2] + 2) return; const d = q.timeDeltas[i] / 1000, seen = new Set(); for (let x = s; x != null; x = par.get(x)) { const c = id.get(x).callFrame, k = `${c.functionName}:${c.lineNumber + 1}`; if (!seen.has(k)) { seen.add(k); tot[k] = (tot[k] ?? 0) + d; } } }); console.log('   ', name2, '|', Object.entries(tot).filter(([k]) => !/^\(root|^:|^evaluate/.test(k)).sort((x, y) => y[1] - x[1]).slice(0, 14).map(([k, v]) => `${k} ${name2[0] === 'a' ? (v / steps).toFixed(1) : v.toFixed(0)}`).join('  ')); }
  };
  await p.evaluate(() => { const F = window.__foot; for (let i = 0; i < 10; i++) F.step(1 / 30, true); });
  const go = 'const to=F.goals.to;if(to&&!F.acting){const P=F.goals.ways.path(F.hero.pos,to.x,to.z);let q=P?P[1]:to;if(P&&P[2]&&Math.hypot(q.x-F.hero.pos.x,q.z-F.hero.pos.z)<.3)q=P[2];F.eye.yaw=Math.atan2(q.x-F.hero.pos.x,q.z-F.hero.pos.z);F.stick.y=.8}else F.stick.y=0;';
  await part('the house and out of the door', 330, go);
  await p.evaluate(async () => { const F = window.__foot; F.stick.y = 0; F.start1.beat = 'none'; F.place(F.wx(20), F.wz(0), 1.57); for (let i = 0; i < 10; i++) F.step(1 / 30, true); });
  await part('the street', 120, 'F.stick.y=.8;F.eye.yaw+=.004'); await p.evaluate(async () => { const F = window.__foot; F.stick.y = 0; await F.shoot({ site: F.SIX, bot: 'new' }); });
  await part('the fight', 700, 'F.fight.S&&(F.fight.S.you.hp=100)');
  console.log(bad ? 'NOT FAST ENOUGH' : 'FAST ENOUGH'); await b.close(); process.exit(bad ? 1 : 0); })();
