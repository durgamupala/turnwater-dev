// Echo Raids end to end: a won fight leaves an Echo -> it guards the fire -> a friend opens the link and raids it -> embers,
// levels, the night, and links that were cut or forged.   node tools/game/test_raids.mjs [http://localhost:5173]   (dev server; exits 1 on a failure)
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const BASE = process.argv[2] ?? 'http://localhost:5173', D0 = 20809, at = (d, h) => new Date((d * 24 + 18 + h) * 3600e3);
let bad = 0; const ok = (name, v, info = '') => { if (!v) bad++; console.log(v ? 'ok  ' : 'FAIL', name, info); };
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const LITE = '&scatter=0&blades=0&litter=0&reeds=0&csm=0&water=0&tribe=0';
async function player(day) {
  const c = await b.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  // software GL is far too slow to play in real time: stop the draw loop once the view is up and step time by hand
  await c.addInitScript(() => { const iv = setInterval(() => { if (window.__ready && window.__ui && window.__step) { window.__ui.paused = true; clearInterval(iv); } }, 5); });
  const p = await c.newPage(); p.on('pageerror', (e) => ok('no page errors', false, e.message)); await p.clock.setFixedTime(day);
  return { p, go: async (q) => { await p.goto(BASE + q); await p.waitForFunction(() => window.__ready, null, { timeout: 90000, polling: 100 }); await p.waitForTimeout(700); }, save: () => p.evaluate(() => JSON.parse(localStorage.getItem('tw.raids'))) };
}
// a plain fighter: walks at the nearest, strikes, dodges some wind-ups, freezes, then carries the fire out (raids)
const fight = (p) => p.evaluate(async () => { const f = window.__f1, dt = 1 / 30; let wait = 0;
  for (let n = 0; n < 30 * 240 && !f.done; n++) { const d = (o) => Math.hypot(o.x - f.pos.x, o.z - f.pos.z), live = f.units.filter((u) => !['dead', 'dying', 'spawn'].includes(u.state)).sort((x, y) => d(x.root.position) - d(y.root.position)), raid = f.A.id === 'raid';
    let to = (f.emberBy ?? live[0])?.root.position; if (raid && !live.length) to = f.ember.position; if (f.A.carrying) { const E = f.A.ember; to = { x: E.x + (f.pos.x - E.x) * 9 + 0.1, z: E.z + (f.pos.z - E.z) * 9 }; } wait -= dt;
    if (to) { f.ctl.yaw = Math.atan2(-(to.x - f.pos.x), -(to.z - f.pos.z)); if (d(to) > (live.length ? 1.8 : 0.5)) { f.pos.x -= Math.sin(f.ctl.yaw) * 3.6 * dt; f.pos.z -= Math.cos(f.ctl.yaw) * 3.6 * dt; } if (live.length && d(to) < 2.4 && wait <= 0) { f.strike(); wait = 0.45; } }
    for (const u of live) if (u.state === 'windup' && u.st > 0.3 && u.st < 0.34 && d(u.root.position) < 2.6) f.dodge();
    if (f.freezeCd <= 0 && live.some((u) => u.kind !== 'runner')) f.freeze(); if (!raid) { f.hp = 100; f.A.forgiving = true; }   // the first fight only has to be won, not won well
    f.update(dt); if (n % 200 === 0) await new Promise((r) => setTimeout(r)); } return f.outcome; });

const me = await player(at(D0, 4)), pal = await player(at(D0, 5));
await me.go('/?s=raids'); ok('no Echo yet: the screen sends you to fight', (await me.p.getAttribute('.go', 'href')) === '?s=f1');
await me.go('/?s=f1&nostory' + LITE); { const o = await fight(me.p); ok('fight won', /^kept/.test(o), o || await me.p.evaluate(() => { const f = window.__f1; return `still going: wave ${f.wave}, ${f.loops} loops, ${f.units.filter((u) => u.state !== 'dead').map((u) => `${u.kind} ${u.state} ${u.hp}`)}`; })); if (bad) process.exit(1); } await me.p.waitForSelector('#flEnd .ec', { timeout: 30000 });
let s = await me.save(); ok('it leaves an Echo on guard', s.roster.length === 1 && s.guard.length === 1, await me.p.textContent('#flEnd .ec'));
const link = await me.p.evaluate(async () => { const X = await import('/src/fight/raids.ts'); return X.raidLink(X.myCamp()); }); ok('the camp fits in a short link', link.length < 260, `${link.length} characters`);
const T = await me.p.evaluate(async () => { const E = await import('/src/fight/echoes.ts'), X = await import('/src/fight/raids.ts'), t = E.pack(X.myCamp()); let same = 0, forged = 0;
  for (const c of X.PRACTICE) if (c && E.pack(E.unpack(E.pack(c))) === E.pack(c)) same++;
  for (let k = 0; k < 4000; k++) { const i = k % t.length, x = t.slice(0, i) + 'ABCxyz019_-'[k % 11] + t.slice(i + 1); if (x !== t && E.unpack(x)) forged++; } return { same, n: X.PRACTICE.length, forged, cut: E.unpack(t.slice(0, -3)), junk: E.unpack('hello') }; });
ok('camps survive the round trip', T.same === T.n && T.n === 8); ok('changed, cut and junk links are refused', T.forged <= 1 && !T.cut && !T.junk, `${T.forged} of 4000`);

await pal.go('/' + link.slice(link.indexOf('?')) + LITE); ok('the friend sees whose camp it is', /friend/.test(await pal.p.textContent('.rd'))); await pal.p.click('.rd');
const out = await fight(pal.p); ok('the friend raids it', /^raid-/.test(out), out); await pal.p.waitForSelector('#flEnd .b', { timeout: 30000 }); s = await pal.save();
const stars = Number(out.split('-')[2]); ok('embers for the stars', s.embers === stars * 10, `${s.embers}`); ok('a new player is offered their own Echo', /Leave your own Echo/.test(await pal.p.textContent('#flEnd')));

await me.p.evaluate(() => { const r = JSON.parse(localStorage.getItem('tw.raids')); r.embers = 35; localStorage.setItem('tw.raids', JSON.stringify(r)); }); await me.go('/?s=raids'); await me.p.click('[data-tend]'); s = await me.save();
ok('embers make an Echo stronger', s.embers === 5 && s.roster[0].level === 2); ok('practice camps are labelled as ours', /Built by us/.test(await me.p.textContent('.pan'))); ok('only the first camp is open', (await me.p.$$('a.c')).length === 1);
await me.p.clock.setFixedTime(at(D0 + 1, 3)); await me.go('/?s=raids'); const w = await me.p.textContent('.wh'); s = await me.save(); ok('the night was fought', /last night/.test(w) && s.night === D0 + 1, w); const e = s.embers; await me.go('/?s=raids'); ok('and only once', (await me.save()).embers === e);
await me.p.goto(BASE + '/?s=raid&c=broken_link'); await me.p.waitForURL(/bad=1/); await me.p.waitForSelector('.wh'); ok('a broken link says so', /broken/.test(await me.p.textContent('.wh')));
await b.close(); process.exit(bad ? 1 : 0);
