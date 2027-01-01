import type { Kit } from '../missions';
import { near } from '../near';
import type { Sim } from '../sim';
import { Shops, type Shop } from '../shop';
import { build, FLOORS, ground, V, X } from './plan';
import { City } from './state';
import { dam } from './dam';
import { opera } from './opera';
import { store } from './store';
import { top } from './top';
import { tram } from './tram';
/** the two stalls on the roof */ export const SHOPS: Shop[] = [{ id: 'hats55', name: 'LOST PROPERTY', at: V(X + 11, FLOORS[5], -4.6), on: V(X + 11, FLOORS[5] + 1, -6), goods: ['boots', 'gloves', 'plate', 'soles', 'sight'], open: () => true }, { id: 'tea55', name: 'TEA AND NAILS', at: V(X + 15.2, FLOORS[5], -3), on: V(X + 16.6, FLOORS[5] + 1, -3), goods: ['tea', 'lemon', 'pie', 'roll', 'stock', 'mag'], open: () => true }];
/** everything of mission 55 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { build(S.solids); const M = new City(S); const shops = new Shops(SHOPS); Object.assign(S.parts, store(M), top(M, shops), tram(M), opera(M), dam(M, k));
  near(S, 'p_55_', {}, []);
  const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on && M.job) { i.fire = false; i.jump = false; } if (on) S.hint = ''; const hosing = on && M.hose.have, want = i.fire, empty = on && (!!S.part?.bare || !!M.job); if (empty) { i.fire = false; y.gun = 'hammer'; } step(dt, i); if (!M.on || S.dead) return; if (!empty && S.part && y.gun === 'hammer') y.gun = 'rifle'; M.jet(dt, hosing && want); M.step(dt * S.slow); M.tidy(); if (S.phase === 'p_55_roof') shops.step(S, dt, !S.busy && !M.job);
    if (S.offers.length && S.offer?.k !== 'part' && S.offer?.k !== 'hit') S.offer = { k: 'part', s: S.offers[0].s }; };
  return { M, shops }; }
export const under = ground;
