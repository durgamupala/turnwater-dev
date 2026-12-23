/* Rules of the gun fight test (guns.ts draws it, lab/gunfights/bots.ts plays it). No three.js here, so node can run it.
   One rule for the thumb: touch the enemy and the man you are fights him with the weapon he stands at.
   Touch another weapon and you go to it (alone) or become the man holding it (team). Touch the watch and time stops. */
export type Kind = 'rifle' | 'mg' | 'gun';
export type FoeKind = 'sentry' | 'rifle' | 'rush' | 'sharp' | 'bomber' | 'cart' | 'pusher' | /** drags a neighbour away up the street */ 'taker' | /** crosses the far street: shoot the driver */ 'wagon' | /** the same behind iron: a shell, ahead of it */ 'iron' | /** runs for Pia, not for you */ 'snatch' | /** the last one: hands up, he is not to be shot */ 'rook';
/** what the street asks of you: hold it, get the neighbours back, break their cannon with its own shells, stop the wagons, fight in the dark */
export type Job = 'hold' | 'save' | 'gun' | 'wagons' | 'night' | /** the story: Pia runs home with the radio */ 'door';
/** made overnight by your people: a water jacket for the machine gun, iron on the wall, bread between attacks, a bell that winds the watch */
export type Made = 'cool' | 'shield' | 'bread' | 'bell';
/** a neighbour: dragged off, running home, safe or gone */
export interface Folk { x: number; z: number; state: 'held' | 'free' | 'safe' | 'lost'; foe: number; seed: number }
/** Pia, from cover to cover toward you */
export interface Pia { x: number; z: number; at: number; state: 'hide' | 'run' | 'held' | 'safe' | 'lost'; foe: number }
/** where a story fight picks up: the part you had reached, and which of the two men (1 or 2) you have already lost */
export interface From { leg: number; lost: number }
/** grow: street 1 alone, then one more man joins for every street you win, up to four */
export type Mode = 'solo' | 'team' | 'grow' | /** grow, with a different job in each street and a town that keeps what you win */ 'home';
/** won between streets: rounds in the clip, a second shell, a longer stop, one more heart */
export type Perk = 'clip' | 'shell' | 'stop' | 'heart';
export interface Station { /** the marksman's rifle with the glass: never misses a man he can see */ scope?: boolean; kind: Kind; x: number; z: number; ammo: number; load: number; heat: number; hot: boolean }
export interface Man { x: number; z: number; at: number; to: number; hp: number; max: number; up: number; down: boolean; raise: number; cool: number; hurtT: number; firedT: number; helping: number; /** gone for good: nobody can raise him */ dead?: boolean }
export interface Foe { id: number; kind: FoeKind; x: number; z: number; tx: number; tz: number; state: 'run' | 'hide' | 'aim' | 'dead'; t: number; hp: number; dead: number; aimAt: number; aimFor: number; cover: boolean; cycles: number; cart: number; how: 'shot' | 'blast'; seed: number; firedT: number; /** blinded by the star for so long */ daze?: number; /** fell to a shot fired in stopped time */ still?: boolean; /** she is in: they turn and run */ flee?: boolean }
export interface Aim { x: number; z: number; id: number }
/** a shot of ours on its way, or hanging while time is stopped */
export interface Shot { kind: Kind; from: { x: number; z: number }; aim: Aim; t: number; dur: number; hung: boolean; /** fired while time stood still */ still: boolean; hit: boolean; done: boolean; k: number }
export interface Bullet { x0: number; y0: number; z0: number; to: number; tx: number; tz: number; t: number; dur: number; foe: number; /** you turned it round while time stood still */ back?: boolean; /** a shell from their cannon */ big?: boolean; /** one of the two shots of which you can turn only one */ fate?: boolean; /** the one meant for Pia, already in your hand */ hers?: boolean }
export interface Bomb { x0: number; z0: number; x: number; z: number; t: number; fly: number; fuse: number }
export type Ev = { k: 'shot'; w: Kind; x: number; z: number } | { k: 'foeshot'; x: number; z: number; sharp: boolean } | { k: 'kill'; f: Foe } | { k: 'chip'; x: number; z: number } | { k: 'plate'; x: number; z: number } | { k: 'blast'; x: number; z: number; ours: boolean; n: number } | { k: 'hurt'; m: number } | { k: 'near'; m: number } | { k: 'down'; m: number } | { k: 'raised'; m: number } | { k: 'stop' } | { k: 'turn'; b: Bullet } | { k: 'go'; n: number } | { k: 'wave'; i: number; kind: Wave } | { k: 'empty' } | { k: 'over'; won: boolean } | { k: 'spare'; x: number; z: number } | { k: 'saved' | 'lost'; f: Folk } | { k: 'cannon'; hp: number } | { k: 'cannonfire'; x: number; z: number } | { k: 'caught' | 'gone'; f: Foe } | { k: 'light'; x: number; z: number } | { k: 'say'; id: string } | { k: 'choice' } | { k: 'fallen'; m: number };
export type Wave = 'grab' | 'raid' | 'sentry' | 'pair' | 'rush' | 'sharps' | 'cart' | 'bombers' | 'volley' | 'finale';

export const FAR = 38, COVERS: [number, number][] = [[-3.4, 23], [2.6, 24.5], [-0.5, 19], [4.5, 20], [-4.6, 16.5], [1.8, 14.5], [-2.6, 12]], /** where Pia hides on her way home, and your wall */ ROUTE: [number, number][] = [[2.6, 23.5], [-0.5, 18], [1.8, 13.5], [-2.6, 11], [0, -0.6]], WINDOWS: [number, number][] = [[-5.2, 26], [5.2, 23]];
export const TUNE = { foeHit: 0.5, gunHit: 0.24, aim: 1.9, watch: 19, stop: 4, press: 1.08, mate: 0.3, rush: 11, team: 1.6, heal: 1, easy: 0.9, grace: 2.2, wait: 24 };
const seeded = (s: number) => () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

export class GunSim {
  t = 0; R: () => number; stations: Station[]; men: Man[] = []; me = 0; foes: Foe[] = []; shots: Shot[] = []; bullets: Bullet[] = []; bombs: Bomb[] = []; ev: Ev[] = [];
  watch = 0.55; stopped = 0; waves: Wave[]; wave = -1; waveT = 0; over: '' | 'won' | 'lost' = ''; kills = 0; near = 0; used: Record<string, number> = {}; aim: Aim | null = null; private held = false; private aimT = 0; private want = false; /** a tap already made is a shot already promised, however fast the next tap comes */ private due = false; private ids = 1; best = 0; private burst = 0; private still = false; broke = 0;
  /** men stopped one after another, and when the last one fell */ chain = 0; chainT = -9; bestChain = 0; turned = 0; /** cannon shells sent back */ turnedBig = 0; stopLen: number;
  private clip(s: Station) { return s.kind === 'rifle' ? 5 + 2 * this.has('clip') : s.kind === 'gun' ? 1 + this.has('shell') : 1; } private has(p: Perk) { return this.perks.filter((x) => x === p).length; }
  // the job of this street
  folk: Folk[] = []; saved = 0; taken = 0; /** their cannon at the far end */ cannon: { x: number; z: number; hp: number; max: number; t: number } | null = null; caught = 0; gone = 0; private wagonT = 5; private wagonN = 0; /** seconds of light left from a star shell */ lit = 0;
  /** how many you need, and how many you may lose */ need = 0; spare = 0;
  /** how many men stand with you today, you among them */ squad = 1;
  constructor(public mode: Mode, public round = 1, seed = 1, public perks: Perk[] = [], public job: Job = 'hold', public level = 1, public made: Made[] = [], /** lost here so many times running: they send fewer men */ public mercy = 0, from: From = { leg: 0, lost: 0 }, squad = 0) {
    this.squad = mode === 'solo' ? 1 : mode === 'team' ? 4 : squad || Math.min(4, round); this.stopLen = TUNE.stop + (this.squad - 1) * 0.5 + 1.2 * this.has('stop');
    this.R = seeded(seed * 7919 + round * 31); const S = (kind: Kind, x: number, z: number): Station => ({ kind, x, z, ammo: kind === 'rifle' ? 5 : 1, load: 0, heat: 0, hot: false });
    this.stations = this.squad < 4 ? [S('rifle', 0, 0), S('mg', -2.95, 0.6), S('gun', 2.95, 0.2)] : [S('rifle', -0.95, 0), S('mg', -2.95, 0.6), S('gun', 3.0, 0.2), { ...S('rifle', 0.95, 0), scope: true }]; for (const s of this.stations) s.ammo = this.clip(s);
    const M = (at: number, hp0: number, hp = hp0 + this.has('heart')): Man => ({ x: this.stations[at].x, z: this.stations[at].z - 0.9, at, to: -1, hp, max: hp, up: 0, down: false, raise: 0, cool: 1 + this.R(), hurtT: -9, firedT: -9, helping: -1 });
    this.men = Array.from({ length: this.squad }, (_, i) => M(i, i ? 3 : [5, 4, 4, 3][this.squad - 1])); if ((mode === 'grow' || mode === 'home') && round === 1) this.watch = 1; this.waves = round === 1 ? ['sentry', 'pair', 'rush', 'cart', 'volley', 'finale'] : this.deal(); this.set(); if (job === 'door') { this.leg = from.leg; this.fallen = from.lost; if (from.lost) { this.fall(from.lost); this.ev.length = 0; } const p = ROUTE[from.leg]; this.pia = { x: p[0], z: p[1], at: from.leg, state: 'hide', foe: 0 }; }
  }
  private deal(): Wave[] { const bag: Wave[] = ['rush', 'sharps', 'cart', 'bombers', 'volley'], o: Wave[] = ['pair']; while (o.length < 5) { const i = Math.floor(this.R() * bag.length); o.push(bag.splice(i, 1)[0]); } o.push('finale'); return o; }
  // the story
  pia: Pia | null = null; /** how far she has come: 0 to 3 are her hiding places, 4 is the last run */ leg = 0; /** which of your two men is gone (1 or 2) */ fallen = 0; /** the two shots hang and wait for you */ choice = false; /** her shot is still in your hand: the next touch throws it */ throwing = false; /** the man who shot him */ killer = 0; stopLenNow = 12; private legT = -1; private sent = false; private snatchT: number[] = []; private endT = 0; private side = 0;
  private fall(i: number) { const m = this.men[i]; if (!m) return; m.hp = 0; m.down = m.dead = true; m.to = m.helping = -1; m.z -= 1.1; this.fallen = i; this.ev.push({ k: 'fallen', m: i }); }
  private say(id: string) { this.ev.push({ k: 'say', id }); }
  /** Pia waits behind her cover until the street in front of her is quiet, then runs to the next. Men come out of the alleys for her: they are yours to stop */
  private tale(dt: number) {
    const p = this.pia!, big = 1.15 * (1 - 0.13 * Math.min(3, this.mercy)), N = (n: number) => Math.max(1, Math.round(n * big)), R = this.R; this.legT += dt; this.waveT += dt; this.wave = this.leg;
    if (p.state === 'safe') { const a = this.endT; this.endT += dt; if (a < 3.2 && this.endT >= 3.2) this.say('where'); if (this.endT > 6 && !this.foes.some((f) => f.kind === 'rook')) { const f = this.add('rook', 0.6, 19); f.tz = 9; this.say('rook'); } if (this.endT > 11.5) this.end(true); return; }
    if (this.legT > 0 && !this.sent) { this.sent = true; this.waveT = 0; this.legT = 0; this.say('leg' + this.leg); if (this.leg) for (const m of this.men) if (!m.down && m.hp < m.max && (this.made.includes('bread') || R() < 0.55)) m.hp++;
      if (this.leg === 0) { for (let i = 0; i < N(2); i++) this.seat(this.add('rifle', (R() - 0.5) * 8)); this.snatchT = [4.5]; }
      else if (this.leg === 1) { for (let i = 0; i < N(14); i++) { const f = this.add('rush', -4.5 + R() * 3, 31 + i * 0.8); f.tx = -4.5 + R() * 2.5; } for (let i = 0; i < N(2); i++) this.seat(this.add('rifle', 4)); this.snatchT = [7]; }
      else if (this.leg === 2) { this.cart(-3.4, N(4)); for (const f of this.foes) if (f.kind === 'cart' || f.kind === 'pusher') if (f.state !== 'dead') f.z -= 8; for (let i = 0; i < N(2); i++) this.seat(this.add('rifle', 4)); this.snatchT = [6, 6.4]; }
      else if (this.leg === 3) { for (let i = 0; i < N(4); i++) this.seat(this.add('rifle', (i - 1.5) * 2, 30)); for (let i = 0; i < N(10); i++) this.add('rush', 1 + R() * 3.5, 30 + i * 1).tx = 1 + R() * 3; this.snatchT = [6]; }
      else { for (let i = 0; i < N(17); i++) this.add('rush', (R() - 0.5) * 7, 25 + i * 1.05).tx = (R() - 0.5) * 5; this.snatchT = [1.2, 3.6]; } }
    if (this.sent && this.snatchT.length && this.legT > this.snatchT[0]) { this.snatchT.shift(); const s = this.side = this.side ? -this.side : R() < 0.5 ? -1 : 1, f = this.add('snatch', s * 6.6, Math.min(27, p.z + 5 + R() * 3)); f.firedT = this.t; this.say(s < 0 ? 'snatchL' : 'snatchR'); }
    if (p.state === 'hide' && this.sent && !this.snatchT.length && !this.foes.some((f) => f.kind === 'snatch' && f.state !== 'dead') && (this.left <= 2 || this.legT > 20)) { if (this.leg === 3) { this.leg = 4; this.legT = 0; this.sent = false; } this.go2(p); }
    if (p.state === 'run') { const [tx, tz] = ROUTE[p.at], dx = tx - p.x, dz = tz - p.z, d = Math.hypot(dx, dz), v = (this.leg === 4 ? 1.75 : 3.6) * dt; if (d > v) { p.x += dx / d * v; p.z += dz / d * v; } else { p.x = tx; p.z = tz; if (p.at === 4) { p.state = 'safe'; this.say('home'); this.bullets = []; this.bombs = []; this.want = this.held = this.due = false; for (const f of this.foes) if (f.state !== 'dead') { if (f.kind === 'sharp') { f.state = 'dead'; f.dead = 99; } else f.flee = true; } return; } p.state = 'hide'; if (p.at > this.leg) { this.leg = p.at; this.legT = -0.8; this.sent = false; if (this.leg === 3 && !this.fallen && this.squad > 2) this.decide(); } } }
    else if (p.state === 'held') { const f = this.foe(p.foe); if (f) { p.x = f.x + 0.5; p.z = f.z - 0.55; } else p.state = 'run'; }
  }
  /** seconds of quiet left after the choice */ get calm() { return this.leg === 3 ? -0.8 - this.legT : 0; }
  get route() { return ROUTE[this.pia?.at ?? 0]; }
  private go2(p: Pia) { p.at = Math.min(4, p.at + 1); p.state = 'run'; this.say('run'); }
  /** she holds the moment for you, long enough for one of them */
  private decide() {
    this.bullets = []; this.want = this.held = this.due = false; this.aim = null; const y = this.men[0]; this.me = 0; if (y.down) { y.down = false; y.hp = 2; } y.helping = -1; for (const i of [1, 2]) { const m = this.men[i]; if (m.down) { m.down = false; m.hp = 1; } m.helping = -1; if (m.to >= 0) { m.at = i; m.to = -1; } m.x = this.stations[m.at].x; m.z = this.stations[m.at].z - 0.9; }
    for (const i of [1, 2]) { const w = WINDOWS[this.men[i].x < 0 ? 0 : 1], f = this.add('sharp', w[0], w[1]); f.state = 'hide'; f.t = 9; f.firedT = this.t; this.bullets.push({ x0: f.x, y0: 5, z0: f.z, to: i, tx: this.men[i].x, tz: this.men[i].z, t: 0.74, dur: 1, foe: f.id, fate: true }); }
    { const p = this.pia!; this.bullets.push({ x0: 0.8, y0: 2, z0: 34, to: 0, tx: p.x, tz: p.z, t: 0.82, dur: 1, foe: 0, hers: true }); }
    this.choice = true; this.stopped = this.stopLenNow; this.say('choice'); this.ev.push({ k: 'choice' });
  }
  private decided() { this.choice = false; const up = this.bullets.filter((b) => b.fate), on = up.filter((b) => !b.back), hit = on.length > 1 ? on[Math.floor(this.R() * 2)] : on[0]; const hitTo = hit?.to ?? 0; for (const b of this.bullets) if (b.hers || on.includes(b)) b.to = -1; this.throwing = true; if (hit) { this.killer = hit.foe; this.fall(hitTo); } this.watch = 0.5; this.legT = -3.4; this.say('fallen'); }
  private set() {
    if (this.job === 'door') { this.waves = ['pair', 'rush', 'cart', 'volley', 'finale']; this.watch = 1; return; }
    if (this.job === 'save') { this.waves = ['grab', 'pair', 'grab', 'rush', 'grab', 'grab']; this.need = 6; this.spare = 2; }
    else if (this.job === 'gun') { this.waves = ['pair', 'rush', 'volley', 'rush']; const hp = Math.max(2, 3 + Math.min(2, this.level - 1) - Math.min(1, this.mercy)); this.cannon = { x: 0, z: 31, hp, max: hp, t: 5 }; this.need = this.cannon.hp; this.watch = 1; }
    else if (this.job === 'wagons') { this.waves = ['pair', 'rush', 'pair', 'volley']; this.need = 4; this.spare = 3; }
    else if (this.job === 'night') this.waves = this.level === 1 ? ['pair', 'raid', 'volley', 'raid'] : ['pair', 'raid', 'bombers', 'raid', 'volley', 'raid'];
  }
  /** these streets go on until the job is done, whatever has been sent */ private get endless() { return this.job === 'gun' || this.job === 'wagons'; }
  /** can you see him? By day always; at night by a star shell, a muzzle flash, or when he is close */ seen(f: Foe) { return this.job !== 'night' || this.lit > 0 || f.state === 'aim' || this.t - f.firedT < 0.8 || f.kind === 'bomber' || f.z < 10; }
  /** a neighbour stands too near for this weapon: your men will not fire it */ private risk(k: Kind, a: Aim) { if (k !== 'rifle' && this.pia && this.pia.state !== 'safe' && Math.hypot(this.pia.x - a.x, this.pia.z - a.z) < (k === 'gun' ? 4 : 1.7)) return true; return k !== 'rifle' && this.folk.some((p) => (p.state === 'held' || p.state === 'free') && Math.hypot(p.x - a.x, p.z - a.z) < (k === 'gun' ? 4.3 : 1.9)); }
  get you() { return this.men[this.me]; } get station() { return this.stations[this.you.at]; }
  get left() { return this.foes.filter((f) => f.state !== 'dead' && f.kind !== 'cart' && f.kind !== 'wagon' && f.kind !== 'iron' && f.kind !== 'rook').length; }
  foe(id: number) { return this.foes.find((f) => f.id === id && f.state !== 'dead'); }

  // ---------- the thumb ----------
  press(a: Aim) { if (this.over || this.choice || this.pia?.state === 'safe') return; if (this.throwing && this.stopped <= 0) { this.throwing = false; this.still = true; this.blast(a.x, a.z, 5, true); this.still = false; this.use('throw'); return; } if (this.you.down || this.you.to >= 0) return; this.aim = a; this.held = true; if (!this.want) this.aimT = 0; this.want = true; }
  move(a: Aim) { if (this.held) { if (a.id !== this.aim?.id && this.station.kind === 'rifle') this.aimT = Math.min(this.aimT, 0.15); this.aim = a; } }
  release() { if (this.held) this.due = true; this.held = false; }
  /** go to a weapon: alone you run there, in a team you are now the man who holds it (or you send help if he is down) */
  go(s: number) {
    if (this.over || this.choice) return; this.want = this.held = this.due = false; this.aim = null;
    const i = this.men.findIndex((m) => m.at === s && m.to < 0 && !m.dead); /* nobody stands there: you run to it */ if (i < 0 || (i === this.me && this.squad === 1)) { const m = this.you; if (m.at === s && m.to < 0) return; m.to = s; this.use('move'); return; } if (this.men[i].down) { this.help(i); return; } if (i !== this.me) { this.me = i; this.use('swap'); }
  }
  private help(i: number) { if (this.men[i].dead || this.men.some((m) => m.helping === i)) return; let b = -1, bd = 1e9; this.men.forEach((m, j) => { if (m.down || m.helping >= 0) return; const d = Math.abs(m.x - this.men[i].x) + (j === this.me ? 0.5 : 0); if (d < bd) { bd = d; b = j; } }); if (b >= 0) { this.men[b].helping = i; this.use('help'); } }
  stopTime() { if (this.watch < 1 || this.stopped > 0 || this.over || this.pia?.state === 'safe' && !this.left) return false; this.watch = 0; this.stopped = this.stopLen; this.use('watch'); /* whoever had you in his sights has just fired: the bullets hang in front of you */ for (const f of this.foes) if (f.state === 'aim' && f.kind !== 'sentry' && f.kind !== 'bomber') this.fire(f); const live = this.bullets.filter((b) => b.to >= 0); live.forEach((b, i) => { b.t = b.dur * (0.66 + 0.1 * (i % 3)); this.near++; }); this.ev.push({ k: 'stop' }); return true; }
  /** a finger across a hanging bullet: it goes back to the man who fired it */
  turn(b: Bullet) { if (this.stopped <= 0 || b.back || b.to < 0 || this.choice && (!b.fate || this.bullets.some((o) => o.back))) return; b.back = true; if (this.choice) this.stopped = Math.min(this.stopped, 1.3); this.turned++; if (b.big) this.turnedBig++; this.ev.push({ k: 'turn', b }); }
  private use(k: string) { this.used[k] = (this.used[k] ?? 0) + 1; }

  // ---------- one step ----------
  step(dt: number) {
    if (this.over) { this.t += dt; for (const f of this.foes) if (f.state === 'dead') f.dead += dt; this.fly(dt); return; }
    const world = this.stopped > 0 ? 0 : dt; this.t += dt; if (this.stopped > 0) { this.stopped -= dt; if (this.stopped <= 0) { this.stopped = 0; if (this.choice) this.decided(); const h = this.shots.filter((s) => s.hung); h.forEach((s, i) => { s.hung = false; s.t = -i * Math.min(0.05, 0.9 / h.length); }); for (const b of this.bullets) if (b.back) { b.t = 0; b.dur = 0.35 + this.R() * 0.25; } this.ev.push({ k: 'go', n: h.length + this.bullets.filter((b) => b.back).length }); } }
    this.watch = Math.min(1, this.watch + world / (TUNE.watch * (this.job === 'gun' ? 0.38 : 1) * (this.made.includes('bell') ? 0.75 : 1))); this.lit = Math.max(0, this.lit - world);
    for (const s of this.stations) { if (s.load > 0) { s.load -= dt * (this.stopped > 0 && s.kind === 'gun' ? 1.8 : 1); if (s.load <= 0) { s.load = 0; s.ammo = this.clip(s); } } s.heat = Math.max(0, s.heat - dt * 0.3); if (s.hot && s.heat < 0.25) s.hot = false; }
    this.men.forEach((m, i) => this.man(m, i, dt, world)); this.fly(dt); if (world) { for (const f of this.foes) this.think(f, dt); this.incoming(dt); this.spawn(dt); this.work(dt); }
    if (this.men.every((m) => m.down) || this.broke >= (this.squad === 1 ? 99 : this.job === 'door' ? 12 : 10)) this.end(false);
  }
  private end(won: boolean) { if (!this.over) { this.over = won ? 'won' : 'lost'; this.ev.push({ k: 'over', won }); } }

  private man(m: Man, i: number, dt: number, world: number) {
    const mine = i === this.me; m.cool = Math.max(0, m.cool - dt);
    if (m.down) return;
    if (m.helping >= 0) { const o = this.men[m.helping]; if (!o.down) { m.helping = -1; m.to = m.at; } else { const d = Math.sign(o.x - m.x) * Math.max(0, Math.abs(o.x - m.x) - 0.7); if (Math.abs(d) > 0.05) { m.x += Math.sign(d) * Math.min(Math.abs(d), dt * 4.2); m.up = 0.5; } else { o.raise += dt; m.up = 0; if (o.raise >= (this.mode === 'home' ? 1.1 : 1.8)) { o.down = false; o.hp = 2; o.raise = 0; m.helping = -1; m.to = m.at; this.ev.push({ k: 'raised', m: this.men.indexOf(o) }); } } return; } }
    if (m.to >= 0) { const s = this.stations[m.to], tx = s.x, tz = s.z - 0.9, d = Math.hypot(tx - m.x, tz - m.z); m.up = 0.5; if (d < dt * 4.2) { m.x = tx; m.z = tz; m.at = m.to; m.to = -1; m.up = 0; } else { m.x += (tx - m.x) / d * dt * 4.2; m.z += (tz - m.z) / d * dt * 4.2; } return; }
    const s = this.stations[m.at];
    if (!mine) { this.mate(m, s, world); return; }
    if (!this.want || !this.aim) { m.up = Math.max(0, m.up - dt * 5); if (s.kind === 'rifle' && s.load <= 0 && s.ammo <= 2 && m.cool <= 0) s.load = 1.9; return; }
    if (s.kind !== 'mg' && s.load > 0) { m.up = Math.max(0, m.up - dt * 5); if (!this.held) this.want = this.due = false; return; }
    m.up = Math.min(1, m.up + dt * 6); if (m.up < 1) return; const a = this.aim, f = this.foe(a.id); if (f) { a.x = f.x; a.z = f.z; } if (this.risk(s.kind, a) && (s.kind === 'mg' || this.due)) { this.ev.push({ k: 'spare', x: a.x, z: a.z }); this.want = this.held = this.due = false; return; }
    if (s.kind === 'mg') { if (s.hot) { if (!this.held) this.want = false; return; } this.burst = this.held ? 0.5 : this.burst - dt; if (m.cool <= 0) { m.cool = 0.115; m.firedT = this.t; s.heat += this.made.includes('cool') ? 0.024 : 0.042; if (s.heat >= 1) { s.hot = true; this.ev.push({ k: 'empty' }); } this.shoot(m, s, { ...a, x: a.x + (this.R() - 0.5) * 1.5, z: a.z + (this.R() - 0.5) * 2 }, 1); this.use('mg'); } if (!this.held && this.burst <= 0) this.want = false; return; }
    this.aimT += dt; const ready = m.cool <= 0 && this.aimT >= (s.kind === 'rifle' ? 0.28 : 0.35);
    if (ready && this.due) { m.cool = s.kind === 'rifle' ? 0.75 : 0.6; m.firedT = this.t; const steady = Math.min(1, this.aimT / 0.75); this.shoot(m, s, a, steady); this.use(s.kind); s.ammo--; if (s.ammo <= 0) s.load = s.kind === 'rifle' ? 1.9 : 3.6; this.due = false; this.want = this.held; this.aimT = 0; }
  }
  /** 0 to 1 while you hold: how steady the shot is */ get steady() { return this.want && this.station.kind !== 'mg' ? Math.min(1, this.aimT / 0.75) : 0; }
  get firing() { return this.want; }

  private mate(m: Man, s: Station, dt: number) {
    if (!dt) return; const live = this.foes.filter((f) => f.state !== 'dead'); m.up = Math.max(0, m.up - dt * 3); if (m.cool > 0 || s.load > 0 && s.kind !== 'mg' || s.hot) return;
    let t: Foe | undefined; if (s.kind === 'gun') t = live.find((f) => f.kind === 'cart' && f.z < 27); else if (s.kind === 'mg') t = live.filter((f) => f.kind === 'rush' && f.z < 24).sort((a, b) => a.z - b.z)[0]; else t = live.filter((f) => f.kind !== 'cart' && f.kind !== 'pusher' && f.kind !== 'sentry' && f.kind !== 'wagon' && f.kind !== 'iron' && f.kind !== 'rook' && f.kind !== 'taker' && f.kind !== 'snatch' && f.state !== 'hide' && this.seen(f)).sort((a, b) => a.z - b.z)[0];
    if (!t || this.risk(s.kind, { id: 0, x: t.x, z: t.z })) { m.cool = 0.4; return; } m.up = 1; m.firedT = this.t; if (s.kind === 'mg') { /* they help; the street is still yours to win */ m.cool = this.mode === 'home' ? 0.55 : 0.34; s.heat += 0.03; this.shoot(m, s, { id: t.id, x: t.x + (this.R() - 0.5) * 2.5, z: t.z + (this.R() - 0.5) * 3 }, 0.5); } else if (s.kind === 'gun') { m.cool = 2; s.load = 6.5; this.shoot(m, s, { id: t.id, x: t.x, z: t.z }, 1); } else { m.cool = 3.4 + this.R() * 2.4; this.shoot(m, s, { id: t.id, x: t.x, z: t.z }, 0); }
  }
  private shoot(m: Man, s: Station, a: Aim, steady: number) {
    const from = { x: s.kind === 'rifle' ? m.x : s.x, z: m.z + 1 }, f = this.foe(a.id), mine = m === this.you; let hit = false; /* they fight as you fight: stand idle and they lose heart */ const k = mine ? 1 : this.t - this.you.firedT < 9 ? TUNE.mate * (this.mode === 'home' ? 0.75 : 1) : TUNE.mate * 0.3;
    if (f?.kind === 'sentry' && mine) hit = true; else if (s.kind === 'rifle') hit = !!f && this.R() < (0.62 + 0.38 * steady) * k * (f.state === 'hide' ? 0.08 : s.scope && mine ? 9 : 1) * (f.kind === 'cart' || f.kind === 'pusher' || f.kind === 'iron' ? 0 : 1) * (this.seen(f) ? 1 : 0.35); else if (s.kind === 'mg') hit = this.R() < 0.75 * (mine ? 1 : 0.7) * (this.job === 'night' && this.lit <= 0 ? 0.45 : 1); else hit = true;
    const d = Math.hypot(a.x - from.x, a.z - from.z); this.shots.push({ kind: s.kind, from, aim: { ...a }, t: 0, dur: s.kind === 'gun' ? 0.25 + d / 60 : d / 130, hung: this.stopped > 0, still: this.stopped > 0, hit, done: false, k: 0.16 + 0.2 * this.R() }); this.ev.push({ k: 'shot', w: s.kind, x: from.x, z: from.z });
  }
  private fly(dt: number) { for (const s of this.shots) { if (s.hung || s.done) continue; s.t += dt; if (s.t >= s.dur) { s.done = true; this.land(s); } } if (this.shots.length > 40) this.shots = this.shots.filter((s) => !s.done); }
  private land(s: Shot) {
    this.still = false; const a = s.aim; if (s.kind === 'gun') { if (this.job === 'night') { /* at night the gun throws a star */ this.lit = 10; this.ev.push({ k: 'light', x: a.x, z: a.z }); for (const f of this.foes) if (f.state === 'run' || f.kind === 'rush') f.daze = 1.6; return; } const f = this.foe(a.id); if (f && f.kind !== 'iron' && f.kind !== 'wagon') { a.x = f.x; a.z = f.z; } this.still = s.still; this.blast(a.x, a.z, 3.4, true); return; }
    let f = this.foe(a.id); if (s.kind === 'mg') { // whoever stands in the stream, not only the one you touched
      const near = this.foes.filter((q) => q.state !== 'dead' && q.kind !== 'taker' && q.kind !== 'wagon' && q.kind !== 'iron' && q.kind !== 'rook' && Math.hypot(q.x - a.x, (q.z - a.z) * 0.6) < 1.15).sort((p, q) => Math.hypot(p.x - a.x, p.z - a.z) - Math.hypot(q.x - a.x, q.z - a.z)); f = near[0]; if (f && (f.kind === 'sharp' || f.state === 'hide')) { if (this.R() < 0.85) { this.ev.push({ k: 'chip', x: a.x, z: a.z }); return; } } }
    const cart = this.foes.find((c) => c.kind === 'cart' && c.state !== 'dead' && Math.abs(c.x - a.x) < 1.6 && a.z > c.z - 0.7 && a.z < c.z + 4); if (cart || f?.kind === 'cart' || f?.kind === 'pusher' || f?.kind === 'iron') { this.ev.push({ k: 'plate', x: cart?.x ?? a.x, z: (cart?.z ?? a.z) - 0.5 }); return; }
    if (f && s.hit) { this.still = s.still; this.kill(f, 'shot'); } else this.ev.push({ k: 'chip', x: a.x + (f ? (this.R() - 0.5) * 1.2 : 0), z: a.z });
  }
  private kill(f: Foe, how: Foe['how']) { if (f.state === 'dead') return; if (f.kind === 'cart') { f.hp--; if (f.hp > 0) { this.ev.push({ k: 'plate', x: f.x, z: f.z }); return; } } f.state = 'dead'; f.dead = 0; f.how = how; f.still = this.still; if (f.kind === 'wagon' || f.kind === 'iron') { this.caught++; this.ev.push({ k: 'caught', f }); if (this.caught >= this.need) this.end(true); return; } if (this.pia && this.pia.state === 'held' && this.pia.foe === f.id) { this.pia.state = 'run'; this.say('freed'); } if (f.kind === 'taker') { const p = this.folk.find((o) => o.foe === f.id && o.state === 'held'); if (p) p.state = 'free'; } if (f.kind !== 'cart') { this.kills++; this.chain = this.t - this.chainT < 2.2 ? this.chain + 1 : 1; this.chainT = this.t; this.bestChain = Math.max(this.bestChain, this.chain); } this.watch = Math.min(1, this.watch + (this.stopped > 0 ? 0 : 0.035)); this.ev.push({ k: 'kill', f }); if (f.kind === 'cart') for (const p of this.foes) if (p.cart === f.id && p.state !== 'dead') { p.kind = 'rush'; p.cart = 0; } }
  private blast(x: number, z: number, r: number, ours: boolean) { let n = 0; if (ours) { for (const f of this.foes) if (f.state !== 'dead' && f.kind !== 'rook' && Math.hypot(f.x - x, f.z - z) < (f.kind === 'iron' || f.kind === 'wagon' ? 2.8 : r)) { this.kill(f, 'blast'); if ((f.state as string) === 'dead' && f.kind !== 'cart') n++; } this.best = Math.max(this.best, n); if (this.cannon && this.cannon.hp > 0 && !this.still && Math.hypot(this.cannon.x - x, this.cannon.z - z) < r) this.ev.push({ k: 'plate', x: this.cannon.x, z: this.cannon.z - 1 }); } this.ev.push({ k: 'blast', x, z, ours, n }); }

  // ---------- them ----------
  private add(kind: FoeKind, x: number, z = FAR + this.R() * 4) { const f: Foe = { id: this.ids++, kind, x, z, tx: x, tz: z, state: 'run', t: 0, hp: 1, dead: 0, aimAt: 0, aimFor: 1, cover: false, cycles: 0, cart: 0, how: 'shot', seed: this.R(), firedT: -9 }; this.foes.push(f); return f; }
  private seat(f: Foe, maxZ = 99) { const used = new Set(this.foes.filter((o) => o !== f && o.state !== 'dead').map((o) => o.tx + ',' + o.tz)), c = COVERS.filter((p) => !(this.pia && ROUTE.some((q, i) => i >= this.leg && i <= this.leg + 1 && Math.hypot(q[0] - p[0], q[1] - p[1]) < 1.6)) && p[1] < maxZ && !used.has(p[0] + ',' + (p[1] + 0.9))); if (!c.length) return false; const p = c[Math.floor(this.R() * Math.min(3, c.length))]; f.tx = p[0]; f.tz = p[1] + 0.9; f.cover = true; return true; }
  private spawn(dt: number) {
    if (this.pia) { this.tale(dt); return; }
    this.waveT += dt; const alive = this.left, last = this.wave >= this.waves.length - 1; if (last && !this.endless) { if (!alive && !this.bombs.length && this.waveT > 3 && !this.folk.some((p) => p.state === 'free')) this.end(true); return; } if (last) this.waves.push((['rush', 'pair', 'volley', 'sharps', 'bombers'] as Wave[])[Math.floor(this.R() * 5)]);
    const w = this.waves[this.wave], patience = w === 'sentry' ? 14 : TUNE.wait; if (this.wave >= 0 && !(alive === 0 && this.waveT > 1.6) && this.waveT < (this.endless ? 15 : patience)) return; if (this.wave < 0 && this.t < 1.2) return;
    this.wave++; this.waveT = 0; /* a breath between waves: whoever is still up binds a wound */ if (this.wave > 1 && TUNE.heal) for (const m of this.men) if (!m.down && m.hp < m.max && (this.squad === 1 || this.made.includes('bread') || this.R() < 0.4)) m.hp += 1; const k = this.waves[this.wave], big = (1 + (TUNE.team - 1) * (this.squad - 1) / 3) * TUNE.press * (this.round === 1 ? TUNE.easy : 1) * (this.mode === 'home' && this.round > 1 && this.round < 4 ? 0.85 : 1) * (1 - 0.14 * Math.min(3, this.mercy)) * Math.min(1.35, 1.08 + (this.round - 1) * 0.06), N = (n: number) => Math.max(1, Math.round(n * big)); this.ev.push({ k: 'wave', i: this.wave, kind: k }); this.send(k, N);
  }
  private send(k: Wave, N: (n: number) => number) {
    const R = this.R; if (k === 'sentry') { const f = this.add('sentry', 0.9, 16); f.state = 'aim'; f.aimFor = 1e9; } else if (k === 'pair' && this.mode !== 'solo' && this.mode !== 'team' && this.round === 1) { /* three in a row take aim together, slowly: the moment to learn what the watch does */ [2, 0, 3].forEach((c, i) => { const f = this.add('rifle', COVERS[c][0], COVERS[c][1] + 0.9); f.tx = f.x; f.tz = f.z; f.cover = true; f.state = 'aim'; f.aimFor = f.t = 5 + i * 0.35; }); }
    else if (k === 'grab') { for (let i = 0; i < 2; i++) { const s = (i ? -1 : 1) * (this.wave % 4 ? -1 : 1), f = this.add('taker', s * (6.6 - i * 0.4), 12.5 + i * 3.5); f.tx = s * 2.2; f.tz = 36; this.folk.push({ x: f.x, z: f.z, state: 'held', foe: f.id, seed: R() }); } for (let i = 0; i < Math.min(3, this.level + (this.wave ? 1 : 0)); i++) this.seat(this.add('rifle', (R() - 0.5) * 8)); }
    else if (k === 'raid') { for (let i = 0; i < N(this.level === 1 ? 6 : 7); i++) { const f = this.add('rush', (R() - 0.5) * 7, 27 + i * 1.1); f.tx = (R() - 0.5) * 5; } for (let i = 0; i < N(1); i++) this.seat(this.add('rifle', (R() - 0.5) * 8)); }
    else if (k === 'pair') for (let i = 0; i < N(2); i++) this.seat(this.add('rifle', (R() - 0.5) * 8));
    else if (k === 'rush') for (let i = 0; i < N(TUNE.rush); i++) { const f = this.add('rush', (R() - 0.5) * 7, FAR + i * 0.9); f.tx = (R() - 0.5) * 5; } else if (k === 'volley') for (let i = 0; i < N(4); i++) { const f = this.add('rifle', (i - 1.5) * 2, FAR - 4); this.seat(f); }
    else if (k === 'sharps') { for (let i = 0; i < 2; i++) { const f = this.add('sharp', WINDOWS[i][0], WINDOWS[i][1]); f.state = 'hide'; f.t = 1 + i * 1.4; } for (let i = 0; i < N(2); i++) this.seat(this.add('rifle', (R() - 0.5) * 8)); }
    else if (k === 'bombers') for (let i = 0; i < N(3); i++) { const f = this.add('bomber', (R() - 0.5) * 9, FAR + i * 5); f.tx = f.x * 0.7; f.tz = 12; } else if (k === 'cart') this.cart((R() - 0.5) * 3, N(4)); else if (k === 'finale') { this.cart(R() < 0.5 ? -2.2 : 2.2, N(3)); for (let i = 0; i < N(8); i++) this.add('rush', (R() - 0.5) * 7, FAR + 9 + i * 1.1).tx = (R() - 0.5) * 5; const f = this.add('sharp', WINDOWS[0][0], WINDOWS[0][1]); f.state = 'hide'; f.t = 2; for (let i = 0; i < N(1); i++) this.seat(this.add('rifle', (R() - 0.5) * 8)); }
  }
  /** the cannon loads and fires, wagons cross, neighbours run home */
  private work(dt: number) {
    const c = this.cannon; if (c && c.hp > 0) { c.t -= dt; if (c.t <= 0) { c.t = 9.4 - Math.min(2, this.level * 0.5); const i = this.target(), m = this.men[i]; this.bullets.push({ x0: c.x, y0: 1.5, z0: c.z - 2, to: i, tx: m.x, tz: m.z, t: 0, dur: 2.6, foe: 0, big: true }); this.ev.push({ k: 'cannonfire', x: c.x, z: c.z - 2 }); } }
    if (this.job === 'wagons') { this.wagonT -= dt; if (this.wagonT <= 0 && this.wagonN < this.need + this.spare) { this.wagonT = 9.5 - Math.min(2.5, this.level * 0.6); const s = this.wagonN % 2 ? 1 : -1, f = this.add(this.wagonN % 2 || (this.level > 1 && this.wagonN % 3 === 0) ? 'iron' : 'wagon', s * 12.5, 33.5); f.tx = -s * 12.5; f.tz = 33.5; this.wagonN++; } }
    for (const p of this.folk) if (p.state === 'held') { const f = this.foe(p.foe); if (f) { p.x = f.x + 0.5; p.z = f.z - 0.55; } } else if (p.state === 'free') { if (p.z < 1) { p.state = 'safe'; this.saved++; this.ev.push({ k: 'saved', f: p }); /* the job is done when they are safe */ if (this.saved >= this.need) this.end(true); } else { p.x -= p.x * 0.35 * dt; p.z -= 6 * dt; } }
  }
  /** seconds from letting go of the field gun to its shell landing there: how far ahead of a wagon to touch */ lead(z: number) { return 0.6 + z / 60; }
  wagonSpeed(f: Foe) { return (2.7 + Math.min(1, this.level * 0.25)) * Math.sign(f.tx - f.x); }
  private cart(x: number, n: number) { const c = this.add('cart', x, FAR); c.hp = 1; for (let i = 0; i < n; i++) { const p = this.add('pusher', x + ((i % 2) - 0.5) * 1.3, FAR + 1.3 + Math.floor(i / 2) * 1.1); p.cart = c.id; } }
  private target() { const up = this.men.map((m, i) => ({ m, i })).filter((o) => !o.m.down); if (!up.length) return 0; const mine = up.find((o) => o.i === this.me); return mine && this.R() < 0.45 ? mine.i : up[Math.floor(this.R() * up.length)].i; }
  /** a man in the open can be hit; one down behind the wall cannot; the two big guns have a shield but no cover */
  private open(m: Man) { if (m.to >= 0 || m.helping >= 0) return 0.45; const k = this.stations[m.at].kind; return k === 'rifle' ? (m.up > 0.4 ? TUNE.foeHit * (this.made.includes('shield') ? 0.7 : 1) : 0) : TUNE.gunHit; }
  private think(f: Foe, dt: number) {
    if (f.state === 'dead') { f.dead += dt; return; } const sp = f.kind === 'cart' || f.kind === 'pusher' ? 1.7 : f.kind === 'rush' ? 3.5 + f.seed * 0.7 : 3.9;
    if (f.kind === 'sentry') return; if (f.daze) { f.daze -= dt; if (f.daze > 0) return; f.daze = 0; }
    if (f.flee) { f.state = 'run'; f.tx = f.x; f.tz = 60; f.z += dt * 5.5; if (f.z > 44) { f.state = 'dead'; f.dead = 99; } return; }
    if (f.kind === 'rook') { if (f.z > f.tz) f.z -= dt * 2.6; return; }
    if (f.kind === 'snatch') { const p = this.pia!; if (p.state === 'safe') { f.kind = 'rush'; return; } if (p.state === 'held') { f.x += (f.x > 0 ? 1 : -1) * dt * 0.4; return; } const dx = p.x - f.x, dz = p.z - f.z, d = Math.hypot(dx, dz), v = 2.9 * dt; if (d < 0.75) { f.kind = 'taker'; f.tx = f.x > 0 ? 2.5 : -2.5; f.tz = 36; p.state = 'held'; p.foe = f.id; this.say('held'); } else { f.x += dx / d * v; f.z += dz / d * v; } return; }
    if (f.kind === 'taker') { f.x += Math.max(-1, Math.min(1, f.tx - f.x)) * dt * 1.2; f.z += (this.pia ? 1.2 : 1.45 + this.level * 0.12) * dt; if (f.z > 34) { f.state = 'dead'; f.dead = 99; if (this.pia?.foe === f.id) { this.pia.state = 'lost'; this.end(false); return; } const p = this.folk.find((o) => o.foe === f.id); if (p) { p.state = 'lost'; this.taken++; this.ev.push({ k: 'lost', f: p }); if (this.taken > this.spare) this.end(false); } } return; }
    if (f.kind === 'wagon' || f.kind === 'iron') { f.x += this.wagonSpeed(f) * dt; if (Math.abs(f.x - f.tx) < 0.3) { f.state = 'dead'; f.dead = 99; this.gone++; this.ev.push({ k: 'gone', f }); if (this.gone > this.spare) this.end(false); } return; }
    if (f.kind === 'cart') { f.z -= sp * dt; if (f.z < 4.5) { this.breach(f); f.state = 'dead'; f.dead = 9; } return; }
    if (f.kind === 'pusher') { f.z -= sp * dt; if (f.z < 5) f.kind = 'rush'; return; }
    if (f.kind === 'rush') { f.x += Math.max(-1, Math.min(1, f.tx - f.x)) * dt; f.z -= sp * dt; if (f.z < 1.6) this.breach(f); return; }
    f.t -= dt; if (f.state === 'run') { const dx = f.tx - f.x, dz = f.tz - f.z, d = Math.hypot(dx, dz); if (d < sp * dt) { f.x = f.tx; f.z = f.tz; f.state = 'hide'; f.t = 0.7 + this.R() * 1.2; } else { f.x += dx / d * sp * dt; f.z += dz / d * sp * dt; } return; }
    if (f.state === 'hide') { /* the last two of a wave do not sit there for ever: they come */ if (this.mode === 'home' && f.kind === 'rifle' && this.waveT > 11 && this.left <= 2) { f.kind = 'rush'; f.tx = f.x * 0.6; return; } if (f.t <= 0) { if (f.kind === 'rifle' && f.cycles >= 2 && this.seat(f, f.z - 1.5)) { f.state = 'run'; f.cycles = 0; return; } f.state = 'aim'; f.aimAt = this.target(); f.aimFor = f.t = (f.kind === 'sharp' ? 2.3 : f.kind === 'bomber' ? 1.3 : TUNE.aim) * (0.9 + this.R() * 0.3); if (this.men[f.aimAt]?.down) f.aimAt = this.target(); } return; }
    if (f.t <= 0) { const m = this.men[f.aimAt]; f.cycles++; f.state = 'hide'; f.firedT = this.t; f.t = f.kind === 'sharp' ? 2.4 : 1.0 + this.R() * 1.2; if (f.kind === 'bomber') { this.bombs.push({ x0: f.x, z0: f.z, x: m.x, z: m.z + 0.3, t: 0, fly: 0.9, fuse: 2.4 }); f.t = 3.4; } else this.fire(f); }
  }
  private fire(f: Foe) { const m = this.men[f.aimAt]; if (f.state === 'aim') { f.state = 'hide'; f.cycles++; f.firedT = this.t; f.t = 1.4 + this.R(); } { const d = Math.hypot(m.x - f.x, m.z - f.z); this.bullets.push({ x0: f.x, y0: f.kind === 'sharp' ? 5 : 1.35, z0: f.z, to: f.aimAt, tx: m.x, tz: m.z, t: 0, dur: d / 42, foe: f.id }); this.ev.push({ k: 'foeshot', x: f.x, z: f.z, sharp: f.kind === 'sharp' }); } }
  private breach(f: Foe) { this.broke++; f.state = 'dead'; f.dead = f.kind === 'cart' ? 9 : 0; let b = -1, d = 1e9; this.men.forEach((m, i) => { if (!m.down && Math.abs(m.x - f.x) < d) { d = Math.abs(m.x - f.x); b = i; } }); /* one blow at a time: a rush that gets through costs you, it does not end you in a blink */ if (b >= 0 && (this.t - this.men[b].hurtT > TUNE.grace || f.kind === 'cart')) this.hurt(b, f.kind === 'cart' ? 2 : 1); }
  private hurt(i: number, n = 1) { const m = this.men[i]; if (m.down) return; m.hp -= n; m.hurtT = this.t; this.ev.push({ k: 'hurt', m: i }); if (m.hp <= 0) { m.hp = 0; m.down = true; m.raise = 0; m.helping = -1; m.to = -1; this.ev.push({ k: 'down', m: i }); if (i === this.me) { const n2 = this.men.findIndex((o) => !o.down); if (n2 >= 0) this.me = n2; this.want = this.held = this.due = false; } } }
  private incoming(dt: number) {
    for (const b of this.bullets) { b.t += dt; if (b.back) { if (b.t >= b.dur) { b.to = -1; const c = this.cannon; if (b.big && c) { c.hp--; this.still = true; this.blast(c.x, c.z - 3.6, 3.4, true); this.still = false; this.ev.push({ k: 'cannon', hp: c.hp }); if (c.hp <= 0) this.end(true); continue; } const f = this.foe(b.foe); if (f) { this.still = true; this.kill(f, 'shot'); this.still = false; } } continue; } if (b.big && b.t >= b.dur && b.to >= 0) { this.men.forEach((m, i) => { if (!m.down && Math.hypot(m.x - b.tx, m.z - b.tz) < 1.5) this.hurt(i); else if (!m.down) this.near++; }); this.blast(b.tx, b.tz + 0.6, 0, false); b.to = -1; continue; } if (b.t >= b.dur && b.to >= 0) { const m = this.men[b.to], o = m.down ? 0 : Math.hypot(m.x - b.tx, m.z - b.tz) > 0.8 ? 0 : this.open(m); if (this.R() < o) this.hurt(b.to); else { if (!m.down && (o > 0 || this.t - m.firedT < 1.2)) this.near++; this.ev.push({ k: 'near', m: b.to }); } b.to = -1; } } this.bullets = this.bullets.filter((b) => b.to >= 0);
    for (const b of this.bombs) { b.t += dt; if (b.t >= b.fuse) { let hit = false; this.men.forEach((m, i) => { const d = Math.hypot(m.x - b.x, m.z - b.z); if (!m.down && d < 1.7) { this.hurt(i, 2); hit = true; } else if (d < 3) this.near++; }); void hit; this.blast(b.x, b.z, 0, false); } } this.bombs = this.bombs.filter((b) => b.t < b.fuse);
  }
}
