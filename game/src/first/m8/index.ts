import { plain } from '../plain';
import type * as THREE from 'three';
import { lean } from '../few';
import { through } from '../through';
import { near } from '../near';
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
  Object.assign(k.S.parts, shift(W), range(W), machines(W), gate(W), cast(W), load(W), train(W, k)); near(k.S, 'p_8_', { worker: ['“Keep walking. Whoever walks is working.”', '“Forty chimneys, and not one of them draws in the wind.”', '“My father poured here. My father’s hands looked like gloves.”', '“Soup’s at six. Don’t ask what it was.”', '“New? Don’t stand under the crane. Nobody stands under the crane.”'], guard: ['The guard looks at your cap, not at you.', '“Nice evening,” says the guard. He doesn’t mean it.', '“Crate goes there, man goes here. Simple.”'], marit: ['Marit: “Don’t look at me. Look at the iron.”', 'Marit: “They count the shells at night. They never count us.”'], row: ['“Head down, hammer up.”'], high: ['“From up here you look like a mouse with a barrow.”'], '': ['“Mind the sparks. They remember you.”', '“It’s louder when it’s quiet, this place.”'] }); through(k.S, 'p_8_', () => !!W.arms || k.S.you.full); (window as unknown as { m8: unknown }).m8 = { W, L, moves, boards, ride };
  plain(k.S, 8); return lean(moves.group, { group: moves.group, ground, light: (f) => moves.light(f), update: (dt) => moves.update(dt), leave: () => { W.arms = ''; k.view.poles = null; for (const o of Object.values((moves as unknown as { mine: Record<string, { visible: boolean }> }).mine)) o.visible = false; } }, () => (window as never as { first?: { cam: THREE.PerspectiveCamera } }).first?.cam, { film: { scene: k.scene, sun: k.film.sun } });
} };
