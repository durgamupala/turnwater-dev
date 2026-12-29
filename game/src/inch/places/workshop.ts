import type { Thing } from '../things';
import { cut, type Cut } from './cut';
import type { Walls } from './walls';
/** the workshop from inside, with this place's own names; `gone` = the bar of the door that opens here */
export async function workshop(W: Walls, list: Thing[], p: string, gone: 'bar_lane' | 'bar_yard'): Promise<Cut> {
  const at = gone === 'bar_lane' ? { x: 50.165, z: -20.4 } : { x: 54.835, z: -21 }, ghost: Thing = { id: p + gone, ...at, y: 0, size: [0.09, 2.05, 1], kind: 'heavy' };
  return cut(await W.piece('inch_workshop'), p + 'room', [...list.filter((t) => t.id.startsWith(p)), ghost], (t) => t === ghost);
}
