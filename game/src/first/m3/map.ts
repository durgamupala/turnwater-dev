import { AT } from '../missions';
/* The valley of "Nothing in your hands": how the ground lies, where the river runs, what stands where. Numbers only; u and v are metres from the middle, x = AT + u, z = v. */
export const X = AT, hyp = Math.hypot, clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v)), smooth = (v: number) => { v = clamp(v, 0, 1); return v * v * (3 - 2 * v); };
/** the sunflowers by the storm: far away from the valley, on ground of their own */ export const FIELD = { x: AT + 900, z: 0 };
export const WATER = -0.95, DECKY = 1.0, HALF = 6.2;
export const riverX = (z: number) => X - 20 + 8 * Math.sin(z / 45);
export interface House { id: string; name: string; x: number; z: number; w: number; d: number; /** which way its door looks: 0 +z, 1 +x, 2 -z, 3 -x */ rot: 0 | 1 | 2 | 3; kind: 'house' | 'barn' | 'cottage' | 'mill' | 'church'; look: number; /** the ground under it */ y: number }
const H = (id: string, name: string, u: number, v: number, w: number, d: number, rot: 0 | 1 | 2 | 3, kind: House['kind'], look: number, y = 0): House => ({ id, name, x: X + u, z: v, w, d, rot, kind, look, y });
export const HOUSES: House[] = [
  H('mill', 'the mill', -42, -62, 10, 10, 0, 'mill', 1, 0.35),
  H('ash', 'Ash Farm', -96, -34, 10, 8, 1, 'house', 0, 0.3), H('ashbarn', 'the barn at Ash Farm', -84, -54, 12, 8, 0, 'barn', 0, 0.2),
  H('low', 'Low Farm', -88, 62, 10, 8, 2, 'house', 2, 0.1), H('lowbarn', 'the barn at Low Farm', -106, 48, 12, 8, 1, 'barn', 1, 0.1),
  H('hop', 'Hop Farm', 44, -84, 10, 8, 0, 'house', 3, 0.4), H('hopbarn', 'the barn at Hop Farm', 64, -72, 12, 8, 3, 'barn', 0, 0.4),
  H('stork', 'Stork Farm', 52, 72, 10, 8, 2, 'house', 1, 0.2), H('storkbarn', 'the barn at Stork Farm', 34, 82, 12, 8, 1, 'barn', 1, 0.2),
  H('ferry', 'the ferry inn', 6, -26, 8, 6, 3, 'cottage', 2, 0.2), H('weaver', 'the gunsmith’s', 26, 30, 8, 6, 2, 'cottage', 0, 0.2), H('sexton', 'the sexton’s', 74, -34, 8, 6, 0, 'cottage', 3, 1.2),
  H('church', 'the church', 98, 0, 10, 20, 3, 'church', 0, 3),
];
export const YARD = { x0: X + 76, x1: X + 120, z0: -19, z1: 19 };
/** the storm: where its ring stands in each act, and how long it leaves it there */
export const RINGS = [{ u: 0, v: 0, r: 185, wait: 165 }, { u: 4, v: 0, r: 138, wait: 175 }, { u: 30, v: 0, r: 100, wait: 165 }, { u: 62, v: 0, r: 66, wait: 85 }, { u: 82, v: 0, r: 42, wait: 55 }, { u: 97, v: 0, r: 27, wait: 9999 }];
/** Ajar's wall */ export const WALL2 = { x: X + 58, z: -22 };
const flatAt = [...HOUSES.map((h) => ({ x: h.x, z: h.z, r: Math.max(h.w, h.d) * 0.5 + 3, h: h.y, s: 9 })), { x: X + 98, z: 0, r: 25, h: 3, s: 22 }, { x: X - 32, z: 0, r: 4, h: 0.9, s: 13 }, { x: X - 8, z: 0, r: 4, h: 0.9, s: 13 }, { x: WALL2.x, z: WALL2.z, r: 5, h: 0.6, s: 9 }];
function raw(x: number, z: number) {
  const u = x - X, r = hyp(u, z); let h = 0.55 * Math.sin(u / 31 + 1) * Math.cos(z / 27) + 0.25 * Math.sin(u / 11 + z / 17); let k = 0, s = 0; for (const q of flatAt) { const d = hyp(x - q.x, z - q.z), w = 1 - smooth((d - q.r) / q.s); if (w > 0) { k += w * w; s += w * w * q.h; } } if (k > 0) h += (s / k - h) * Math.min(1, k);
  /* the river lies in its bed */ const d = Math.abs(x - riverX(z)); if (d < 12 && Math.abs(u) < 260) h += (-2.0 - h) * (1 - smooth((d - 3.6) / 5.2)); /* and hills all round */ if (r > 175) { const e = r - 175, a = Math.atan2(z, u); h += Math.pow(e, 1.25) * 0.16 * (0.75 + 0.35 * Math.sin(a * 3 + 1) + 0.2 * Math.sin(a * 7)); } return h;
}
/* kept in a grid of 2 m, and read the way it is drawn: two triangles a square */
const S = 2, N = 230, R0 = (N * S) / 2, G = new Float32Array((N + 1) * (N + 1)); for (let j = 0; j <= N; j++) for (let i = 0; i <= N; i++) G[j * (N + 1) + i] = raw(X - R0 + i * S, -R0 + j * S);
export const GRID = { S, N, R0, G };
export function ground(x: number, z: number) {
  if (x > X + 600) return 0; const a = (x - X + R0) / S, b = (z + R0) / S; if (a < 0 || b < 0 || a >= N || b >= N) return raw(x, z); const i = Math.floor(a), j = Math.floor(b), f = a - i, g = b - j, p = j * (N + 1) + i, h00 = G[p], h10 = G[p + 1], h01 = G[p + N + 1], h11 = G[p + N + 2]; return f + g < 1 ? h00 + (h10 - h00) * f + (h01 - h00) * g : h11 + (h01 - h11) * (1 - f) + (h10 - h11) * (1 - g);
}
export const inWater = (x: number, z: number) => ground(x, z) < WATER && x < X + 600;

/* ---------- where one can walk: squares of 1 m, their middles at .5 ---------- */
const M = 200, W = M * 2; export type Step = [number, number];
export class Nav {
  shut = new Uint8Array(W * W); /** a thin wall between this square and the next: 1 to +x, 2 to +z */ private wall = new Uint8Array(W * W); private g = new Float32Array(W * W); private from = new Int32Array(W * W); private mark = new Int32Array(W * W); private n = 0; private heap: number[] = []; private key: number[] = [];
  at(x: number, z: number) { const i = Math.floor(x - X + M), j = Math.floor(z + M); return i < 0 || j < 0 || i >= W || j >= W ? -1 : j * W + i; }
  mid(c: number): Step { return [(c % W) - M + 0.5 + X, Math.floor(c / W) - M + 0.5]; }
  /** nobody gets through here */ fill(list: { x: number; z: number; turn: number; hx: number; hz: number; y0: number; y1: number; off?: boolean }[], fat = 0.3) { this.shut.fill(0); this.wall.fill(0); for (let c = 0; c < W * W; c++) { const [x, z] = this.mid(c); if (hyp(x - X, z) > 186 || ground(x, z) < WATER + 0.35 && Math.abs(z) > 2.2) this.shut[c] = 1; }
    for (const s of list) { if (s.off || Math.abs(s.x - X) > M || Math.abs(s.z) > M) continue; const g = ground(s.x, s.z); if (s.y1 < g + 0.4 || s.y0 > g + 1.7) continue; const c = Math.cos(s.turn), n = Math.sin(s.turn), rx = Math.abs(s.hx * c) + Math.abs(s.hz * n) + fat, rz = Math.abs(s.hx * n) + Math.abs(s.hz * c) + fat; for (let i = Math.floor(s.x - rx); i <= s.x + rx; i++) for (let j = Math.floor(s.z - rz); j <= s.z + rz; j++) { const x = i + 0.5 - s.x, z = j + 0.5 - s.z, a = Math.abs(x * c - z * n) - s.hx, b = Math.abs(x * n + z * c) - s.hz; if (hyp(Math.max(0, a), Math.max(0, b)) < fat) { const k = this.at(i + 0.5, j + 0.5); if (k >= 0) this.shut[k] = 1; } }
      for (let i = Math.floor(s.x - rx) - 1; i <= s.x + rx; i++) for (let j = Math.floor(s.z - rz) - 1; j <= s.z + rz; j++) { const k = this.at(i + 0.5, j + 0.5); if (k < 0) continue; for (let e = 1; e < 5; e++) { const t = e / 5; for (const w of [1, 2]) { const x = i + 0.5 + (w === 1 ? t : 0) - s.x, z = j + 0.5 + (w === 2 ? t : 0) - s.z; if (Math.abs(x * c - z * n) < s.hx + 0.12 && Math.abs(x * n + z * c) < s.hz + 0.12) this.wall[k] |= w; } } } } }
  /** from one square into one beside it */ private pass(c: number, i: number, j: number) { const w = this.wall, a = i > 0 ? c : c - 1, b = j > 0 ? c : c - W; if (i && j) return !(w[a] & 1 || w[b] & 2 || w[a + j * W] & 1 || w[b + i] & 2); return i ? !(w[a] & 1) : !j || !(w[b] & 2); }
  free(x: number, z: number) { const c = this.at(x, z); return c >= 0 && !this.shut[c]; }
  near(x: number, z: number, max = 6): Step | null { for (let r = 0; r <= max; r++) for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) if (Math.max(Math.abs(i), Math.abs(j)) === r && this.free(x + i, z + j)) return this.mid(this.at(x + i, z + j)); return null; }
  /** the nearest free square on his own side of the wall */ private begin(x: number, z: number): Step | null { const c0 = this.at(x, z); if (c0 < 0 || !this.shut[c0]) return this.near(x, z); const q = [c0], seen = new Set(q); for (let k = 0; k < q.length && k < 60; k++) { const c = q[k]; if (!this.shut[c]) return this.mid(c); for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const n = c + i + j * W; if (n < 0 || n >= W * W || seen.has(n) || !this.pass(c, i, j)) continue; seen.add(n); q.push(n); } } return this.near(x, z); }
  /** straight on, with nothing between? */ line(a: Step, b: Step) { const L = hyp(b[0] - a[0], b[1] - a[1]), n = Math.ceil(L / 0.4); let was = -1; for (let i = 0; i <= n; i++) { const x = a[0] + (b[0] - a[0]) * i / n, z = a[1] + (b[1] - a[1]) * i / n; const c = this.at(x, z); if (c < 0 || this.shut[c]) return false; if (was >= 0 && c !== was && !this.pass(was, (c % W) - (was % W), Math.floor(c / W) - Math.floor(was / W))) return false; was = c; } return true; }
  /** the river has one bridge: over it in two goes */ path(x0: number, z0: number, x1: number, z1: number): Step[] | null { const e = x0 < riverX(z0) ? 1 : -1; if (e === (x1 < riverX(z1) ? 1 : -1)) return this.way(x0, z0, x1, z1); const m = riverX(0), on = Math.abs(z0) < 1.6 && Math.abs(x0 - m) < 11, a = on ? [] : this.way(x0, z0, m - e * 11, 0), b = this.way(m + e * 11, 0, x1, z1); return a && b ? [...a, [m + e * 11, 0.5], ...b] : null; }
  private way(x0: number, z0: number, x1: number, z1: number): Step[] | null {
    const s0 = this.begin(x0, z0), e0 = this.near(x1, z1); if (!s0 || !e0) return null; const off = !this.free(x0, z0) && hyp(s0[0] - x0, s0[1] - z0) > 0.4; if (this.line(s0, e0)) return off ? [s0, e0] : [e0]; const s = this.at(...s0), e = this.at(...e0), ex = e % W, ez = Math.floor(e / W), n = ++this.n, H = this.heap, K = this.key; H.length = K.length = 0; const h = (c: number) => { const a = Math.abs((c % W) - ex), b = Math.abs(Math.floor(c / W) - ez); return 1.35 * (Math.max(a, b) + 0.414 * Math.min(a, b)); };
    const push = (c: number, k: number) => { let i = H.length; H.push(c); K.push(k); while (i) { const p = (i - 1) >> 1; if (K[p] <= k) break; H[i] = H[p]; K[i] = K[p]; i = p; } H[i] = c; K[i] = k; }, pop = () => { const c = H[0], a = H.pop()!, k = K.pop()!, L = H.length; if (L) { let i = 0; for (;;) { let q = i * 2 + 1; if (q >= L) break; if (q + 1 < L && K[q + 1] < K[q]) q++; if (K[q] >= k) break; H[i] = H[q]; K[i] = K[q]; i = q; } H[i] = a; K[i] = k; } return c; };
    this.g[s] = 0; this.mark[s] = n; this.from[s] = -1; push(s, h(s)); let left = 42000; while (H.length && left--) { const c = pop(); if (c === e) { const out: Step[] = []; for (let q = e; q !== -1; q = this.from[q]) out.push(this.mid(q)); out.reverse(); /* drawn tight */ const t: Step[] = off ? [s0] : []; let i = 0; while (i < out.length - 1) { let j = Math.min(out.length - 1, i + 28); while (j > i + 1 && !this.line(out[i], out[j])) j--; t.push(out[j]); i = j; } return t; }
      const cx = c % W; for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { if (!i && !j || cx + i < 0 || cx + i >= W) continue; const q = c + i + j * W; if (q < 0 || q >= W * W || this.shut[q] || i && j && (this.shut[c + i] || this.shut[c + j * W]) || !this.pass(c, i, j)) continue; const g = this.g[c] + (i && j ? 1.414 : 1); if (this.mark[q] === n && this.g[q] <= g) continue; this.mark[q] = n; this.g[q] = g; this.from[q] = c; push(q, g + h(q)); } } return null;
  }
}
