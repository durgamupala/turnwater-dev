import * as THREE from 'three';
/* The far half of the bridge breaks into stones and comes down. The motion was worked out once by a rigid-body solver (fall_sim.mjs) and is
   only played back here. The delivered half is cut along the same cracks when the page loads, so it looks whole until the moment it breaks,
   and the pieces keep its stone and its baked light. All pieces of one part are one draw (a rigid skin with a bone for each piece). */
type Piece = { of: string; c: number[]; poly?: number[][]; z?: number[]; t: number };
type Data = { fps: number; frames: number; arch: { arches: [number, number][]; spring: number; bed: number; half: number; river: number }; pieces: Piece[]; hits: number[][] };
/** a knock on rock, or a splash (wet): where, in the frame of the bridge, and how big a stone in metres */
export type Hit = (at: THREE.Vector3, size: number, wet: boolean) => void;
const BITS = 420, LATE = 26; // small stones that come away, the last of them from the torn edge that stays
const W = 14; // numbers in a corner while cutting: place 3, normal 3, picture 2, light 2, colour 4

export class Fall {
  /** put this where the bridge stands, in its frame */ root = new THREE.Group(); /** seconds since it broke, below 0 while it stands */ t = -1;
  private bones: Float32Array; private skel: THREE.Skeleton; private whole: { o: THREE.Object3D; i: number }[] = []; private hide: THREE.Object3D[] = []; private bits: THREE.InstancedMesh; private bitAt: number[][] = []; private hit = 0; private ring: THREE.InstancedMesh | null = null; private at: number[][] = [];
  private constructor(private J: Data, private B: ArrayBuffer) {
    const n = J.pieces.length, one = new THREE.Bone(); this.skel = new THREE.Skeleton(new Array(n).fill(one), new Array(n).fill(new THREE.Matrix4())); this.skel.computeBoneTexture(); this.bones = this.skel.boneMatrices as Float32Array; this.skel.update = () => { }; this.root.visible = false;
    // small stuff that comes away at the cracks
    const g = new THREE.IcosahedronGeometry(1, 0), p = g.getAttribute('position'); for (let i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i) * 0.9, p.getY(i) * 0.55, p.getZ(i) * 0.7); g.computeVertexNormals();
    this.bits = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ color: 0x8d8271, roughness: 0.95 }), BITS); this.bits.frustumCulled = false; this.bits.castShadow = true; this.root.add(this.bits); const S = J.pieces.filter((q) => q.poly && q.of === 'stone' && q.t >= 0), R = (a: number, k: number) => { const s = Math.sin(a * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); };
    for (let i = 0; i < BITS; i++) { const q = S[(i * 37) % S.length], e = q.poly![i % q.poly!.length]; if (i >= BITS - LATE) { this.bitAt.push([54.6 + R(i, 1), -0.2 - R(i, 2) * 1.5, (R(i, 3) - 0.5) * 7.6, 0.5 + R(i, 4), 0, 0, 0.9 + R(i, 5) ** 2 * 6, 0.05 + R(i, 6) ** 2 * 0.22, R(i, 7) * 9]); continue; } this.bitAt.push([Math.min(109, Math.max(55, e[0])), Math.max(J.arch.bed, Math.min(0, e[1])), (R(i, 1) - 0.5) * 8.6, (R(i, 2) - 0.5) * 5, R(i, 3) * 3.5, (R(i, 4) - 0.5) * 6, q.t + R(i, 5) * 0.7, 0.05 + R(i, 6) ** 3 * 0.3, R(i, 7) * 9]); }
  }
  static async load(dir: string) { const [j, b] = await Promise.all([fetch(dir + 'fall.json').then((r) => r.json()), fetch(dir + 'fall.bin').then((r) => r.arrayBuffer())]); return new Fall(j as Data, b); }

  /** `half`: the node bridge_55_110 with its arches; `wagon`, `engine`, `tender`: nodes of the train; `torn`: broken_near, whose torn stone the cracks show.
      Call it once everything stands in its place and `frame` (the bridge's own frame) holds them all */
  cut(frame: THREE.Object3D, half: THREE.Object3D, wagon: THREE.Object3D, engine: THREE.Object3D, tender: THREE.Object3D, torn: THREE.Object3D) {
    frame.updateMatrixWorld(true); const inv = frame.matrixWorld.clone().invert(), P = this.J.pieces, seen = (o: THREE.Object3D) => { const l: THREE.Mesh[] = []; (function go(q: THREE.Object3D) { if (!q.visible) return; if ((q as THREE.Mesh).isMesh) l.push(q as THREE.Mesh); q.children.forEach(go); })(o); return l; };
    for (const [o, of] of [[half, 'stone'], [wagon, 'wagon_d']] as const) { const list = P.map((p, i) => ({ p, i })).filter((q) => q.p.of === of), by = new Map<THREE.Material, { v: number[]; b: number[] }>(); for (const m of seen(o)) { const mat = m.material as THREE.Material; if (!by.has(mat)) by.set(mat, { v: [], b: [] }); this.slice(m, inv, list, by.get(mat)!); } if (of === 'stone') { const m = seen2(torn); if (m) { const mat = m.material as THREE.Material; if (!by.has(mat)) by.set(mat, { v: [], b: [] }); this.caps(m, inv, list, by.get(mat)!); } } for (const [mat, d] of by) this.skin(mat, d, of === 'wagon_d'); this.hide.push(o); }
    for (const [o, of] of [[engine, 'engine'], [tender, 'tender']] as const) { const i = P.findIndex((p) => p.of === of); this.whole.push({ o, i }); } this.pose(0);
  }
  private skin(mat: THREE.Material, d: { v: number[]; b: number[] }, both: boolean) {
    const n = d.b.length, at = (o: number, k: number) => { const a = new Float32Array(n * k); for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) a[i * k + j] = d.v[i * W + o + j]; return a; }, g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(at(0, 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(Int8Array.from(at(3, 3), (v) => Math.round(v * 127)), 3, true)); g.setAttribute('uv', new THREE.BufferAttribute(at(6, 2), 2)); g.setAttribute('uv1', new THREE.BufferAttribute(at(8, 2), 2)); g.setAttribute('color', new THREE.BufferAttribute(Uint8Array.from(at(10, 4), (v) => Math.round(v * 255)), 4, true));
    const si = new Uint16Array(n * 4), sw = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { si[i * 4] = d.b[i]; sw[i * 4] = 255; } g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4, true));
    let m = mat; if (both) { m = mat.clone(); m.onBeforeCompile = mat.onBeforeCompile; m.customProgramCacheKey = mat.customProgramCacheKey; m.side = THREE.DoubleSide; } const o = new THREE.SkinnedMesh(g, m); o.bindMode = THREE.DetachedBindMode; o.bind(this.skel, new THREE.Matrix4()); o.frustumCulled = false; o.castShadow = o.receiveShadow = true; this.root.add(o);
  }
  /** cut every triangle along the cracks */
  private slice(m: THREE.Mesh, inv: THREE.Matrix4, list: { p: Piece; i: number }[], out: { v: number[]; b: number[] }) {
    const g = m.geometry, A = ['position', 'normal', 'uv', 'uv1', 'color'].map((n) => g.getAttribute(n)), M = inv.clone().multiply(m.matrixWorld), N = new THREE.Matrix3().getNormalMatrix(M), v = new THREE.Vector3(), n = A[0].count, V: number[][] = [];
    for (let i = 0; i < n; i++) { const a: number[] = []; v.fromBufferAttribute(A[0], i).applyMatrix4(M); a.push(v.x, v.y, v.z); v.fromBufferAttribute(A[1], i).applyMatrix3(N).normalize(); a.push(v.x, v.y, v.z, A[2].getX(i), A[2].getY(i), A[3].getX(i), A[3].getY(i)); if (A[4]) a.push(A[4].getX(i), A[4].getY(i), A[4].getZ(i), A[4].getW(i)); else a.push(1, 1, 1, 1); V.push(a); }
    const box = list.map(({ p }) => { const x = p.poly!.map((q) => q[0]), y = p.poly!.map((q) => q[1]); return [Math.min(...x), Math.max(...x), Math.min(...y), Math.max(...y), p.z![0], p.z![1]]; }), planes = list.map(({ p }) => { const o: number[][] = [], q = p.poly!; let s = 0; for (let i = 0; i < q.length; i++) { const a = q[i], b = q[(i + 1) % q.length]; s += a[0] * b[1] - b[0] * a[1]; } for (let i = 0; i < q.length; i++) { const a = q[i], b = q[(i + 1) % q.length], nx = (b[1] - a[1]) * Math.sign(s), ny = -(b[0] - a[0]) * Math.sign(s); o.push([nx, ny, 0, nx * a[0] + ny * a[1]]); } o.push([0, 0, 1, p.z![1]], [0, 0, -1, -p.z![0]]); return o; });
    const ix = g.index!, T = ix.count; for (let t = 0; t < T; t += 3) {
      const a = V[ix.getX(t)], b = V[ix.getX(t + 1)], c = V[ix.getX(t + 2)], lo = [0, 1, 2].map((k) => Math.min(a[k], b[k], c[k])), hi = [0, 1, 2].map((k) => Math.max(a[k], b[k], c[k]));
      for (let q = 0; q < list.length; q++) {
        const x = box[q]; if (hi[0] < x[0] || lo[0] > x[1] || hi[1] < x[2] || lo[1] > x[3] || hi[2] < x[4] || lo[2] > x[5]) continue; let P = [a, b, c];
        for (const [nx, ny, nz, d] of planes[q]) { const D = P.map((p) => p[0] * nx + p[1] * ny + p[2] * nz - d); if (D.every((e) => e <= 0)) continue; const o: number[][] = []; for (let i = 0; i < P.length; i++) { const j = (i + 1) % P.length, e = D[i], f = D[j]; if (e <= 0) o.push(P[i]); if (e * f < 0) { const k = e / (e - f), A0 = P[i], B0 = P[j]; o.push(A0.map((w, h) => h === 13 ? w : w + (B0[h] - w) * k)); } } P = o; if (P.length < 3) break; }
        const c0 = list[q].p.c; for (let i = 1; i + 1 < P.length; i++) for (const p of [P[0], P[i], P[i + 1]]) { out.v.push(p[0] - c0[0], p[1] - c0[1], p[2] - c0[2], ...p.slice(3)); out.b.push(list[q].i); }
      }
    }
  }
  /** the torn faces inside: rough stone wherever a crack runs through the masonry */
  private caps(torn: THREE.Mesh, inv: THREE.Matrix4, list: { p: Piece; i: number }[], out: { v: number[]; b: number[] }) {
    void inv; const { arches, spring, bed, half } = this.J.arch, /* below the spring the last half pier belongs to the cliff, the foot at 55 to the thick pier that stands */ solid = (x: number, y: number) => { if (y > 0.01 || y < bed || x < 55 || x > 110) return false; if (y < spring && (x > 105 || x < 60)) return false; return arches.every(([c, r]) => { const d = Math.abs(x - c); return y < spring ? d > r - 1.15 * Math.min(1, (spring - y) / 35) : d * d + (y - spring) ** 2 > r * r; }); };
    // layer and light of the torn stone: the most common layer of broken_near, and the middle one of its light
    const g = torn.geometry, C = g.getAttribute('color'), L = g.getAttribute('uv1'), n = C.count, lay = new Map<number, number>(); for (let i = 0; i < n; i++) lay.set(C.getW(i), (lay.get(C.getW(i)) ?? 0) + 1); const w = [...lay].sort((a, b) => b[1] - a[1])[0][0], own: number[] = []; for (let i = 0; i < n; i++) if (C.getW(i) === w) own.push(i); void L;
    const wob = (x: number, y: number, z: number) => Math.sin(x * 2.1 + y * 3.3 + z * 1.7) * 0.24 + Math.sin(x * 5.3 - y * 4.1 + z * 6.1) * 0.15;
    for (const { p, i } of list) {
      const q = p.poly!, z0 = Math.max(p.z![0], -half + 0.02), z1 = Math.min(p.z![1], half - 0.02), put = (P: number[][], N: number[]) => { const li = own[(i * 7) % own.length], u = [L.getX(li), L.getY(li)], c = [C.getX(li), C.getY(li), C.getZ(li)]; for (const e of P) { const a = Math.abs(N[0]) > Math.abs(N[1]) ? e[1] : e[0]; out.v.push(e[0] - p.c[0], e[1] - p.c[1], e[2] - p.c[2], ...N, (Math.abs(N[2]) > 0.7 ? e[0] : e[2]) * 0.5, (Math.abs(N[2]) > 0.7 ? e[1] : a) * 0.5, u[0], u[1], ...c, w); out.b.push(i); } };
      let s = 0; for (let k = 0; k < q.length; k++) { const a = q[k], b = q[(k + 1) % q.length]; s += a[0] * b[1] - b[0] * a[1]; } const sg = Math.sign(s);
      const quad = (A: number[], B: number[], C0: number[], D: number[], n0: number[]) => { for (const [a, b, c] of [[A, B, C0], [A, C0, D]]) { const e = b.map((v, k) => v - a[k]), f = c.map((v, k) => v - a[k]); let N = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]]; const l = Math.hypot(...N) || 1; N = N.map((v) => v / l); if (N[0] * n0[0] + N[1] * n0[1] + N[2] * n0[2] < 0) put([a, c, b], N.map((v) => -v)); else put([a, b, c], N); } };
      for (let k = 0; k < q.length; k++) {
        const a = q[k], b = q[(k + 1) % q.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l < 0.2) continue; const nx = (b[1] - a[1]) / l * sg, ny = -(b[0] - a[0]) / l * sg, K = Math.max(1, Math.round(l / 0.9)), Z = Math.max(1, Math.round((z1 - z0) / 1.3)), flip = nx + ny * 0.37 < 0 ? -1 : 1;
        const at = (u: number, v: number) => { const x = a[0] + (b[0] - a[0]) * u / K, y = a[1] + (b[1] - a[1]) * u / K, z = z0 + (z1 - z0) * v / Z, e = Math.abs(z) > half - 0.1 ? 0 : wob(x, y, z) * flip; return [x + nx * e, y + ny * e, z]; };
        for (let u = 0; u < K; u++) { const f = (u + 0.5) / K; if (!solid(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)) continue; for (let v = 0; v < Z; v++) quad(at(u, v), at(u + 1, v), at(u + 1, v + 1), at(u, v + 1), [nx, ny, 0]); }
      }
      for (const [z, d] of [[z0, -1], [z1, 1]]) { if (Math.abs(z) > half - 0.1) continue; const m = [q.reduce((e, v) => e + v[0], 0) / q.length, q.reduce((e, v) => e + v[1], 0) / q.length]; for (let k = 0; k < q.length; k++) { const a = q[k], b = q[(k + 1) % q.length], h = (u: number[], v: number[]) => [(u[0] + v[0]) / 2, (u[1] + v[1]) / 2], ma = h(m, a), mb = h(m, b), ab = h(a, b); for (const t of [[m, ma, mb], [ma, a, ab], [ma, ab, mb], [mb, ab, b]]) if (t.every((e) => solid(m[0] + (e[0] - m[0]) * 0.93, m[1] + (e[1] - m[1]) * 0.93))) { const T = t.map((e) => [e[0], Math.min(0, e[1]), z + (e === a || e === b ? 0 : wob(e[0], e[1], z) * d)]); const o = sg * d > 0 ? T : [T[0], T[2], T[1]]; put(o, [0, 0, d]); } } }
    }
  }
  /** it breaks */ start() { this.t = 0; this.hit = 0; this.show(); }
  /** it has fallen long ago */ end() { this.t = this.J.frames / this.J.fps; this.hit = this.J.hits.length; this.show(); this.pose(this.t); for (const w of this.whole) w.o.visible = true; }
  /** it stands again */ reset() { this.t = -1; this.pose(0); this.root.visible = false; for (const o of this.hide) o.visible = true; }
  private show() { this.root.visible = true; for (const o of this.hide) o.visible = false; }
  update(dt: number, onHit?: Hit) { if (this.t < 0 || this.t > this.J.frames / this.J.fps) return; this.t += dt; this.pose(this.t); const H = this.J.hits; while (this.hit < H.length && H[this.hit][0] <= this.t) { const h = H[this.hit++]; onHit?.(new THREE.Vector3(h[1], h[2], h[3]), h[4], !!h[5]); } }
  private pose(t: number) {
    const { pieces: P, fps, frames } = this.J, D = new DataView(this.B), x = Math.min(frames - 1.001, Math.max(0, t * fps)), f = Math.floor(x), k = x - f, v = new THREE.Vector3(), w = new THREE.Vector3(), q = new THREE.Quaternion(), r = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1), m = new THREE.Matrix4();
    const read = (i: number, g: number, a: THREE.Vector3, b: THREE.Quaternion) => { const o = (i * frames + g) * 10, c = P[i].c; a.set(D.getInt16(o, true) / 256 + c[0], D.getInt16(o + 2, true) / 256 + c[1], D.getInt16(o + 4, true) / 256 + c[2]); b.set(D.getInt8(o + 6), D.getInt8(o + 7), D.getInt8(o + 8), D.getInt8(o + 9)).normalize(); };
    P.forEach((_, i) => { read(i, f, v, q); read(i, f + 1, w, r); m.compose(v.lerp(w, k), q.slerp(r, k), one); m.toArray(this.bones, i * 16); }); this.skel.boneTexture!.needsUpdate = true;
    if (this.t >= 0) for (const { o, i } of this.whole) { read(i, f, v, q); read(i, f + 1, w, r); v.lerp(w, k); q.slerp(r, k); o.userData.from ??= o.position.clone(); const c = P[i].c, d = (o.userData.from as THREE.Vector3).clone().sub(new THREE.Vector3(c[0], c[1], c[2])).applyQuaternion(q); o.position.copy(v).add(d); o.quaternion.copy(q); } else for (const { o } of this.whole) if (o.userData.from) { o.position.copy(o.userData.from as THREE.Vector3); o.quaternion.identity(); }
    this.bitAt.forEach((b, i) => { const s = t - b[6], y = b[1] + b[4] * s - 4.9 * s * s, on = s > 0 && y > -44.6; m.compose(v.set(b[0] + b[3] * s, y, b[2] + b[5] * s), q.setFromAxisAngle(w.set(0.6, 0.3, 0.74), b[8] + s * 5), one.setScalar(on ? b[7] : 0.0001)); this.bits.setMatrixAt(i, m); }); this.bits.instanceMatrix.needsUpdate = true;
    this.foam(t);
  }
  /** white water round every stone that breaks the river's face */
  private foam(t: number) {
    const { pieces: P, frames, hits, arch } = this.J, D = new DataView(this.B), river = arch.river; if (!this.ring) {
      const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d')!, R = (a: number) => { const s = Math.sin(a * 127.1) * 43758.5453; return s - Math.floor(s); }; for (let i = 0; i < 420; i++) { const a = R(i) * 6.283, d = 22 + R(i + 0.3) ** 1.6 * 40, e = 2 + R(i + 0.6) * 5; g.fillStyle = `rgba(255,255,255,${0.10 + 0.28 * R(i + 0.9) * (1 - (d - 22) / 42)})`; g.beginPath(); g.ellipse(64 + Math.cos(a) * d, 64 + Math.sin(a) * d, e * 1.6, e * 0.7, a + 1.57, 0, 7); g.fill(); }
      const m = new THREE.CanvasTexture(c); m.colorSpace = THREE.SRGBColorSpace; const q = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2); this.at = []; P.forEach((p, i) => { const o = (i * frames + frames - 1) * 10, y = D.getInt16(o + 2, true) / 256 + p.c[1], x = D.getInt16(o, true) / 256 + p.c[0], z = D.getInt16(o + 4, true) / 256 + p.c[2]; if (p.poly && p.of === 'stone' && y > river - 1.9 && y < river + 2.5) { let from = 9; for (const h of hits) if (h[5] && Math.hypot(h[1] - x, h[3] - z) < 5 && h[0] < from) from = h[0]; this.at.push([x, z, 3.4 + ((i * 37) % 10) * 0.22, from]); } });
      this.ring = new THREE.InstancedMesh(q, new THREE.MeshBasicMaterial({ map: m, color: 0xb9b6a8, transparent: true, depthWrite: false }), Math.max(1, this.at.length)); this.ring.frustumCulled = false; this.root.add(this.ring);
    }
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0); this.at.forEach(([x, z, s, from], i) => { const k = Math.min(1, Math.max(0, (t - from) / 1.2)), w = s * (0.3 + 0.7 * k) * (1 + 0.05 * Math.sin(t * 1.7 + i)); m.compose(new THREE.Vector3(x, river + 0.05 + i * 0.0015, z + 0.5), q.setFromAxisAngle(up, i * 2.4), new THREE.Vector3(k > 0 ? w : 0.0001, 1, k > 0 ? w * 1.25 : 0.0001)); this.ring!.setMatrixAt(i, m); }); this.ring.instanceMatrix.needsUpdate = true;
  }
}
function seen2(o: THREE.Object3D): THREE.Mesh | null { let m: THREE.Mesh | null = null; o.traverse((q) => { if (!m && (q as THREE.Mesh).isMesh) m = q as THREE.Mesh; }); return m; }
