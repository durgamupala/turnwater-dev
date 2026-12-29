import type { Solids } from '../foot/solids';
import type { Side, Tap } from './thumbs';
/* What your hands can do: stop a thing in the air, keep it there, let it fly on, or send it. Your two thumbs are your two hands.
   Rules (README.md): only a NEW press catches; the thing stays where it was caught; lift = it flies on as it was going; flick or SEND = where you look. */
export interface V3 { x: number; y: number; z: number }
export interface Flyer { id: string; p: V3; v: V3; /** half its thickness, m */ r: number; /** pull of the earth, m/s2; 0 = a bullet */ g: number; state: 'fly' | 'held' | 'rest' | 'fist' | 'gone'; /** how it was going when you stopped it */ was: V3; hand: Side | null; /** which side it is offered to */ side: Side | null; /** s in this state */ t: number; /** who sent it off last: 'you' or somebody's name */ by: string; /** it has touched you, or somebody, or the ground, since it was sent off */ done: boolean; /** hangs and waits for your hand, as the shell and the bullets do; how fast it comes nearer, m/s */ hang?: number; /** nobody may catch it: the third one */ never?: boolean; /** it does not come at you but at somebody else, and is offered to your hand from this far, m */ /** your hand reaches this far for it, the ring as usual */ wide?: number; help?: number }
export interface Target { id: string; p: V3; /** how far off the middle still counts as him, m */ r: number }
export type Ev = { k: 'caught' | 'opened' | 'sent' | 'hit' | 'land' | 'pass' | 'slip'; side?: Side; f: Flyer; at?: string; speed?: number };
export const RULE = { /** m */ reach: 3, /** s between lifting the thumb and the hand opening */ grace: 0.2, /** a press this much too early still counts, s */ early: 0.35, /** the ring lights this long before the thing is on you, s */ warn: 1.1, /** what you send, m/s: at once, and after `full` seconds. The longer you hold, the harder it flies; the ring fills meanwhile */ send: [10, 18] as [number, number], full: 0.9, /** help with aiming: half the angle of the cone */ cone: 0.23, body: 0.27, tall: 1.72 };
interface Hand { has: Flyer | null; finger: number; ring: Flyer | null; /** the last press that caught nothing yet */ pressed: { id: number; t: number } | null; /** s it has been holding */ long: number; /** the thumb is up: s until the hand really opens. Time to reach SEND above it, or to press again */ let: number | null }
const sub = (a: V3, b: V3): V3 => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z }), len = (a: V3) => Math.hypot(a.x, a.y, a.z), other = (s: Side): Side => (s === 'left' ? 'right' : 'left');
/** the throw that goes from a to b at about this speed, with the earth pulling */
export function lob(a: V3, b: V3, speed: number, g: number): V3 { const d = sub(b, a), T = Math.max(0.05, len(d) / speed); return { x: d.x / T, y: d.y / T + g * T / 2, z: d.z / T }; }
const ROUND = [[0.7, 0], [-0.7, 0], [0, 0.7], [0, -0.7]];
export class Hands {
  things: Flyer[] = []; hand: Record<Side, Hand> = { left: { has: null, finger: -1, ring: null, pressed: null, long: 0, let: null }, right: { has: null, finger: -1, ring: null, pressed: null, long: 0, let: null } }; ev: Ev[] = [];
  /** feet, and where the eyes look */ you: V3 = { x: 0, y: 0, z: 0 }; yaw = 0; pitch = 0; t = 0; /** setting: hold with one tap */ oneTap = false; /** whom a sent thing can go to */ targets: Target[] = []; /** a scene's own way of sending (S1: back where it came from) */ sendTo: ((f: Flyer) => V3 | null) | null = null; /** sending or opening is not possible now: the story holds these hands */ locked = false;
  /** in your fingers, like anybody: your right hand is then not free */ fist: Flyer | null = null;
  constructor(public solids: Solids) { }
  private free(s: Side) { return !this.hand[s].has && !(s === 'right' && this.fist); }
  take(f: Flyer) { if (this.fist || this.hand.right.has) return false; f.state = 'fist'; f.t = 0; f.v = { x: 0, y: 0, z: 0 }; this.fist = f; return true; }
  /** with your arm, not with the power */ hurl(speed = 12) { const f = this.fist; if (!f) return; this.fist = null; const a = this.aim, best = this.aimed(); f.state = 'fly'; f.t = 0; f.done = false; f.by = 'you'; f.side = null; f.p = { x: this.you.x + a.x * 0.4, y: this.you.y + 1.6, z: this.you.z + a.z * 0.4 }; f.v = best ? lob(f.p, best.p, speed, f.g) : { x: a.x * speed, y: a.y * speed + 2, z: a.z * speed }; this.ev.push({ k: 'sent', side: 'right', f, at: best?.id }); }
  add(id: string, p: V3, v: V3, by: string, more: Partial<Flyer> = {}): Flyer { const f: Flyer = { id, p: { ...p }, v: { ...v }, r: 0.07, g: 9.8, state: 'fly', was: { ...v }, hand: null, side: null, t: 0, by, done: false, ...more }; this.things.push(f); return f; }
  drop(f: Flyer) { f.state = 'gone'; if (this.fist === f) this.fist = null; for (const s of ['left', 'right'] as const) { if (this.hand[s].has === f) { this.hand[s].has = null; this.hand[s].finger = -1; } if (this.hand[s].ring === f) this.hand[s].ring = null; } this.things = this.things.filter((q) => q !== f); }
  clear() { for (const f of [...this.things]) this.drop(f); for (const s of ['left', 'right'] as const) Object.assign(this.hand[s], { has: null, finger: -1, ring: null, pressed: null, long: 0, let: null }); this.ev = []; }
  get full() { return !!this.hand.left.has && !!this.hand.right.has; }
  get aim(): V3 { const c = Math.cos(this.pitch); return { x: Math.sin(this.yaw) * c, y: Math.sin(this.pitch), z: Math.cos(this.yaw) * c }; }
  private chest(): V3 { return { x: this.you.x, y: this.you.y + 1.25, z: this.you.z }; }
  /** how a thing in the air stands to you: s until it is nearest, how far it then is, how far away now */
  coming(f: Flyer) { const c = this.chest(), d = sub(c, f.p), far = len(d); if (f.hang !== undefined) return { T: 0, miss: 0, far }; const vv = f.v.x ** 2 + f.v.z ** 2, T = vv < 0.04 ? 9 : (d.x * f.v.x + d.z * f.v.z) / vv; return { T, miss: Math.hypot(d.x - f.v.x * T, d.z - f.v.z * T), far }; }
  private can(f: Flyer) { if (f.state !== 'fly' || f.never || f.by === 'you' && !f.done && f.t < 0.5) return false; return this.coming(f).far <= (f.help ?? f.wide ?? RULE.reach); }
  /** what the thumbs did */
  tap(q: Tap) {
    const h = this.hand[q.side];
    if (q.kind === 'press') { if (h.has) { if (h.finger < 0 || h.let !== null) { h.finger = q.id; h.let = null; } return; } h.pressed = { id: q.id, t: this.t }; this.seek(); return; }
    if (h.pressed?.id === q.id) h.pressed = null; if (!h.has || h.finger !== q.id) return;
    if (q.kind === 'flick') { if (!this.locked) this.send(q.side); else h.finger = -1; return; } if (this.oneTap) { /* the tap that closed it does not open it again */ if (q.short && h.long > 0.3) this.open(q.side); else h.finger = -1; return; } h.let = RULE.grace;
  }
  private seek() {
    for (const s of ['left', 'right'] as const) { const h = this.hand[s]; if (!h.pressed || !this.free(s)) continue; if (this.t - h.pressed.t > RULE.early) { h.pressed = null; continue; } const L = this.things.filter((f) => this.can(f)); if (!L.length) continue; /* its own side first; the only one there is may go to either hand */ const own = L.filter((f) => f.side === s || !f.side), f = (own.length ? own : L.length === 1 || !this.free(other(s)) ? L : []).sort((a, b) => this.coming(a).far - this.coming(b).far)[0]; if (f) this.close(s, f); }
  }
  /** the hand closes round it, from afar */
  close(s: Side, f: Flyer) { const h = this.hand[s]; h.has = f; h.finger = h.pressed?.id ?? h.finger; h.pressed = null; h.long = 0; h.let = null; f.state = 'held'; f.hand = s; f.side = s; f.t = 0; f.was = { ...f.v }; this.ev.push({ k: 'caught', side: s, f, speed: len(f.v) }); }
  /** the hand opens: the thing goes on as it was going */
  open(s: Side) { const h = this.hand[s], f = h.has; if (!f) return; if (this.locked) { h.finger = -1; return; } h.has = null; h.finger = -1; f.state = 'fly'; f.hand = null; f.side = null; f.t = 0; f.done = false; f.v = { ...f.was }; if (len(f.v) < 0.5) f.v.y = 0; this.ev.push({ k: 'opened', side: s, f }); }
  /** how full the ring is, 0..1 */ power(s: Side) { const h = this.hand[s]; return h.has ? Math.min(1, h.long / RULE.full) : 0; }
  send(s: Side) {
    const h = this.hand[s], f = h.has; if (!f || this.locked) return; const fast = RULE.send[0] + (RULE.send[1] - RULE.send[0]) * this.power(s); h.has = null; h.finger = -1; f.state = 'fly'; f.hand = null; f.side = null; f.t = 0; f.done = false; f.by = 'you'; f.hang = undefined; const own = this.sendTo?.(f), a = this.aim, best = this.aimed();
    if (own) f.v = own; else if (best) f.v = lob(f.p, best.p, fast, f.g); else f.v = { x: a.x * fast, y: a.y * fast + 1.6, z: a.z * fast }; this.ev.push({ k: 'sent', side: s, f, speed: fast, at: own ? 'back' : best?.id });
  }
  /** who would get it now */
  aimed(): Target | null { const a = this.aim, e = { x: this.you.x, y: this.you.y + 1.5, z: this.you.z }; let best: Target | null = null, least = RULE.cone; for (const q of this.targets) { const d = sub(q.p, e), k = Math.acos(Math.min(1, (d.x * a.x + d.z * a.z) / (Math.hypot(d.x, d.z) * Math.hypot(a.x, a.z) || 1))); if (k < least) { least = k; best = q; } } return best; }
  step(dt: number) {
    this.t += dt; const right = { x: -Math.cos(this.yaw), z: Math.sin(this.yaw) }, c = this.chest(); for (const s of ['left', 'right'] as const) { this.hand[s].ring = null; const q = this.hand[s]; if (q.has) { q.long += dt; if (q.let !== null && (q.let -= dt) <= 0) { q.let = null; this.open(s); } } }
    for (const f of [...this.things]) {
      f.t += dt; if (f.state === 'held') { /* it comes to a stop within a hand's breadth, not at once */ const k = Math.exp(-dt * 26); f.v.x *= k; f.v.y *= k; f.v.z *= k; f.p.x += f.v.x * dt; f.p.y += f.v.y * dt; f.p.z += f.v.z * dt; continue; } if (f.state !== 'fly') continue;
      if (f.hang !== undefined) { const d = sub(c, f.p), L = len(d); if (L > 0.4) { f.p.x += d.x / L * f.hang * dt; f.p.y += d.y / L * f.hang * dt; f.p.z += d.z / L * f.hang * dt; } continue; }
      const a = { ...f.p }; f.v.y -= f.g * dt; const d = { x: f.v.x * dt, y: f.v.y * dt, z: f.v.z * dt }, L = len(d); if (L < 1e-6) continue; const n = { x: d.x / L, y: d.y / L, z: d.z / L }, q = this.solids.ray(a, n, L, f.r * 0.9, true); let far = L; if (q.t < L) { far = Math.max(0, q.t - 0.002); /* off the wall or the lid: the side it hit is the one it was outside of */ const s = q.hit; f.done = true; let flat = true; if (s) { const C = Math.cos(s.turn), N = Math.sin(s.turn), px = a.x + n.x * far, pz = a.z + n.z * far, lx = (px - s.x) * C - (pz - s.z) * N, lz = (px - s.x) * N + (pz - s.z) * C, py = a.y + n.y * far, ex = Math.abs(lx) - s.hx, ez = Math.abs(lz) - s.hz, ey = Math.max(s.y0 - py, py - s.y1); if (ey < Math.max(ex, ez)) { flat = false; let vx = f.v.x * C - f.v.z * N, vz = f.v.x * N + f.v.z * C; if (ex > ez) vx *= -0.45; else vz *= -0.45; f.v.x = vx * C + vz * N; f.v.z = -vx * N + vz * C; f.v.y *= 0.8; } } if (flat) f.v.y *= -0.4; this.ev.push({ k: 'land', f, at: s?.id, speed: len(f.v) }); }
      f.p.x = a.x + n.x * far; f.p.y = a.y + n.y * far; f.p.z = a.z + n.z * far; let low = this.solids.floor(f.p.x, f.p.z, f.p.y) + f.r; if (f.r > 0.03 && f.p.y < low + 0.12) for (const [i, j] of ROUND) low = Math.max(low, this.solids.floor(f.p.x + i * f.r, f.p.z + j * f.r, f.p.y) + f.r * 0.714); /* a ball rests on the stones round about too */ if (f.p.y < low && f.g) { f.p.y = low; const v = -f.v.y; f.v.y = v > 1.2 ? v * 0.42 : 0; f.v.x *= 0.7; f.v.z *= 0.7; if (!f.done || v > 1.2) this.ev.push({ k: 'land', f, at: 'ground', speed: v }); f.done = true; if (Math.hypot(f.v.x, f.v.z) < 0.35 && f.v.y === 0) { f.state = 'rest'; f.t = 0; continue; } }
      if (f.t > 0.02 && !(f.by === 'you' && f.t < 0.4) && !f.done) { /* does it touch you on this bit of its way? */ const e = sub(f.p, a), w = sub(this.you, a), E = e.x ** 2 + e.z ** 2, k = E > 1e-9 ? Math.max(0, Math.min(1, (w.x * e.x + w.z * e.z) / E)) : 0, x = a.x + e.x * k, y = a.y + e.y * k, z = a.z + e.z * k; if (Math.hypot(x - this.you.x, z - this.you.z) < RULE.body + f.r && y > this.you.y && y < this.you.y + RULE.tall + f.r) { f.done = true; this.ev.push({ k: 'hit', f, speed: len(f.v) }); { /* it lies against the cloth, on the side it came from */ const l = Math.hypot(f.v.x, f.v.z) || 1, R = 0.27 + f.r; f.p = { x: this.you.x - f.v.x / l * R, y, z: this.you.z - f.v.z / l * R }; } f.v = { x: -f.v.x * 0.18, y: 1.4, z: -f.v.z * 0.18 }; f.t = 0; } }
      if (f.p.y < -80 || f.t > 30) this.drop(f);
    }
    // which hand each one is offered to
    const near = this.things.filter((f) => f.state === 'fly' && !f.never && !(f.by === 'you' && f.t < 0.5)).map((f) => ({ f, ...this.coming(f) })).filter((q) => q.f.help ? !q.f.done && q.far < q.f.help : q.f.hang !== undefined ? q.far < 6 : !q.f.done && q.T > -0.05 && q.T < RULE.warn && q.miss < 1.3).sort((a, b) => a.T - b.T || a.far - b.far);
    for (const { f } of near) { const d = sub(f.p, c), lat = d.x * right.x + d.z * right.z; if (!f.side || !this.free(f.side)) { const free = (['left', 'right'] as const).filter((s) => this.free(s)); if (!free.length) { f.side = null; continue; } const want: Side = lat < 0 ? 'left' : 'right', taken = near.some((o) => o.f !== f && o.f.side === want); f.side = free.length === 1 ? free[0] : taken ? other(want) : want; } const h = this.hand[f.side]; if (!h.has && !h.ring) h.ring = f; }
    this.seek();
  }
  /** how brightly a ring burns: 0 far, 1 = press now */
  glow(s: Side) { const f = this.hand[s].ring; if (!f) return 0; const q = this.coming(f); if (f.help) return 1; return f.hang !== undefined ? (q.far <= RULE.reach ? 1 : 0.4) : q.far <= (f.wide ?? RULE.reach) ? 1 : Math.max(0.15, 0.7 * (1 - q.T / RULE.warn)); }
}
