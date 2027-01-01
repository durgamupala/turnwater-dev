import type { Kit } from '../missions';
import type { Foe, Sim } from '../sim';
import { Shops } from '../shop';
import type { Siege } from '../wall';
import { Late } from '../late/late';
import { ways as onHill } from '../m43/rules';
import { ways as onShip } from '../m38/rules';
import { dala } from './dala';
import { fronts } from './fronts';
import { house } from './house';
import { hyp, V } from './places';
import { storm } from './storm';
import { town } from './town';
import { War } from './war';
/** everything of mission 48 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>, siege: () => Siege | null = () => null) { const M = new War(S, k), K = S.solids, at = (p: string) => () => M.on && M.place === p, inside = () => M.on && (M.place === 'home' || M.place === 'dala'), town_ = () => M.on && M.place === 'town';
  M.late = new Late(S, { way: (f, to) => (M.place === 'hill' ? M.H.flow.next(f, to) : null) ?? to, hunt: false, folk: 9, most: 2 });
  const F = fronts(M), all = { ...town(M, siege), ...house(M, () => F.next()), ...storm(M), ...dala(M) }; delete (F as Record<string, unknown>).next_; for (const [id, p] of Object.entries(all)) S.parts[id] = M.part(p); S.parts.p_48_river = M.part(F.p_48_river); S.parts.p_48_hill = M.part(F.p_48_hill);
  onHill(S, M.H, at('hill')); onShip(S, M.T, at('ship'));
  /* in the two houses: stairs, floors, and nobody leaves the yard */ const go = S.go.bind(S); S.go = (f, x, z, dt, slide = false) => { const w0 = inside() ? M.flow : null; if (!w0 || !w0.on(f.x, f.z)) return go(f, x, z, dt, slide); const you = hyp(x - S.you.x, z - S.you.z) < 3, l = hyp(x - f.x, z - f.z), h = you ? S.you.y : f.y; if (l < 0.24 && Math.abs(h - f.y) < 0.6) return true; const w = w0.next(f, V(x, h, z)); if (!w) return l < 2.5; const last = Math.abs(w.x - x) + Math.abs(w.z - z) < 0.01, t = f.tx, u = f.tz, p = f.path, q = f.seen, r = go(f, w.x, w.z, dt, true); f.tx = t; f.tz = u; f.path = p; f.seen = q; return last && r; };
  const fl = S.floor.bind(S); S.floor = (f) => (inside() ? K.floor(f.x, f.z, f.y + 0.1) : fl(f)); const step = S.step.bind(S), feet = (dt: number) => { for (const l of [S.foes, S.pals]) for (const f of l as Foe[]) { if (f.own === 'girl') continue; if (f.st !== 'fly' && f.st !== 'climb') { const h = M.H.feet.get(f) ?? f.y, g = K.floor(f.x, f.z, h + 0.1); f.y = h + Math.max(-9 * dt, Math.min(7 * dt, g - h)); } M.H.feet.set(f, f.y); } }; S.step = (dt, i) => { step(dt, i); if (inside()) feet(dt); };
  const shops = new Shops([{ id: 'm48', name: 'THE COOK', at: V(36, 0, 4.1), on: V(36.6, 1, 4.9), goods: ['tea', 'roll', 'pie', 'lemon', 'gloves', 'plate', 'mag', 'stock'], reach: 2.2, open: () => S.phase === 'p_48_name' && !S.offers.length }]); S.hooks.push((_s, dt) => { if (town_()) shops.step(S, dt, S.phase === 'p_48_name' && !S.offers.length && !S.busy && !S.lead); });
  return { M, shops: shops.list }; }
