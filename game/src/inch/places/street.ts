import * as THREE from 'three';
import { Solids } from '../../foot/solids';
import { fire } from '../../foot/litroom';
import { LOOKS } from '../../foot/slices';
import { washing } from '../../foot/wash';
import { clearFront, photoFront } from './photofront';
import { plant } from './green';
import { airOn } from '../../next/cine';
import type { MakePlace } from '../contract';
import { thingsIn } from '../things';
import { whole } from '../things/street';
import { yard } from '../things/yard';
import { Bakery } from './bakery';
import { cut, Doors } from './cut';
import { Leaves } from './leaves';
import { OUTDOORS } from './light';
import { Props } from './props';
import { stock } from './rooms';
import { Walls, shade } from './walls';
/* Oven Street, S2. Houses, stones and church are the baked street of the old sample (tools/game/walkstreet), which already lies in map metres, cleaned of its story;
   town wall, gates, pump, cart, your windows and door are new (tools/game/inch_places/town.py). The bakery can be entered. */
const OLD = /^(ground|walls)$/;
/** takes triangles out of a piece that is not needed as it was */
function without(m: THREE.Mesh, out: (x: number, y: number, z: number) => boolean) {
  const g = m.geometry, P = g.getAttribute('position'), I = g.index!, keep: number[] = [], v = new THREE.Vector3(); m.updateMatrixWorld(true); const c = [0, 0, 0];
  for (let i = 0; i < I.count; i += 3) { c.fill(0); for (let k = 0; k < 3; k++) { v.fromBufferAttribute(P, I.getX(i + k)).applyMatrix4(m.matrixWorld); c[0] += v.x / 3; c[1] += v.y / 3; c[2] += v.z / 3; } if (!out(c[0], c[1], c[2])) keep.push(I.getX(i), I.getX(i + 1), I.getX(i + 2)); }
  g.setIndex(P.count > 65535 ? new THREE.Uint32BufferAttribute(keep, 1) : new THREE.Uint16BufferAttribute(keep, 1));
}
export const make: MakePlace = async (kit) => {
  const root = new THREE.Group(), W = new Walls(kit.renderer, OUTDOORS[kit.scene]!), list = thingsIn('street', kit.scene), P = new Props(W, list), D = new Doors(), L = new Leaves(W), time = { value: 0 }; root.name = 'street'; LOOKS.at = (new URLSearchParams(location.search).get("looks") ?? "14,26,44").split(",").map(Number); /* people need their share of the triangles too */
  /* one house front made from photos of a real one (tools/game/inch_places/photofront); ?plain shows the street without it */ const photo = !new URLSearchParams(location.search).has('plain');
  const gate = yard.filter((t) => t.id === 'yard_gate').map((t) => ({ ...t, id: 'beyond_gate' })), leo = new Bakery(kit.renderer);
  const [town, beyond, wash] = await Promise.all([
    W.piece('inch_town').then((m) => cut(m, 'street_new', list.filter((t) => t.kind !== 'wall' /* walls are one draw; nobody has to find them by name */))), W.piece('inch_yard').then((m) => { /* the yard's own view of the street is not needed in the street */ without(m, (_x, _y, z) => z > -16.66); return cut(m, 'beyond', gate); }),
    washing(new THREE.TextureLoader(), [{ a: new THREE.Vector3(21.64, 2.28, 5.9), b: new THREE.Vector3(26.56, 2.28, 5.9), sag: 0.07, wear: [['sheet', 0xe6e1d6], ['shirt_a', 0xc9c6bb], ['towel', 0xd8cfba, 2], ['shirt_b', 0x8d9aa3, 1], ['trousers', 0x6f6a5f]] }], time),
    leo.load(new Solids()), P.basket('wash_basket'), P.basket('armband_basket'), P.ladder('ladder'),
    ...['ground', 'near', 'deep', 'home', 'far', 'far2', 'bram', 'church', 'walls'].map(async (n) => { const m = await W.piece(n, /^(near|deep|far|far2)$/.test(n) ? (m) => { if (photo) clearFront(m); L.first(m); } : undefined); if (OLD.test(n)) without(m, (x, y, z) => (n === 'walls' ? x < -8 || z < -15.4 && x < 70 : z < -16.8 && (x > 49 || z < -22) || x < -9.05)); root.add(m); }),
  ]);
  /* nobody goes up to his rooms: they are not drawn, their pictures never reach the graphics chip */ for (const n of ['shell_upper', 'thing_upper', 'glass_upper', 'door_room']) leo.root.getObjectByName(n)?.removeFromParent(); const flame = W.keep(fire(kit.now, 'inch/fire.webp')); leo.root.traverse((q) => { if (q.name === 'flame_ground') (q as THREE.Mesh).material = flame; });
  leo.hour(false); leo.root.updateMatrixWorld(true); /* its board on the pavement has English words on it */ leo.root.traverse((q) => { const m = q as THREE.Mesh; if (m.isMesh && m.geometry.index && !/leaf|glass|flame|dust/.test(m.name)) without(m, (x, y, z) => z > -6.62 && y < 1.6); });
  const o = wash.root; o.name = 'washing'; airOn(o); D.add(beyond.part.beyond_gate, 'beyond_gate', [{ x: 60.42, z: -16.9, turn: -Math.PI / 2, half: 'left', mid: 62.4 }, { x: 64.38, z: -16.9, turn: Math.PI / 2, half: 'right', mid: 62.4 }]); D.set('beyond_gate', 1);
  { /* no light through the joint of the shut town gate */ const j = new THREE.Mesh(W.keep(new THREE.PlaneGeometry(0.12, 3.9)), W.keep(new THREE.MeshBasicMaterial({ color: 0x0b0a09 }))); j.position.set(-9.13, 1.95, 0); j.rotation.y = Math.PI / 2; j.name = 'town_gate_dark'; root.add(j); }
  /* the foot of the passage wall stuck through the open gate; it lies wholly behind the leaf */ for (const n of ['beyond_gate', 'beyond_gate2']) town.part[n]?.removeFromParent();
  D.add(town.part.path_gate, 'path_gate', [{ x: 20.21, z: 6.95, turn: -1.5 }]); /* the slate behind his counter has English words on it: it is wiped clean */ const slate = new THREE.Mesh(W.keep(new THREE.BoxGeometry(0.5, 0.76, 0.006)), W.keep(new THREE.MeshBasicMaterial({ color: 0x23272a }))); slate.name = 'slate'; slate.position.set(14.285, 1.76, -10.556); root.add(town.root, beyond.root, o, leo.root, slate, P.done());
  const leaf = (n: string) => leo.root.getObjectByName(n)!, turn: Record<string, [THREE.Object3D, number]> = { bakery_door: [leaf('door_street'), 1.5] }, shut = Object.fromEntries(Object.entries(turn).map(([k, [q]]) => [k, q.quaternion.clone()])), up = new THREE.Vector3(0, 1, 0);
  /* by the names of the list */ leaf('door_street').name = 'bakery_door'; leaf('door_lane').name = 'bakery_back';
  { const u = ((root.getObjectByName('near') as THREE.Mesh).material as THREE.Material).userData.u as Record<string, THREE.IUniform>; L.done(await stock(W.ktx, (x) => W.keep(x)), u.tGoods.value, u.uSky as { value: THREE.Color }); root.add(L.root); }
  /* from far off nobody sees into the bakery: what stands in it is not drawn */ const inside = ['thing_ground', 'counter', 'brass', 'oven_door_r', 'oven_door_l', 'cellar_hatch', 'bakery_back', 'flame_ground'].map((n) => leo.root.getObjectByName(n)).filter((o) => !!o).concat(slate), look = () => { const far = Math.hypot(L.eye.x - 12.8, L.eye.z + 7) > 22; for (const o of inside) o.visible = !far; };
  if (!new URLSearchParams(location.search).has('before')) root.add(await plant(W, 'street', time), await W.pane(10.05, 14.05, 0.87, 2.77, -6.72, 1));
  if (photo) root.add(await photoFront(W));
  /* the church clock has hands */ const clock = W.baked.hands(); clock.set(9.4); root.add(clock.group);
  shade(root, whole, OUTDOORS[kit.scene]!, W);
  return { root, open: (id, k) => { const t = turn[id]; if (t) t[0].quaternion.copy(shut[id]).multiply(new THREE.Quaternion().setFromAxisAngle(up, t[1] * k * k * (3 - 2 * k))); else if (L.has(id)) L.set(id, k); else D.set(id, k); }, step: (dt) => { time.value += dt; L.step(); look(); }, free: () => W.free(root) };
};
