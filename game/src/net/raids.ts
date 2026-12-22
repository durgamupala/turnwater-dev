// Raids between real players: the game's side of raids-server/. Off unless the build is given the service's address
// (VITE_RAIDS_API), and then only for a player who chose to open their fire. No address = nothing here is ever shown or sent.
// Kept on this device ('tw.net'): the random id and key the service knows this player by, the camp it last got, and a raid's
// result that has not reached it yet.
import { local } from '../ui/settings';
import { pack, unpack, type Camp } from '../fight/echoes';
import * as X from '../fight/raids';
import type { RaidResult } from '../fight/raidRules';

const API: string = import.meta.env.VITE_RAIDS_API || (import.meta.env.DEV && local.get('raidapi')) || '';
export const on = !!API;

interface Me { id: string; key: string; trophies: number; open: boolean; sent: string; raid: string | null; result: { raid: string; stars: number; broken: number; falls: number; secs: number; at: number } | null }
export type Fail = 'offline' | 'who' | 'bad' | 'levels' | 'result' | 'raid' | 'gone' | 'shield' | 'moved' | 'rest' | 'busy' | 'server';
export class NetError extends Error { constructor(public why: Fail) { super(why); } }
export const WHY: Record<Fail, string> = {
  offline: 'Can\u2019t reach the other fires. Check your connection and try again.', server: 'The other fires can\u2019t be reached right now. Try again in a minute.', busy: 'Too many fires are being lit at once. Try again in a minute.',
  who: 'This device\u2019s fire is no longer known. Open your fire again to go on raiding.', gone: 'That fire has gone out. Pick another.', shield: 'That camp has been raided enough for now. Pick another.', moved: 'They changed their guard while you were on your way. Pick a camp again.',
  rest: 'You have raided 40 camps since yesterday. Rest, and come back later.', bad: 'Something went wrong with that raid. Pick a camp again.', levels: 'Something went wrong with your camp. Try again later.', result: 'That raid could not be counted.', raid: 'That raid could not be counted.',
};
export const why = (e: unknown) => WHY[(e as NetError)?.why] ?? WHY.server;

const read = (): Me | null => { try { return JSON.parse(local.get('net') ?? 'null'); } catch { return null; } };
const write = (m: Me | null) => local.set('net', JSON.stringify(m));
const change = (p: Partial<Me>) => { const m = read(); if (m) write({ ...m, ...p }); };
/** the service knows this device (raids or the daily board) */
export const known = () => on && !!read();
/** this fire is open to raids */
export const joined = () => on && !!read()?.open;
export const trophies = () => read()?.trophies ?? 0;

async function call<T>(body: Record<string, unknown>): Promise<T> {
  let r: Response, v: { error?: Fail }; const stop = new AbortController(), t = setTimeout(() => stop.abort(), 12000);
  try { r = await fetch(API, { method: 'POST', body: JSON.stringify(body), signal: stop.signal, credentials: 'omit', referrerPolicy: 'no-referrer' }); v = await r.json(); } catch { throw new NetError('offline'); } finally { clearTimeout(t); }
  if (r.ok) return v as T; if (v.error === 'who') write(null); throw new NetError(v.error && v.error in WHY ? v.error : 'server');
}
const mine = <T>(what: string, more: Record<string, unknown> = {}) => { const m = read(); if (!m) return Promise.reject(new NetError('who')); return call<T>({ do: what, id: m.id, key: m.key, ...more }); };

/** makes this device known: a random id and key */
async function enter() {
  if (!read()) { const key = Array.from(crypto.getRandomValues(new Uint8Array(24)), (b) => b.toString(16).padStart(2, '0')).join(''), [a, b] = X.raids().name, { id } = await call<{ id: string }>({ do: 'join', key, a, b }); write({ id, key, trophies: 0, open: false, sent: '', raid: null, result: null }); }
}
/** opens this fire to other players */
export async function join() { await enter(); change({ open: true }); await sync(); }
/** the camp others raid follows the one on this device */
export async function sync() {
  const c = X.myCamp(); if (!c || !joined()) return; const text = pack(c); if (read()!.sent === text) return;
  try { await mine('camp', { camp: text }); }
  // a camp grown for weeks before its fire was opened is ahead of what the service allows a new player: it stands a level lower there for now
  catch (e) { if ((e as NetError).why !== 'levels') throw e; await mine('camp', { camp: pack({ ...c, guards: c.guards.map((g) => ({ ...g, level: Math.min(g.level, 4) })) }) }); return; }
  change({ sent: text });
}
/** forgets this player here and there */
export async function leave() { await mine('forget'); write(null); }

interface Row { name_a: number; name_b: number; trophies: number; camp: string | null }
const foeOf = (id: string, r: Row, revenge: boolean): X.Foe | null => r.camp && unpack(r.camp) ? { id, camp: r.camp, name: [r.name_a, r.name_b], trophies: r.trophies, revenge } : null;
export const campOf = (f: X.Foe): Camp => ({ ...unpack(f.camp)!, name: f.name, trophies: f.trophies });
export async function find() { const { camps } = await mine<{ camps: (Row & { target: string })[] }>('find'); return camps.map((c) => foeOf(c.target, c, false)).filter((f): f is X.Foe => !!f); }

export interface Raided { name: [number, number]; at: number; stars: number; broken: number; delta: number; fresh: boolean; answer: X.Foe | null }
export async function inbox(): Promise<Raided[]> {
  await deliver(); const v = await mine<{ trophies: number; raids: (Row & { raider: string; at: string; stars: number; broken: number; delta: number; fresh: boolean })[] }>('inbox'); change({ trophies: v.trophies });
  return v.raids.map((r) => ({ name: [r.name_a, r.name_b], at: Date.parse(r.at), stars: r.stars, broken: r.broken, delta: r.delta, fresh: r.fresh, answer: foeOf(r.raider, r, true) }));
}
/** `n` = trophies on the raids board, the score on a day's; `of` = how many are on a day's board */
export interface Place { rank: number; of: number; name: [number, number]; n: number; me: boolean }
export async function top(): Promise<Place[]> { const { top } = await mine<{ top: (Row & { rank: number; me: boolean })[] }>('top'); return top.map((r) => ({ rank: Number(r.rank), of: top.length, name: [r.name_a, r.name_b], n: r.trophies, me: r.me })); }
/** puts a Daily Rift run on its day's board and gives the board back; a lower score than your best leaves your place as it was */
export async function score(day: number, e: { total: number; kept: boolean; loops: number; secs: number }): Promise<Place[]> {
  await enter(); const v = await mine<{ day: (Row & { rank: number; of: number; score: number; me: boolean })[] }>('score', { day, score: e.total, kept: e.kept, loops: e.loops, secs: e.secs });
  return v.day.map((r) => ({ rank: Number(r.rank), of: Number(r.of), name: [r.name_a, r.name_b], n: r.score, me: r.me }));
}

/** the raid begins now: from here, walking out of it loses it */
export async function start(f: X.Foe) { await deliver().catch(() => {}); change({ raid: null }); const { raid } = await mine<{ raid: string }>('start', { target: f.id, camp: f.camp }); change({ raid }); }
/** the raid is over: its trophies, or null while the service can't be reached (the result is kept and sent later) */
export async function end(res: RaidResult): Promise<number | null> {
  const m = read(); if (!m?.raid) throw new NetError('raid');
  change({ raid: null, result: { raid: m.raid, stars: res.stars, broken: res.broken, falls: res.falls, secs: res.secs, at: Date.now() } });
  try { return await deliver(); } catch (e) { if (['offline', 'server', 'busy'].includes((e as NetError).why)) return null; throw e; }
}
async function deliver(): Promise<number | null> {
  const r = read()?.result; if (!r) return null; const { at, ...body } = r;
  if (Date.now() - at > 30 * 60e3) { change({ result: null }); return null; }   // too late: the service has closed it as lost
  try { const v = await mine<{ delta: number; trophies: number }>('end', body); change({ trophies: v.trophies, result: null }); return v.delta; }
  catch (e) { if (!['offline', 'server', 'busy'].includes((e as NetError).why)) change({ result: null }); throw e; }
}
