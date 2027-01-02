import * as THREE from 'three';
/* Cloth that hangs: curtains with folds and coats on hooks. Each round its own top middle, looking along +z. */
const wave = (x: number, k: number) => Math.sin(x) + 0.35 * Math.sin(x * 2.3 + k * 1.7);
export function curtain(w: number, h: number, k: number) {
  const n = 22, m = 6, q = new THREE.PlaneGeometry(w, h, n, m), P = q.getAttribute('position');
  for (let i = 0; i < P.count; i++) { const x = P.getX(i), t = 0.5 - P.getY(i) / h, open = 0.8 + 0.2 * t; P.setXYZ(i, x * open, -t * h - 0.006 * Math.cos(x * 60), 0.02 + 0.011 * wave((x / w) * 24 + 0.3 * Math.sin(t * 4 + k), k) * (0.75 + 0.5 * t)); }
  q.computeVertexNormals(); return q.toNonIndexed();
}
/** a greatcoat on its hook: shoulders, sleeves, folds down to the hem. 0.84 long */
export function coat(k: number) {
  const L: THREE.BufferGeometry[] = [], tube = (path: [number, number, number, number, number][], n: number, fold: number) => { const q = new THREE.CylinderGeometry(1, 1, 1, n, (path.length - 1) * 3, false), P = q.getAttribute('position'); for (let i = 0; i < P.count; i++) { const t = (0.5 - P.getY(i)) * (path.length - 1), j = Math.min(path.length - 2, Math.floor(t)), f = t - j, s = f * f * (3 - 2 * f), m = (a: number) => path[j][a] + (path[j + 1][a] - path[j][a]) * s, an = Math.atan2(P.getZ(i), P.getX(i)), r = Math.hypot(P.getX(i), P.getZ(i)) * (1 + fold * Math.min(1, t / 2) * Math.sin(an * 7 + k)); P.setXYZ(i, m(0) + Math.cos(an) * r * m(3), path[j][1] + (path[j + 1][1] - path[j][1]) * f, m(2) + Math.sin(an) * r * m(4)); } q.computeVertexNormals(); L.push(q.toNonIndexed()); };
  tube([[0, 0, 0.06, 0.03, 0.025], [0, -0.05, 0.065, 0.075, 0.05], [0, -0.12, 0.065, 0.16, 0.058], [0, -0.4, 0.06, 0.135, 0.056], [0, -0.84, 0.065, 0.175, 0.06]], 26, 0.11);
  for (const e of [-1, 1]) tube([[e * 0.135, -0.1, 0.065, 0.04, 0.045], [e * 0.175, -0.2, 0.07, 0.048, 0.05], [e * 0.185, -0.42, 0.075, 0.042, 0.045], [e * 0.18, -0.62, 0.085, 0.044, 0.045]], 10, 0.05);
  return L;
}
