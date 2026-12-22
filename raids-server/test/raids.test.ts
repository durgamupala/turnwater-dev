// The whole service against a real Postgres in this process: npm test
import { PGlite } from '@electric-sql/pglite';
import { readFileSync } from 'node:fs';
import { handle } from '../handler.ts';
import { caller } from '../local/pg.ts';
import { bonus, dailyWaves, raidDay } from '../../game/src/fight/daily.ts';
import { pack, unpack } from '../../game/src/fight/echoes.ts';
const db = new PGlite(); await db.exec(readFileSync('schema.sql', 'utf8'));
await db.exec(readFileSync('schema.sql', 'utf8'));   // running it twice must be safe
let bad = 0; const ok = (n: string, v: unknown, info: unknown = '') => { if (!v) bad++; console.log(v ? 'ok  ' : 'FAIL', n, info); };
const call = caller(db);
const post = async (body: unknown) => { const r = await handle(new Request('http://x', { method: 'POST', body: JSON.stringify(body) }), call); return { s: r.status, ...(await r.json()) } as any; };
const sql = (q: string, p: unknown[] = []) => db.query<any>(q, p).then((r) => r.rows);
const later = (raid: string, secs: number) => sql(`update tw.raids set started = started - make_interval(secs => $2) where id = $1`, [raid, secs]);

const move = { combo: 2, path: [100, 10, 90, 8, 80, 6, 60, 4, 50, 2, 40, 0] }, life = { moves: [move, move, move], rest: 100, dodge: 40, freeze: 1, rewind: 0 as const, rating: 60, src: 0 };
const camp = (n: number, level = 1) => pack({ name: [1, 2], trophies: 0, guards: Array.from({ length: n }, () => ({ life, level })) });
const join = async (n: number) => { const key = 'k'.repeat(31) + String(n).padStart(3, '0'); return { id: (await post({ do: 'join', key, a: n % 24, b: 3 })).id as string, key }; };
const [a, b, c] = [await join(1), await join(2), await join(3)]; ok('players join', a.id && b.id && c.id);
ok('a wrong key is refused', (await post({ do: 'find', id: a.id, key: b.key })).s === 401);
ok('camps are stored', (await post({ do: 'camp', ...a, camp: camp(2) })).s === 200 && (await post({ do: 'camp', ...b, camp: camp(3) })).s === 200);
ok('a broken camp is refused', (await post({ do: 'camp', ...c, camp: 'nonsense_nonsense' })).s === 400); ok('a camp levelled past what play allows is refused', (await post({ do: 'camp', ...c, camp: camp(3, 5) })).error === 'levels');

const f = await post({ do: 'find', ...a }); ok('finds others with a camp, never yourself', f.camps.length === 1 && f.camps[0].target === b.id && unpack(f.camps[0].camp)?.guards.length === 3);
const s1 = await post({ do: 'start', ...a, target: b.id, camp: camp(3) }); ok('a raid starts', s1.raid);
const end = (p: typeof a, raid: string, o: object = {}) => post({ do: 'end', ...p, raid, stars: 3, broken: 3, falls: 0, secs: 45, ...o });
ok('too fast by the server clock', (await end(a, s1.raid)).error === 'result'); await later(s1.raid, 50);
ok('stars that do not add up', (await end(a, s1.raid, { broken: 2 })).error === 'result'); ok('an impossible time', (await end(a, s1.raid, { secs: 9 })).error === 'result'); ok('someone else\u2019s raid', (await end(b, s1.raid)).error === 'raid');
const e1 = await end(a, s1.raid); ok('a fair result counts', e1.delta === 24 && e1.trophies === 24, JSON.stringify(e1)); ok('and only once', (await end(a, s1.raid)).error === 'raid');
ok('no second raid on the same camp for 12 hours', (await post({ do: 'start', ...a, target: b.id, camp: camp(3) })).error === 'shield' && (await post({ do: 'find', ...a })).camps.length === 0);

let i = await post({ do: 'inbox', ...b }); ok('the raided player hears of it, fresh, and may answer', i.raids.length === 1 && i.raids[0].fresh && unpack(i.raids[0].camp) && i.trophies === 0 && i.raids[0].raider === a.id && !('id' in i.raids[0]));
ok('fresh once', !(await post({ do: 'inbox', ...b })).raids[0].fresh);
await sql(`update tw.raids set ended = ended - interval '2 minutes' where id = $1`, [s1.raid]);   // the answer below is started 60 s ago, so what it answers must be older
const s2 = await post({ do: 'start', ...b, target: a.id, camp: camp(2) }); await later(s2.raid, 60); const e2 = await end(b, s2.raid, { broken: 2, falls: 1, stars: 2, secs: 55 });
ok('revenge takes trophies back', e2.delta > 0 && (await sql('select trophies t from tw.players where id = $1', [a.id]))[0].t === 24 - 9, JSON.stringify(e2)); ok('it is marked as revenge', (await sql('select revenge r from tw.raids where id = $1', [s2.raid]))[0].r);
ok('answered once', !(await post({ do: 'inbox', ...b })).raids[0].camp);
const s3 = await post({ do: 'start', ...c, target: a.id, camp: camp(2) }); await later(s3.raid, 40); const e3 = await end(c, s3.raid, { stars: 0, broken: 1, falls: 3, secs: 38 }); ok('a lost raid never goes below zero, and the defender gains', e3.trophies === 0 && (await sql('select trophies t from tw.players where id = $1', [a.id]))[0].t === 21);
ok('a camp changed since you saw it is not raided', (await post({ do: 'start', ...b, target: a.id, camp: camp(3) })).error === 'moved');
{ const g = await join(5), h = await join(6); await post({ do: 'camp', ...h, camp: camp(1) }); await sql('update tw.players set trophies = 50 where id = $1', [g.id]);
  const s = await post({ do: 'start', ...g, target: h.id, camp: camp(1) }); ok('an open raid costs nothing yet', (await post({ do: 'inbox', ...g })).trophies === 50); await later(s.raid, 1900);
  ok('walking out of a raid loses it', (await post({ do: 'inbox', ...g })).trophies === 42 && (await end(g, s.raid)).error === 'raid' && (await post({ do: 'inbox', ...h })).raids[0].delta === 6); await post({ do: 'forget', ...g }); await post({ do: 'forget', ...h }); }
const t = await post({ do: 'top', ...c }); ok('the board is in order and shows where you are', t.top[0].trophies >= t.top[1].trophies && t.top.at(-1).me === true && !JSON.stringify(t).includes(a.id));
await sql(`insert into tw.raids (raider, target, camp, guards, ended) select $1, $2, 'x', 1, now() from generate_series(1, 8)`, [c.id, b.id]); const d = await join(4); ok('a camp raided eight times today rests', (await post({ do: 'start', ...d, target: b.id, camp: camp(3) })).error === 'shield');
{ const d = raidDay(), at = dailyWaves(d).reduce((n, x) => n + x[x.length - 1].at, 0), secs = Math.ceil(at) + 30, sc = (p: typeof a, fought: number, o: object = {}) => post({ do: 'score', ...p, day: d, score: fought + bonus(true, 1, secs), kept: true, loops: 1, secs, ...o });
  const s1 = await sc(a, 3000), s2 = await sc(b, 4000), s3 = await sc(a, 2000); ok('the daily board ranks scores and keeps your best', s1.day[0].me && s2.day[0].me && s2.day[1].rank === 2 && s3.day[1].me && s3.day[1].score === 3000 + bonus(true, 1, secs) && Number(s3.day[0].of) === 2);
  ok('scores this night cannot give are refused', (await sc(b, 999950)).error && (await sc(b, 1010)).error === 'result' && (await sc(b, 3000, { secs: 5 })).error === 'result' && (await post({ do: 'score', ...b, day: d + 1, score: 0, kept: false, loops: 0, secs: 9 })).s === 400 && (await post({ do: 'score', ...b, day: d - 1, score: 0, kept: false, loops: 0, secs: 9 })).s === (raidDay(Date.now() - 9e5) === d ? 400 : 200)); }
await post({ do: 'forget', ...a }); ok('forget removes the player and their raids', (await sql('select count(*)::int n from tw.raids where raider = $1 or target = $1', [a.id]))[0].n === 0 && (await sql('select count(*)::int n from tw.scores where player = $1', [a.id]))[0].n === 0);
ok('junk is refused', (await post({ do: 'x', ...b })).s === 400 && (await post('hi')).s === 400 && (await post({ do: 'start', ...b, target: "' or 1=1", camp: camp(1) })).s === 400);
await db.exec('create role anon; create role authenticated; create role service_role'); await db.exec(readFileSync('schema.sql', 'utf8'));
ok('the public roles can call nothing', (await sql(`select bool_or(has_function_privilege('anon', p.oid, 'execute')) x, bool_and(has_function_privilege('service_role', p.oid, 'execute')) y from pg_proc p where proname like 'tw\\_%'`)).every((r: any) => !r.x && r.y));
process.exit(bad ? 1 : 0);
