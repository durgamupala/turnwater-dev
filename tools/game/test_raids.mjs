// Echo Raids end to end: a won fight leaves an Echo -> it guards the fire -> a friend opens the link and raids it -> embers,
// levels, the night, and links that were cut or forged.   node tools/game/test_raids.mjs [http://localhost:5173]   (dev server; exits 1 on a failure)
import { BASE, LITE, b, bad, fight, ok, player } from './raid_players.mjs';
const D0 = 20809, at = (d, h) => new Date((d * 24 + 18 + h) * 3600e3);

const me = await player(at(D0, 4)), pal = await player();
await me.go('/?s=raids'); ok('no Echo yet: the screen sends you to fight', (await me.p.getAttribute('.go', 'href')) === '?s=f1');
await me.go('/?s=f1&nostory' + LITE); { const o = await fight(me.p); ok('fight won', /^kept/.test(o), o || await me.p.evaluate(() => { const f = window.__f1; return `still going: wave ${f.wave}, ${f.loops} loops, ${f.units.filter((u) => u.state !== 'dead').map((u) => `${u.kind} ${u.state} ${u.hp}`)}`; })); if (bad) process.exit(1); } await me.p.waitForSelector('#flEnd .ec', { timeout: 30000 });
let s = await me.save(); ok('it leaves an Echo on guard', s.roster.length === 1 && s.guard.length === 1, await me.p.textContent('#flEnd .ec'));
const link = await me.p.evaluate(async () => { const X = await import('/src/fight/raids.ts'); return X.raidLink(X.myCamp()); }); ok('the camp fits in a short link', link.length < 260, `${link.length} characters`);
const T = await me.p.evaluate(async () => { const E = await import('/src/fight/echoes.ts'), X = await import('/src/fight/raids.ts'), t = E.pack(X.myCamp()); let same = 0, forged = 0;
  for (const c of X.PRACTICE) if (c && E.pack(E.unpack(E.pack(c))) === E.pack(c)) same++;
  for (let k = 0; k < 4000; k++) { const i = k % t.length, x = t.slice(0, i) + 'ABCxyz019_-'[k % 11] + t.slice(i + 1); if (x !== t && E.unpack(x)) forged++; } return { same, n: X.PRACTICE.length, forged, cut: E.unpack(t.slice(0, -3)), junk: E.unpack('hello') }; });
ok('camps survive the round trip', T.same === T.n && T.n === 8); ok('changed, cut and junk links are refused', T.forged <= 1 && !T.cut && !T.junk, `${T.forged} of 4000`);

await pal.go('/' + link.slice(link.indexOf('?')) + LITE); ok('the friend sees whose camp it is', /friend/.test(await pal.p.textContent('.rd'))); await pal.p.click('.rd'); await pal.p.waitForFunction(() => !window.__ui.paused, null, { timeout: 10000 }); await pal.p.evaluate(() => { window.__ui.paused = true; });
const out = await fight(pal.p); ok('the friend raids it', /^raid-/.test(out), out); await pal.p.waitForSelector('#flEnd .b', { timeout: 30000 }); s = await pal.save();
const stars = Number(out.split('-')[2]); ok('embers for the stars', s.embers === stars * 10, `${s.embers}`); ok('a new player is offered their own Echo', /Leave your own Echo/.test(await pal.p.textContent('#flEnd')));

await me.p.evaluate(() => { const r = JSON.parse(localStorage.getItem('tw.raids')); r.embers = 35; localStorage.setItem('tw.raids', JSON.stringify(r)); }); await me.go('/?s=raids'); await me.p.click('[data-tend]'); s = await me.save();
ok('embers make an Echo stronger', s.embers === 5 && s.roster[0].level === 2); ok('practice camps are labelled as ours', /Built by us/.test(await me.p.textContent('.pan'))); ok('only the first camp is open', (await me.p.$$('a.c')).length === 1);
await me.p.clock.setFixedTime(at(D0 + 1, 3)); await me.p.goto(BASE); await me.p.waitForSelector('#tNight.on', { timeout: 15000 }); if (process.env.SHOTS) await me.p.screenshot({ path: process.env.SHOTS + '/title.jpg', type: 'jpeg' }); ok('the title says how the night went', /^Last night: \d of 4 held/.test(await me.p.innerText('#tNight')), await me.p.innerText('#tNight'));
await me.go('/?s=raids'); const w = await me.p.textContent('.wh'); s = await me.save(); ok('the night was fought', /last night/.test(w) && s.night === D0 + 1, w); const e = s.embers; await me.go('/?s=raids'); ok('and only once', (await me.save()).embers === e); await me.p.goto(BASE); await me.p.waitForSelector('#title.on'); ok('once told, the title is quiet', !(await me.p.isVisible('#tNight')));
await me.p.goto(BASE + '/?s=raid&c=broken_link'); await me.p.waitForURL(/bad=1/); await me.p.waitForSelector('.wh'); ok('a broken link says so', /broken/.test(await me.p.textContent('.wh')));
await b.close(); process.exit(bad ? 1 : 0);
