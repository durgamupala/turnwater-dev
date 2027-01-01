import type { Kit } from '../missions';
import type { Input, Sim } from '../sim';
import { flour } from './flour';
import { Market } from './state';
/** everything of mission 32 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const M = new Market(S); void k; Object.assign(S.parts, flour(M));
  const step = S.step.bind(S); S.step = (dt: number, inp: Input) => { if (!M.on) { step(dt, inp); return; } step(dt, inp); if (!M.on) return; M.after(dt * S.slow); M.shops.step(S, dt * S.slow, M.place === 'street' && !S.part?.still); if (S.offers.length > 3) S.offers.length = 3; if (S.offers.length && !S.offer) S.offer = { k: 'part', s: S.offers[0].s }; };
  return { M }; }
