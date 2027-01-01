import * as THREE from 'three';
import type { Hold, Shape } from '../hands';
/* His hands on a framed picture, a sheet and a bundle: fitted once against the real edge of the thing with the same `take` the rifle uses. Thumb on the near side, fingers behind it. Only while he holds one of them; then the round grips of hands.ts come back. */
type Taker = { root: THREE.Group; take(p: THREE.Vector3, q: THREE.Quaternion, s: Shape, most?: Record<string, number[]>): Hold };
type OwnIn = { ready: boolean; root: THREE.Group; l: Taker; r: Taker; holds: { pl: Hold; pr: Hold }; bars: THREE.Mesh[] };
export type Held = 'photo' | 'plan' | 'pack' | 'pail';
/** half the width and half the thickness of its edge; where along the edge the hand is; how it leans */
export const EDGE: Record<Held, { w: number; t: number; y: number; at: [number, number, number]; tilt: number; f: [number, number, number]; most: Record<string, number[]>; from: [number, number, number] }> = {
  photo: { w: 0.289, t: 0.011, y: -0.07, at: [0, 0.5, -0.016], tilt: -0.18, f: [-0.25, 0.75, -1], from: [0.05, -0.05, 0.07], most: { across: [0.1, 0.2, 0.2] } },
  plan: { w: 0.222, t: 0.005, y: -0.1, at: [0, 0.5, -0.022], tilt: -0.18, f: [-0.25, 0.75, -1], from: [0.05, -0.05, 0.07], most: { across: [0.1, 0.2, 0.2] } },
  pail: { w: 0.14, t: 0.14, y: 0, at: [0, 0.4, 0.0], tilt: 0, f: [-0.05, 0.25, -1], from: [0.06, -0.01, 0.08], most: { thumb: [0.3, 0.3, 0.3] } },
  pack: { w: 0.1875, t: 0.137, y: 0, at: [0, 0.34, 0.02], tilt: 0.35, f: [-0.05, 0.25, -1], from: [0.06, -0.03, 0.09], most: { thumb: [0.3, 0.3, 0.3] } },
};
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export class Grip {
  private got: Partial<Record<Held, { pl: Hold; pr: Hold; geo: THREE.BufferGeometry[] }>> = {}; private was: { pl: Hold; pr: Hold; geo: THREE.BufferGeometry[] } | null = null; private now: Held | null = null;
  constructor(private own: OwnIn) {}
  /** the thing itself; the hand comes to its right (e = 1) or left edge, x counts from that edge */
  static shape(k: Held, e: number): Shape { const d = EDGE[k], h = k === 'pack' ? 0.095 : 0.2; if (k === 'pail') return (p) => Math.min(0.13 - Math.hypot(p.x + 0.13 * e, p.z), 0.13 - Math.abs(p.y + 0.03)); return (p) => Math.min(d.t - Math.abs(p.z), -p.x * e, 2 * d.w + p.x * e, h - Math.abs(p.y)); }
  fit(k: Held) { const o = this.own, d = EDGE[k], one = (h: Taker, e: number) => { const up = h.root.parent, x = V(d.f[0] * e, d.f[1], d.f[2]).normalize().multiplyScalar(-e), b = V(e, 0, 0), y = b.addScaledVector(x, -b.dot(x)).normalize(), q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, x.clone().cross(y))); const r = h.take(V(d.from[0] * e, d.from[1], d.from[2]), q, Grip.shape(k, e), d.most); up?.add(h.root); return r; };
    /* what he holds hides the fingers behind it */ const geo = [-1, 1].map((e) => k === 'pail' ? new THREE.CylinderGeometry(0.125, 0.105, 0.24, 20).translate(-0.13 * e, -0.03, 0) : new THREE.BoxGeometry(0.12, k === 'pack' ? 0.19 : 0.2, d.t * 2 - 0.001).translate(-0.06 * e, 0, 0)); return this.got[k] = { pl: one(o.l, -1), pr: one(o.r, 1), geo }; }
  hold(k: Held | null, grips: THREE.Object3D[]) { const o = this.own; if (!o.ready) return; if (!k) { if (this.was && this.now) { o.holds.pl = this.was.pl; o.holds.pr = this.was.pr; o.bars.forEach((b, i) => { b.geometry = this.was!.geo[i]; }); } this.now = null; return; }
    const d = EDGE[k]; grips.forEach((g, i) => { const e = i ? 1 : -1; g.rotation.set(d.tilt, 0, 0); g.position.set(d.w * e, d.y, 0).applyEuler(g.rotation).add(V(...d.at)); }); if (this.now === k) return; this.was ??= { pl: o.holds.pl, pr: o.holds.pr, geo: o.bars.map((b) => b.geometry) }; const h = this.got[k] ?? this.fit(k); this.now = k; o.holds.pl = h.pl; o.holds.pr = h.pr; o.bars.forEach((b, i) => { b.geometry = h.geo[i]; }); }
}
