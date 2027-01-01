import { apart } from '../m2/apart';
import { Nav, walkers } from '../m2/nav';
import { Road } from '../m2/state';
import type { Gorge } from '../m2/gorge';
import type { Kit } from '../missions';
import type { Sim } from '../sim';
import { all } from './all';
import { high } from './high';
import { low } from './low';
import { height, ray, WIDE, X0, X1 } from './plan';
import { hyp, travel, V, Valley } from './valley';
/** everything of mission 21 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  const Q = new Valley(S), cast = S.solids.ray.bind(S.solids), move = S.solids.move.bind(S.solids), sees = S.sees.bind(S);
  S.solids.ray = (o, d, max, thin = 0, all = false) => { const q = cast(o, d, max, thin, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; }; S.solids.move = (p, r, dx, dz, tall) => ((p as unknown) === S.you && Q.B.on ? false : move(p, r, dx, dz, tall));
  /* in the fog they see no further than you do */ S.sees = (o, max = 90) => { if (!S.phase.startsWith('p_21_')) return sees(o, max); const y = S.you, f = Math.max(Q.thick(o.x), Q.thick(y.x)), blind = Q.mouth > 0 && Q.fog && o.x > 2166 ? 0.55 : 1, q = sees(o, Math.min(max, (60 - 40 * f) * blind)); return q; };
  const nav = new Nav(S.solids, { y: height, steep: () => [0, 0] }, [X0, X1, -WIDE - 3, WIDE + 3]); walkers(S, nav);
  /* the shared contact rule asks for the name of a part of mission 2 */ const like = Object.create(S, { phase: { get: () => 'p_2_like' }, foes: { get: () => S.foes.filter((f) => f.own !== 'raft' && f.own !== 'steer') } }) as Sim, none = new Road({ mid: () => 0, y: height } as unknown as Gorge); let told = -99;
  const step = S.step.bind(S); S.step = (dt, i) => { const on = S.phase.startsWith('p_21_'); if (on && Q.B.on) { i.jump = false; i.duck = false; } step(dt, i); if (!on) return; const y = S.you; none.fixed = Q.B.on; apart(like, none);
    if (!Q.B.on) { /* the slopes: too steep to climb, thick with firs */ const lim = WIDE - 0.6; if (Math.abs(y.z) > lim || y.x < X0 + 1 || y.x > X1 - 1) { y.z = Math.max(-lim, Math.min(lim, y.z)); y.x = Math.max(X0 + 1, Math.min(X1 - 1, y.x)); y.climb = null; if (S.t - told > 9 || S.t < told) { told = S.t; S.say('Firs, as thick as a brush, and wet rock under them. The way is along the river.'); } } }
    void V; void hyp; };
  Object.assign(S.parts, travel(Q), low(Q), high(Q, k), all(Q)); return { Q, nav };
}
