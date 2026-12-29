import type * as THREE from 'three';
import { coarseShadow } from './shade';
import type { Solids } from '../../foot/solids';
import type { Spot } from '../map';
import type { Human } from '../moves/human';
import { you as make } from '../moves/you';
/* You: loaded once, taken along from scene to scene. The body, its recorded movement and its hands belong to moves/. */
let kept: Human | null = null;
export async function you(solids: Solids, gl: THREE.WebGLRenderer, three: typeof THREE, at: Spot, floor: number): Promise<Human> {
  if (!kept) { kept = await make({ THREE: three, renderer: gl, scene: 'S1', now: () => 0 }, solids, at); kept.root.updateMatrixWorld(true); coarseShadow(kept.root); } kept.root.visible = true; kept.enter(at, solids); kept.pos.y = floor; for (let i = 0; i < 4; i++) kept.step(1 / 30); return kept;
}
