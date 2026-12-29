import type { Solid, Solids } from '../foot/solids';
import { H, type PlaceId } from './map';
import type { SceneId } from './scenes';
import { thingsIn } from './things';
/* The hard edges of a place, made from the one list. What moves or is loose gives its edge back so that it can go away */
export function edges(solids: Solids, place: PlaceId, scene: SceneId): Map<string, Solid> {
  const out = new Map<string, Solid>(); for (const t of thingsIn(place, scene)) { if (t.soft) continue; const y0 = t.y ?? (place === 'kitchen' ? H.floor : place === 'street' ? ground(t.x, t.z) : 0); out.set(t.id, solids.add({ id: t.id, x: t.x, z: t.z, turn: t.turn ?? 0, hx: t.size[0] / 2, hz: t.size[2] / 2, y0, y1: y0 + t.size[1], thin: t.thin, round: t.round ? t.size[0] / 2 : undefined, small: t.kind === 'loose' })); } return out;
}
/** how high the bare ground lies */
export const ground = (x: number, z: number) => (Math.abs(z) > 5.2 && Math.abs(z) < 7.4 && x > -9 && x < 73 ? H.pave : 0);
