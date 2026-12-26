import * as THREE from 'three';
/* A hand that really holds a round thing. The thing is known by how far its skin is from its middle in every direction (loaf and paper together); a hand by the
   skin of its palm and of every finger bone, as it is drawn. The palm is laid on the thing until it just touches; then each finger bone bends, from the knuckle outwards, until its own
   skin meets the paper. All of it is worked out once, in the space of the thing, and only played afterwards. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), FINGERS = ['index', 'middle', 'ring', 'pinky', 'thumb'], A = 240, B = 120, TAU = Math.PI * 2;
/** how far each points to the thumb's side, rad */ const FAN: Record<string, number> = { index: 0.1, middle: 0.02, ring: -0.06, pinky: -0.16, thumb: 0.85 };
/** skin gives way by this much, m */ const PRESS = 0.0012;

export class Round {
  private r = new Float32Array(A * B); private g = V();
  /** `meshes`: what it is made of, all in the space of `home` */
  constructor(home: THREE.Object3D, meshes: THREE.Mesh[], /** its middle */ public mid: THREE.Vector3) {
    home.updateWorldMatrix(true, true); const inv = home.matrixWorld.clone().invert(), top = new Float32Array(A * B), P: number[] = [], p = [V(), V(), V()], q = V();
    for (const m of meshes) { const M = inv.clone().multiply(m.matrixWorld), a = m.geometry.getAttribute('position'), ix = m.geometry.index, n = ix ? ix.count : a.count; for (let t = 0; t < n; t += 3) { for (let c = 0; c < 3; c++) p[c].fromBufferAttribute(a, ix ? ix.getX(t + c) : t + c).applyMatrix4(M).sub(mid); const k = Math.min(24, Math.max(1, Math.ceil(Math.max(p[0].distanceTo(p[1]), p[1].distanceTo(p[2]), p[2].distanceTo(p[0])) / 0.0016))); for (let i = 0; i <= k; i++) for (let j = 0; j <= k - i; j++) { q.copy(p[0]).multiplyScalar((k - i - j) / k).addScaledVector(p[1], i / k).addScaledVector(p[2], j / k); const L = q.length(); if (L < 1e-4) continue; const s = this.bin(q, L); if (L > top[s]) top[s] = L; P.push(s, L); } } }
    /* the outermost skin; its middle within the bin, not its highest corner */ const n = new Uint16Array(A * B); for (let i = 0; i < P.length; i += 2) if (P[i + 1] > top[P[i]] - 0.004) { this.r[P[i]] += P[i + 1]; n[P[i]]++; } for (let i = 0; i < n.length; i++) if (n[i]) this.r[i] /= n[i];
    for (let pass = 0; pass < 8; pass++) for (let i = 0; i < n.length; i++) if (!n[i]) { const y = Math.floor(i / A), x = i % A; let s = 0, c = 0; for (const [u, v] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const w = y + v; if (w < 0 || w >= B) continue; const j = w * A + (x + u + A) % A; if (this.r[j]) { s += this.r[j]; c++; } } if (c) this.r[i] = s / c; }
  }
  private bin(v: THREE.Vector3, L: number) { return Math.min(B - 1, Math.floor(Math.acos(Math.max(-1, Math.min(1, v.y / L))) / Math.PI * B)) * A + (Math.floor((Math.atan2(v.x, v.z) / TAU + 1) * A) % A); }
  private read(x: number, y: number) { y = Math.max(0, Math.min(B - 1, y)); const x0 = Math.floor(x), y0 = Math.min(B - 2, Math.floor(y)), u = x - x0, v = y - y0, a = ((x0 % A) + A) % A, b = (a + 1) % A, r = this.r; return (r[y0 * A + a] * (1 - u) + r[y0 * A + b] * u) * (1 - v) + (r[(y0 + 1) * A + a] * (1 - u) + r[(y0 + 1) * A + b] * u) * v; }
  private long(x: number, y: number, z: number) { const L = Math.max(1e-4, Math.hypot(x, y, z)); return L - this.read((Math.atan2(x, z) / TAU + 1) * A - 0.5, Math.acos(Math.max(-1, Math.min(1, y / L))) / Math.PI * B - 0.5); }
  /** metres from its skin, minus = inside; `n` gets the way out */
  far(p: THREE.Vector3, n?: THREE.Vector3) {
    const { x, y, z } = this.g.copy(p).sub(this.mid), d = this.long(x, y, z); if (!n && Math.abs(d) > 0.05) return d; const e = 0.004, a = this.long(x + e, y - e, z - e), b = this.long(x - e, y - e, z + e), c = this.long(x - e, y + e, z - e), f = this.long(x + e, y + e, z + e), gx = a - b - c + f, gy = -a - b + c + f, gz = -a + b - c + f, G = Math.hypot(gx, gy, gz) || 1;
    if (n) n.set(gx, gy, gz).divideScalar(G); return d / Math.max(1, G / (4 * e));
  }
  /** the place on its skin that way from the middle */ at(u: THREE.Vector3) { const d = u.clone().normalize(); return this.mid.clone().addScaledVector(d, 1 - this.long(d.x, d.y, d.z)); }
}
/** where the wrist is and how it is turned, in the space of the thing; how every finger bone is bent; and the way in for the palm */
export interface Grip { p: THREE.Vector3; q: THREE.Quaternion; f: Map<THREE.Object3D, THREE.Quaternion>; into: THREE.Vector3 }

export class Holding {
  private skin = new Map<THREE.Object3D, THREE.Vector3[]>(); private born = new Map<THREE.Object3D, THREE.Quaternion>(); private hand: THREE.Object3D; private D: THREE.Vector3; private M: THREE.Vector3;
  constructor(private bone: (n: string) => THREE.Object3D, private s: 'l' | 'r', mesh: THREE.SkinnedMesh) {
    this.hand = bone('hand_' + s); const at = (n: string) => bone(n + '_01_' + s).position, I = at('index'), P = at('pinky'); this.D = at('middle').clone().normalize(); this.M = s === 'r' ? I.clone().cross(P) : P.clone().cross(I); this.M.addScaledVector(this.D, -this.M.dot(this.D)).normalize();
    const S = mesh.skeleton, si = mesh.geometry.getAttribute('skinIndex'), sw = mesh.geometry.getAttribute('skinWeight'), a = mesh.geometry.getAttribute('position'), mine = new Map<number, THREE.Vector3[]>(), bones = [this.hand, ...FINGERS.flatMap((f) => ['01', '02', '03'].map((j) => bone(`${f}_${j}_${s}`)))];
    for (const b of bones) { const i = S.bones.indexOf(b as THREE.Bone), j = S.bones.indexOf(b.parent as THREE.Bone); if (i < 0) continue; mine.set(i, []); this.skin.set(b, mine.get(i)!); if (b !== this.hand && j >= 0) { const q = new THREE.Quaternion(); S.boneInverses[j].clone().multiply(S.boneInverses[i].clone().invert()).decompose(V(), q, V()); this.born.set(b, q); } }
    for (let i = 0; i < a.count; i++) for (let c = 0; c < 4; c++) if (sw.getComponent(i, c) > 0.55) { const l = mine.get(si.getComponent(i, c)); if (l) l.push(V().fromBufferAttribute(a, i).applyMatrix4(mesh.bindMatrix).applyMatrix4(S.boneInverses[si.getComponent(i, c)])); }
    /* the back of the hand never touches anything; enough of the rest */ for (const [b, l] of this.skin) { const keep = b === this.hand ? l.filter((v) => v.dot(this.M) > 0) : l, step = Math.max(1, Math.floor(keep.length / 60)); this.skin.set(b, keep.filter((_, i) => i % step === 0)); }
  }
  /** the palm on the place `u` (from its middle), the fingers pointing `along` */
  grip(o: Round, u: THREE.Vector3, along: THREE.Vector3): Grip {
    const at = o.at(u), n = V(), v = V(); o.far(at, n); const N = n.clone().negate(), d = along.clone().addScaledVector(N, -along.dot(N)).normalize(), s = this.hand.getWorldScale(V()).x, q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(d, N, d.clone().cross(N)).multiply(new THREE.Matrix4().makeBasis(this.D, this.M, this.D.clone().cross(this.M)).transpose()));
    const p = at.clone().addScaledVector(d, -0.07).addScaledVector(n, 0.03), hand = new THREE.Matrix4(), least = (b: THREE.Object3D, M: THREE.Matrix4) => { let m = 9; for (const x of this.skin.get(b) ?? []) m = Math.min(m, o.far(v.copy(x).applyMatrix4(M))); return m; };
    for (let i = 0; i < 6; i++) { hand.compose(p, q, V(s, s, s)); const m = least(this.hand, hand); if (m > 1) break; p.addScaledVector(n, -PRESS - m); } hand.compose(p, q, V(s, s, s)); const f = new Map<THREE.Object3D, THREE.Quaternion>();
    for (const k of FINGERS) { const thumb = k === 'thumb', B = ['01', '02', '03'].map((j) => this.bone(`${k}_${j}_${this.s}`)), own = B.map((b) => (this.born.get(b) ?? b.quaternion).clone()); let up = hand.clone();
      /* side by side first, each knuckle a little further out than the one before; then the finger is a hinge: all its joints bend one way */ const inv = q.clone().invert(), tilt = FAN[k], e = d.clone().cross(N).multiplyScalar(this.s === 'r' ? 1 : -1), to = d.clone().multiplyScalar(Math.cos(tilt)).addScaledVector(e, Math.sin(tilt)), w0 = B[1].position.clone().applyQuaternion(own[0]).applyQuaternion(q), flat = w0.addScaledVector(N, -w0.dot(N)).normalize(); own[0].premultiply(inv.clone().multiply(new THREE.Quaternion().setFromUnitVectors(flat, to)).multiply(q)); const hinge = to.clone().cross(N).normalize(); B.forEach((b, i) => {
      const chain = new THREE.Matrix4(), M = new THREE.Matrix4(), U = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().extractRotation(up)), ax = hinge.clone().applyQuaternion(U.clone().invert()), Q = new THREE.Quaternion();
      /* the rest of the finger goes along, straight: none of it may get into the thing */ const set = (a: number) => { Q.setFromAxisAngle(ax, a).multiply(own[i]); M.compose(b.position, Q, b.scale).premultiply(up); let m = least(b, M); chain.copy(M); for (let c = i + 1; c < 3; c++) { chain.multiply(new THREE.Matrix4().compose(B[c].position, own[c], B[c].scale)); m = Math.min(m, least(B[c], chain)); } return m; };
      const lo = i ? -0.15 : thumb ? -1 : -0.6, hi = thumb ? [0.6, 0.8, 0.8][i] : [1.1, 1.35, 0.9][i]; let a = 0, m = set(0); if (m < -PRESS) while (m < -PRESS && a > lo) m = set(a -= 0.02); else { let near = m, best = 0; while (m > -PRESS && a < hi) { m = set(a += 0.02); if (m < near - 1e-4) { near = m; best = a; } } if (m <= -PRESS) a -= 0.02; else /* it does not get there: as near as it can, never clenched */ a = near < 0.02 ? best : Math.min(best, 0.35); }
      set(a); f.set(b, Q.clone()); up = M.clone(); }); }
    return { p, q, f, into: N };
  }
  /** from one grip to the next, k 0 to 1 */
  static between(l: Grip[], k: number): Grip { const x = Math.max(0, Math.min(1, k)) * (l.length - 1), i = Math.min(l.length - 2, Math.floor(x)), u = x - i; if (l.length < 2 || k <= 0) return l[0]; const a = l[i], b = l[i + 1], f = new Map<THREE.Object3D, THREE.Quaternion>(); for (const [o, q] of a.f) f.set(o, q.clone().slerp(b.f.get(o)!, u)); return { p: a.p.clone().lerp(b.p, u), q: a.q.clone().slerp(b.q, u), f, into: a.into.clone().lerp(b.into, u).normalize() }; }
  /** the wrist in the world, when the thing lies as M says; `off` metres away from it still */
  static wrist(g: Grip, M: THREE.Matrix4, off = 0) { return g.p.clone().addScaledVector(g.into, -off).applyMatrix4(M); }
  /** after the arm has brought the wrist there: the hand turns, the fingers close. `keep` remembers every joint as it was */
  static close(hand: THREE.Object3D, g: Grip, M: THREE.Matrix4, k: number, /** the fingers come a little later than the hand */ kf: number, keep: Map<THREE.Object3D, THREE.Quaternion>) {
    const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().extractRotation(M)).multiply(g.q), W = hand.getWorldQuaternion(new THREE.Quaternion()).slerp(q, k); if (!keep.has(hand)) keep.set(hand, hand.quaternion.clone()); hand.quaternion.copy(hand.parent!.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(W)); for (const [b, r] of g.f) { if (!keep.has(b)) keep.set(b, b.quaternion.clone()); b.quaternion.slerp(r, kf); } hand.updateMatrixWorld(true);
  }
}
