import type { P3 } from './solids';
/* A building you walk through: triangles instead of boxes. Floors, stairs and roofs carry you, steep faces stop you, and the camera
   and shots meet all of them. Sorted into a grid on the ground, so only the few near you are ever looked at. */
interface Tri { a: number[]; b: number[]; c: number[]; n: number[]; y0: number; y1: number }
const CELL = 1.5, key = (i: number, j: number) => i * 8192 + j, dot = (a: number[], b: number[]) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], sub = (a: number[], b: number[]) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a: number[], b: number[]) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export class Shell {
  private grid = new Map<number, Tri[]>(); box = [1e9, 1e9, -1e9, -1e9]; off = false;
  /** world positions, nine numbers a triangle */
  constructor(P: ArrayLike<number>) {
    for (let i = 0; i + 8 < P.length; i += 9) { const a = [P[i], P[i + 1], P[i + 2]], b = [P[i + 3], P[i + 4], P[i + 5]], c = [P[i + 6], P[i + 7], P[i + 8]], n = cross(sub(b, a), sub(c, a)), l = Math.hypot(...n); if (l < 1e-9) continue; for (let k = 0; k < 3; k++) n[k] /= l; const t: Tri = { a, b, c, n, y0: Math.min(a[1], b[1], c[1]), y1: Math.max(a[1], b[1], c[1]) }, x0 = Math.min(a[0], b[0], c[0]), x1 = Math.max(a[0], b[0], c[0]), z0 = Math.min(a[2], b[2], c[2]), z1 = Math.max(a[2], b[2], c[2]); this.box = [Math.min(this.box[0], x0), Math.min(this.box[1], z0), Math.max(this.box[2], x1), Math.max(this.box[3], z1)]; for (let u = Math.floor(x0 / CELL); u <= Math.floor(x1 / CELL); u++) for (let v = Math.floor(z0 / CELL); v <= Math.floor(z1 / CELL); v++) { const k = key(u, v), g = this.grid.get(k); if (g) g.push(t); else this.grid.set(k, [t]); } }
  }
  near(x: number, z: number, r = 0) { return !this.off && x > this.box[0] - r && z > this.box[1] - r && x < this.box[2] + r && z < this.box[3] + r; }
  private at(x: number, z: number) { return this.grid.get(key(Math.floor(x / CELL), Math.floor(z / CELL))) ?? []; }
  private height(t: Tri, x: number, z: number): number | null { const s = (p: number[], q: number[]) => (q[0] - p[0]) * (z - p[2]) - (q[2] - p[2]) * (x - p[0]), u = s(t.a, t.b), v = s(t.b, t.c), w = s(t.c, t.a); if ((u < -1e-6 || v < -1e-6 || w < -1e-6) && (u > 1e-6 || v > 1e-6 || w > 1e-6)) return null; return t.a[1] - (t.n[0] * (x - t.a[0]) + t.n[2] * (z - t.a[2])) / t.n[1]; }
  /** the highest thing to stand on that is no higher than `top` */
  floor(x: number, z: number, top: number): number { let h = -1e9; if (!this.near(x, z)) return h; for (const t of this.at(x, z)) if (Math.abs(t.n[1]) > 0.6 && t.y0 <= top) { const y = this.height(t, x, z); if (y !== null && y <= top && y > h) h = y; } return h; }
  /** how high the ceiling is above y, up to `max` */
  above(x: number, z: number, y: number, max = 4) { let h = max; if (!this.near(x, z)) return h; for (const t of this.at(x, z)) if (Math.abs(t.n[1]) > 0.3) { const q = this.height(t, x, z); if (q !== null && q > y && q - y < h) h = q - y; } return h; }
  /** push a round body out of the walls between two heights */
  out(p: P3, r: number, y0: number, y1: number): boolean {
    if (!this.near(p.x, p.z, r)) return false; let any = false; const seen = new Set<Tri>(); for (let i = Math.floor((p.x - r) / CELL); i <= Math.floor((p.x + r) / CELL); i++) for (let j = Math.floor((p.z - r) / CELL); j <= Math.floor((p.z + r) / CELL); j++) for (const t of this.grid.get(key(i, j)) ?? []) {
      if (seen.has(t) || Math.abs(t.n[1]) > 0.6 || t.y1 <= y0 || t.y0 >= y1) continue; seen.add(t); let poly = [t.a, t.b, t.c]; for (const [y, s] of [[y0, 1], [y1, -1]]) { const o: number[][] = []; for (let k = 0; k < poly.length; k++) { const a = poly[k], b = poly[(k + 1) % poly.length], da = (a[1] - y) * s, db = (b[1] - y) * s; if (da >= 0) o.push(a); if (da * db < 0) { const f = da / (da - db); o.push([a[0] + (b[0] - a[0]) * f, y, a[2] + (b[2] - a[2]) * f]); } } poly = o; }
      let bd = r, bx = 0, bz = 0; for (let k = 0; k < poly.length; k++) { const a = poly[k], b = poly[(k + 1) % poly.length], dx = b[0] - a[0], dz = b[2] - a[2], L = dx * dx + dz * dz, f = L > 1e-9 ? Math.max(0, Math.min(1, ((p.x - a[0]) * dx + (p.z - a[2]) * dz) / L)) : 0, ex = p.x - a[0] - dx * f, ez = p.z - a[2] - dz * f, d = Math.hypot(ex, ez); if (d < bd && d > 1e-6) { bd = d; bx = ex / d; bz = ez / d; } } if (bd < r) { p.x += bx * (r - bd + 1e-4); p.z += bz * (r - bd + 1e-4); any = true; }
    } return any;
  }
  ray(o: P3, d: P3, max: number, fat = 0): number {
    let t = max; const O = [o.x, o.y, o.z], D = [d.x, d.y, d.z], n = Math.ceil(max / 0.7), seen = new Set<Tri>(); for (let i = 0; i <= n; i++) { const x = o.x + d.x * max * i / n, z = o.z + d.z * max * i / n; if (!this.near(x, z, 0.3)) continue; for (const q of this.at(x, z)) { if (seen.has(q)) continue; seen.add(q); const e = sub(q.b, q.a), f = sub(q.c, q.a), h = cross(D, f), a = dot(e, h); if (Math.abs(a) < 1e-9) continue; const s = sub(O, q.a), u = dot(s, h) / a; if (u < -0.001 || u > 1.001) continue; const w = cross(s, e), v = dot(D, w) / a; if (v < -0.001 || u + v > 1.001) continue; const far = dot(f, w) / a; /* a wall at his back does not stand in the way in front */ if (far < 0) continue; const k = far - fat / Math.max(0.25, Math.abs(dot(D, q.n))); if (k < t) t = Math.max(0, k); } } return t;
  }
}
