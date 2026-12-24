import { Battle, HEARTS, type Climber, type Setup } from './rules';
/* THE FIRST WALL, FOUGHT FORWARD, rules only. You do not stay in your trench: when a rush of theirs is broken you go over the top after them, take the trench they came from,
   turn their own cannon on them, and in the end stand under their gate.
   Three stands. What the rules measure stays measured from you: the field comes toward you (stage.go), their line falls back in front of you. */
export type OEv = { k: 'go' } | { k: 'out' } | { k: 'passed'; c: Climber } | { k: 'arrived'; heal: boolean };
/** metres to the next trench, and from there to their gate */ export const WAY = [24, 40] as const, /** seconds of a run */ RUN = 4.4;
/** who comes at you on the way: when he jumps up, and on which side */ const MEET: [number, number][][] = [[[.55, -1], [1.35, 1], [2.1, -1], [2.75, 1]], [[.45, 1], [1.05, -1], [1.6, 1], [2.1, -1], [2.7, 1]]];
/** so long he needs to reach you */ export const REACH = 1.7;
/** seconds you may stay where you are before they shoot at you again */ const IDLE = 5;
export class Onward extends Battle {
  /** 0 your own trench, 1 theirs, 2 under their gate */ stand = 0; /** the way is free: a tap takes you over the top */ ready = false; /** seconds into the run, 0 = not running */ runT = 0; private met = 0; private came = 0; /** what play.ts shows of all this */ way: OEv[] = []; private from = new Set<number>();
  constructor(s: Setup) { super(s); if (this.solo) { this.open = 2; this.F.secs = 1e9; /* it ends at their gate, not where the last man falls */ this.F.winAt = -1; } }
  get running() { return this.runT > 0; }
  /** share of the run, 0..1 */ get u() { return Math.min(1, this.runT / RUN); }
  /** metres you have come: you start hard, and drop into the next trench */ get ground() { const k = this.u; const past = WAY.slice(0, this.stand).reduce((a, d) => a + d, 0); return past + (this.running ? ((1 - (1 - k) ** 1.25) * .35 + (k * k * (3 - 2 * k)) * .65) * WAY[this.stand] : 0); }
  /** nothing of theirs is in the air, on your wall or on its way */
  private get still() { return !this.rushes.length && !this.climbers.length && !this.queue.length && !this.hanging && !this.shell.on && !this.F.volleys.some((v) => !v.done); }
  protected tidy = true;
  /** their cannon is not yours before you stand in their trench */
  fire(w: number, x?: number) { const n = this.ev.length, ok = super.fire(w, x); if (this.solo && !this.stand && this.open > 2) { this.open = 2; this.ev = this.ev.filter((e, i) => i < n || e.k !== 'new'); } return ok; }
  /** over the top */
  go() { if (!this.ready || this.over || !this.still) return false; this.ready = false; this.runT = 1e-6; this.met = 0; this.cd = [0, 0, 0]; this.way.push({ k: 'out' }); return true; }
  protected firstWall(dt: number) { if (!this.solo) return super.firstWall(dt); const F = this.F, t = F.t - this.came;
    /* a trench is won: nobody shoots for a moment, and nothing happens until you go; whoever stays too long is shot at again */
    /* whoever shoots so well that hardly anybody stands there any more: they run early, and enough are left for the way */ if (this.stand < 2 && this.acts > this.stand && this.left < (this.stand ? 50 : 95)) for (const q of this.rushes.splice(0)) { this.stopped++; this.rest = F.t; this.ev.push({ k: 'turned', r: q, heal: false }); }
    if (this.ready) { if (!this.still) this.climb(dt); return; }
    const done = (this.stand === 0 && this.acts === 1) || (this.stand === 1 && this.acts === 2); if (done && F.t > this.rest + .6 && !this.rushes.length) { F.nextV = Math.max(F.nextV, F.t + 1); this.shell.next = Math.max(this.shell.next, F.t + 2); this.nextClimb = Math.max(this.nextClimb, F.t + 2); if (this.still) { this.ready = true; F.nextV = F.t + IDLE; this.shell.next = this.nextClimb = 1e9; this.way.push({ k: 'go' }); return; } return this.climb(dt); }
    if (this.stand === 1 && this.acts === 1 && t > 3.2 && !this.hanging && !this.shell.on) { this.acts = 2; this.run(20, 15, 7, false); this.nextClimb = F.t + 6; }
    if (this.stand === 0 && this.acts === 1) { /* the second rush waits for you in the next trench */ this.climb(dt); return this.rushes.length ? this.push(dt) : undefined; }
    /* under their gate everybody who is left comes at you, and then the last shell */ if (this.stand === 2 && this.acts === 2) { this.climb(dt); if (t > 2.4) { this.acts = 3; this.charge = 1; this.began = F.t; this.run(-22, 15, 7.6, true); this.run(21, 15, 8.8, true); F.nextV = F.t + 3.2; } return; }
    if (this.stand === 2 && this.acts === 3 && F.t > this.began + 5) this.acts = 4;
    super.firstWall(dt); }
  step(real: number) { if (this.over) return; if (!this.running) return super.step(real); const F = this.F, was = this.runT; this.runT += real * (this.slowMeet ? .35 : 1); const dt = this.runT - was; F.t += dt;
    const list = MEET[this.stand]; while (this.met < list.length && this.runT > list[this.met][0]) { const side = list[this.met][1], up = F.foes.map((m, i) => [m, i] as const).filter(([m, i]) => m.up && !this.from.has(i)), e = up[Math.floor(this.R() * Math.min(up.length, 60))]; this.met++; if (!e) continue; e[0].up = false; this.from.add(e[1]); const c: Climber = { id: ++this.cid, i: e[1], side, t: 0, hits: 0, from: 0, meet: REACH }; this.climbers.push(c); this.ev.push({ k: 'climb', c }); }
    for (const c of [...this.climbers]) { c.t += dt; if (c.t > c.meet!) { c.hits++; this.climbers = this.climbers.filter((o) => o !== c); /* you are never shot down on the way: with your last heart you stumble on */ if (this.hearts > 1) this.wound(1, 'man'); this.way.push({ k: 'passed', c }); if (this.over) return; } }
    if (this.runT < RUN) return; this.runT = 0; this.stand++; this.came = this.rest = F.t; this.climbers = []; const heal = this.hearts < HEARTS; if (heal) this.hearts = Math.min(HEARTS, this.hearts + this.stand); this.way.push({ k: 'arrived', heal }); F.secs = 1e9;
    if (this.stand === 1) { this.open = 3; this.cd = [0, 0, 0]; this.acts = 1; this.toll = -1; this.nextClimb = 1e9; F.nextV = F.t + 1.4; this.shell.next = 1e9; } else { this.acts = 2; F.nextV = 1e9; this.shell.next = 1e9; this.nextClimb = 1e9; } }
  /** the first who ever jumps up in front of you waits for your finger a little */ private get slowMeet() { return !this.struck && !this.stand && this.climbers.some((c) => c.t > .55); } }
