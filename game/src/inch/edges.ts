import type { Solid, Solids } from '../foot/solids';
import { H, type PlaceId } from './map';
import type { SceneId } from './scenes';
import { thingsIn } from './things';
/* The hard edges of a place, made from the one list. What moves or is loose gives its edge back so that it can go away */
export function edges(solids: Solids, place: PlaceId, scene: SceneId): Map<string, Solid> {
  const out = new Map<string, Solid>(); for (const t of thingsIn(place, scene)) { if (t.soft) continue; const y0 = t.y ?? (place === 'kitchen' ? H.floor : place === 'street' ? ground(t.x, t.z) : 0); out.set(t.id, solids.add({ id: t.id, x: t.x, z: t.z, turn: t.turn ?? 0, hx: t.size[0] / 2, hz: t.size[2] / 2, y0, y1: y0 + t.size[1], thin: t.thin, round: t.round ? t.size[0] / 2 : undefined, small: t.kind === 'loose' }));
    /* a door that stands open is as hard as a shut one: its leaf, turned about its hinge */ if (t.kind === 'move' && t.size[1] > 1.5) { const long = t.size[0] > t.size[2], T = (long ? t.size[2] : t.size[0]) / 2 + 0.001, W = (long ? t.size[0] : t.size[2]) / 2, L = W - T, hx = t.x - (long ? L : 0), hz = t.z - (long ? 0 : L), o = solids.add({ id: t.id + '_open', x: hx + (long ? Math.cos(OPEN) : Math.sin(OPEN)) * L, z: hz + (long ? -Math.sin(OPEN) : Math.cos(OPEN)) * L, turn: OPEN, hx: t.size[0] / 2, hz: t.size[2] / 2, y0, y1: y0 + t.size[1], thin: true }); o.off = true; out.set(t.id + '_open', o); } } return out;
}
/** how far a door opens */ export const OPEN = -Math.PI / 2;
/** how high the bare ground lies */
export const ground = (x: number, z: number) => (Math.abs(z) > 5.2 && Math.abs(z) < 7.4 && x > -9 && x < 73 ? H.pave : 0);
