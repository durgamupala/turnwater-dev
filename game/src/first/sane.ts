import { STEP_UP, TALL, local, type Solid } from '../foot/solids';
import type { P3, Sim } from './sim';
/* NOBODY GOES THROUGH A WALL AND NOBODY STAYS STUCK, whatever pushed him and however slow the phone is. After everything that moves the player in one step (his legs, a door leaf, a man who makes room, a blow), his way is looked at once more: if his middle went through anything solid he is back where he was. And who can't move a hand's breadth in any direction for half a second stands again where he last stood free. Check: lab/first/squeeze.cjs */
interface Free { x: number; y: number; z: number }
export class Sane {
  /** for the check: how often a wall held only here, how often he had to be freed */ held = 0; freed = 0; private trail: Free[] = []; private shut = 0; private ask = 0; private part: unknown = null;
  private through(S: Sim, a: P3, b: P3): boolean {
    const dx = b.x - a.x, dz = b.z - a.z, L = Math.hypot(dx, dz), top = Math.max(a.y, b.y), K = S.solids; if (L < 1e-5) return false;
    const hit = (s: Solid) => { if (s.off || s.eye || s.round || s.y1 <= top + STEP_UP || s.y0 >= top + TALL) return false; const [p, q] = local(s, a.x, a.z), [u, v] = local(s, b.x, b.z); if (Math.abs(p) < s.hx && Math.abs(q) < s.hz) return false; let t0 = 0, t1 = 1; for (const [o, e, h] of [[p, u, s.hx], [q, v, s.hz]]) { const d = e - o; if (Math.abs(d) < 1e-9) { if (Math.abs(o) >= h) return false; continue; } let m = (-h - o) / d, n = (h - o) / d; if (m > n) [m, n] = [n, m]; t0 = Math.max(t0, m); t1 = Math.min(t1, n); } return t0 < t1; };
    for (const s of K.near((a.x + b.x) / 2, (a.z + b.z) / 2, L / 2 + 0.05)) if (hit(s)) return true;
    const d = { x: dx / L, y: 0, z: dz / L }; for (const s of K.shells) for (const h of [0.6, 1.2]) if (s.ray({ x: a.x, y: top + h, z: a.z }, d, L) < L - 1e-4) return true; return false;
  }
  after(S: Sim, a: P3, dt: number) {
    const y = S.you, K = S.solids, d = Math.hypot(y.x - a.x, y.z - a.z); if (this.part !== S.phase) { this.part = S.phase; this.trail = []; this.shut = 0; } if (y.climb || y.fling || d > 1.6) { this.shut = 0; if (d > 1.6) this.trail = []; return; }
    if (d > 0.001 && this.through(S, a, y)) { y.x = a.x; y.z = a.z; this.held++; }
    if (S.busy || S.part?.still || y.air) return; const last = this.trail[this.trail.length - 1]; if (!K.touches(y.x, y.z, y.y, 0.26) && (!last || Math.hypot(last.x - y.x, last.z - y.z) > 0.5)) { this.trail.push({ x: y.x, y: y.y, z: y.z }); if (this.trail.length > 24) this.trail.shift(); }
    this.ask -= dt; if (this.ask > 0) return; this.ask = 0.16; let far = 0; for (let i = 0; i < 8 && far < 0.16; i++) { const q = { x: y.x, y: y.y, z: y.z }, u = i * Math.PI / 4; K.move(q, 0.28, Math.sin(u) * 0.3, Math.cos(u) * 0.3); far = Math.max(far, Math.hypot(q.x - y.x, q.z - y.z)); } this.shut = far < 0.16 ? this.shut + 0.16 : 0; if (this.shut < 0.45) return; this.shut = 0;
    /* back along his own way, to the nearest place with room round it */ while (this.trail.length) { const t = this.trail.pop()!; if (Math.hypot(t.x - y.x, t.z - y.z) < 0.25 || K.touches(t.x, t.z, t.y, 0.27)) continue; Object.assign(y, t); y.peak = t.y; this.freed++; return; }
    for (let r = 0.3; r < 3; r += 0.15) for (let i = 0; i < 16; i++) { const u = i * Math.PI / 8, x = y.x + Math.sin(u) * r, z = y.z + Math.cos(u) * r, f = K.floor(x, z, y.y); if (Math.abs(f - y.y) > 0.6 || K.touches(x, z, f, 0.28)) continue; y.x = x; y.z = z; y.y = y.peak = f; this.freed++; return; }
  }
}
