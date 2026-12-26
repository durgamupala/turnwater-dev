import * as THREE from 'three';
/* What you SEE, as something a hand can feel: the drawn triangles, sorted into half-metre boxes in each thing's own space, so that doors that
   turn and piles that come and go stay right. The simple solids (solids.ts) stop the body; this stops fingers at the very surface. */
const G = 0.5; const key = (i: number, j: number, k: number) => ((i + 512) * 1024 + (j + 512)) * 1024 + (k + 512);
interface Grid { P: Float32Array; at: Map<number, number[]>; size: number }
interface Part { o: THREE.Mesh; i: number; box: THREE.Box3; still: boolean; m: THREE.Matrix4; inv: THREE.Matrix4 }
const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), H = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), ray = new THREE.Ray(), M = new THREE.Matrix4(), I3 = new THREE.Matrix4();
export class Skin {
  /** what the last cut met */ hit: THREE.Mesh | null = null; private parts: Part[] = []; private close: Part[] = []; private at0 = new THREE.Vector3(1e6, 0, 0); private grids = new Map<THREE.BufferGeometry, Grid>();
  /** takes in everything under `root` that is drawn and hard. `turns`: it moves (a door) */
  add(root: THREE.Object3D, skip: (o: THREE.Object3D) => boolean = () => false, turns = false) {
    root.updateMatrixWorld(true); const walk = (o: THREE.Object3D) => { if (skip(o)) return; const m = o as THREE.Mesh; if (m.isMesh && !(m as THREE.SkinnedMesh).isSkinnedMesh && m.geometry.getAttribute('position') && !(m.geometry as THREE.InstancedBufferGeometry).isInstancedBufferGeometry) { const q = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.Material; if (q.colorWrite !== false && q.blending !== THREE.AdditiveBlending && !(q.transparent && q.opacity < 0.9 && !/glass/.test(q.name)) && !/grass|sky|beam|leaves|shrub|nettle|weed|fern|shade|further off/i.test(o.name + q.name)) { const I = o as THREE.InstancedMesh, n = I.isInstancedMesh ? I.count : 1; if (!m.geometry.boundingBox) m.geometry.computeBoundingBox(); if (n < 400) for (let i = 0; i < n; i++) { const p: Part = { o: m, i: I.isInstancedMesh ? i : -1, box: new THREE.Box3(), still: !turns, m: new THREE.Matrix4(), inv: new THREE.Matrix4() }; this.place(p); if (p.box.max.y - p.box.min.y > 0.02 || p.box.max.x - p.box.min.x > 3) this.parts.push(p); this.at0.set(1e6, 0, 0); } } } for (const c of o.children) walk(c); }; walk(root);
  }
  /** sorts the big ones now, so that no step has to wait for it */ ready() { for (const p of this.parts) if (p.o.geometry.getAttribute('position').count > 3000) this.grid(p.o.geometry); return this; }
  /** a door and the like: nothing to lean on */ turns(o: THREE.Object3D | null) { return !!this.parts.find((p) => p.o === o && !p.still); }
  drop(root: THREE.Object3D) { const s = new Set<THREE.Object3D>(); root.traverse((o) => s.add(o)); this.parts = this.parts.filter((p) => !s.has(p.o)); }
  private place(p: Part) { p.m.copy(p.o.matrixWorld); if (p.i >= 0) { (p.o as THREE.InstancedMesh).getMatrixAt(p.i, I3); p.m.multiply(I3); } p.inv.copy(p.m).invert(); p.box.copy(p.o.geometry.boundingBox!).applyMatrix4(p.m); }
  private grid(g: THREE.BufferGeometry): Grid {
    let q = this.grids.get(g); if (q) return q; if (!g.boundingBox) g.computeBoundingBox(); const p = g.getAttribute('position'), ix = g.index, n = (g.userData.fine as number | undefined) ?? Math.floor((ix ? ix.count : p.count) / 3) * 3, P = new Float32Array(n * 3), bb = g.boundingBox!, big = Math.max(bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z), size = Math.max(big / 400, Math.min(G, big / 6 + 1e-6)), at = new Map<number, number[]>();
    for (let i = 0; i < n; i++) { const k = ix ? ix.getX(i) : i; P[i * 3] = p.getX(k); P[i * 3 + 1] = p.getY(k); P[i * 3 + 2] = p.getZ(k); }
    for (let t = 0; t < n; t += 3) { const o = t * 3, lo = [0, 0, 0], hi = [0, 0, 0]; for (let c = 0; c < 3; c++) { lo[c] = Math.floor(Math.min(P[o + c], P[o + 3 + c], P[o + 6 + c]) / size); hi[c] = Math.floor(Math.max(P[o + c], P[o + 3 + c], P[o + 6 + c]) / size); } for (let x = lo[0]; x <= hi[0]; x++) for (let y = lo[1]; y <= hi[1]; y++) for (let z = lo[2]; z <= hi[2]; z++) { const k = key(x, y, z), l = at.get(k); if (l) l.push(o); else at.set(k, [o]); } }
    this.grids.set(g, q = { P, at, size }); return q;
  }
  /** only what is within reach of here is looked at */ private around(p: THREE.Vector3) { if (this.at0.distanceToSquared(p) < 0.3) return; this.at0.copy(p); this.close = this.parts.filter((q) => !q.still || q.box.distanceToPoint(p) < 2.2); }
  /** the way from `from` to `to` through what is drawn: metres until the first surface, or null when nothing is in the way. `n` gets its direction */
  cut(from: THREE.Vector3, to: THREE.Vector3, n?: THREE.Vector3): number | null {
    this.around(from); let best: number | null = null; const L = from.distanceTo(to); if (L < 1e-4) return null;
    for (const p of this.close) {
      if (!p.still) { p.o.updateWorldMatrix(true, false); this.place(p); } const q = p.box; if (Math.max(from.x, to.x) < q.min.x || Math.min(from.x, to.x) > q.max.x || Math.max(from.y, to.y) < q.min.y || Math.min(from.y, to.y) > q.max.y || Math.max(from.z, to.z) < q.min.z || Math.min(from.z, to.z) > q.max.z) continue; let seen = true; for (let o: THREE.Object3D | null = p.o; o; o = o.parent) if (!o.visible) { seen = false; break; } if (!seen) continue;
      const g = this.grid(p.o.geometry); a.copy(from).applyMatrix4(p.inv); b.copy(to).applyMatrix4(p.inv); const l = a.distanceTo(b), N = Math.max(1, Math.ceil(l / g.size * 2.5)), done = new Set<number>(); ray.origin.copy(a); ray.direction.copy(b).sub(a).normalize();
      for (let s = 0; s <= N; s++) { const f = s / N, k = key(Math.floor((a.x + (b.x - a.x) * f) / g.size), Math.floor((a.y + (b.y - a.y) * f) / g.size), Math.floor((a.z + (b.z - a.z) * f) / g.size)); if (done.has(k)) continue; done.add(k); for (const o of g.at.get(k) ?? []) { A.fromArray(g.P, o); B.fromArray(g.P, o + 3); C.fromArray(g.P, o + 6); if (!ray.intersectTriangle(A, B, C, false, H)) continue; const d = H.distanceTo(a) / l * L; if (d <= L && (best === null || d < best)) { best = d; this.hit = p.o; if (n) n.copy(B).sub(A).cross(C.sub(A)).applyMatrix3(new THREE.Matrix3().getNormalMatrix(M.copy(p.m))).normalize(); } } }
    } return best;
  }
}
