import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { rng } from './sim.ts';
type V = [number, number, number];
const col = (g: THREE.BufferGeometry, c: number, part = 0) => { let n = g.index ? g.toNonIndexed() : g; n.deleteAttribute('uv'); const k = n.attributes.position.count, C = new THREE.Color(c), a = new Float32Array(k * 3), p = new Float32Array(k).fill(part); for (let i = 0; i < k; i++) { a[i * 3] = C.r; a[i * 3 + 1] = C.g; a[i * 3 + 2] = C.b; } n.setAttribute('color', new THREE.BufferAttribute(a, 3)); n.setAttribute('part', new THREE.BufferAttribute(p, 1)); return n; };
export const box = (w: number, h: number, d: number, x: number, y: number, z: number, c: number, part = 0, rx = 0, ry = 0, rz = 0) => { const g = new THREE.BoxGeometry(w, h, d); g.rotateX(rx); g.rotateY(ry); g.rotateZ(rz); g.translate(x, y, z); return col(g, c, part); };
export const limb = (a: V, b: V, r1: number, r2: number, c: number, part = 0, seg = 6) => { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), L = d.length(); const g = new THREE.CylinderGeometry(r2, r1, L, seg, 1); g.translate(0, L / 2, 0); g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize())); g.translate(...a); return col(g, c, part); };
const ball = (r: number, x: number, y: number, z: number, c: number, sy = 1, part = 0) => { const g = new THREE.IcosahedronGeometry(r, 1); g.scale(1, sy, 1); g.translate(x, y, z); return col(g, c, part); };
const merge = (a: THREE.BufferGeometry[]) => { const g = mergeGeometries(a)!; g.computeVertexNormals(); return g; };

// ---- the rider: two poses with the same parts, blended as a morph
export function rider() {
  const make = (cut: number) => {
    const c = cut, coat = 0x1c2433, dark = 0x0d1016, red = 0xb3171c, steel = 0xcfe4f5, skin = 0x22262e; const g: THREE.BufferGeometry[] = [];
    const hip: V = [0, 0.74 - 0.1 * c, 0.30 + 0.05 * c], chest: V = [0, 1.12 + 0.02 * c, -0.10 - 0.05 * c], neck: V = [0, 1.27 + 0.03 * c, -0.22 - 0.08 * c];
    for (const s of [-1, 1]) {
      const f: V = [s * (0.2 + 0.14 * c), 0.16, s * 0.12 * c], kn: V = [s * (0.23 + 0.13 * c), 0.52, -0.22 + s * 0.08 * c];
      g.push(box(0.12, 0.035, 1.95, f[0], 0.035, f[2] - 0.05, red), box(0.12, 0.03, 0.3, f[0], 0.1, f[2] - 1.08, red, 0, 0.45));
      g.push(limb([f[0], 0.03, f[2] + 0.06], [f[0], 0.32, f[2]], 0.12, 0.1, dark), limb([f[0], 0.3, f[2]], kn, 0.09, 0.105, coat), limb(kn, [s * 0.13, hip[1], hip[2]], 0.115, 0.15, coat));
      const sh: V = [s * 0.25, chest[1] + 0.06, chest[2]], el: V = c ? [s * 0.62, 0.92, 0.16] : [s * 0.36, 0.86, -0.02], ha: V = c ? [s * 0.92, 0.66, 0.36] : [s * 0.31, 0.78, -0.36];
      g.push(limb(sh, el, 0.1, 0.085, coat), limb(el, ha, 0.085, 0.065, coat), ball(0.085, ...ha, dark));
      // the blades: long, curved, trailing in the snow
      const tip: V = c ? [s * 1.42, -0.32, 1.15] : [s * 0.62, 1.05, 1.12], mid: V = c ? [s * 1.22, 0.18, 0.62] : [s * 0.46, 0.92, 0.42];
      g.push(limb(ha, mid, 0.035, 0.05, dark), limb(mid, tip, 0.12, 0.02, steel, 1, 4));
    }
    g.push(limb(hip, chest, 0.2, 0.25, coat, 0, 8), limb(chest, neck, 0.25, 0.12, coat, 0, 8), box(0.34, 0.46, 0.2, 0, 1.06, 0.2 - 0.05 * c, 0x3a2f28, 0, -0.62), box(0.4, 0.1, 0.13, 0, 1.24, 0.13 - 0.05 * c, 0x6e6a5c, 0, -0.62));
    g.push(ball(0.165, 0, neck[1] + 0.16, neck[2] - 0.05, 0xe9ecef, 1.08), box(0.3, 0.09, 0.2, 0, neck[1] + 0.16, neck[2] - 0.13, skin), limb([0, neck[1] - 0.03, neck[2] + 0.02], [0, neck[1] + 0.07, neck[2]], 0.15, 0.13, red, 0, 8));
    return merge(g);
  };
  const a = make(0), b = make(1); a.morphAttributes.position = [b.attributes.position]; a.morphAttributes.normal = [b.attributes.normal]; return a;
}
export function soldier() {
  const coat = 0x23262b, dk = 0x101215, pack = 0x4a4436, red = 0x7d1a16; return merge([
    limb([-0.13, 0, 0.02], [-0.11, 0.86, 0], 0.1, 0.14, dk, 1, 4), limb([0.13, 0, -0.02], [0.11, 0.86, 0], 0.1, 0.14, dk, 2, 4),
    limb([0, 0.68, 0], [0, 1.46, 0.05], 0.29, 0.22, coat, 0, 5), box(0.4, 0.52, 0.24, 0, 1.2, -0.27, pack), limb([0, 1.44, 0.07], [0, 1.8, 0.09], 0.12, 0.14, coat, 0, 5), box(0.3, 0.12, 0.32, 0, 1.76, 0.09, red),
    limb([-0.28, 1.36, 0.08], [0.02, 1.08, 0.4], 0.08, 0.07, coat, 0, 4), limb([0.28, 1.36, 0.08], [0.1, 1.12, 0.36], 0.08, 0.07, coat, 0, 4), box(0.06, 0.07, 1.0, 0.06, 1.16, 0.55, dk, 0, -0.25),
  ]); // faces +z: uphill, towards you
}
export function crawler() {
  const a = 0x2b3036, b = 0x15181c, r = 0x7d1a16, g = [box(3.0, 1.0, 5.4, 0, 1.45, 0, a), box(2.5, 0.8, 3.0, 0, 2.2, -0.6, a), box(3.02, 0.24, 1.2, 0, 1.7, 1.5, r), box(1.9, 0.8, 2.0, 0, 2.95, 0.1, b), limb([0, 3.0, 0.9], [0, 3.35, 4.1], 0.17, 0.12, b), box(0.4, 0.4, 0.5, 0, 3.36, 4.2, b), box(3.4, 0.5, 0.5, 0, 0.95, 3.0, b, 0, -0.5), box(0.1, 2.4, 0.1, -0.9, 4.0, -1.2, b), box(1.6, 0.7, 0.8, 0, 2.2, -2.5, 0x4a4436)];
  for (const s of [-1, 1]) { g.push(box(0.85, 1.1, 6.2, s * 1.75, 0.62, 0, b), box(0.95, 0.12, 6.0, s * 1.75, 1.25, 0, 0xbfcbdd)); for (let i = -2; i <= 2; i++) { const w = new THREE.CylinderGeometry(0.42, 0.42, 0.95, 7); w.rotateZ(Math.PI / 2); w.translate(s * 1.75, 0.5, i * 1.15); g.push(col(w, 0x33383f)); } }
  return merge(g);
}
export function fortHull() {
  const a = 0x2a2d33, b = 0x15171b, rust = 0x4d2f22, sn = 0xc6d2e6, lit = 0xff8a2a; const g: THREE.BufferGeometry[] = [];
  g.push(box(15, 4.5, 12, 0, 13, 0, a), box(17, 1.2, 14, 0, 10.9, 0, b), box(11, 4, 9, 0, 17, -0.5, a), box(12, 0.5, 10, 0, 19.1, -0.5, b), box(6.5, 3.4, 6, 0, 20.8, -1, a), box(7, 0.35, 6.5, 0, 22.6, -1, sn), box(15.4, 0.3, 12.3, 0, 15.35, 0, sn), box(9.5, 2.6, 1.6, 0, 12.2, 6.6, rust), box(5, 0.9, 2.2, 0, 20.9, 1.6, b));
  for (const s of [-1, 1]) { g.push(box(2.6, 6, 8, s * 8.4, 13.2, 0, a, 0, 0, 0, s * 0.12), limb([s * 4, 22, -2.8], [s * 4.4, 28.5, -3.2], 0.8, 0.6, b, 0, 8), limb([s * 4.9, 17.2, 3], [s * 5.1, 17.8, 11.5], 0.55, 0.4, b, 0, 8), box(2.4, 2, 3, s * 4.9, 17.2, 3, rust), limb([s * 6.8, 15, -4], [s * 7.1, 25, -4], 0.12, 0.06, b, 0, 4)); for (let i = -3; i <= 3; i++) g.push(box(0.9, 0.5, 0.2, s * 0 + i * 1.9, 14, 6.05, lit, 3)); for (let i = -2; i <= 2; i++) g.push(box(0.2, 0.55, 0.9, s * 7.55, 13.6, i * 2.1, lit, 3)); }
  for (let i = -2; i <= 2; i++) g.push(box(1.1, 0.45, 0.2, i * 1.8, 17.6, 4.05, lit, 3)); for (let i = 0; i < 9; i++) g.push(box(0.18, 4.4, 0.18, -7 + i * 1.75, 13, 6.12, b)); g.push(limb([0, 13.4, 6], [0, 14.6, 17], 1.25, 0.85, b, 0, 10), limb([0, 14.4, 15.4], [0, 14.7, 18], 1.25, 1.3, b, 0, 10));
  return merge(g);
}
export function fortLeg(up: boolean) { return up ? merge([limb([0, 0, 0], [0, 7.2, 0], 1.0, 1.5, 0x1b1e23, 0, 8), limb([0, 1.2, 0.9], [0, 6.4, 1.2], 0.32, 0.32, 0x4d2f22, 0, 6), ball(1.5, 0, 0, 0, 0x2f343b)]) : merge([limb([0, 0, 0], [0, 8.2, 0], 0.75, 1.15, 0x1b1e23, 0, 8), box(3.6, 0.9, 4.6, 0, 0.2, 0.2, 0x15171b), box(2.6, 1.1, 3.2, 0, 1.0, 0, 0x2a2d33)]); }

function noise3(p: THREE.Vector3, k: number) { return Math.sin(p.x * 2.1 + k) * Math.sin(p.y * 2.7 + k * 1.7) * Math.sin(p.z * 2.3 + k * 0.6); }
export function rockGeo(seed: number) { // a leaning split tooth of dark rock with snow on its shoulders
  const r = rng(seed * 31 + 5), g0 = new THREE.IcosahedronGeometry(1, 5), p = g0.attributes.position, v = new THREE.Vector3(); const planes: [THREE.Vector3, number][] = [];
  for (let i = 0; i < 15; i++) { const a = r() * 6.28, y = r() * 1.1 - 0.35; planes.push([new THREE.Vector3(Math.cos(a), y, Math.sin(a)).normalize(), 0.46 + r() * 0.3]); }
  const lx = (r() - 0.5) * 0.7, lz = 0.15 + r() * 0.35;
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).normalize(); let R = 1.05; for (const [n, d] of planes) { const c = v.dot(n); if (c > 0.05) R = Math.min(R, d / c); }
    R *= 1 + 0.10 * noise3(v.clone().multiplyScalar(2.2), seed) + 0.06 * noise3(v.clone().multiplyScalar(6), seed + 3) + 0.035 * noise3(v.clone().multiplyScalar(14), seed + 5); v.multiplyScalar(R); const y = v.y; v.y = v.y * (y > 0 ? 2.5 : 1.0); const t = Math.max(0, y); v.x = v.x * (1 - t * 0.35) + t * lx; v.z = v.z * (1 - t * 0.35) + t * lz; p.setXYZ(i, v.x, v.y, v.z); }
  g0.deleteAttribute('uv'); g0.deleteAttribute('normal'); g0.computeVertexNormals(); return g0;
}
export function plateGeo(seed: number) { // broken slab: hard wind-packed top, ragged layered blue flanks, no two sides alike
  const r = rng(seed * 17 + 3), n = 7, P: number[] = [], C: number[] = [], rings: V[][] = [[], [], [], []], cr = 4 + (r() * 2 | 0), off = r() * 6.28; const rad: number[] = [];
  for (let i = 0; i < n; i++) { const a = i / n * 6.283; let R = 1.5; for (let c = 0; c < cr; c++) { const d = Math.cos(a - (off + (c + (crk(seed, c) - 0.5) * 0.55) / cr * 6.283)); if (d > 0.1) R = Math.min(R, (0.72 + crk(seed, c + 9) * 0.26) / d); } rad.push(Math.min(1.42, R) * (0.94 + r() * 0.12)); }
  const lv = [0.5, 0.36, -0.05, -0.5], sc = [0.88, 1, 0.97, 0.72]; for (let k = 0; k < 4; k++) for (let i = 0; i < n; i++) { const a = (i + (k ? (r() - .5) * 0.25 : 0)) / n * 6.283, R = rad[i] * sc[k] * (k > 1 ? 0.92 + r() * 0.16 : 1); rings[k].push([Math.cos(a) * R, lv[k] + (r() - .5) * (k ? 0.12 : 0.05), Math.sin(a) * R]); }
  const K: V[] = [[0.86, 0.90, 0.97], [0.80, 0.87, 0.97], [0.58, 0.70, 0.89], [0.34, 0.48, 0.73]]; const tri = (a: V, b: V, c: V, x: V, y: V, z: V) => { P.push(...a, ...b, ...c); C.push(...x, ...y, ...z); };
  for (let i = 0; i < n; i++) { const j = (i + 1) % n; tri([0, 0.54, 0], rings[0][j], rings[0][i], K[0], K[0], K[0]); tri([0, -0.52, 0], rings[3][i], rings[3][j], K[3], K[3], K[3]); for (let k = 0; k < 3; k++) { tri(rings[k][i], rings[k][j], rings[k + 1][i], K[k], K[k], K[k + 1]); tri(rings[k][j], rings[k + 1][j], rings[k + 1][i], K[k], K[k + 1], K[k + 1]); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.computeVertexNormals(); return g;
}
const crk = (s: number, i: number) => { const v = Math.sin(s * 91.7 + i * 37.3 + 1.7) * 43758.5; return v - Math.floor(v); };
export function chunkGeo(seed: number) { const g = new THREE.IcosahedronGeometry(1, 0), p = g.attributes.position, m = new Map<string, number>(); for (let i = 0; i < p.count; i++) { const k = `${p.getX(i).toFixed(2)},${p.getY(i).toFixed(2)},${p.getZ(i).toFixed(2)}`; if (!m.has(k)) m.set(k, 0.68 + crk(seed, m.size) * 0.5); const s = m.get(k)!; p.setXYZ(i, p.getX(i) * s, p.getY(i) * s * 0.8, p.getZ(i) * s); } g.deleteAttribute('uv'); g.computeVertexNormals(); const c = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) c.set([0.80, 0.86, 0.96], i * 3); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); return g; }
