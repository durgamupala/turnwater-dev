import { apart } from '../m2/apart';
import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import type { Sim } from '../sim';
import { Battle } from './battle';
import { Host, hyp } from './host';
import { last } from './four';
import { charge } from './guns';
import { morning } from './one';
import { BOX, EDGE, hedge, height, ray } from './plan';
import { after } from './three';
import { thick } from './two';
/** everything of mission 17 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  const M = new Host(S), B = new Battle(M), cast = S.solids.ray.bind(S.solids), move = S.solids.move.bind(S.solids); hedge(S.solids);
  S.solids.ray = (o, d, max, thin = 0, all = false) => { const q = cast(o, d, max, thin, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; }; S.solids.move = (p, r, dx, dz, tall) => ((p as unknown) === S.you && M.H.fixed ? false : move(p, r, dx, dz, tall));
  const nav = new Nav(S.solids, { y: height, steep: () => [0, 0] }, [BOX[0], BOX[1], -EDGE, EDGE]); walkers(S, nav);
  /* the shared contact rule asks for the name of a part of mission 2, and looks only at the horses near you: the others keep their places in the column by themselves */ const like = Object.create(S, { phase: { get: () => 'p_2_like' }, /* who lies on a stretcher is carried, not pushed aside */ foes: { get: () => S.foes.filter((f) => f.own !== 'lies') }, pals: { get: () => S.pals.filter((f) => f.own !== 'lies') } }) as Sim, near = Object.create(M.H) as typeof M.H; let told = -99;
  const step = S.step.bind(S); S.step = (dt, i) => { const on = S.phase.startsWith('p_17_'); if (on && M.H.fixed) i.jump = false; step(dt, i); if (!on) return; const y = S.you; near.horses = M.H.horses.filter((h) => hyp(h.x - y.x, h.z - y.z) < 40); apart(like, near); for (const g of M.figs) if (g.h && hyp(g.x - y.x, g.z - y.z) < 40) { g.x = g.h.x; g.z = g.h.z; }
    /* the hedge: thorns as thick as a wall, with the next field behind it */ if (!M.H.fixed) { const x = Math.max(BOX[0] + 0.4, Math.min(BOX[1] - 0.4, y.x)), z = Math.max(-EDGE + 0.4, Math.min(EDGE - 0.4, y.z)); if (x !== y.x || z !== y.z) { y.climb = null; y.x = x; y.z = z; if (S.t - told > 9 || S.t < told) { told = S.t; S.say('Blackthorn, three metres deep. Whoever planted that didn’t like visitors.'); } } } };
  Object.assign(S.parts, morning(M, B), charge(M, B), thick(M), after(M, B), last(M, k)); return { M, B, nav };
}
