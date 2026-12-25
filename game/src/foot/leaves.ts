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
  /** from the side it comes to he stops with an arm's length left and takes the knob */ near(o: THREE.Object3D, speed: number) { const g = this.gap(this.who()); if (g < 1.4 + 0.16 * speed) this.cur = o; return g < 0.72 + 0.2 * speed && (this.k > 0.7 || g < 0.6 + 0.1 * speed); }
  /** each frame: his palm goes to the edge beside the knob and stays there while the leaf swings away */
  push(dt: number, hero: { pos: THREE.Vector3; yaw: number; tuck: number; reach(h: 0 | 1, to: THREE.Vector3, k: number, own?: boolean, palm?: THREE.Vector3): void }, free: boolean) {
    const o = this.cur; if (!o) return; this.at(o, o.quaternion); const dx = B.x - A.x, dz = B.z - A.z, L = Math.hypot(dx, dz) || 1, u = 0.8, X = A.x + dx * u, Z = A.z + dz * u, ex = hero.pos.x - X, ez = hero.pos.z - Z, side = Math.sign((-dz * ex + dx * ez) / L) || 1, far = Math.hypot(ex, ez), front = -(ex * Math.sin(hero.yaw) + ez * Math.cos(hero.yaw));
    const on = free && front > 0.12 && front > far * 0.62 && far < 1.05; if (this.k < 0.02 && on) this.h = hero.tuck > 0.2 ? 0 : -(ex * -Math.cos(hero.yaw) + ez * Math.sin(hero.yaw)) > -0.05 ? 1 : 0; const had = this.k > 0; this.k += Math.max(-dt * 4.5, Math.min(dt * 6, (on ? 1 : 0) - this.k)); if (!on && this.k <= 0) { this.cur = null; if (had) hero.reach(this.h, this.p, 0); return; }
    if (on) { this.n.set(dz / L * side, 0, -dx / L * side); this.p.set(X, hero.pos.y + 1.08, Z).addScaledVector(this.n, -0.075); } hero.reach(this.h, this.p, this.k * this.k * (3 - 2 * this.k), false, this.n);
  }
  /** where the camera stands, which way he looks, and whether he may open a door just now (not in a fight, not while he sits) */ cam: () => { x: number; z: number } = () => ({ x: 1e6, z: 0 }); yaw: () => number = () => 0; may: () => boolean = () => true;
  private doors = new Map<THREE.Object3D, { st: 'shut' | 'opening' | 'open' | 'closing'; t: number; pull: boolean }>();
  /** he holds a door that comes towards him: how fast he steps along z while it passes (walk.ts moves him), else null */ hold: { v: number; yaw: number } | null = null; private held: THREE.Object3D | null = null;
  /** A door goes one way only: whoever stands on its +z side pushes it, from the other side he takes the knob, steps back and draws it towards him. It falls shut behind him as soon as he and the camera are through and clear of it.
      `turn(0)` is the shut leaf. Gives how far it is open now, 0 to 1 */
  drive(o: THREE.Object3D, dt: number, k: number, turn: (k: number) => THREE.Quaternion, sound?: (shut: boolean) => void): number {
    let D = this.doors.get(o); if (!D) this.doors.set(o, D = { st: k > 0 ? 'open' : 'shut', t: 0, pull: false }); D.t += dt; this.at(o, turn(0)); const p = this.who(), c = this.cam(), ax = A.x, az = A.z, dx = B.x - A.x, dz = B.z - A.z, L = Math.hypot(dx, dz) || 1, level = Math.abs(p.y + 1 - A.y) < 2.2;
    const u = ((p.x - ax) * dx + (p.z - az) * dz) / (L * L), d = p.z - az, v = this.speed(), to = -Math.cos(this.yaw()) * Math.sign(d), wants = level && this.may() && v > 0.25 && to > 0.55 && u > -0.25 && u < 1.25;
    const inside = (q: { x: number; z: number }, on: number, more: number) => q.z - az > on || Math.hypot(q.x - ax, q.z - az) > L + more, clear = !level || inside(p, 0.5, 0.42), through = Math.hypot(c.x - ax, c.z - az) > 7 || Math.sign(c.z - az) === Math.sign(d) && inside(c, 0.22, 0.25);
    const go = (st: typeof D.st) => { D.st = st; D.t = 0; };
    if (D.st === 'shut' || D.st === 'closing') { if (wants && Math.abs(d) < (D.st === 'closing' ? 1.9 : 1.5) && (D.st === 'closing' || (d < 0 ? this.near(o, v) : this.ready(o, v)))) { go('opening'); D.pull = d < 0; if (k === 0) sound?.(false); } else if (D.st === 'closing' && !clear) go('open'); }
    if (D.st === 'open' && clear && through && !(wants && Math.abs(d) < 1.9)) { if (D.t > 0.1) go('closing'); } else if (D.st === 'open') D.t = 0;
    let q = k; if (D.st === 'opening') {
      const pull = D.pull && d < 0 && level && Math.abs(d) < 1.6 && u > -0.4 && u < 1.4; q = Math.min(1, k + dt * (pull ? 1.35 : 1.8)); this.at(o, turn(q)); const g = this.gap(p);
      if (pull && k < 0.86 && this.may()) { if (this.held !== o) { this.held = o; this.hold = { v: v * Math.cos(this.yaw()), yaw: 0 }; } const H = this.hold!, want = -Math.min(1.25, Math.max(0, 0.56 - g) * 7); H.v += Math.max(-dt * 12, Math.min(dt * 12, want - H.v)); H.yaw = 0; } else if (this.held === o) this.held = this.hold = null;
      if (g < 0.33) q = k; if (q >= 1) go('open'); else if (D.t > 2.5 && Math.abs(d) > 1.9) go('closing');
    } else if (this.held === o) this.held = this.hold = null;
    if (D.st === 'closing') { q = Math.max(0, k - dt * 1.5); if (q === 0) { go('shut'); sound?.(true); } }
    return q;
  }
  /** which way round its hinge swings the free edge to the side where nobody pushes */ side(o: THREE.Object3D, turn: (side: number) => THREE.Quaternion) { this.at(o, turn(1)); const a = B.z; this.at(o, turn(-1)); return a <= B.z ? 1 : -1; }
  /** may the leaf turn like this now? */ free(o: THREE.Object3D, turn: THREE.Quaternion) { this.at(o, turn); return this.gap(this.who()) > 0.33; }
  /** +1 or -1: the way that opens away from him */ away(o: THREE.Object3D, turn: (side: number) => THREE.Quaternion) { this.at(o, turn(1)); const a = this.gap(this.who()); this.at(o, turn(-1)); return a >= this.gap(this.who()) ? 1 : -1; }
  /** after it has turned: what stands in the way now */ moved(o: THREE.Object3D, open: boolean) { const k = this.at(o, Q.copy(o.quaternion)), b = k.box; this.solids.remove(b); b.x = (A.x + B.x) / 2; b.z = (A.z + B.z) / 2; b.hx = Math.max(0.05, Math.hypot(B.x - A.x, B.z - A.z) / 2 - 0.02); b.turn = Math.atan2(-(B.z - A.z), B.x - A.x); b.y0 = A.y - 0.5; b.y1 = A.y + 2.2; b.off = !open; this.solids.add(b); }
}
