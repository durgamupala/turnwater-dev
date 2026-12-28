import * as THREE from 'three';
/* The real surface of a dressed body, as points that go with the bones: what hands and forearms may touch but never enter. Thighs swell when she sits and a jumper folds when she bends, which no simple shape of trunk and legs knows about. */
const V = () => new THREE.Vector3();
/** the shapes of a surface that change with its joints (bend.ts): how much each is on, and how far it carries the points */ interface Swell { on: number[]; /** for each shape its points: number, then x, y, z in each of the four bones */ by: { i: number; at: number[]; d: number[] }[] }
interface Point { b: number[]; w: number[]; l: number[]; m: number[]; hand?: boolean; /** its mesh, and what each shape does to it: the shape and the way in the made pose */ mesh: THREE.SkinnedMesh; swell: { i: number; v: number[] }[]; /** turns of its four bones out of the made pose */ turn: THREE.Matrix4[] }
/** points of a skinned surface, few enough to be placed for every picture of a movement */
export class Cloud {
  readonly p: Float32Array; readonly q: Float32Array; readonly n: number; private swells = new Map<THREE.Mesh, Swell>(); private l0: Float32Array | null; private at: Int32Array; private w: Float32Array; private l: Float32Array; private m: Float32Array; /** 1: belongs to the hand itself, not to the sleeve */ readonly hand: Uint8Array;
  /** every point: up to four bones, its place and its normal in each of them */
  constructor(private bones: THREE.Object3D[], pts: Point[]) {
    this.n = pts.length; this.p = new Float32Array(this.n * 3); this.q = new Float32Array(this.n * 3); this.at = new Int32Array(this.n * 4); this.w = new Float32Array(this.n * 4); this.l = new Float32Array(this.n * 12); this.m = new Float32Array(this.n * 12);
    this.hand = Uint8Array.from(pts, (x) => (x.hand ? 1 : 0)); pts.forEach((x, i) => { this.at.set(x.b, i * 4); this.w.set(x.w, i * 4); this.l.set(x.l, i * 12); this.m.set(x.m, i * 12); });
    const v = V(); pts.forEach((x, n) => { if (!x.swell.length) return; let s = this.swells.get(x.mesh); if (!s) this.swells.set(x.mesh, s = { on: x.mesh.morphTargetInfluences!, by: [] }); for (const { i, v: d } of x.swell) { let b = s.by.find((y) => y.i === i); if (!b) s.by.push(b = { i, at: [], d: [] }); b.at.push(n); for (let k = 0; k < 4; k++) { if (x.turn[k]) { const e = x.turn[k].elements; v.set(e[0] * d[0] + e[4] * d[1] + e[8] * d[2], e[1] * d[0] + e[5] * d[1] + e[9] * d[2], e[2] * d[0] + e[6] * d[1] + e[10] * d[2]); } else v.set(0, 0, 0); b.d.push(v.x, v.y, v.z); } } }); this.l0 = this.swells.size ? this.l.slice() : null;
  }
  /** all of them where the bones are now */
  place() {
    if (this.l0) { this.l.set(this.l0); for (const s of this.swells.values()) for (const b of s.by) { const u = s.on[b.i]; if (Math.abs(u) < 0.004) continue; b.at.forEach((n, j) => { for (let c = 0; c < 12; c++) this.l[n * 12 + c] += u * b.d[j * 12 + c]; }); } }
    const { p, q, l, m, w, at } = this, E = this.bones.map((b) => b.matrixWorld.elements); p.fill(0); q.fill(0);
    for (let i = 0; i < this.n; i++) { for (let k = 0; k < 4; k++) { const u = w[i * 4 + k]; if (!u) continue; const e = E[at[i * 4 + k]], c = i * 12 + k * 3, x = l[c], y = l[c + 1], z = l[c + 2], a = m[c], b = m[c + 1], d = m[c + 2]; for (let r = 0; r < 3; r++) { p[i * 3 + r] += u * (e[r] * x + e[4 + r] * y + e[8 + r] * z + e[12 + r]); q[i * 3 + r] += u * (e[r] * a + e[4 + r] * b + e[8 + r] * d); } }
      const s = 1 / (Math.hypot(q[i * 3], q[i * 3 + 1], q[i * 3 + 2]) || 1); q[i * 3] *= s; q[i * 3 + 1] *= s; q[i * 3 + 2] *= s; }
  }
}
const SHAPE = /^(knee|elbow|hip|shoulder|wrist|ankle|waist)_/;
export interface Cloth { body: Cloud; l: Cloud; r: Cloud; /** her head with the hair on it: the outermost skin or hair in every direction */ head: Cloud }
/** trunk and legs, and each arm from below the elbow to the fingertips */
export function cloth(bones: Record<string, THREE.Object3D>, meshes: THREE.SkinnedMesh[]): Cloth {
  const all: THREE.Object3D[] = [], no = new Map<THREE.Object3D, number>(), sets: Record<'body' | 'l' | 'r', Map<string, Point>> = { body: new Map(), l: new Map(), r: new Map() }, v = V(), g = V(), a = V(), elbow = { l: V().setFromMatrixPosition(bones.lowerarm_l.matrixWorld), r: V().setFromMatrixPosition(bones.lowerarm_r.matrixWorld) };
  for (const m of meshes) {
    if (/hair|shoe|sole|eye|teeth|lash|brow/.test(m.name + (m.material as THREE.Material).name)) continue; const G = m.geometry, P = G.getAttribute('position'), N = G.getAttribute('normal'), J = G.getAttribute('skinIndex'), W = G.getAttribute('skinWeight'), S = m.skeleton, id = S.bones.map((b) => { let i = no.get(b); if (i === undefined) { no.set(b, i = all.length); all.push(b); } return i; }), I = S.boneInverses.map((x) => x.clone().multiply(m.bindMatrix)), kind = S.bones.map((b) => (/^(lowerarm|foreroll|wrist|hand|thumb|index|middle|ring|pinky)/.test(b.name) ? (b.name.endsWith('_l') ? 'l' : 'r') : /^(clavicle|shoulder|armroll|armmid|upperarm|elbow|neck|Head|eye|pony|ankle|foot|ball)/.test(b.name) ? '' : 'body')) as ('l' | 'r' | 'body' | '')[];
    for (let i = 0; i < P.count; i++) {
      const s = { l: 0, r: 0, body: 0, '': 0 }; for (let k = 0; k < 4; k++) s[kind[J.getComponent(i, k)]] += W.getComponent(i, k); const to = s.body > 0.75 ? 'body' : s.l > 0.9 ? 'l' : s.r > 0.9 ? 'r' : ''; if (!to) continue;
      m.getVertexPosition(i, v).applyMatrix4(m.matrixWorld); if (to !== 'body' && v.distanceTo(elbow[to]) < 0.06) continue; const f = to === 'body' ? 0.022 : 0.016, key = `${Math.floor(v.x / f)},${Math.floor(v.y / f)},${Math.floor(v.z / f)}`; if (sets[to].has(key)) continue;
      const e: Point = { mesh: m, swell: [], turn: [], b: [0, 0, 0, 0], w: [0, 0, 0, 0], l: new Array(12).fill(0) as number[], m: new Array(12).fill(0) as number[], hand: /hand/.test(m.name) }; let t = 0; for (let k = 0; k < 4; k++) { const j = J.getComponent(i, k), u = W.getComponent(i, k); if (!u) continue; t += u; e.b[k] = id[j]; e.w[k] = u; e.turn[k] = I[j]; a.fromBufferAttribute(P, i).applyMatrix4(I[j]).toArray(e.l, k * 3); g.fromBufferAttribute(N, i).transformDirection(I[j]).toArray(e.m, k * 3); } for (let k = 0; k < 4; k++) e.w[k] /= t || 1; for (const n in m.morphTargetDictionary ?? {}) { if (!SHAPE.test(n)) continue; const i2 = m.morphTargetDictionary![n], D = G.morphAttributes.position?.[i2]; if (!D) continue; a.fromBufferAttribute(D, i); if (a.lengthSq() > 1e-12) e.swell.push({ i: i2, v: a.toArray() }); } sets[to].set(key, e);
    }
  }
  const mk = (k: 'body' | 'l' | 'r') => new Cloud(all, [...sets[k].values()]); return { body: mk('body'), l: mk('l'), r: mk('r'), head: new Cloud(all, headOf(meshes, all, no)) };
}
/** the head as a hand meets it. Hair is made of loose cards whose own normals say nothing, so every point looks straight out from the middle */
function headOf(meshes: THREE.SkinnedMesh[], all: THREE.Object3D[], no: Map<THREE.Object3D, number>): Point[] {
  const on: { m: THREE.SkinnedMesh; i: number; j: number; v: THREE.Vector3 }[] = [], box = new THREE.Box3(); for (const m of meshes) { const J = m.geometry.getAttribute('skinIndex'), W = m.geometry.getAttribute('skinWeight'), j = m.skeleton.bones.findIndex((b) => b.name === 'Head'); if (j < 0) continue; for (let i = 0; i < J.count; i++) { let u = 0; for (let k = 0; k < 4; k++) if (J.getComponent(i, k) === j) u += W.getComponent(i, k); if (u < 0.7) continue; const v = m.getVertexPosition(i, V()).applyMatrix4(m.matrixWorld); on.push({ m, i, j, v }); box.expandByPoint(v); } }
  if (!on.length) return []; const c = box.getCenter(V()), far = new Map<string, { m: THREE.SkinnedMesh; i: number; j: number; v: THREE.Vector3; r: number }>(), d = V(); for (const x of on) { d.copy(x.v).sub(c); const r = d.length(); if (r < 0.03) continue; const lat = Math.floor(Math.acos(d.y / r) / 0.16), ring = Math.max(1, Math.round((2 * Math.PI * Math.sin((lat + 0.5) * 0.16)) / 0.16)), key = lat + ',' + Math.floor(((Math.atan2(d.z, d.x) / (2 * Math.PI) + 0.5) * ring) % ring), was = far.get(key); if (!was || r > was.r) far.set(key, { ...x, r }); }
  return [...far.values()].map(({ m, j, v }) => { const b = m.skeleton.bones[j]; let at = no.get(b); if (at === undefined) { no.set(b, at = all.length); all.push(b); } const I = b.matrixWorld.clone().invert(), l = v.clone().applyMatrix4(I), n = v.clone().sub(c).transformDirection(I); return { mesh: m, swell: [], turn: [], b: [at, 0, 0, 0], w: [1, 0, 0, 0], l: [l.x, l.y, l.z, 0, 0, 0, 0, 0, 0, 0, 0, 0], m: [n.x, n.y, n.z, 0, 0, 0, 0, 0, 0, 0, 0, 0] }; });
}
/** the deepest point of an arm inside the body, both placed: how deep (m), and the way out */
export function inside(arm: Cloud, body: Cloud, out: THREE.Vector3): number {
  const A = arm.p, B = body.p, N = body.q, lo = [9, 9, 9], hi = [-9, -9, -9]; for (let i = 0; i < A.length; i += 3) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], A[i + k] - 0.07); hi[k] = Math.max(hi[k], A[i + k] + 0.07); }
  const near: number[] = []; for (let j = 0; j < B.length; j += 3) if (B[j] > lo[0] && B[j] < hi[0] && B[j + 1] > lo[1] && B[j + 1] < hi[1] && B[j + 2] > lo[2] && B[j + 2] < hi[2]) near.push(j); let worst = 0; if (near.length < 4) return 0;
  const d4 = [0, 0, 0, 0], j4 = [0, 0, 0, 0]; for (let i = 0; i < A.length; i += 3) { d4.fill(0.0049); j4.fill(-1); for (const j of near) { const x = A[i] - B[j], y = A[i + 1] - B[j + 1], z = A[i + 2] - B[j + 2], d = x * x + y * y + z * z; if (d >= d4[3]) continue; let k = 3; while (k > 0 && d4[k - 1] > d) { d4[k] = d4[k - 1]; j4[k] = j4[k - 1]; k--; } d4[k] = d; j4[k] = j; } if (j4[3] < 0) continue;
    let h = 0, ins = 0, nx = 0, ny = 0, nz = 0; for (const j of j4) { const s = (A[i] - B[j]) * N[j] + (A[i + 1] - B[j + 1]) * N[j + 1] + (A[i + 2] - B[j + 2]) * N[j + 2]; h += s / 4; if (s < 0) ins++; nx += N[j]; ny += N[j + 1]; nz += N[j + 2]; } if (ins >= 3 && -h > worst) { const l = Math.hypot(nx, ny, nz); if (l < 1.5) continue; worst = -h; out.set(nx / l, ny / l, nz / l); } }
  return worst;
}
/** how far a hand hovers over the body (m), less than 0: how deep it is in; both placed */
export function gap(arm: Cloud, body: Cloud): number {
  const A = arm.p, B = body.p, N = body.q; let least = 9; for (let i = 0; i < arm.n; i++) { if (!arm.hand[i]) continue; const x = A[i * 3], y = A[i * 3 + 1], z = A[i * 3 + 2]; let d0 = 0.01, j0 = -1; for (let j = 0; j < B.length; j += 3) { const d = (x - B[j]) ** 2 + (y - B[j + 1]) ** 2 + (z - B[j + 2]) ** 2; if (d < d0) { d0 = d; j0 = j; } } if (j0 >= 0) least = Math.min(least, (x - B[j0]) * N[j0] + (y - B[j0 + 1]) * N[j0 + 1] + (z - B[j0 + 2]) * N[j0 + 2]); } return least;
}
