import type { Kit } from '../missions';
import type { Part } from '../part';
import type { Foe, P3, Sim } from '../sim';
import { Late, type Kind } from '../late/late';
import { num } from '../hud';
import { Flow } from './flow';
import { build, type Built, floorY, foot, FH, type Gap, GAPS, head, HZ, inside, inStairs, level, LIFT, type Room, ROOMS, RZ, type Slide, SLIDES, TOPY, X } from './plan';
/* THE INN, what all parts share: shutters and doors that hold for a while, salt that stops them, bells, the fog that rises, the lift, sixty travellers and the man who runs the house. No picture here.
   The Late come over the fog as if it were ground. Nobody who is pulled away is dead: the innkeeper brings them back, wet and cold. Nobody asks him how. */
export const hyp = Math.hypot, P = (x: number, y: number, z: number): P3 => ({ x, y, z }), wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
export interface Leaf { g: Gap; hp: number; of: number; up: boolean; /** just struck, 0..1 */ hit: number; bars: number; /** its bell shakes, seconds */ ring: number }
export interface Door { d: Slide; shut: boolean; hp: number; hit: number; /** 0 shut, 1 open, for the look */ k: number }
/** a line of salt */ export interface Line { id: string; x: number; y: number; z: number; hx: number; hz: number; left: number; name: string }
export interface Guest { f: Foe; n: number; room: Room | null; st: 'stand' | 'follow' | 'go' | 'wait'; to: P3; spot: P3; t: number; led: number; clip: string }
export type From = string;
interface Coming { t: number; kind: Kind; from: From; to?: P3 }
export interface Keep { taken: number; lost: number; salt: number; boards: number; ammo: number; pool: number; told: '' | 'told' | 'asked' | 'kept'; clues: string[]; lines: [string, number][]; shake: string[]; keys: number; use: string }
const COAT = [0x6b5a48, 0x4a5340, 0x5b4a3a, 0x6a6f5c, 0x7a6d5a, 0x4c4a55, 0x584038, 0x3f4f58];
export class Inn {
  late: Late; built!: Built; flow!: Flow; leaves: Record<string, Leaf> = {}; doors: Record<string, Door> = {}; lines: Line[] = []; guests: Guest[] = []; keeper!: Foe; t = 0; keep: Keep = Inn.fresh();
  fogY = -1; fogTo = -1; fogV = 0.4; /** how thick the air is outside, for the look */ lift = { y: floorY(0), to: 0, on: false, sink: 0, stuck: false }; coming: Coming[] = []; pouch = 3; full = false; /** wet prints he leaves */ prints: { x: number; y: number; z: number; yaw: number; t: number; l: number }[] = []; private printAt = P(0, 0, 0);
  /** where the innkeeper goes, and what he does there */ duty: { at: P3; yaw?: number; clip?: string; s?: number; stay?: number }[] = []; dutyT = 0; /** he goes to and fro along his list */ round = false; tray = false; lamp = false; dawn = 0; said = new Set<string>(); bell = 0; private skip = false; dust: { p: P3; n: number }[] = [];
  /** called every step until it answers true */ later: (() => boolean) | null = null;
  static fresh(): Keep { return { taken: 0, lost: 0, salt: 3, boards: 4, ammo: 10, pool: 40, told: '', clues: [], lines: [], shake: [], keys: 0, use: '' }; }
  constructor(public S: Sim, public k: Kit) {
    this.late = new Late(S, { folk: 1.2, way: (f, to) => this.way(f, to), stops: (f, dt) => this.stops(f, dt), free: (f) => f.y > 1 && !inside(f.x, f.z) && Math.abs(f.z) > HZ + 1.2, taken: (p) => this.taken(p) });
  }
  put() {
    const S = this.S; this.built = build(S.solids); for (const g of GAPS) this.leaves[g.id] = { g, hp: 70, of: 70, up: true, hit: 0, bars: 0, ring: 0 }; for (const d of SLIDES) this.doors[d.id] = { d, shut: false, hp: 0, hit: 0, k: 1 };
    this.flow = new Flow(S.solids); for (const s of Object.values(this.built.gap)) s.off = true; this.flow.look(); for (const s of Object.values(this.built.gap)) s.off = false;
  }
  once(k: string) { if (this.said.has(k)) return false; this.said.add(k); return true; }
  snd(s: string, n = 1, p?: P3) { this.S.ev.push({ k: 'sound', s, n, p }); }
  // ---------- a part begins ----------
  begin(at: P3, yaw: number, o: { fog?: number; open?: string[]; broken?: number; lift?: number; pool?: number; hp?: number } = {}) {
    const S = this.S, k = this.keep; this.skip = S.fails >= 3; this.late.clear(); Object.assign(this.late.o, { hunt: true, ears: 1, home: undefined, strong: 1, most: 3, folk: 1.2 }); S.foes = []; S.pals = []; S.shots = []; S.busy = null; this.guests = []; this.coming = []; this.said.clear(); this.duty = []; this.round = false; this.tray = this.lamp = false; this.t = 0; this.full = false; this.dawn = 0; this.bell = 0; this.prints = [];
    k.pool = Math.max(k.pool, o.pool ?? 30); Object.assign(S.you, { ...at, yaw, pitch: 0, gun: 'rifle', ammo: Math.max(k.ammo, 6), full: false, load: 0, cool: 0, vy: 0, god: 1.2, hp: 100 }); S.pool = k.pool; S.unseen = false; S.lead = null; S.hint = ''; S.spin = 0; this.pouch = Math.max(k.salt, 2);
    this.fogY = this.fogTo = o.fog ?? -1; this.flow.fog = this.fogLevel();
    for (const l of Object.values(this.leaves)) { const gone = l.g.k < (o.broken ?? 0) || !!o.open?.includes(l.g.id); Object.assign(l, { hp: o.hp ?? 70, of: o.hp ?? 70, up: !gone, hit: 0, bars: 0, ring: 0 }); this.built.gap[l.g.id].off = gone; }
    for (const d of Object.values(this.doors)) { this.slide(d, false); d.k = 1; } this.lines = k.lines.map(([id, n]) => ({ ...this.place(id)!, left: n })); this.cage(floorY(o.lift ?? 0)); this.lift = { y: floorY(o.lift ?? 0), to: o.lift ?? 0, on: false, sink: 0, stuck: false }; this.gates();
    const p = P(X, floorY(0), -4.55); this.keeper = S.foe('part', p.x, p.y, p.z, 'yield', { side: 0, bare: true, folk: true, own: 'safe', dress: { kin: 0, coat: 0x5a4c3c, gear: 0xb8ad96, scale: 1.0 }, yaw: 0, s: 1.5 }); this.keeper.mind = (f, dt) => this.serve(f, dt);
  }
  save(more: Partial<Keep> = {}) { const S = this.S; Object.assign(this.keep, { salt: this.pouch, ammo: S.you.ammo, pool: S.pool ?? 0, lines: this.lines.filter((l) => l.left > 0).map((l) => [l.id, l.left] as [string, number]), ...more }); }
  go(p: string, more: Partial<Keep> = {}) { this.save(more); this.S.fails = 0; this.S.start(p as Parameters<Sim['start']>[0]); }
  /** every part goes through this */
  part(next: string | null, p: Omit<Part, 'blast'>): Part { return { hurt: 1, ...p, step: (S, dt, i) => { if (this.skip && next) { /* the third time in one place it goes on */ this.skip = false; this.go(next); return; } this.common(dt); p.step(S, dt, i); this.hands(); if (this.later?.()) this.later = null; }, end: (S) => { S.busy = null; S.you.full = false; S.lead = null; S.spin = 0; p.end?.(S); } }; }
  // ---------- every step ----------
  common(dt: number) {
    const S = this.S; this.t += dt; this.flow.tick(dt); this.late.step(dt); this.over(); const v = this.fogTo - this.fogY; this.fogY += Math.sign(v) * Math.min(Math.abs(v), this.fogV * dt); this.flow.fog = this.fogLevel(); this.bell = Math.max(0, this.bell - dt); this.dawn = Math.min(1, this.dawn);
    for (const l of Object.values(this.leaves)) { l.hit = Math.max(0, l.hit - dt * 4); l.ring = Math.max(0, l.ring - dt); } for (const d of Object.values(this.doors)) { d.hit = Math.max(0, d.hit - dt * 4); d.k += Math.sign((d.shut ? 0 : 1) - d.k) * Math.min(Math.abs((d.shut ? 0 : 1) - d.k), dt * 2.2); }
    for (let i = this.coming.length - 1; i >= 0; i--) if ((this.coming[i].t -= dt) <= 0) { const c = this.coming[i]; if (this.late.all.length > 44) { c.t = 1; continue; } this.coming.splice(i, 1); this.spawn(c.kind, c.from, c.to); }
    this.salted(); this.people(dt); this.ride(dt); /* what lies under the fog is lost to him: hands from all sides */ const y = S.you; if (this.fogY > y.y + 0.9 && inside(y.x, y.z) && !this.lamp && !S.dead) { if (this.once('under')) S.say('Out of the fog! Up!'); S.hurt(dt * 16, P(y.x, y.y, y.z)); } if (!inside(y.x, y.z) && S.phase !== 'p_14_road' && !this.dawn && !S.dead) { /* nobody who steps out onto the fog stands on it */ if (this.once('out')) S.say('The fog carries them. It doesn’t carry you.'); S.hurt(dt * 70, P(y.x, y.y, y.z)); }
  }
  fogLevel() { let n = 0; for (let k = 1; k < 4; k++) if (this.fogY >= floorY(k) - 0.5) n = k; return n; }
  /** they stand on the fog */ private over() { for (const f of this.late.all) if (!inside(f.x, f.z)) { const k = f.own && /^\d/.test(f.own) ? Number(f.own[0]) : 0; if (k) f.y = floorY(k) + 0.3; else f.y = Math.max(0, f.y); } }
  // ---------- their way ----------
  way(f: Foe, to: P3) { const g = this.leaves[f.own ?? '']; if (!inside(f.x, f.z)) { if (!g) return this.flow.next(f, to, true); /* first before the opening, then through it, one after the other */ const e = g.g, o = (f.z - e.z) * e.s, lane = (f.seed - 0.5) * Math.max(0, e.w - 0.8); if (Math.abs(f.x - e.x - lane) > 0.16 && o < 1.6 + Math.abs(f.x - e.x - lane) * 0.4) return { x: f.x + Math.sign(e.x + lane - f.x) * 0.6, z: f.z + (o < 0.75 ? e.s * 0.5 : 0) }; if (o > 0.9 && this.late.all.some((q) => q !== f && q.own === f.own && Math.abs(q.x - f.x) < 0.5 && (f.z - q.z) * e.s > 0 && (f.z - q.z) * e.s < 0.7)) return { x: f.x, z: f.z + e.s * 0.001 }; return { x: e.x + lane, z: f.z - e.s * 0.7 }; } return this.flow.next(f, to, true); }
  private stops(f: Foe, dt: number): P3 | null {
    const k = f.late!.kind === 'heavy' ? 5 : f.late!.legs ? 1.7 : 0.6, R = this.S.R, thump = (p: P3) => { if (f.late!.next < 0) { f.late!.next = 0.5 + R() * 0.5; this.snd(R() < 0.6 ? 'knock' : 'wood', k > 3 ? 1 : 0.5, p); return true; } return false; };
    const l = this.leaves[f.own ?? '']; if (l?.up && !inside(f.x, f.z) || l?.up && (f.z - l.g.z) * l.g.s > 0) { const o = (f.z - l.g.z) * l.g.s; if (o < 0.8 && Math.abs(f.x - l.g.x) < l.g.w / 2) { l.hp -= k * dt * 2; const p = P(f.x, l.g.y0 + 1.1, l.g.z); if (thump(p)) l.hit = 1; if (l.hp <= 0) this.burst(l); return p; } }
    for (const d of Object.values(this.doors)) if (d.shut && Math.abs(f.y - floorY(d.d.k)) < 0.6 && Math.abs(f.x - d.d.x) < 0.75 && Math.abs(f.z - d.d.z) < 0.85) { const t = f.late!.to; if (!t || Math.sign(t.z - d.d.z) === Math.sign(f.z - d.d.z) && Math.abs(t.z - d.d.z) > 0.9) continue; d.hp -= k * dt * 2; const p = P(f.x, floorY(d.d.k) + 1.2, d.d.z); if (thump(p)) d.hit = 1; if (d.hp <= 0) { this.slide(d, false); this.dust.push({ p, n: 5 }); this.S.ev.push({ k: 'dust', p, n: 6 }); this.snd('crack', 1, p); this.S.say(`The door of ${d.d.room.name} is open!`); } return p; }
    return null;
  }
  burst(l: Leaf) { const S = this.S, p = P(l.g.x, l.g.y0 + 1.1, l.g.z); l.up = false; l.hp = 0; l.bars = 0; this.built.gap[l.g.id].off = true; S.ev.push({ k: 'dust', p, n: 8 }, { k: 'shake', n: 0.8 }); this.snd('glass', 1, p); this.snd('wood', 1, p); for (const f of this.late.all) if (f.own === l.g.id) this.late.stun(f, 0.2 + S.R() * 0.4); }
  /** a room's door slides shut, or open; never into anybody */ slide(d: Door, shut: boolean) { const s = this.built.slide[d.d.id]; if (d.shut === shut && s.x === d.d.x + (shut ? 0 : 1.3)) return true; if (shut && [...this.S.foes, ...this.S.pals, this.S.you].some((f) => Math.abs(f.y - floorY(d.d.k)) < 1 && Math.abs(f.z - d.d.z - d.d.s * 0.14) < 0.36 && Math.abs(f.x - d.d.x) < 0.95)) return false; d.shut = shut; d.hp = shut ? 90 : 0; this.S.solids.remove(s); s.x = d.d.x + (shut ? 0 : 1.3); this.S.solids.add(s); return true; }
  // ---------- they come ----------
  /** from: a gap's id, 'w2' / 'e2' the stairs up to floor 2, 'well', 'roof', 'yard' */
  spawn(kind: Kind, from: From, to?: P3): Foe | null {
    const S = this.S, R = S.R, L = this.late, y = S.you, l = this.leaves[from]; let f: Foe;
    if (l) { const g = l.g, x = g.x + (R() - 0.5) * 4.5, z = g.z + g.s * (g.k ? 4.5 + R() * 3.5 : 5 + R() * 4); f = L.add(kind, x, g.k ? floorY(g.k) + 0.3 : 0, z, { to: to ?? P(g.x, floorY(g.k), g.z - g.s * 1.5), yaw: g.s > 0 ? Math.PI : 0 }); f.own = from; }
    else if (/^[we]\d/.test(from)) { const side = from[0] === 'w' ? -1 : 1, k = Number(from[1]), a = foot(side, k - 1); f = L.add(kind, a.x + (R() - 0.5) * 0.7, a.y, a.z - side * R() * 0.8, { to: to ?? head(side, k - 1), yaw: side < 0 ? Math.PI : 0 }); f.own = from; }
    else if (from === 'well') { const a = R() * 2 - 0.3; f = L.add(kind, X + 4.25 + Math.sin(a) * 1.05, 1.25, -8.9 + Math.cos(a) * 1.05, { to: { ...y }, yaw: a }); f.late!.doing = 'drop'; f.late!.v.y = 1.2; f.late!.stun = 0; this.snd('splash', 1, P(X + 4.25, 1, -8.9)); f.own = 'well'; }
    else if (from === 'roof') { const s = R() < 0.5 ? -1 : 1, q = R() < 0.6; f = L.add('hang', q ? X + (R() - 0.5) * 9 : X + s * (5.8 + R() * 1.4), TOPY, q ? s * (3.7 + R() * 0.9) : (R() - 0.5) * 5, {}); f.own = 'roof'; }
    else { const a = (R() - 0.5) * 1.9, r = 15 + R() * 3; f = L.add(kind, Math.max(X - 21, Math.min(X + 21, X + Math.sin(a) * r * 1.2)), 0, Math.min(34.5, 16 + Math.cos(a) * r), { to: { ...y } }); f.own = 'yard'; }
    return f;
  }
  send(list: Kind[], from: From, first = 0, gap = 1.1, to?: P3) { list.forEach((kind, i) => this.coming.push({ t: first + i * gap + this.S.R() * 0.4, kind, from, to })); }
  /** somewhere a shutter shakes: a bell on the board */ ring(id: string, s = 6) { const l = this.leaves[id]; if (l) l.ring = s; this.bell = s; this.snd('bell', 0.55); }
  mix(n: number, hard = 0): Kind[] { const R = this.S.R; return Array.from({ length: n }, () => { const r = R(); return r < 0.08 + hard * 0.06 ? 'heavy' : r < 0.22 + hard * 0.1 ? 'quick' : r < 0.3 + hard * 0.12 ? 'helmet' : r < 0.36 + hard * 0.12 ? 'caller' : 'slow'; }); }
  // ---------- salt ----------
  /** where a line can be poured */ place(id: string): Line | null { const l = this.leaves[id]; if (l) { const g = l.g; return { id, x: g.x, y: floorY(g.k), z: g.z - g.s * 0.62, hx: 0.72, hz: 0.1, left: 0, name: g.name }; } if (/^[we]\d/.test(id)) { const side = id[0] === 'w' ? -1 : 1, h = head(side, Number(id[1]) - 1); return { id, x: h.x, y: h.y, z: side * 2.95, hx: 0.8, hz: 0.1, left: 0, name: side < 0 ? 'west stairs' : 'east stairs' }; } return null; }
  pour(id: string, n = 9) { const old = this.lines.find((l) => l.id === id); if (old) old.left = Math.max(old.left, n); else this.lines.push({ ...this.place(id)!, left: n }); this.snd('earth', 0.4); }
  /** salt drinks them */ melt(f: Foe, n = 200) { f.hp -= n; if (f.hp <= 0) this.S.kill(f, P(0, 0, 0.1), 0.1, 0, false); else this.late.stun(f, 1.2); this.snd('drip', 0.8, P(f.x, f.y, f.z)); }
  private salted() { for (const l of this.lines) if (l.left > 0) for (const f of [...this.late.all]) { if (Math.abs(f.y - l.y) > 0.5 || Math.abs(f.x - l.x) > l.hx || Math.abs(f.z - l.z) > 0.34 || (f as { salt?: string }).salt === l.id) continue; (f as { salt?: string }).salt = l.id; l.left--; this.melt(f); if (l.left <= 0) { this.S.say(`The salt is wet through: ${l.name}.`); break; } } }
  throwSalt() { const S = this.S, y = S.you; if (this.pouch <= 0) return; this.pouch--; let n = 0; for (const f of [...this.late.all]) { const x = f.x - y.x, z = f.z - y.z, d = hyp(x, z); if (d < 2.7 && Math.abs(f.y - y.y) < 1.2 && (d < 1.5 || (x * Math.sin(y.yaw) + z * Math.cos(y.yaw)) / d > 0.3)) { this.melt(f, 170); n++; } } S.ev.push({ k: 'swing' }, { k: 'dust', p: P(y.x + Math.sin(y.yaw), y.y + 1.2, y.z + Math.cos(y.yaw)), n: 3 }); this.snd('earth', 0.6); if (n && this.once('saltworks')) S.say('Salt drinks them.'); }
  /** with one of them before him there are only two things to do */ private hands() { const S = this.S; const close = S.foeNear(2.1); if (this.pouch > 0 && (this.late.on.length || close?.late) && !S.dead && !S.part?.bare) { S.offers = [{ s: `THROW SALT  ${this.pouch}`, go: () => this.throwSalt() }]; return; } if (close || S.busy) S.offers = S.offers.filter((o) => /^(UP|DOWN)$/.test(o.s)); }
  // ---------- the lift ----------
  cage(y: number) { const [f, ...s] = this.built.cage; f.y1 = y; f.y0 = y - (y < 0.5 ? 0.3 : 0.14); for (const q of s) { q.y0 = y; q.y1 = y + 1.05; } }
  gates() { const L = this.lift; this.built.gate.forEach((g, k) => { g.off = L.on ? false : Math.abs(L.y - floorY(k)) < 0.03 && !L.sink; }); }
  inCage() { const y = this.S.you; return Math.abs(y.x - LIFT.x) < LIFT.hx && Math.abs(y.z - LIFT.z) < LIFT.hz + 0.05 && Math.abs(y.y - this.lift.y) < 0.6; }
  private ride(dt: number) { const L = this.lift, S = this.S, y = S.you, on = this.inCage(), was = L.y, to = floorY(L.to); if (L.sink > 0) L.y = Math.max(floorY(0), L.y - L.sink * dt); else if (Math.abs(to - L.y) > 0.001) L.y += Math.sign(to - L.y) * Math.min(Math.abs(to - L.y), 1.9 * dt); if (L.y !== was) { this.cage(L.y); if (on) { y.y = L.y; y.vy = 0; y.air = 0; y.peak = L.y; } if (Math.floor(L.y * 1.6) !== Math.floor(was * 1.6)) this.snd('metal', 0.35, P(LIFT.x, L.y + 2.4, LIFT.z)); } this.gates(); }
  // ---------- the travellers ----------
  /** free places in a room */
  spots(r: Room, n: number): P3[] { const l: P3[] = [], y = floorY(r.k); for (const d of [0.62, 0.5]) { l.length = 0; for (let z = 6.0; z < 9.7; z += d) for (let x = -2.5; x < 2.6; x += d) { const p = P(r.x + x, y, r.s * z); if (l.length < n && !this.S.solids.touches(p.x, p.z, y, 0.27)) l.push(p); } if (l.length >= n) break; } return l; }
  guest(p: P3, room: Room | null, more: Partial<Guest> = {}): Guest { const n = this.guests.length, R = this.S.R, f = this.S.foe('part', p.x, p.y, p.z, 'yield', { side: 0, bare: true, folk: true, dress: { coat: COAT[n % 8], gear: [0x9a8a6c, 0x7c7466, 0xa39a86][n % 3], scale: 0.93 + ((n * 0.618) % 1) * 0.12, ...(n % 9 === 2 ? { kin: 1 + (n % 4) } : {}) }, yaw: R() * 6.28, s: 2.7 + R() * 0.7 }), g: Guest = { f, n, room, st: 'stand', to: p, spot: p, t: R() * 5, led: 0, clip: ['IdleA', 'IdleB', 'Stand', 'IdleC', 'Stand'][n % 5], ...more }; f.mind = (q, dt) => this.trot(g, q, dt); this.guests.push(g); return g; }
  /** so many of them into these rooms */ settle(ids: string[], each: number) { for (const id of ids) { const r = ROOMS.find((q) => q.id === id)!; for (const p of this.spots(r, each)) this.guest(p, r); } }
  /** the last night's order: two middle rooms and the two long galleries */ crowd3() { this.settle(['3N1', '3S1'], 16); for (const s of [-1, 1]) for (let i = 0, n = 0; i < 24 && n < 13; i++) { const p = P(X - 4.9 + (i % 12) * 0.86, floorY(3), s * (4.72 - Math.floor(i / 12) * 0.62)); if (Math.abs(p.x - X) < 0.95 && s > 0 || Math.abs(p.x - X) < 0.7 || this.S.solids.touches(p.x, p.z, p.y, 0.26)) continue; this.guest(p, null); n++; } }
  /** where one of these goes: a room, to a free place in it */ toRoom(l: Guest[], id: string) { const r = ROOMS.find((q) => q.id === id)!, has = this.guests.filter((g) => g.room === r && !l.includes(g)).map((g) => g.spot), s = this.spots(r, 40).filter((p) => !has.some((q) => hyp(q.x - p.x, q.z - p.z) < 0.45)); l.forEach((g, i) => { g.room = r; g.st = 'go'; g.spot = s[i % s.length]; g.to = P(r.x, floorY(r.k), r.s * 5.9); }); }
  private step(f: Foe, to: { x: number; z: number }, v: number, dt: number) { const x = to.x - f.x, z = to.z - f.z, d = hyp(x, z); if (d < 0.02) return; const m = Math.min(d, v * dt), ox = f.x, oz = f.z; f.yaw += wrap(Math.atan2(x, z) - f.yaw) * Math.min(1, dt * 7); this.S.solids.move(f, 0.26, x / d * m, z / d * m); if (hyp(f.x - ox, f.z - oz) < m * 0.3) { const s = f.seed < 0.5 ? 1 : -1; this.S.solids.move(f, 0.26, -z / d * m * s, x / d * m * s); } f.y += (this.S.solids.floor(f.x, f.z, f.y) - f.y) * Math.min(1, dt * 12); }
  private walkTo(f: Foe, to: P3, v: number, dt: number): boolean { const near = hyp(f.x - to.x, f.z - to.z) < 2.6 && Math.abs(f.y - to.y) < 0.5, w = near && hyp(f.x - to.x, f.z - to.z) < 0.7 ? to : this.flow.next(f, to, false) ?? to; if (hyp(f.x - to.x, f.z - to.z) < 0.22 && Math.abs(f.y - to.y) < 0.7) return true; this.step(f, w, v, dt); return false; }
  private trot(g: Guest, f: Foe, dt: number): boolean {
    const S = this.S, y = S.you; g.t += dt; const held = this.late.all.some((q) => q.late!.of === f); if (held) { f.clip = 'Cower'; return true; }
    if (g.st === 'wait') { if ((g.led -= dt) <= 0) g.st = 'go'; f.clip = 'Cower'; return true; }
    if (g.st === 'follow') { const d = hyp(f.x - y.x, f.z - y.z), want = 1.5 + 0.12 * (g.n % 14), up = Math.abs(f.y - y.y) > 1.2; if (d > want || up) { f.clip = d > 5 || up ? 'Run' : 'Walk'; f.s = d > 5 || up ? 4.1 : 2.6; this.walkTo(f, P(y.x, y.y, y.z), f.s, dt); } else f.clip = 'Stand'; return true; }
    if (g.st === 'go') { const hub = !g.room || inRoom(f, g.room) || hyp(f.x - g.to.x, f.z - g.to.z) < 0.9 && Math.abs(f.y - g.to.y) < 0.6 ? g.spot : g.to; f.s = 3.7; if (this.walkTo(f, hub, 3.7, dt) && hub === g.spot) { g.st = 'stand'; g.t = 0; } f.clip = 'Run'; return true; }
    const near = this.late.all.some((q) => hyp(q.x - f.x, q.z - f.z) < 5 && Math.abs(q.y - f.y) < 1.5); f.clip = near ? 'Cower' : g.clip; if (hyp(f.x - y.x, f.z - y.z) < 3.4 && Math.abs(f.y - y.y) < 1) f.yaw += wrap(Math.atan2(y.x - f.x, y.z - f.z) - f.yaw) * Math.min(1, dt * 2); return true;
  }
  /** nobody stands in anybody */ private people(dt: number) { const l = this.S.pals; for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) { const a = l[i], b = l[j]; if (Math.abs(a.y - b.y) > 1) continue; let x = a.x - b.x, z = a.z - b.z; const d = hyp(x, z); if (d >= 0.52) continue; if (d < 0.01) { x = a.seed - 0.5; z = b.seed - 0.5; } const u = (0.52 - d) * 0.5 * Math.min(1, dt * 12) / (d || 1), A = a === this.keeper ? 0 : 1; if (A) this.S.solids.move(a, 0.26, x * u, z * u); if (b !== this.keeper) this.S.solids.move(b, 0.26, -x * u * (2 - A), -z * u * (2 - A)); } }
  private taken(p: Foe) { const i = this.guests.findIndex((g) => g.f === p); if (i < 0) return; this.guests.splice(i, 1); this.keep.taken++; this.keep.lost++; this.S.say(['One of them is gone into the fog.', '“Marten! They’ve got Marten!”', 'Another one pulled away.'][this.keep.lost % 3]); }
  /** he brings back everyone the fog took */ bring(): number { const n = this.keep.lost; this.keep.lost = 0; return n; }
  // ---------- the man who runs the house ----------
  private serve(f: Foe, dt: number): boolean {
    const d = this.duty[0]; if (!d) { f.clip = 'IdleA'; const y = this.S.you; if (hyp(f.x - y.x, f.z - y.z) < 4) f.yaw += wrap(Math.atan2(y.x - f.x, y.z - f.z) - f.yaw) * Math.min(1, dt * 2.5); return true; } this.dutyT += dt; f.s = d.s ?? 1.5;
    if (hyp(f.x - d.at.x, f.z - d.at.z) > 0.25 || Math.abs(f.y - d.at.y) > 0.7) { this.dutyT = 0; f.clip = f.s > 2.5 ? 'Run' : 'Walk'; this.walkTo(f, d.at, f.s, dt); const q = this.printAt; if (hyp(f.x - q.x, f.z - q.z) > 0.36 && inside(f.x, f.z)) { this.printAt = P(f.x, f.y, f.z); const l = this.prints.length % 2 ? 1 : -1; this.prints.push({ x: f.x + Math.cos(f.yaw) * 0.1 * l, y: f.y, z: f.z - Math.sin(f.yaw) * 0.1 * l, yaw: f.yaw, t: this.t, l }); if (this.prints.length > 60) this.prints.shift(); } return true; }
    if (d.yaw !== undefined) f.yaw += wrap(d.yaw - f.yaw) * Math.min(1, dt * 5); f.clip = d.clip ?? 'IdleA'; if (d.stay !== undefined && this.dutyT > d.stay && (this.duty.length > 1 || this.round)) { this.dutyT = 0; this.duty.shift(); if (this.round) this.duty.push(d); } return true;
  }
  /** at the keeper's side */ by(d = 1.9) { const y = this.S.you, f = this.keeper; return hyp(f.x - y.x, f.z - y.z) < d && Math.abs(f.y - y.y) < 1; }
  near(p: P3, d: number) { const y = this.S.you; return hyp(p.x - y.x, p.z - y.z) < d && Math.abs(p.y - y.y) < 1.1; }
  offer(s: string, go: () => void) { this.S.offers.push({ s, go }); }
  /** a number in words, never the one after twelve */ count(n: number): string { n = num(n); const W = ['none', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'twelve', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'], Z = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty']; return n < 20 ? W[n] : n >= 70 ? String(n) : Z[Math.floor(n / 10)] + (n % 10 ? '-' + W[n % 10] : ''); }
  /** hold a window or a door that he stands at: bars, and shutting doors */
  mend() { const S = this.S; for (const l of Object.values(this.leaves)) if (l.up && l.bars < 2 && this.keep.boards > 0 && this.near(P(l.g.x, floorY(l.g.k), l.g.z - l.g.s * 1.0), 1.25)) this.offer(`BAR IT  ${this.keep.boards}`, () => { l.bars++; l.hp += 60; l.of = Math.max(l.of, l.hp); this.keep.boards--; l.hit = 0.6; this.snd('wood', 1); S.ev.push({ k: 'shake', n: 0.12 }); }); for (const d of Object.values(this.doors)) if (this.near(P(d.d.x, floorY(d.d.k), d.d.z), 1.5) && Math.abs(S.you.z - d.d.z) > 0.5) this.offer(d.shut ? 'OPEN THE DOOR' : 'SHUT THE DOOR', () => { if (this.slide(d, !d.shut)) this.snd('door', 0.8); else S.say('Somebody stands in the door.'); }); }
}
const inRoom = (f: P3, r: Room) => f.x > r.x0 - 0.2 && f.x < r.x1 + 0.2 && f.z * r.s > RZ + 0.35 && Math.abs(f.y - floorY(r.k)) < 0.6;
export const upTo = (y: number) => level(y), stairs = inStairs, storey = FH;
