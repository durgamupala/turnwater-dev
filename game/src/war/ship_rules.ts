// Day 7, his land-ship walks up the street to your clock tower. The rules only, no picture: ship.ts draws them.
// Chosen by six short tests with new players: three stages, each with its own idea, one power.
//  legs  hold a leg when it is stretched right out: the ship heaves on and tears it off
//  arms  his great gun shoots at you. Hold one of his own arms in front of it when it fires
//  hands he comes out. He stops your shells, as you stop his. He has two hands: fill both, and the next one gets through
//  heart it lies open. Hold it with one thumb, send his own shells into it with the other, until it bursts
// Between the parts you push your gun up the street, under fire, to where the next one is fought: you start at the sandbags and end right under the ship.
// The heart flares: let go before it does. Player 6 won unhurt and found the end too easy, the legs too long, the hands a routine.
// Players 4 and 5: legs too long, gun and hands too short, the heart was the legs again, the ship never came close. Changed.
export type Stage = 'legs' | 'arms' | 'hands' | 'heart'; export const STAGES: Stage[] = ['legs', 'arms', 'hands', 'heart'];
export type Kind = 'leg' | 'arm' | 'heart'; export interface Part { kind: Kind; side: number; per: number; f: number; pull: number; need: number; gone: boolean; good: boolean; grip: number; }
export interface Shell { id: number; from: 'him' | 'you' | 'gun' | 'back'; x0: number; y0: number; z0: number; tx: number; ty: number; u: number; T: number; big: boolean; back: boolean; }
export type Ev = 'fire' | 'charge' | 'biggun' | 'grab' | 'early' | 'tear' | 'ownshot' | 'stage' | 'back' | 'catch' | 'full' | 'throw' | 'stopped' | 'through' | 'hit' | 'slip' | 'step' | 'fuel' | 'end' | 'run' | 'there' | 'flare' | 'burst';
export type Why = '' | 'shell' | 'gun' | 'hot' | 'here' | 'burn';
/** the screen is 390 x 844, the eye 3 m above the street. One metre on a thing z metres away is F / z points */
export const W = 390, H = 844, F = 905, HORIZON = 545, EYE = 3;
/** where you stand in each part, metres up the street from your sandbags */ export const STAND: Record<Stage, number> = { legs: 0, arms: 8, hands: 16, heart: 22 };
/** how far off the ship is when a part begins, and when the time for it is up */ export const REACH: Record<Stage, [number, number]> = { legs: [66, 52], arms: [46, 38], hands: [31, 27], heart: [22, 18.5] };
/** who starts the way to the next stand: your thumb on the gun, one tap, or nobody */ export type How = 'hold' | 'tap' | 'auto';
export interface Run { a: number; b: number; z0: number; z1: number; u: number; v: number; next: Stage; }
/** metres from the middle and above the street */
/** without its legs it slides on its belly, this much lower */ export const SINK = 1.7, MUZZLE = [0, 6.2 - SINK], HANDS: [number, number][] = [[-2.6, 12.3 - SINK], [2.6, 12.3 - SINK]], HEART = [0, 5.2 - SINK], PORTS: [number, number][] = [[-4.3, 9], [4.3, 9], [-1.9, 9], [1.9, 9]];
/** your two hands and your cannon, on the screen */
export const MINE: [number, number][] = [[62, 742], [328, 742]], CANNON: [number, number] = [195, 762];
export interface Touch { id: number; x: number; y: number; }
const D = Math.hypot, cl = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
export class Ship {
  t = 0; hearts: number; stage: Stage; z: number; parts: Part[] = []; shells: Shell[] = []; ev: Ev[] = []; over: '' | 'won' | 'lost' = ''; why: Why = ''; by: Why = ''; slow = 0;
  /** what each finger holds */ held = new Map<number, Part>(); private seen = new Set<number>();
  /** the great gun: counts down, charges for the last 1.3 s */ gun = 3.4; armour = 3; his: ({ t: number } | null)[] = [null, null]; mine: ({ t: number } | null)[] = [null, null]; cannon = 0; torn = 0;
  /** the time you have, 1 to 0 */ way = 1; private way0 = 1; /** metres up the street */ pos = 0; run: Run | null = null; private push = new Set<number>(); /** the heart: seconds until it flares */ flare = 5; how: How = 'hold';
  private next = 3; private id = 0; private volley = 0; private seed: number;
  constructor(seed = 1, readonly ease = 0, stage: Stage = 'legs') { this.seed = seed * 7919 + 11; this.hearts = 5 + Math.min(2, ease); this.stage = stage; this.way = this.way0 = 1 - STAGES.indexOf(stage) * .2; this.pos = STAND[stage]; this.z = REACH[stage][0]; this.set(); }
  private r() { return (this.seed = (this.seed * 16807) % 2147483647) / 2147483647; }
  /** points for a metre */ get k() { return F / this.z; }
  screen(x: number, y: number, z = this.z): [number, number] { return [W / 2 + x * F / z, HORIZON + (EYE - y) * F / z]; }
  /** 0 drawn in, 1 right out */ out(p: Part, ago = 0) { return (1 - Math.cos(p.f - ago * 6.283 / p.per)) / 2; }
  /** where a part is, in metres */ where(p: Part): [number, number] { const u = this.out(p); return p.kind === 'leg' ? [p.side * 5.6, 4.4 - 1.9 * u] : p.kind === 'arm' ? [p.side * (7.6 - 8.6 * u), MUZZLE[1] + 1.6 * Math.sin(Math.PI * u)] : [HEART[0], HEART[1]]; }
  /** this arm is in front of the great gun */ blocks(p: Part) { return p.kind === 'arm' && !p.gone && Math.abs(this.where(p)[0]) < 1.9; }
  get hot() { return 4.6; } get grab() { return Math.max(46, 1.9 * this.k); } get left() { return this.way; } /** you are pushing the gun */ get pushing() { return !!this.run && (this.push.size > 0 || this.how !== 'hold' && this.run.v > 0); }
  /** how long he can hold a shell */ get patience() { return [1.8, 2.1, 2.4, 2.7][cl(this.armour - 1, 0, 3)] + .25 * this.ease; }
  private set() { const part = (kind: Kind, side: number, per: number, need = 1): Part => ({ kind, side, per: per * (1 + .1 * this.ease), f: this.r() * 6, pull: 0, need, gone: false, good: false, grip: 1 }); this.held.clear();
    this.parts = this.stage === 'legs' ? [part('leg', -1, 2.7), part('leg', 1, 2.7)] : this.stage === 'arms' ? [part('arm', -1, 3.3), part('arm', 1, 2.8, 2)] : this.stage === 'heart' ? [part('heart', 0, 1.7)] : []; if (this.stage === 'legs') this.parts[1].f = this.parts[0].f + Math.PI; this.next = this.stage === 'legs' ? 2.2 : 1.5; this.gun = 3.6; this.flare = 4.6; this.way0 = this.way; }
  private go(s: Stage) { this.stage = s; this.hearts = Math.min(5 + Math.min(2, this.ease), this.hearts + 1); this.set(); this.ev.push('stage'); }
  /** it is broken: on, up the street */ private leave(next: Stage) { this.parts = []; this.held.clear(); this.mine = [null, null]; this.his = [null, null]; this.cannon = 0; this.run = { a: this.pos, b: STAND[next], z0: this.z, z1: REACH[next][0], u: 0, v: this.how === 'auto' ? .01 : 0, next }; this.next = .9; this.ev.push('run'); }
  private move(dt: number) { const r = this.run!; r.v += ((this.how === 'hold' ? (this.push.size ? 1 : this.ease > 1 ? .4 : 0) : r.v > 0 ? 1 : 0) - r.v) * Math.min(1, dt * (this.push.size ? 4 : 6)); r.u = Math.min(1, r.u + r.v * dt / (r.b - r.a < 7 ? 2.3 : 2.8)); r.z0 = Math.max(r.z1 + 2, r.z0 - dt * .8);
    const e = r.u * r.u * (3 - 2 * r.u) * .5 + r.u * .5; this.pos = r.a + (r.b - r.a) * e; this.z = r.z0 + (r.z1 - r.z0) * e; if (r.u < 1) return; this.run = null; this.push.clear(); this.ev.push('there'); this.go(r.next); }
  at(s: Shell): [number, number] { const u = cl(s.u, 0, 1), mine = s.from === 'you' || s.from === 'gun', a = mine ? [s.x0, s.y0] : this.screen(s.x0, s.y0), b = mine ? this.screen(s.tx, s.ty) : [s.tx, s.ty], v = mine ? 1 - (1 - u) ** 1.7 : u ** 1.35; return [a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v - Math.sin(Math.PI * u) * (mine ? 46 : 58)]; }
  /** how near a shell is: 0 at the ship, 1 in your face */ near(s: Shell) { const u = cl(s.u, 0, 1); return s.from === 'you' || s.from === 'gun' ? 1 - u : u; }
  private shoot(x: number, y: number, T: number, from: Shell['from'] = 'him', big = false, wait = 0) { this.shells.push({ id: this.id++, from, x0: x, y0: y, z0: this.z, tx: 60 + this.r() * 270, ty: 700, u: -wait / T, T, big, back: false }); }
  private toss(p: [number, number], from: 'you' | 'gun') { this.shells.push({ id: this.id++, from, x0: p[0], y0: p[1] - 20, z0: this.z, tx: (this.r() - .5) * 2, ty: 8, u: 0, T: from === 'gun' ? .55 : .65, big: false, back: false }); this.ev.push('throw'); }
  /** the shell under a finger */ private under(x: number, y: number) { let best: Shell | null = null, d = 0; for (const s of this.shells) { if (s.back || s.from === 'you' || s.from === 'gun' || s.u < .1) continue; const [a, b] = this.at(s), l = D(a - x, b - y) / (46 + 10 * s.u); if (l < 1 && (!best || l < d)) { best = s; d = l; } } return { s: best, d }; }
  private down(q: Touch) { const { s, d } = this.under(q.x, q.y); let p: Part | null = null, pd = 1; for (const c of this.parts) if (!c.gone && ![...this.held.values()].includes(c)) { const [a, b] = this.screen(...this.where(c)), l = D(a - q.x, b - q.y) / this.grab - (this.blocks(c) ? .3 : 0); if (D(a - q.x, b - q.y) < this.grab && l < pd) { p = c; pd = l; } }
    // a shell that is still far off does not take the finger away from the part under it
    if (s && !(p && !this.held.size && s.u < .55 && pd < d + .25)) { if (this.stage === 'hands' && !this.run) { const h = this.mine.indexOf(null); if (h < 0) this.ev.push('full'); else { this.mine[h] = { t: 0 }; this.shells.splice(this.shells.indexOf(s), 1); this.ev.push('catch'); } } else { s.back = true; this.ev.push('back'); } return; }
    if (this.run) { this.push.add(q.id); if (!this.run.v) this.run.v = .02; return; }
    if (p) { /* judged by what the eye saw a moment ago */ p.good = p.kind !== 'leg' || Math.max(this.out(p), this.out(p, .2)) > .7; p.grip = 1; this.held.set(q.id, p); this.ev.push(p.good ? 'grab' : 'early'); return; }
    if (this.stage !== 'hands') return; if (D(q.x - CANNON[0], q.y - CANNON[1]) < 56) { if (this.cannon >= 1) { this.cannon = 0; this.toss(CANNON, 'gun'); } return; }
    const m = this.mine; let h = -1; for (const i of [0, 1]) if (m[i] && D(q.x - MINE[i][0], q.y - MINE[i][1]) < 50) h = i; if (h < 0 && q.y < this.screen(0, 1)[1]) h = m[0] && m[1] ? (m[0].t > m[1].t ? 0 : 1) : m[0] ? 0 : m[1] ? 1 : -1; if (h >= 0) { m[h] = null; this.toss(MINE[h], 'you'); } }
  step(dt: number, fingers: Touch[] = []) { if (this.over) return; const ids = new Set(fingers.map((q) => q.id)); for (const q of fingers) if (!this.seen.has(q.id)) this.down(q); this.seen = ids; for (const id of [...this.held.keys()]) if (!ids.has(id)) this.held.delete(id); for (const id of [...this.push]) if (!ids.has(id)) this.push.delete(id);
    if (this.slow > 0) { this.slow -= dt; dt *= .25; } this.t += dt; const grabbed = new Set(this.held.values());
    for (const p of this.parts) { if (p.gone) continue; if (!grabbed.has(p)) { p.pull = Math.max(0, p.pull - dt * (p.kind === 'heart' ? .03 : .1)); const was = this.out(p); p.f += dt * 6.283 / p.per; if (p.kind === 'leg' && was < .97 && this.out(p) >= .97) this.ev.push('step'); continue; }
      if (p.kind === 'arm') { if ((p.grip -= dt / 2.9) <= 0) { this.drop(p); this.ev.push('slip'); } continue; } p.pull += dt / (p.kind === 'heart' ? 9 : p.good ? 1.8 : 3.6); if (p.pull >= 1) { p.pull = 0; p.need--; this.drop(p); this.tear(p); if (this.over) return; } }
    if (this.parts.length && this.parts.every((p) => p.gone)) { if (this.stage === 'legs') this.leave('arms'); else if (this.stage === 'arms') this.leave('hands'); }
    // it comes on: dragging what is left of its legs
    this.way -= dt / (74 + 28 * this.ease) * (this.run ? .8 : this.stage === 'legs' ? .5 + this.parts.reduce((a, p) => a + (p.gone ? .1 : Math.max(0, Math.sin(p.f)) * .55), 0) : 1); if (this.way <= 0) { this.way = 0; return this.end('lost', 'here'); }
    if (this.run) { this.move(dt); this.fire(dt); this.fly(dt); return; }
    { const [a, b] = REACH[this.stage]; this.z = Math.min(this.z, a + (b - a) * (1 - this.way / this.way0)); } if (this.stage === 'heart') this.beat(dt, grabbed);
    if (this.stage === 'arms') this.great(dt); if (this.stage === 'hands') this.duel(dt); if (this.over) return; this.fire(dt); this.fly(dt); }
  private drop(p: Part) { for (const [id, q] of this.held) if (q === p) this.held.delete(id); }
  /** the last thing that broke */ broke: Part | null = null; private tear(p: Part) { this.broke = p; if (p.need <= 0) p.gone = true; this.torn++; this.slow = .55; this.next = Math.max(this.next, 1.3); this.ev.push('tear'); if (p.kind === 'heart' && p.gone) this.end('won'); }
  /** it flares every few seconds: whoever still holds it is burnt */ private beat(dt: number, held: Set<Part>) { const was = this.flare; this.flare -= dt; if (was > this.warn && this.flare <= this.warn) this.ev.push('flare'); if (this.flare > 0) return; this.flare = 4.4 + this.ease * .5; this.ev.push('burst'); const p = this.parts[0]; if (held.has(p)) { this.drop(p); this.hurt('burn'); } }
  /** how long before the flare it warns you */ get warn() { return 1.15 + .15 * this.ease; }
  private great(dt: number) { const was = this.gun; this.gun -= dt; if (was > 1.3 && this.gun <= 1.3) this.ev.push('charge'); if (this.gun > 0) return; this.gun = 3.9 + .5 * this.ease; const p = this.parts.find((q) => this.blocks(q) && [...this.held.values()].includes(q)) ?? this.parts.find((q) => this.blocks(q)); if (p) { this.drop(p); p.need--; p.per *= .8; this.ev.push('ownshot'); this.tear(p); } else { this.ev.push('biggun'); this.shoot(MUZZLE[0], MUZZLE[1], 1.5 + .15 * this.ease, 'him', true); } }
  private duel(dt: number) { this.cannon = Math.min(1, this.cannon + dt / (this.ease > 1 ? 3 : 4.6)); for (const h of [0, 1]) { const m = this.mine[h]; if (m && (m.t += dt) > this.hot) { this.mine[h] = null; this.hurt('hot'); if (this.over) return; } const o = this.his[h]; if (o && (o.t += dt) > this.patience) { this.his[h] = null; this.shoot(HANDS[h][0], HANDS[h][1], 1.55 + .1 * this.ease, 'back'); this.ev.push('fire'); } } }
  private fire(dt: number) { if ((this.next -= dt) > 0) return; const L = { legs: [2.2, 2.15], arms: [2.1, 2.05], hands: [[3.4, 1.8], [3.3, 1.95], [3.3, 2.05], [3.4, 2.15]][cl(this.armour - 1, 0, 3)], heart: [1.35, 1.75], run: [1.15, 1.75] }[this.run ? 'run' : this.stage], n = this.run ? 1 : this.stage === 'hands' ? (this.armour === 1 ? 3 : 2) : this.stage !== 'legs' && ++this.volley % 3 === 0 ? 2 : 1; for (let j = 0; j < n; j++) { const p = PORTS[Math.floor(this.r() * 4)]; this.shoot(p[0], p[1] - (this.stage === 'legs' ? 0 : SINK), L[1] + .15 * this.ease, 'him', false, j * .6); } this.next = L[0] * (1 + .22 * this.ease) * (.85 + .3 * this.r()) + (this.stage === 'hands' || this.run ? 0 : (n - 1) * .5); this.ev.push('fire'); }
  private fly(dt: number) { for (const s of [...this.shells]) { s.u += (s.back ? -2.4 : 1) * dt / s.T; if (s.back) { if (s.u > 0) continue; this.shells.splice(this.shells.indexOf(s), 1); const p = this.parts[0]; if (this.stage === 'heart' && p && !p.gone) { p.pull += .10; this.ev.push('fuel'); if (p.pull >= 1) { this.drop(p); p.need = 0; this.tear(p); return; } } continue; } if (s.u < 1) continue; this.shells.splice(this.shells.indexOf(s), 1); if (s.from === 'him' || s.from === 'back') { this.hurt(s.big ? 'gun' : 'shell'); if (this.over) return; continue; }
      if (this.stage !== 'hands' || this.run) continue; const h = this.his[0] === null ? 0 : this.his[1] === null ? 1 : -1; if (h >= 0) { this.his[h] = { t: 0 }; this.ev.push('stopped'); } else { this.armour--; this.his = [null, null]; this.slow = .55; this.torn++; this.ev.push('through'); if (this.armour <= 0) { this.leave('heart'); return; } } } }
  private hurt(by: Why) { this.hearts--; this.by = by; this.ev.push('hit'); if (this.hearts <= 0) this.end('lost', by); }
  /** the blast throws you back down the street */ thrown(u: number) { const e = 1 - (1 - u) ** 3; this.pos = 22 - 14 * e; this.z = this.zEnd + 14 * e; } private zEnd = 22;
  private end(o: 'won' | 'lost', why: Why = '') { this.zEnd = this.z; this.over = o; this.why = why; this.ev.push('end'); }
}
