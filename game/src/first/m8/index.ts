import type { Kit, Mission } from '../missions';
import { cast } from './cast';
import { FarLook } from './look_far';
import { DUSK, MovesLook } from './look_moves';
import { WorksLook } from './look_works';
import { gate } from './gate';
import { load } from './load';
import { machines } from './machines';
import { ground, X } from './plan';
import { boards, range } from './range';
import { shift } from './shift';
import { Works } from './state';
import { ride, train } from './train';
export { ground, X };
/* Mission 8, Forty chimneys: plan.ts is the works as numbers, state.ts what never stops in it, one file for each part, captain.ts the five captains, look_*.ts how it is seen. */
export const mission: Mission = { n: 8, name: 'Forty chimneys', first: 'p_8_shift', sky: DUSK, async make(k: Kit) {
  const W = new Works(k.S), L = new WorksLook(k.world.stuff); await L.load(); const moves = new MovesLook(W, L, new FarLook(), k); await moves.load();
  Object.assign(k.S.parts, shift(W), range(W), machines(W), gate(W), cast(W), load(W), train(W, k)); (window as unknown as { m8: unknown }).m8 = { W, L, moves, boards, ride };
  return { group: moves.group, ground, light: (f) => moves.light(f), update: (dt) => moves.update(dt), leave: () => { W.arms = ''; k.view.poles = null; for (const o of Object.values((moves as unknown as { mine: Record<string, { visible: boolean }> }).mine)) o.visible = false; } };
} };
