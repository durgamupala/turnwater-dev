import type { P3, Solids } from './solids';
import { HOME } from '../next/town';
import { FLOOR } from '../next/home';
import { ARCH } from '../next/house';
import { WALL_X } from '../next/indoor';
import { LANES, PAVE, wx, wz, Y } from './town';
/* The way on foot between any two places of the town, so that the gold mark leads round the corner and not through a house. Corners
   and stretches of road are joined wherever a body can walk straight from one to the other. */
const mid = ([a, b]: readonly [number, number]) => (a + b) / 2, lane = mid(LANES.back);
export class Ways {
  private at: [number, number][] = []; private to: [number, number][][] = []; private known = new Map<string, { c: { x: number; z: number; far: number } | null; lost: number }>();
  /** a wall fell: look again */ again() { this.at = []; this.kept = null; }  private kept: { id: string; D: number[]; P: number[]; left: number } | null = null;
  constructor(private solids: Solids) { }
  /** straight there, with room for your shoulders? */
  private free(x: number, z: number, u: number, v: number) { const L = Math.hypot(u - x, v - z); if (L < 0.4) return true; const d = { x: (u - x) / L, y: 0, z: (v - z) / L }; return this.solids.ray({ x, y: Y + 0.75, z }, d, L, 0.2, true).t >= L - 0.05; }
  private build() {
    const put = (s: number, w: number) => this.at.push([wx(s), wz(w)]); for (let s = -6; s <= 72; s += 6) for (const w of [-4.4, 0, 4.4]) put(s, w); for (const c of LANES.cut) for (const w of [5.2, 8, 12, 16, lane]) for (const o of [-0.9, 0.7]) put(mid(c) + o, w); for (let s = -3; s <= 64; s += 5.5) for (const w of [lane - 0.9, lane + 0.8]) put(s, w); for (const w of [-5.5, -9, -13]) put(21.4, w); put(18, -20); put(15.2, 5.6); put(15.2, 7.6); put(15.2, 9); for (const w of [-4.4, 0, 4.4, 8, 12, 16, 20.4, 24]) put(-7, w); put(-4, 20.4); for (const s of [67, 71, 74]) put(s, lane);
    /* your rooms and the shop: wherever a body can stand between the furniture */ const out = this.at.length, spot = (x: number, z: number, y: number) => { if (!this.solids.touches(x, z, y, 0.22)) this.at.push([x, z]); }; for (const [x, z] of [[-1.2, -3.8], [-1.2, -4.5], [-1.2, -5.3], [WALL_X - 0.6, ARCH.z], [WALL_X, ARCH.z], [WALL_X + 0.6, ARCH.z]]) this.at.push([HOME.x + x, HOME.z + z]); for (let x = -5; x <= 5; x += 0.8) for (let z = -3.6; z <= 3.6; z += 0.8) spot(HOME.x + x, HOME.z + z, FLOOR); for (let s = 10; s < 16; s += 0.8) for (let w = 7.6; w < 10.8; w += 0.8) spot(wx(s), wz(w), Y + PAVE); /* the way along the counter, on your side of it, is narrow */ for (let s = 11; s < 15.4; s += 0.7) put(s, 8);
    this.to = this.at.map((a, i) => this.at.flatMap((b, j) => { const L = Math.hypot(a[0] - b[0], a[1] - b[1]); return j !== i && L < (i >= out || j >= out ? 2.6 : 26) && this.free(a[0], a[1], b[0], b[1]) ? [[j, L] as [number, number]] : []; }));
  }
  /** the first corner on the way and how far it is in all; null when you can walk straight there, or no way is known */
  next(from: P3, x: number, z: number): { x: number; z: number; far: number } | null { const c = this.find(from, x, z), id = `${x.toFixed(0)},${z.toFixed(0)}`, was = this.known.get(id); /* for a step or two between the corners no way may be seen: keep the last one */ if (c === undefined) return was && was.lost++ < 6 ? was.c : null; this.known.set(id, { c, lost: 0 }); return c; }
  /** the whole way as points, yourself first; just the two ends when you can walk straight there, null when none is known */
  path(from: P3, x: number, z: number): { x: number; z: number }[] | null { const c = this.find(from, x, z); if (c === undefined) return null; const o = [{ x: from.x, z: from.z }]; if (c) for (let i = this.first; i >= 0; i = this.P[i]) o.push({ x: this.at[i][0], z: this.at[i][1] }); o.push({ x, z }); return o; }
  private P: number[] = []; private first = -1;
  private find(from: P3, x: number, z: number): { x: number; z: number; far: number } | null | undefined {
    if (!this.at.length) this.build(); if (this.free(from.x, from.z, x, z)) return null; const n = this.at.length;
    /* backwards from the goal, so that every corner knows what is left. A goal stands still for many questions: what the corners know is kept for a while */ const id = `${x.toFixed(2)},${z.toFixed(2)}`; let K = this.kept; if (K?.id !== id || K.left-- <= 0) { const D = new Array<number>(n).fill(1e9), P = new Array<number>(n).fill(-1), done = new Array<boolean>(n).fill(false);
    let any = false; for (const slack of [0, 2.4]) { for (let i = 0; i < n; i++) { const [a, b] = this.at[i], L = Math.hypot(a - x, b - z); if (L < 30 && (slack ? L < slack : this.free(a, b, x, z))) { D[i] = L; any = true; } } if (any) break; } if (!any) return undefined;
    for (;;) { let i = -1; for (let k = 0; k < n; k++) if (!done[k] && D[k] < 1e9 && (i < 0 || D[k] < D[i])) i = k; if (i < 0) break; done[i] = true; for (const [j, L] of this.to[i]) if (D[i] + L < D[j]) { D[j] = D[i] + L; P[j] = i; } } K = this.kept = { id, D, P, left: 12 }; } const { D, P } = K;
    /* the shortest first: the first that can be seen is the best */ let best = -1, far = 1e9; const near: [number, number][] = []; for (let i = 0; i < n; i++) { const L = Math.hypot(this.at[i][0] - from.x, this.at[i][1] - from.z); if (L < 32 && D[i] < 1e9) near.push([L + D[i], i]); } near.sort((p, q) => p[0] - q[0]); for (const [L, i] of near) if (this.free(from.x, from.z, ...this.at[i])) { best = i; far = L; break; } if (best < 0) return undefined;
    /* as far along the way as you can see */ while (P[best] >= 0 && this.free(from.x, from.z, ...this.at[P[best]])) best = P[best]; this.P = P; this.first = best; return { x: this.at[best][0], z: this.at[best][1], far };
  }
}
