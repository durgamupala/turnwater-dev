import type { P3 } from '../sim';
import { STEP_UP, type Solids } from '../../foot/solids';
/* THE GORGE, as numbers: where the ground is, where the road and the stream run, how far a bullet gets, and where a foot can't go. No pictures here.
   It lies along x. You come from the east (x = 3900) and ride west (x falls). Camp round x = 2000, the three posts 2100 to 2420, the ride from 2440 on.
   u = how far you are from the middle line, + is to the right of someone who rides west (north, +z). */
export const X0 = 1840, X1 = 3960, U = 64, DX = 1, DU = 0.5;
const cl = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v)), sm = (a: number, b: number, x: number) => { const t = cl((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, mix = (a: number, b: number, t: number) => a + (b - a) * t;
const h2 = (i: number, j: number) => { let n = Math.imul(i, 374761393) + Math.imul(j, 668265263) | 0; n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
/** soft noise, 0..1 */ export const noise = (x: number, y: number) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, s = f * f * (3 - 2 * f), t = g * g * (3 - 2 * g); return mix(mix(h2(i, j), h2(i + 1, j), s), mix(h2(i, j + 1), h2(i + 1, j + 1), s), t); };
const fbm = (x: number, y: number) => noise(x, y) * 0.55 + noise(x * 2.1 + 9, y * 2.1) * 0.29 + noise(x * 4.3, y * 4.3 + 5) * 0.16;
/** the middle line */ export const mid = (x: number) => { const k = sm(2400, 2540, x); return k * (17 * Math.sin((x - 2420) / 96) + 8 * Math.sin((x - 2420) / 43 + 0.8) - 8 * Math.sin(0.8)); };
const WIDE: [number, number][] = [[1840, 7], [1915, 8], [1945, 20], [1968, 36], [2050, 37], [2084, 27], [2112, 21], [2150, 29], [2250, 34], [2350, 27], [2395, 17], [2440, 12], [2600, 10], [2680, 15], [2760, 15.5], [2840, 9.5], [2990, 9], [3060, 15], [3170, 16], [3240, 10], [3400, 9], [3500, 12], [3560, 16], [3650, 15.5], [3720, 10], [3960, 11]];
/** half the width of its floor */ export const wide = (x: number) => { let i = 0; while (i < WIDE.length - 2 && x > WIDE[i + 1][0]) i++; const [a, p] = WIDE[i], [b, q] = WIDE[i + 1]; return mix(p, q, sm(a, b, x)); };
/** the road's middle, the stream's middle, as u */ export const road = (x: number) => wide(x) * 0.26 + 1.6 * Math.sin(x / 31) * sm(8, 14, wide(x)), stream = (x: number) => -wide(x) * (0.66 - 0.42 * sm(2196, 2226, x) * sm(2330, 2296, x)) + 1.4 * Math.sin(x / 23 + 1), CH = 2.3;
export const WATER = -0.34;
/** a path cut into the rock: points x, u, y; half its width */ export interface Way { p: [number, number, number][]; w: number }
/* the ledge with their gun: up from the road in the east (they watch it), and a steep one from the west, behind them */
export const LEDGE = { x: 2094, u: 31, y: 8.6 }, FOLD = { x: 2262, u: -33 }, TOLL = { x: 2330, u: 14 };
export const WAYS: Way[] = [
  { w: 2.3, p: [[2196, 24, 0.0], [2182, 30.5, 1.8], [2164, 34, 4.2], [2144, 34, 6.4], [2124, 30.5, 8.2], [2110, 29.5, 8.6]] },
  { w: 5.2, p: [[2110, 31, 8.6], [2098, 31.5, 8.6], [2090, 33, 8.6]] },
  { w: 1.9, p: [[2070, 27, 0.2], [2074, 33, 2.6], [2081, 37, 5.8], [2090, 36, 8.6]] },
];
/** here the rock that is drawn comes forward and goes back, and so nobody gets past FOOT metres beyond the floor */ export const FOOT = 5.9, leans = (x: number, u: number) => !WAYS.some((q) => x > Math.min(q.p[0][0], q.p.at(-1)![0]) - 9 && x < Math.max(q.p[0][0], q.p.at(-1)![0]) + 9 && u > 0);
const near = (w: Way, x: number, u: number): [number, number] => { let b = 1e9, y = 0; for (let i = 0; i < w.p.length - 1; i++) { const [ax, au, ay] = w.p[i], [bx, bu, by] = w.p[i + 1], dx = bx - ax, du = bu - au, t = cl(((x - ax) * dx + (u - au) * du) / (dx * dx + du * du), 0, 1), d = Math.hypot(x - ax - dx * t, u - au - du * t); if (d < b) { b = d; y = mix(ay, by, t); } } return [b, y]; };
/** how high the rim is */ export const rim = (x: number, side: number) => 27 + 15 * noise(x / 46, side * 7 + 20) + 5 * noise(x / 13, side * 3);
/** a side arm of the stream cuts the road here: the road climbs a little and a wooden bridge goes over. Riders jump it, wagons need the bridge */
export const BRIDGE = { x: 2520, gap: 3.6, half: 1.9, y: 1.22 };
const arm = (x: number, u: number) => (Math.abs(x - BRIDGE.x) > 18 ? 0 : sm(stream(x) + 3.4, stream(x) + 6.6, u) * sm(3.4, 0.2, u - wide(x)));
/** is there nothing under a horse here? */ export const gapAt = (x: number, u: number) => Math.abs(x - BRIDGE.x) < 4.3 && arm(x, u) > 0.35;
/** the ground, worked out; ask Gorge.y() instead, it's quicker */
export function height(x: number, u: number): number {
  const s = u < 0 ? -1 : 1, a = Math.abs(u), W = wide(x), e = a - W - (fbm(x / 9, s * 11 + 3) - 0.5) * (W > 14 ? 5 : 2.4) + 0.4 - (noise(x / 21, s * 5 + 60) - 0.5) * 7 * sm(5, 9, a - W), st = Math.abs(u - stream(x)), rd = Math.abs(u - road(x));
  let y = (fbm(x / 6, u / 6) - 0.5) * 0.55 * sm(1.6, 4.5, rd) + (fbm(x / 19 + 7, u / 19) - 0.5) * 0.7 * sm(2, 7, rd); y -= 0.05 * sm(2.4, 1.5, rd); y = mix(-0.78, y, sm(CH * 0.55, CH * 1.5, st));
  { const k = arm(x, u); if (k > 0) { const d = Math.abs(x - BRIDGE.x + 0.35 * Math.sin(u * 1.1)); y += (BRIDGE.y + 0.03) * k * sm(16, 6, d); y = mix(y, -2.1, k * sm(4.0, 3.0, d)); } }
  if (e > 0) { const H = rim(x, s), n = fbm(x / 7, u / 5 + s * 40), t = Math.min(e, 5); let w = 0.52 * t * t / (t + 1.4) + (n - 0.5) * 0.7 * sm(0, 3, e); if (e > 5) { const c = e - 5, k = c * 3.4 + (fbm(x / 11 + 3, c / 3 + s * 9) - 0.5) * 7 * sm(0, 2, c); const step = 6.5, q = k / step, f = q - Math.floor(q); w += Math.max(0, (Math.floor(q) + sm(0.22, 0.95, f)) * step * 0.75 + k * 0.25); } y = w < H ? y * sm(5, 0, e) + w : H + Math.min(9, (w - H) * 0.16) + (n - 0.5) * 2; }
  for (const w of WAYS) { if (x < w.p.at(-1)![0] - 20 && x < w.p[0][0] - 20 || x > Math.max(w.p[0][0], w.p.at(-1)![0]) + 20) continue; const [d, py] = near(w, x, u); if (d < w.w + 1.3) y = mix(py + (d < w.w ? (noise(x, u) - 0.5) * 0.08 : 0), y, sm(w.w, w.w + 1.3, d)); }
  return y;
}
/** islands of rock in the middle of the ride: left or right of them */ export const ISLES: { x: number; u: number; r: number }[] = [{ x: 3612, u: 2, r: 4.6 }, { x: 3590, u: 1.2, r: 3.4 }, { x: 3118, u: 1, r: 4.8 }, { x: 3092, u: 2.2, r: 3.6 }, { x: 2722, u: 0.4, r: 4.4 }, { x: 2744, u: 1.4, r: 3.0 }];
/** THE NET the ground is drawn with: pieces of L metres, n() steps along each, cols points across: NF over the floor, E metres beyond its edge on both sides, close together at the foot of the rock. What carries him is this very net (Gorge.bed), not the finer numbers behind it: so his feet stand on what he sees */
const EDGE = [-0.9, -0.4, 0, 0.4, 0.7, 1, 1.4, 1.8, 2.3, 2.8, 3.3, 3.9, 4.15, 4.4, 4.8, 5.2, 5.6, 6, 6.5, 7, 7.5, 8.1, 8.7, 9.4, 10.2, 11, 12, 13.2, 14.6, 16.2, 18, 21, 27, 40];
export const NET = { E: EDGE, NF: 42, cols: 42 + 2 * EDGE.length, L: 56, from: 1844, to: 3956, n: (x0: number) => Math.round(56 / (x0 < 2300 ? 0.8 : 1.12)),
  u(j: number, w: number) { const n = EDGE.length; return j < n ? -w - EDGE[n - 1 - j] : j >= 42 + n ? w + EDGE[j - 42 - n] : (w - 1.5) * (2 * (j - n) / 41 - 1); },
  /** the last point across that isn't beyond u */ j(u: number, w: number) { const n = EDGE.length, f = (u / (w - 1.5) + 1) * 20.5; if (f >= 0 && f < 41) return n + Math.floor(f); const e = Math.abs(u) - w; let k = 0; while (k < n - 2 && EDGE[k + 1] <= e) k++; if (e < EDGE[0]) k = -1; return u > 0 ? 42 + n + k : n - 2 - k; } };
export class Gorge {
  nu = Math.round(2 * U / DU) + 1; nx = Math.round((X1 - X0) / DX) + 1; h = new Float32Array(this.nu * this.nx); private m = new Float32Array(this.nx);
  constructor() { for (let i = 0; i < this.nx; i++) { const x = X0 + i * DX; this.m[i] = mid(x); const w = wide(x) + 24; for (let j = 0; j < this.nu; j++) { const u = -U + j * DU; this.h[i * this.nu + j] = Math.abs(u) > w ? -1e3 : height(x, u); } let l = 0, r = this.nu - 1; while (this.h[i * this.nu + l] < -900) l++; while (this.h[i * this.nu + r] < -900) r--; this.h.fill(this.h[i * this.nu + l], i * this.nu, i * this.nu + l); this.h.fill(this.h[i * this.nu + r], i * this.nu + r + 1, (i + 1) * this.nu); }
    for (const q of ISLES) q.u = Math.max(-2, Math.min(3, q.u)); }
  mid(x: number) { const f = cl((x - X0) / DX, 0, this.nx - 1.001), i = Math.floor(f); return mix(this.m[i], this.m[i + 1], f - i); }
  /** the bridge still stands */ deck = true;
  y = (x: number, z: number): number => { const y = this.bed(x, z); return this.deck && y < BRIDGE.y && this.onDeck(x, z) ? BRIDGE.y : y; };
  onDeck(x: number, z: number) { return Math.abs(x - BRIDGE.x) < 4.6 && Math.abs(z - this.mid(x) - road(BRIDGE.x)) < BRIDGE.half; }
  /* the net's heights, worked out row by row when somebody comes there */ private rows = new Map<number, { x: number; c: number; w: number; y: Float32Array }>();
  private row(k: number, i: number) { const id = k * 128 + i; let r = this.rows.get(id); if (!r) { const x0 = NET.from + k * NET.L, x = x0 + i * NET.L / NET.n(x0), w = wide(x), y = new Float32Array(NET.cols); for (let j = 0; j < NET.cols; j++) y[j] = height(x, NET.u(j, w)); this.rows.set(id, r = { x, c: this.mid(x), w, y }); } return r; }
  /** the drawn ground, where the rock isn't pushed about */ private net(x: number, z: number): number | null { if (x <= NET.from || x >= NET.to) return null; const u0 = z - this.mid(x); if (Math.abs(u0) > wide(x) + 6 && (leans(x, u0) || Math.abs(u0) > wide(x) + 18)) return null;
    const k = Math.floor((x - NET.from) / NET.L), x0 = NET.from + k * NET.L, n = NET.n(x0), f = (x - x0) * n / NET.L, i = Math.min(n - 1, Math.floor(f)), t = f - i, A = this.row(k, i), B = this.row(k, i + 1), at = (j: number) => mix(A.c + NET.u(j, A.w), B.c + NET.u(j, B.w), t); let j = NET.j(z - mix(A.c, B.c, t), mix(A.w, B.w, t)); while (j > 0 && at(j) > z) j--; while (j < NET.cols - 2 && at(j + 1) < z) j++;
    /* two triangles: the cut goes from the next row's first point to this row's second */ const zA = A.c + NET.u(j, A.w), zA1 = A.c + NET.u(j + 1, A.w), zB = B.c + NET.u(j, B.w), zB1 = B.c + NET.u(j + 1, B.w), cut = mix(zA1, zB, t); if (z <= cut) { const s = t < 1 ? (z - mix(zA, zB, t)) / (zA1 - zA) : 0; return A.y[j] + (B.y[j] - A.y[j]) * t + (A.y[j + 1] - A.y[j]) * s; } const q = (mix(zA1, zB1, t) - z) / (zB1 - zB); return B.y[j + 1] + (A.y[j + 1] - B.y[j + 1]) * (1 - t) + (B.y[j] - B.y[j + 1]) * q; }
  bed = (x: number, z: number): number => { const d = this.net(x, z); if (d !== null) return d; const f = cl((x - X0) / DX, 0, this.nx - 1.001), i = Math.floor(f), t = f - i, g = cl((z - mix(this.m[i], this.m[i + 1], t) + U) / DU, 0, this.nu - 1.001), j = Math.floor(g), s = g - j, n = this.nu, h = this.h, a = i * n + j; return (h[a] * (1 - s) + h[a + 1] * s) * (1 - t) + (h[a + n] * (1 - s) + h[a + n + 1] * s) * t; };
  /** how steep, and which way it goes up */ steep(x: number, z: number): [number, number] { const e = 0.3; return [(this.y(x + e, z) - this.y(x - e, z)) / (2 * e), (this.y(x, z + e) - this.y(x, z - e)) / (2 * e)]; }
  /** how far a ray gets before the rock */ ray(o: P3, d: P3, max: number): number { let t = 0, was = 0; for (let n = 0; n < 160 && t < max; n++) { const h = o.y + d.y * t - this.y(o.x + d.x * t, o.z + d.z * t); if (h < 0 && t > 0.4) { let a = was, b = t; for (let k = 0; k < 7; k++) { const c = (a + b) / 2; if (o.y + d.y * c < this.y(o.x + d.x * c, o.z + d.z * c)) b = c; else a = c; } return b; } was = t; t += cl(h * 0.32, 0.35, 5); } return max; }
}
/** the rock counts for everything that asks the solids: shots, eyes and feet. Nobody falls off a ledge and nobody walks up a cliff */
export function hook(S: Solids, g: Gorge, stays: (p: P3) => boolean = () => false) {
  const STEEP = 1.1, ray = S.ray.bind(S), move = S.move.bind(S);
  S.ray = (o, d, max, thick = 0, all = false) => { const q = ray(o, d, max, thick, all); if (o.x < 1100) return q; const t = g.ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  S.move = (p, r, dx, dz, tall) => { if (p.x < 1100) return move(p, r, dx, dz, tall); if (stays(p)) return false; const L = Math.hypot(dx, dz), n = Math.max(1, Math.ceil(L / 0.2)); let hit = false;
    for (let i = 0; i < n; i++) { const ox = p.x, oz = p.z; if (move(p, r, dx / n, dz / n, tall)) hit = true; { const c = g.mid(p.x), u = p.z - c, m = wide(p.x) + FOOT; if (Math.abs(u) > m && Math.abs(u) < m + 1.5 && leans(p.x, u)) { hit = true; p.z = c + Math.sign(u) * m; } } if (p.y > g.y(ox, oz) + 0.8) continue; const [a, b] = g.steep(p.x, p.z), k = Math.hypot(a, b); if (k < STEEP) continue; const [c, e] = g.steep(ox, oz); if (Math.hypot(c, e) > k && k < 9) continue; hit = true; const u = a / k, w = b / k, along = (p.x - ox) * -w + (p.z - oz) * u; p.x = ox; p.z = oz; move(p, r, -w * along, u * along, tall); const [f, h] = g.steep(p.x, p.z); if (Math.hypot(f, h) >= Math.max(STEEP, Math.hypot(c, e) + 0.001)) { p.x = ox; p.z = oz; } } return hit; };
  void STEP_UP;
}
