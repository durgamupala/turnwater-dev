import * as THREE from 'three';
/* The dark line where a thing stands on something: measured once from the things themselves when the rooms are furnished, kept as two small
   pictures seen from above (the boards, the table), and taken into the surface's own colour. No extra draws, nothing that can hover. */
interface Plan { x: number; z: number; w: number; d: number; y: number; nx: number; nz: number; tex: THREE.DataTexture }
const plan = (x: number, z: number, w: number, d: number, y: number, nx: number, nz: number): Plan => { const tex = new THREE.DataTexture(new Uint8Array(nx * nz).fill(255), nx, nz, THREE.RedFormat); tex.magFilter = tex.minFilter = THREE.LinearFilter; tex.needsUpdate = true; return { x, z, w, d, y, nx, nz, tex }; };
export const FLOORPLAN = plan(-5.9, -4.4, 11.8, 8.8, 0, 768, 573), TABLEPLAN = plan(-3.2, 0.3, 2.0, 1.3, 0.7515, 512, 332);
const uRoom = { value: new THREE.Matrix4() };
/** `m` (boards or tablecloth) takes the shade of what stands on it */
export function standing<T extends THREE.Material>(m: T, p: Plan): T {
  const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey.bind(m);
  m.onBeforeCompile = (s, r) => { was(s, r); s.uniforms.tStand = { value: p.tex }; s.uniforms.uStand = { value: new THREE.Vector4(p.x, p.z, 1 / p.w, 1 / p.d) }; s.uniforms.uRoom = uRoom;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform mat4 uRoom; varying vec3 vStand;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvStand = (uRoom * modelMatrix * vec4(position, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tStand; uniform vec4 uStand; varying vec3 vStand;').replace('#include <color_fragment>', `#include <color_fragment>\nif (vStand.y > ${(p.y - 0.004).toFixed(4)}) diffuseColor.rgb *= texture2D(tStand, (vStand.xz - uStand.xy) * uStand.zw).r;`); };
  m.customProgramCacheKey = () => key() + 'stand' + p.nx; return m;
}
/** a soft edge: three runs of a plain average along the rows and the columns */
function soften(a: Float32Array, b: Float32Array, nx: number, nz: number, r: number) {
  const run = (s: Float32Array, o: Float32Array, n: number, m: number, step: number, line: number) => { for (let j = 0; j < m; j++) { let q = 0; const at = (i: number) => s[j * line + Math.min(n - 1, Math.max(0, i)) * step]; for (let i = -r; i <= r; i++) q += at(i); for (let i = 0; i < n; i++) { o[j * line + i * step] = q / (2 * r + 1); q += at(i + r + 1) - at(i - r); } } };
  for (let k = 0; k < 2; k++) { run(a, b, nx, nz, 1, nx); run(b, a, nz, nx, nx, 1); } return a;
}
const V = () => new THREE.Vector3();
/** measures the furnished rooms. `skip`: what is carried away, and what swings */
export function measure(root: THREE.Object3D, skip: RegExp) {
  root.updateMatrixWorld(true); uRoom.value.copy(root.matrixWorld).invert(); const box = new THREE.Box3(), M = new THREE.Matrix4(), P = [V(), V(), V()];
  for (const p of [FLOORPLAN, TABLEPLAN]) {
    const floor = p === FLOORPLAN, { nx, nz } = p, px = nx / p.w, pz = nz / p.d, layer = () => new Uint8Array(nx * nz), tight = layer(), wide = layer(), over = layer(), y0 = p.y + 0.0015, near = p.y + (floor ? 0.025 : 0.006), mid = p.y + (floor ? 0.2 : 0.03), top = floor ? 0.8 : 0.09, X = [0, 0, 0], Z = [0, 0, 0];
    /** a filled triangle, seen from above */ const fill = (o: Uint8Array, o2: Uint8Array | null = null) => {
      const u0 = Math.max(0, Math.ceil(Math.min(X[0], X[1], X[2]) - 0.5)), u1 = Math.min(nx - 1, Math.floor(Math.max(X[0], X[1], X[2]) + 0.5)), v0 = Math.max(0, Math.ceil(Math.min(Z[0], Z[1], Z[2]) - 0.5)), v1 = Math.min(nz - 1, Math.floor(Math.max(Z[0], Z[1], Z[2]) + 0.5)), s = Math.sign((X[1] - X[0]) * (Z[2] - Z[0]) - (Z[1] - Z[0]) * (X[2] - X[0])); if (!s) return;
      for (let v = v0; v <= v1; v++) for (let u = u0; u <= u1; u++) { let inn = true; for (let k = 0; k < 3 && inn; k++) { const j = (k + 1) % 3; inn = s * ((X[j] - X[k]) * (v + 0.5 - Z[k]) - (Z[j] - Z[k]) * (u + 0.5 - X[k])) >= 0; } if (inn) { o[v * nx + u] = 255; if (o2) o2[v * nx + u] = 255; } } };
    /** where the triangle goes through the height h, as a line `r` points wide */ const slice = (h: number, r: number, o: Uint8Array, o2: Uint8Array | null = null) => { let n = 0, ax = 0, az = 0, bx = 0, bz = 0; for (let i = 0; i < 3; i++) { const a = P[i], j = (i + 1) % 3, b = P[j]; if ((a.y > h) === (b.y > h)) continue; const k = (h - a.y) / (b.y - a.y); ax = bx; az = bz; bx = X[i] + (X[j] - X[i]) * k; bz = Z[i] + (Z[j] - Z[i]) * k; n++; } if (n < 2) return;
      const m = Math.ceil(Math.hypot(bx - ax, bz - az)) + 1; for (let i = 0; i <= m; i++) { const u = Math.floor(ax + (bx - ax) * i / m), v = Math.floor(az + (bz - az) * i / m); for (let q = -r; q <= r; q++) for (let w = -r; w <= r; w++) if (u + w >= 0 && u + w < nx && v + q >= 0 && v + q < nz) { o[(v + q) * nx + u + w] = 255; if (o2) o2[(v + q) * nx + u + w] = 255; } } };
    root.traverse((o) => {
      const m = o as THREE.Mesh; if (!m.isMesh || (m as unknown as THREE.InstancedMesh).isInstancedMesh || (m as unknown as THREE.SkinnedMesh).isSkinnedMesh || m.name === 'shade') return; for (let q: THREE.Object3D | null = m; q && q !== root; q = q.parent) if (skip.test(q.name) || !q.visible) return; const mat = m.material as THREE.MeshStandardMaterial; if (mat.transparent || mat.colorWrite === false) return;
      M.multiplyMatrices(uRoom.value, m.matrixWorld); const g = m.geometry; if (!g.boundingBox) g.computeBoundingBox(); box.copy(g.boundingBox!).applyMatrix4(M); if (box.min.y > p.y + top || box.max.y < y0 + 0.001 || box.min.x > p.x + p.w || box.max.x < p.x || box.min.z > p.z + p.d || box.max.z < p.z) return;
      const a = g.getAttribute('position'), ix = g.index, n = ix ? ix.count : a.count;
      for (let i = 0; i + 2 < n; i += 3) {
        for (let k = 0; k < 3; k++) P[k].fromBufferAttribute(a, ix ? ix.getX(i + k) : i + k).applyMatrix4(M); const lo = Math.min(P[0].y, P[1].y, P[2].y), hi = Math.max(P[0].y, P[1].y, P[2].y); if (hi < y0 || lo > p.y + top) continue; for (let k = 0; k < 3; k++) { X[k] = (P[k].x - p.x) * px; Z[k] = (P[k].z - p.z) * pz; }
        if (hi < near) fill(tight, wide); else if (hi < mid) fill(wide, over); else if (hi < p.y + top && hi - lo < 0.5 * top) fill(over); if (lo < near && hi > near) slice(near, 1, tight, wide); if (lo < mid && hi > mid) slice(mid, floor ? 1 : 2, wide);
      }
    });
    /* one after the other in the same two sheets: this runs while the game loads, when memory is tightest */
    const d = p.tex.image.data as Uint8Array, f = new Float32Array(d.length), g = new Float32Array(d.length), out = new Float32Array(d.length).fill(1);
    for (const [l, r, k, gain] of [[tight, floor ? 1 : 2, 0.62, 1.6], [wide, floor ? 4 : 8, 0.58, floor ? 1.6 : 1.9], [over, floor ? 11 : 14, 0.42, 1]] as const) { for (let i = 0; i < f.length; i++) f[i] = l[i] / 255; soften(f, g, nx, nz, r); for (let i = 0; i < f.length; i++) out[i] *= 1 - k * Math.min(1, f[i] * gain); }
    for (let i = 0; i < d.length; i++) d[i] = Math.round(255 * out[i]); p.tex.needsUpdate = true;
  }
}
