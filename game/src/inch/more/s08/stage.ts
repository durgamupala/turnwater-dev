import * as THREE from 'three';
import type { Solid } from '../../../foot/solids';
import type { Game } from '../../game';
import { greyPerson, type Grey } from '../../grey';
import type { PlaceId, Who } from '../../map';
import { alive } from '../../moves/things';
import type { Thing } from '../../things/list';
/* What scenes 8 to 14 build their own places from until the finished ones come: boxes of the right size, each with its hard edge and its line in the list, and people who walk. */
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a)), clamp = THREE.MathUtils.clamp;
export const TONE = { stone: 0x8d8a83, plaster: 0xb5ac9a, brick: 0x8f6f5e, wood: 0x7d6247, dark: 0x3d3936, iron: 0x54595c, roof: 0x5d5149, road: 0x7c7973, mud: 0x6b5f4d, grass: 0x66704c, cloth: 0xb9b09c, burnt: 0x2b2826, straw: 0xb79f69, warm: 0xffd9a0 } as const;
export interface More { /** nobody bumps into it */ soft?: boolean; /** camera and flying things pass */ thin?: boolean; kind?: Thing['kind']; turn?: number; round?: boolean; /** drawn by somebody else */ hidden?: boolean; step?: false }
interface Man { stuck?: { t: number; side: number; go: number }; p: Grey; r: number; b: { x: number; z: number; r: number } }
export class Stage {
  root = new THREE.Group(); list: Thing[] = []; edge = new Map<string, Solid>(); private mats = new Map<string, THREE.MeshStandardMaterial>(); private geos = new Set<THREE.BufferGeometry>(); private men = new Map<Who, Man>(); private bodies: Man['b'][] = [];
  constructor(readonly g: Game, name: string) { this.root.name = name; g.world.add(this.root); g.places.set(name as PlaceId, { root: this.root, free: () => this.free() }); }
  mat(c: number, more: THREE.MeshStandardMaterialParameters = {}) { const k = c + JSON.stringify(more); return this.mats.get(k) ?? this.mats.set(k, new THREE.MeshStandardMaterial({ color: c, roughness: 0.92, ...more })).get(k)!; }
  mesh(g: THREE.BufferGeometry, c: number | THREE.Material, to: THREE.Object3D = this.root) { this.geos.add(g); const m = new THREE.Mesh(g, typeof c === 'number' ? this.mat(c) : c); m.castShadow = m.receiveShadow = true; to.add(m); return m; }
  /** the flat ground here */ ground(x0: number, x1: number, z0: number, z1: number, c: number = TONE.road, y = 0) { const m = this.mesh(new THREE.PlaneGeometry(x1 - x0, z1 - z0).rotateX(-Math.PI / 2), c); m.name = 'ground'; m.castShadow = false; m.position.set((x0 + x1) / 2, y - 0.004, (z0 + z1) / 2); return m; }
  /** a box with its hard edge: middle of its foot, width, height, depth */
  box(id: string, x: number, z: number, y: number, size: [number, number, number], c: number, o: More = {}) {
    const m = this.mesh(o.round ? new THREE.CylinderGeometry(size[0] / 2, size[0] / 2, size[1], 18) : new THREE.BoxGeometry(...size), c); m.name = id; m.position.set(x, y + size[1] / 2, z); m.rotation.y = o.turn ?? 0; if (o.hidden) m.visible = false; this.hard(id, x, z, y, size, o); return m;
  }
  wall(id: string, x0: number, x1: number, z0: number, z1: number, y0: number, y1: number, c: number, o: More = {}) { return this.box(id, (x0 + x1) / 2, (z0 + z1) / 2, y0, [x1 - x0, y1 - y0, z1 - z0], c, { kind: 'wall', ...o }); }
  /** only the edge, for what is drawn otherwise */
  hard(id: string, x: number, z: number, y: number, size: [number, number, number], o: More = {}) { this.list.push({ id, x, z, y, size, kind: o.kind ?? 'heavy', turn: o.turn, soft: o.soft, thin: o.thin, round: o.round, step: o.step }); if (!o.soft) this.edge.set(id, this.g.solids.add({ id, x, z, turn: o.turn ?? 0, hx: size[0] / 2, hz: size[2] / 2, y0: y, y1: y + size[1], thin: o.thin, round: o.round ? size[0] / 2 : undefined, small: o.kind === 'loose' })); }
  /** something thin on a wall, drawn already: only its line in the list */ flat(o: THREE.Object3D) { o.updateWorldMatrix(true, true); const b = new THREE.Box3().setFromObject(o), S = b.getSize(V()), c = b.getCenter(V()); this.list.push({ id: o.name, x: c.x, z: c.z, y: b.min.y, size: [S.x, S.y, S.z], kind: 'heavy', soft: true }); }
  /** its edge goes, and comes again where it lies now */ lift(id: string) { const s = this.edge.get(id); if (s) { this.g.solids.remove(s); this.edge.delete(id); } this.list = this.list.filter((t) => t.id !== id); }
  /** a house front with door, windows and roof; the front looks to +x (side 1) or -x (side -1) */
  house(id: string, x: number, z0: number, z1: number, side: 1 | -1, h: number, c: number, deep = 8) {
    const x0 = side > 0 ? x - deep : x, x1 = side > 0 ? x : x + deep; this.wall(id, x0, x1, z0, z1, 0, h, c); const L = z1 - z0, n = Math.max(1, Math.round(L / 2.8)); const W = deep / 2 + 0.3, E = L / 2, roof = this.mesh(new THREE.ExtrudeGeometry(new THREE.Shape([new THREE.Vector2(-W, 0), new THREE.Vector2(W, 0), new THREE.Vector2(0, 2.8)]), { depth: L, bevelEnabled: false }).translate(0, 0, -E), TONE.roof); roof.name = id + '_roof'; roof.position.set((x0 + x1) / 2, h, (z0 + z1) / 2);
    for (let i = 0; i < n; i++) for (let f = 0; f < Math.floor(h / 2.9); f++) { const z = z0 + (i + 0.5) * L / n, door = f === 0 && i === 0, w = this.mesh(new THREE.BoxGeometry(0.06, door ? 2.1 : 1.35, door ? 1.05 : 0.95), door ? TONE.wood : 0x39424a); w.position.set(x + side * 0.031, door ? 1.05 : f * 2.9 + 1.75, z); w.name = `${id}_front${f}_${i}`; this.list.push({ id: w.name, x: w.position.x, z, y: w.position.y - (door ? 1.05 : 0.675), size: [0.06, door ? 2.1 : 1.35, door ? 1.05 : 0.95], kind: 'heavy', soft: true }); const s = this.mesh(new THREE.BoxGeometry(0.09, 0.09, door ? 1.25 : 1.15), TONE.stone); s.position.set(x + side * 0.045, door ? 2.15 : f * 2.9 + 1.02, z); }
  }
  /** a two-wheeled cart, drawn round its middle */
  cart(c: number = TONE.wood) { const o = new THREE.Group(), b = (w: number, h: number, d: number, x: number, y: number, z: number, k = c) => { const m = this.mesh(new THREE.BoxGeometry(w, h, d), k, o); m.position.set(x, y, z); return m; }; b(1.3, 0.08, 2.1, 0, 0.0, 0); for (const s of [-1, 1]) { b(0.06, 0.42, 2.1, s * 0.62, 0.22, 0); const w = this.mesh(new THREE.TorusGeometry(0.46, 0.05, 6, 20).rotateY(Math.PI / 2), TONE.dark, o); w.position.set(s * 0.74, -0.08, 0.1); b(0.05, 0.05, 0.9, s * 0.74, -0.08, 0.1, TONE.dark); b(0.06, 0.07, 1.2, s * 0.5, 0, 1.6); } b(1.3, 0.4, 0.05, 0, 0.22, -1.03); return o; }
  /** somebody; grey unless the page has a figure for him already */
  person(who: Who, x: number, z: number, yaw: number, y = 0, o: { r?: number; coat?: number; tall?: number } = {}): Grey {
    const was = this.g.people.get(who); if (was) { this.put(who, x, z, yaw, y); return was; }
    const p = greyPerson(who, { x, z, yaw }, y) as Grey, b = { get x() { return p.pos.x; }, get z() { return p.pos.z; }, r: o.r ?? 0.24 }; if (o.coat !== undefined) p.root.traverse((q) => { const m = (q as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (m?.color.getHex() === 0x7d7a74) m.color.setHex(o.coat!); }); if (o.tall) { p.root.scale.setScalar(o.tall / p.height); p.height = o.tall; }
    this.g.people.set(who, p); this.g.world.add(p.root); this.g.solids.bodies.push(b); this.bodies.push(b); this.men.set(who, { p, r: b.r, b }); return p;
  }
  /** set down there at once */
  put(who: Who, x: number, z: number, yaw: number, y = this.g.solids.floor(x, z, 0.4)) { const p = this.g.people.get(who)!, h = alive(p); if (h) { h.floor = y; h.place(x, z, yaw); h.pos.y = y; for (let i = 0; i < 12; i++) h.step(1 / 30); } else { p.pos.set(x, y, z); p.yaw = yaw; p.step(0); } }
  /** walks there; true when he is there */
  walk(who: Who, x: number, z: number, v: number, dt: number, near = 0.15) {
    const M = this.men.get(who); if (!M) return this.g.go(who, x, z, v, dt, near); const p = M.p, d = Math.hypot(x - p.pos.x, z - p.pos.z); if (d < near) return true; M.b.r = -9; const s = Math.min(d, v * dt); let ux = (x - p.pos.x) / d, uz = (z - p.pos.z) / d; /* somebody or something stands in his way: he goes round it, first on one side, then on the other */ const k = (M.stuck ??= { t: 0, side: 1, go: 0 }); if (k.go > 0) { k.go -= dt; [ux, uz] = [ux * 0.25 + uz * k.side, uz * 0.25 - ux * k.side]; const l = Math.hypot(ux, uz); ux /= l; uz /= l; } const x0 = p.pos.x, z0 = p.pos.z; this.g.solids.move(p.pos, 0.27, ux * s, uz * s); if (Math.hypot(p.pos.x - x0, p.pos.z - z0) < s * 0.4) { k.t += dt; if (k.t > 0.4) { k.t = 0; k.side = -k.side; k.go = 0.9; } } else k.t = Math.max(0, k.t - dt); M.b.r = M.r; p.pos.y += (this.g.solids.floor(p.pos.x, p.pos.z, p.pos.y) - p.pos.y) * Math.min(1, dt * 14); this.turn(who, Math.atan2(x - p.pos.x, z - p.pos.z), dt); return false;
  }
  turn(who: Who, yaw: number, dt: number, v = 5) { const p = this.g.people.get(who)!, e = wrap(yaw - p.yaw); p.yaw += clamp(e, -v * dt, v * dt); return Math.abs(e) < 0.04; }
  face(who: Who, at: { x: number; z: number }, dt: number) { const p = this.g.people.get(who)!; return this.turn(who, Math.atan2(at.x - p.pos.x, at.z - p.pos.z), dt); }
  free() { for (const s of this.edge.values()) this.g.solids.remove(s); this.edge.clear(); for (const b of this.bodies) { const i = this.g.solids.bodies.indexOf(b); if (i >= 0) this.g.solids.bodies.splice(i, 1); } this.bodies = []; this.root.removeFromParent(); for (const q of this.geos) q.dispose(); for (const m of this.mats.values()) m.dispose(); this.geos.clear(); this.mats.clear(); }
}
/** where you stand, turned and with the eyes set */
export function you(g: Game, x: number, z: number, yaw: number, y = g.solids.floor(x, z, 0.4)) { const p = g.you, h = alive(p); if (h) { h.floor = y; h.place(x, z, yaw); h.pos.y = y; for (let i = 0; i < 12; i++) h.step(1 / 30); } else p.pos.set(x, y, z); p.yaw = yaw; g.eye.yaw = yaw; g.eye.pitch = -0.06; g.eye.snap(); }
