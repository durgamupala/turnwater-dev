import type { Kit } from '../missions';
import { near } from '../near';
import type { Input, Sim } from '../sim';
import { through } from '../through';
import { clock } from './clock';
import { dance } from './dance';
import { fight } from './fight';
import { garden } from './garden';
import { quiet } from './quiet';
import { Masque } from './state';
/** everything of mission 42 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const M = new Masque(S); Object.assign(S.parts, dance(M, k.done), quiet(M), fight(M), clock(M), garden(M)); through(S, 'p_42_', () => false);
  /* the floor stops a shot and a camera too */ const cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thin = 0, all = false) => { const q = cast(o, d, max, thin, all); if (o.x < 1500 || !M.on || d.y > -1e-4 || o.y < 0) return q; const t = -o.y / d.y; return t < q.t ? { t, hit: null } : q; };
  const step = S.step.bind(S); S.step = (dt: number, inp: Input) => { if (!M.on) { step(dt, inp); return; } M.inp = inp; step(dt, inp); if (!M.on) return; M.after(dt * S.slow, !!S.part?.still); if (S.offers.length > 3) S.offers.length = 3; if (S.offers.length && !S.offer) S.offer = { k: 'part', s: S.offers[0].s }; };
  near(S, 'p_42_', {
    porter: ['“Nice suit. I knew somebody who had one like it. An hour ago.”', '“No rifles on the dance floor. Knives are all right.”', '“I’m not armed. Well. Hardly.”'],
    maskman: ['“The bear’s been worn by three mayors. It still smells of them.”', '“Masks back before sunrise. Faces too.”'],
    friend: ['“I only came for the almonds.”', '“Your sleeve’s torn. It wasn’t, when you came.”'],
  }, ['p_42_first', 'p_42_waltz', 'p_42_toast'], []);
  return { M, ground: M.ground }; }
