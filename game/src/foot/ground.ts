/* What a fight on foot stands on: boxes you cannot walk or shoot through, low ones you hide behind, and the ways round them.
   Metres, y up. A direction is an angle a: forward is (sin a, cos a), your right hand is (-cos a, sin a). No drawing in here. */
export interface Solid { x: number; z: number; /** turned by */ turn?: number; /** half its width and depth */ hx: number; hz: number; /** the top; it stands on the ground */ y1: number; kind?: string; /** you walk round it, shots and eyes pass */ thin?: boolean }
export interface P { x: number; z: number }
/** a place behind a low solid: where to stand, and which way the solid lies */
export interface Nook extends P { a: number; s: Solid }

export const LOW = [0.7, 1.35], CELL = 0.5;
export const turnTo = (from: number, to: number) => { let d = (to - from) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; return d; };
export const dist = (a: P, b: P) => Math.hypot(a.x - b.x, a.z - b.z);

export class Ground {
  nooks: Nook[] = []; private W: number; private H: number; private shut: Uint8Array;
  /** box = the whole area: x0, z0, x1, z1 */
  constructor(public solids: Solid[], public box: [number, number, number, number]) {
    const [x0, z0, x1, z1] = box; this.W = Math.ceil((x1 - x0) / CELL); this.H = Math.ceil((z1 - z0) / CELL); this.shut = new Uint8Array(this.W * this.H);
    /* each solid shuts the cells round itself; every cell asking every solid stood the picture still for half a second when a fight began */ const r = 0.34, { W, H, shut } = this;
    for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const x = x0 + (i + 0.5) * CELL, z = z0 + (j + 0.5) * CELL; if (!(x > x0 + r && z > z0 + r && x < x1 - r && z < z1 - r)) shut[j * W + i] = 1; }
    for (const s of solids) { const c = Math.abs(Math.cos(s.turn ?? 0)), n = Math.abs(Math.sin(s.turn ?? 0)), ex = (s.hx + r) * c + (s.hz + r) * n, ez = (s.hx + r) * n + (s.hz + r) * c, i1 = Math.min(W - 1, Math.ceil((s.x + ex - x0) / CELL)), j1 = Math.min(H - 1, Math.ceil((s.z + ez - z0) / CELL)); for (let j = Math.max(0, Math.floor((s.z - ez - z0) / CELL) - 1); j <= j1; j++) for (let i = Math.max(0, Math.floor((s.x - ex - x0) / CELL) - 1); i <= i1; i++) { const [u, v] = this.local(s, x0 + (i + 0.5) * CELL, z0 + (j + 0.5) * CELL); if (Math.abs(u) < s.hx + r && Math.abs(v) < s.hz + r) shut[j * W + i] = 1; } }
    for (const s of solids) if (this.low(s)) this.nooksOf(s);
  }
  low(s: Solid) { return !s.thin && s.y1 >= LOW[0] && s.y1 <= LOW[1]; }
  private local(s: Solid, x: number, z: number): [number, number] { const c = Math.cos(s.turn ?? 0), n = Math.sin(s.turn ?? 0), dx = x - s.x, dz = z - s.z; return [dx * c - dz * n, dx * n + dz * c]; }
  private world(s: Solid, u: number, v: number): P { const c = Math.cos(s.turn ?? 0), n = Math.sin(s.turn ?? 0); return { x: s.x + u * c + v * n, z: s.z - u * n + v * c }; }
  /** places along its two long sides, 1.1 m apart */
  private nooksOf(s: Solid) {
    const long = s.hx >= s.hz, L = long ? s.hx : s.hz, D = (long ? s.hz : s.hx) + 0.45, n = Math.max(1, Math.round((L * 2) / 1.1));
    for (const side of [-1, 1]) for (let i = 0; i < n; i++) { const u = n === 1 ? 0 : -L + 0.45 + ((L * 2 - 0.9) * i) / (n - 1), p = long ? this.world(s, u, side * D) : this.world(s, side * D, u), q = long ? this.world(s, u, 0) : this.world(s, 0, u); if (this.free(p.x, p.z, 0.3)) this.nooks.push({ ...p, a: Math.atan2(q.x - p.x, q.z - p.z), s }); }
  }
  free(x: number, z: number, r: number, among = this.solids) { for (const s of among) { const [u, v] = this.local(s, x, z); if (Math.abs(u) < s.hx + r && Math.abs(v) < s.hz + r) return false; } const b = this.box; return x > b[0] + r && z > b[1] + r && x < b[2] - r && z < b[3] - r; }
  /** how far a body of radius r gets from p along the angle a, up to max */
  room(p: P, a: number, max: number, r: number) { for (let d = 0.12; d <= max; d += 0.12) if (!this.free(p.x + Math.sin(a) * d, p.z + Math.cos(a) * d, r)) return d - 0.12; return max; }
  /** nobody leaps at a wall: the way nearest to a that is free for `far` metres, or else the freest one */
  open(p: P, a: number, far: number, r: number, /** 16 looks all round, 9 only to the half of the circle asked for */ n = 16) { let best = a, most = -1; for (let k = 0; k < n; k++) { const q = a + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * (Math.PI / 8), m = this.room(p, q, far, r); if (m >= far) return q; if (m > most + 0.05) { most = m; best = q; } } return best; }
  /** pushes a round body out of whatever it stands in; returns the solid it touched */
  push(p: P, r: number, skip?: Solid): Solid | null {
    let hit: Solid | null = null; const b = this.box;
    for (let k = 0; k < 3; k++) for (const s of this.solids) { if (s === skip || Math.abs(p.x - s.x) + Math.abs(p.z - s.z) > s.hx + s.hz + r + 1) continue;
      const [u, v] = this.local(s, p.x, p.z), cu = Math.max(-s.hx, Math.min(s.hx, u)), cv = Math.max(-s.hz, Math.min(s.hz, v)), du = u - cu, dv = v - cv, d = Math.hypot(du, dv);
      if (d >= r) continue; hit = s; let q: P; if (d > 1e-6) q = this.world(s, cu + (du / d) * r, cv + (dv / d) * r); else { const ex = s.hx - Math.abs(u), ez = s.hz - Math.abs(v); q = ex < ez ? this.world(s, Math.sign(u || 1) * (s.hx + r), v) : this.world(s, u, Math.sign(v || 1) * (s.hz + r)); } p.x = q.x; p.z = q.z; }
    p.x = Math.max(b[0] + r, Math.min(b[2] - r, p.x)); p.z = Math.max(b[1] + r, Math.min(b[3] - r, p.z)); return hit;
  }
  /** how far a straight line gets before it meets something: 1 = all the way */
  ray(ax: number, ay: number, az: number, bx: number, by: number, bz: number, skip?: Solid): number {
    let best = 1; const x0 = Math.min(ax, bx), x1 = Math.max(ax, bx), z0 = Math.min(az, bz), z1 = Math.max(az, bz); for (const s of this.solids) { if (s === skip || s.thin) continue; const q = s.hx + s.hz; if (s.x + q < x0 || s.x - q > x1 || s.z + q < z0 || s.z - q > z1) continue; const [u0, v0] = this.local(s, ax, az), [u1, v1] = this.local(s, bx, bz); let t0 = 0, t1 = best;
      for (const [o, d, h] of [[u0, u1 - u0, s.hx], [v0, v1 - v0, s.hz]]) { if (Math.abs(d) < 1e-9) { if (Math.abs(o) > h) { t1 = -1; break; } continue; } let a = (-h - o) / d, b = (h - o) / d; if (a > b) [a, b] = [b, a]; t0 = Math.max(t0, a); t1 = Math.min(t1, b); if (t0 > t1) break; }
      if (t0 > t1) continue; const dy = by - ay; if (dy < 0) { const t = (s.y1 - ay) / dy; t0 = Math.max(t0, t); } else if (ay > s.y1) continue; else if (dy > 0) { const t = (s.y1 - ay) / dy; if (t < t0) continue; } if (t0 <= t1 && t0 < best) best = t0; }
    return best;
  }
  sees(a: P, ah: number, b: P, bh: number) { return this.ray(a.x, ah, a.z, b.x, bh, b.z) >= 1; }
  /** the nearest low solid whose side is within d of p, and the place beside it */
  beside(p: P, d: number): { s: Solid; at: P; a: number; gap: number } | null {
    let best: { s: Solid; at: P; a: number; gap: number } | null = null;
    for (const s of this.solids) { if (!this.low(s)) continue; const [u, v] = this.local(s, p.x, p.z), cu = Math.max(-s.hx, Math.min(s.hx, u)), cv = Math.max(-s.hz, Math.min(s.hz, v)), gap = Math.hypot(u - cu, v - cv); if (gap > d || gap < 1e-6 || (best && gap >= best.gap)) continue; const at = this.world(s, cu + ((u - cu) / gap) * 0.42, cv + ((v - cv) / gap) * 0.42), q = this.world(s, cu, cv); best = { s, at, gap, a: Math.atan2(q.x - p.x, q.z - p.z) }; }
    return best;
  }
  /** just behind s, seen from p going in direction a: where you land when you climb over. null = no room, or too thick */
  over(p: P, a: number, s: Solid): P | null { const [u, v] = this.local(s, p.x, p.z), dx = Math.sin(a), dz = Math.cos(a); for (let d = 0.6; d < 3; d += 0.15) { const q = { x: p.x + dx * d, z: p.z + dz * d }, [u1, v1] = this.local(s, q.x, q.z); if (Math.abs(u1) > s.hx + 0.36 || Math.abs(v1) > s.hz + 0.36) { if (Math.sign(u1) === Math.sign(u) && Math.abs(u) > s.hx && Math.abs(u1) > s.hx) return null; if (Math.sign(v1) === Math.sign(v) && Math.abs(v) > s.hz && Math.abs(v1) > s.hz) return null; return this.free(q.x, q.z, 0.33) ? q : null; } } return null; }
  private cell(p: P) { const b = this.box, i = Math.max(0, Math.min(this.W - 1, Math.floor((p.x - b[0]) / CELL))), j = Math.max(0, Math.min(this.H - 1, Math.floor((p.z - b[1]) / CELL))); let k = j * this.W + i; if (!this.shut[k]) return k; for (let r = 1; r < 5; r++) for (let dj = -r; dj <= r; dj++) for (let di = -r; di <= r; di++) { const a = i + di, c = j + dj; if (a >= 0 && c >= 0 && a < this.W && c < this.H && !this.shut[(k = c * this.W + a)]) return k; } return j * this.W + i; }
  /** the way from a to b round everything, with as few corners as it can. danger adds metres to a cell */
  path(a: P, b: P, danger?: (x: number, z: number) => number): P[] {
    const { W, H, shut, box } = this, S = this.cell(a), T = this.cell(b), g = new Float32Array(W * H).fill(1e9), from = new Int32Array(W * H).fill(-1), heap: [number, number][] = [], tx = T % W, tz = (T / W) | 0, at = (k: number): P => ({ x: box[0] + ((k % W) + 0.5) * CELL, z: box[1] + (((k / W) | 0) + 0.5) * CELL });
    const put = (f: number, k: number) => { let i = heap.push([f, k]) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= f) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } }, take = () => { const r = heap[0], l = heap.pop()!; if (heap.length) { heap[0] = l; let i = 0; for (;;) { let c = i * 2 + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[c][0] >= heap[i][0]) break; [heap[c], heap[i]] = [heap[i], heap[c]]; i = c; } } return r; };
    g[S] = 0; put(0, S); while (heap.length) { const [, k] = take(); if (k === T) break; const i = k % W, j = (k / W) | 0; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { if (!di && !dj) continue; const u = i + di, v = j + dj; if (u < 0 || v < 0 || u >= W || v >= H) continue; const n = v * W + u; if (shut[n] || (di && dj && (shut[j * W + u] || shut[v * W + i]))) continue; const c = g[k] + (di && dj ? 1.414 : 1) * (1 + (danger ? danger(at(n).x, at(n).z) : 0)); if (c < g[n] - 1e-4) { g[n] = c; from[n] = k; put(c + Math.hypot(u - tx, v - tz), n); } } }
    if (from[T] < 0 && S !== T) return []; const raw: P[] = [{ x: b.x, z: b.z }]; for (let k = T; k !== S && k >= 0; k = from[k]) raw.push(at(k)); raw.reverse(); if (danger) return raw.filter((_, i) => i % 2 || i === raw.length - 1);
    const out: P[] = []; let i = 0, cur: P = a; while (i < raw.length) { let j = Math.min(raw.length - 1, i + 24); while (j > i && !this.clear(cur, raw[j])) j--; out.push(raw[j]); cur = raw[j]; i = j + 1; } return out;
  }
  private clear(a: P, b: P) { const d = dist(a, b), n = Math.ceil(d / 0.3); for (let i = 1; i <= n; i++) if (!this.free(a.x + ((b.x - a.x) * i) / n, a.z + ((b.z - a.z) * i) / n, 0.33)) return false; return true; }
}
