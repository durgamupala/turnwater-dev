import * as THREE from 'three';
/* What you SEE, as something a hand can feel: the drawn triangles, sorted into half-metre boxes in each thing's own space, so that doors that
   turn and piles that come and go stay right. The simple solids (solids.ts) stop the body; this stops fingers at the very surface. */
const G = 0.5; const key = (i: number, j: number, k: number) => ((i + 512) * 1024 + (j + 512)) * 1024 + (k + 512);
/** `at`: where a box's list starts in `tri` (how many, then the first corner of each triangle). The corners are read from the thing itself: a copy of all of them was 100 MB */
interface Grid { at: Map<number, number>; tri: Uint32Array; size: number }
interface Part { o: THREE.Mesh; i: number; box: THREE.Box3; still: boolean; m: THREE.Matrix4; inv: THREE.Matrix4; /** the step in which it was last placed */ t?: number }
const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), H = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), ray = new THREE.Ray(), M = new THREE.Matrix4(), I3 = new THREE.Matrix4();
export class Skin {
  /** counts the steps of the game: what moves is placed once in each */ static now = 0;
  /** what the last cut met */ hit: THREE.Mesh | null = null; private parts: Part[] = []; private close: Part[] = []; private grids = new Map<THREE.BufferGeometry, Grid>();
  /** takes in everything under `root` that is drawn and hard. `turns`: it moves (a door) */
  add(root: THREE.Object3D, skip: (o: THREE.Object3D) => boolean = () => false, turns = false) {
    root.updateMatrixWorld(true); const walk = (o: THREE.Object3D) => { if (skip(o)) return; const m = o as THREE.Mesh; if (m.isMesh && !(m as THREE.SkinnedMesh).isSkinnedMesh && m.geometry.getAttribute('position') && !(m.geometry as THREE.InstancedBufferGeometry).isInstancedBufferGeometry) { const q = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.Material; if (q.colorWrite !== false && q.blending !== THREE.AdditiveBlending && !(q.transparent && q.opacity < 0.9 && !/glass/.test(q.name)) && !/grass|sky|beam|leaves|shrub|nettle|weed|fern|shade|further off/i.test(o.name + q.name)) { const I = o as THREE.InstancedMesh, n = I.isInstancedMesh ? I.count : 1; if (!m.geometry.boundingBox) m.geometry.computeBoundingBox(); if (n < 400) for (let i = 0; i < n; i++) { const p: Part = { o: m, i: I.isInstancedMesh ? i : -1, box: new THREE.Box3(), still: !turns, m: new THREE.Matrix4(), inv: new THREE.Matrix4() }; this.place(p); if (p.box.max.y - p.box.min.y > 0.02 || p.box.max.x - p.box.min.x > 3) this.parts.push(p); this.fresh = false; } } } for (const c of o.children) walk(c); }; walk(root);
  }
  /** sorts the big ones now, so that no step has to wait for it */ ready() { for (const p of this.parts) if (p.o.geometry.getAttribute('position').count > 3000) this.grid(p.o.geometry); return this; }
  /** a door and the like: nothing to lean on */ turns(o: THREE.Object3D | null) { return !!this.parts.find((p) => p.o === o && !p.still); }
  drop(root: THREE.Object3D) { const s = new Set<THREE.Object3D>(); root.traverse((o) => s.add(o)); this.parts = this.parts.filter((p) => !s.has(p.o)); this.fresh = false; }
  private place(p: Part) { p.m.copy(p.o.matrixWorld); if (p.i >= 0) { (p.o as THREE.InstancedMesh).getMatrixAt(p.i, I3); p.m.multiply(I3); } p.inv.copy(p.m).invert(); p.box.copy(p.o.geometry.boundingBox!).applyMatrix4(p.m); }
  private grid(g: THREE.BufferGeometry): Grid {
    let q = this.grids.get(g); if (q) return q; if (!g.boundingBox) g.computeBoundingBox(); const p = g.getAttribute('position'), ix = g.index, n = (g.userData.fine as number | undefined) ?? Math.floor((ix ? ix.count : p.count) / 3) * 3, bb = g.boundingBox!, big = Math.max(bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z), size = Math.max(big / 400, Math.min(G, big / 6 + 1e-6)), at = new Map<number, number>(), lo = [0, 0, 0], hi = [0, 0, 0], get = [(k: number) => p.getX(k), (k: number) => p.getY(k), (k: number) => p.getZ(k)];
    const each = (f: (k: number, t: number) => void) => { for (let t = 0; t < n; t += 3) { const u = ix ? ix.getX(t) : t, v = ix ? ix.getX(t + 1) : t + 1, w = ix ? ix.getX(t + 2) : t + 2; for (let c = 0; c < 3; c++) { const d = get[c](u), e = get[c](v), h = get[c](w); lo[c] = Math.floor(Math.min(d, e, h) / size); hi[c] = Math.floor(Math.max(d, e, h) / size); } for (let x = lo[0]; x <= hi[0]; x++) for (let y = lo[1]; y <= hi[1]; y++) for (let z = lo[2]; z <= hi[2]; z++) f(key(x, y, z), t); } };
    let all = 0; each((k) => { at.set(k, (at.get(k) ?? 0) + 1); all++; }); const tri = new Uint32Array(all + at.size); let s = 0; for (const [k, m] of at) { at.set(k, s); s += m + 1; } each((k, t) => { const o = at.get(k)!; tri[o + ++tri[o]] = t; });
    this.grids.set(g, q = { at, tri, size }); return q;
  }
  /** Only what is within reach of here is looked at, and each square metre remembers what that is. One place alone was remembered before: feet and chest, he and a neighbour, asked in turn, and each time all things of the town were gone through (17 of the 33 ms of a step in a fight) */
  private cells = new Map<number, Part[]>(); private blocks = new Map<number, Part[]>(); private mid = new THREE.Vector3();
  private around(p: THREE.Vector3) {
    const x = Math.floor(p.x), y = Math.floor(p.y), z = Math.floor(p.z), k = key(x, y, z); if (this.fresh && k === this.cell) return; if (!this.fresh || this.cells.size > 600) { this.cells.clear(); this.blocks.clear(); this.fresh = true; } this.cell = k; let c = this.cells.get(k);
    if (!c) { const X = Math.floor(x / 8), Y = Math.floor(y / 8), Z = Math.floor(z / 8), K = key(X, Y, Z); let b = this.blocks.get(K); if (!b) { this.mid.set(X * 8 + 4, Y * 8 + 4, Z * 8 + 4); b = this.parts.filter((q) => !q.still || q.box.distanceToPoint(this.mid) < 10); this.blocks.set(K, b); } this.mid.set(x + 0.5, y + 0.5, z + 0.5); c = b.filter((q) => !q.still || q.box.distanceToPoint(this.mid) < 3); this.cells.set(k, c); }
    this.close = c;
  } private cell = -1; private fresh = false;
  /** the way from `from` to `to` through what is drawn: metres until the first surface, or null when nothing is in the way. `n` gets its direction */
  cut(from: THREE.Vector3, to: THREE.Vector3, n?: THREE.Vector3): number | null {
    this.around(from); let best: number | null = null; const L = from.distanceTo(to); if (L < 1e-4) return null;
    for (const p of this.close) {
      if (!p.still && p.t !== Skin.now) { p.t = Skin.now; p.o.updateWorldMatrix(true, false); this.place(p); } const q = p.box; if (Math.max(from.x, to.x) < q.min.x || Math.min(from.x, to.x) > q.max.x || Math.max(from.y, to.y) < q.min.y || Math.min(from.y, to.y) > q.max.y || Math.max(from.z, to.z) < q.min.z || Math.min(from.z, to.z) > q.max.z) continue; let seen = true; for (let o: THREE.Object3D | null = p.o; o; o = o.parent) if (!o.visible) { seen = false; break; } if (!seen) continue;
      const g = this.grid(p.o.geometry); a.copy(from).applyMatrix4(p.inv); b.copy(to).applyMatrix4(p.inv); const l = a.distanceTo(b), N = Math.max(1, Math.ceil(l / g.size * 2.5)), done = new Set<number>(); ray.origin.copy(a); ray.direction.copy(b).sub(a).normalize();
      for (let s = 0; s <= N; s++) { const f = s / N, k = key(Math.floor((a.x + (b.x - a.x) * f) / g.size), Math.floor((a.y + (b.y - a.y) * f) / g.size), Math.floor((a.z + (b.z - a.z) * f) / g.size)); if (done.has(k)) continue; done.add(k); const o0 = g.at.get(k); if (o0 === undefined) continue; const G3 = p.o.geometry, ps = G3.getAttribute('position'), ix = G3.index; for (let e = o0 + 1, e1 = o0 + g.tri[o0]; e <= e1; e++) { const o = g.tri[e]; A.fromBufferAttribute(ps, ix ? ix.getX(o) : o); B.fromBufferAttribute(ps, ix ? ix.getX(o + 1) : o + 1); C.fromBufferAttribute(ps, ix ? ix.getX(o + 2) : o + 2); if (!ray.intersectTriangle(A, B, C, false, H)) continue; const d = H.distanceTo(a) / l * L; if (d <= L && (best === null || d < best)) { best = d; this.hit = p.o; if (n) n.copy(B).sub(A).cross(C.sub(A)).applyMatrix3(new THREE.Matrix3().getNormalMatrix(M.copy(p.m))).normalize(); } } }
    } return best;
  }
}
