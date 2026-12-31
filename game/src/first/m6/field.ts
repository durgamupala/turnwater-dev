import type { Solid, Solids } from '../../foot/solids';
import type { P3 } from '../sim';
/* THE FIELD, as numbers: hills, what grows where, what stands there, and the fire. No pictures here.
   x grows to the east, towards Saltanat; z = 0 is the lane between the farm and her camp. */
export const X0 = 1866, X1 = 2184, Z0 = -90, Z1 = 90, C = 3, NX = Math.round((X1 - X0) / C), NZ = Math.round((Z1 - Z0) / C);
const cl = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v)), sm = (a: number, b: number, x: number) => { const t = cl((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, mix = (a: number, b: number, t: number) => a + (b - a) * t;
const h2 = (i: number, j: number) => { let n = Math.imul(i, 374761393) + Math.imul(j, 668265263) | 0; n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
export const noise = (x: number, y: number) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, s = f * f * (3 - 2 * f), t = g * g * (3 - 2 * g); return mix(mix(h2(i, j), h2(i + 1, j), s), mix(h2(i, j + 1), h2(i + 1, j + 1), s), t); };
/** the lane winds a little */ export const lane = (x: number) => 2.2 * Math.sin((x - 1900) / 38), LANE = 2.6;
/** soft hills; flat where people stand close together; the land rises behind the hedges */
export const height = (x: number, z: number) => { const far = Math.max(X0 - 4 - x, x - X1 - 4, Z0 - 4 - z, z - Z1 - 4, 0); return 1.5 * Math.sin(x / 47) * Math.cos(z / 39) * sm(3, 22, Math.abs(z - lane(x))) + 0.9 * (noise(x / 24, z / 24) - 0.5) * sm(2, 9, Math.abs(z - lane(x))) + far * 0.035 + 16 * sm(60, 420, far) * noise(x / 160, z / 160); };
/** strips of standing grain: x0, x1, z0, z1 */ export const GRAIN: [number, number, number, number][] = [[1902, 1983, 7, 66], [1902, 1983, -66, -7], [2092, 2154, 7, 74], [2092, 2154, -74, -7]];
export type Kind = 'stook' | 'rick' | 'barn' | 'crates' | 'cart' | 'bags' | 'trough' | 'tent' | 'hedge' | 'sacks' | 'post';
export interface Thing { k: Kind; x: number; z: number; hx: number; hz: number; h: number; turn: number; id?: string; s?: Solid; /** burnt down or run over */ gone?: boolean }
const T = (k: Kind, x: number, z: number, hx: number, hz: number, h: number, turn = 0, id?: string): Thing => ({ k, x, z, hx, hz, h, turn, id });
export const RICKS = [{ id: 'rick_s', name: 'the south rick', x: 2036, z: -34 }, { id: 'rick_m', name: 'the big rick', x: 2052, z: 9 }, { id: 'rick_n', name: 'the north rick', x: 2030, z: 38 }] as const;
export const CAMP6 = { x: 2168, z: 0 }, FARM = { x: 1884, z: 0 };
export function things(): Thing[] {
  const l: Thing[] = [T('barn', 1878, 24, 4.6, 3.4, 4.2, 0, 'barn'), T('trough', 1890, 9, 1.3, 0.45, 0.8, 0, 'trough'), T('cart', 1889, -10, 1.6, 0.8, 1.3, 0.3), T('sacks', 1893, -6.4, 0.9, 0.55, 0.9), T('crates', 1887, -18, 1.2, 0.6, 1.1),
    ...RICKS.map((r) => T('rick', r.x, r.z, 3.1, 2.2, 3.6, 0.2, r.id)), T('cart', 2010, -6, 1.6, 0.8, 1.3, 1.2), T('cart', 2072, 17, 1.6, 0.8, 1.3, 0.4), T('crates', 2068, -20, 1.2, 0.6, 1.1, 0.4), T('bags', 2078, 6, 0.4, 1.8, 0.95), T('bags', 2078, -8, 0.4, 1.8, 0.95),
    T('tent', 2166, 14, 2.4, 2.3, 2.8, 0.1), T('tent', 2172, 24, 2.4, 2.3, 2.8, -0.2), T('tent', 2167, -15, 2.4, 2.3, 2.8, 0.2), T('tent', 2174, -26, 2.4, 2.3, 2.8, 0), T('crates', 2162, 6, 0.6, 1.1, 1.05, 0, 'torches'), T('cart', 2171, 4, 1.6, 0.8, 1.3, 1.4), T('sacks', 2163, -7, 0.6, 0.9, 0.9), T('post', 2160, -28, 0.08, 0.08, 1.3), T('post', 2160, -36, 0.08, 0.08, 1.3)];
  for (let i = 0; i < 9; i++) for (let j = -7; j <= 7; j++) { const x = 1996 + i * 9.6 + (h2(i, j + 40) - 0.5) * 4, z = j * 8.4 + (h2(i + 9, j) - 0.5) * 4; if (Math.abs(z - lane(x)) < 5 || h2(i + 3, j + 7) < 0.13) continue; if (l.some((t) => Math.hypot(t.x - x, t.z - z) < Math.max(t.hx, t.hz) + 2.4)) continue; l.push(T('stook', x, z, 0.62, 0.62, 1.4, h2(i, j) * 3)); }
  /* hedges with stone at their foot all round: the edge of the fields */ for (let x = X0 + 4; x < X1; x += 8) for (const z of [Z0 + 1.2, Z1 - 1.2]) l.push(T('hedge', x, z, 4.05, 1.1, 2.5, 0)); for (let z = Z0 + 4; z < Z1; z += 8) for (const x of [X0 + 1.2, X1 - 1.2]) l.push(T('hedge', x, z, 1.1, 4.05, 2.5, 0));
  return l;
}
/** what a piece of ground is: nothing to burn, stubble, standing grain; then it burns, then it's black */
export const NONE = 0, STUB = 1, STAND = 2, CUT = 3, BLACK = 4;
export class Field {
  kind = new Uint8Array(NX * NZ); /** 0 = cold, 0..1 = catching, above = burning, seconds left */ hot = new Float32Array(NX * NZ); /** pictures watch this */ v = 0; wind = { x: 0.3, z: 0.1, v: 1 }; full = 0; list = things(); private wait = 0; burning: number[] = []; /** how quickly it goes on, 1 = usual */ rage = 1;
  constructor(private R: () => number) { this.reset(); }
  static at(x: number, z: number) { const i = Math.floor((x - X0) / C), j = Math.floor((z - Z0) / C); return i < 0 || j < 0 || i >= NX || j >= NZ ? -1 : j * NX + i; }
  static mid(k: number): [number, number] { return [X0 + ((k % NX) + 0.5) * C, Z0 + (Math.floor(k / NX) + 0.5) * C]; }
  reset() { this.full = 0; this.hot.fill(0); this.burning = []; for (let k = 0; k < this.kind.length; k++) { const [x, z] = Field.mid(k); let q = Math.abs(z - lane(x)) < LANE + 1 || x < 1897 || x > 2157 ? NONE : STUB; if (GRAIN.some((g) => x > g[0] && x < g[1] && z > g[2] && z < g[3])) { q = STAND; this.full++; } this.kind[k] = q; } for (const t of this.list) { t.gone = false; if (t.s) t.s.off = false; } this.v++; }
  /** how much of the grain still stands, 0..1 */ get left() { let n = 0; for (let k = 0; k < this.kind.length; k++) if (this.kind[k] === STAND && this.hot[k] <= 1) n++; return n / this.full; }
  what(x: number, z: number) { const k = Field.at(x, z); return k < 0 ? NONE : this.kind[k]; } burns(x: number, z: number) { const k = Field.at(x, z); return k >= 0 && this.hot[k] > 1; }
  light(x: number, z: number, r = 0) { const n = Math.ceil(r / C); let hit = false; for (let a = -n; a <= n; a++) for (let b = -n; b <= n; b++) { const k = Field.at(x + a * C, z + b * C); if (k < 0 || this.hot[k] > 1 || Math.hypot(a, b) * C > r + 0.1) continue; if (this.kind[k] === STAND || this.kind[k] === STUB) { this.set(k); hit = true; } } return hit; }
  private set(k: number) { this.hot[k] = this.kind[k] === STAND ? 12 + this.R() * 6 : 4 + this.R() * 3; this.burning.push(k); this.v++; }
  /** beaten out: it stays black there and doesn't burn again */ out(x: number, z: number, r: number) { let n = 0; for (const k of this.burning) { const [a, b] = Field.mid(k); if (Math.hypot(a - x, b - z) < r) { this.hot[k] = 0; this.kind[k] = BLACK; n++; } } if (n) { this.burning = this.burning.filter((k) => this.hot[k] > 1); this.v++; } return n; }
  /** cut or ploughed: nothing left to burn */ cut(x: number, z: number, r = 1.5) { let n = 0; const q = Math.ceil(r / C); for (let a = -q; a <= q; a++) for (let b = -q; b <= q; b++) { const k = Field.at(x + a * C, z + b * C); if (k < 0) continue; const [u, w] = Field.mid(k); if (Math.hypot(u - x, w - z) > Math.max(r, 1.5) || this.hot[k] > 1 || ![STAND, STUB].includes(this.kind[k])) continue; this.kind[k] = CUT; n++; } if (n) this.v++; return n; }
  step(dt: number) { this.wait -= dt; if (this.wait > 0) return; const d = 0.2; this.wait += d; if (this.wait < 0) this.wait = 0; if (!this.burning.length) return; const wl = Math.hypot(this.wind.x, this.wind.z) || 1, wx = this.wind.x / wl, wz = this.wind.z / wl, W = this.wind.v; let ch = false; const more: number[] = [];
    for (const k of this.burning) { this.hot[k] -= d; if (this.hot[k] <= 1) { this.hot[k] = 0; this.kind[k] = BLACK; ch = true; continue; } const i = k % NX, j = Math.floor(k / NX); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) { if (!a && !b) continue; const p = i + a, q = j + b; if (p < 0 || q < 0 || p >= NX || q >= NZ) continue; const o = q * NX + p; if (this.hot[o] > 1 || this.kind[o] !== STAND && this.kind[o] !== STUB) continue; const l = Math.hypot(a, b), w = (a * wx + b * wz) / l; this.hot[o] += d * this.rage * (this.kind[o] === STAND ? 0.16 : 0.10) * Math.max(0.05, 0.45 + W * (0.35 + w)) / l * (0.6 + 0.8 * this.R()); if (this.hot[o] > 1) more.push(o); } }
    for (const o of more) { this.hot[o] = 0; this.set(o); } if (ch) { this.burning = this.burning.filter((k) => this.hot[k] > 1); this.v++; }
    for (const t of this.list) if ((t.k === 'stook' || t.k === 'rick') && !t.gone && this.burns(t.x, t.z) && this.R() < d * 0.12) this.lose(t); }
  lose(t: Thing) { t.gone = true; if (t.s) t.s.off = true; this.v++; }
  /** the nearest flame to somebody */ near(x: number, z: number, max = 60): { x: number; z: number; d: number } | null { let b: { x: number; z: number; d: number } | null = null; for (const k of this.burning) { const [a, c] = Field.mid(k), d = Math.hypot(a - x, c - z); if (d < (b?.d ?? max)) b = { x: a, z: c, d }; } return b; }
}
export function stand(S: Solids, f: Field) { for (const t of f.list) { const y = height(t.x, t.z); t.s = { x: t.x, z: t.z, turn: t.turn, hx: t.hx, hz: t.hz, y0: y - 1, y1: y + t.h, id: t.id, ...(t.k === 'stook' ? { round: t.hx } : {}) } as Solid; S.add(t.s); } }
/** how far a ray gets before the ground */ export function ray(o: P3, d: P3, max: number) { let t = 0.5; while (t < max) { const h = o.y + d.y * t - height(o.x + d.x * t, o.z + d.z * t); if (h < 0) return t; t += Math.max(0.4, h * 0.6); } return max; }
