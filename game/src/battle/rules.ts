import type { War } from '../town/war';
import { Fire, OUR_Z, type Ev, type Volley } from '../next/fire';
/* THE ONE-MINUTE BATTLE, rules only: no drawing, no page (play.ts draws it, bots.ts plays it).
   Their volleys, their shell and the airship's bomb can be caught when the ring closes and sent back.
   Rifles, machine gun and cannon fire at what you choose and take time to load. The numbers are the calm arms battle's (next/firefight.ts?arms). */
export const WEAP = [{ reload: 1.8, r: 5, n: 2, p: .5, fly: .25 }, { reload: 6, r: 12, n: 4, p: .6, fly: .55 }, { reload: 9, r: 9, n: 5, p: 1, fly: 1.1 }] as const;
/** the big gun's one shot */ export const BIG = { fly: 1.5, r: 24, n: 40 } as const;
/** a volley can be held from this share of its flight on */ export const RIPE = .53, BOMB_RIPE = .6, /** the airship lets its bomb go here */ DROP = .45;
export type BEv = Ev
  | { k: 'shot'; w: number; x: number; gun: boolean; air: boolean } | { k: 'land'; w: number; x: number; n: number; gun: boolean; air: '' | 'hit' | 'off' }
  | { k: 'ready'; w: number } | { k: 'dry'; w: number } | { k: 'new'; w: number }
  | { k: 'gunfire'; g: number } | { k: 'lastsoon' } | { k: 'lastgun' } | { k: 'gate' } | { k: 'air' } | { k: 'held'; what: 'shell' | 'bomb' } | { k: 'back'; what: 'shell' | 'bomb'; x: number; n: number; gun: number } | { k: 'burst'; what: 'shell' | 'bomb'; n: number }
  | { k: 'big'; x: number } | { k: 'bigland'; x: number; n: number; gun: number }
  | /** a heavy shell nobody can catch: it is told first, then it lands */ { k: 'heavy'; soon: boolean; n: number } | /** runners who come near shoot as they run */ { k: 'bitten'; r: Rush; n: number }
  | /** the first wall, where you stand in the line yourself: a man comes over the sandbags at you, you knock him off, you lose hearts, the heavy shell breaks your cannon */ { k: 'climb'; c: Climber } | { k: 'thrown'; c: Climber } | { k: 'heart'; n: number; why: 'volley' | 'shell' | 'man' } | { k: 'broken' }
  | { k: 'rush'; r: Rush } | { k: 'turned'; r: Rush; heal: boolean } | { k: 'stormed'; r: Rush; n: number }
  | { k: 'town'; x: number; n: number; first: boolean } | { k: 'breaking' } | { k: 'fallen'; ids: number[]; x: number; why: 'volley' | 'rifle' | 'mg' | 'cannon' | 'shell' | 'bomb' | 'town' | 'big' };
/** something single that comes at us: their shell, the airship's bomb. k = 0..1 of its way */
interface Threat { on: boolean; k: number; dur: number; frozen: boolean; ht: number; thrown: boolean; ft: number; x: number; next: number }
const threat = (next: number): Threat => ({ on: false, k: 0, dur: 6, frozen: false, ht: 0, thrown: false, ft: 0, x: 0, next });
export interface Setup { round: number; /** how much faster the cannon loads, 0..3 */ cap: number; /** the town's guns behind us, 0 = none, 1..3 = the more often */ guns: number; /** extra men on our line */ men?: number; /** levels built in the town, 0..9 */ town?: number; /** the enemy storms our wire in rushes */ storm?: boolean; /** the big gun stands in the square: one huge shot a battle */ big?: boolean; vet: number; /** fought from the valley map: how strong they are, and what the places you hold or lost change */ war?: Pick<War, 'level' | 'woe' | 'have'>; R?: () => number }
/** THE STORM, the second kind of wall: their line stays back and sends men running at our wire, lane by lane, and at the end everyone at once.
    A rush that is shot down to two men turns back; one that arrives costs us men for every runner left. Hold until the last rush is over. */
export interface Rush { /** shots of theirs still to come out */ bite?: number; id: number; x: number; k: number; dur: number; ids: number[]; n: number; last: boolean }
/** t = the latest second it sets off (sooner when the one before is over); behind = it follows the one before without waiting */ const RUSH: { t: number; lanes: number[]; n: number; dur: number; behind?: number }[] = [{ t: 3.5, lanes: [-20], n: 10, dur: 8.5 }, { t: 12.5, lanes: [22], n: 12, dur: 8 }, { t: 21, lanes: [-24, 20], n: 10, dur: 8.5 }, { t: 30, lanes: [0], n: 16, dur: 7.5 }, { t: 36.5, lanes: [-26], n: 13, dur: 6.5 }, { t: 42, lanes: [24, -20], n: 12, dur: 8 }, { t: 50, lanes: [-28, 0, 28], n: 13, dur: 8.5 }, { t: 0, lanes: [-14, 15], n: 11, dur: 8, behind: 5 }];
/** how many runners a weapon can stop, and how surely */ const STOPS = [{ n: 4, p: .7 }, { n: 8, p: .85 }, { n: 10, p: 1 }] as const, LANE = 12;
/** a man on your own sandbags. t = seconds since he set foot there: he is up at UP_IN, and hurts you at STAB, and again every AGAIN */
export interface Climber { id: number; i: number; side: number; t: number; hits: number; from: number; /** he comes at you while you run across the field (onward.ts): how long until he has you, and he is gone again after that */ meet?: number }
export const HEARTS = 5, UP_IN = .5, STAB = 3, AGAIN = 2.2;
export class Battle {
  F: Fire; men: number; readonly total: number; ev: BEv[] = []; cd = [0, 0, 0]; /** weapons shown so far */ open: number; kills = [0, 0, 0]; caught = 0; took = false; /** the big gun: ready, on its way, used */ big: 'none' | 'ready' | 'away' | 'used' = 'none'; private bigX = 0; private bigT = 0;
  /** you stand in this line yourself: your hearts decide, not the count of men */ readonly solo: boolean; hearts = HEARTS; climbers: Climber[] = []; /** your cannon was hit */ broken = false; protected safe = 0; protected nextClimb = 1e9; protected cid = 0; protected queue: { i: number; t: number; side: number }[] = [];
  rushes: Rush[] = []; /** rushes sent so far */ wave = 0; readonly waves = RUSH.length - 1; protected began = 0; /** what the player pointed at: the airship, or a group of runners */ mark: 'air' | number | null = null; private rid = 0; get sent() { return this.rid; } stopped = 0;
  shell = threat(22); bomb = threat(26); bombHp = 3; guns: { x: number; down: boolean }[]; turn = 0;
  /** 0 = show the catch, 1 = show the throw, 2 = free */ lesson: number; private shots: { w: number; x: number; t: number; gun: number; air: boolean }[] = []; private used = 0; private warned = false; private town: number; private told = false; protected R: () => number; private slowLoad = 1;
  constructor(public s: Setup) {
    const W = s.war, woe = W?.woe ?? {}, got = (p: War['have'][number]) => !!W?.have.includes(p); this.slowLoad = woe.street ? 1.4 : 1; this.solo = s.round === 1 && !W && !s.storm;
    this.men = this.total = 120 + (s.men ?? 0) - (woe.farms ? 20 : 0); const R = (this.R = s.R ?? Math.random), F = (this.F = new Fire(R, s.round === 1, this.total, Math.round((s.round === 1 ? 150 : (s.storm ? 290 : 250) + 7 * Math.min(9, s.town ?? 0) + (s.big ? 40 : 0)) * (1 + (s.round === 1 ? .25 : .09) * Math.min(7, (W?.level ?? 1) - 1) + (woe.wall ? .1 : 0))) /* they come in greater numbers as the town grows */, { total: this.total, alive: () => this.men, aim: (r) => (this.men ? { x: (r() - .5) * 26, z: OUR_Z + 3 } : null), hit: (_x, _z, n) => (n && this.men ? (this.solo || this.men--, 1) : 0) }));
    Object.assign(F, { kill: .4, rate: .8, breakAt: .3, winAt: .3, landP: .55 * (got('rifles') ? .75 : 1) * (woe.bridge ? 1.3 : 1), spd: .6 * (got('light') ? .85 : woe.tower ? 1.2 : 1), calm: 15, vet: s.vet, hold: () => this.shell.on || (this.bomb.on && !this.bomb.thrown) });
    if (s.storm) { Object.assign(F, { near: 440, foeZ: 446, secs: 1e9, breakAt: 0, winAt: 0, spd: F.spd * 1.3, rate: .95, kill: .22 }); this.shell.next = 16.5; this.bomb.next = 27; }
    /* the first wall ends with a charge: when their line is thin enough, what is left of its middle runs at the wire */ if (s.round === 1 && !W) Object.assign(F, { near: 390, breakAt: .62, winAt: 0, easyN: 18, easyLand: .45, crawl: .4 });
    this.lesson = s.round === 1 ? 0 : 2; if (s.big) this.big = 'ready'; this.open = s.round === 1 && W ? 1 : 3; if (this.solo) Object.assign(F, { rate: .72, calm: 9 }); this.town = s.guns ? 7 : 1e9; this.guns = [{ x: 9, down: false }, ...(s.round > 2 ? [{ x: -13, down: false }] : [])];
  }
  /** the runner group that matters most now: the one nearest our wire */
  get urgent() { return this.rushes.reduce<Rush | null>((a, r) => (!a || r.k > a.k ? r : a), null); }
  /** where a throw is worth most: many men, and near */
  get worst() { const v = (r: Rush) => this.alive(r) * (.35 + r.k); return this.rushes.reduce<Rush | null>((a, r) => (!a || v(r) > v(a) ? r : a), null); }
  private get airUp() { return this.bomb.on && !this.bomb.thrown; }
  /** what weapon w fires at when only its button is pressed: what the player pointed at, else the runners, else the airship */
  target(w: number): 'air' | Rush | null { const m = this.mark, r = typeof m === 'number' ? this.rushes.find((o) => o.id === m) : undefined; if (r) return r; if (m === 'air' && this.airUp && w < 2) return 'air'; return this.urgent ?? (this.airUp && w < 2 ? 'air' : null); }
  /** the player points at a group or at the airship */
  point(x: number, onAir: boolean) { const r = onAir ? undefined : this.rushAt(x, 14); this.mark = onAir && this.airUp ? 'air' : r ? r.id : null; }
  alive(r: Rush) { return r.ids.filter((i) => this.F.foes[i].up).length; }
  private rushAt(x: number, near = LANE) { return this.rushes.filter((r) => Math.abs(r.x - x) < near).sort((a, b) => Math.abs(a.x - x) - Math.abs(b.x - x))[0]; }
  /** a blow that lands on runners */
  private cut(r: Rush, max: number, p: number, why: Extract<BEv, { k: 'fallen' }>['why']) { const ids: number[] = []; for (const i of r.ids) if (this.F.foes[i].up && ids.length < max && this.R() < p) { this.F.foes[i].up = false; this.F.foes[i].fell = this.F.t; ids.push(i); } if (ids.length) this.ev.push({ k: 'fallen', ids, x: r.x, why }); return ids.length; }
  protected runs(i: number) { return this.rushes.some((r) => r.ids.includes(i)); }
  /** the runners come on; stopped or arrived, they are done */
  protected push(dt: number) { const F = this.F;
    for (const r of this.rushes) { r.k += dt / r.dur; const n = this.alive(r); /* the first wall: the longer you let them come, the more of your men they shoot on the way */ if (!this.s.storm && !this.solo && r.k > .45 && r.k < 1 && n > 2 && !this.hanging && this.men > this.total * .55) { r.bite = (r.bite ?? 0) + dt * n * .16; const k = Math.min(Math.floor(r.bite), this.men - 1); if (k >= 1) { r.bite -= k; this.men -= k; this.ev.push({ k: 'bitten', r, n: k }); } } if (n <= 2) { this.stopped++; this.rest = F.t; r.k = -1; /* whoever turns a rush back gets his breath again: one heart */ const heal = this.solo && this.hearts < HEARTS; if (heal) { this.hearts++; this.men = Math.round(this.total * (.2 + .16 * this.hearts)); } this.ev.push({ k: 'turned', r, heal }); } else if (r.k >= 1 && this.solo) { /* they are at the sandbags: some come over, the others go down in front of them */ this.rest = F.t; r.k = -1; this.stormedIn(r); } else if (r.k >= 1) { this.rest = F.t; r.k = -1; const lost = Math.min(this.men, Math.round(n * 1.3)); this.men -= lost; this.ev.push({ k: 'stormed', r, n: lost }); for (const i of r.ids) F.foes[i].up = false; } }
    this.rushes = this.rushes.filter((r) => r.k >= 0); }
  /** never a man on your wall and fire in the air together, not even in the charge */ protected tidy = false;
  private stormedIn(r: Rush) { const up = r.ids.filter((i) => this.F.foes[i].up), n = Math.min(3, Math.ceil(up.length / 4)); up.forEach((i, k) => { if (k < n) { this.F.foes[i].up = false; this.queue.push({ i, t: k * .9, side: k % 2 ? -Math.sign(r.x || 1) : Math.sign(r.x || 1) }); } }); this.cut({ ...r, ids: up.slice(n) }, 99, 1, 'rifle'); }
  /** a blow that reaches you. After one you are safe for a moment */
  protected wound(n: number, why: 'volley' | 'shell' | 'man') { if (this.F.t < this.safe || this.over) return; this.safe = this.F.t + .8; this.hearts = Math.max(0, this.hearts - n); const was = this.men; this.men = Math.round(this.total * (this.hearts ? .2 + .16 * this.hearts : .2)); this.ev.push({ k: 'heart', n, why }); if (!this.hearts) { this.F.end(false, false); this.ev.push(...this.F.events.splice(0)); } void was; }
  /** how many you have knocked off */ struck = 0;
  /** knock him off your wall */
  strike(id: number) { const c = this.climbers.find((o) => o.id === id); if (!c || this.over) return false; this.climbers = this.climbers.filter((o) => o !== c); this.struck++; this.ev.push({ k: 'thrown', c }); return true; }
  protected climb(dt: number) { const F = this.F; if (this.acts && this.nextClimb > 1e8) this.nextClimb = F.t + 4.5;
    /* single men come through the smoke all the time; more of them at someone they cannot hurt, fewer at someone who is nearly down */ if (F.t > this.nextClimb && this.charge < 2) { this.nextClimb = F.t + (this.hearts > 4 ? 4.2 : this.hearts > 2 ? 6.5 : 11) * (this.acts > 2 ? .8 : 1); const pair = this.hearts > 4 && this.acts > 1 && this.R() < .5, side = this.R() < .5 ? -1 : 1; for (const s of pair ? [side, -side] : [side]) { const l = F.foes.map((m, i) => [m, i] as const).filter(([m, i]) => m.up && !this.runs(i) && Math.abs(m.x - s * 24) < 16); const e = l[Math.floor(this.R() * Math.min(12, l.length))]; if (e) { e[0].up = false; this.queue.push({ i: e[1], t: s === side ? 0 : .5, side: s }); } } }
    /* one thing at a time: nobody steps up while fire is in the air, and until the charge they do not fire while a man is on your wall */ const busy = this.hanging || this.shell.on || F.volleys.some((v) => !v.done && !v.thrown); if (this.climbers.length && (this.acts < 3 || this.tidy)) { F.nextV = Math.max(F.nextV, F.t + .6); this.shell.next = Math.max(this.shell.next, F.t + 1); }
    for (const q of this.queue) q.t -= dt; for (const q of this.queue.filter((o) => o.t <= 0)) { if (busy || this.climbers.some((c) => c.side === q.side)) { q.t = .3; continue; } const c: Climber = { id: ++this.cid, i: q.i, side: q.side, t: 0, hits: 0, from: 0 }; this.climbers.push(c); q.i = -1; this.ev.push({ k: 'climb', c }); } this.queue = this.queue.filter((q) => q.i >= 0);
    for (const c of this.climbers) { c.t += dt; if (c.t > STAB + c.hits * AGAIN) { c.hits++; this.wound(1, 'man'); } } }
  private storm(dt: number) { const F = this.F, W = RUSH[this.wave];
    const free = !this.rushes.length && !this.hanging && F.t > this.rest + 1.5, go = !!W && (W.behind ? F.t > this.began + W.behind : F.t >= W.t || (this.wave > 0 && free));
    /* men who follow the last rush come only at a line that still stands well */ if (go && W.behind && this.men < this.total * .5) this.wave++; else if (go) { this.wave++; this.began = F.t; const last = this.wave >= this.waves, more = Math.floor((this.s.round - 2) / 2) * 2;
      for (const x of W.lanes) { const ids = F.foes.map((m, i) => [m, i] as const).filter(([m, i]) => m.up && !this.runs(i)).sort((a, b) => Math.abs(a[0].x - x) + Math.floor(a[1] / 50) * 7 - Math.abs(b[0].x - x) - Math.floor(b[1] / 50) * 7).slice(0, W.n + more).map(([, i]) => i); const r: Rush = { id: ++this.rid, x, k: 0, dur: W.dur, ids, n: ids.length, last }; this.rushes.push(r); this.ev.push({ k: 'rush', r }); }
      /* the last rush comes under their own fire: it is also the way to stop it */ if (last) F.nextV = Math.min(F.nextV, F.t + 1.2); }
    this.push(dt);
    if (this.wave === RUSH.length && !this.rushes.length) F.nextV = 1e9; /* nothing of theirs still hangs in the air when it is over */ if (this.wave === RUSH.length && !this.rushes.length && !F.volleys.some((v) => !v.done) && this.men >= this.total * .25 && F.t > this.rest + .5) { F.end(true, true); this.ev.push(...F.events.splice(0)); } }
  protected rest = 0;
  /** the first wall: their line, and every time it has thinned enough some of it runs at the wire. At the end both sides come, and the middle after them */ charge = 0; protected acts = 0; protected toll = 0;
  protected run(x: number, n: number, dur: number, last: boolean) { const F = this.F, ids = F.foes.map((m, i) => [m, i] as const).filter(([m, i]) => m.up && !this.runs(i)).sort((a, b) => Math.abs(a[0].x - x) + Math.floor(a[1] / 50) * 6 - Math.abs(b[0].x - x) - Math.floor(b[1] / 50) * 6).slice(0, n).map(([, i]) => i), r: Rush = { id: ++this.rid, x, k: 0, dur, ids, n: ids.length, last }; this.rushes.push(r); this.ev.push({ k: 'rush', r }); }
  protected firstWall(dt: number) { if (this.solo) this.climb(dt); if (this.over) return; const F = this.F, share = this.left / F.foes.length, free = !this.rushes.length && !this.hanging && !this.shell.on && F.t > this.rest + 1.2;
    if (this.lesson === 2 && !this.charge && free) { if (this.acts === 0 && (share < .93 || F.t > 12)) { this.acts = 1; this.run(-19, 12, 6.9, false); } else if (this.acts === 1 && (share < .78 || F.t > 22)) { this.acts = 2; this.run(20, 15, 7, false); } else if (this.acts === 2 && (share <= F.breakAt || F.t > 36)) { this.acts = 3; this.charge = 1; this.began = F.t; F.secs = 1e9; this.run(-22, 15, 7.6, true); this.run(21, 15, 8.8, true); F.nextV = F.t + 3.2; } }
    /* war takes some however well you catch: as the charge begins a heavy shell comes down on the line */ if (this.acts === 3 && !this.toll && F.t > this.began + .3 && !F.volleys.some((v) => !v.done) && !(this.solo && (this.shell.on || this.hanging || this.climbers.length))) { this.toll = F.t + 1.4; F.nextV = Math.max(F.nextV, F.t + 2.4); this.shell.next = Math.max(this.shell.next, F.t + 4); this.ev.push({ k: 'heavy', soon: true, n: 0 }); } if (this.toll > 0 && F.t > this.toll) { this.toll = -1; if (this.solo) { this.broken = true; this.open = 2; this.ev.push({ k: 'heavy', soon: false, n: 0 }, { k: 'broken' }); } else { const n = this.men > this.total * .6 ? 16 : 6; /* never the blow that decides it */ this.men -= n; this.ev.push({ k: 'heavy', soon: false, n }); } }
    if (this.acts === 3 && F.t > this.began + 5) { this.acts = 4; if (this.men > this.total * .65) this.run(0, 14, 6.8, true); }
    if (this.rushes.length) this.push(dt);
    /* and then the gun behind their gate. The fight is over when you have caught its shell and thrown it back in there; each one that is missed costs men */
    if (this.acts === 4 && !this.rushes.length && !this.climbers.length && !this.queue.length) { this.charge = 2; F.nextV = 1e9; const S = this.shell; if (!this.gate && !F.volleys.some((v) => !v.done) && !this.hanging) { this.gate = F.t + 2.6; this.ev.push({ k: 'lastsoon' }); } if (!S.on && !this.hanging && this.gate && !F.volleys.some((v) => !v.done) && F.t > this.gate) { this.gate = F.t + 7.5; this.last = true; Object.assign(S, { on: true, k: 0, dur: 5, frozen: false, thrown: false }); this.ev.push({ k: 'lastgun' }); } } }
  /** the shell in the air is the last one, from behind the gate */ last = false; protected gate = 0;
  /** runners may come: buttons and taps know them */ get stormy() { return !!this.s.storm || this.rushes.length > 0; }
  get goal() { return Math.round(this.F.foes.length * this.F.breakAt); }
  get left() { return this.F.alive(this.F.foes); }
  get over() { return this.F.over; }
  /** what hangs in the air now, waiting to be sent */
  get hanging(): 'volley' | 'shell' | 'bomb' | null { return this.F.hanging ? 'volley' : this.shell.on && this.shell.frozen && !this.shell.thrown ? 'shell' : this.bomb.on && this.bomb.frozen && !this.bomb.thrown ? 'bomb' : null; }
  /** the first battle waits for you at its first catch, and at its first shell */
  get slow() { return (this.lesson === 0 && this.F.volleys.some((v) => !v.frozen && !v.done && v.t > v.dur * .62)) || (this.s.round === 1 && !this.caught && this.shell.on && !this.shell.frozen && this.shell.k > .7) ? .1 : /* and at the first man on your wall */ this.solo && !this.struck && this.climbers.some((c) => c.t > UP_IN + .3 && c.t < STAB) ? .3 : 1; }
  volleyRipe(v: Volley) { return !v.frozen && !v.done && v.t >= v.dur * RIPE && (v.shook ?? 0) < 2; }
  catchVolley(v: Volley) { return this.volleyRipe(v) && this.F.stop(v); }
  catchThreat(what: 'shell' | 'bomb') { const o = this[what]; if (!o.on || o.frozen || o.thrown || o.k < (what === 'bomb' ? BOMB_RIPE : .12) || this.over) return false; o.frozen = true; o.ht = 0; this.caught++; this.ev.push({ k: 'held', what }); return true; }
  /** the airship was hit and flies on: can one of the guns that reach it still be loaded before it lets go? */
  get airChance() { const left = (DROP - this.bomb.k) * this.bomb.dur; return this.bomb.on && left > .3 && [0, 1].some((w) => w < this.open && this.cd[w] + WEAP[w].fly < left); }
  /** send what hangs at x along their line */
  send(x: number) { const h = this.hanging; if (!h || this.over) return false; if (h === 'volley') { /* aimed at the foremost men still standing there: a gap in the first rows must not swallow it */ const zs = this.F.foes.filter((m) => m.up && Math.abs(m.x - x) < 9).map((m) => m.z).sort((a, b) => b - a), z = zs[Math.min(zs.length - 1, 5)]; return this.F.send(x, zs.length ? Math.min(this.F.foeZ - 1, z - 1) : this.F.foeZ - 1); } Object.assign(this[h], { thrown: true, ft: 0, x }); return true; }
  thickest() { let n = 0, x = 0; const up = this.F.foes.filter((m) => m.up); for (let c = -48; c <= 48; c += 4) { const k = up.filter((m) => Math.abs(m.x - c) < 12).length; if (k > n) { n = k; x = c; } } return { x, n }; }
  /** fire weapon w; with no x it picks the best thing for it */
  fire(w: number, x?: number) {
    if (this.over || w >= this.open) return false; if (this.cd[w] > 0) { this.ev.push({ k: 'dry', w }); return false; }
    const tg = x === undefined && this.stormy ? this.target(w) : null, g = this.guns.findIndex((o) => !o.down && (x === undefined || Math.abs(o.x - x) < 7)), air = x === undefined && w < 2 && (this.stormy ? tg === 'air' : this.airUp), tk = this.thickest(), run = x === undefined ? (tg && tg !== 'air' ? tg : null) : this.rushAt(x), gun = w === 2 && !(run && x === undefined) && !(run && Math.abs(run.x - x!) < 5) ? g : -1, at = gun >= 0 ? this.guns[gun].x : run ? run.x : x ?? tk.x + (w ? 0 : (this.R() - .5) * 10);
    this.cd[w] = this.load(w); this.shots.push({ w, x: at, t: 0, gun, air }); this.ev.push({ k: 'shot', w, x: at, gun: gun >= 0, air }); if (!this.broken && this.open === w + 1 && w < 2 && ++this.used >= (w ? 1 : 2)) { this.open++; this.used = 0; this.ev.push({ k: 'new', w: w + 1 }); } return true;
  }
  /** the big gun: once a battle, at the thickest of them */
  fireBig() { if (this.over || this.big !== 'ready' || this.hanging) return false; this.big = 'away'; this.bigT = 0; this.bigX = Math.max(-34, Math.min(34, (this.urgent ?? this.thickest()).x)); this.ev.push({ k: 'big', x: this.bigX }); return true; }
  /** a tap on the field: what you tap picks the weapon */
  tapField(x: number, onAir = false) { if (this.stormy) this.point(x, onAir);
    if (onAir && this.bomb.on && !this.bomb.thrown) { const w = this.cd[1] <= 0 && this.open > 1 ? 1 : 0; return this.fire(w); }
    if (this.open > 2 && this.guns.some((g) => !g.down && Math.abs(g.x - x) < 8) && this.cd[2] <= 0) return this.fire(2, x);
    { const r = this.rushAt(x, 14); if (r) return this.fire(this.cd[1] <= 0 && this.alive(r) > 4 ? 1 : this.cd[0] <= 0 || this.cd[2] > 0 ? 0 : 2, r.x); }
    const tk = this.thickest(); return this.fire(this.open > 1 && this.cd[1] <= 0 && Math.abs(x - tk.x) < 13 && tk.n >= 6 ? 1 : 0, x);
  }
  load(w: number) { return WEAP[w].reload / (w === 2 ? (1 + this.s.cap * .5) / this.slowLoad : 1); }
  private drop(x: number, r: number, max: number, why: Extract<BEv, { k: 'fallen' }>['why'], p = 1) { const ids: number[] = [], F = this.F, near = F.foes.map((m, i) => [m, i] as const).filter(([m, i]) => m.up && Math.abs(m.x - x) < r && !this.runs(i)).sort((a, b) => Math.abs(a[0].x - x) - Math.abs(b[0].x - x)); for (const [m, i] of near) { if (ids.length >= max) break; if (this.R() < p) { m.up = false; m.fell = F.t; ids.push(i); } } if (ids.length) this.ev.push({ k: 'fallen', ids, x, why }); return ids.length; }
  private land(s: { w: number; x: number; gun: number; air: boolean }) { const w = WEAP[s.w]; let air: '' | 'hit' | 'off' = '', gun = false, n = 0;
    if (s.air && this.bomb.on && !this.bomb.thrown) { this.bombHp -= [1, 2, 3][s.w] * (this.bomb.frozen ? 2 : 1); air = 'hit'; if (this.bombHp <= 0) { air = 'off'; this.bomb.on = false; this.bomb.next = this.F.t + 14; } }
    if (s.gun >= 0 && !this.guns[s.gun].down) { gun = this.guns[s.gun].down = true; }
    if (!s.air) { const r = this.rushAt(s.x); if (r && !gun) n = this.cut(r, STOPS[s.w].n, STOPS[s.w].p, (['rifle', 'mg', 'cannon'] as const)[s.w]); else n = this.drop(s.x, w.r + 4, w.n, (['rifle', 'mg', 'cannon'] as const)[s.w], w.p); } this.kills[s.w] += n; this.ev.push({ k: 'land', w: s.w, x: s.x, n, gun, air }); }
  step(real: number) { const F = this.F; if (F.over) return; real *= this.slow; const wasUp = F.foes.map((m) => m.up); F.step(real); const dt = real * F.pace * (this.hanging && !F.hanging ? F.crawl : 1);
    { const ids = F.foes.flatMap((m, i) => (wasUp[i] && !m.up ? [i] : [])); if (ids.length) { const h = F.events.find((e) => e.k === 'hit'); this.ev.push({ k: 'fallen', ids, x: h && h.k === 'hit' ? h.x : F.foes[ids[0]].x, why: h ? 'volley' : 'rifle' }); } }
    for (const e of F.events) if (e.k === 'hit') { const r = this.rushAt(e.x, 14); if (r) e.n += this.cut(r, Math.round(9 * Math.max(.7, e.power)), .95, 'volley'); }
    for (const e of F.events.splice(0)) { this.ev.push(e); if (e.k === 'landed' && e.n && this.solo) this.wound(1, 'volley'); if (e.k === 'stop') { this.caught++; if (this.lesson === 0) this.lesson = 1; } if (e.k === 'hit' && this.lesson === 1) this.lesson = 2; } if (F.over) return;
    for (let i = 0; i < 3; i++) if (this.cd[i] > 0 && (this.cd[i] = Math.max(0, this.cd[i] - dt)) === 0) this.ev.push({ k: 'ready', w: i });
    for (const s of this.shots) { s.t += dt; if (s.t >= WEAP[s.w].fly) this.land(s); } this.shots = this.shots.filter((s) => s.t < WEAP[s.w].fly);
    if (this.big === 'away' && (this.bigT += dt) >= BIG.fly) { this.big = 'used'; const x = this.bigX, gun = this.guns.findIndex((g) => !g.down && Math.abs(g.x - x) < BIG.r); if (gun >= 0) this.guns[gun].down = true; let n = this.drop(x, BIG.r, BIG.n, 'big'); for (const r of this.rushes) if (Math.abs(r.x - x) < BIG.r) n += this.cut(r, 99, 1, 'big'); this.ev.push({ k: 'bigland', x, n, gun }); }
    const oa = this.men / this.total; F.rate = this.solo ? (this.hearts < 3 ? 1.15 : .72) : oa < .45 ? 1.1 : .8; if (oa < .5 && !this.warned) { this.warned = true; this.ev.push({ k: 'breaking' }); }
    if (this.s.storm) this.storm(dt); else if (this.s.round === 1 && !this.s.war) this.firstWall(dt); if (F.over) return;
    // one danger at a time: their gun, then the airship
    const quiet = !F.volleys.some((v) => !v.done && !v.thrown), S = this.shell, B = this.bomb;
    if (this.lesson === 2 && quiet && !(this.s.round === 1 && this.rushes.length) && !S.on && !B.on && F.t > S.next && !this.charge && !(this.s.storm && F.t > 44) && this.guns.some((g) => !g.down)) { do this.turn = (this.turn + 1) % this.guns.length; while (this.guns[this.turn].down); Object.assign(S, { on: true, k: 0, dur: 6, frozen: false, thrown: false, next: F.t + (F.easy ? 19 : this.guns.filter((g) => !g.down).length > 1 ? 10.5 : 15) }); this.ev.push({ k: 'gunfire', g: this.turn }); }
    if (this.s.round >= 2 && quiet && !S.on && !B.on && F.t > B.next && !(this.s.storm && F.t > 40)) { Object.assign(B, { on: true, k: 0, dur: 9.6, frozen: false, thrown: false }); this.bombHp = 3; /* the crews hurry when it is seen: rifles, then the machine gun, are loaded in time to answer it */ this.cd[0] = Math.min(this.cd[0], .6); this.cd[1] = Math.min(this.cd[1], 2.4); this.ev.push({ k: 'air' }); }
    for (const what of ['shell', 'bomb'] as const) { const o = this[what]; if (!o.on) continue;
      if (o.thrown) { o.ft += real; if (this.last && what === 'shell') { if (o.ft >= .85) { o.on = false; this.ev.push({ k: 'gate' }); this.drop(0, 54, 60, 'shell'); F.end(true, false); this.ev.push(...F.events.splice(0)); return; } } else if (o.ft >= .55) { o.on = false; if (what === 'bomb') o.next = F.t + 14; const gun = what === 'shell' ? this.guns.findIndex((g) => !g.down && Math.abs(g.x - o.x) < 7) : -1; if (gun >= 0) this.guns[gun].down = true; let n = this.drop(o.x, 12, what === 'bomb' ? 16 : 14, what); { const r = this.rushAt(o.x, 14); if (r) n += this.cut(r, 99, 1, what); } this.ev.push({ k: 'back', what, x: o.x, n, gun }); } }
      else if (o.frozen) { o.ht += real; if (o.ht > 3.5) o.frozen = false; }
      else if ((o.k += dt / o.dur) >= 1) { o.on = false; if (what === 'bomb') o.next = F.t + 14; const n = Math.min(this.men, this.last ? 24 : F.easy ? (what === 'shell' ? 14 : 10) : what === 'shell' ? 22 : 18); if (this.solo) this.wound(2, 'shell'); else this.men -= n; this.ev.push({ k: 'burst', what, n }); } }
    if (F.t > this.town && !this.hanging) { this.town = F.t + [10, 14, 10, 7][this.s.guns]; const x = this.thickest().x, n = this.drop(x, 16, 4, 'town'); this.ev.push({ k: 'town', x, n, first: !this.told }); this.told = true; }
  }
  stars() { const l = this.men / this.total; return this.over === 'won' ? (l > .75 ? 3 : l > .45 ? 2 : 1) : 0; }
}
