import * as THREE from 'three';
import type { Terrain } from '../world/terrain';

// Era V's valley seen from the air (?ch=e5 only; every other chapter keeps the bare era I valley). Thousands of years on
// from Ama the floor is farmed: small fields of hay and pasture, each with its own tone, split by hedgerows with standard
// trees; copses stand on the slopes, alders line the river, and the river itself has had time to widen into a lowland
// river (the carved channels of the era I region are 4-8 m, a thin dark line from 150 m up).
// The same field layout is computed here (for hedgerow trees, scatter.ts) and in the ground shader (terrain.ts field
// tones and the hedge's dark shrub line), so the trees stand on the lines the ground draws.

/** integer hash shared with the ground shader (GLSL uint ops in terrain.ts give the same bits) */
export function fieldHash(i: number, j: number, s: number) {
  let h = (Math.imul(i | 0, 747796405) + Math.imul(j | 0, 1663525) + Math.imul(s | 0, 2891336453 | 0)) >>> 0;
  h = Math.imul(h ^ (h >>> 16), 0x45d9f3b) >>> 0; h = Math.imul(h ^ (h >>> 16), 0x45d9f3b) >>> 0; h = (h ^ (h >>> 16)) >>> 0;
  return h / 4294967296;
}
export const FIELD = { ang: 0.42, w: 128, d: 92 };
/** the field under (x, z): ids, distance to its long and short edges (m), and whether each edge carries a hedge */
export function fieldAt(x: number, z: number) {
  const c = Math.cos(FIELD.ang), s = Math.sin(FIELD.ang);
  let u = x * c + z * s, v = -x * s + z * c;
  u += 26 * Math.sin(v / 260) + 8 * Math.sin(v / 73 + 1.7); v += 19 * Math.sin(u / 310) + 6 * Math.sin(u / 91 + 0.4);   // old enclosures: no two edges quite straight
  const row = Math.floor(v / FIELD.d); const us = u + fieldHash(row, 0, 5) * FIELD.w; const col = Math.floor(us / FIELD.w);
  const fu = us / FIELD.w - col, fv = v / FIELD.d - row;
  const du = Math.min(fu, 1 - fu) * FIELD.w, dv = Math.min(fv, 1 - fv) * FIELD.d;
  // the edge nearest: its own cell decides whether it is hedged (the left/top edge belongs to the cell on that side)
  const hu = fieldHash(fu < 0.5 ? col : col + 1, row, 1) > 0.22, hv = fieldHash(col, fv < 0.5 ? row : row + 1, 2) > 0.3;
  return { col, row, du, dv, hu, hv, along: du < dv ? v : us };
}

/** widen the river: every wet cell's level spreads `wid` cells out (varying with a slow noise), the bed is cut down under
 *  it and the bank ramps back up to the meadow; water, flow and heights edited in place before anything is built */
export function widenRiver(t: Terrain, wid = 4, ramp = 5) {
  if (!t.water || !t.flow) return; const R = t.info.res, W = t.water, F = t.flow, H = t.h; const k = (t.info.height_max_m - t.info.height_min_m) / 65534;
  const best = new Float32Array(R * R).fill(1e9), src = new Int32Array(R * R).fill(-1); const Rt = wid + 2 + ramp;
  const wet: number[] = []; for (let i = 0; i < R * R; i++) if (W[i]) wet.push(i);
  for (const a of wet) { const ai = a % R, aj = (a - ai) / R;
    for (let dj = -Rt; dj <= Rt; dj++) for (let di = -Rt; di <= Rt; di++) { const i = ai + di, j = aj + dj; if (i < 0 || j < 0 || i >= R || j >= R) continue;
      const d = Math.hypot(di, dj); if (d > Rt) continue; const n = j * R + i; if (d < best[n]) { best[n] = d; src[n] = a; } } }
  const nz = (i: number, j: number) => 0.5 + 0.5 * Math.sin(i * 0.037 + Math.sin(j * 0.021) * 2) * Math.sin(j * 0.029 + 1.3);
  for (let n = 0; n < R * R; n++) { const a = src[n]; if (a < 0 || W[n]) continue;
    const i = n % R, j = (n - i) / R; const w = wid * (0.65 + 0.7 * nz(i, j)); const lvl = (W[a] - 1) * k, d = best[n];
    if (d <= w) { W[n] = W[a]; F[n * 2] = F[a * 2]; F[n * 2 + 1] = F[a * 2 + 1]; H[n] = Math.min(H[n], lvl - 0.25 - 0.45 * (1 - d / (w + 1))); }
    else if (d <= w + ramp) H[n] = Math.min(H[n], lvl + 0.12 + (d - w) * 0.38);
  }
  // the region's own (up-sampled) channel leaves every other bed cell standing ~0.2 m proud of its water, and water.ts
  // smooths the surface over 5x5 cells: from the air those cells showed as long dark ribs through the river (and, near the
  // camera, as a dark striped band). Cut every wet cell's bed under the smoothed surface it will carry.
  const lv = new Float32Array(R * R);
  for (let n = 0; n < R * R; n++) { if (!W[n]) continue; const i = n % R, j = (n - i) / R; let ls = 0, ln = 0;
    for (let dj = -2; dj <= 2; dj++) for (let di = -2; di <= 2; di++) { const ii = i + di, jj = j + dj; if (ii < 0 || jj < 0 || ii >= R || jj >= R) continue; const q = W[jj * R + ii]; if (q) { const g = 1 / (1 + di * di + dj * dj); ls += (q - 1) * k * g; ln += g; } }
    lv[n] = Math.min((W[n] - 1) * k, ls / ln); }
  for (let n = 0; n < R * R; n++) if (W[n]) H[n] = Math.min(H[n], lv[n] - 0.35);
}

/** distance (m) from (x, z) to the nearest water, up to 48 m (a 4 m grid stamped once) */
export class RiverDist {
  private g: Float32Array; private n: number; private c = 4; private half: number;
  constructor(t: Terrain) {
    this.half = t.half; this.n = Math.ceil(t.info.size_m / this.c); const n = this.n, g = this.g = new Float32Array(n * n).fill(48);
    if (!t.water) return; const R = t.info.res, cm = t.info.cell_m, r = Math.ceil(48 / this.c);
    const done = new Uint8Array(n * n);
    for (let a = 0; a < R * R; a++) { if (!t.water[a]) continue; const ai = a % R, aj = (a - ai) / R; const x = ai * cm, z = aj * cm;
      const gi = Math.floor(x / this.c), gj = Math.floor(z / this.c); const key = gj * n + gi; if (done[key]) continue; done[key] = 1;
      for (let dj = -r; dj <= r; dj++) for (let di = -r; di <= r; di++) { const i = gi + di, j = gj + dj; if (i < 0 || j < 0 || i >= n || j >= n) continue;
        const d = Math.hypot(di, dj) * this.c; const m = j * n + i; if (d < g[m]) g[m] = d; } }
  }
  at(x: number, z: number) { const i = Math.floor((x + this.half) / this.c), j = Math.floor((z + this.half) / this.c); if (i < 0 || j < 0 || i >= this.n || j >= this.n) return 48; return this.g[j * this.n + i]; }
}

function vn(x: number, y: number) { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const h = (i: number, j: number) => fieldHash(i, j, 9); return THREE.MathUtils.lerp(THREE.MathUtils.lerp(h(xi, yi), h(xi + 1, yi), u), THREE.MathUtils.lerp(h(xi, yi + 1), h(xi + 1, yi + 1), u), v); }

/** extra tree cover for e5 (0..1, the scatter keeps a candidate with this probability): hedgerow standards, copses on the
 *  slopes, alders and willow scrub along the river. The landing stays open: no new trees within 320 m of the meadow M
 *  (its touchdown ring) or on the crest C, and none in a 70 m lane under the final approach; the river's alders come
 *  closer (to 130 m of M) where they are off that lane, so the landing has its tree-lined river beside it */
export function e5Cover(t: Terrain, rd: RiverDist, C: readonly number[], M: readonly number[]) {
  const ax = C[0] - M[0], az = C[1] - M[1], al = Math.hypot(ax, az);
  return (x: number, z: number, layer: string, kind: 'woods' | 'scrub', base: number) => {
    const dM = Math.hypot(x - M[0], z - M[1]); if (Math.hypot(x - C[0], z - C[1]) < 110 || dM < 130) return base;
    const along = ((x - M[0]) * ax + (z - M[1]) * az) / al, lane = Math.abs((x - M[0]) * az - (z - M[1]) * ax) / al;
    if (along > 0 && along < 380 && lane < 70) return base;
    const open = dM < 320;
    let add = 0; const dw = rd.at(x, z); let ny = -1; const slope = () => (ny < 0 ? (ny = t.normalAt(x, z).y) : ny);
    // riparian: alders (and some birch) in a broken line 6-20 m back from the water, willowy scrub at the lip
    if (dw < 22 && dw > 4) { const gap = vn(x / 40, z / 40); if (kind === 'woods') add = (layer === 'alder_tree' ? 2.4 : layer === 'birch_tree' ? 0.5 : 0.15) * (gap > 0.35 ? 0.9 : 0.15);
      else if (dw < 12) add = gap > 0.3 ? 0.5 : 0; }
    // fields on the gentle floor: hedgerow standards on the hedged edges (oaks mostly), the hedge's own shrubs as scrub
    const f = fieldAt(x, z); const onU = f.du < 3 && f.hu, onV = f.dv < 3 && f.hv;
    if (!open && (onU || onV) && slope() > 0.965) { const gap = vn(f.along / 22, (onU ? f.col : f.row) * 3.1); if (gap > 0.3) add = Math.max(add, kind === 'woods' ? (layer === 'oak_tree' ? 1.6 : layer === 'birch_tree' ? 0.25 : 0.35) : 0.9); }
    // copses: blobs on the slopes and rough ground (not on the steep crags)
    const b = 0.55 * vn(x / 160, z / 160) + 0.3 * vn(x / 70 + 3, z / 70 + 7) + 0.15 * vn(x / 30, z / 30);
    if (!open && b > 0.6 && slope() > 0.82 && slope() < 0.985) { const k = THREE.MathUtils.smoothstep(b, 0.6, 0.68); add = Math.max(add, kind === 'woods' ? k * (layer === 'oak_tree' ? 1 : 0.8) : k * 0.5); }
    return Math.max(base, add);
  };
}

/** e5's planted trees as an obstacle (glider.ts crashes into woods below 12 m): any spot where this cover is high */
export function e5TreeAt(cover: ReturnType<typeof e5Cover>) { return (x: number, z: number) => Math.max(cover(x, z, 'oak_tree', 'woods', 0), cover(x, z, 'alder_tree', 'woods', 0) * 0.5); }
