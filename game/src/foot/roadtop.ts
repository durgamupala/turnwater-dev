import type * as THREE from 'three';
/** How high the drawn stones lie at a place in the world, read from the road's own triangles, so that what lies on them neither floats nor sinks.
    road.bin says nearly the same, but beside the steep gutters it is some centimetres off. Up to `most` above the old flat road at height y: higher is a kerb. */
export function roadTop(m: THREE.Mesh, y: number, z0: number, z1: number, most = 0.1): (x: number, z: number) => number | null {
  const g = m.geometry, P = g.getAttribute('position'), I = g.index!, o = m.position, cells = new Map<number, number[]>(), key = (i: number, j: number) => i * 1000 + j;
  const X = (i: number) => P.getX(i) + o.x, Z = (i: number) => P.getZ(i) + o.z, H = (i: number) => P.getY(i) + o.y - y;
  for (let t = 0; t < I.count; t += 3) {
    const v = [I.getX(t), I.getX(t + 1), I.getX(t + 2)], xs = v.map(X), zs = v.map(Z), a = Math.min(...zs), b = Math.max(...zs); if (b < z0 || a > z1 || Math.max(...v.map(H)) > most) continue;
    for (let i = Math.floor(Math.min(...xs)); i <= Math.floor(Math.max(...xs)); i++) for (let j = Math.floor(Math.max(a, z0) - z0); j <= Math.floor(Math.min(b, z1) - z0); j++) { const k = key(i, j), l = cells.get(k); if (l) l.push(...v); else cells.set(k, [...v]); }
  }
  return (x, z) => {
    let best: number | null = null; const l = cells.get(key(Math.floor(x), Math.floor(z - z0))); if (!l) return null;
    for (let t = 0; t < l.length; t += 3) { const a = l[t], b = l[t + 1], c = l[t + 2], xc = X(c), zc = Z(c), bz = Z(b) - zc, cx = xc - X(b), ax = X(a) - xc, az = Z(a) - zc, d = bz * ax + cx * az; if (Math.abs(d) < 1e-9) continue;
      const u = (bz * (x - xc) + cx * (z - zc)) / d, w = (-az * (x - xc) + ax * (z - zc)) / d; if (u < -1e-4 || w < -1e-4 || u + w > 1.0001) continue; const h = u * H(a) + w * H(b) + (1 - u - w) * H(c); if (best === null || h > best) best = h; }
    return best;
  };
}
