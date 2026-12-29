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
    for (let j = 0; j <= ny; j++) { const v = j / ny, low = 1 - v; for (let i = 0; i <= nx; i++) { const u = i / nx, q = (j * (nx + 1) + i) * 3, fu = u * o.folds, fold = Math.floor(fu), fr = fu - fold, wide = h(fold + 7) + (h(fold + 8) - h(fold + 7)) * fr * fr * (3 - 2 * fr), ph = u * o.folds * Math.PI * 2 + h(1) * low * 1.4 + Math.sin(u * 9 + low * 1.3) * 0.25 * low, a = amp * (0.62 + 0.38 * low) * (0.86 + 0.28 * wide * low), back = 0.36 * Math.sin(ph * 2) * w / o.folds * 0.28 * Math.min(1, slack);
      P[q] = o.x + o.side * Math.min(w, Math.max(0, u * w + back + h(3) * 0.012 * low * Math.sin(u * 5))); P[q + 1] = o.y0 + v * (o.y1 - o.y0) + (j === 0 ? 0 : 0) - 0.004 * Math.abs(Math.sin(ph / 2)) * v; P[q + 2] = o.z + Math.max(-o.depth, Math.min(o.depth, a * Math.sin(ph) + 0.1 * a * Math.sin(ph * 2.7 + 1))); } }
    g.attributes.position.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere(); g.computeBoundingBox();
  }; set(0); return { geometry: g, set };
}
