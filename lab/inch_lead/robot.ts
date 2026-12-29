/* A player made of two fingers. He sees only what the glass shows (rings, where the brothers stand) and is as late and as clumsy as `skill` says. */
import type { Hands, V3 } from '../../game/src/inch/hands'; import type { Thumbs, Side } from '../../game/src/inch/thumbs'; import type { ThreeBall } from '../../game/src/inch/three';
export type Skill = 'new' | 'usual' | 'good';
export const SKILL = { new: { late: 0.46, wob: 0.16, turn: 1.7, aim: 0.16, plan: 0.15, wrong: 0.14 }, usual: { late: 0.34, wob: 0.10, turn: 2.8, aim: 0.11, plan: 0.5, wrong: 0.06 }, good: { late: 0.25, wob: 0.05, turn: 4.2, aim: 0.08, plan: 0.95, wrong: 0.02 } };
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
export class Robot {
  private seen: Record<Side, number | null> = { left: null, right: null }; private ids = { left: 0, right: 0 }; private n = 1; private look = 0; private wait = 0.6; private lookX = 300; private t = 0; keepUp = 0;
  constructor(public skill: Skill, public h: Hands, public th: Thumbs, public g: ThreeBall, public rnd: () => number, /** radians a pixel turns the view */ public perPixel = 2.7 / 390) { }
  private g01() { return (this.rnd() + this.rnd() + this.rnd()) / 1.5 - 1; }
  private press(s: Side) { if (this.ids[s]) this.up(s); const id = this.ids[s] = this.n++; this.th.down(id, s === 'left' ? 90 : (this.lookX = 300), 640, this.t); }
  private up(s: Side, flick = false) { const id = this.ids[s]; if (!id) return; if (flick) { const x = s === 'left' ? 90 : this.lookX; this.th.move(id, x, 620, this.t + 0.02); this.th.move(id, x, 560, this.t + 0.05); this.th.up(id, this.t + 0.06); } else { const x = s === 'left' ? 90 : this.lookX; this.th.move(id, x, 640, this.t); this.th.up(id, this.t); } this.ids[s] = 0; }
  step(dt: number) {
    this.t += dt; const k = SKILL[this.skill], h = this.h, g = this.g; this.wait -= dt; if (this.keepUp > 0) this.keepUp -= dt;
    for (const s of ['left', 'right'] as const) { const lit = h.glow(s) > 0.15 && !h.hand[s].has; if (!lit) { this.seen[s] = null; continue; } this.seen[s] ??= this.t + Math.max(0.12, k.late + this.g01() * k.wob) + (h.glow(s) < 1 ? 0.12 : 0); /* he waits for the full ring, and sometimes is too early or takes the other thumb */ const due = this.seen[s]!; if (this.t >= due && (h.glow(s) >= 1 || this.rnd() < k.wrong * dt * 8)) { this.press(this.rnd() < k.wrong ? (s === 'left' ? 'right' : 'left') : s); this.seen[s] = this.t + 0.5; } }
    for (const s of ['left', 'right'] as const) if (!h.hand[s].has && this.ids[s] && !(h.hand[s].pressed) && this.seen[s] === null && s === 'left') this.up(s);
    const held = (['left', 'right'] as const).filter((s) => h.hand[s].has), play = g.phase === 'game' || g.phase === 'send' || g.phase === 'blind' || g.phase === 'two' && false;
    if (g.phase === 'let' && g.at > 3 && held.length && this.wait <= 0) { this.up(held[0]); this.wait = 0.5; }
    // whom to look at: a good player waits for one who has his hands full, or sends two at the same one
    const B = g.bros, pick = B.find((b) => b.busy > 0.25 && b.act !== 'fall') && this.rnd() < 2 ? [...B].sort((a, b) => b.busy - a.busy)[0] : B[0], to = play && held.length ? pick : B[0], y = h.you, want = Math.atan2((held.length || g.phase !== 'game' ? to.x : (B[0].x + B[1].x) / 2) - y.x, to.z - y.z), off = wrap(want + this.look - h.yaw);
    if (Math.abs(off) > 0.04 && (!this.ids.right || h.hand.right.has || !this.ids.right)) { if (!this.ids.right) this.press('right'); const by = Math.sign(off) * Math.min(Math.abs(off), k.turn * dt); /* to the right on the glass turns the view to the right */ this.lookX -= by / this.perPixel; this.th.move(this.ids.right, this.lookX, 640, this.t); } else if (this.ids.right && !h.hand.right.has && !h.hand.right.pressed) this.up('right');
    if (play && held.length && this.wait <= 0 && Math.abs(off) < k.aim) { const ready = g.phase !== 'game' || held.length === 2 || to.busy > 0.2 && this.rnd() < k.plan || h.hand[held[0]].long > (this.skill === 'good' ? 1.6 : 1.1); if (ready) { this.up(held[0], true); this.wait = held.length === 2 && this.rnd() < k.plan ? 0.16 : 0.45 + k.late; this.look = this.g01() * k.aim * 0.7; } }
  }
}
export type { V3 };
