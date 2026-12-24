import { Fight, type Help, type Man } from './rules';
/* THE CLOCK TOWER, going up. The first airship you fight from the square. Then a bomb takes your gun: you run across the square, up the stairs behind the great clock and out to the gun on the roof.
   There the ships are level with you. The last one steers for the tower itself: break it before it arrives, stop the wreck with your hand, and throw it away. Rules only (climb.ts draws the way, fight.ts the fight). */
/** the way over the square and up the stairs, in metres; seconds for each */ export const SQUARE = 17.4, STAIR = 5.7, RUN = 4.8, UP = 5.2;
/** his men: where on the way, how far beside it, when they stand up (0..1 the square, 1..2 the stairs) */ const HIS_MEN: [number, number, number][] = [[10, 1.5, .04], [13, -1.5, .22], [15.6, 1.7, .40], [18.6, -.5, .60], [6.9, .1, 1.06], [7.2, .8, 1.32], [7.4, -.75, 1.54]];
/** so long the last ship waits */ const ALONE = 17;
export class Climb extends Fight {
  /** 0 the square, 1 the way, 2 the roof */ part: 0 | 1 | 2 = 0; /** how close the last airship is: 1 = it is at the tower */ close = 0; /** it has turned towards you */ comes = false; /** the burning wreck drifts at you: k 0..1, then you hold it, then it is gone */ last: { k: number; held: number; away: number; hit: boolean } | null = null; private wait = -1; private quietT = 0; private lost = 0;
  constructor(level: number, help: Help, R: () => number = Math.random) { super('tower', level, help, R); const more = Math.min(4, Math.round(this.hard - 1)); this.ships = [[-.2, .62, 4 + (more > 1 ? 1 : 0), 2.5], [1.0, .8, 4 + (more >> 1), 1.5], [-.2, .9, 9 + more, 2]].map(([x, y, hp, next]) => ({ x, y, hp, next, dir: x < 0 ? 1 : -1, fell: 0 })); this.need = this.ships.map((s) => s.hp); }
  /** what each ship can take */ readonly need: number[];
  override armoured(i: number) { return !!this.help.trick && i === 2; }
  /** the ships you can see and hit now */ here(i: number) { const s = this.ships[i]; return s.hp > 0 && (this.part === 0 ? i === 0 : this.part === 2 && (i === 1 || (i === 2 && this.comes))); }
  override get slow() { const k = super.slow; return this.last ? 1 : this.held && this.part === 2 ? /* up here the world waits less for you */ Math.max(.36, k) : k; }
  override get hard() { return 1 + (this.level - 1) * .75; }
  get alone() { return ALONE - this.quietT; }
  /** seconds until the last ship is at the tower */ get secs() { return Math.max(17, 22 - 1.0 * (this.hard - 1)); }
  override get gone() { const u = Math.min(2, this.road?.u ?? 0); return u < 1 ? SQUARE * u : STAIR * (u - 1); }
  /** you are on the stairs */ get inside() { return (this.road?.u ?? 0) >= 1; }
  private post() { this.part = 1; this.road = { t: 0, u: 0, go: false }; this.held = null; this.keen = null; this.shots = []; this.fly = []; this.foes = HIS_MEN.map(([s, x, at], id): Man => ({ id, s, x, at, t: 0, T: this.help.light ? 2.1 : 1.55 - Math.min(.35, .08 * (this.hard - 1)), gone: 0, fired: false })); this.ev.push({ k: 'post', n: 0 }); }
  protected override walk(dt: number) { const r = this.road!; r.t += dt; if (this.waits && r.t > 7) this.run(); if (!r.go) return; const was = r.u; r.u = Math.min(2, r.u + dt / (r.u < 1 ? RUN : UP)); if (was < 1 && r.u >= 1) { for (const m of this.foes) if (m.id < 4 && m.t && !m.gone) m.fired = true; this.ev.push({ k: 'inside' }); }
    for (const m of this.foes) { if (m.gone) { m.gone += dt; continue; } if (r.u < m.at || m.fired || (m.id < 4) === this.inside) continue; if (!m.t) this.ev.push({ k: 'man', m }); m.t += dt; if (m.t >= m.T) { m.fired = true; /* he throws his torch, or holds you up while they bomb: never more than three houses on the way */ const n = this.lost < 3 && this.men > 2 ? 1 : 0; this.lost += n; this.men -= n; this.ev.push({ k: 'shot', m, n }); } }
    if (r.u < 2) return; this.road = null; this.part = 2; this.near = true; this.cd = 0; this.ev.push({ k: 'there' }); }
  /** the wreck: a tap while it is gold stops it, the next throws it away */ grab() { const w = this.last; if (!w || w.away || w.hit) return; if (w.held) { if (w.held > .5) { w.away = .001; this.ev.push({ k: 'away' }); } return; } if (w.k < .5) { this.ev.push({ k: 'soon' }); return; } w.held = .001; this.ev.push({ k: 'grab' }); }
  protected override cleared() { this.shots = []; this.held = null; this.last = { k: 0, held: 0, away: 0, hit: false }; this.ev.push({ k: 'drift' }); }
  protected override night(dt: number, real: number) {
    const w = this.last; this.ships.forEach((s) => { if (s.hp <= 0) s.fell += real; });
    if (w) { if (w.away) { if ((w.away += real) > 2.2) this.end(true, 'clear'); } else if (w.held) { if ((w.held += real) > 12) this.grab(); } else if (w.hit) { if ((w.k += real) > 2.6) this.end(this.men > 0, this.men > 0 ? 'clear' : 'ram'); } else if ((w.k += real / 4.2) > 1.09) { w.hit = true; w.k = 1.1; const n = Math.min(3, this.men); this.men -= n; this.ev.push({ k: 'roof', n }); } return; }
    if (this.part === 0) { const s = this.ships[0]; if (this.wait > 0) { if ((this.wait -= real) <= 0) this.post(); return; } if (s.hp <= 0) { this.wait = 2.6; this.shots = []; this.held = null; return; } if (this.t > 34 && !this.held && !this.fly.length) { /* it goes up to the others, as strong as you left it */ this.ships[1].hp += s.hp; this.need[1] += s.hp; s.hp = 0; s.x = 9; this.ev.push({ k: 'gone' }); this.wait = 1.6; this.shots = []; return; } }
    else if (!this.comes && (this.ships[1].hp <= 0 || (this.quietT += dt) > ALONE)) { this.comes = true; this.close = .15; this.ships[2].next = 2.2; this.ev.push({ k: 'flag' }); }
    if (this.comes && this.ships[2].hp > 0) { this.close += (dt + real) / 2 / this.secs; if (this.close >= 1) return this.end(false, 'ram'); }
    if (!this.shots.length && (this.idle += dt) > 1.3) { const s = this.ships.filter((_, i) => this.here(i)).sort((a, b) => a.next - b.next)[0]; if (s) s.next = 0; this.idle = 0; } else if (this.shots.length) this.idle = 0;
    this.ships.forEach((s, i) => { if (!this.here(i)) return; s.x += s.dir * dt * (i === 2 ? .035 : .055 + .008 * this.hard); const wide = i === 2 ? .3 : 1.0; if (Math.abs(s.x) > wide && Math.sign(s.x) === s.dir) s.dir = -s.dir; if ((s.next -= dt) > 0) return; if (!this.calmNow()) { s.next = .4; return; }
      const roof = this.part === 2; const q = roof ? this.push : 1; if (roof) this.push = Math.max(.5, q * .88); s.next = ((roof ? 4.6 : 6.4) - Math.min(2.6, .7 * (this.hard - 1)) - (i === 2 ? 1.2 * this.close : 0)) * q; const dur = roof ? (3.3 - (i === 2 ? .7 * this.close : 0)) * (.4 + .6 * q) : 4.2, n = this.help.woe?.bridge && this.R() < .5 ? 2 : 1; this.fire(true, i, dur, n); if (roof ? this.R() < Math.min(.95, .75 + .12 * (this.hard - 1)) : this.t > 12 && this.R() < .3) this.fire(true, i, dur, n, Math.max(.45, 1.1 - .12 * (this.hard - 1)) * (.4 + .6 * q)); });
  }
  protected override strike(...a: Parameters<Fight['strike']>) { const [at] = a; if (at.what === 'ship' && !this.here(at.i)) { const j = this.ships.findIndex((_, i) => this.here(i)); if (j < 0) return; at.i = j; } const was = this.ships.map((s) => s.hp); super.strike(...a); /* every blow holds it off a little */ if (this.ships[2].hp < was[2]) this.close = Math.max(0, this.close - .03); }
  override gun(at: Parameters<Fight['gun']>[0]) { return this.part === 1 || this.last ? false : super.gun(at); }
  override get loadNow() { return this.part === 2 ? Math.min(6, this.load) : this.load; }
}
