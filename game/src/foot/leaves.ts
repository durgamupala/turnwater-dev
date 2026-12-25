import * as THREE from 'three';
import type { Solid, Solids } from './solids';
/* Door leaves are things too: they open away from whoever comes, stop before they would go through him, and he goes round an open one. */
const A = new THREE.Vector3(), B = new THREE.Vector3(), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3();
interface Kept { end: THREE.Vector3; box: Solid }
export class Leaves {
  /** where he stands */ who: () => { x: number; y: number; z: number } = () => ({ x: 1e6, y: 0, z: 0 }); speed: () => number = () => 0; private all = new Map<THREE.Object3D, Kept>();
  constructor(private solids: Solids) { }
  /** hinge and far edge, in the world, as if it were turned like this */
  private at(o: THREE.Object3D, turn: THREE.Quaternion) { let k = this.all.get(o); if (!k) { const b = new THREE.Box3(), v = new THREE.Vector3(), end = new THREE.Vector3(); o.updateMatrixWorld(true); const inv = o.matrixWorld.clone().invert(); o.traverse((c) => { const m = c as THREE.Mesh; if (!m.isMesh) return; const p = m.geometry.getAttribute('position'), w = inv.clone().multiply(m.matrixWorld); for (let i = 0; i < p.count; i++) b.expandByPoint(v.fromBufferAttribute(p, i).applyMatrix4(w)); }); /* the far edge lies along the longer level side */ const x = Math.abs(b.max.x) > Math.abs(b.min.x) ? b.max.x : b.min.x, y = b.getCenter(v).y, z = Math.abs(b.max.z) > Math.abs(b.min.z) ? b.max.z : b.min.z; if (Math.abs(x) > Math.abs(z)) end.set(x, y, 0); else end.set(0, y, z); this.all.set(o, k = { end, box: { x: 0, z: 0, turn: 0, hx: 0.1, hz: 0.03, y0: 0, y1: 0, thin: true, off: true } }); this.solids.add(k.box); }
    o.parent!.updateWorldMatrix(true, false); M.compose(o.position, turn, S.copy(o.scale)).premultiply(o.parent!.matrixWorld); A.setFromMatrixPosition(M); B.copy(k.end).applyMatrix4(M); return k; }
  private gap(p: { x: number; z: number }) { const dx = B.x - A.x, dz = B.z - A.z, u = Math.max(0, Math.min(1, ((p.x - A.x) * dx + (p.z - A.z) * dz) / (dx * dx + dz * dz))); return Math.hypot(A.x + dx * u - p.x, A.z + dz * u - p.z); }
  /** the leaf he has his hand on, and how far the hand has come */ private cur: THREE.Object3D | null = null; private k = 0; private h: 0 | 1 = 1; private p = new THREE.Vector3(); private n = new THREE.Vector3();
  /** he opens a shut door himself: it moves once his palm is on it */ ready(o: THREE.Object3D, speed: number) { this.at(o, o.quaternion); const g = this.gap(this.who()); if (g < 1.25 + 0.12 * speed) { this.cur = o; } return g < 0.72 + 0.14 * speed && (this.k > 0.7 || g < 0.5 + 0.1 * speed); }
  /** each frame: his palm goes to the edge beside the knob and stays there while the leaf swings away */
  push(dt: number, hero: { pos: THREE.Vector3; yaw: number; tuck: number; reach(h: 0 | 1, to: THREE.Vector3, k: number, own?: boolean, palm?: THREE.Vector3): void }, free: boolean) {
    const o = this.cur; if (!o) return; this.at(o, o.quaternion); const dx = B.x - A.x, dz = B.z - A.z, L = Math.hypot(dx, dz) || 1, u = 0.8, X = A.x + dx * u, Z = A.z + dz * u, ex = hero.pos.x - X, ez = hero.pos.z - Z, side = Math.sign((-dz * ex + dx * ez) / L) || 1, far = Math.hypot(ex, ez), front = -(ex * Math.sin(hero.yaw) + ez * Math.cos(hero.yaw));
    const on = free && front > 0.12 && front > far * 0.62 && far < 1.05; if (this.k < 0.02 && on) this.h = hero.tuck > 0.2 ? 0 : -(ex * -Math.cos(hero.yaw) + ez * Math.sin(hero.yaw)) > -0.05 ? 1 : 0; const had = this.k > 0; this.k += Math.max(-dt * 4.5, Math.min(dt * 6, (on ? 1 : 0) - this.k)); if (!on && this.k <= 0) { this.cur = null; if (had) hero.reach(this.h, this.p, 0); return; }
    if (on) { this.n.set(dz / L * side, 0, -dx / L * side); this.p.set(X, hero.pos.y + 1.08, Z).addScaledVector(this.n, -0.075); } hero.reach(this.h, this.p, this.k * this.k * (3 - 2 * this.k), false, this.n);
  }
  /** can the player see this place? */ seen: (p: { x: number; y: number; z: number }) => boolean = () => true;
  /** A door opens one way only, away from the side it is pushed from. So it stays open behind him, and it is only shut, or found open by whoever comes from the other side, while nobody looks. `push`: he is on the side it is pushed from. Gives what it does unseen: 0 shut, 1 open, null as it is */
  unseen(o: THREE.Object3D, push: boolean, k: number): number | null { this.at(o, o.quaternion); const w = this.who(), d = Math.hypot(w.x - A.x, w.z - A.z), p = { x: A.x, y: A.y, z: A.z }; if (push ? k === 0 : k === 1) return null; return d > 3 && !this.seen(p) || d > 45 ? (push ? 0 : 1) : null; }
  /** may the leaf turn like this now? */ free(o: THREE.Object3D, turn: THREE.Quaternion) { this.at(o, turn); return this.gap(this.who()) > 0.33; }
  /** +1 or -1: the way that opens away from him */ away(o: THREE.Object3D, turn: (side: number) => THREE.Quaternion) { this.at(o, turn(1)); const a = this.gap(this.who()); this.at(o, turn(-1)); return a >= this.gap(this.who()) ? 1 : -1; }
  /** after it has turned: what stands in the way now */ moved(o: THREE.Object3D, open: boolean) { const k = this.at(o, Q.copy(o.quaternion)), b = k.box; this.solids.remove(b); b.x = (A.x + B.x) / 2; b.z = (A.z + B.z) / 2; b.hx = Math.max(0.05, Math.hypot(B.x - A.x, B.z - A.z) / 2 - 0.02); b.turn = Math.atan2(-(B.z - A.z), B.x - A.x); b.y0 = A.y - 0.5; b.y1 = A.y + 2.2; b.off = !open; this.solids.add(b); }
}
