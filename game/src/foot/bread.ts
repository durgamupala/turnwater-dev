import * as THREE from 'three';
import { made } from '../next/hearth';
import { seeded } from '../next/cine';
import type { Hero } from './hero';
import { Bram } from './bram';
/* The loaf after it is yours, handled as people handle bread: taken from the baker with both hands, then in the crook of the right
   arm: on forearm and open hand, leaning on the chest, wrapped in paper; laid on the bed beside you at night. It is always held by something or lies on
   something, never in the air. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), soft = (k: number) => { k = Math.max(0, Math.min(1, k)); return k * k * (3 - 2 * k); };
/** a square of brown paper the loaf stands in: flat under it, pushed up round it, its four corners standing higher; crumpled, so it is made of small flat faces with sharp creases between them */
export function paper() {
  const A = 130, B = 24, R0 = 0.092, HALF = 0.172, R = seeded(23), pt: THREE.Vector3[] = [], c: number[] = [], P: number[] = [], C: number[] = [], k = new THREE.Color(), D = (a: number, b: number) => a + (b - a) * R();
  const pleat = Array.from({ length: 26 }, () => [D(0, 6.283), D(0.04, 0.12), D(0.003, 0.010) * (R() < 0.4 ? -0.5 : 1)]);
  for (let j = 0; j <= B; j++) for (let i = 0; i < A; i++) {
    const a = (i + (j && j < B ? D(-0.42, 0.42) : 0)) / A * 6.2832, edge = Math.min(HALF / Math.max(Math.abs(Math.cos(a - 0.1)), Math.abs(Math.sin(a - 0.1))), 0.210) + 0.006 * Math.sin(a * 13) * Math.sin(a * 5 + 1), s = (j + (j && j < B ? D(-0.3, 0.3) : 0)) / B * edge, /* so far along the paper from the middle */
      up = Math.max(0, s - R0), bend = Math.min(1, up / 0.035), h = up < 0.035 ? 0.0011 + 0.017 * bend * bend : 0.018 + (up - 0.035) * 0.97, free = Math.max(0, h - 0.052); let out = up <= 0 ? s : R0 + 0.034 * Math.sin(bend * 1.5708) + 0.006 * Math.min(1, h / 0.05) + free * 0.13, w = 0;
    for (const [at, wide, deep] of pleat) { let d = Math.abs(a - at) % 6.2832; d = Math.min(d, 6.2832 - d); w += Math.max(0, 1 - d / wide) * deep; } const dent = 0.0035 * Math.sin(a * 11 + s * 70 + 2 * Math.sin(a * 4)) * Math.sin(s * 95 + a * 3); if (up > 0) out += (w + dent) * Math.min(1, up / 0.05) + D(-0.0009, 0.0013) * Math.min(1, up / 0.02);
    pt.push(V(Math.cos(a) * out, h + (up > 0.01 ? D(-0.0008, 0.0008) : 0), Math.sin(a) * out * 0.955)); c.push(D(0.93, 1.06) * (1 - 0.18 * Math.max(0, 1 - w / 0.006) * bend * 0.6) * (j === B ? 1.12 : 1) * (0.50 + 0.62 * Math.min(1, h / 0.055)));
  }
  const tri = (a: number, b: number, d: number) => { for (const q of [a, b, d]) { P.push(pt[q].x, pt[q].y, pt[q].z); k.setRGB(0.30, 0.232, 0.160).multiplyScalar(c[q]).toArray(C, C.length); } };
  for (let j = 0; j < B; j++) for (let i = 0; i < A; i++) { const a = j * A + i, b = j * A + (i + 1) % A, d = a + A, e = b + A; if (R() < 0.5) { tri(a, d, b); tri(b, d, e); } else { tri(a, d, e); tri(a, e, b); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.computeVertexNormals(); /* a little of its own face, more of its neighbours': creases stay sharp, faces are not cut like a stone */
  { const N = g.getAttribute('normal') as THREE.BufferAttribute, sum = new Map<string, THREE.Vector3>(), key = (i: number) => `${P[i * 3].toFixed(5)},${P[i * 3 + 1].toFixed(5)},${P[i * 3 + 2].toFixed(5)}`, v = V(); for (let i = 0; i < N.count; i++) { const q = key(i); if (!sum.has(q)) sum.set(q, V()); sum.get(q)!.add(v.fromBufferAttribute(N, i)); } for (const q of sum.values()) q.normalize(); for (let i = 0; i < N.count; i++) { v.fromBufferAttribute(N, i).lerp(sum.get(key(i))!, 0.72).normalize(); N.setXYZ(i, v.x, v.y, v.z); } }
  const m = new THREE.Mesh(g, made({ vertexColors: true, roughness: 0.94, side: THREE.DoubleSide }, 'kraft2', `float a = n3(p * 60.0), b = n3(p * vec3(700.0, 90.0, 700.0)); diffuseColor.rgb *= 0.88 + 0.14 * a + 0.12 * b; roughnessFactor = 0.93;`, 'n3(p * 260.0) * 0.0004', 1)); m.castShadow = true; m.name = 'paper'; return m;
}
export class Bread {
  /** seconds since he began to hand it over; < 0 = nobody is handing anything over */ t = -1; private from = V(); private mid = V(); private done: (() => void) | null = null; private got = false; private onGot: (() => void) | null = null;
  constructor(private hero: Hero, private bram: Bram, private scene: THREE.Object3D) { }
  get busy() { return this.t >= 0; }
  /** seconds he has been walking up to the counter */ private near = 0;
  take(got: () => void) { this.t = this.near = 0; this.got = false; this.onGot = got; return new Promise<void>((r) => { this.done = r; }); }
  /** where he has to stand for it, while he is still on his way there */
  way(): [number, number] | null { if (this.t !== 0 || this.near > 1.6) return null; const [x, z] = this.bram.stand, dx = x - this.hero.pos.x, dz = z - this.hero.pos.z; return Math.hypot(dx, dz) < 0.1 ? null : [dx, dz]; }
private at(out: THREE.Vector3) { return out.copy(this.hero.bread.p); }
  /** in the crook of his arm: the flat side on forearm and palm, its rim against his chest */
  private tucked(m: THREE.Object3D, p: THREE.Vector3, k: number) { m.quaternion.setFromAxisAngle(V(0, 1, 0), this.hero.yaw).slerp(this.hero.bread.q, k); m.position.copy(p); }
  /** after everybody is posed. `bed` = the place on the quilt while you sleep; `seen` = he is in the picture */
  update(dt: number, mine: boolean, bed: THREE.Vector3 | null, seen: boolean) {
    const h = this.hero, m = this.bram.mine;
    if (this.t >= 0) {
      if (this.way()) { this.near += dt; return; } if (this.t === 0) { /* he comes to his counter first, and puts the cloth down */ if (!this.bram.ready(dt)) return; this.bram.give(); } this.t += dt; const t0 = Bram.RELEASE - 0.12, u = this.t - t0;
      if (!this.got) { /* both hands go out to it, one on each side, while the baker still holds it */ const k = soft((this.t - t0 + 0.65) / 0.65), p = m.getWorldPosition(V()).add(V(0, 0.03, 0)), rx = -Math.cos(h.yaw), rz = Math.sin(h.yaw), fx = Math.sin(h.yaw), fz = Math.cos(h.yaw); h.reach(1, p.clone().add(V(rx * 0.12 - fx * 0.09, 0, rz * 0.12 - fz * 0.09)), k); h.reach(0, p.clone().add(V(-rx * 0.12 - fx * 0.09, 0, -rz * 0.12 - fz * 0.09)), k); if (u >= 0.12) { this.got = true; this.t = t0; m.getWorldPosition(this.from); this.scene.attach(m); this.onGot?.(); } }
      else { const c = V(0.02, 1.1, 0.33).applyAxisAngle(V(0, 1, 0), h.yaw).add(h.pos), a = soft(u / 0.55), b = soft((u - 0.6) / 0.6), rx = -Math.cos(h.yaw), rz = Math.sin(h.yaw), fx = Math.sin(h.yaw), fz = Math.cos(h.yaw); h.tuck = b; this.mid.lerpVectors(this.from, c, a); const p = this.mid.clone().add(V(0, 0.03, 0)), k = 1 - b; h.reach(1, p.clone().add(V(rx * 0.12 - fx * 0.09, 0, rz * 0.12 - fz * 0.09)), k); h.reach(0, p.clone().add(V(-rx * 0.12 - fx * 0.09, 0, -rz * 0.12 - fz * 0.09)), 1 - soft((u - 0.95) / 0.45)); this.tucked(m, this.mid.lerp(this.at(V()), b), b); m.visible = seen; if (u > 1.45) { this.t = -1; h.reach(0, h.pos, 0); h.reach(1, h.pos, 0); this.done?.(); } }
      return;
    }
    h.tuck = mine && !bed ? 1 : 0; if (!mine) return; if (m.parent !== this.scene) this.scene.attach(m);
    if (bed) { m.position.copy(bed); m.quaternion.setFromAxisAngle(V(0, 1, 0), 0.7); m.visible = true; } else { m.visible = seen; this.tucked(m, this.at(V()), 1); }
  }
}
