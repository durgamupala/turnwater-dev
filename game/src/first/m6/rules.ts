import { apart } from '../m2/apart';
import { Nav, walkers } from '../m2/nav';
import type { Part } from '../part';
import type { Sim } from '../sim';
import { Farm } from './farm';
import { Field, height, ray, stand, X0, X1, Z0, Z1 } from './field';
import { torch } from './torch';
/** everything of mission 6 that needs no picture: a program can play it (lab/first/m6/play.ts) */
export function rules(S: Sim, k: { done(t: string, w: string): void }) {
  const F = new Field(() => S.R()), M = new Farm(F); stand(S.solids, F); const cast = S.solids.ray.bind(S.solids), move = S.solids.move.bind(S.solids);
  S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; }; S.solids.move = (p, r, dx, dz, tall) => ((p as unknown) === S.you && M.H.fixed ? false : move(p, r, dx, dz, tall));
  const nav = new Nav(S.solids, { y: height, steep: () => [0, 0] }, [X0 + 1, X1 - 1, Z0 + 1, Z1 - 1]); walkers(S, nav);
  /** torches and burning bundles fly past him, and still they're his to stop */ const danger = S.danger.bind(S); S.danger = () => danger() ?? ours(S); const step = S.step.bind(S); S.step = (dt, i) => { const on = S.phase.startsWith('p_6_'); if (on && M.H.fixed) i.jump = false; step(dt, i); if (!on) return; F.step(dt * S.slow); edge(S); apart(S, M.H); };
  Object.assign(S.parts, torch(M) as Record<string, Part>); void k; return { F, M, nav };
}
function ours(S: Sim) { if (!S.phase.startsWith('p_6_') || S.shots.some((s) => s.held)) return null; const y = S.you, s = S.shots.filter((q) => q.r === 0 && !q.sent && q.t > 0 && Math.hypot(q.p.x - y.x, q.p.z - y.z) < 34).sort((a, b) => (a.T - a.t) - (b.T - b.t))[0]; return s ? { s, eta: s.T - s.t } : null; }
/** hedges all round; whoever climbs one is called back */
let told = -99; function edge(S: Sim) { const y = S.you; if (y.x < 1100) return; const x = Math.max(X0 + 2.8, Math.min(X1 - 2.8, y.x)), z = Math.max(Z0 + 2.8, Math.min(Z1 - 2.8, y.z)), c = y.climb; if (c && (c.b.x < X0 + 2.8 || c.b.x > X1 - 2.8 || c.b.z < Z0 + 2.8 || c.b.z > Z1 - 2.8)) { y.climb = null; y.vy = 0; } else if (x === y.x && z === y.z) return; y.x = x; y.z = z; if (S.t - told > 9 || S.t < told) { told = S.t; S.say('Thorns, as thick as a wall. The grain is on this side.'); } }
