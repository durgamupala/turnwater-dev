/* A hand that plays the walking gun fight. It sees what a player sees, late, and turns the view with a shaky thumb. Used by bots.ts, and in the page by ?bot=slow|new|good */
import { FootFight, T, type Input } from './fight';
import { dist, turnTo, type P } from './ground';
import { GOALS, NEST } from './area';
export const HANDS = { slow: { late: 0.6, shake: 0.07, turn: 2.2, roll: 0.25, cover: 0.45 }, new: { late: 0.4, shake: 0.045, turn: 3.2, roll: 0.55, cover: 0.75 }, good: { late: 0.22, shake: 0.02, turn: 5.5, roll: 0.95, cover: 0.95 } };
export type Skill = keyof typeof HANDS;
export class Hand {
  private path: P[] = []; private pathT = 0; private seenT = 0; private last = 0; private stick: P = { x: 0, z: 0 }; private spot = -1; private spotT = 0; private shake = 0; private rolled = 0; private tapT = 0; 
  constructor(private skill: Skill, private DT = 1 / 30) {}
  reset() { this.path = []; this.spot = -1; }
  next(S: FootFight): Input {
    const H = HANDS[this.skill], R = S.R;
    const y = S.you, i: Input = { x: 0, y: 0, yaw: 0, pitch: 0, fire: false }, live = S.foes.filter((f) => f.state !== 'dead' && f.state !== 'idle' && dist(f, y) < 40), seen = live.filter((f) => S.line(f) !== null).sort((a, b) => dist(a, y) - (a.kind === 'rush' ? 12 : 0) - dist(b, y) + (b.kind === 'rush' ? 12 : 0));
    const mark = seen[0]; if (mark?.id !== this.last) { this.last = mark?.id ?? 0; this.seenT = S.t; this.shake = (R() - 0.5) * 2 * H.shake; } const know = mark && S.t - this.seenT > H.late;
    /* dangers */ const stab = S.foes.find((f) => f.state === 'stab' && dist(f, y) < 2.4), bomb = S.bombs.find((b) => !b.mine && Math.hypot(b.tx - y.x, b.tz - y.z) < 3 && b.t > H.late); if ((stab && S.t - this.rolled > 1) || (bomb && S.t - this.rolled > 1)) { this.rolled = S.t; if (R() < H.roll) { i.dodge = true; this.stick = bomb ? { x: y.x - bomb.tx || 1, z: y.z - bomb.tz } : { x: Math.cos(S.yaw), z: Math.sin(S.yaw) }; const l = Math.hypot(this.stick.x, this.stick.z) || 1; this.stick.x /= l; this.stick.z /= l; } }
    /* where to go: on to the goal, from cover to cover when there is somebody */ const goal = S.goal === 0 ? GOALS[0].at : NEST, busy = live.length > 0 || (S.awake[2] && !S.nest.broke && dist(y, NEST) < 40 && y.x < 6); this.pathT -= this.DT;
    if (busy && R() < 1 && (this.spot < 0 || (S.t - this.spotT > 7 && y.hp > 60) || dist(S.ground.nooks[this.spot], S.foes.find((f) => f.state !== 'dead') ?? y) < 3)) { let b = -1, bs = 1e9; const foe = mark ?? live[0] ?? { x: NEST.x, z: NEST.z }; S.ground.nooks.forEach((n, k) => { const d = dist(n, y), g = Math.cos(turnTo(n.a, Math.atan2(foe.x - n.x, foe.z - n.z))); if (d > 13 || g < 0.5 || k === this.spot || dist(n, foe) < 5) return; const s = d + dist(n, goal) * 0.6 + R() * 3; if (s < bs) { bs = s; b = k; } }); this.spot = b; this.spotT = S.t; this.path = []; this.pathT = 0; }
    if (!busy) this.spot = -1; const to = this.spot >= 0 && R() < 2 && H.cover > (this.spot % 10) / 10 ? S.ground.nooks[this.spot] : busy && mark && dist(mark, y) < 14 ? null : goal;
    if (to) { if (this.pathT <= 0) { this.path = S.ground.path(y, to); this.pathT = 0.6; } while (this.path.length && dist(this.path[0], y) < 0.35) this.path.shift(); const n = this.path[0]; if (n && dist(y, to) > 0.4) { const d = dist(n, y); this.stick = R() < 2 && !i.dodge ? { x: (n.x - y.x) / d, z: (n.z - y.z) / d } : this.stick; } else if (!i.dodge) this.stick = { x: 0, z: 0 }; } else if (!i.dodge) this.stick = { x: 0, z: 0 };
    const low = y.hp < 45 && y.cover, dir = Math.atan2(this.stick.x, this.stick.z), len = Math.hypot(this.stick.x, this.stick.z), rel = turnTo(S.yaw, dir); if (len > 0.1) { i.x = -Math.sin(rel) * (know ? 0.7 : 1); i.y = Math.cos(rel) * (know ? 0.7 : 1); }
    if (know && !low) { const [a, p] = S.to(mark), off = turnTo(S.yaw, a + this.shake), near = Math.abs(off) < 0.12; i.yaw = Math.max(-H.turn * this.DT, Math.min(H.turn * this.DT, off * 0.35)); i.pitch = (p - S.pitch) * 0.3; if (S.aim === 'tap') { i.fire = true; i.at = S.t - this.tapT > 0.9 ? mark.id : undefined; if (i.at) this.tapT = S.t; } else i.fire = S.aim === 'mark' ? Math.abs(off) < 0.6 : near; if (i.fire) i.yaw = S.aim === 'free' ? i.yaw : 0; if (R() < 0.05) this.shake = (R() - 0.5) * 2 * H.shake; if (y.cover) { i.x = i.y = 0; } }
    else if (len > 0.1) i.yaw = Math.max(-H.turn * this.DT, Math.min(H.turn * this.DT, rel * 0.12)); else if (live[0]) i.yaw = Math.max(-2 * this.DT, Math.min(2 * this.DT, turnTo(S.yaw, S.to(live[0])[0]) * 0.1));
    if (y.clip[y.gun] === 0 && mark && dist(mark, y) < 8 && y.gun === 'rifle') i.swap = true; if (!mark && y.clip[y.gun] < T.guns[y.gun].clip * 0.6) i.reload = true; if (!busy && y.gun === 'pistol') i.swap = true; if (S.bullets.length > 2 && y.hp < 60 && R() < 0.02) i.watch = true; if (S.awake[2] && !S.nest.broke && dist(y, NEST) < 18 && R() < 0.05) { i.bomb = true; i.yaw = turnTo(S.yaw, S.to(NEST)[0]); }
    return i;
  }
}
