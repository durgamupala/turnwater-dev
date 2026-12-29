import type { Solid, Solids } from '../foot/solids';
import { H, type PlaceId } from './map';
import type { SceneId } from './scenes';
import { thingsIn } from './things';
/* The hard edges of a place, made from the one list. What moves or is loose gives its edge back so that it can go away */
export function edges(solids: Solids, place: PlaceId, scene: SceneId): Map<string, Solid> {
  const out = new Map<string, Solid>(); for (const t of thingsIn(place, scene)) { if (t.soft) continue; const y0 = t.y ?? (place === 'kitchen' ? H.floor : place === 'street' ? ground(t.x, t.z) : 0); out.set(t.id, solids.add({ id: t.id, x: t.x, z: t.z, turn: t.turn ?? 0, hx: t.size[0] / 2, hz: t.size[2] / 2, y0, y1: y0 + (t.step === false ? Math.max(0.45, t.size[1]) : t.size[1]), thin: t.thin, round: t.round ? t.size[0] / 2 : undefined, small: t.kind === 'loose' }));
    /* a door that stands open is as hard as a shut one: its leaf, turned about its hinge */ if (t.kind === 'move' && t.size[1] > 1.5) { const long = t.size[0] > t.size[2], wide = long ? t.size[0] : t.size[2], T = (long ? t.size[2] : t.size[0]) / 2 + 0.001;
      (t.opens ?? [{ x: t.x - (long ? wide / 2 - T : 0), z: t.z - (long ? 0 : wide / 2 - T), turn: OPEN, wide }]).forEach((w, i) => { let x = t.x, z = t.z, turn = t.turn ?? 0, W = wide / 2; if ('dx' in w) { x += w.dx; z += w.dz; } else { W = (w.wide ?? wide) / 2; const ax = (long ? t.x - w.x : 0), az = (long ? 0 : t.z - w.z), n = Math.hypot(ax, az) || 1, L = w.wide === wide && !t.opens ? W - T : W; /* from the hinge towards the middle, then turned */ const ux = ax / n * L, uz = az / n * L, c = Math.cos(w.turn), q = Math.sin(w.turn); x = w.x + ux * c + uz * q; z = w.z - ux * q + uz * c; turn = w.turn; }
        const o = solids.add({ id: `${t.id}_open${i || ''}`, x, z, turn, hx: long ? W : t.size[0] / 2, hz: long ? t.size[2] / 2 : W, y0, y1: y0 + t.size[1], thin: true }); o.off = true; out.set(o.id!, o); }); } } return out;
}
/** how far a door opens */ export const OPEN = -Math.PI / 2;
/** how high the bare ground lies */
export const ground = (x: number, z: number) => (Math.abs(z) > 5.2 && Math.abs(z) < 7.4 && x > -9 && x < 73 ? H.pave : 0);
