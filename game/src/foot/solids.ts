/* Everything you can bump into: turned boxes standing on the ground. Walking, the camera, shots and enemies all read this one list. */
import type { Shell } from './shell';
export interface Solid { x: number; z: number; /** turn about y, as three.js rotation.y */ turn: number; hx: number; hz: number; y0: number; y1: number; /** what it is, for a door or a crate that goes away */ id?: string; /** the camera and shots pass (a chair, a fence rail) */ thin?: boolean; /** only keeps your feet away from something drawn: a gun and a hand ask the drawn thing itself (skin.ts) */ fill?: boolean; /** the camera passes: small enough to be cut away in front of you (cine.ts, seeThrough) */ small?: boolean; /** only the camera stops here: a canopy */ eye?: boolean; /** the last ray that asked it */ asked?: number; /** a barrel: feet go round its belly (radius, m) and do not catch on corners it has not got */ round?: number; off?: boolean }
interface P2 { x: number; z: number }
export interface P3 { x: number; y: number; z: number }
/** how high you step up without climbing */
export const STEP_UP = 0.36, TALL = 1.75, LOW: [number, number] = [0.8, 1.3];
const CELL = 4, key = (i: number, j: number) => i * 4096 + j;

/** what stands in the street without a box of its own (window sills, shafts of the cart, house corners): measured by lab/footwalk/through.cjs, as s, w, half sizes */
export const gaps = (solids: Solids, list: number[][], y: number, at: (s: number, w: number) => { x: number; z: number }) => list.map(([s, w, hx, hz]) => solids.add({ ...at(s, w), turn: 0, hx, hz, y0: y, y1: y + 1.7, thin: true, fill: true }));

export class Solids {
  list: Solid[] = []; private grid = new Map<number, Solid[]>(); private asks = 0;
  /** round things that move: people, a cart */ bodies: { x: number; z: number; r: number; /** how high the eyes are over the ground, m */ eyes?: number; /** how much room he has made for you, m */ give?: number; /** the most he makes, m: who stands on open ground can be walked round, never through */ most?: number }[] = [];
  /** buildings you walk through, given as triangles */ shells: Shell[] = [];
  /** a roof close over your head */ roofed(p: P3) { return this.shells.some((s) => s.above(p.x, p.z, p.y + 1.7, 3.2) < 3.2); }
  /** the ground with nothing on it */ ground: (x: number, z: number) => number = () => 0;
  add(s: Solid): Solid { this.list.push(s); this.cells(s, (k) => { const g = this.grid.get(k); if (g) g.push(s); else this.grid.set(k, [s]); }); return s; }
  remove(s: Solid) { const i = this.list.indexOf(s); if (i < 0) return; this.list.splice(i, 1); this.cells(s, (k) => { const g = this.grid.get(k); if (g) this.grid.set(k, g.filter((q) => q !== s)); }); }
  private cells(s: Solid, f: (k: number) => void) { const c = Math.abs(Math.cos(s.turn)), n = Math.abs(Math.sin(s.turn)), rx = s.hx * c + s.hz * n, rz = s.hx * n + s.hz * c; for (let i = Math.floor((s.x - rx) / CELL); i <= Math.floor((s.x + rx) / CELL); i++) for (let j = Math.floor((s.z - rz) / CELL); j <= Math.floor((s.z + rz) / CELL); j++) f(key(i, j)); }
  near(x: number, z: number, r: number): Set<Solid> { const o = new Set<Solid>(); for (let i = Math.floor((x - r) / CELL); i <= Math.floor((x + r) / CELL); i++) for (let j = Math.floor((z - r) / CELL); j <= Math.floor((z + r) / CELL); j++) for (const s of this.grid.get(key(i, j)) ?? []) if (!s.off) o.add(s); return o; }
  /** what your feet stand on here: the ground, or the top of anything low enough to step onto */
  floor(x: number, z: number, y: number) { let h = this.ground(x, z); for (const s of this.near(x, z, 0.05)) if (s.y1 > h && s.y1 <= y + STEP_UP) { const [a, b] = local(s, x, z); if (s.round ? a * a + b * b <= s.round * s.round : Math.abs(a) <= s.hx && Math.abs(b) <= s.hz) h = s.y1; } for (const s of this.shells) h = Math.max(h, s.floor(x, z, y + STEP_UP)); return h; }
  /** walk a round body by (dx, dz): it slides along whatever it meets. True when something was in the way */
  move(p: P3, r: number, dx: number, dz: number, tall = TALL): boolean {
    const L = Math.hypot(dx, dz), n = Math.max(1, Math.ceil(L / (r * 0.5))); let hit = false;
    for (let i = 0; i < n; i++) { p.x += dx / n; p.z += dz / n; for (let k = 0; k < 3; k++) if (!this.out(p, r, tall)) break; else hit = true; }
    return hit;
  }
  /** would a body of radius r standing here touch anything? */
  touches(x: number, z: number, y: number, r: number) { for (const s of this.near(x, z, r)) { if (s.eye || s.y1 <= y + STEP_UP || s.y0 >= y + TALL) continue; const [a, b] = local(s, x, z); if (Math.hypot(Math.max(0, Math.abs(a) - s.hx), Math.max(0, Math.abs(b) - s.hz)) < r) return true; } return this.bodies.some((b) => Math.hypot(b.x - x, b.z - z) < b.r + r - (b.give ?? 0)); }
  /** the next step of a stair: too high from here, but not from the step that lies before it. Without this nobody gets up a stair whose steps are less deep than he is broad. x, z = the nearest point of it */
  private next(s: Solid, x: number, z: number, px: number, pz: number, y: number) { if (s.y1 > y + 2.4 * STEP_UP) return false; const l = Math.hypot(px - x, pz - z); if (l < 0.02) return false; const k = 0.06 / l, h = this.floor(x + (px - x) * k, z + (pz - z) * k, y); return h > y + 0.08 && s.y1 <= h + STEP_UP + 0.01; }
  private out(p: P3, r: number, tall: number) {
    let any = false; for (const s of this.near(p.x, p.z, r + 0.1)) {
      if (s.y1 <= p.y + STEP_UP || s.y0 >= p.y + tall) continue; const [a, b] = local(s, p.x, p.z), o = s.round ? Math.min(1, s.round / (Math.hypot(a, b) || 1)) : 0, qa = s.round ? a * o : Math.max(-s.hx, Math.min(s.hx, a)), qb = s.round ? b * o : Math.max(-s.hz, Math.min(s.hz, b)); let ea = a - qa, eb = b - qb, d = Math.hypot(ea, eb);
      if (d >= r) continue; { const c = Math.cos(s.turn), n = Math.sin(s.turn); if (this.next(s, s.x + qa * c + qb * n, s.z - qa * n + qb * c, p.x, p.z, p.y)) continue; } if (d < 1e-6) { const ga = s.hx - Math.abs(a), gb = s.hz - Math.abs(b); if (ga < gb) { ea = Math.sign(a) || 1; eb = 0; d = -ga; } else { ea = 0; eb = Math.sign(b) || 1; d = -gb; } } else { ea /= d; eb /= d; }
      const k = r - d + 1e-4, c = Math.cos(s.turn), n = Math.sin(s.turn); p.x += (ea * c + eb * n) * k; p.z += (-ea * n + eb * c) * k; any = true;
    }
    for (const b of this.bodies) { const ex = p.x - b.x, ez = p.z - b.z, d = Math.hypot(ex, ez), R = r + b.r - (b.give ?? 0), k = R - d; if (k > 0 && d > 1e-4) { const u = ex / d, v = ez / d; /* always a little to the same side, so nobody meets head on and stops; but never to the side where a wall or a counter leaves no way past him */ const g = this.shut(b, v, -u, R, p.y) && !this.shut(b, -v, u, R, p.y) ? -1 : 1; p.x += (u * 0.86 + v * 0.62 * g) * k; p.z += (v * 0.86 - u * 0.62 * g) * k; any = true; } }
    for (const s of this.shells) if (s.out(p, r, p.y + STEP_UP, p.y + tall - 0.1)) any = true;
    return any;
  }
  /** no room to pass somebody on this side of him */
  private shut(b: P2, dx: number, dz: number, R: number, y: number) { const q = this.probe; q.x = b.x + dx * (R + 0.02); q.z = b.z + dz * (R + 0.02); q.y = y; const x = q.x, z = q.z, r = R * 0.45; for (const s of this.near(x, z, r)) { if (s.y1 <= y + STEP_UP || s.y0 >= y + TALL) continue; const [e, f] = local(s, x, z); if (Math.hypot(Math.max(0, Math.abs(e) - s.hx), Math.max(0, Math.abs(f) - s.hz)) < r) return true; } return this.shells.some((s) => s.out(q, r, y + STEP_UP, y + TALL - 0.1)); }
  private probe: P3 = { x: 0, y: 0, z: 0 };
  /** whoever stands in your way makes room when you want to pass: he draws himself in, further the longer you wait, and nobody can ever shut you in. `way` = where you want to go, `on` = you get on */
  yield(p: P3, r: number, dt: number, wx: number, wz: number, on: boolean) { for (const b of this.bodies) { const ex = b.x - p.x, ez = b.z - p.z, d = Math.hypot(ex, ez), g = b.give ?? 0; if (b.r > 0 && !on && d < r + b.r + 0.12 && ex * wx + ez * wz > -0.1 * d) b.give = Math.min(b.most ?? b.r + r * 0.4, g + dt * 0.22); else if (g && d > r + b.r) b.give = Math.max(0, g - dt * 0.6); } }
  /** how far a ray gets before something solid, up to max. `fat` thickens every box, so the camera keeps off the walls */
  ray(o: P3, d: P3, max: number, thick = 0, all: boolean | 'eye' = false): { t: number; hit: Solid | null } {
    let t = max, hit: Solid | null = null; const me = ++this.asks, n = Math.ceil(max / 2); let ci = 1e9, cj = 0, ck = 0, cl = 0;
    for (let i = 0; i <= n; i++) { const X = o.x + d.x * max * i / n, Z = o.z + d.z * max * i / n, i0 = Math.floor((X - 1.5) / CELL), i1 = Math.floor((X + 1.5) / CELL), j0 = Math.floor((Z - 1.5) / CELL), j1 = Math.floor((Z + 1.5) / CELL); if (i0 === ci && i1 === cj && j0 === ck && j1 === cl) continue; ci = i0; cj = i1; ck = j0; cl = j1; for (let u = i0; u <= i1; u++) for (let j = j0; j <= j1; j++) { const cell = this.grid.get(key(u, j)); if (cell) for (const s of cell) {
      if (s.asked === me || s.off || s.thin && all !== true || s.fill && all === true || (all === 'eye' ? s.small : s.eye)) continue; s.asked = me; const c = Math.cos(s.turn), m = Math.sin(s.turn), a = (o.x - s.x) * c - (o.z - s.z) * m, b = (o.x - s.x) * m + (o.z - s.z) * c, da = d.x * c - d.z * m, db = d.x * m + d.z * c; let lo = 0, hi = t, fat = thick; if (all === 'eye') { /* already closer than that: it must be able to go away from it again */ const near = Math.hypot(Math.max(0, Math.abs(a) - s.hx), Math.max(0, Math.abs(b) - s.hz), Math.max(0, s.y0 - o.y, o.y - s.y1)); if (near < 0.001) continue; fat = Math.min(fat, near * 0.7); }
      for (const [q, v, h0, h1] of [[a, da, -s.hx - fat, s.hx + fat], [b, db, -s.hz - fat, s.hz + fat], [o.y, d.y, s.y0 - fat, s.y1 + fat]] as const) { if (Math.abs(v) < 1e-7) { if (q < h0 || q > h1) { lo = 1; hi = 0; break; } continue; } let u = (h0 - q) / v, w = (h1 - q) / v; if (u > w) [u, w] = [w, u]; if (u > lo) lo = u; if (w < hi) hi = w; }
      if (lo <= hi && lo < t) { t = lo; hit = s; }
    } } } for (const s of this.shells) { const q = s.ray(o, d, t, thick); if (q < t) { t = q; hit = null; } } return { t, hit };
  }
  /** low enough to shoot over and high enough to hide behind */
  cover(s: Solid) { const h = s.y1 - this.ground(s.x, s.z); return h >= LOW[0] && h <= LOW[1]; }
}
/** world x, z in the box's own frame */
export function local(s: Solid, x: number, z: number): [number, number] { const c = Math.cos(s.turn), n = Math.sin(s.turn), a = x - s.x, b = z - s.z; return [a * c - b * n, a * n + b * c]; }
