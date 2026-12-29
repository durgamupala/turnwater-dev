import * as THREE from 'three';
import type { Game } from '../game';
import { Stage, V, dice } from './stage21';
import { NEW, bigRope, cliff, deck, goods, kitchen, rail as fence, stall as shop } from '../places/skymarket';
import { Pile, ghost } from '../places/pile';
/* The market in the air, S21 and S22: decks on ropes between two cliffs. z grows towards the open end of the gorge, where the airships come from.
   Landing deck in the south (your kitchen stands there), a bridge, the main deck with four stalls, a bridge to the east, the cloth deck. */
export const DECK = { land: [-7, 7, -23, -10.5], main: [-13, 13, -6.5, 6.5], cloth: [17.5, 29.5, -6, 6] } as const, HOUSE = { x: 0, z: -17.6 };
export const STALLS = [{ id: 'flour', x: -9, z: -3.6 }, { id: 'chestnut', x: -4.6, z: -3.6 }, { id: 'letters', x: 4.6, z: -3.6 }, { id: 'barber', x: 9, z: -3.6 }] as const, CLOTH = { x: 24, z: -3.2 };
const DARK = 0x5f4a36;
/** your kitchen as one sees it from outside. The door looks to -z, the window with its broken pane to +z; turn it to let the door look at the market */
export function house(s: Stage) {
  const h = new THREE.Group(); h.name = 'your_kitchen'; h.position.set(HOUSE.x, 0, HOUSE.z); s.root.add(h); const { door, chimney } = kitchen(s, h); const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.12, 12, 8), new THREE.MeshBasicMaterial({ color: 0xffd9a0 })); lamp.position.set(0, 2.25, 0.4); h.add(lamp); return { root: h, door, chimney };
}
export function houseEdges(s: Stage) { const { x, z } = HOUSE; s.edge('kitchen_west', x - 2.125, 0, z, 0.25, 3, 5.5); s.edge('kitchen_east', x + 2.125, 0, z, 0.25, 3, 5.5); s.edge('kitchen_back', x, 0, z - 2.625, 4, 3, 0.25); s.edge('kitchen_front_w', x - 1.31, 0, z + 2.625, 1.62, 3, 0.25); s.edge('kitchen_front_e', x + 1.31, 0, z + 2.625, 1.62, 3, 0.25); s.edge('kitchen_leaf', x, 0, z + 2.7, 1, 2.1, 0.06, { kind: 'move' }); }
/** everything of the market but the kitchen. `to`: what moves while you fly */
export function market(g: Game, s: Stage) {
  const flags: THREE.Mesh[] = [], stall = new Map<string, THREE.Object3D[]>(); g.solids.ground = () => 0;
  const p = new Pile(s), far = new Pile(s); s.far(new THREE.PlaneGeometry(140, 900).rotateX(-Math.PI / 2), 0x5d7480, 0, -165, 120); for (const [i, r] of Object.values(DECK).entries()) deck(p, r, i + 1, i ? undefined : [HOUSE.x - 2.29, HOUSE.x + 2.29, HOUSE.z - 2.79, HOUSE.z + 2.79]); deck(p, [-1.4, 1.4, -10.5, -6.5], 5); deck(p, [13, 17.5, -1.4, 1.4], 6);
  /* rails: posts and a rope at hip height; the hard edge is one long low wall you see over */
  let n = 0; const rail = (x0: number, z0: number, x1: number, z1: number) => { const L = Math.hypot(x1 - x0, z1 - z0), a = Math.atan2(x1 - x0, z1 - z0); if (L < 0.3) return; fence(p, x0, z0, x1, z1, n); s.edge(`rail_${++n}`, (x0 + x1) / 2, 0, (z0 + z1) / 2, 0.12, 1.15, L + 0.1, { turn: a, thin: true, kind: 'wall' }); };
  { const [a, b, c, d] = DECK.land; rail(a, c, b, c); rail(a, c, a, d); rail(b, c, b, d); rail(a, d, -1.4, d); rail(1.4, d, b, d); } { const [a, b, c, d] = DECK.main; rail(a, c, -1.4, c); rail(1.4, c, b, c); rail(a, d, b, d); rail(a, c, a, d); rail(b, c, b, -1.4); rail(b, 1.4, b, d); } { const [a, b, c, d] = DECK.cloth; rail(a, c, b, c); rail(a, d, b, d); rail(b, c, b, d); rail(a, c, a, -1.4); rail(a, 1.4, a, d); } rail(-1.4, -10.5, -1.4, -6.5); rail(1.4, -10.5, 1.4, -6.5); rail(13, -1.4, 17.5, -1.4); rail(13, 1.4, 17.5, 1.4);
  /* the big ropes to the cliffs */ const rope = (id: string, a: THREE.Vector3, b: THREE.Vector3) => { (b.x < 0 ? west : east).push(b); return bigRope(s, id, a, b); }, west: THREE.Vector3[] = [], east: THREE.Vector3[] = [];
  const ropes = [rope('rope_nw', V(-13, 0, 6.5), V(-33, 26, 16)), rope('rope_ne', V(29.5, 0, 6), V(37, 24, 16)), rope('rope_sw', V(-13, 0, -6.5), V(-33, 26, -16)), rope('rope_se', V(29.5, 0, -6), V(37, 24, -16)), rope('rope_lw', V(-7, 0, -23), V(-33, 24, -34)), rope('rope_le', V(7, 0, -23), V(37, 24, -34))];
  cliff(far, -1, 88, west); cliff(far, 1, 79, east); far.put(s.root, 'gorge', { shadow: false });
  /* stalls: the boxes of the table and the posts are hard and stay for the checks; what is drawn is one piece */
  const table = (id: (typeof STALLS)[number]['id'] | 'cloth', x: number, z: number, cloth: number) => { const L: THREE.Object3D[] = [ghost(s.box(`${id}_table`, x, 0, z, 2.3, 0.92, 0.8, 0x92745a))]; for (const [i, [a, b]] of [[-1.25, 0.75], [1.25, 0.75], [-1.25, -1.5], [1.25, -1.5]].entries()) L.push(ghost(s.box(`${id}_post${i}`, x + a, 0, z + b, 0.08, 2.35, 0.08, DARK, { round: true, thin: true }))); L.push(shop(s, id, x, z, cloth)); stall.set(id, L); };
  for (const [i, q] of STALLS.entries()) table(q.id, q.x, q.z, [0x88928f, 0x8f7f63, 0x7f8390, 0x85907f][i]); table('cloth', CLOTH.x, CLOTH.z, 0xa1937a); const B = STALLS[3];
  ghost(s.box('barber_chair', B.x - 0.2, 0, B.z + 1.7, 0.5, 0.48, 0.5, 0x6a4c34, { step: false })); ghost(s.box('barber_chair_back', B.x - 0.2, 0.48, B.z + 1.93, 0.5, 0.5, 0.05, 0x6a4c34, { thin: true })); ghost(s.box('cloth_crate', 27.6, 0, -4.4, 1.2, 0.9, 0.8, 0x7b6047)); ghost(s.box('spice_barrel', 11.9, 0, 5.4, 0.6, 0.85, 0.6, 0x6d5138, { round: true })); ghost(s.box('main_crate', -11.8, 0, 5.2, 1, 0.8, 0.8, 0x7b6047)); ghost(s.box('main_crate2', -11.75, 0.8, 5.2, 0.7, 0.5, 0.6, 0x86694d));
  goods(p); for (const [id, x, z, w, h] of NEW) s.edge(id, x, 0, z, w, h, w, { round: true }); for (const [id, x] of [['winch_w', -6.2], ['winch_e', 6.2]] as const) s.edge(id, x, 0, -22.2, 1.04, 0.86, 0.72); p.put(s.root, 'decks');
  /* flags show the wind */ for (const [i, [x, z]] of [[-12.4, 6.3], [0, 6.3], [12.4, 6.3], [18, 5.8], [29, 5.8]].entries()) { s.far(new THREE.CylinderGeometry(0.05, 0.07, 6, 8), DARK, x, 3, z); const G = new THREE.PlaneGeometry(1.8, 0.7, 8, 1); G.translate(0.9, 0, 0); const m = new THREE.Mesh(G, s.mat([0x8fb0bd, 0xd9c48c, 0x9cb58e, 0xd9c48c, 0x8fb0bd][i], { side: THREE.DoubleSide })); m.position.set(x, 5.5, z); m.name = `flag_${i}`; s.root.add(m); flags.push(m); }
  s.done(s.root, 'gorge_and_decks');
  return { flags, ropes, stall, /** dir: where the flags point, rotation as in map.ts; k: how strong */ wind: (t: number, dir: number, k: number) => { for (const [i, f] of flags.entries()) { f.rotation.y = dir - Math.PI / 2 + Math.sin(t * 2.1 + i) * 0.12; f.rotation.z = -(1 - k) * 1.1; const p = f.geometry.getAttribute('position'); for (let j = 0; j < p.count; j++) p.setZ(j, Math.sin(p.getX(j) * 4 - t * 9 * k + i) * 0.14 * p.getX(j)); p.needsUpdate = true; } } };
}
export type Market = ReturnType<typeof market>;
