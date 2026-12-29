import * as THREE from 'three';
/* A curtain on a rail. The cloth keeps its length: the narrower it is pushed together, the deeper its folds, never deeper than the room it has */
export interface Cloth { geometry: THREE.BufferGeometry; /** 0 = drawn aside, 1 = drawn across */ set: (k: number) => void }
export function drape(o: { /** the end that stays */ x: number; z: number; y0: number; y1: number; shut: number; open: number; /** how wide the cloth is, laid flat */ long: number; side: 1 | -1; folds: number; depth: number }): Cloth {
  const nx = o.folds * 14, ny = 16, g = new THREE.BufferGeometry(), P = new Float32Array((nx + 1) * (ny + 1) * 3), U = new Float32Array((nx + 1) * (ny + 1) * 2), I: number[] = [];
  for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const k = j * (nx + 1) + i; U[k * 2] = i / nx * o.long / 0.42; U[k * 2 + 1] = j / ny * (o.y1 - o.y0) / 0.42; if (i < nx && j < ny) { const a = k, b = k + 1, c = k + nx + 1, d = c + 1; I.push(...(o.side > 0 ? [a, b, d, a, d, c] : [a, d, b, a, c, d])); } }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); g.setIndex(I);
  const h = (n: number) => { const s = Math.sin(n * 91.7 + o.x * 3.1) * 4375.85; return s - Math.floor(s) - 0.5; };
  const set = (k: number) => {
    const w = o.open + (o.shut - o.open) * k, slack = Math.sqrt(Math.max(0, (o.long / w) ** 2 - 1)), amp = Math.min(o.depth, slack * w / (o.folds * 4) * 1.15);
    // tight pleats where it is gathered on the rail; further down they run together into fewer, wider, uneven folds that lean and end in a hem that is not straight
    const T2 = Math.PI * 2, few = o.folds * 0.43, warp = (u: number) => u + 0.55 / o.folds * Math.sin(u * T2 * 1.3 + h(4) * 9) + 0.3 / o.folds * Math.sin(u * T2 * 2.9 + h(5) * 9);
    for (let j = 0; j <= ny; j++) { const v = j / ny, low = 1 - v, l = low * low * (3 - 2 * low), run = Math.min(1, low * 1.6); for (let i = 0; i <= nx; i++) {
      const u = i / nx, q = (j * (nx + 1) + i) * 3, uu = u + (warp(u) - u) * run, lean = (h(2) * 1.6 + 1.1 * Math.sin(u * 7 + h(6) * 8)) * low * 0.55, p1 = uu * o.folds * T2 + lean, p2 = uu * few * T2 + h(8) * 6 + lean * 0.8, fold = 0.75 + 0.5 * h(Math.floor(uu * o.folds + 20));
      const tight = Math.sin(p1) + 0.28 * Math.sin(p1 * 2 + 1.1), wide = Math.sin(p2) + 0.34 * Math.sin(p2 * 2.13 + 2 + low * 0.7) + 0.12 * Math.sin(p2 * 4.7 + low * 2);
      const z = amp * (tight * fold * (1 - 0.62 * l) * 0.75 + wide * 0.95 * l), back = 0.3 * Math.sin(p1 * 2) * w / o.folds * 0.22 * Math.min(1, slack) * (1 - 0.5 * l) + 0.4 * Math.cos(p2) * w / few * 0.14 * Math.min(1, slack) * l;
      const inner = 1 - 0.10 * Math.sin(Math.min(1, low * 1.25) * Math.PI) * (1 - k) - 0.03 * Math.sin(low * 7 + h(9) * 6) * low;
      P[q] = o.x + o.side * Math.min(w, Math.max(0, u * w * inner + back)); P[q + 1] = o.y0 + v * (o.y1 - o.y0) + low ** 6 * 0.011 * (1 + Math.sin(p2 + 0.6)) - 0.004 * Math.abs(Math.sin(p1 / 2)) * v; P[q + 2] = o.z + Math.max(-o.depth, Math.min(o.depth, z)); } }
    g.attributes.position.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere(); g.computeBoundingBox();
  }; set(0); return { geometry: g, set };
}
