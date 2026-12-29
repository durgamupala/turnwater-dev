import { local, type Solids } from '../../foot/solids';
import type { P2 } from '../map';
/* The way on foot to one place, round everything solid. The ground is looked at in small squares, once for each part and a few at a time so that no picture waits;
   from the goal outwards every square learns which one is next. So the line can start wherever he stands, also in the bakery. */
const Q = 0.3, BODY = 0.34, ROOM = 0.75;
export class Route {
  private w: number; private h: number; private x0: number; private z0: number; private cost: Uint8Array; private to: Int32Array; private far: Float32Array; private i = 0; ready = false;
  constructor(private solids: Solids, way: P2[], private y = 0, more = 22) {
    const X = way.map((p) => p[0]), Z = way.map((p) => p[1]); this.x0 = Math.min(...X) - more; this.z0 = Math.min(...Z) - more; this.w = Math.ceil((Math.max(...X) + more - this.x0) / Q); this.h = Math.ceil((Math.max(...Z) + more - this.z0) / Q);
    const n = this.w * this.h; this.cost = new Uint8Array(n); this.to = new Int32Array(n).fill(-1); this.far = new Float32Array(n).fill(1e9); this.goal = way[way.length - 1];
  }
  readonly goal: P2;
  /** how near something solid is here: 0 no room to stand, 3 close by, 1 free */
  private look(x: number, z: number) { let near = false; for (const s of this.solids.near(x, z, ROOM)) { if (s.eye || s.y1 <= this.y + 0.36 || s.y0 >= this.y + 1.75) continue; const [a, b] = local(s, x, z), d = s.round ? Math.hypot(a, b) - s.round : Math.hypot(Math.max(0, Math.abs(a) - s.hx), Math.max(0, Math.abs(b) - s.hz)); if (d < BODY) return 0; if (d < ROOM) near = true; } return near ? 3 : 1; }
  private cell(x: number, z: number) { const i = Math.floor((x - this.x0) / Q), j = Math.floor((z - this.z0) / Q); return i < 0 || j < 0 || i >= this.w || j >= this.h ? -1 : j * this.w + i; }
  private mid(c: number): P2 { return [this.x0 + (c % this.w + 0.5) * Q, this.z0 + (Math.floor(c / this.w) + 0.5) * Q]; }
  /** a little of the work; true when the way is known */
  work(squares = 1500) { if (this.ready) return true; const n = this.cost.length; for (const end = Math.min(n, this.i + squares); this.i < end; this.i++) { const [x, z] = this.mid(this.i); this.cost[this.i] = this.look(x, z); } if (this.i >= n) { this.spread(); this.ready = true; } return this.ready; }
  /** the nearest square to this place where one can stand */
  private stand(x: number, z: number, known = false) { let best = -1, d = 1e9; for (let j = -5; j <= 5; j++) for (let i = -5; i <= 5; i++) { const c = this.cell(x + i * Q, z + j * Q); if (c < 0 || !this.cost[c] || known && this.far[c] >= 1e9) continue; const m = this.mid(c), e = Math.hypot(m[0] - x, m[1] - z); if (e < d) { d = e; best = c; } } return best; }
  private spread() {
    const g = this.stand(...this.goal); if (g < 0) return; const W = this.w, far = this.far, cost = this.cost, heap: [number, number][] = [[0, g]]; far[g] = 0;
    const up = (v: [number, number]) => { let i = heap.push(v) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= v[0]) break; heap[i] = heap[p]; i = p; } heap[i] = v; }, pop = () => { const top = heap[0], v = heap.pop()!; if (heap.length) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[c][0] >= v[0]) break; heap[i] = heap[c]; i = c; } heap[i] = v; } return top; };
    while (heap.length) { const [d, c] = pop(); if (d > far[c] + 1e-4) continue; const i = c % W; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { if (!di && !dj || i + di < 0 || i + di >= W) continue; const n = c + dj * W + di; if (n < 0 || n >= cost.length || !cost[n] || di && dj && (!cost[c + di] || !cost[c + dj * W])) continue; const e = d + Math.hypot(di, dj) * Q * cost[n]; if (e < far[n] - 1e-4) { far[n] = e; this.to[n] = c; up([e, n]); } } }
  }
  /** can one walk straight from a to b, with the same room as elsewhere on the way? */
  private free(a: P2, b: P2) { const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(L / (Q * 0.5)); let least = 1; for (let i = 1; i < n; i++) { const c = this.cell(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n); if (c < 0 || !this.cost[c]) return 0; if (this.cost[c] === 3) least = 0.5; } return least; }
  /** from here to the goal, himself first; null where there is no way */
  path(x: number, z: number): P2[] | null {
    if (!this.ready) return null; let c = this.stand(x, z, true); if (c < 0) return null; const all: P2[] = []; while (c >= 0 && all.length < 2000) { all.push(this.mid(c)); c = this.to[c]; } all.push(this.goal);
    const out: P2[] = [[x, z]]; let i = 0; while (i < all.length - 1) { let j = i + 1; for (let k = Math.min(all.length - 1, i + 60); k > i + 1; k--) { const f = this.free(out[out.length - 1], all[k]); if (f === 1 || f && this.tight(all, i, k)) { j = k; break; } } out.push(all[j]); i = j; } return out;
  }
  /** it is narrow there anyway */ private tight(all: P2[], i: number, k: number) { for (let q = i; q <= k; q++) { const c = this.cell(...all[q]); if (c >= 0 && this.cost[c] === 3) return true; } return false; }
}
export const long = (p: P2[]) => { let L = 0; for (let i = 1; i < p.length; i++) L += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); return L; };
