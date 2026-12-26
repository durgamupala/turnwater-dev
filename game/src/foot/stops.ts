import * as THREE from 'three';
import type { Hem } from './hem';
/* Arms and hands stop at the body they belong to, as a hand stops on a table. The clothes of trunk and hips are known by how far they lie from the middle, in
   every direction and height (measured once, on the drawn cloth); a sleeve or a finger that would be deeper is turned out at the shoulder until it only touches. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), A = 48, H = 0.02, TAU = Math.PI * 2;
/** the cloth round one bone: outermost distance by height and direction, in the bone's own standing frame of the figure at rest */
class Shell {
  private r: Float32Array; private rows: number; private to = new THREE.Matrix4(); private q = V();
  constructor(private bone: THREE.Object3D, born: THREE.Matrix4, tris: THREE.Vector3[], private scale: number) {
    /* `born`: rest space of the figure to the bone's space */ this.to.copy(born).invert(); let lo = 9, hi = -9; for (const p of tris) { lo = Math.min(lo, p.y); hi = Math.max(hi, p.y); } this.lo = lo; this.rows = Math.max(1, Math.ceil((hi - lo) * scale / H)); this.r = new Float32Array(this.rows * A);
    const p = V(); for (let i = 0; i < tris.length; i += 3) { const [a, b, c] = [tris[i], tris[i + 1], tris[i + 2]], k = Math.min(16, Math.max(1, Math.ceil(Math.max(a.distanceTo(b), b.distanceTo(c), c.distanceTo(a)) * scale / 0.012))); for (let u = 0; u <= k; u++) for (let v = 0; v <= k - u; v++) { p.copy(a).multiplyScalar((k - u - v) / k).addScaledVector(b, u / k).addScaledVector(c, v / k); const s = this.cell(p), d = Math.hypot(p.x, p.z) * scale; if (s >= 0 && d > this.r[s]) this.r[s] = d; } }
    for (let n = 0; n < 6; n++) for (let y = 0; y < this.rows; y++) for (let x = 0; x < A; x++) { const i = y * A + x; if (!this.r[i]) this.r[i] = Math.max(this.r[y * A + (x + 1) % A], this.r[y * A + (x + A - 1) % A]); }
  }
  private lo: number; private cell(p: THREE.Vector3) { const y = Math.floor((p.y - this.lo) * this.scale / H); return y < 0 || y >= this.rows ? -1 : y * A + Math.floor((Math.atan2(p.x, p.z) / TAU + 1) * A) % A; }
  /** how deep a point of the world is inside, m (minus: free), and the way out */
  deep(w: THREE.Vector3, out: THREE.Vector3) {
    const p = this.q.copy(w).applyMatrix4(this.bone.matrixWorld.clone().invert()).applyMatrix4(this.to), y = (p.y - this.lo) * this.scale / H - 0.5, y0 = Math.floor(y); if (y0 < -1 || y0 >= this.rows) return -9; const a = (Math.atan2(p.x, p.z) / TAU + 1) * A - 0.5, a0 = Math.floor(a), u = a - a0, v = y - y0, g = (r: number, c: number) => r < 0 || r >= this.rows ? 0 : this.r[r * A + ((c % A) + A) % A], R = (g(y0, a0) * (1 - u) + g(y0, a0 + 1) * u) * (1 - v) + (g(y0 + 1, a0) * (1 - u) + g(y0 + 1, a0 + 1) * u) * v, r = Math.hypot(p.x, p.z) * this.scale;
    out.set(p.x, 0, p.z).normalize().transformDirection(this.to.clone().invert()).transformDirection(this.bone.matrixWorld); return R - r;
  }
}
/** parts of the arm that may touch: bone, next bone, how far along, half as thick as here, m */
type Spot = [string, string, number, number];
export class Stops {
  private shells: Shell[] = []; /** how deep each arm would have been, for the tests */ was = { l: 0, r: 0 };
  /** `size`: 1 for a child's arm */
  constructor(private bone: (n: string) => THREE.Object3D, private save: (o: THREE.Object3D) => void, mesh: THREE.SkinnedMesh, private hem: Hem | null, size = 1) {
    const S = mesh.skeleton, g = mesh.geometry, P = g.getAttribute('position'), si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight'), sk = g.getAttribute('_skirt'), ix = g.index!, n = P.count, kind = new Int8Array(n), at: THREE.Vector3[] = [], C = V();
    for (let i = 0; i < n; i++) { let arm = 0, hip = 0, trunk = 0; for (let c = 0; c < 4; c++) { const w = sw.getComponent(i, c), b = S.bones[si.getComponent(i, c)].name; if (/arm|hand|clavicle|index|middle|ring|pinky|thumb/.test(b)) arm += w; else if (/pelvis|thigh/.test(b)) hip += w; else if (/spine/.test(b)) trunk += w; } kind[i] = sk && sk.getX(i) > 0.5 ? 1 : arm > 0.15 ? 0 : hip > 0.5 ? 1 : trunk + hip > 0.8 ? 2 : 0; at.push(V().fromBufferAttribute(P, i).applyMatrix4(mesh.bindMatrix)); }
    const rest = (b: string) => S.boneInverses[S.bones.indexOf(this.bone(b) as THREE.Bone)], scale = V().setFromMatrixScale(this.bone('pelvis').matrixWorld).x / V().setFromMatrixScale(rest('pelvis').clone().invert()).x;
    const add = (k: number, b: string, cloth: Hem | null, over = -9) => { if (cloth) C.copy(cloth.rest0); else C.setFromMatrixPosition(rest(b).clone().invert()); const t: THREE.Vector3[] = []; for (let i = 0; i < ix.count; i += 3) { const q = [ix.getX(i), ix.getX(i + 1), ix.getX(i + 2)]; if (q.every((v) => kind[v] === k && at[v].y > over)) t.push(...q.map((v) => at[v].clone().sub(C))); } if (t.length) this.shells.push(new Shell(cloth ? cloth.frame : this.bone(b), cloth ? new THREE.Matrix4() : rest(b).clone().multiply(new THREE.Matrix4().makeTranslation(C)), t, scale)); };
    add(1, 'pelvis', hem); add(2, 'spine_02', null); if (hem) /* the band goes with the hips, the cloth below it hangs */ add(1, 'pelvis', null, hem.rest0.y - 0.13 / scale);
    for (const s of this.spots) s[3] *= size;
  }
  private spots: Spot[] = [['lowerarm_', 'hand_', 0, 0.044], ['lowerarm_', 'hand_', 0.15, 0.046], ['lowerarm_', 'hand_', 0.32, 0.043], ['lowerarm_', 'hand_', 0.5, 0.039], ['lowerarm_', 'hand_', 0.7, 0.035], ['lowerarm_', 'hand_', 0.88, 0.033], ['hand_', 'middle_01_', 0.5, 0.018], ['middle_01_', 'middle_02_', 0.5, 0.010], ['pinky_01_', 'pinky_02_', 0.5, 0.009], ['index_01_', 'index_02_', 0.5, 0.009], ['middle_03_', 'middle_04_leaf_', 0.6, 0.007], ['pinky_03_', 'pinky_04_leaf_', 0.6, 0.007], ['index_03_', 'index_04_leaf_', 0.6, 0.007], ['thumb_03_', 'thumb_04_leaf_', 0.6, 0.008], ['thumb_02_', 'thumb_03_', 0.5, 0.010]];
  /** how deep a ball of radius r is in the clothes, and the way out */ private out = V(); private dir = V();
  deep(p: THREE.Vector3, r: number) { let m = -9; for (const s of this.shells) { const d = s.deep(p, this.dir) + r; if (d > m) { m = d; this.out.copy(this.dir); } } if (this.hem) { const d = this.hem.deep(p, this.dir) + r; if (d > m) { m = d; this.out.copy(this.dir); } } return m; }
  /** after every pose: whatever is too deep comes out */
  apply(sides: ('l' | 'r')[] = ['l', 'r']) {
    for (const e of sides) { const up = this.bone('upperarm_' + e); this.was[e] = 0; for (let n = 0; n < 5; n++) { let m = 0.0004; const P = V(), O = V(), a = V(), b = V(); for (const [f, t, k, r] of this.spots) { a.setFromMatrixPosition(this.bone(f + e).matrixWorld).lerp(b.setFromMatrixPosition(this.bone(t + e).matrixWorld), k); for (const down of [0, 0.72]) { /* also with its underside: an elbow over the edge of the waistband */ a.y -= down * r; const d = this.deep(a, down ? r * 0.7 : r); if (d > m) { m = d; P.copy(a); O.copy(this.out); } } } if (n === 0) this.was[e] = m > 0.0004 ? m : 0; if (m <= 0.0004) break;
      this.save(up); const S = V().setFromMatrixPosition(up.matrixWorld), arm = P.clone().sub(S), ax = arm.clone().cross(O); const L = ax.length(); if (L < 0.02) break; /* the turn that moves P by m along O */ const q = new THREE.Quaternion().setFromAxisAngle(ax.divideScalar(L), Math.min(0.25, m * 1.03 / L)), W = up.parent!.getWorldQuaternion(new THREE.Quaternion()); up.quaternion.premultiply(W.clone().invert().multiply(q).multiply(W)); up.updateWorldMatrix(false, true); } }
  }
}
