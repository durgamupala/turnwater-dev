// The raids service: checks what the game sends, then calls one database function (schema.sql). It keeps no state and
// logs nothing about players. `call` runs a database function by name, so the tests can hand it a local Postgres.
import { unpack } from '../game/src/fight/echoes.ts';
import { fair, raidDay } from '../game/src/fight/daily.ts';
export type Call = (fn: string, args: Record<string, unknown>) => Promise<unknown>;

const CORS = { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type', 'access-control-allow-methods': 'POST, OPTIONS', 'access-control-max-age': '86400' };
const reply = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: { ...CORS, 'content-type': 'application/json', 'cache-control': 'no-store' } });
const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/, KEY = /^[\w-]{32,64}$/;
const int = (v: unknown, lo: number, hi: number) => Number.isInteger(v) && (v as number) >= lo && (v as number) <= hi;
/** refusals the game explains to the player; anything else is our fault */
const KNOWN: Record<string, number> = { who: 401, bad: 400, levels: 400, result: 400, raid: 409, gone: 404, shield: 409, moved: 409, rest: 429, busy: 429 };

export async function handle(req: Request, call: Call): Promise<Response> {
  if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
  if (req.method !== 'POST') return reply(405, { error: 'post' });
  const text = await req.text(); if (text.length > 2000) return reply(413, { error: 'big' });
  let q: Record<string, unknown>; try { q = JSON.parse(text); } catch { return reply(400, { error: 'bad' }); }
  if (!q || typeof q !== 'object') return reply(400, { error: 'bad' });
  const no = () => reply(400, { error: 'bad' });
  try {
    if (q.do === 'join') return KEY.test(String(q.key)) && int(q.a, 0, 23) && int(q.b, 0, 23) ? reply(200, { id: await call('tw_join', { p_key: q.key, p_a: q.a, p_b: q.b }) }) : no();
    if (!UUID.test(String(q.id)) || !KEY.test(String(q.key))) return no();
    const me = { p_id: q.id, p_key: q.key };
    switch (q.do) {
      case 'camp': { const c = unpack(String(q.camp)); if (!c) return no(); await call('tw_camp', { ...me, p_camp: q.camp, p_guards: c.guards.length, p_levels: c.guards.reduce((s, g) => s + g.level - 1, 0) }); return reply(200, {}); }
      case 'find': return reply(200, { camps: await call('tw_find', me) });
      case 'start': return UUID.test(String(q.target)) && unpack(String(q.camp)) ? reply(200, { raid: await call('tw_start', { ...me, p_target: q.target, p_camp: q.camp }) }) : no();
      case 'end': { if (!UUID.test(String(q.raid)) || !int(q.stars, 0, 3) || !int(q.broken, 0, 3) || !int(q.falls, 0, 3) || !int(q.secs, 0, 150)) return no();
        return reply(200, first(await call('tw_end', { ...me, p_raid: q.raid, p_stars: q.stars, p_broken: q.broken, p_falls: q.falls, p_secs: q.secs }))); }
      case 'inbox': return reply(200, { trophies: await call('tw_me', me), raids: await call('tw_inbox', me) });
      case 'top': return reply(200, { top: await call('tw_top', me) });
      // the open night, or the one that closed under a fight still being fought
      case 'score': { const now = Date.now(); if (q.day !== raidDay(now) && q.day !== raidDay(now - 15 * 60e3) || typeof q.kept !== 'boolean' || !int(q.loops, 0, 99) || !int(q.secs, 1, 3600) || !int(q.score, 0, 1e6)) return no();
        if (!fair(q.day as number, q.score as number, q.kept, q.loops as number, q.secs as number)) return reply(400, { error: 'result' }); await call('tw_score', { ...me, p_day: q.day, p_score: q.score }); return reply(200, { day: await call('tw_day', { ...me, p_day: q.day }) }); }
      case 'day': return int(q.day, 0, 1e6) ? reply(200, { day: await call('tw_day', { ...me, p_day: q.day }) }) : no();
      case 'forget': await call('tw_forget', me); return reply(200, {});
      default: return no();
    }
  } catch (e) { const m = String((e as Error)?.message ?? ''); return m in KNOWN ? reply(KNOWN[m], { error: m }) : reply(500, { error: 'server' }); }
}
const first = (v: unknown) => (Array.isArray(v) ? v[0] : v) ?? {};
