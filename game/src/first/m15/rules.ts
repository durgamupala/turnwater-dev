import type { Kit } from '../missions';
import type { Sim } from '../sim';
import { dark } from './dark';
import { deep } from './deep';
import { first } from './first';
import { haul } from './haul';
import { ore } from './ore';
import { props } from './props';
import { hyp, live, Mine } from './state';
/** everything of mission 15 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const M = new Mine(S); Object.assign(S.parts, first(M), haul(M), ore(M), props(M), dark(M), deep(M, k));
  /* the boxes with things to buy: at a box the buttons are only the box's */ const step = S.step.bind(S); S.step = (dt, i) => { step(dt, i); if (!M.on || M.ride) return; const y = S.you, n = S.offers.length; M.shops.step(S, dt * S.slow, !S.busy && !M.keyAt && !live(S).some((f) => !f.mind && hyp(f.x - y.x, f.z - y.z) < 9)); if (S.offers.length > n) S.offers = S.offers.slice(n); };
  return M; }
