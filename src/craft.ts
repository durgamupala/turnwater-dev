import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

// Turns a World Clock design (a grid of filled cells) into something that looks made by hand, not voxels:
// timber at building scale becomes posts and beams (one log per straight run of cells), everything else becomes a
// smooth moulded / carved solid (surface nets over a softened occupancy field). Shapes stay exactly the engine's.

type Cell = [number, number, number];

function rng(seed: number) { return () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }; }

/** Posts from vertical runs, beams from the remaining horizontal runs. Engine axes: x, y ground, z up. */
export function timberFrame(cells: Cell[], c: number, seed = 1): THREE.BufferGeometry | null {
  const key = (x: number, y: number, z: number) => x + ',' + y + ',' + z;
  const left = new Set(cells.map(([x, y, z]) => key(x, y, z)));
  const parts: THREE.BufferGeometry[] = [];
  const r = rng(seed);
  const log = (a: THREE.Vector3, b: THREE.Vector3, rad: number) => {
    const len = a.distanceTo(b);
    const g = new THREE.CylinderGeometry(rad * (0.85 + r() * 0.1), rad, len, 9, Math.max(1, Math.round(len / c)), false);
    // a little natural wobble so logs are not lathe-perfect
    const p = g.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) { const y = p.getY(i); const w = Math.sin(y * 3.1 + seed) * rad * 0.06; p.setX(i, p.getX(i) + w); }
    const dir = b.clone().sub(a).normalize();
    g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir));
    g.translate((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2);
    parts.push(g.toNonIndexed());
  };
  // engine (x, y, z) cell centre -> three space (x, z, y)
  const P = (x: number, y: number, z: number) => new THREE.Vector3(x * c, z * c, y * c);
  const sorted = [...cells].sort((p, q) => p[2] - q[2]);
  for (const [x, y, z] of sorted) {
    if (!left.has(key(x, y, z))) continue;
    let top = z; while (left.has(key(x, y, top + 1))) top++;
    if (top > z) { for (let k = z; k <= top; k++) left.delete(key(x, y, k)); log(P(x, y, z - 0.5), P(x, y, top + 0.5), c * 0.42); }
  }
  for (const axis of [0, 1]) {
    for (const [x, y, z] of cells) {
      if (!left.has(key(x, y, z))) continue;
      const step = (k: number) => (axis === 0 ? key(x + k, y, z) : key(x, y + k, z));
      let a = 0, b = 0; while (left.has(step(a - 1))) a--; while (left.has(step(b + 1))) b++;
      if (b - a < 1 && axis === 0) continue; // try the other axis first for single cells
      for (let k = a; k <= b; k++) left.delete(step(k));
      const ends = axis === 0 ? [P(x + a - 0.55, y, z), P(x + b + 0.55, y, z)] : [P(x, y + a - 0.55, z), P(x, y + b + 0.55, z)];
      log(ends[0], ends[1], c * 0.38);
    }
  }
  if (!parts.length) return null;
  const g = mergeGeometries(parts); g.computeVertexNormals(); return g;
}

/** Smooth solid over the filled cells (surface nets on a box-blurred occupancy field). */
export function smoothSolid(cells: Cell[], c: number): THREE.BufferGeometry | null {
  if (!cells.length) return null;
  let mx = 0, my = 0, mz = 0; for (const [x, y, z] of cells) { mx = Math.max(mx, x); my = Math.max(my, y); mz = Math.max(mz, z); }
  const X = mx + 3, Y = my + 3, Z = mz + 3; // pad by one cell each side
  const idx = (x: number, y: number, z: number) => x + X * (y + Y * z);
  const occ = new Float32Array(X * Y * Z);
  for (const [x, y, z] of cells) occ[idx(x + 1, y + 1, z + 1)] = 1;
  // soften: weighted 3x3x3 blur, centre heavy so thin walls survive
  const f = new Float32Array(X * Y * Z);
  for (let z = 0; z < Z; z++) for (let y = 0; y < Y; y++) for (let x = 0; x < X; x++) {
    let s = 0, w = 0;
    for (let dz = -1; dz <= 1; dz++) for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const a = x + dx, b = y + dy, d = z + dz; if (a < 0 || b < 0 || d < 0 || a >= X || b >= Y || d >= Z) continue;
      const k = dx * dx + dy * dy + dz * dz, ww = k === 0 ? 6 : k === 1 ? 1.4 : k === 2 ? 0.5 : 0.25;
      s += occ[idx(a, b, d)] * ww; w += ww;
    }
    f[idx(x, y, z)] = s / w - 0.25;
  }
  const vid = new Int32Array(X * Y * Z).fill(-1);
  const pos: number[] = [];
  const corner = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]];
  const edges = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  for (let z = 0; z < Z - 1; z++) for (let y = 0; y < Y - 1; y++) for (let x = 0; x < X - 1; x++) {
    const v = corner.map(([a, b, d]) => f[idx(x + a, y + b, z + d)]);
    let inside = 0; for (const q of v) if (q > 0) inside++;
    if (inside === 0 || inside === 8) continue;
    let sx = 0, sy = 0, sz = 0, n = 0;
    for (const [i, j] of edges) {
      if ((v[i] > 0) === (v[j] > 0)) continue;
      const t = v[i] / (v[i] - v[j]); const A = corner[i], B = corner[j];
      sx += A[0] + (B[0] - A[0]) * t; sy += A[1] + (B[1] - A[1]) * t; sz += A[2] + (B[2] - A[2]) * t; n++;
    }
    vid[idx(x, y, z)] = pos.length / 3;
    pos.push(x + sx / n, y + sy / n, z + sz / n);
  }
  const tri: number[] = [];
  const quad = (a: number, b: number, cc: number, d: number, flip: boolean) => {
    if (a < 0 || b < 0 || cc < 0 || d < 0) return;
    // engine->three axis swap mirrors space, so winding is reversed here
    if (flip) tri.push(a, cc, b, a, d, cc); else tri.push(a, b, cc, a, cc, d);
  };
  for (let z = 1; z < Z - 1; z++) for (let y = 1; y < Y - 1; y++) for (let x = 1; x < X - 1; x++) {
    const here = f[idx(x, y, z)] > 0;
    if (x < X - 1 && here !== (f[idx(x + 1, y, z)] > 0)) quad(vid[idx(x, y - 1, z - 1)], vid[idx(x, y, z - 1)], vid[idx(x, y, z)], vid[idx(x, y - 1, z)], here);
    if (y < Y - 1 && here !== (f[idx(x, y + 1, z)] > 0)) quad(vid[idx(x - 1, y, z - 1)], vid[idx(x - 1, y, z)], vid[idx(x, y, z)], vid[idx(x, y, z - 1)], here);
    if (z < Z - 1 && here !== (f[idx(x, y, z + 1)] > 0)) quad(vid[idx(x - 1, y - 1, z)], vid[idx(x, y - 1, z)], vid[idx(x, y, z)], vid[idx(x - 1, y, z)], here);
  }
  if (!tri.length) return null;
  // grid point (x,y,z) sits at cell centre x-1 -> three space (x, z, y) in metres
  const out = new Float32Array(pos.length);
  for (let i = 0; i < pos.length; i += 3) { out[i] = (pos[i] - 1) * c; out[i + 1] = (pos[i + 2] - 1) * c; out[i + 2] = (pos[i + 1] - 1) * c; }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(out, 3));
  g.setIndex(tri);
  g.computeVertexNormals();
  return g;
}

/** How a maker's hands would finish an evolved design: mirror-true (majority of the four mirrored copies, which keeps
 * the engine's mass where it is but drops the noise) and one connected piece (the largest). Material follows the cell. */
export function finish(cells: [number, number, number, string][], nx: number, ny: number, mirror = true) {
  const key = (x: number, y: number, z: number) => x + ',' + y + ',' + z;
  const at = new Map<string, string>(); for (const [x, y, z, m] of cells) at.set(key(x, y, z), m);
  const out = new Map<string, [number, number, number, string]>();
  let mz = 0; for (const c of cells) mz = Math.max(mz, c[2]);
  for (let z = 0; z <= mz; z++) for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) {
    const mirrors = [key(x, y, z), key(nx - 1 - x, y, z), key(x, ny - 1 - y, z), key(nx - 1 - x, ny - 1 - y, z)];
    const got = (mirror ? mirrors : [mirrors[0]]).map((k) => at.get(k)).filter(Boolean) as string[];
    if (got.length >= (mirror ? 2 : 1)) out.set(key(x, y, z), [x, y, z, at.get(mirrors[0]) || got[0]]);
  }
  // largest 6-connected piece, so nothing floats
  const seen = new Set<string>(); let best: string[] = [];
  for (const k of out.keys()) {
    if (seen.has(k)) continue; const comp: string[] = []; const st = [k]; seen.add(k);
    while (st.length) { const q = st.pop()!; comp.push(q); const [x, y, z] = q.split(',').map(Number);
      for (const [a, b, c] of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) { const n = key(x + a, y + b, z + c); if (out.has(n) && !seen.has(n)) { seen.add(n); st.push(n); } } }
    if (comp.length > best.length) best = comp;
  }
  // drop to the ground
  let lo = 1e9; for (const k of best) lo = Math.min(lo, out.get(k)![2]);
  return best.map((k) => { const [x, y, z, m] = out.get(k)!; return [x, y, z - lo, m] as [number, number, number, string]; });
}
