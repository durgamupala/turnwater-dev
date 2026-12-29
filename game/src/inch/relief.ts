import * as THREE from 'three';
/* How high the drawn ground really lies: a road has a crown and a gutter. Read once from the ground's own triangles into a grid of 10 cm, so that every foot stands on what you see. */
const STEP = 0.1, GROUND = /^(ground|\w+_ground)$/, NOT = /^(shell|thing|glass|flame)_ground$/;
export type Relief = (x: number, z: number) => number | null;
export function relief(roots: THREE.Object3D[], [x0, x1, z0, z1]: [number, number, number, number]): Relief {
  const w = Math.ceil((x1 - x0) / STEP), d = Math.ceil((z1 - z0) / STEP), H = new Float32Array((w + 1) * (d + 1)).fill(NaN), v = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()], M = new THREE.Matrix4(), I = new THREE.Matrix4();
  for (const root of roots) { root.updateMatrixWorld(true); I.copy(root.matrixWorld).invert(); root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh || !GROUND.test(m.name) || NOT.test(m.name)) return; const P = m.geometry.getAttribute('position'), X = m.geometry.index, n = X ? X.count : P.count; M.multiplyMatrices(I, m.matrixWorld);
    for (let i = 0; i < n; i += 3) {
      for (let k = 0; k < 3; k++) v[k].fromBufferAttribute(P, X ? X.getX(i + k) : i + k).applyMatrix4(M); const [a, b, c] = v; if (Math.max(a.y, b.y, c.y) > 0.3 || Math.min(a.y, b.y, c.y) < -0.12) continue;
      const D = (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z); if (Math.abs(D) < 1e-7) continue; const i0 = Math.max(0, Math.ceil((Math.min(a.x, b.x, c.x) - x0) / STEP)), i1 = Math.min(w, Math.floor((Math.max(a.x, b.x, c.x) - x0) / STEP)), j0 = Math.max(0, Math.ceil((Math.min(a.z, b.z, c.z) - z0) / STEP)), j1 = Math.min(d, Math.floor((Math.max(a.z, b.z, c.z) - z0) / STEP));
      for (let j = j0; j <= j1; j++) for (let q = i0; q <= i1; q++) { const x = x0 + q * STEP, z = z0 + j * STEP, s = ((b.z - c.z) * (x - c.x) + (c.x - b.x) * (z - c.z)) / D, t = ((c.z - a.z) * (x - c.x) + (a.x - c.x) * (z - c.z)) / D; if (s < -1e-6 || t < -1e-6 || s + t > 1 + 1e-6) continue; const y = s * a.y + t * b.y + (1 - s - t) * c.y, at = j * (w + 1) + q; if (!(H[at] >= y)) H[at] = y; }
    } }); }
  return (x, z) => { const u = (x - x0) / STEP, t = (z - z0) / STEP, i = Math.floor(u), j = Math.floor(t); if (i < 0 || j < 0 || i >= w || j >= d) return null; const a = u - i, b = t - j, k = j * (w + 1) + i, y = (H[k] * (1 - a) + H[k + 1] * a) * (1 - b) + (H[k + w + 1] * (1 - a) + H[k + w + 2] * a) * b; return Number.isNaN(y) ? null : y; };
}
