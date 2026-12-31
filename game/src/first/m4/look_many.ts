import * as THREE from 'three';
import type { Clip, Dress } from '../../next/crowd';
import type { View } from '../view';
import type { School } from './rules';
/* The big one: a body made of thirteen of them. Four walk under it, four cling round its middle, two are its arms, two lie across its chest and one is what looks at you. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), COAT = [0x3d4648, 0x4a4136, 0x39424c, 0x4b4a42, 0x5a4a38, 0x333b3a];
interface One { id: number; seed: number }
export class ManyLook {
  private l: One[] = []; private M = new THREE.Matrix4(); private Q = new THREE.Quaternion(); private Y = new THREE.Quaternion(); private t = 0; private up = 0; constructor(private view: View, private W: School) {}
  private clear() { for (const o of this.l) this.view.crowd.remove(o.id); this.l = []; }
  update(dt: number) {
    const b = this.W.big, C = this.view.crowd; if (!b || b.doing === 'gone' || b.doing === 'wall' && !b.f || !this.W.S.foes.includes(b.f)) { if (this.l.length) this.clear(); return; } this.t += dt; if (!this.l.length) for (let i = 0; i < 13; i++) { const id = C.add(i % 3 === 1 ? 'soldier' : 'civilian', { coat: COAT[i % 6], gear: 0x3f3a33, scale: 0.95 + 0.02 * (i % 5), kin: i % 5, man: i % 3, hat: 'cap' } as Dress); C.fresh(id); C.fx(id, { ice: 1 }); C.unarm(id); this.l.push({ id, seed: (i * 0.618) % 1 }); }
    const own = this.view.id(b.f); if (own !== undefined) C.fx(own, { cut: 1 }); const f = b.f, k = ((f.tall ?? 3.24) / 1.78) / 1.82, ph = (f.clipT ?? 0) * 3.1, walk = b.doing === 'walk' ? 1 : 0.15, sway = Math.sin(ph) * 0.09 * walk; const lift = b.doing === 'swing' ? Math.sin(Math.min(1, b.t / 0.62) * Math.PI * 0.5) * (b.t > 0.62 ? Math.max(0, 1 - (b.t - 0.62) / 0.22) : 1) : b.doing === 'reel' ? 0.35 : 0; this.up += (lift - this.up) * Math.min(1, dt * 16);
    this.Y.setFromAxisAngle(V(0, 1, 0), f.yaw); const put = (i: number, x: number, y: number, z: number, u: THREE.Vector3, face: THREE.Vector3, clip: string, time: number) => { const e = u.clone().normalize(), r = e.clone().cross(face).normalize(), g = r.clone().cross(e); this.M.makeBasis(r, e, g); this.Q.setFromRotationMatrix(this.M).premultiply(this.Y); const p = V(x, y, z).multiplyScalar(k).applyQuaternion(this.Y); C.setFree(this.l[i].id, f.x + p.x, f.y + p.y, f.z + p.z, this.Q.x, this.Q.y, this.Q.z, this.Q.w, clip as Clip, time); };
    const T = this.t; for (let i = 0; i < 4; i++) { const s = i % 2 ? 1 : -1, q = i < 2 ? 0.2 : -0.24, a = Math.sin(ph + (s > 0 ? 0 : Math.PI)) * walk; put(i, s * 0.36, 0.93 / k + Math.max(0, a) * 0.05, q + a * 0.22, V(-s * 0.13, 1, -a * 0.16), V(s * (i < 2 ? 0.25 : 0.9), 0, i < 2 ? 1 : -0.6), i < 2 ? 'LateDragL' : 'LateWalkB', (f.clipT ?? 0) * 1.2 + i * 0.37); }
    for (let i = 0; i < 4; i++) { const a = [0.55, -0.55, 2.4, -2.4][i], x = Math.sin(a), z = Math.cos(a); put(4 + i, x * 0.34 + sway, 1.92 + 0.07 * (i % 2), z * 0.26, V(-x * 0.32, 1, -z * 0.12), V(x, 0.1, z), ['LateReach', 'LatePull', 'LateStandB', 'LateReach'][i], T * 0.5 + i * 0.7); }
    for (const s of [-1, 1]) { const u = this.up, sw = Math.sin(ph + (s > 0 ? Math.PI : 0)) * 0.25 * walk; put(s < 0 ? 8 : 9, s * (0.72 - 0.15 * u) + sway, 2.05 + 0.75 * u, 0.25 + 0.25 * u + sw * 0.4, V(s * (0.42 - 0.3 * u), -0.85 + 1.75 * u, 0.42 + sw + 0.35 * u), V(-s * 0.3, 0.2, 1), 'LateReach', T * 0.6 + s); }
    put(10, 0.05 + sway, 2.42, 0.18, V(1, 0.22, 0.1), V(0, 0.2, 1), 'LateCrawl', T * 0.3); put(11, -0.05 + sway, 2.3, -0.2, V(-1, 0.3, 0.1), V(0, 0.2, -1), 'LateCrawl', T * 0.3 + 0.5); put(12, sway * 1.4, 2.72, 0.05, V(sway * 0.8, 1, 0.24 + 0.1 * Math.sin(T * 0.8)), V(0, 0, 1), 'LateReach', T * 0.35);
  }
}
