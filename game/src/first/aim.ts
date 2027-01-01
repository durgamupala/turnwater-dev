import { type Foe, type P3, type Sim, look, wrap } from './sim';
/* HOW HIS THUMB BECOMES A SHOT, for every mission. Six things that the leading shooters on phones do, each measured with lab/first/hits.cjs (a player with a late and shaky thumb):
   1. turn: a slow thumb aims finely, a quick one turns him round. The thumb is timed by the clock, so that it feels the same at 13 and at 60 pictures a second.
   2. slow: near a man the view turns more slowly, most over him, less when the thumb leads away from him.
   3. go along: while he's near the cross, a part of the man's way (and of one's own steps) is followed by itself.
   4. draw: close beside a man the view slides onto him; a little while the thumb moves, more when it has just been lifted.
   5. SHOOT: turns him onto whom he means, then the shot goes, never before. A thumb that lands on SHOOT slips a few dots: that isn't aiming.
   6. near enough: a shot that passes a hand's breadth beside a man strikes him (Sim.bend); the cross says so before. */
export interface Thumb { /** dots since the last picture: on the glass, and on SHOOT once it has really moved */ dx: number; dy: number; /** SHOOT is down */ fire: boolean; /** a thumb that turns him lies on the glass */ on: boolean; mx: number; my: number; /** the sights are up */ aim: boolean; auto: boolean; hold: boolean }
const hyp = Math.hypot, clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v)), sm = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** where a man lies in the view: turn and height from the cross to the middle of what one sees of him, half as wide, half as high, and how far the cross is beside him (0 = on him), all in radians */
export interface Mark { f: Foe; L: number; yaw: number; pitch: number; dy: number; dp: number; w: number; h: number; e: number }
export class Aim {
  yaw = 0; pitch = 0; /** a shot is wanted now */ shoot = false; /** whom the corners lie round */ aimed: { f: Foe; on: boolean } | null = null; /** the cross lies where a shot would hit somebody */ on = false;
  private v = 0; private own = 0; private moved = 0; private lift = 9; private still = 9; private was = false; private pull = 0; private wait = 0; private last: { f: Foe; yaw: number; pitch: number } | null = null; private down = 0; private lost = 0; private vis = new Map<Foe, { t: number; p: P3 | null }>();
  constructor(private S: Sim) {}
  /** what one sees of him: his chest, or only his head over a wall; null = nothing. Asked ten times a second, not at every picture */
  seen(f: Foe): P3 | null { const S = this.S, o = this.vis.get(f); if (o && S.t - o.t < 0.1 && S.t >= o.t) return o.p && { x: f.x, y: f.y + o.p.y, z: f.z }; const p = S.seenAt(f); this.vis.set(f, { t: S.t, p: p && { x: 0, y: p.y - f.y, z: 0 } }); if (this.vis.size > 90) this.vis.clear(); return p; }
  mark(f: Foe): Mark | null { const S = this.S, e = S.eye(), c = S.chest(f), x = c.x - e.x, z = c.z - e.z, l = hyp(x, z); if (l < 0.3) return null; const yaw = Math.atan2(x, z), dy = wrap(yaw - this.yaw); if (Math.abs(dy) > 1.5) return null; const p = this.seen(f); if (!p) return null; const y = p.y - e.y, L = hyp(l, y), pitch = Math.atan2(y, l), dp = pitch - this.pitch, head = p.y > c.y + 0.1, top = f.tall ?? 1.8, w = Math.max(0.2, (f.wide ?? 0.27) * 0.9) / L, h = (head ? 0.12 : Math.min(0.62, top * 0.32)) / L, a = Math.max(0, Math.abs(dy) * Math.cos(this.pitch) - w), b = Math.max(0, Math.abs(dp) - h); return { f, L, yaw, pitch, dy, dp, w, h, e: hyp(a, b) }; }
  /** the man nearest to the cross; whom one has already keeps a little lead */
  private near(far: number, cone: number): Mark | null { let b: Mark | null = null, m = 1e9; const e = this.S.eye(); for (const f of this.S.foes) { if (!this.S.shootable(f)) continue; const x = f.x - e.x, z = f.z - e.z, l = hyp(x, z); if (l > far || Math.abs(wrap(Math.atan2(x, z) - this.yaw)) > cone + 0.5 / Math.max(1, l)) continue; const q = this.mark(f); if (!q || q.e > cone) continue; const s = q.e + q.L * 0.0006 - (this.last?.f === f ? 0.012 : 0); if (s < m) { m = s; b = q; } } return b; }
  /** dt = this step; span = since the last picture; first = the first step of this picture */
  step(dt: number, span: number, u: Thumb, o: { k: number; zoom: number; low: number; may: boolean; help: boolean }) {
    const S = this.S, y = S.you, dots = hyp(u.dx, u.dy), moves = dots > 0.01;
    /* 1. the thumb. Its speed by the clock, smoothed over a twentieth of a second */ if (moves || u.on) this.v += (dots / Math.max(0.008, span) - this.v) * Math.min(1, span / 0.05); else this.v = 0; const v = this.v, gain = 0.6 + 1.35 * clamp((v - 70) / 850, 0, 1); let tx = u.dx * o.k * gain * o.zoom, ty = u.dy * o.k * gain * 0.8 * o.zoom;
    this.still = moves ? 0 : this.still + dt; this.lift = u.on ? 0 : this.lift + dt; this.down = u.fire ? this.down + dt : 0;
    const scope = y.aim > 0.5, far = scope ? 95 : 70, wide = (scope ? 0.6 : 1) * 0.055, n = o.help ? this.near(far, 0.16) : null;
    /* 2. slower over a man */ if (n && moves) { const over = 1 - sm(0.004, wide, n.e), away = tx * -n.dy + -ty * n.dp < 0 && n.e > 0.002 ? 0.5 : 1; const q = 1 - 0.5 * over * away * (1 - 0.75 * sm(500, 1000, v)); tx *= q; ty *= q; }
    if (moves) { this.moved += Math.abs(tx) + Math.abs(ty); if (this.moved > 0.012) this.own = 0.9; } else { if (!u.on) this.moved = 0; this.own = Math.max(0, this.own - dt); }
    this.yaw = wrap(this.yaw - tx); this.pitch = clamp(this.pitch - ty, -o.low, 1.1);
    /* 5. whom does SHOOT mean? He who aimed himself means what's near his cross, otherwise whoever is nearest in view */ const press = u.fire && !this.was; this.was = u.fire; if (press) { this.pull = 0.5; this.wait = 0; } this.pull = Math.max(0, this.pull - dt); const want = u.fire || this.pull > 0;
    let t: Mark | null = null; if (o.may && u.auto) { const wantBy = this.own > 0 ? 0.075 : 9, lk = this.own > 0 ? n : S.lock(u.aim ? 0.5 : 0.62, u.aim ? 95 : 60); if (lk) t = 'e' in lk ? lk : this.mark(lk.f); if (t && t.e > wantBy) t = null; } else if (n && n.e < 0.03) t = n;
    const near = t ?? n;
    /* 3. go along with him */ if (near && this.last?.f === near.f && !S.busy) { const a = wrap(near.yaw - this.last.yaw), b = near.pitch - this.last.pitch, k = (want ? 0.95 : u.on || Math.abs(u.mx) + Math.abs(u.my) > 0.2 ? 0.6 : 0.35) * (t && want ? 1 : 1 - sm(wide * 0.6, wide * 1.6, near.e)); if (Math.abs(a) < 0.25 && Math.abs(b) < 0.25) { this.yaw = wrap(this.yaw + a * k); this.pitch += b * k; near.dy -= a * k; near.dp -= b * k; } }
    this.last = near ? { f: near.f, yaw: near.yaw, pitch: near.pitch } : null;
    /* 4. and 5. onto him: to his outline while the thumb leads, to his middle when a shot is wanted */
    if (near && !S.busy) { const leads = moves && dots / Math.max(0.008, span) > 25; let r = 0, mid = 0.55; if (want && t && !(leads && this.down > 0.25)) { /* who aimed at the head himself keeps the head */ r = this.own > 0 && t.e === 0 ? 0 : 24; mid = 0.25; } else if (t && !leads && this.own <= 0 && (u.aim || t.L < 7)) { r = u.aim ? 7 : 3; mid = 0.3; } else if (near.e < wide && !(this.own > 0 && near.e === 0)) r = leads ? (u.fire ? 7 : 2.5) * (1 - sm(500, 900, v)) : u.on ? 4 : this.lift < 0.5 ? 9 : Math.abs(u.mx) + Math.abs(u.my) > 0.2 ? 2 : 0;
      if (r) { const g = 1 - Math.exp(-dt * r), c = Math.max(0.3, Math.cos(this.pitch)), wx = clamp(near.dy, -near.w * mid / c, near.w * mid / c), wy = clamp(near.dp, -near.h * mid, near.h * mid); const a = (near.dy - wx) * g, b = (near.dp - wy) * g, top = (want ? 7 : 0.9) * dt, q = Math.min(1, top / (hyp(a, b) || 1)); this.yaw = wrap(this.yaw + a * q); this.pitch = clamp(this.pitch + b * q, -o.low, 1.1); near.dy -= a * q; near.dp -= b * q; } }
    /* the shot waits until he points at whom he means, but never long */ const c = Math.cos(this.pitch), hits = (m: Mark) => Math.abs(m.dy) * c < m.w && Math.abs(m.dp) < m.h; let shoot = want; if (t) { const at = (hits(t) || this.own > 0) && !!S.bend(look(this.yaw, this.pitch))?.f; if (!at && want && this.wait < 0.45) { this.wait += dt; shoot = false; } this.aimed = { f: t.f, on: at }; } else { this.aimed = null; }
    if (!want) this.wait = 0; this.shoot = shoot; this.on = !!near && (hits(near) || near.e < 0.05 && !!S.bend(look(this.yaw, this.pitch))?.f); void this.lost; void y;
  }
  /** the shot has gone */ done() { this.pull = 0; this.wait = 0; }
}
