import { lob, type Flyer, type Hands, type V3 } from './hands';
import { SPOTS, YARD } from './map';
/* Three-ball with Adam and Theo, scene S3. The rules and the order of what happens, without a single picture: grey page, finished page and robots all play this. */
export interface Bro { id: 'theo' | 'adam'; x: number; z: number; yaw: number; /** balls in his hands */ has: Flyer[]; /** hands full for this long after a throw or a catch, s */ busy: number; /** arm back, s until it leaves */ wind: number; /** a ball he runs for */ after: Flyer | null; home: { x: number; z: number }; /** what he does, for the pictures */ act: 'stand' | 'wind' | 'throw' | 'catch' | 'miss' | 'run' | 'fall' | 'stir'; at: number }
export type Phase = 'hello' | 'one' | 'send' | 'two' | 'third' | 'blind' | 'glass' | 'let' | 'game' | 'rest' | 'soup' | 'end';
const D = (a: { x: number; z: number }, b: { x: number; z: number }) => Math.hypot(a.x - b.x, a.z - b.z), wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
/** A brother has two hands like anybody. He can't catch while his arm is back or just after a throw or a catch: that is the way past him. Or he has a ball in each hand */ /** slower than this they get it whatever they are doing, m/s */ export const SOFT = 14;
export const BUSY = { threw: 0.3, caught: 0.5 };
/** m/s of a throw in round n: 8 metres in 0.9 s, later in 0.6 */ export const PACE = (n: number) => Math.min(23, 9 + n * 2);
export class ThreeBall {
  bros: Bro[]; phase: Phase = 'hello'; t = 0; /** s in this phase */ at = 0; you = 0; them = 0; round = 0; won = 0; /** caught in a row */ run = 0; best = 0; caught = 0; /** the cap lies here */ cap: V3 | null = null; /** eyes shut after the knock on the forehead, 0..1 */ blink = 0; balls: Flyer[] = []; asked = false; /** rounds played because you wanted to */ again = 0;
  private lines: { id: string; at: number }[] = []; private next = 0; private free = 0; private step1 = 0; private told = new Set<string>(); private lost = 0; private over = new Map<Flyer, number>(); last: 'you' | 'them' | null = null;
  constructor(public h: Hands, /** says a line, gives back how long it takes */ private say: (line: string) => number, private rnd: () => number = Math.random, private sound: (k: string, at?: V3, v?: number) => void = () => { /* quiet */ }) {
    const S = SPOTS.S3, bro = (id: 'theo' | 'adam'): Bro => ({ id, x: S[id]!.x, z: S[id]!.z, yaw: 0, has: [], busy: 0, wind: 0, after: null, home: { x: S[id]!.x, z: S[id]!.z }, act: 'stand', at: 0 }); this.bros = [bro('theo'), bro('adam')];
    for (const [i, b] of [this.theo, this.adam, this.adam].entries()) { const f = h.add(`ball${i + 1}`, { x: b.x, y: 1.1, z: b.z }, { x: 0, y: 0, z: 0 }, b.id); f.state = 'gone'; b.has.push(f); this.balls.push(f); }
    this.talk('S3.theo.1', 'S3.adam.1', 'S3.theo.2', 'S3.adam.2');
  }
  get theo() { return this.bros[0]; } get adam() { return this.bros[1]; }
  private talk(...ids: string[]) { let t = Math.max(this.t, this.free); for (const id of ids) { this.lines.push({ id, at: t }); t += 0.55 + 0.2; /* the real length is added when it is said */ } this.free = t; }
  private once(id: string) { if (this.told.has(id)) return; this.told.add(id); this.talk(id); }
  get talking() { return this.t < this.free || this.lines.length > 0; }
  private go(p: Phase) { this.phase = p; this.at = 0; this.step1 = 0; }
  /** he walks: the page takes his own body out of the way meanwhile, or he would be pushed about by himself */ alone: (id: Bro['id'], walk: () => void) => void = (_id, walk) => walk();
  private act(b: Bro, a: Bro['act']) { b.act = a; b.at = 0; }
  /** where a ball leaves his right hand: before him and beside his head, never out of the middle of it */ private fore(b: Bro, to: { x: number; z: number }, y: number): V3 { const d = Math.hypot(to.x - b.x, to.z - b.z) || 1, u = (to.x - b.x) / d, w = (to.z - b.z) / d; return { x: b.x + u * 0.42 - w * 0.24, y, z: b.z + w * 0.42 + u * 0.24 }; }
  chest(b: Bro): V3 { return { x: b.x, y: 1.3, z: b.z }; }
  private windup(b: Bro, s = 0.42) { if (!b.has.length || b.wind > 0) return false; b.wind = s; b.busy = Math.max(b.busy, s); this.act(b, 'wind'); return true; }
  private toss(b: Bro) { const f = b.has.shift(); if (!f) return; const y = this.h.you, from = this.fore(b, y, 1.72), head = this.phase === 'third' || this.phase === 'one' && !this.caught ? 1.6 : 1.3 + (this.rnd() - 0.5) * 0.3; f.p = from; f.state = 'fly'; f.t = 0; f.done = false; f.side = null; f.hand = null; f.by = b.id; f.v = lob(from, { x: y.x, y: head, z: y.z }, this.phase === 'game' ? PACE(this.round + /* the longer nobody drops one, the harder they throw */ Math.min(7, this.run * 0.16)) : PACE(0), f.g); if (!this.h.things.includes(f)) this.h.things.push(f); b.busy = BUSY.threw; this.act(b, 'throw'); this.sound('throw', from); }
  /** one of them has everything, the other nothing: over it goes, past you */ private pass(b: Bro, o: Bro) { const f = b.has.pop()!; f.p = this.fore(b, o, 1.4); f.state = 'fly'; f.t = 0; f.side = null; f.hand = null; f.by = b.id; f.done = true; f.v = lob(f.p, this.chest(o), 6.5, f.g); this.h.things.push(f); this.passing.set(f, o); b.busy = 0.3; this.act(b, 'throw'); }
  private passing = new Map<Flyer, Bro>();
  private give(b: Bro, f: Flyer) { this.passing.delete(f); this.h.drop(f); f.state = 'gone'; if (!b.has.includes(f)) b.has.push(f); b.after = null; }
  /** a round for the fun of it */ ask() { this.asked = true; }
  /** the lesson takes one who doesn't get two at once along as well: after this long they simply begin */ static LESSON = 60;
  /** when a throw got to a busy brother and was too soft */ soft = -9;
  /** what the last point was for */ why: { who: 'you' | 'them'; by: 'theo' | 'adam'; t: number } | null = null;
  /** a hard throw gets past him now */ open(b: Bro) { return b.act !== 'fall' && b.act !== 'run' && (b.busy > 0.06 || b.has.length > 1); }
  /** you go to the soup, or to the gate */ enough() { if (this.phase === 'rest' || this.phase === 'game') { this.go('soup'); this.talk('S3.theo.5', 'S3.adam.6', 'S3.maia.1', 'S3.theo.6'); } }
  private count(who: 'you' | 'them') {
    if (this.phase !== 'game') return; this[who]++; this.last = who; if (who === 'them') this.run = 0; if (this.you >= 3 || this.them >= 3) { if (this.you >= 3) { this.won++; this.round++; } else this.round = Math.max(0, this.round - 1); this.go('rest'); this.asked = false; this.talk(this.best === 41 ? 'S3.adam.5' : this.you >= 3 ? 'S3.theo.12' : 'S3.adam.9'); }
  }
  step(dt: number) {
    this.t += dt; this.at += dt; const h = this.h, y = h.you; this.blink = Math.max(0, this.blink - dt / 0.9);
    if (this.lines.length && this.lines[0].at <= this.t) { const l = this.lines.shift()!, s = this.say(l.id), late = s - 0.55; for (const q of this.lines) q.at += late; this.free = Math.max(this.free + late, this.t + s); }
    for (const e of h.ev) {
      if (e.k === 'caught') { this.caught++; this.run++; this.best = Math.max(this.best, this.run); /* Adam counts what you catch in a row, aloud, up to ten */ if (this.phase === 'game' && this.run >= 3 && this.run <= 10 && !this.talking) this.talk(`S3.adam.${10 + this.run}`); }
      if (e.k === 'hit') { this.blink = 1; this.sound('thud', e.f.p); if (this.phase === 'third') { if (!this.cap) this.cap = { x: y.x + Math.sin(h.yaw + 2.6) * 1.1, y: 0, z: y.z + Math.cos(h.yaw + 2.6) * 1.1 }; } if (e.f.by !== 'you') { if (this.phase === 'game') this.why = { who: 'them', by: e.f.by === 'adam' ? 'adam' : 'theo', t: this.t }; this.count('them'); } if (this.phase === 'game') this.once('S3.adam.8'); else if (this.phase === 'one' && this.at > 1) this.talk('S3.theo.13'); }
      if (e.k === 'sent') { this.sound('send', e.f.p); if (this.phase === 'blind') { /* without looking: over the wall it goes, into the glass */ e.f.v = lob(e.f.p, { x: 60 + (this.rnd() - 0.5) * 3, y: 0.5, z: -36 }, 13, e.f.g); this.go('glass'); } }
      if (e.k === 'land') { if (e.at === 'glass_frames' || e.at === 'ground' && e.f.p.z < YARD[2] - 0.3) this.sound('glass', e.f.p); else this.sound('bounce', e.f.p, Math.min(1, (e.speed ?? 0) / 8)); }
    }
    for (const b of this.bros) {
      b.busy -= dt; b.at += dt; if (b.wind > 0) { b.wind -= dt; if (b.wind <= 0) this.toss(b); }
      if (b.at > (b.act === 'fall' ? 1.6 : b.act === 'run' || b.act === 'stand' || b.act === 'stir' || b.act === 'wind' ? 1e9 : 0.55)) this.act(b, 'stand');
      // something of yours, or something you let go, comes by him
      for (const f of h.things) if (f.state === 'fly' && !f.done && f.t > 0.08 && (f.by === 'you' || f.t > 0.2 && f.was !== f.v && f.by !== b.id)) { const c = this.chest(b), near = Math.hypot(f.p.x - c.x, (f.p.y - c.y) * 0.6, f.p.z - c.z); if (near > 0.62) continue; if (f.by !== 'you') continue; if (this.phase === 'send') { /* he gets it, and the bucket gets him */ this.give(b, f); b.busy = 1.8; this.act(b, 'fall'); this.sound('bucket', c); continue; } if ((b.busy <= 0 || Math.hypot(f.v.x, f.v.z) < SOFT) && b.act !== 'fall' && b.has.length < 2) { if (b.busy > 0.06) this.soft = this.t; this.give(b, f); b.busy = BUSY.caught; this.act(b, 'catch'); this.sound('catch', c); } else { f.done = true; { /* it thuds against his chest and drops before him: nothing goes through a man */ const v = Math.hypot(f.v.x, f.v.z) || 1, u = f.v.x / v, w = f.v.z / v, R = 0.4; f.p.x = b.x - u * R; f.p.z = b.z - w * R; f.p.y = Math.min(1.45, Math.max(0.9, f.p.y)); { const S = (this.rnd() < 0.5 ? -1 : 1) * (3 + this.rnd() * 1.5); f.v.x = -u * v * 0.12 + w * S; f.v.z = -w * v * 0.12 - u * S; } f.v.y = 1.6; } b.busy = 0.6; this.act(b, 'miss'); this.sound('thud', c); h.ev.push({ k: 'pass', f, at: b.id }); if (this.phase === 'game') this.why = { who: 'you', by: b.id, t: this.t }; this.count('you'); this.once(b.id === 'adam' ? 'S3.theo.10' : 'S3.theo.11'); } }
      for (const [f, o] of this.passing) if (o === b) { const c = this.chest(b); if (Math.hypot(f.p.x - c.x, f.p.y - c.y, f.p.z - c.z) < 0.5) { this.give(b, f); this.act(b, 'catch'); this.sound('catch', c); } else if (f.t > 1.6 || f.state !== 'fly') this.passing.delete(f); }
      { const o = this.bros.find((q) => q !== b)!; if (b.has.length > 1 && !o.has.length && b.busy <= 0.3 && b.wind <= 0 && o.busy < -0.9 && b.act !== 'run' && b.act !== 'fall' && o.act === 'stand' && !this.passing.size && (this.phase === 'game' || this.phase === 'two')) this.pass(b, o); }
      // a lost ball: he runs for it, and then home again
      if (b.after && (b.after.state !== 'rest' && !(b.after.state === 'fly' && b.after.done))) b.after = null; if (!b.after && b.wind <= 0 && b.act !== 'fall') b.after = h.things.filter((f) => (f.state === 'rest' && f.t > (D(f.p, y) < 2.2 ? 3 : 0.3) || f.done && f.state === 'fly' && f.t > 1.2) && f.p.z > YARD[2] && !this.bros.some((o) => o.after === f)).sort((p, q) => D(p.p, b) - D(q.p, b)).find((f) => { const o = this.bros.find((q) => q !== b)!; return o.after || D(f.p, b) <= D(f.p, o) + 0.01; }) ?? null;
      const to = b.after ? b.after.p : b.home, d = D(to, b), stay = b.act === 'fall' || this.phase === 'let' && b.id === 'theo'; if (!stay && d > 0.35 && (b.after || d > 0.4 || b.act === 'run')) { const s = Math.min(d, dt * 3.4); { const p = { x: b.x, y: 0, z: b.z }; this.alone(b.id, () => h.solids.move(p, 0.32, (to.x - b.x) / d * s, (to.z - b.z) / d * s)); { const ex = p.x - y.x, ez = p.z - y.z, e = Math.hypot(ex, ez) || 1, R = 0.62; if (e < R) { p.x = y.x + ex / e * R; p.z = y.z + ez / e * R; } } b.x = p.x; b.z = p.z; } b.yaw += wrap(Math.atan2(to.x - b.x, to.z - b.z) - b.yaw) * Math.min(1, dt * 9); if (b.act !== 'run' && b.act !== 'wind') this.act(b, 'run'); } else { if (b.after && d <= 0.6) { this.give(b, b.after); b.busy = 0.5; } if (b.act === 'run') this.act(b, 'stand'); b.yaw += wrap(Math.atan2(y.x - b.x, y.z - b.z) - b.yaw) * Math.min(1, dt * 7); }
    }
    // over the wall: Mr Brandt throws it back
    for (const f of [...h.things]) { const back = f.p.z < YARD[2] - 0.3, out = back || f.p.x < YARD[0] || f.p.x > YARD[1] || f.p.z > YARD[3] || f.p.y > 0.4; if (f.state === 'held' || f.state === 'fist' || !f.done || !out && f.t < 9) { this.over.delete(f); continue; } const n = (this.over.get(f) ?? 0) + dt; this.over.set(f, n); if (back && n > 0.8) this.once('S3.brandt.1'); if (n > 4.2 && this.phase !== 'glass') { this.over.delete(f); this.give(this.theo.has.length <= this.adam.has.length ? this.theo : this.adam, f); this.sound('catch'); } }
    this.play(dt);
  }
  private held(f: Flyer) { return f.state === 'held'; }
  private play(dt: number) {
    const h = this.h, n = this.balls.filter((f) => this.held(f)).length, flying = h.things.filter((f) => f.state === 'fly' && !f.done && f.by !== 'you').length, quiet = !this.talking, { theo, adam } = this, far = (b: Bro) => D(b, h.you) < 14; void far;
    if (this.t > ThreeBall.LESSON && quiet && ['one', 'send', 'two', 'third', 'let'].includes(this.phase)) { this.cap = null; for (const f of this.balls) if (this.held(f)) h.send(h.hand.left.has === f ? 'left' : 'right'); this.start(); return; }
    switch (this.phase) {
      case 'hello': if (quiet && !this.lines.length) this.go('one'); break;
      case 'one': if (n >= 1) { this.go('send'); break; } if (!flying && theo.has.length && theo.busy <= 0 && this.at > 0.4 && this.step1 <= this.t) { this.talk('S3.theo.7'); this.windup(theo, 0.7); this.step1 = this.t + 2.6; } break;
      case 'send': if (!n && !flying) { if (this.balls.some((f) => theo.has.includes(f)) && theo.act === 'fall' || theo.has.length && theo.busy <= 0 || adam.has.length === 3) { if (this.at > 0.3 && theo.act !== 'fall') this.go('two'); } else if (theo.busy <= 0 && this.at > 6) this.go('two'); } else if (n && this.at > 2.5) this.once('S3.theo.8'); break;
      case 'two': if (n >= 2) { this.go('third'); break; } if (theo.act === 'fall') break; if (this.step1 <= this.t && !flying && n < 2) { const b = n ? (adam.has.length ? adam : theo) : theo.has.length ? theo : adam; if (b.busy <= 0 && this.windup(b, 0.5)) { this.step1 = this.t + 2.4; if (b === adam) this.once('S3.adam.7'); } } break;
      case 'third': if (this.step1 > 0) { this.step1 += dt; if (this.step1 > 0.9 && this.blink < 0.9) { this.go('blind'); this.talk('S3.theo.3'); } break; } if (n < 2) { if (this.at > 0.6) this.go('two'); break; } if (h.ev.some((e) => e.k === 'hit')) { this.step1 = 0.001; break; } if (!flying && this.at > 1.1) { const b = adam.has.length ? adam : theo; if (b.busy <= 0 && this.windup(b, 0.6)) this.once('S3.theo.9'); } break;
      case 'blind': if (!n) this.go('two'); break;
      case 'glass': if (this.at > 2.2 && !this.told.has('S3.adam.3')) { this.told.add('S3.adam.3'); this.talk('S3.adam.3', 'S3.theo.4'); } if (this.told.has('S3.adam.3') && quiet) this.go('let'); break;
      case 'let': { const f = this.balls.find((q) => this.held(q)); /* he strolls to where it will fly past his ear */ if (f) { const v = f.was, L = Math.hypot(v.x, v.z) || 1, u = { x: v.x / L, z: v.z / L }, q = { x: f.p.x + u.x * 3.1 + u.z * 0.42, z: f.p.z + u.z * 3.1 - u.x * 0.42 }, to = { x: Math.max(YARD[0] + 0.9, Math.min(YARD[1] - 0.9, q.x)), z: Math.max(YARD[2] + 0.9, Math.min(YARD[3] - 0.7, q.z)) }, d = D(to, theo); if (d > 0.15) { const y = h.you, s = Math.min(d, dt * 2.6); let dx = (to.x - theo.x) / d, dz = (to.z - theo.z) / d; /* round you, not through you */ const e = D(y, theo); if (e < 1.1 && (y.x - theo.x) * dx + (y.z - theo.z) * dz > 0) { const k = (theo.x - y.x) * dz - (theo.z - y.z) * dx > 0 ? 1 : -1; [dx, dz] = [((theo.x - y.x) / e) * 0.4 + dz * k * 0.9, ((theo.z - y.z) / e) * 0.4 - dx * k * 0.9]; } theo.x += dx * s; theo.z += dz * s; if (theo.act !== 'run') this.act(theo, 'run'); } else if (theo.act === 'run') this.act(theo, 'stand'); if (this.at > 2) this.once('S3.maia.2'); } else { if (!this.told.has('S3.adam.4')) { this.told.add('S3.adam.4'); this.talk('S3.adam.4'); } else if (quiet && this.at > 1.5) { this.cap = null; this.start(); } } break; }
      case 'game': { this.next -= dt; const m = this.caught, many = this.round < 1 ? (this.at < 6 ? 1 : 2) : 3; if (this.next <= 0 && flying + this.bros.filter((b) => b.wind > 0).length < many) { const f = this.bros.filter((b) => b.has.length && b.busy <= 0 && b.act !== 'run' && b.act !== 'fall'); if (f.length) { this.windup(f[Math.floor(this.rnd() * f.length)], Math.max(0.24, 0.45 - this.round * 0.05)); this.next = Math.max(0.3, 1.6 - this.round * 0.33 - Math.min(0.4, m * 0.01) - Math.min(0.5, this.run * 0.02)) * (0.8 + this.rnd() * 0.4) * (1 + Math.max(0, this.them - this.you) * 0.22); } } break; }
      case 'rest': if (this.asked && this.at > 0.8) { this.again++; this.start(); } break;
      case 'soup': if (theo.act === 'stand') this.act(theo, 'stir'); if (quiet && this.at > 2) this.go('end'); break;
      case 'end': break;
    }
  }
  private start() { this.go('game'); this.you = this.them = 0; this.last = null; this.next = 1.4; this.asked = false; }
}
