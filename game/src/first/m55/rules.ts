import type { Kit } from '../missions';
import { near } from '../near';
import type { Sim } from '../sim';
import { build, ground } from './plan';
import { City } from './state';
import { store } from './store';
/** everything of mission 55 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { build(S.solids); const M = new City(S); Object.assign(S.parts, store(M)); void k;
  near(S, 'p_55_', {}, []);
  const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on && M.job) { i.fire = false; i.jump = false; } if (on) S.hint = ''; const hosing = on && M.hose.have, want = i.fire, empty = on && (!!S.part?.bare || !!M.job); if (empty) { i.fire = false; y.gun = 'hammer'; } step(dt, i); if (!M.on || S.dead) return; if (!empty && S.part && y.gun === 'hammer') y.gun = 'rifle'; M.jet(dt, hosing && want); M.step(dt * S.slow); M.tidy();
    if (S.offers.length && S.offer?.k !== 'part' && S.offer?.k !== 'hit') S.offer = { k: 'part', s: S.offers[0].s }; };
  return { M }; }
export const under = ground;
