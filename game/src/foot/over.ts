import * as THREE from 'three';
import type { Hero } from './hero';
import { STEP_UP, local, type Solid } from './solids';
/* He walks at something low and climbs over it by himself: his left hand goes on top, the right foot steps up, the left one follows, and he
   steps down on the other side. The right arm is not needed, so he can carry his loaf over. Everything is measured before he begins: how high,
   how deep, whether there is room to stand behind it and nothing above it. `u` = metres from its near side, the way he goes. */
type Key = [t: number, u: number, y: number];
export interface Climb { /** ankles, in the world */ feet: [THREE.Vector3, THREE.Vector3]; /** how far each shoe is tipped, toes down, rad */ tip: [number, number]; /** 0..1 how firmly each stands on something */ on: [number, number]; /** 0..1 how much of all this */ k: number }
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), ss = (x: number) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); }, ANKLE = 0.095;
const HIGHEST = 1.22, DEEPEST = 1.12;
interface Plan { dx: number; dz: number; /** from him to its near side */ near: number; deep: number; high: number; /** the ground behind it, against his own */ far: number }
/** a smooth line through all keys that never swings past them */
function along(K: Key[], t: number): [number, number] {
  if (t <= K[0][0]) return [K[0][1], K[0][2]]; const n = K.length - 1; if (t >= K[n][0]) return [K[n][1], K[n][2]]; let i = 0; while (t > K[i + 1][0]) i++;
  const f = (c: 1 | 2) => { const d = (j: number) => (K[j + 1][c] - K[j][c]) / (K[j + 1][0] - K[j][0]), m = (j: number) => { if (j === 0 || j === n) return 0; const a = d(j - 1), b = d(j); return a * b <= 0 ? 0 : 2 * a * b / (a + b); }, h = K[i + 1][0] - K[i][0], s = (t - K[i][0]) / h, s2 = s * s, s3 = s2 * s; return (2 * s3 - 3 * s2 + 1) * K[i][c] + (s3 - 2 * s2 + s) * h * m(i) + (3 * s2 - 2 * s3) * K[i + 1][c] + (s3 - s2) * h * m(i + 1); };
  return [f(1), f(2)];
}
export class Over {
  /** may he climb now? walk.ts says */ may = false; on = false; now: Climb = { feet: [V(), V()], tip: [0, 0], on: [0, 0], k: 0 }; /** 0..1 how far over he is */ at = 0;
  private plan: Plan | null = null; private look = 0; private pushed = 0; private T = 1; private p0 = V(); private hip: Key[] = []; private foot: [Key[], Key[]] = [[], []]; private side: [number, number] = [0, 0]; private palm = [V(), V()]; private hand = 0; private hands = 0; private deep = [[0, 0, 0, 0, 0], [0, 0, 0, 0, 0]]; private yaw = 0;
  constructor(private hero: Hero) {}
  /** what lies that way within a step, if he can get over it */
  private seek(ax: number, az: number): Plan | null {
    const H = this.hero, S = H.solids, p = H.pos, top = (x: number, z: number) => { let h = 0, s0: Solid | null = null; for (const s of S.near(x, z, 0.05)) { if (s.eye || s.y0 > p.y + HIGHEST + 1.2 || s.y1 <= p.y + 0.12) continue; const [a, b] = local(s, x, z); if (Math.abs(a) <= s.hx && Math.abs(b) <= s.hz && s.y1 - p.y > h) { h = s.y1 - p.y; s0 = s; } } return [h, s0] as const; };
    let first: Solid | null = null; for (let d = 0.2; d < 1 && !first; d += 0.05) { const [h, s] = top(p.x + ax * d, p.z + az * d); if (h > STEP_UP) first = s; } if (!first || first.id === 'door') return null;
    /* square over it: across that one of its four sides he looks at */ const [a0, b0] = local(first, p.x, p.z), [a1, b1] = local(first, p.x + ax, p.z + az), ua = a1 - a0, ub = b1 - b0, outA = Math.abs(a0) > first.hx, outB = Math.abs(b0) > first.hz, A = outA && (!outB || Math.abs(ua) > Math.abs(ub)), dir = A ? [Math.sign(ua), 0] : [0, Math.sign(ub)]; const [ex, ez] = [local(first, p.x + 1, p.z), local(first, p.x, p.z + 1)], dx = dir[0] * (ex[0] - a0) + dir[1] * (ex[1] - b0), dz = dir[0] * (ez[0] - a0) + dir[1] * (ez[1] - b0); if (dx * ax + dz * az < 0.8) return null;
    let near = -1, end = -1, high = 0; for (let d = 0; d < 2.6; d += 0.03) { let h = 0; for (const w of [-0.2, 0, 0.2]) { const q = top(p.x + dx * d - dz * w, p.z + dz * d + dx * w)[0]; h = Math.max(h, q); } if (h > HIGHEST) return null; if (h > 0.12) { if (near < 0) near = d; end = d; high = Math.max(high, h); } else if (near >= 0 && d - end > 0.35) break; }
    if (near < 0 || end - near > DEEPEST || high < STEP_UP) return null;
    /* past its end he simply walks round it */ for (const w of [-0.55, 0.55]) if (top(p.x + dx * (near + 0.1) - dz * w, p.z + dz * (near + 0.1) + dx * w)[0] < STEP_UP) return null;
    /* somebody, a wall or a roof on the other side */ const y = p.y; let far = 0; for (const d of [0.4, 0.62, 0.8]) { const x = p.x + dx * (end + d), z = p.z + dz * (end + d), g = S.ground(x, z); if (Math.abs(g - y) > 0.3 || S.touches(x, z, y, H.r)) return null; const q = { x, y, z }; S.move(q, H.r, 0, 0); if (Math.hypot(q.x - x, q.z - z) > 0.03) return null; far = S.floor(x, z, y) - y; }
    if (H.skin) for (const d of [0, 0.45, 0.9]) for (const h of [high + 0.45, high + 1.15]) { const m = near + (d - 0.45); if (m < 0) continue; if (H.skin.cut(V(p.x + dx * m, y + h, p.z + dz * m), V(p.x + dx * (m + 0.45 + (d === 0.9 ? end - near : 0)), y + h, p.z + dz * (m + 0.45 + (d === 0.9 ? end - near : 0)))) !== null) return null; }
    return { dx, dz, near, deep: end - near, high, far };
  }
  /** (ax, az): where he wants to go. True: that way is over something, he goes straight at it */
  want(dt: number, ax: number, az: number, speed: number): boolean {
    if (!this.may || speed < 0.9) { this.pushed = 0; this.plan = null; return false; } this.look -= dt; if (this.look <= 0) { this.look = 0.12; this.plan = this.seek(ax, az); } const P = this.plan; if (!P) { this.pushed = 0; return false; }
    if (P.near < 0.62) this.pushed += dt; if (this.pushed > (speed > 2 ? 0.1 : 0.22)) { const q = this.seek(ax, az); if (q && q.near < 0.62) this.begin(q); else this.plan = null; this.pushed = 0; } return true;
  }
  private world(u: number, w: number, y: number) { const P = this.plan!; return V(this.p0.x + P.dx * (P.near + u) + P.dz * w, y, this.p0.z + P.dz * (P.near + u) - P.dx * w); }
  /** the drawn top there, above his ground */ private crown(u: number, w: number, high: number) { const a = this.world(u, w, this.p0.y + high + 0.3), t = this.hero.skin?.cut(a, a.clone().setY(this.p0.y + 0.05)) ?? null; return t === null ? high : Math.max(0.1, Math.min(high + 0.1, high + 0.3 - t)); }
  private begin(P: Plan) {
    const H = this.hero, D = P.deep, h = P.high, g = P.far; this.plan = P; this.p0.copy(H.pos); this.on = true; this.at = 0; this.yaw = Math.atan2(P.dx, P.dz); this.T = 1.15 + 0.72 * h;
    const foot = (n: string): [number, number, number] => { const b = V().setFromMatrixPosition(H.bones[n].matrixWorld).sub(this.p0); return [b.x * P.dx + b.z * P.dz - P.near, b.x * P.dz - b.z * P.dx, b.y]; }, l = foot('foot_l'), r = foot('foot_r'); this.side = [Math.max(0.09, l[1]), Math.min(-0.09, r[1])];
    const thin = D < 0.42, on = thin ? D / 2 : Math.min(0.24, D * 0.4), off = thin ? D / 2 : Math.max(on + 0.12, D - 0.13), sole = (u: number, w: number) => Math.max(...[-0.05, 0.03, 0.11, 0.17].map((d) => this.crown(u + d, w, h))) + ANKLE, y1 = sole(on, -0.11), y2 = sole(off, 0.11), c = Math.max(0, h - 0.27);
    const high = h > 0.74 && !thin, side = Math.min(0.46, h * 0.42); if (high) this.T = 1.4 + 0.72 * h;
    if (high) { /* the left foot finds a hold low on the side, his arms and that leg lift him, then the right one comes up on top without folding against his chest */
      this.foot[0] = [[0, l[0], l[2]], [0.04, l[0], l[2]], [0.1, Math.min(-0.34, l[0]), side * 0.7 + ANKLE], [0.16, -0.17, side + ANKLE], [0.47, -0.17, side + ANKLE], [0.54, -0.17, y2 * 0.84], [0.59, 0, y2 + 0.09], [0.65, off, y2], [0.77, off, y2], [0.835, D + 0.02, y2 * 0.78 + 0.06], [0.91, D + 0.2, g + 0.32], [1, D + 0.72, g + ANKLE]];
      this.foot[1] = [[0, r[0], r[2]], [0.2, r[0], r[2] + 0.03], [0.29, -0.3, y1 * 0.56], [0.35, -0.13, y1 + 0.03], [0.42, on, y1], [0.665, on, y1], [0.725, Math.max(on + 0.1, D * 0.75), Math.max(y1, y2) + 0.12], [0.785, D + 0.25, y2 * 0.5], [0.855, D + 0.4, g + ANKLE], [1, D + 0.4, g + ANKLE]];
      this.hip = [[0, -P.near, 0], /* he gathers himself, sinks, and only then pushes: a body is heavy */ [0.12, Math.min(-P.near, -0.42), -0.05], [0.19, -0.39, -0.08], [0.28, -0.36, side * 0.34], [0.36, -0.36, side * 0.9], [0.47, -0.12, c * 0.7], [0.56, on - 0.02, c], [0.67, off - 0.06, c * 1.02], [0.775, off + 0.2, c * 0.66 + g * 0.3], [0.87, D + 0.3, g - 0.12], [1, D + 0.6, g]];
    } else {
    /* right */ this.foot[1] = [[0, r[0], r[2]], [0.05, r[0], r[2]], [0.12, Math.min(-0.26, r[0] + 0.08), y1 * 0.4], [0.17, -0.2, y1 * 0.8], [0.215, -0.06, y1 + 0.05], [0.29, on, y1], [0.6, on, y1], [0.68, Math.max(on + 0.1, D * 0.75), Math.max(y1, y2) + 0.13], [0.75, D + 0.25, y2 * 0.5], [0.83, D + 0.4, g + ANKLE], [1, D + 0.4, g + ANKLE]];
    /* left */ this.foot[0] = thin ? [[0, l[0], l[2]], [0.34, l[0], l[2] + 0.05], [0.46, -0.16, y2 * 0.85], [0.55, D / 2, y2 + 0.13], [0.66, D + 0.2, y2 * 0.7], [0.76, D + 0.36, g + ANKLE], [1, D + 0.36, g + ANKLE]]
      : [[0, l[0], l[2]], [0.32, l[0], l[2] + 0.05], [0.42, -0.2, y2 * 0.7], [0.48, -0.02, y2 + 0.1], [0.57, off, y2], [0.735, off, y2], [0.81, D + 0.02, y2 * 0.78 + 0.06], [0.9, D + 0.2, g + 0.32], [1, D + 0.72, g + ANKLE]];
    if (thin) this.foot[1] = [...this.foot[1].slice(0, 5), [0.72, on, y1], [0.82, D + 0.12, y1 + 0.08], [0.92, D + 0.42, y1 * 0.5], [1, D + 0.7, g + ANKLE]];
    this.hip = thin ? [[0, -P.near, 0], [0.24, -0.24, -0.03], [0.42, D * 0.3, c * 0.8], [0.56, D * 0.6 + 0.08, c], [0.76, D + 0.26, g - 0.06], [1, D + 0.56, g]]
      : [[0, -P.near, 0], [0.16, Math.min(-P.near, -0.52), 0.03], [0.22, -0.46, 0.05], [0.29, -0.32, 0.1], [0.39, -0.03, c * 0.62], [0.5, on + 0.06, c], [0.64, off - 0.04, c * 1.02], [0.75, off + 0.2, c * 0.66 + g * 0.3], [0.86, D + 0.3, g - 0.12], [1, D + 0.6, g]];
    }
    this.hand = this.hands = 0; if (h > 0.74) { this.hand = this.hands = H.tuck > 0.05 ? 1 : 2; for (let i = 0; i < this.hand; i++) { const m = i ? -0.9 : 0.9; /* the highest place near the edge: sacks are round, and a hand put on their shoulder hangs in the air */ let u = 0.06, best = -9; for (let d = 0.06; d < Math.min(0.32, D * 0.5); d += 0.03) { const q = Math.min(this.crown(d, 0.32 * m, h), this.crown(d + 0.07, 0.32 * m, h)) - d * 0.5; if (q > best) { best = q; u = d; } } const top = this.crown(u, 0.32 * m, h); this.palm[i] = this.world(u, 0.32 * m, this.p0.y + top + 0.004); this.deep[i] = [[0.1, 0.03], [0.11, 0.01], [0.1, -0.012], [0.08, -0.034], [0.02, -0.07]].map(([a, b]) => Math.max(-0.015, Math.min(0.02, top - this.crown(u + a, (0.32 + b) * m, h)))); } }
  }
  /** one step over it; false when he is down on the other side */
  go(dt: number): boolean {
    const H = this.hero, P = this.plan!; this.at = Math.min(1, this.at + dt / this.T); const t = this.at, [u, y] = along(this.hip, t), at = this.world(u, 0, this.p0.y + y), v = dt > 0 ? Math.hypot(at.x - H.pos.x, at.z - H.pos.z) / dt : 0; H.vx = P.dx * v; H.vz = P.dz * v; H.pos.copy(at); const a = Math.atan2(Math.sin(this.yaw - H.yaw), Math.cos(this.yaw - H.yaw)); H.yaw += a * Math.min(1, dt * 9);
    for (const h of [0, 1] as const) { const [fu, fy] = along(this.foot[h], t), b = along(this.foot[h], Math.min(1, t + 0.02)), w = this.side[h] + ((h ? -0.11 : 0.11) - this.side[h]) * ss(t * 4); this.now.feet[h].copy(this.world(fu, w, this.p0.y + fy)); /* toes hang while the shoe is lifted, and come up before it lands */ const rise = (b[1] - fy) / 0.02; this.now.on[h] = Math.max(0, 1 - Math.hypot(b[0] - fu, rise * 0.02) / 0.03); this.now.tip[h] = Math.max(-0.25, Math.min(0.6, rise * 0.16)); }
    this.now.k = Math.min(ss(t / 0.07), ss((1 - t) / 0.09)); const c = Math.max(0, Math.min(1, P.high / 1.1)); H.heave = c * ((this.hands === 2 ? 0.92 : this.hands ? 0.72 : 0.62) * /* the chest makes room for the knee that comes up */ (1 - (this.hands ? 0.4 * Math.min(ss((t - 0.27) / 0.08), ss((0.62 - t) / 0.14)) : 0)) * Math.min(ss((t - 0.04) / 0.14), ss((0.72 - t) / 0.28)) + 0.3 * Math.min(ss((t - 0.55) / 0.25), ss((1 - t) / 0.13)));
    if (this.hand) { for (let i = 0; i < this.hand; i++) { const k = i ? Math.min(ss((t - 0.06) / 0.1), ss((0.41 - t) / 0.12)) : Math.min(ss((t - 0.04) / 0.1), ss((0.43 - t) / 0.12)); H.lay(i as 0 | 1, this.palm[i].clone().setY(this.palm[i].y + 0.06 * (1 - k)), V(0, -1, 0), V(P.dx, 0, P.dz).applyAxisAngle(V(0, 1, 0), i ? 0.25 : -0.25), k, this.deep[i]); } if (t > 0.43) this.hand = 0; }
    /* free arms go out a little for balance, clear of the coat that swings up with his knees */ for (const h of [0, 1] as const) { if (h && H.tuck > 0.05) continue; const from = this.hands > h ? (h ? 0.34 : 0.37) : 0.1, k = 0.85 * Math.min(ss((t - from) / 0.12), ss((0.99 - t) / 0.13)); if (k > 0.001 && t > from) H.reach(h, V(h ? -0.44 : 0.44, 1.02, 0.24), k, true); }
    if (t < 1) return true; this.stop(); H.speed = 1.1; return false;
  }
  stop() { if (this.on) { this.hero.heave = 0; for (const h of [0, 1] as const) this.hero.reach(h, this.hero.pos, 0); } this.on = false; this.now.k = 0; this.plan = null; this.pushed = 0; }
}
