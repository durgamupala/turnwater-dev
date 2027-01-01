import { Nav, walkers } from '../m2/nav';
import type { Sim } from '../sim';
import { east } from './east';
import { high } from './high';
import { clamp, earth, ground, mid, Place, RACE, roadZ, SHELF, wide, X } from './place';
import { Trek } from './state';
import { west } from './west';
/** everything of mission 20 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const place = new Place(S.solids), cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = earth(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const steep = (x: number, z: number): [number, number] => { const g = ground(x, z); for (const [a, b] of [[0.7, 0], [-0.7, 0], [0, 0.7], [0, -0.7]]) if (Math.abs(ground(x + a, z + b) - g) > 0.8) return [9, 0]; return [0, 0]; }; const nav = new Nav(S.solids, { y: ground, steep }, [X + 88, X + 592, -40, 52]); walkers(S, nav);
  const M = new Trek(place, nav); Object.assign(S.parts, west(M), high(M), east(M, done)); let told = -99; const step = S.step.bind(S);
  S.step = (dt, i) => { step(dt, i); const p = String(S.phase); if (!p.startsWith('p_20_') || S.dead) return; M.step(S, dt, i); M.tidy(S); if (p === 'p_20_sled' || p === 'p_20_shelf' || p === 'p_20_roofs') return; const y = S.you, u = y.x - X, W = wide(u), m = mid(u); /* the rock on one side, the ice on the other: nobody goes on the ice */ const lo = u < 572 ? m - W + 5.0 : m - W + 0.7, hi = m + W - 0.1, z = clamp(y.z, lo, hi); if (z !== y.z && !y.climb) { const ice = y.z < lo && u < 572; y.z = z; if (ice && (S.t - told > 12 || S.t < told)) { told = S.t; S.say('The ice on the river’s talking. Nobody goes on there, not with sixty carts and not with one foot.'); } } };
  /* whoever falls goes on in the same part; the third time the others carry him on to the next one */ const NEXT: Record<string, string> = { p_20_fall: 'p_20_wall', p_20_wall: 'p_20_hush', p_20_hush: 'p_20_hooks', p_20_hooks: 'p_20_shelf', p_20_shelf: 'p_20_sled', p_20_sled: 'p_20_count', p_20_count: 'p_20_roofs', p_20_roofs: 'p_20_ring', p_20_ring: 'p_20_thaw', p_20_thaw: 'p_20_end' }, again = S.again.bind(S);
  S.again = () => { const to = NEXT[String(S.phase)]; if (!to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('The others didn’t wait for you to get up. They laid you on the wool and drove on.'); };
  void RACE; void SHELF; void roadZ; return M; }
