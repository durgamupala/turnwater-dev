import type * as THREE from 'three';
import type { Thing } from '../things';
import { cut, type Cut } from './cut';
import type { Walls } from './walls';
/** the workshop from inside, with this place's own names; `gone` = the bar of the door that opens here */
export async function workshop(W: Walls, list: Thing[], p: string, gone: 'bar_lane' | 'bar_yard'): Promise<Cut> {
  const at = gone === 'bar_lane' ? { x: 50.165, z: -20.4 } : { x: 54.835, z: -21 }, ghost: Thing = { id: p + gone, ...at, y: 0, size: [0.09, 2.05, 1], kind: 'heavy' };
  const m = await W.piece('inch_workshop'); /* whoever steps in from the yard's sun sees a room, not a black hole: an eye opens up, the camera here does not */ ((m.material as THREE.Material).userData.u as Record<string, THREE.IUniform>).uScale.value *= gone === 'bar_yard' ? 3 : 1.7;
  return cut(m, p + 'room', [...list.filter((t) => t.id.startsWith(p)), ghost], (t) => t === ghost);
}
