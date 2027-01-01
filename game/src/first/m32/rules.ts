import type { Kit } from '../missions';
import type { Input, Sim } from '../sim';
import { flour } from './flour';
import { hunt } from './hunt';
import { ROOFS } from './high';
import { roofs } from './roofs';
import { Market } from './state';
import { tail } from './tail';
import { LONG, CAKE, FLOOR } from './high';
import { wedding } from './wedding';
/** everything of mission 32 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const M = new Market(S); void k; Object.assign(S.parts, flour(M), tail(M), hunt(M), roofs(M), wedding(M));
  const step = S.step.bind(S); S.step = (dt: number, inp: Input) => { if (!M.on) { step(dt, inp); return; } step(dt, inp); if (!M.on) return; M.after(dt * S.slow); M.shops.step(S, dt * S.slow, M.place === 'street' && !S.part?.still); if (S.offers.length > 3) S.offers.length = 3; if (S.offers.length && !S.offer) S.offer = { k: 'part', s: S.offers[0].s }; };
  /** how the test player goes */ const bot = (ph: string, k: { HOW: string; BY: string; good: boolean }): Plan | null => { const y = S.you; if (ph === 'roofs') { const f = S.foes.find((q) => q.st !== 'dead' && q.st !== 'fly' && q.st !== 'yield'); if (f) return { to: { x: f.x, z: f.z, r: 1.3 } }; const r = ROOFS.find((a) => y.x > a.x0 - 0.3 && y.x < a.x1 + 0.3 && Math.abs(y.y - a.y) < 0.25 && y.z > a.z0 && y.z < a.z1), e = r && r.k === 'lead' && r.x1 - y.x < 0.45, z = r?.id === 'e' ? -1.2 : r?.id === 'b' || r?.id === 'low1' ? 2.6 : r?.id === 'd' ? -2.4 : -0.3; if (y.x > 2049.5 && y.x < 2051.6 && Math.abs(y.z + 1.2) > 0.2) return { to: { x: y.x, z: -1.2, r: 0.12 } }; if (!r && y.x > 2051 && y.x < 2059) return { to: { x: 2060, z: -1.2, r: 0.5 } }; const side = r?.id === 'b' && y.x > 2022.8 && Math.abs(y.z - z) > 0.5; if (side) return { to: { x: y.x, z, r: 0.3 } }; if (r?.id === 'low1' || r?.id === 'low2') return { to: { x: r.x1 + 1, z: 2.6, r: 0.1 }, yaw: Math.PI / 2, jump: r.x1 - y.x < 0.55 }; return { to: { x: Math.max(y.x + 2, S.goal.at?.x ?? 0), z, r: 0.5 }, yaw: Math.PI / 2, jump: !!e && r!.id !== 'e' && r!.id !== 'b' }; } if (ph === 'wedding') { const F = M.feast!; if (!F.by) return k.BY === 'dance' ? { to: { x: FLOOR.x - 8.6, z: FLOOR.z, r: 0.5 }, press: /DANCE/ } : k.BY === 'cake' ? { to: { x: CAKE.x, z: CAKE.z - 0.3, r: 0.8 }, press: /CAKE/ } : { to: { x: LONG.x0 - 1, z: LONG.z, r: 0.7 }, press: /CRAWL/ }; if (F.by === 'dance') return { to: null, press: k.good || S.R() < 0.6 ? new RegExp('^' + F.ask) : /TURN/ }; if (F.by === 'cake') return { v: k.good ? 0.55 : 0.9, press: /HERE|STEADY/ }; return { to: F.hush > 0 && k.good ? null : { x: LONG.x1 + 1, z: LONG.z, r: 0.3 }, press: /LACES/ }; } return null; };
  return { M, bot }; }
interface Plan { to?: { x: number; z: number; r: number } | null; yaw?: number; pitch?: number; v?: number; press?: RegExp | null; jump?: boolean; duck?: boolean }
