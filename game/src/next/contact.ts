import * as THREE from 'three';
/* The dark line where a thing stands on something: measured once from the things themselves when the rooms are furnished, kept as two small
   pictures seen from above (the boards, the table), and taken into the surface's own colour. No extra draws, nothing that can hover. */
interface Plan { /** from the world into the plan's own frame */ room: THREE.IUniform<THREE.Matrix4>; /** heights over it: standing on it, close to it, hanging over it; how far each softens (points), how much that counts */ near: number; mid: number; top: number; soft: [number, number, number]; gain: number; x: number; z: number; w: number; d: number; y: number; nx: number; nz: number; tex: THREE.DataTexture }
const uRoom = { value: new THREE.Matrix4() }, uYard = { value: new THREE.Matrix4() }, uShop = { value: new THREE.Matrix4() };
const plan = (room: Plan['room'], x: number, z: number, w: number, d: number, y: number, nx: number, nz: number, near: number, mid: number, top: number, soft: Plan['soft'], gain: number): Plan => { const tex = new THREE.DataTexture(new Uint8Array(nx * nz).fill(255), nx, nz, THREE.RedFormat); tex.magFilter = tex.minFilter = THREE.LinearFilter; tex.needsUpdate = true; return { room, near, mid, top, soft, gain, x, z, w, d, y, nx, nz, tex }; };
export const FLOORPLAN = plan(uRoom, -5.9, -4.4, 11.8, 8.8, 0, 768, 573, 0.025, 0.2, 0.8, [1, 4, 11], 1.6), TABLEPLAN = plan(uRoom, -3.2, 0.3, 2.0, 1.3, 0.7515, 512, 332, 0.006, 0.03, 0.09, [2, 8, 14], 1.9), YARDPLAN = plan(uYard, 2.05, 16.45, 20.5, 13.53, 0.0, 640, 422, 0.06, 0.35, 1.2, [1, 3, 8], 1.8),
  /** Bram's bakery: its floor, the kneading table, the counter (x = s, z = -w) */ SHOPPLANS = [plan(uShop, 9.6, -16.55, 6.4, 9.75, 0.30, 427, 650, 0.03, 0.25, 0.9, [1, 5, 13], 1.7), plan(uShop, 11.3, -14.9, 2.7, 1.5, 1.142, 540, 300, 0.008, 0.04, 0.10, [2, 7, 13], 1.8), plan(uShop, 10.2, -9.15, 3.7, 0.85, 1.2355, 740, 170, 0.008, 0.04, 0.12, [2, 7, 13], 1.8)];
/** `m` (boards or tablecloth) takes the shade of what stands on it */
export function standing<T extends THREE.Material>(m: T, p: Plan): T {
  const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey.bind(m);
  m.onBeforeCompile = (s, r) => { was(s, r); s.uniforms.tStand = { value: p.tex }; s.uniforms.uStand = { value: new THREE.Vector4(p.x, p.z, 1 / p.w, 1 / p.d) }; s.uniforms.uRoom = p.room;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform mat4 uRoom; varying vec3 vStand;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvStand = (uRoom * modelMatrix * vec4(position, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tStand; uniform vec4 uStand; varying vec3 vStand;').replace('#include <color_fragment>', `#include <color_fragment>\nif (vStand.y > ${(p.y - 0.004).toFixed(4)}) diffuseColor.rgb *= texture2D(tStand, (vStand.xz - uStand.xy) * uStand.zw).r;`); };
  m.customProgramCacheKey = () => key() + 'stand' + p.nx; return m;
}
/** a soft edge: three runs of a plain average along the rows and the columns */
function soften(a: Float32Array, b: Float32Array, nx: number, nz: number, r: number) {
  const run = (s: Float32Array, o: Float32Array, n: number, m: number, step: number, line: number) => { for (let j = 0; j < m; j++) { let q = 0; const at = (i: number) => s[j * line + Math.min(n - 1, Math.max(0, i)) * step]; for (let i = -r; i <= r; i++) q += at(i); for (let i = 0; i < n; i++) { o[j * line + i * step] = q / (2 * r + 1); q += at(i + r + 1) - at(i - r); } } };
  for (let k = 0; k < 2; k++) { run(a, b, nx, nz, 1, nx); run(b, a, nz, nx, nx, 1); } return a;
}
/** the plan as four numbers for a shader: left, top, 1 / width, 1 / depth */
export const frame = (p: Plan) => new THREE.Vector4(p.x, p.z, 1 / p.w, 1 / p.d);
const V = () => new THREE.Vector3();
/** measures the furnished rooms. `skip`: what is carried away, and what swings */
export function measure(root: THREE.Object3D, skip: RegExp) { root.updateMatrixWorld(true); uRoom.value.copy(root.matrixWorld).invert(); look([root], [FLOORPLAN, TABLEPLAN], skip); }
/** the same for the yard: `origin` is where its own s = 0, w = 0 lies on the ground */
export function measureYard(roots: THREE.Object3D[], origin: THREE.Vector3, skip: RegExp) { for (const r of roots) r.updateMatrixWorld(true); uYard.value.makeTranslation(-origin.x, -origin.y, -origin.z); look(roots, [YARDPLAN], skip); }
/** and for the bakery */
export function measureShop(root: THREE.Object3D, x0: number, z0: number, skip: RegExp) { root.updateMatrixWorld(true); uShop.value.makeTranslation(-x0, 0, -z0); look([root], SHOPPLANS, skip); }
function look(roots: THREE.Object3D[], plans: Plan[], skip: RegExp) {
  const box = new THREE.Box3(), M = new THREE.Matrix4(), I = new THREE.Matrix4(), P = [V(), V(), V()];
  for (const p of plans) {
    const table = p === TABLEPLAN || p === SHOPPLANS[1] || p === SHOPPLANS[2], { nx, nz } = p, px = nx / p.w, pz = nz / p.d, layer = () => new Uint8Array(nx * nz), tight = layer(), wide = layer(), over = layer(), y0 = p.y + 0.0015, near = p.y + p.near, mid = p.y + p.mid, top = p.top, X = [0, 0, 0], Z = [0, 0, 0];
    /** a filled triangle, seen from above */ const fill = (o: Uint8Array, o2: Uint8Array | null = null) => {
      const u0 = Math.max(0, Math.ceil(Math.min(X[0], X[1], X[2]) - 0.5)), u1 = Math.min(nx - 1, Math.floor(Math.max(X[0], X[1], X[2]) + 0.5)), v0 = Math.max(0, Math.ceil(Math.min(Z[0], Z[1], Z[2]) - 0.5)), v1 = Math.min(nz - 1, Math.floor(Math.max(Z[0], Z[1], Z[2]) + 0.5)), s = Math.sign((X[1] - X[0]) * (Z[2] - Z[0]) - (Z[1] - Z[0]) * (X[2] - X[0])); if (!s) return;
      for (let v = v0; v <= v1; v++) for (let u = u0; u <= u1; u++) { let inn = true; for (let k = 0; k < 3 && inn; k++) { const j = (k + 1) % 3; inn = s * ((X[j] - X[k]) * (v + 0.5 - Z[k]) - (Z[j] - Z[k]) * (u + 0.5 - X[k])) >= 0; } if (inn) { o[v * nx + u] = 255; if (o2) o2[v * nx + u] = 255; } } };
    /** where the triangle goes through the height h, as a line `r` points wide */ const slice = (h: number, r: number, o: Uint8Array, o2: Uint8Array | null = null) => { let n = 0, ax = 0, az = 0, bx = 0, bz = 0; for (let i = 0; i < 3; i++) { const a = P[i], j = (i + 1) % 3, b = P[j]; if ((a.y > h) === (b.y > h)) continue; const k = (h - a.y) / (b.y - a.y); ax = bx; az = bz; bx = X[i] + (X[j] - X[i]) * k; bz = Z[i] + (Z[j] - Z[i]) * k; n++; } if (n < 2) return;
      const m = Math.ceil(Math.hypot(bx - ax, bz - az)) + 1; for (let i = 0; i <= m; i++) { const u = Math.floor(ax + (bx - ax) * i / m), v = Math.floor(az + (bz - az) * i / m); for (let q = -r; q <= r; q++) for (let w = -r; w <= r; w++) if (u + w >= 0 && u + w < nx && v + q >= 0 && v + q < nz) { o[(v + q) * nx + u + w] = 255; if (o2) o2[(v + q) * nx + u + w] = 255; } } };
    for (const root of roots) root.traverse((o) => {
      const m = o as THREE.Mesh; if (!m.isMesh || (m as unknown as THREE.SkinnedMesh).isSkinnedMesh || m.name === 'shade') return; for (let q: THREE.Object3D | null = m; q; q = q === root ? null : q.parent) if (skip.test(q.name) || !q.visible) return; const mat = m.material as THREE.MeshStandardMaterial; if (mat.transparent || mat.colorWrite === false) return;
      const many = (m as THREE.InstancedMesh).isInstancedMesh ? m as THREE.InstancedMesh : null, g = m.geometry; for (let e = 0; e < (many ? many.count : 1); e++) { M.multiplyMatrices(p.room.value, m.matrixWorld); if (many) { many.getMatrixAt(e, I); M.multiply(I); } if (!g.boundingBox) g.computeBoundingBox(); box.copy(g.boundingBox!).applyMatrix4(M); if (box.min.y > p.y + top || box.max.y < y0 + 0.001 || box.min.x > p.x + p.w || box.max.x < p.x || box.min.z > p.z + p.d || box.max.z < p.z) continue;
      const a = g.getAttribute('position'), ix = g.index, n = ix ? ix.count : a.count;
      for (let i = 0; i + 2 < n; i += 3) {
        for (let k = 0; k < 3; k++) P[k].fromBufferAttribute(a, ix ? ix.getX(i + k) : i + k).applyMatrix4(M); const lo = Math.min(P[0].y, P[1].y, P[2].y), hi = Math.max(P[0].y, P[1].y, P[2].y); if (hi < y0 || lo > p.y + top) continue; for (let k = 0; k < 3; k++) { X[k] = (P[k].x - p.x) * px; Z[k] = (P[k].z - p.z) * pz; }
        if (hi < near) fill(tight, wide); else if (hi < mid) fill(wide, over); else if (hi < p.y + top && hi - lo < 0.5 * top) fill(over); if (lo < near && hi > near) slice(near, 1, tight, wide); if (lo < mid && hi > mid) slice(mid, table ? 2 : 1, wide);
      } }
    });
    /* one after the other in the same two sheets: this runs while the game loads, when memory is tightest */
    const d = p.tex.image.data as Uint8Array, f = new Float32Array(d.length), g = new Float32Array(d.length), out = new Float32Array(d.length).fill(1);
    for (const [l, r, k, gain] of [[tight, p.soft[0], 0.62, 1.6], [wide, p.soft[1], 0.58, p.gain], [over, p.soft[2], 0.42, 1]] as const) { for (let i = 0; i < f.length; i++) f[i] = l[i] / 255; soften(f, g, nx, nz, r); for (let i = 0; i < f.length; i++) out[i] *= 1 - k * Math.min(1, f[i] * gain); }
    for (let i = 0; i < d.length; i++) d[i] = Math.round(255 * out[i]); p.tex.needsUpdate = true;
  }
}
