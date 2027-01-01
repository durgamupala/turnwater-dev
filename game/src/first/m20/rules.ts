import { near } from '../near';
import { CHAT } from './chat';
import { Nav, walkers } from '../m2/nav';
import type { Sim } from '../sim';
import { east } from './east';
import { high } from './high';
import { clamp, earth, ground, mid, Place, RACE, roadZ, SHELF, wide, X } from './place';
import { Trek } from './state';
import { west } from './west';
const ROWS = 96, HOLD = (s: string) => 1.3 + s.length * 0.05;
/** cut at the ends of sentences, else at commas */ export const rows = (s: string): string[] => { const cut = (q: string, re: RegExp) => q.split(re).filter(Boolean), bits = cut(s, /(?<=[.!?…:][”’]?) (?=\S)/).flatMap((b) => (b.length <= ROWS ? [b] : cut(b, /(?<=,”?) /))), l: string[] = []; for (const b of bits) { const a = l[l.length - 1]; if (a !== undefined && a.length + 1 + b.length <= ROWS) l[l.length - 1] = a + ' ' + b; else l.push(b); } let open = false; return l.map((b) => { let r = open ? '“' + b : b; for (const c of b) { if (c === '“') open = true; if (c === '”') open = false; } if (open) r += '”'; return r; }); };
/** everything of mission 20 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const place = new Place(S.solids), cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = earth(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const steep = (x: number, z: number): [number, number] => { const g = ground(x, z); for (const [a, b] of [[0.7, 0], [-0.7, 0], [0, 0.7], [0, -0.7]]) if (Math.abs(ground(x + a, z + b) - g) > 0.8) return [9, 0]; return [0, 0]; }; const nav = new Nav(S.solids, { y: ground, steep }, [X + 88, X + 592, -40, 52]); walkers(S, nav);
  const M = new Trek(place, nav); Object.assign(S.parts, west(M), high(M), east(M, done)); let told = -99, home = -99; const step = S.step.bind(S);
  S.step = (dt, i) => { step(dt, i); const p = String(S.phase); if (!p.startsWith('p_20_') || S.dead) return; M.step(S, dt, i); M.tidy(S); if (p === 'p_20_steps' || p === 'p_20_sled' || p === 'p_20_shelf' || p === 'p_20_roofs') return; const y = S.you, u = y.x - X, W = wide(u), m = mid(u); /* the rock on one side, the ice on the other: nobody goes on the ice */ if (u < -35) { y.x = X - 35; if (S.t - home > 14 || S.t < home) { home = S.t; S.say('That’s the way home. Cart behind cart is standing there, and nobody turns round today.'); } } const lo = u < 572 ? m - W + 5.0 : m - W + 0.7, hi = m + W - 0.1, z = clamp(y.z, lo, hi); if (z !== y.z && !y.climb) { const ice = y.z < lo && u < 572; y.z = z; if (ice && (S.t - told > 12 || S.t < told)) { told = S.t; S.say('The ice on the river’s talking. Nobody goes on there, not with sixty carts and not with one foot.'); } } };
  /* on an upright phone a line has three rows at most: what's longer comes in two or three, one after the other, and a sentence in quotes keeps its marks */ const say = S.say.bind(S), rest: string[] = []; let restT = 0, restAge = 0; S.say = (s) => { if (!String(S.phase).startsWith('p_20_') || s.length <= ROWS) { if (restAge > 7 || !s) rest.length = 0; say(s); restT = HOLD(s); return; } const l = rows(s); rest.length = 0; rest.push(...l.slice(1)); restAge = 0; say(l[0]); restT = HOLD(l[0]); };
  const old = S.step.bind(S); S.step = (dt, i) => { old(dt, i); if (!rest.length) return; restT -= dt; restAge += dt; if (restT < 0) { const s = rest.shift()!; say(s); restT = HOLD(s); } };
  /* whoever falls goes on in the same part; the third time the others carry him on to the next one */ const NEXT: Record<string, string> = { p_20_fall: 'p_20_wall', p_20_wall: 'p_20_hush', p_20_hush: 'p_20_hooks', p_20_hooks: 'p_20_steps', p_20_steps: 'p_20_shelf', p_20_shelf: 'p_20_sled', p_20_sled: 'p_20_count', p_20_count: 'p_20_roofs', p_20_roofs: 'p_20_ring', p_20_ring: 'p_20_thaw', p_20_thaw: 'p_20_end' }, again = S.again.bind(S);
  S.again = () => { const to = NEXT[String(S.phase)]; if (!to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('The others didn’t wait for you to get up. They laid you on the wool and drove on.'); };
  near(S, 'p_20_', CHAT, ['p_20_hush', 'p_20_count'], ['driver']);
  void RACE; void SHELF; void roadZ; return M; }
