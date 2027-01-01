import { spare } from '../spare';
import type { Kit } from '../missions';
import type { Input, Sim } from '../sim';
import { through } from '../through';
import { boats } from './boats';
import { fight } from './fight';
import { mill } from './mill';
import { night } from './night';
import { old } from './old';
import { deck, onBridge, onSquare, SQUARE, X } from './plan';
import { push } from './push';
import { Bridge } from './state';
import { table } from './table';
import { wire } from './wire';
/** everything of mission 35 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { spare(S, 'p_35_', { inside: /mill|night|old/ }); const M = new Bridge(S); Object.assign(S.parts, table(M), push(M), mill(M), fight(M), boats(M), night(M), old(M), wire(M, k.done)); through(S, 'p_35_', () => false);
  /* the road stops a shot and a camera too */ const cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thin = 0, all = false) => { const q = cast(o, d, max, thin, all); if (o.x < 1500 || d.y > -1e-4 || M.below) return q; let t = (deck(o.z) - o.y) / d.y; if (t < 0) return q; for (let i = 0; i < 4; i++) t = Math.max(0, (deck(o.z + d.z * t) - o.y) / d.y); const x = o.x + d.x * t, z = o.z + d.z * t; if (t < q.t && o.y > deck(o.z) - 0.1 && (onBridge(x, z) || onSquare(x, z))) return { t, hit: null }; const w = -o.y / d.y; return w > 0 && w < q.t && !onBridge(o.x + d.x * w, o.z + d.z * w) ? { t: w, hit: null } : q; };
  const step = S.step.bind(S); S.step = (dt: number, inp: Input) => { if (!M.on) { step(dt, inp); return; } step(dt, inp); if (!M.on) return; M.after(dt * S.slow, !!S.part?.still); if (S.offers.length > 3) S.offers.length = 3; if (S.offers.length && !S.offer) S.offer = { k: 'part', s: S.offers[0].s }; };
  void SQUARE; void X; return { M, ground: M.ground }; }
