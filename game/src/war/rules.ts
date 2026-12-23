/* TWO FIGHTS OF THE WAR MAP, rules only: no drawing, no page (fight.ts draws them, bots.ts plays them).
   One idea is shared with the wall: a shot in the air can be stopped and sent back. Each place then asks something else of you.
   BRIDGE: their armoured train is crossing. Break the middle leg WHILE THE TRAIN IS ON IT. Before that you can only crack it: the last blow has to wait for the engine. The sooner you strike after that, the more of the train goes down.
   TOWER: night. Airships bomb the town. You only see them in your searchlight; stop a bomb and throw it back up. */
import type { Woe } from '../town/war';
export type Kind = 'bridge' | 'tower'; export type Why = 'fell' | 'clear' | 'through' | 'men' | 'burnt' | 'time';
export interface Help { rifles: boolean; siege: boolean; light: boolean; bread: boolean; cannon?: boolean; /** what your scouts found on the map: one more man each */ scouts?: number; woe?: Woe; /** you have been here before: something new waits. Bridge: an airship guards the train. Tower: the big ship is armoured, only a perfect catch hurts it */ trick?: boolean; /** day 2: Marshal Dovrin is on the train (marshal.ts) */ boss?: boolean }
/** something flying at us. k = 0..1 of its way; from = which wagon or ship; big = shell or bomb */
export interface Shot { id: number; k: number; dur: number; big: boolean; n: number; from: number; lane: number; held: boolean; gone: boolean; /** caught at the last moment: it goes back harder */ late?: boolean }
export type Ev = { k: 'fire'; s: Shot } | { k: 'hold'; s: Shot } | { k: 'slip' } | { k: 'soon' } | { k: 'send'; s: Shot; at: Aim } | { k: 'hit'; at: Aim; dmg: number; by: 'throw' | 'gun' | 'siege' } | { k: 'gun'; at: Aim } | { k: 'dry' } | { k: 'ready' } | { k: 'wait' } | { k: 'armour'; i: number } | { k: 'iron'; on: boolean; hit: boolean } | { k: 'knew' } | { k: 'siege'; at: Aim } | { k: 'land'; s: Shot; n: number } | { k: 'ship'; i: number } | { k: 'over'; won: boolean; why: Why };
/** what you aim at: the leg, a wagon, or a ship; x is only for a miss */
export type Aim = { what: 'leg' } | { what: 'wagon'; i: number } | { what: 'ship'; i: number } | { what: 'none' };
export const RIPE = .42, LATE = .74, WAGONS = 10, WAGON = 9.45, TRAIN = 102;
/** the middle of the engine (0) and the wagons behind it, metres back from the nose; every third carries a gun */
export const back = (i: number) => (i ? 21.6 + (i - 1) * WAGON : 8);
/** the Marshal's own wagon */ export const HIS = 2;
export interface Ship { x: number; y: number; hp: number; next: number; dir: number; fell: number }
export class Fight {
  t = 0; ev: Ev[] = []; shots: Shot[] = []; men: number; readonly menMax: number; hp: number; readonly hpMax: number; /** the train's nose, metres past the middle leg */ nose = -36; quiet = new Array(WAGONS).fill(0) as number[]; ships: Ship[] = [];
  /** the cannon: seconds until it is loaded */ cd = 0; readonly load: number; over: '' | 'won' | 'lost' = ''; why: Why = 'time'; caught = 0; held: Shot | null = null; heldT = 0; private id = 0; private next = 2.2; private big = 9; private siege = 7; private idle = 0; private fly: { at: Aim; dmg: number; by: 'throw' | 'gun' | 'siege'; t: number; late?: boolean }[] = []; private R: () => number;
  constructor(public kind: Kind, public level: number, public help: Help, R: () => number = Math.random) {
    this.R = R; const w = help.woe ?? {}; this.load = help.cannon ? 5.5 : w.street ? 11 : 8; this.menMax = this.men = (kind === 'bridge' ? 30 : 8) + (help.bread ? (kind === 'bridge' ? 8 : 2) : w.farms ? (kind === 'bridge' ? -8 : -2) : 0) + (kind === 'bridge' ? help.scouts ?? 0 : (help.scouts ?? 0) > 2 ? 1 : 0); this.hpMax = this.hp = kind === 'bridge' ? 8 + Math.min(8, 1.5 * (level - 1)) | 0 : 4 + (level > 3 ? 1 : 0);
    if (kind === 'tower') this.ships = [[-.2, .62, 0], [1.15, .80, 4], [-.6, .93, 8]].slice(0, 3).map(([x, y, n], i) => ({ x, y, hp: this.hpMax , next: 2.5 + n, dir: x < 0 ? 1 : -1, fell: 0 }));
    else if (help.trick && !help.boss) this.ships = [{ x: -1, y: .8, hp: 3, next: 9, dir: 1, fell: 0 }]; if (w.bridge) this.big = 5; if (help.boss) this.hpMax = this.hp = 17;
  }
  /** what guards you: the armoured ship */ armoured(i: number) { return this.kind === 'tower' && !!this.help.trick && i === 0; }
  /** how hard this day is: the bridge climbs slower than the tower, it is the harder fight */ get hard() { return 1 + (this.level - 1) * (this.kind === 'bridge' ? .7 : 1.3); }
  /** iron hangs over the leg */ iron = false; private ironT = 1.2; /** he runs out of iron: the last blows are yours */ static readonly LASTS = 4; /** seconds since it came down */ ironUp = 0; /** seconds the leg stays bare and takes double, after you surprised him */ bare = 0; /** where his wagon is, metres past the leg */ get his() { return this.nose - back(HIS); }
  get speed() { return this.help.boss ? 2.4 : 2.7 + Math.min(1.1, .16 * (this.hard - 1)); }
  /** the train is over the leg */ get on() { return this.nose > 3 && this.nose < TRAIN; }
  /** the first shot waits for you */ get slow() { return this.held ? .16 : this.hard === 1 && !this.caught && this.shots.some((s) => s.k > .66 && !s.held) ? .12 : 1; }
  tapShot(s: Shot): boolean { if (this.over || this.held || s.gone || s.held) return false; if (s.k < RIPE) { this.ev.push({ k: 'soon' }); return false; } s.held = true; s.late = s.k > LATE; this.held = s; this.heldT = 0; this.caught++; this.ev.push({ k: 'hold', s }); return true; }
  send(at: Aim): boolean { const s = this.held; if (!s || this.over) return false; this.held = null; s.gone = true; this.ev.push({ k: 'send', s, at }); this.fly.push({ at, dmg: at.what === 'none' ? 0 : (s.big ? 2 : 1) + (s.late ? 1 : 0), by: 'throw', t: .55, late: s.late }); return true; }
  gun(at: Aim): boolean { if (this.over) return false; if (this.cd > 0) { this.ev.push({ k: 'dry' }); return false; } this.cd = this.load; this.ev.push({ k: 'gun', at }); this.fly.push({ at, dmg: this.kind === 'bridge' ? 2 : 1, by: 'gun', t: .8 }); return true; }
  private strike(at: Aim, dmg: number, by: 'throw' | 'gun' | 'siege', late = false) { if (at.what === 'ship' && (this.ships[at.i].hp <= 0)) return; if (at.what === 'ship' && this.armoured(at.i) && by === 'throw' && !late) { this.ev.push({ k: 'armour', i: at.i }); return; } if (at.what === 'leg' && this.iron) { this.ev.push({ k: 'knew' }); return; } if (at.what === 'leg' && this.bare > 0) dmg *= 2; if (at.what === 'wagon' && at.i === HIS && this.iron) { this.iron = false; this.bare = 6; this.ironT = 9; this.ev.push({ k: 'iron', on: false, hit: true }); }
    if (at.what === 'wagon' && at.i === HIS) this.ironT = Math.max(this.ironT, 3.5); this.ev.push({ k: 'hit', at, dmg, by }); if (at.what === 'leg') { this.hp -= dmg; if (this.hp <= 0 && !this.on) { this.hp = 1; this.ev.push({ k: 'wait' }); } else if (this.hp <= 0) { this.hp = 0; this.end(true, 'fell'); } } if (at.what === 'wagon') this.quiet[at.i] = 14; if (at.what === 'ship') { const s = this.ships[at.i]; s.hp -= dmg; if (s.hp <= 0) { s.hp = 0; s.fell = .001; this.ev.push({ k: 'ship', i: at.i }); if (this.kind === 'tower' && this.ships.every((q) => q.hp <= 0)) this.end(true, 'clear'); } } }
  private calmNow() { return this.shots.length < Math.min(4, this.hard + 1) && this.shots.every((s) => s.k > this.gap); }
  /** how far one shot must have come before the next leaves: they crowd you more every day */ private get gap() { return Math.max(.12, .5 - .11 * (this.hard - 1)); }
  private end(won: boolean, why: Why) { if (this.over) return; this.over = won ? 'won' : 'lost'; this.why = why; this.held = null; this.ev.push({ k: 'over', won, why }); }
  /** how many of the ten go into the gorge if the leg breaks now */ get doomed() { let n = 0; for (let i = 0; i < WAGONS; i++) if (this.nose - back(i) < 32) n++; return n; }
  stars() { return this.over !== 'won' ? 0 : this.kind === 'bridge' ? 1 + (this.doomed === WAGONS ? 1 : 0) + (this.men >= this.menMax * .7 ? 1 : 0) : this.men > this.menMax * .6 ? 3 : 2; }
  private get heavy() { return Math.round((8 + Math.min(6, this.hard)) * (this.help.woe?.bridge ? 1.4 : 1)); }
  private fire(big: boolean, from: number, dur: number, n: number) { const s: Shot = { id: this.id++, k: 0, dur: dur * (this.help.light ? 1.25 : this.help.woe?.tower ? .78 : 1) * (1 - Math.min(.35, .06 * (this.hard - 1))), big, n, from, lane: this.R(), held: false, gone: false }; this.shots.push(s); this.ev.push({ k: 'fire', s }); }
  step(real: number) {
    for (const f of this.fly) { f.t -= real; /* whoever it was meant for is down already: it goes for the next one */ if (f.at.what === 'ship' && this.ships[f.at.i].hp <= 0) { const at = f.at, j = this.ships.findIndex((s, i) => s.hp > 0 && Math.abs(s.x) < 1 && (!this.armoured(i) || f.late || f.by !== 'throw')); if (j >= 0) at.i = j; } } for (const f of this.fly.filter((q) => q.t <= 0)) this.strike(f.at, f.dmg, f.by, f.late); this.fly = this.fly.filter((q) => q.t > 0); if (this.over) { this.t += real; return; }
    if (this.held && (this.heldT += real) > 5) { this.held.held = false; this.held = null; this.ev.push({ k: 'slip' }); }
    const dt = real * this.slow; this.t += dt; if (this.cd > 0 && (this.cd = Math.max(0, this.cd - dt)) === 0) this.ev.push({ k: 'ready' });
    for (const s of this.shots) if (!s.held && !s.gone && (s.k += dt / s.dur) >= 1) { s.gone = true; let n = s.n; if (this.help.rifles && !s.big && this.kind === 'bridge') n = Math.ceil(n * .6); n = Math.min(this.men, n); this.men -= n; this.ev.push({ k: 'land', s, n }); if (this.men <= 0) this.end(false, this.kind === 'bridge' ? 'men' : 'burnt'); }
    this.shots = this.shots.filter((s) => !s.gone); if (this.over) return; /* one at a time at first; later two, but never two that ripen together */ const calm = this.shots.length < Math.min(3, this.hard) && this.shots.every((s) => s.k > this.gap);
    if (this.help.siege && (this.siege -= dt) <= 0) { this.siege = 15; const i = this.ships.findIndex((s) => s.hp > 0 && Math.abs(s.x) < .9), at: Aim = this.kind === 'bridge' ? { what: 'leg' } : i < 0 ? { what: 'none' } : { what: 'ship', i }; if (this.kind === 'bridge' && !this.on) this.siege = 2; else { this.ev.push({ k: 'siege', at }); this.fly.push({ at, dmg: 1, by: 'siege', t: 1 }); } }
    if (this.kind === 'bridge') {
      if (this.help.boss) { this.bare = Math.max(0, this.bare - dt); this.ironUp += dt; const x = this.his; if (this.iron && x > 27) { this.iron = false; this.bare = 0; this.ev.push({ k: 'iron', on: false, hit: false }); } else if (!this.iron && this.hp > Fight.LASTS && x > -41 && x < 20 && (this.ironT -= dt) <= 0) { this.iron = true; this.ironUp = 0; this.ev.push({ k: 'iron', on: true, hit: false }); } }
      this.nose += this.speed * dt; for (let i = 0; i < WAGONS; i++) this.quiet[i] = Math.max(0, this.quiet[i] - dt);
      /* the wagons in sight: from the cliff (-48) to the right edge (+32) */ const seen = this.quiet.map((q, i) => ({ q, i, x: this.nose - back(i) })).filter((w) => w.x > -44 && w.x < 28 && w.q <= 0);
      if ((this.next -= dt) <= 0 && calm) { this.next = (3.6 - Math.min(2.2, .4 * this.hard)) * (this.help.woe?.wall ? .8 : 1); const w = seen[(this.R() * seen.length) | 0]; if (w) this.fire(false, w.i, 2.9, Math.round(4 + Math.min(4, this.hard)) + (this.help.woe?.wall ? 2 : 0)); else this.next = .6; }
      if ((this.big -= dt) <= 0 && calm) { this.big = 13 - Math.min(5, this.hard); const g = seen.filter((w) => w.i % 3 === 2), w = g[(this.R() * g.length) | 0]; if (w) this.fire(true, w.i, 4.2, this.heavy); else this.big = 1.5; }
      this.ships.forEach((s, i) => { if (s.hp <= 0) { s.fell += real; return; } s.x += s.dir * dt * .07; if (Math.abs(s.x) > .95 && Math.sign(s.x) === s.dir) s.dir = -s.dir; if ((s.next -= dt) <= 0) { if (calm) { s.next = 7; this.fire(true, -1 - i, 4.4, this.heavy); } else s.next = .4; } });
      if (this.nose > TRAIN + 6) this.end(false, 'through');
    } else { /* never long without something to do */ if (!this.shots.length && (this.idle += dt) > 1.3) { const s = this.ships.filter((q) => q.hp > 0).sort((a, b) => a.next - b.next)[0]; if (s) s.next = 0; this.idle = 0; } else if (this.shots.length) this.idle = 0;
      this.ships.forEach((s, i) => { if (s.hp <= 0) { s.fell += real; return; } s.x += s.dir * dt * (.055 + .008 * this.hard); if (Math.abs(s.x) > 1.05 && Math.sign(s.x) === s.dir) s.dir = -s.dir; if ((s.next -= dt) <= 0) { if (Math.abs(s.x) < 1.02 && this.calmNow()) { s.next = (7.4 - Math.min(4.2, .9 * this.hard)) * (this.help.woe?.wall ? .8 : 1) * (this.ships.filter((q) => q.hp > 0).length < 2 ? .6 : 1); this.fire(true, i, 4.4, this.help.woe?.bridge && this.R() < .5 ? 2 : 1); } else s.next = .5; } });
      if (this.t > 75) this.end(false, 'time');
    }
  }
}
/** a computer player: skill 0..1 = how often it sees a shot in time and how well it waits for the train */
export class Bot {
  private wait = 0; constructor(private f: Fight, private skill: number, private R = Math.random) {}
  step(dt: number) { const f = this.f; if ((this.wait -= dt) > 0 || f.over) return; this.wait = .35 + (1 - this.skill) * .5; const live = f.ships.map((s, i) => ({ s, i })).filter((q) => q.s.hp > 0 && Math.abs(q.s.x) < .9);
    const want: Aim = f.iron && this.R() < this.skill + .15 ? { what: 'wagon', i: HIS } : f.kind === 'bridge' ? (live.length && this.R() < .5 ? { what: 'ship', i: 0 } : f.on || this.R() > this.skill + .1 ? { what: 'leg' } : { what: 'wagon', i: Math.max(0, Math.min(9, Math.round((f.nose - 21.6) / WAGON) + 1)) }) : live.length && this.R() < .4 + this.skill * .6 ? { what: 'ship', i: live[(this.R() * live.length) | 0].i } : { what: 'none' };
    if (f.held) { f.send(want); return; } const s = f.shots.find((q) => q.k > RIPE + .05); if (s && this.R() < .15 + this.skill * .75) { f.tapShot(s); return; } if (f.cd <= 0 && want.what !== 'none' && (want.what !== 'wagon' || f.iron) && this.R() < .2 + this.skill * .6) f.gun(want); }
}
