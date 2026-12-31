import type { Foe, P3, Sim } from '../sim';
import type { Town } from '../town';
import type { Solid } from '../../foot/solids';
import { DECK } from '../world';
/* What the parts of mission 10 share, and what the look file has to know. It plays in Oven Street itself: the town's own walls, doors and shops. No pictures here. */
export const V = (x = 0, y = 0, z = 0): P3 => ({ x, y, z }), hyp = Math.hypot, clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v)), wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a)), num = (n: number) => (n % 100 === 12 + 1 ? n - 1 : n);
export type Place = 'wall' | 'gate' | 'lane' | 'houses'; export const PLACES: Place[] = ['wall', 'gate', 'lane', 'houses'];
/** what a place is called, and by which spice in Zora's kitchen */
export const NAME: Record<Place, { s: string; big: string; spice: string }> = { wall: { s: 'the wall', big: 'THE WALL', spice: 'dill' }, gate: { s: 'the gate', big: 'THE GATE', spice: 'garlic' }, lane: { s: 'the lane', big: 'THE LANE', spice: 'leeks' }, houses: { s: 'the back doors', big: 'THE BACK DOORS', spice: 'honey' } };
export type Who = 'osk' | 'zora' | 'milo';
/** the three who live under the attic roof, where one finds them at night */
export const THREE3: Record<Who, { name: string; job: string; at: [number, number]; door: string; dress: Record<string, unknown>; folk?: boolean }> = {
  osk: { name: 'Osk', job: 'the tailor', at: [21.4, -5.75], door: 'door_s2', dress: { coat: 0x3f4756, gear: 0x4d4434, man: 1, tone: 1, beard: 1, hat: 'slouch' } },
  zora: { name: 'Zora', job: 'from next door', at: [36.1, -5.7], door: 'door_s3', folk: true, dress: { kin: 2, coat: 0x5a4a62, scale: 0.92 } },
  milo: { name: 'Milo', job: 'the clockmaker', at: [55.3, -5.7], door: 'door_s5', dress: { coat: 0x5c5240, gear: 0x6d5a40, man: 0, tone: 0, beard: 2, hat: 'cap', scale: 0.96 } } };
/** the attic windows in the two blind gables: which way they stand out, their middle. The first is hers */
export const PANES: { p: P3 }[] = [{ p: V(31.2, 9.15, -8.6) }, { p: V(31.2, 9.15, -11.2) }, { p: V(16.3, 9.2, -9.0) }, { p: V(22.6, 11.2, 9.4) }];
export interface Shield { x: number; z: number; to: number; /** 0 stands .. 1 lies in the road */ down: number; /** how long it has stood where it was going */ rest: number; crew: Foe[]; solid: Solid | null; hits: number }
export interface Barrel { x: number; z: number; t: number; /** 0 whole, then seconds since it burst */ gone: number; hits: number }
export interface Knock { id: string; t: number; T: number; st: 'knock' | 'open' | 'barred'; at: P3 }
export class Night {
  /** where they have been already */ been: Place[] = []; /** which place is bare, by name */ bare: Place = 'wall'; told: Partial<Record<Who, Place>> = {}; place: Place = 'wall';
  /** light in each attic window, 0..1 */ glow = [0.9, 0.5, 0.6, 0.5]; /** the answer from the other side */ far = 0; shields: Shield[] = []; barrels: Barrel[] = []; knocks: Knock[] = []; /** barrels still standing at the mouth of the lane */ stock = 0;
  /** the attic from inside: her shutter 0 shut, 1 open */ attic = false; shutter = 0; /** what the shutter has to say, and how much of it is said */ word: boolean[] = []; put = 0; /** her hall: the letters on the walls */ letters = false; hood: Foe | null = null; dishes: { x: number; y: number; z: number }[] = []; dish = false;
  light: 'dark' | 'dawn' = 'dark'; noticed = 0; overheard = 0; wrongs = 0; caught = 0; gaveUp = 0; forgiven: '' | 'yes' | 'watched' = ''; lie: Place = 'gate'; bread = '';
  /** the picture turns to it */ turn: { yaw: number; pitch: number } | null = null; gate: 'whole' | 'down' | 'shut' = 'whole';
  /** the shove of the ladder, drawn by look_wall.ts */ siege: { shove: { k: number; t: number; w?: number } | null } = { shove: null };
  /** lanterns carried far out on the field */ torches: P3[] = [];
  /** which spice would hit most of them now: for the reader when he says nothing, and for test players */ wise: (() => string | null) | null = null;
  town: Town | null = null; guards: Foe[] = [];
  /** the barrels beside the lane are as solid as they look */ private heap: Solid | null = null; stack(S: Sim, n: number) { if (this.heap) S.solids.remove(this.heap); this.heap = null; this.stock = n; if (n > 0) this.heap = S.solids.add({ x: 25.28, z: -5.62, turn: 0, hx: 1.5, hz: 0.38, y0: 0, y1: n > 4 ? 1.95 : 1.02, id: 'barrels_counter' }); }
  /** lanterns set down on the stones, so that a face can be seen when somebody talks; `flame` alone is a light that hangs there already */ lanterns: P3[] = []; flame: P3 | null = null; private feet: Solid[] = []; lantern(S: Sim, x: number, z: number) { const y = S.solids.ground(x, z); this.lanterns.push({ x, y, z }); this.feet.push(S.solids.add({ x, z, turn: 0, hx: 0.1, hz: 0.1, y0: y, y1: y + 0.36, id: 'lantern_counter' })); }
  clean(S: Sim) { this.stack(S, 0); for (const s of this.feet) S.solids.remove(s); this.feet = []; this.lanterns = []; this.flame = null; for (const s of this.shields) if (s.solid) S.solids.remove(s.solid); this.shields = []; this.barrels = []; this.knocks = []; this.stock = 0; this.siege.shove = null; S.busy = null; S.unseen = false; S.lead = null; this.attic = false; this.dish = false; S.ladders.forEach((l) => { l.on = false; l.up = 0; l.fall = 0; l.queue = 0; }); S.nest.on = false; S.foes = []; S.pals = []; S.shots = []; this.hood = null; }
  fresh(S: Sim) { const t = this.town, s = this.siege; this.clean(S); Object.assign(this, new Night(), { town: t, siege: s }); }
}
/** free places behind a door, clear of counters and shelves */
export const behind = (S: Sim, h: { in: P3; o: { side: number } }, n: number): [number, number][] => { const l: [number, number][] = []; for (const r of [0.45, 0.34]) for (const dz of [0.9, 0.3, 1.5, 0, -0.4]) for (const dx of [0, -0.7, 0.7, -1.3, 1.3]) { const x = h.in.x + dx, z = h.in.z + h.o.side * dz; if (l.length < n && !S.solids.touches(x, z, h.in.y + 0.05, r) && !l.some(([a, b]) => hyp(a - x, b - z) < 0.62)) l.push([x, z]); } while (l.length < n) l.push([h.in.x, h.in.z]); return l; };
/** out of a hall and into the street: on the hall's own floor, through the door, then he is as free as the others */
export const outOf = (S: Sim) => (q: Foe, dt: number): boolean => { const to = q.path[0], w = dt * S.slow; if (Math.abs(q.z) < 5.6 || !to) { q.mind = undefined; q.seen = 0; return false; } if (q.st === 'hit') return false; const x = q.x, z = q.z; if (S.go(q, to[0], to[1], w, true)) q.path.shift(); if (hyp(q.x - x, q.z - z) < q.s * w * 0.25) { q.seen += w; if (q.seen > 1.2) { q.seen = 0; if (q.path.length > 1) q.path.shift(); } } q.y = S.solids.floor(q.x, q.z, q.y); q.st = 'run'; return true; };
/** once for each line in a part */
export const once = () => { let l = new Set<string>(); return { reset() { l = new Set(); }, has: (s: string) => l.has(s), say(S: Sim, s: string) { if (l.has(s)) return false; l.add(s); S.say(s); return true; } }; };
const COATS = [0x7a5b3c, 0x5d5a48, 0x6e4f38, 0x4f5560, 0x75604a, 0x6a6b52];
export const neighbour = (S: Sim, k: number, x: number, z: number, yaw: number, y = 0): Foe => { const f = S.foe('part', x, y, z, 'aim', { side: 0, yaw, own: 'watch', dress: { coat: COATS[k % 6], gear: 0x5a4a36, man: k % 3, tone: (k % 4), beard: k % 3, hat: k % 2 ? 'cap' : 'slouch' }, reload: 1 + S.R() * 3, low: false }); f.y = y || S.solids.ground(x, z); return f; };
export const SAMI = { coat: 0x6b4b2e, gear: 0x4d4434, man: 0, tone: 0, beard: 2, hat: 'cap' };
/** two men for each place he sends them to */
export const STAND: Record<Place, { p: [number, number, number]; yaw: number }[]> = { wall: [{ p: [-8.3, DECK.y, -3.1], yaw: -Math.PI / 2 }, { p: [-8.3, DECK.y, 2.0], yaw: -Math.PI / 2 }], gate: [{ p: [4.5, 0, -4.7], yaw: -Math.PI / 2 }, { p: [3.6, 0, 3.4], yaw: -Math.PI / 2 }], lane: [{ p: [27.0, 0, -4.7], yaw: Math.PI }, { p: [30.4, 0, -4.8], yaw: Math.PI }], houses: [{ p: [20.4, 0, 2.6], yaw: Math.PI }, { p: [33.6, 0, 1.4], yaw: 0 }] };
export const post = (S: Sim, M: Night, l: Place[]) => { M.guards = []; let k = 0; for (const n of l) for (const q of STAND[n]) M.guards.push(neighbour(S, k++, q.p[0], q.p[2], q.yaw, q.p[1])); };
export const live = (S: Sim) => S.foes.filter((f) => f.zone !== 'field' && f.st !== 'dead' && f.st !== 'fly' && f.st !== 'yield');
/** everybody of theirs dressed alike, in the town */
export const theirs = (S: Sim, x: number, z: number, more: Partial<Foe> = {}) => { const f = S.foe('part', x, 0, z, 'run', { low: false, ...more }); f.y = S.floor(f); f.s = 3.7 + S.R() * 0.8; return f; };
