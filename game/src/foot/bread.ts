import * as THREE from 'three';
import type { Hero } from './hero';
import type { Bram } from './bram';
/* The loaf after it is yours, handled as people handle bread: taken from the baker with both hands, then under the right arm against
   the ribs, flat faces to the sides, wrapped in paper; laid on the bed beside you at night. It is always held by something or lies on
   something, never in the air. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), soft = (k: number) => { k = Math.max(0, Math.min(1, k)); return k * k * (3 - 2 * k); };
/** wrapping paper that has been pressed into shape by hand: many small flat faces with sharp edges between them */
function crumple(bump: boolean) {
  const N = 256, c = document.createElement('canvas'); c.width = c.height = N; const x = c.getContext('2d')!, d = x.createImageData(N, N); let sd = 77; const R = () => (sd = sd * 16807 % 2147483647) / 2147483647, P = Array.from({ length: 90 }, () => [R() * N, R() * N, (R() - 0.5) * 2, (R() - 0.5) * 2, R()]);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { let a = 1e9, b = 1e9, q = P[0]; for (const p of P) { const u = Math.abs(p[0] - i), w = Math.abs(p[1] - j), e = Math.min(u, N - u) ** 2 + Math.min(w, N - w) ** 2; if (e < a) { b = a; a = e; q = p; } else if (e < b) b = e; } const edge = Math.min(1, (Math.sqrt(b) - Math.sqrt(a)) / 5), fibre = ((i * 7919 + j * 104729) % 97) / 97, v = bump ? 128 + q[2] * (i - q[0]) * 3 + q[3] * (j - q[1]) * 3 + 26 * edge : 176 + 34 * q[4] + 30 * edge + 14 * fibre, o = (j * N + i) * 4; d.data[o] = d.data[o + 1] = d.data[o + 2] = Math.max(0, Math.min(255, v)); d.data[o + 3] = 255; }
  x.putImageData(d, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(2, 1); if (!bump) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
/** brown paper round the lower part of the loaf, its edge torn and crumpled */
export function paper() {
  const g = new THREE.SphereGeometry(1, 72, 40, 0, Math.PI * 2, Math.PI * 0.33, Math.PI * 0.67), p = g.getAttribute('position'), c = new Float32Array(p.count * 3), v = V(), k = new THREE.Color();
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const a = Math.atan2(v.z, v.x), rim = soft((v.y - 0.1) / 0.45), fold = Math.sin(a * 9 + 2 * Math.sin(a * 3 + v.y * 4)) * 0.5 + 0.5 * Math.sin(a * 17 + v.y * 9 + 1.7), crease = Math.abs(Math.sin(a * 5 + v.y * 6 + 2 * Math.sin(v.y * 5 + a * 2))), out = 1.045 + 0.02 * fold * (0.35 + rim) + 0.075 * rim * (0.6 + 0.4 * Math.sin(a * 6 + 1)); p.setXYZ(i, v.x * 0.127 * out, (v.y > 0 ? v.y * (0.098 + 0.02 * rim * Math.sin(a * 7)) : v.y * 0.036) + 0.034, v.z * 0.12 * out); k.setRGB(0.21, 0.152, 0.1).multiplyScalar(0.86 + 0.16 * crease + 0.08 * fold); k.toArray(c, i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeVertexNormals(); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.96, side: THREE.DoubleSide, map: crumple(false), bumpMap: crumple(true), bumpScale: 2.2 })); m.castShadow = true; m.name = 'paper'; return m;
}
export class Bread {
  /** seconds since he began to hand it over; < 0 = nobody is handing anything over */ t = -1; private from = V(); private mid = V(); private done: (() => void) | null = null; private got = false; private onGot: (() => void) | null = null;
  constructor(private hero: Hero, private bram: Bram, private scene: THREE.Object3D) { }
  get busy() { return this.t >= 0; }
  /** seconds he has been walking up to the counter */ private near = 0;
  take(got: () => void) { this.t = this.near = 0; this.got = false; this.onGot = got; return new Promise<void>((r) => { this.done = r; }); }
  /** where he has to stand for it, while he is still on his way there */
  way(): [number, number] | null { if (this.t !== 0 || this.near > 1.6) return null; const [x, z] = this.bram.stand, dx = x - this.hero.pos.x, dz = z - this.hero.pos.z; return Math.hypot(dx, dz) < 0.1 ? null : [dx, dz]; }
  private at(out: THREE.Vector3) { const b = this.hero.bones.hand_r_attach; b.updateWorldMatrix(true, false); return out.setFromMatrixPosition(b.matrixWorld); }
  /** under his arm: round side forward, flat faces to the ribs and outward */
  private tucked(m: THREE.Object3D, p: THREE.Vector3, k: number) { const q = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), this.hero.yaw), r = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.15, 0, Math.PI / 2 - 0.16)); m.quaternion.copy(q.multiply(new THREE.Quaternion().slerp(r, k))); m.position.copy(p).add(V(0, -0.055 * k, 0).applyQuaternion(m.quaternion)); }
  /** after everybody is posed. `bed` = the place on the quilt while you sleep; `seen` = he is in the picture */
  update(dt: number, mine: boolean, bed: THREE.Vector3 | null, seen: boolean) {
    const h = this.hero, m = this.bram.mine;
    if (this.t >= 0) {
      if (this.way()) { this.near += dt; return; } if (this.t === 0) this.bram.give(); this.t += dt; const t0 = 1.35, u = this.t - t0;
      if (!this.got) { /* both hands go out to it, one on each side, while the baker still holds it */ const k = soft((this.t - 0.75) / 0.6), p = m.getWorldPosition(V()).add(V(0, 0.03, 0)), rx = -Math.cos(h.yaw), rz = Math.sin(h.yaw), fx = Math.sin(h.yaw), fz = Math.cos(h.yaw); h.reach(1, p.clone().add(V(rx * 0.12 - fx * 0.09, 0, rz * 0.12 - fz * 0.09)), k); h.reach(0, p.clone().add(V(-rx * 0.12 - fx * 0.09, 0, -rz * 0.12 - fz * 0.09)), k); if (u >= 0.12) { this.got = true; this.t = t0; m.getWorldPosition(this.from); this.scene.attach(m); this.onGot?.(); } }
      else { const c = V(0.02, 1.1, 0.33).applyAxisAngle(V(0, 1, 0), h.yaw).add(h.pos), a = soft(u / 0.55), b = soft((u - 0.6) / 0.6), rx = -Math.cos(h.yaw), rz = Math.sin(h.yaw), fx = Math.sin(h.yaw), fz = Math.cos(h.yaw); h.tuck = b; this.mid.lerpVectors(this.from, c, a); const p = this.mid.clone().add(V(0, 0.03, 0)), k = 1 - b; h.reach(1, p.clone().add(V(rx * 0.12 - fx * 0.09, 0, rz * 0.12 - fz * 0.09)), k); h.reach(0, p.clone().add(V(-rx * 0.12 - fx * 0.09, 0, -rz * 0.12 - fz * 0.09)), 1 - soft((u - 0.95) / 0.45)); this.tucked(m, this.mid.lerp(this.at(V()), b), b); m.visible = seen; if (u > 1.45) { this.t = -1; h.reach(0, h.pos, 0); h.reach(1, h.pos, 0); this.done?.(); } }
      return;
    }
    h.tuck = mine && !bed ? 1 : 0; if (!mine) return; if (m.parent !== this.scene) this.scene.attach(m);
    if (bed) { m.position.copy(bed); m.quaternion.setFromAxisAngle(V(0, 1, 0), 0.7); m.visible = true; } else { m.visible = seen; this.tucked(m, this.at(V()), 1); }
  }
}
