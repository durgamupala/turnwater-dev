import * as THREE from 'three';
/* Arms, hands and fingers of a figure with our usual bones that take hold of real things: used by Pia (pialife.ts) and old Tove (tovelife.ts). */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), clamp = THREE.MathUtils.clamp;
export type Side = 'l' | 'r';
/** what of a figure these files work with (neighbour.ts) */
export interface Rig { /** how hard each hand presses just now, seen in the nails */ squeeze?: { l: number; r: number }; man: THREE.Group; root: THREE.Group; yaw: number; face: THREE.Mesh[]; bone(k: string): THREE.Object3D; save(o: THREE.Object3D): void }
export class Limbs {
  /** half a finger's thickness, m: tip, middle, root; a child's as it is */ protected thick: [number, number, number] = [0.0055, 0.0065, 0.0085];
  constructor(protected r: Rig) { }
  protected pos(k: string) { return V().setFromMatrixPosition(this.r.bone(k).matrixWorld); }
  protected basis(x: THREE.Vector3, y: THREE.Vector3) { const a = x.clone().normalize(), c = y.clone().addScaledVector(a, -y.dot(a)).normalize(); return Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(a, c, a.clone().cross(c))); }
  protected turn(o: THREE.Object3D, axis: THREE.Vector3, a: number) { const P = o.parent!.getWorldQuaternion(Q()), q = Q().setFromAxisAngle(axis, a); o.quaternion.premultiply(P.clone().invert().multiply(q).multiply(P)); o.updateWorldMatrix(false, true); }
  protected spin(o: THREE.Object3D, from: THREE.Vector3, to: THREE.Vector3) { this.r.save(o); const P = o.parent!.getWorldQuaternion(Q()), q = Q().setFromUnitVectors(from.normalize(), to.normalize()); o.quaternion.premultiply(P.clone().invert().multiply(q).multiply(P)); o.updateWorldMatrix(false, true); }
  /** the hand with the root of a finger at `at`, fingers along `d`, thumb side towards `t`; arm and shoulder follow */
  protected hand(e: Side, at: THREE.Vector3, d: THREE.Vector3, t: THREE.Vector3, k: number, by = 'middle') {
    const r = this.r, h = r.bone('hand_' + e), names = ['upperarm_', 'lowerarm_', 'hand_'].map((n) => r.bone(n + e)); for (const o of names) r.save(o); const was = names.map((o) => o.quaternion.clone());
    const W = this.pos('hand_' + e), have = this.basis(this.pos('middle_01_' + e).sub(W), this.pos('index_01_' + e).sub(this.pos('pinky_01_' + e))), hq = h.getWorldQuaternion(Q()), goal = this.basis(d, t).multiply(have.invert()).multiply(hq), root = this.pos(`${by}_01_${e}`).sub(W).applyQuaternion(hq.clone().invert()).applyQuaternion(goal), T = at.clone().sub(root);
    const yaw = r.yaw, A = this.pos('upperarm_' + e), B = this.pos('lowerarm_' + e), l1 = A.distanceTo(B), l2 = B.distanceTo(W), v = T.clone().sub(A), L = Math.min(v.length(), (l1 + l2) * 0.995); v.normalize(); const x = (l1 * l1 + L * L - l2 * l2) / (2 * L), s = e === 'r' ? 1 : -1, pole = V(-Math.cos(yaw), 0, Math.sin(yaw)).multiplyScalar(0.55 * s).add(V(-Math.sin(yaw) * 0.35, -1, -Math.cos(yaw) * 0.35)); pole.addScaledVector(v, -pole.dot(v)).normalize(); const E = A.clone().addScaledVector(v, x).addScaledVector(pole, Math.sqrt(Math.max(0, l1 * l1 - x * x))); this.short[e] = T.distanceTo(A) - L;
    this.spin(names[0], B.sub(A), E.sub(A)); const B2 = this.pos('lowerarm_' + e); this.spin(names[1], this.pos('hand_' + e).sub(B2), T.clone().sub(B2)); h.quaternion.copy(h.parent!.getWorldQuaternion(Q()).invert().multiply(goal)); if (k < 1) names.forEach((o, i) => o.quaternion.copy(was[i].slerp(o.quaternion, k))); names[0].updateWorldMatrix(false, true);
  }
  /** what each arm lacks (for the tests) */ short = { l: 0, r: 0 };
  /** a finger lies stretched against a board: `n` out of it, `on` a point of its face */
  protected flat(f: string, e: Side, d: THREE.Vector3, n: THREE.Vector3, on: THREE.Vector3) { for (const [a, b, h] of [['01', '02', this.thick[1]], ['02', '03', this.thick[1] - 0.0005], ['03', '04_leaf', this.thick[0]]] as const) { const A = this.pos(`${f}_${a}_${e}`), z = this.pos(`${f}_${b}_${e}`).sub(A), l = z.length(), up = clamp((on.clone().sub(A).dot(n) - h) / l, -0.6, 0.6), t = d.clone().addScaledVector(n, -d.dot(n)).normalize().multiplyScalar(Math.sqrt(1 - up * up)).addScaledVector(n, up); this.spin(this.r.bone(`${f}_${a}_${e}`), z, t); } }
  /** a finger reaches for a point, bent towards `pole` */
  protected chain(b: string[], T: THREE.Vector3, pole: THREE.Vector3) {
    const P = b.map((n) => this.pos(n)), l = [0, 1, 2].map((i) => P[i].distanceTo(P[i + 1])), O = P[0].clone(), v = T.clone().sub(O), L = v.length(), all = l[0] + l[1] + l[2]; if (L > all * 0.995) { T = O.clone().addScaledVector(v, all * 0.995 / L); v.copy(T).sub(O); } const u = v.clone().normalize(), q = pole.clone().addScaledVector(u, -pole.dot(u)).normalize(), bow = Math.sqrt(Math.max(0, all * all - v.lengthSq())) * 0.42; P[1].copy(O).addScaledVector(v, 0.36).addScaledVector(q, bow); P[2].copy(O).addScaledVector(v, 0.74).addScaledVector(q, bow * 0.85);
    for (let i = 0; i < 14; i++) { P[3].copy(T); for (let j = 2; j >= 0; j--) P[j].sub(P[j + 1]).normalize().multiplyScalar(l[j]).add(P[j + 1]); P[0].copy(O); for (let j = 1; j < 4; j++) P[j].sub(P[j - 1]).normalize().multiplyScalar(l[j - 1]).add(P[j - 1]); }
    for (let j = 0; j < 3; j++) { const a = this.pos(b[j]), c = this.pos(b[j + 1]).sub(a); this.spin(this.r.bone(b[j]), c, P[j + 1].clone().sub(P[j])); }
  }
}
