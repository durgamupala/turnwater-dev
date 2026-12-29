// The short battles of "An Inch": rules only. No picture, no clock of its own, no chance outside `rng`.
// Same seed + same commands = same battle, so it can be replayed, tested by computer players and, later, run on a server.
export const PLACES = 5, DT = 1 / 30;
export type Effect = 'smoke' | 'bell' | 'net' | 'ladder' | 'cart';
export interface Kind { id: string; hands: 1 | 2; flight: number; stay: number; effect?: Effect; melts?: number; settle?: number }
const F = Infinity;
export const KINDS: Record<string, Kind> = {
  ball: { id: 'ball', hands: 1, flight: 1.9, stay: 13 },
  bucket: { id: 'bucket', hands: 1, flight: 2.2, stay: 24 },
  door: { id: 'door', hands: 2, flight: 2.2, stay: 30 },
  cart: { id: 'cart', hands: 2, flight: 2.7, stay: 26, effect: 'cart' },
  net: { id: 'net', hands: 1, flight: 1.8, stay: 0, effect: 'net' },
  smoke: { id: 'smoke', hands: 1, flight: 1.8, stay: 0, effect: 'smoke' },
  bell: { id: 'bell', hands: 1, flight: 2, stay: 0, effect: 'bell' },
  ladder: { id: 'ladder', hands: 1, flight: 2.2, stay: 24, effect: 'ladder' },
  snowball: { id: 'snowball', hands: 1, flight: 1.5, stay: 9, melts: 2 },
  spoon: { id: 'spoon', hands: 1, flight: 1.5, stay: 24 },
  slipper: { id: 'slipper', hands: 1, flight: 1.8, stay: 32 },
  roll: { id: 'roll', hands: 1, flight: 2.1, stay: 40 },
  button: { id: 'button', hands: 1, flight: 2, stay: 24 },
  card: { id: 'card', hands: 1, flight: 2.6, stay: 12 },
  bowl: { id: 'bowl', hands: 1, flight: 2.4, stay: 13, settle: 0.7 },
};
export const EIGHT = ['ball', 'bucket', 'door', 'cart', 'net', 'smoke', 'bell', 'ladder'];

export type Ground = 'plain' | 'wheel' | 'rails' | 'lamp' | 'sway' | 'moon';
export interface BodySpec { name: string; lo?: number; hi?: number; start?: number; hands?: 1 | 2; speed?: number; ai?: Skill }
export interface SideSpec { bodies: BodySpec[]; deck: string[]; quicker?: number; refill?: number; noSlots?: boolean }
export interface Level { id: string; ground: Ground; time: number; sides: [SideSpec, SideSpec]; slow?: number; reach?: number; hold?: number; /** things lie this much shorter or longer */ stay?: number; /** a hand that closes on nothing doesn't get tired: practice and the very first battle */ mild?: boolean; /** s: before this a full side only loses its oldest thing, nobody wins yet */ spare?: number }
export interface Skill { react: number; miss: number; plan: number; think: number }

export interface Thing { id: number; kind: Kind; n: number; from: 0 | 1; caught: boolean; t: number; at: number }
export interface Hand { shut: boolean; /** pressed while tired: closes as soon as it can */ want?: boolean; t: number; rest: number; thing: Thing | null; grip: Thing | null }
export interface Body { spec: BodySpec; x: number; goal: number; hands: Hand[]; tied: number; slots: (Slot | null)[]; fill: number[] }
export interface Slot { thing: Thing; age: number }
export interface Block { kind: Kind; left: number; id: number }
export interface Fly { thing: Thing; to: 0 | 1; x0: number; x1: number; t: number; T: number }
export interface Side { spec: SideSpec; blocks: (Block | null)[]; bodies: Body[]; deck: string[]; smoke: number }
export interface Ev { e: string; side?: number; body?: number; place?: number; kind?: string; id?: number; n?: number; why?: string }
export type Cmd = { c: 'shut'; h: number } | { c: 'open'; h: number } | { c: 'walk'; to: number } | { c: 'send'; h: number; dir: number };

export function rngOf(seed: number) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

export const TUNE = { hold: 3, refill: 6, patience: 14, speedup: 0.92, cold: 1.3, push: 0.75, rest: 0.4, tired: 2, calm: 1, full: 0.45, minFlight: 0.6, reach: 1.15, near: 0.95, early: 1.15, walk: 2.6, tie: 2.2, smoke: 6, extra: 10, empty: 1.8, empties: 1, longest: 3 };

export class Duel {
  t = 0; sides: [Side, Side]; fly: Fly[] = []; rail: { kind: Kind; side: 0 | 1; place: number; left: number }[] = [];
  over = false; winner: 0 | 1 | -1 = -1; how = ''; ev: Ev[] = []; ids = 1; rng: () => number; extra = false; wheel = 0; wheelIn = 14;
  level: Level;
  constructor(level: Level, seed = 1) {
    this.level = level; this.rng = rngOf(seed);
    this.sides = level.sides.map((s) => ({ spec: s, blocks: Array(PLACES).fill(null), deck: [] as string[], smoke: 0,
      bodies: s.bodies.map((b) => ({ spec: b, x: b.start ?? 2, goal: b.start ?? 2, tied: 0, hands: Array.from({ length: b.hands ?? 2 }, () => ({ shut: false, t: 0, rest: 0, thing: null, grip: null })), slots: Array(b.hands ?? 2).fill(null), fill: Array.from({ length: b.hands ?? 2 }, (_, i) => 0.4 + i * 1.2) })) })) as [Side, Side];
  }
  free(s: number) { return this.sides[s].blocks.filter((b) => !b).length; }
  swayAt(t: number) { return this.level.ground === 'sway' ? Math.sin(t * 0.55) : 0; }
  /** where the lamp of the bridge shines (places 0..4) */
  lampAt(t: number) { return 2 + 2.2 * Math.sin(t * 0.5); }
  draw(s: Side, si: 0 | 1): Thing { if (!s.deck.length) { s.deck = [...s.spec.deck]; for (let i = s.deck.length - 1; i > 0; i--) { const j = Math.floor(this.rng() * (i + 1)); [s.deck[i], s.deck[j]] = [s.deck[j], s.deck[i]]; } } return { id: this.ids++, kind: KINDS[s.deck.pop()!], n: 0, from: si, caught: false, t: 0, at: 0 }; }

  cmd(si: 0 | 1, bi: number, c: Cmd) {
    if (this.over) return; const s = this.sides[si], b = s.bodies[bi]; if (!b) return;
    if (c.c === 'walk') { b.goal = Math.max(b.spec.lo ?? 0, Math.min(b.spec.hi ?? 4, c.to)); return; }
    const h = b.hands[c.h]; if (!h) return;
    if (c.c === 'shut') { if (h.shut) return; if (h.rest > 0) { h.want = true; return; } h.shut = true; h.t = 0; this.takeOwn(si, bi, c.h); }
    else if (c.c === 'open') { if (h.shut && !h.thing && !h.grip) this.nothing(si, bi, c.h); h.shut = false; h.want = false; h.grip = null; if (h.thing) this.drop(si, bi, c.h, 'open'); }
    else if (c.c === 'send' && h.thing) this.send(si, bi, c.h, c.dir);
  }
  /** the hand closed on nothing */ private nothing(si: number, bi: number, hi: number) { if (this.level.mild) return; const h = this.sides[si].bodies[bi].hands[hi]; h.rest = Math.max(h.rest, TUNE.empty); this.ev.push({ e: 'early', side: si, body: bi, n: hi }); }
  reach() { return this.level.reach ?? TUNE.reach; }
  coming(si: number, b: Body, within: number) { return this.fly.some((f) => f.to === si && f.T - f.t < within && Math.abs(b.x - f.x1) <= this.reach()); }
  private takeOwn(si: 0 | 1, bi: number, hi: number) {
    const b = this.sides[si].bodies[bi], h = b.hands[hi]; if (h.thing || !h.shut) return;
    if (this.coming(si, b, TUNE.early)) return;                       // the hand waits for what is coming
    const o = b.hands[1 - hi];
    if (o?.shut && !o.thing && o.grip) { this.grab(b, o.grip, 1 - hi); return; } // the other end of a heavy thing
    const sl = b.slots[hi]; if (!sl) return;
    if (sl.thing.kind.hands === 2) { if (b.hands.length < 2) return; h.grip = sl.thing; if (o?.shut && !o.thing) this.grab(b, sl.thing, hi); }
    else { h.thing = sl.thing; sl.thing.t = 0; sl.thing.caught = false; b.slots[hi] = null; b.fill[hi] = 99; this.ev.push({ e: 'take', side: si, body: bi, kind: h.thing.kind.id, id: h.thing.id }); }
  }
  private grab(b: Body, th: Thing, from: number) { th.t = 0; th.caught = false; for (const h of b.hands) { h.thing = th; h.grip = null; } b.slots[from] = null; b.fill[from] = 99; th.at = from; this.ev.push({ e: 'take', kind: th.kind.id, id: th.id, side: th.from, body: 0 }); }
  private clear(b: Body, th: Thing, rest = 0) { b.hands.forEach((h, i) => { if (h.thing === th) { h.thing = null; h.rest = rest; h.shut = false; if (b.fill[i] > 50) b.fill[i] = this.refill(b); } }); b.fill.forEach((f, i) => { if (f > 50 && !b.hands.some((h) => h.thing && !h.thing.caught)) b.fill[i] = this.refill(b); }); }
  private refill(b: Body) { const s = this.sides.find((q) => q.bodies.includes(b))!; return (s.spec.refill ?? TUNE.refill) * s.bodies.length; }

  /** the hand opens: a caught thing flies on, your own thing drops back where it lay */
  private drop(si: 0 | 1, bi: number, hi: number, why: 'open' | 'long' | 'bell') {
    const b = this.sides[si].bodies[bi], th = b.hands[hi].thing!; const from = b.hands.length > 1 && th.kind.hands === 2 ? th.at : hi;
    this.clear(b, th);
    if (!th.caught && why !== 'long') { b.slots[from] = { thing: th, age: 0 }; b.fill[from] = 0; return; }
    if (th.kind.melts) { this.ev.push({ e: 'melt', side: si, id: th.id }); return; }
    this.land(si, th.caught && why === 'open' ? th.at : Math.round(b.x), th, why);
  }
  private send(si: 0 | 1, bi: number, hi: number, dir: number) {
    const s = this.sides[si], b = s.bodies[bi], th = b.hands[hi].thing!;
    if (th.kind.settle && th.caught && th.t < th.kind.settle) { this.clear(b, th); this.ev.push({ e: 'spill', side: si, id: th.id }); this.land(si, Math.round(b.x), th, 'spill'); return; }
    this.clear(b, th, TUNE.tired + (TUNE.rest - TUNE.tired) * Math.min(1, th.t / TUNE.calm));
    const to = (1 - si) as 0 | 1, place = Math.max(0, Math.min(4, Math.round(b.x) + dir));
    if (th.kind.effect === 'ladder') { // a lever: throws the nearest thing on your own side back over
      let bi2 = -1, bd = 9; s.blocks.forEach((q, i) => { const d = Math.abs(i - b.x); if (q && d < bd) { bd = d; bi2 = i; } });
      if (bi2 >= 0) { const q = s.blocks[bi2]!; s.blocks[bi2] = null; if (q.kind.effect === 'cart') s.blocks.forEach((z, i) => { if (z && z.id === q.id) s.blocks[i] = null; });
        this.ev.push({ e: 'lever', side: si, place: bi2, kind: q.kind.id, id: q.id }); this.launch(si, to, bi2, place, { id: q.id, kind: q.kind, n: th.n, from: si, caught: false, t: 0, at: 0 }); return; }
    }
    this.launch(si, to, b.x, place, th);
  }
  private launch(si: 0 | 1, to: 0 | 1, x0: number, place: number, th: Thing) {
    const q = this.sides[si].spec.quicker ?? 1; if (th.caught) th.n += q;
    const T = Math.max(TUNE.minFlight, th.kind.flight * (this.level.slow ?? 1) * Math.pow(TUNE.speedup, th.n) * (TUNE.cold - TUNE.push * Math.min(1, th.t / (TUNE.full * (th.kind.melts ?? this.level.hold ?? TUNE.hold)))));
    let x1 = place; if (this.level.ground === 'sway') { const w = this.swayAt(this.t + T); if (Math.abs(w) > 0.55) x1 = Math.max(0, Math.min(4, place + Math.sign(w))); }
    this.fly.push({ thing: th, to, x0, x1, t: 0, T }); this.ev.push({ e: 'send', side: si, place: x1, kind: th.kind.id, id: th.id, n: th.n });
  }
  private land(si: 0 | 1, place: number, th: { id: number; kind: Kind }, why: string) {
    const s = this.sides[si], k = th.kind; place = Math.max(0, Math.min(4, place));
    this.ev.push({ e: 'land', side: si, place, kind: k.id, id: th.id, why });
    if (k.effect === 'smoke') { s.smoke = TUNE.smoke; return; }
    if (k.effect === 'net') { for (const b of s.bodies) if (Math.abs(b.x - place) < 1.1) { b.tied = TUNE.tie; this.ev.push({ e: 'tied', side: si }); } return; }
    if (k.effect === 'bell') { s.bodies.forEach((b, bi) => b.hands.forEach((h, hi) => { if (h.thing) { this.ev.push({ e: 'fright', side: si }); this.drop(si, bi, hi, 'bell'); } h.shut = false; h.grip = null; })); return; }
    if (this.level.ground === 'rails' && why === 'miss' && (place === 0 || place === 4) && !k.hands) return;
    const spot = this.spot(s, place); if (spot < 0) return;
    if (this.level.ground === 'rails' && why === 'miss' && (place === 0 || place === 4) && this.rail.length < 3 && this.rng() < 0.99 && !(th as Thing).at) { this.rail.push({ kind: k, side: (1 - si) as 0 | 1, place: 4 - place, left: 6 }); this.ev.push({ e: 'rail', side: si, place }); }
    s.blocks[spot] = { kind: k, left: k.stay * (this.level.stay ?? 1), id: th.id };
    if (k.effect === 'cart') { const n = [spot + 1, spot - 1].filter((p) => p >= 0 && p < 5 && !s.blocks[p]).sort((a, b) => Math.abs(a - 2) - Math.abs(b - 2))[0]; if (n !== undefined) s.blocks[n] = { kind: k, left: k.stay * (this.level.stay ?? 1), id: th.id }; }
    if (!s.blocks.includes(null) && this.t < (this.level.spare ?? 0)) { const old = s.blocks.reduce((m, b, i) => (b!.left < s.blocks[m]!.left && b!.id !== th.id ? i : m), spot === 0 ? 1 : 0); s.blocks[old] = null; }
    this.shove(s);
    if (!s.blocks.includes(null)) this.end((1 - si) as 0 | 1, 'full'); else if (this.extra) this.end((1 - si) as 0 | 1, 'extra');
  }
  private spot(s: Side, p: number) { if (!s.blocks[p]) return p; const n = [p - 1, p + 1].filter((q) => q >= 0 && q < 5 && !s.blocks[q]); return n.length ? n[Math.floor(this.rng() * n.length)] : -1; }
  /** nobody stands where a thing lies */
  stand(s: Side, b: Body, want: number) { let best = -1, bd = 9; for (let p = b.spec.lo ?? 0; p <= (b.spec.hi ?? 4); p++) if (!s.blocks[p]) { const d = Math.abs(p - want) + Math.abs(p - b.x) * 0.01; if (d < bd) { bd = d; best = p; } } return best < 0 ? Math.round(b.x) : best; }
  private shove(s: Side) { for (const b of s.bodies) if (s.blocks[Math.round(b.x)]) b.goal = this.stand(s, b, b.x); }
  private end(w: 0 | 1 | -1, how: string) { if (this.over) return; this.over = true; this.winner = w; this.how = how; this.ev.push({ e: 'end', side: w }); }

  /** practice: the other side throws exactly this */
  serve(si: 0 | 1, place: number, kind: string, T?: number) { const th: Thing = { id: this.ids++, kind: KINDS[kind], n: 0, from: si, caught: false, t: 0, at: 0 }; this.fly.push({ thing: th, to: (1 - si) as 0 | 1, x0: this.sides[si].bodies[0].x, x1: place, t: 0, T: T ?? th.kind.flight }); this.ev.push({ e: 'send', side: si, place, kind, id: th.id, n: 0 }); }
  step() {
    if (this.over) return; const dt = DT; this.t += dt; const hold = this.level.hold ?? TUNE.hold;
    for (const si of [0, 1] as const) { const s = this.sides[si]; s.smoke = Math.max(0, s.smoke - dt);
      s.blocks.forEach((b, i) => { if (b) { b.left -= dt; if (b.left <= 0) { s.blocks[i] = null; this.ev.push({ e: 'gone', side: si, place: i, id: b.id }); } } });
      s.bodies.forEach((b, bi) => {
        b.tied = Math.max(0, b.tied - dt);
        if (!b.tied) { const g = this.stand(s, b, b.goal), v = (b.spec.speed ?? TUNE.walk) * dt; b.x += Math.max(-v, Math.min(v, g - b.x)); }
        b.hands.forEach((h) => { h.rest = Math.max(0, h.rest - dt); if (h.shut && !h.thing) { h.t += dt; if (h.t > (this.level.mild ? 2.6 : TUNE.empties) && !h.grip) { h.shut = false; this.nothing(si, bi, b.hands.indexOf(h)); } } });
        b.hands.forEach((h, hi) => { if (h.want && h.rest <= 0) { h.want = false; if (!h.shut && !h.thing) { h.shut = true; h.t = 0; this.takeOwn(si, bi, hi); } } });
        // both thumbs are down and a heavy thing lies ready: it comes up, whichever thumb was first
        if (b.hands.length === 2 && b.hands.every((h) => h.shut && !h.thing) && !this.coming(si, b, TUNE.early)) { const i = b.slots.findIndex((q) => q?.thing.kind.hands === 2); if (i >= 0) this.grab(b, b.slots[i]!.thing, i); }
        // nobody stands there empty for long
        if (b.fill.every((f, i) => f > TUNE.longest * s.bodies.length && f < 50 && !b.slots[i] && !b.hands[i].thing)) { const i = b.fill.indexOf(Math.min(...b.fill)); b.fill[i] = TUNE.longest * s.bodies.length; }
        const done = new Set<Thing>();
        b.hands.forEach((h, hi) => { const th = h.thing; if (!th || done.has(th)) return; done.add(th); th.t += dt; if (th.t >= (th.kind.melts ?? hold)) this.drop(si, bi, hi, 'long'); });
        b.slots.forEach((sl, i) => {
          if (sl) { sl.age += dt; if (sl.age > TUNE.patience && !s.spec.noSlots) { b.slots[i] = null; b.fill[i] = this.refill(b); b.hands.forEach((h) => { if (h.grip === sl.thing) { h.grip = null; h.shut = false; } }); this.land(si, Math.round(b.x), sl.thing, 'late'); } }
          else if (b.fill[i] < 50) { b.fill[i] -= dt; if (b.fill[i] <= 0) { b.slots[i] = { thing: this.draw(s, si), age: 0 }; b.fill[i] = 0; } } });
      }); if (this.over) return; }
    // nets meet things in the air
    for (const f of this.fly) if (f.thing.kind.effect === 'net') for (const g of this.fly) if (g !== f && g.to !== f.to && f.T > 0 && g.T > 0) { const a = f.t / f.T, c = 1 - g.t / g.T; if (Math.abs(a - c) < 0.06 && Math.abs(xOf(f) - xOf(g)) < 0.7) { f.T = g.T = -1; this.ev.push({ e: 'tangle', kind: g.thing.kind.id, id: g.thing.id }); } }
    this.fly = this.fly.filter((f) => f.T > 0);
    for (const f of [...this.fly]) { f.t += dt; const left = f.T - f.t, s = this.sides[f.to]; let got = false;
      if (left < TUNE.near) s.bodies.forEach((b, bi) => { if (got || Math.abs(b.x - f.x1) > this.reach()) return; const e = b.hands.filter((h) => h.shut && !h.thing && !h.grip);
        if (e.length < f.thing.kind.hands) return; if (left > 0.32 && f.T > 0.7) return; got = true; const th = f.thing; th.caught = true; th.t = 0; th.at = f.x1; e.slice(0, th.kind.hands).forEach((h) => (h.thing = th)); this.ev.push({ e: 'catch', side: f.to, body: bi, kind: th.kind.id, id: th.id, n: th.n }); });
      if (!got && left < 0.2 && f.thing.kind.hands === 1) for (const b of s.bodies) if (b.hands[0].thing?.kind.id === 'door' && Math.abs(b.x - f.x1) < 0.7) { this.fly.splice(this.fly.indexOf(f), 1); this.ev.push({ e: 'shield', side: f.to, place: f.x1, kind: f.thing.kind.id, id: f.thing.id }); got = true; break; }
      if (got && !this.fly.includes(f)) continue;
      if (got) this.fly.splice(this.fly.indexOf(f), 1);
      else if (left <= 0) { this.fly.splice(this.fly.indexOf(f), 1); f.thing.at = 0; this.land(f.to, f.x1, f.thing, 'miss'); if (this.over) return; } }
    for (const r of [...this.rail]) { r.left -= dt; if (r.left <= 0) { this.rail.splice(this.rail.indexOf(r), 1); this.fly.push({ thing: { id: this.ids++, kind: r.kind, n: 0, from: (1 - r.side) as 0 | 1, caught: false, t: 0, at: 1 }, to: r.side, x0: r.place, x1: r.place, t: 0, T: 2.2 }); this.ev.push({ e: 'round', side: r.side, place: r.place, kind: r.kind.id }); } }
    if (this.level.ground === 'wheel') { this.wheelIn -= dt; if (this.wheelIn <= 0) { this.wheelIn = 11; for (const s of this.sides) { const b = s.blocks[this.wheel]; if (b) { s.blocks[this.wheel] = null; this.ev.push({ e: 'wheel', side: this.sides.indexOf(s), place: this.wheel, id: b.id }); } } this.wheel = (this.wheel + 1) % 5; } }
    if (this.t >= this.level.time) { const a = this.free(0), b = this.free(1); if (!this.extra) { if (a !== b) this.end(a > b ? 0 : 1, 'time'); else { this.extra = true; this.ev.push({ e: 'extra' }); } } else if (this.t >= this.level.time + TUNE.extra) this.end(-1, 'even'); }
  }
}
export function xOf(f: Fly) { const a = Math.min(1, f.t / f.T); return f.x0 + (f.x1 - f.x0) * a; }
