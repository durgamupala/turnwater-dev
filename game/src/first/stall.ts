import * as THREE from 'three';
import type { Solids } from '../foot/solids';
import { board } from './board';
import type { P3 } from './sim';
import { mesh, nothing, rod, tone, V, type Made } from './things';
/* A shop without a house: two poles and a painted board over the table, so that one sees from afar where something is sold (Raju, 1 Jan: "There should be boards to shops like in real work so that I can see them when I roam around").
   Stands at 0,0,0 and looks along +z (to whoever buys). `half` = how far the poles stand from the middle, `up` = how high the board hangs. */
export function stall(stuff: Parameters<typeof mesh>[1], name: string, half = 1.0, up = 2.25, back = 0, sink = 0.3): THREE.Group {
  const o = new THREE.Group(), m: Made = nothing(), h = 0.44; for (const e of [-1, 1]) { m.wood.push(tone(rod(V(e * half, -sink, back), V(e * half, up + h / 2 + 0.12, back), 0.042, 0.036, 9), 0x7a6142)); m.iron.push(tone(rod(V(e * (half - 0.16), up + 0.1, back), V(e * half, up + 0.1, back), 0.012), 0x2b2927)); }
  const b = board(m, name, V(0, up, back), 0, half * 2 - 0.2, h); o.add(mesh(m, stuff, 'stall ' + name), b); o.name = 'stall'; return o;
}
/** the two poles to bump into, for a stall at x, y, z turned by yaw */
export function poles(s: Solids, x: number, y: number, z: number, yaw: number, half = 1.0, back = 0) { for (const e of [-1, 1]) { const u = e * half, px = x + Math.cos(yaw) * u + Math.sin(yaw) * back, pz = z - Math.sin(yaw) * u + Math.cos(yaw) * back; s.add({ x: px, z: pz, turn: 0, hx: 0.045, hz: 0.045, y0: y - 0.5, y1: y + 2.6, round: 0.045, id: 'stall_pole' }); } }
/** boards over all shops of a list: `on` is the top of the table, `floor` how far the ground lies under it */
export function stalls(group: THREE.Object3D, stuff: Parameters<typeof mesh>[1], solids: Solids, shops: { name: string; at: P3; on: P3 }[], floor: number, half = 1.0, back = -0.42, up = 2.25) {
  for (const q of shops) { const yaw = Math.atan2(q.at.x - q.on.x, q.at.z - q.on.z), o = stall(stuff, q.name, half, up, back); o.position.set(q.on.x, q.on.y - floor, q.on.z); o.rotation.y = yaw; group.add(o); poles(solids, q.on.x, q.on.y - floor, q.on.z, yaw, half, back); }
}
