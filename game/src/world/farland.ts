import * as THREE from 'three';
import type { Terrain } from './terrain';

// Land past the edge of the 4 km region, for views from high up (Highward at 2 km, flying). The region is folded
// back on itself (mirrored, so heights and cover meet at the edges without a seam) out to `extent` metres, coarse,
// coloured from the region's own cover map with the meadow/woods albedos the near terrain uses, and lit like it.
// It sits a few metres under the real terrain so inside the region the real ground always wins; far off, fog does the rest.
export function farLand(t: Terrain, extent = 36000, n = 240) {
  const H = t.half, fold = (v: number) => { const p = 4 * H; let u = ((v + H) % p + p) % p; if (u > 2 * H) u = p - u; return u - H; };
  const g = new THREE.PlaneGeometry(extent * 2, extent * 2, n, n); g.rotateX(-Math.PI / 2);
  const P = g.attributes.position, col = new Float32Array(P.count * 3);
  const meadow = [0.19, 0.19, 0.09], woods = [0.07, 0.095, 0.045], rock = [0.24, 0.22, 0.19];   // = the near terrain splat as it renders (scan albedos x detail), matched by eye at the region edge
  for (let i = 0; i < P.count; i++) {
    const x = P.getX(i), z = P.getZ(i), fx = fold(x), fz = fold(z);
    const inside = Math.abs(x) < H - 40 && Math.abs(z) < H - 40;
    P.setY(i, t.heightAt(fx, fz) - (inside ? 25 : 3));
    const c = t.coverAt(fx, fz), w = Math.min(1, c.woods * 1.2), s = t.normalAt(fx, fz).y < 0.8 ? 0.5 : 0;
    for (let k = 0; k < 3; k++) col[i * 3 + k] = (meadow[k] * (1 - w) + woods[k] * w) * (1 - s) + rock[k] * s;
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 0 }));
  m.receiveShadow = false; m.castShadow = false; m.frustumCulled = false; m.name = 'farland';
  return m;
}
