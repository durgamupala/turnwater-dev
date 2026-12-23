import * as THREE from 'three';
import type { Clip, Crowd, Dress, Folk } from './crowd';
import { groundY } from './stage';

// One side's people. Whoever owns the rules says where each stands; a blast takes some of them off the ground for a few seconds.
interface Fly { p: THREE.Vector3; v: THREE.Vector3; ax: THREE.Vector3; w: number; a: number; t: number; down: number }
const Q = new THREE.Quaternion(), LIES = ['DieBack', 'DieFront', 'DieSide'] as const;
export class Troop {
  ids: number[] = []; private at: Float32Array; private fly = new Map<number, Fly>();
  constructor(private crowd: Crowd, folk: Folk, public n: number, dress: Dress[]) { this.at = new Float32Array(n * 3); for (let i = 0; i < n; i++) this.ids.push(crowd.add(folk, dress.length ? dress[i % dress.length] : {})); }
  set(i: number, x: number, y: number, z: number, yaw: number, clip: Clip, time: number) { this.at[i * 3] = x; this.at[i * 3 + 1] = y; this.at[i * 3 + 2] = z; if (!this.fly.has(i)) this.crowd.set(this.ids[i], x, y, z, yaw, clip, time); }
  /** one person is thrown away from p */
  toss(i: number, p: THREE.Vector3, power: number) { if (this.fly.has(i)) return; const dx = this.at[i * 3] - p.x, dz = this.at[i * 3 + 2] - p.z, f = power * (0.55 + Math.random() * 0.6), a = Math.atan2(dz, dx) + (Math.random() - 0.5) * 0.8; this.fly.set(i, { p: new THREE.Vector3(this.at[i * 3], this.at[i * 3 + 1] + 1, this.at[i * 3 + 2]), v: new THREE.Vector3(Math.cos(a) * f * 0.55, f, Math.sin(a) * f * 0.55), ax: new THREE.Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).normalize(), w: 3 + Math.random() * 6, a: 0, t: 0, down: 0 }); }
  /** back on their feet (someone new has taken the place) */
  rise(i: number) { this.fly.delete(i); }
  /** everyone within r of p is thrown outward; returns how many */
  hurl(p: THREE.Vector3, r: number, power: number) {
    let k = 0; for (let i = 0; i < this.n; i++) { if (this.fly.has(i)) continue; const dx = this.at[i * 3] - p.x, dz = this.at[i * 3 + 2] - p.z, d = Math.hypot(dx, dz); if (d > r) continue; k++; const f = power * (1 - 0.6 * d / r) * (0.7 + Math.random() * 0.6), a = Math.atan2(dz, dx) + (Math.random() - 0.5) * 0.8;
      this.fly.set(i, { p: new THREE.Vector3(this.at[i * 3], this.at[i * 3 + 1] + 1, this.at[i * 3 + 2]), v: new THREE.Vector3(Math.cos(a) * f * 0.55, f, Math.sin(a) * f * 0.55), ax: new THREE.Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).normalize(), w: 3 + Math.random() * 6, a: 0, t: 0, down: 0 }); } return k; }
  update(dt: number) {
    for (const [i, f] of this.fly) { f.t += dt; if (!f.down) { f.v.y -= 9.8 * dt; f.p.addScaledVector(f.v, dt); f.a += f.w * dt; if (f.v.y < 0 && f.p.y < groundY(f.p.x, f.p.z) + 0.25) { f.p.y = groundY(f.p.x, f.p.z) + 0.25; f.down = f.t; } } if (f.down) { /* he lies as a man lies: on his back, his face or his side */ this.crowd.set(this.ids[i], f.p.x, groundY(f.p.x, f.p.z) + 0.03, f.p.z, f.a, LIES[i % 3], 9); continue; } Q.setFromAxisAngle(f.ax, f.a); this.crowd.setFree(this.ids[i], f.p.x, f.p.y, f.p.z, Q.x, Q.y, Q.z, Q.w, 'Tumble', f.t + i); }
  }
  old(i: number) { return this.crowd.old(this.ids[i]); }
  /** fallen or in the air */
  gone(i: number) { return this.fly.has(i); }
  x(i: number) { return this.at[i * 3]; }
  y(i: number) { return this.at[i * 3 + 1]; }
  z(i: number) { return this.at[i * 3 + 2]; }
  reset() { this.fly.clear(); }
}
