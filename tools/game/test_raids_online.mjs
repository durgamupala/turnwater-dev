// Raids between players, end to end on phone-size pages: open your fire -> find -> raid -> trophies -> be told -> revenge -> board,
// plus a lost connection, a camp that changed, leaving, and nothing at all when the build has no address for the service.
//   (cd raids-server && npm ci) once, (cd game && npx vite --port 5173), then node tools/game/test_raids_online.mjs   (SHOTS=dir keeps pictures)
import { spawn } from 'child_process';
import { BASE, LITE, b, bad, fight, ok, player } from './raid_players.mjs';
const PORT = 8800 + process.pid % 1000, API = `http://127.0.0.1:${PORT}/`, SHOTS = process.env.SHOTS, age = (secs) => fetch(API + 'age', { method: 'POST', body: JSON.stringify({ secs }) });
// a service of its own, empty, for this run
const server = spawn('npm', ['run', 'local'], { cwd: new URL('../../raids-server/', import.meta.url), env: { ...process.env, PORT }, detached: true }); process.on('exit', () => { try { process.kill(-server.pid); } catch { /* already gone */ } });
await new Promise((up) => server.stdout.on('data', (d) => /raids service/.test(d) && up()));
const shot = async (p, n) => { if (SHOTS) await p.screenshot({ path: `${SHOTS}/${n}.jpg`, type: 'jpeg', timeout: 120000 }); };
/** a player who has already won a few fights: their guards are the Echoes of practice camp k */
async function veteran(k, name, api) {
  const x = await player(null, api); x.calls = 0; x.p.on('request', (r) => { if (r.url().startsWith(API)) x.calls++; });
  await x.p.goto(BASE + '/?blank'); await x.p.evaluate(async ({ k, name }) => { const X = await import('/src/fight/raids.ts'), r = X.raids(); r.name = name; r.embers = 100; r.night = 99999; r.roster = X.PRACTICE[k].guards.map((g, i) => ({ id: i + 1, life: g.life, level: g.level })); r.guard = r.roster.map((e) => e.id); localStorage.setItem('tw.raids', JSON.stringify(r)); }, { k, name });
  x.net = () => x.p.evaluate(() => JSON.parse(localStorage.getItem('tw.net'))); return x;
}
const open = async (x) => { await x.go('/?s=raids'); await x.p.click('[data-a=open]'); await x.p.click('[data-b=yes]'); await x.p.waitForSelector('[data-a=find]', { timeout: 15000 }); await x.p.waitForFunction(() => JSON.parse(localStorage.getItem('tw.net'))?.sent, null, { timeout: 15000 }); };
/** the game has gone to the raid: open the same address without the grass and water, which software drawing is slow at */
const light = async (x) => { await x.p.waitForURL(/s=raid&t=/, { waitUntil: 'commit' }); await x.p.goto(x.p.url() + LITE); };
/** on a raid page: tap in, fight (the bot cannot be hurt when `sure`), and read the end card once it stops counting */
async function raid(x, sure = true) { const before = x.p; await before.waitForFunction(() => window.__ready && document.querySelector('.rd .tap'), null, { timeout: 90000 }); await before.waitForTimeout(700); await before.click('.rd'); await before.waitForFunction(() => !window.__ui.paused || document.querySelector('.rd a[href="?s=raids"]'), null, { timeout: 15000 }); 
  if (await before.$('.rd a[href="?s=raids"]')) return before.innerText('.rd'); await before.evaluate(() => { window.__ui.paused = true; }); await age(149); await fight(before, sure); await before.waitForSelector('#flEnd', { timeout: 30000 }); await before.waitForFunction(() => !/Counting/.test(document.querySelector('.tq').textContent), null, { timeout: 20000 }); return before.innerText('#flEnd'); }

const [none, ann, ben, cat] = await Promise.all([veteran(1, [3, 3]), veteran(1, [4, 4], API), veteran(0, [5, 5], API), veteran(2, [6, 6], API)]);
await none.go('/?s=raids'); ok('no address: no way in and nothing sent', !(await none.p.$('[data-a=open],[data-a=find],.tr')) && none.calls === 0);
await ann.go('/?s=raids'); await shot(ann.p, '1_before'); ok('nothing is sent before you open your fire', ann.calls === 0 && !!(await ann.p.$('[data-a=open]')));
await ann.p.click('[data-a=open]'); await ann.p.waitForTimeout(500); await shot(ann.p, '2_ask'); await ann.p.click('[data-b=no]'); await ann.p.waitForTimeout(700); ok('"Not now" sends nothing', ann.calls === 0);
await open(ann); await ann.p.click('[data-a=find]'); await ann.p.waitForSelector('.rd h2'); ok('alone in the world: says so', /No fires in sight/.test(await ann.p.innerText('.rd')));
await open(ben); await shot(ben.p, '3_open');

await ben.p.click('[data-a=find]'); await ben.p.waitForSelector('.fo'); await ben.p.waitForTimeout(700); await shot(ben.p, '4_find'); ok('finds the other player by name', /Cinder Elk/.test(await ben.p.innerText('.fo')), (await ben.p.innerText('.fo')).replace(/\n/g, ' | '));
await ben.p.click('.fo'); await light(ben); await ben.p.waitForFunction(() => window.__ready && document.querySelector('.rd .tap'), null, { timeout: 90000 }); await ben.p.waitForTimeout(700); await shot(ben.p, '5_rules');
const e1 = await raid(ben); await shot(ben.p, '6_end'); ok('the raid is won and the trophies come from the service', /You took the fire/i.test(e1) && /\+\d+ trophies, now \d+/.test(e1), e1.match(/.\d+ trophies.*/)?.[0] ?? e1);

await ann.go('/?s=raids'); await ann.p.waitForSelector('[data-rev]', { timeout: 15000 }); await shot(ann.p, '7_told'); const line = await ann.p.innerText('.wh'), left = (await ann.save()).embers;
ok('the raided player is told, and loses some embers', /1 player came for your fire/.test(line) && left < 100 && left >= 80, `${line} (${left} left)`);
await ann.go('/?s=raids'); await ann.p.waitForSelector('[data-rev]', { timeout: 15000 }); ok('told once, charged once', (await ann.save()).embers === left && !/came for your fire/.test(await ann.p.innerText('.wh')));
await ann.p.click('[data-rev]'); await light(ann); await ann.p.waitForFunction(() => document.querySelector('.rd .k'), null, { timeout: 90000 }); ok('revenge says so', /revenge/i.test(await ann.p.innerText('.rd .k'))); const e2 = await raid(ann); ok('revenge wins trophies', /\+\d+ trophies/.test(e2), e2.match(/.\d+ trophies.*/)?.[0] ?? e2);
await ann.go('/?s=raids'); await ann.p.waitForTimeout(1500); ok('one revenge for each raid', !(await ann.p.$('[data-rev]'))); await ann.p.click('.tr'); await ann.p.waitForSelector('.pl'); await ann.p.waitForTimeout(600); await shot(ann.p, '8_board'); ok('the board has both, and marks you', (await ann.p.$$('.pl')).length === 2 && (await ann.p.$$('.pl.me')).length === 1);

// a camp that changes while you are on your way, then a connection lost at the worst moment
await open(cat); await cat.p.click('[data-a=find]'); await cat.p.waitForSelector('.fo'); const o = /Cinder Elk/.test(await cat.p.innerText('.fo b')) ? ann : ben;
await o.go('/?s=raids'); await o.p.waitForTimeout(800); await o.p.click('[data-tend]'); await o.p.waitForFunction(async () => { const X = await import('/src/fight/raids.ts'), E = await import('/src/fight/echoes.ts'); return JSON.parse(localStorage.getItem('tw.net')).sent === E.pack(X.myCamp()); }, null, { timeout: 15000 });
await cat.p.click('.fo'); await light(cat); const moved = await raid(cat); ok('a changed camp is not raided, and costs nothing', /changed their guard/.test(moved) && (await cat.net()).raid === null, moved.split('\n')[0]);
await cat.go('/?s=raids'); await cat.p.waitForTimeout(500); await cat.p.click('[data-a=find]'); await cat.p.waitForSelector('.fo'); await cat.p.click('.fo'); await light(cat); await cat.p.waitForFunction(() => window.__ready && document.querySelector('.rd .tap'), null, { timeout: 90000 });
let cut = false; await cat.p.route(API, async (r) => { if (cut) return r.abort(); await r.continue(); }); const started = cat.p.waitForResponse((r) => r.url() === API && r.request().postData().includes('"start"')).then(() => { cut = true; }); const e3 = await raid(cat); await started; await shot(cat.p, '9_offline'); ok('connection lost: the result is kept', /No connection/.test(e3) && !!(await cat.net()).result);
cut = false; await cat.go('/?s=raids'); await cat.p.waitForFunction(() => { const m = JSON.parse(localStorage.getItem('tw.net')); return !m.result && m.trophies > 0; }, null, { timeout: 15000 }).catch(() => {}); ok('and counted when it is back', (await cat.net()).trophies > 0 && !(await cat.net()).result, `${(await cat.net()).trophies} trophies`);
const names = async (x) => { await x.go('/?s=raids'); await x.p.waitForTimeout(500); await x.p.click('.tr'); await x.p.waitForSelector('.pl'); return x.p.innerText('.rd .ls'); }, had = /Copper Fern/.test(await names(ann));
// the Daily Rift's board: one player already known, one who only ever joins the board
const daily = async (x, outcome) => { await x.go('/?s=timeline'); await x.p.evaluate((o) => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'daily', outcome: o } })), outcome); await x.p.waitForSelector('.bd'); }, placed = (x) => x.p.waitForFunction(() => /^Number/.test(document.querySelector('.bd').textContent), null, { timeout: 15000 }).then(() => x.p.innerText('.bd'), () => x.p.innerText('.bd'));
await daily(ann, 'kept-1-140'); const first = await placed(ann); ok('a known player goes on the board by themselves', /^Number 1 of 1 today/.test(first), first);
const dan = await veteran(1, [7, 7], API); await daily(dan, 'kept-0-140'); ok('a new player is asked first', /Put your score/.test(await dan.p.innerText('.bd')) && dan.calls === 0); await dan.p.waitForTimeout(1500); await shot(dan.p, '10_daily'); await dan.p.click('.bd'); await dan.p.click('[data-b=yes]'); const second = await placed(dan); ok('and takes their place', /^Number 1 of 2 today/.test(second), second);
await dan.p.click('.bd'); await dan.p.waitForSelector('.pl'); await dan.p.waitForTimeout(700); await shot(dan.p, '11_daily_board'); ok('the board shows both', (await dan.p.$$('.pl')).length === 2);
await dan.go('/?s=raids'); ok('being on the board does not open your fire', !!(await dan.p.$('[data-a=open]')) && !(await dan.p.$('[data-a=find]')) && !!(await dan.p.$('[data-a=leave]')));
await cat.go('/?s=raids'); await cat.p.waitForTimeout(500); await cat.p.click('[data-a=leave]'); await cat.p.click('[data-b=yes]'); await cat.p.waitForSelector('[data-a=open]', { timeout: 15000 }); ok('leaving deletes them from the board', (await cat.net()) === null && had && !/Copper Fern/.test(await names(ann)));
await b.close(); process.exit(bad ? 1 : 0);
