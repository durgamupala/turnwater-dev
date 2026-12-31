import { AT } from '../missions';
import type { Solid, Solids } from '../../foot/solids';
import type { P3 } from '../sim';
/* The inn on the salt road, as numbers. Four floors round an open middle: galleries with rails, two stairs one above the other in the west and in the east, a cage lift in the middle, three rooms to the north and three to the south on every floor.
   z+ is the road, z- the fields. Rules walk in it, the look draws it, so what is seen is what stops you. */
export const X = AT, /** the ground floor stands a step above the yard */ B = 0.3, /** from floor to floor */ FH = 3.4, SLAB = 0.24, T = 0.3;
export const floorY = (k: number) => B + k * FH, TOPY = floorY(4);
/** which floor a height belongs to */ export const level = (y: number) => Math.max(0, Math.min(3, Math.floor((y - B + 0.3) / FH)));
export const HX = 9.5, HZ = 10.55, /** the open middle */ VX = 5.4, VZ = 3.2, /** the rooms' wall */ RZ = 5.1, /** the stairs' inner side */ SX = 7.7, /** half as long as a flight */ SL = 2.52, NS = 12, RX = 3.1;
export type Mat = 'plaster' | 'floor' | 'brick' | 'wood' | 'stone' | 'iron' | 'paper';
export interface Box { x: number; y: number; z: number; hx: number; hy: number; hz: number; m: Mat; k: number; c?: number; /** its edge only, drawn elsewhere */ no?: boolean }
export const WALLS: Box[] = [];
const box = (x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, m: Mat, k: number, more: Partial<Box> = {}) => { if (x1 - x0 > 0.005 && y1 - y0 > 0.005 && z1 - z0 > 0.005) WALLS.push({ x: X + (x0 + x1) / 2, y: (y0 + y1) / 2, z: (z0 + z1) / 2, hx: (x1 - x0) / 2, hy: (y1 - y0) / 2, hz: (z1 - z0) / 2, m, k, ...more }); };
export interface Hole { at: number; w: number; y0: number; y1: number }
function wall(ax: 'x' | 'z', c: number, a: number, b: number, y0: number, y1: number, holes: Hole[], m: Mat, k: number, t = T) { const put = (p: number, q: number, u: number, v: number) => (ax === 'x' ? box(p, q, u, v, c - t / 2, c + t / 2, m, k) : box(c - t / 2, c + t / 2, u, v, p, q, m, k)); let p = a; for (const h of [...holes].sort((q, w) => q.at - w.at)) { put(p, h.at - h.w / 2, y0, y1); put(h.at - h.w / 2, h.at + h.w / 2, y0, h.y0); put(h.at - h.w / 2, h.at + h.w / 2, h.y1, y1); p = h.at + h.w / 2; } put(p, b, y0, y1); }
/** the middles of the three rooms of a side */ export const CX = [-6.25, 0, 6.25];
/** a place where something can come in: a window with shutters, or an outer door. s: which way is out */
export interface Gap { id: string; k: number; i: number; x: number; z: number; s: 1 | -1; w: number; y0: number; y1: number; kind: 'window' | 'front' | 'back'; name: string }
export const GAPS: Gap[] = [];
/** a room upstairs; ground floor: hall, parlour, salt, dining, kitchen */ export interface Room { id: string; n: number; k: number; i: number; s: 1 | -1; x: number; z: number; x0: number; x1: number; name: string }
export const ROOMS: Room[] = [];
/** the doors of the rooms: they slide along the wall, inside */ export interface Slide { id: string; k: number; x: number; z: number; s: 1 | -1; w: number; room: Room }
export const SLIDES: Slide[] = [];
/** nobody has the room after twelve; the innkeeper simply goes on */ const numberOf = (k: number, s: number, i: number) => { const n = (k - 1) * 6 + (s < 0 ? 0 : 3) + i + 1; return n > 12 ? n + 1 : n; };
const WALLC = [0x9a8f78, 0x7f8f86, 0x8d8296, 0x9a8a72];
for (let k = 0; k < 4; k++) {
  const y = floorY(k), y1 = floorY(k + 1), door = (at: number, w = 1.2, h = 2.25): Hole => ({ at, w, y0: y, y1: y + h }), win = (at: number): Hole => ({ at, w: 1.15, y0: y + 0.3, y1: y + 2.3 }), c = { c: WALLC[k] }; void c;
  /* out: the four walls */ const outN = k ? CX.map(win) : [win(CX[0]), win(CX[1]), door(CX[2], 1.2, 2.3)], outS = k ? CX.map(win) : [win(CX[0]), door(0, 1.7, 2.5)];
  const y0 = k ? y : 0; wall('x', -HZ, -HX - T / 2, HX + T / 2, y0, y1, outN, 'plaster', k); wall('x', HZ, -HX - T / 2, HX + T / 2, y0, y1, outS, 'plaster', k); for (const s of [-1, 1]) wall('z', s * HX, -HZ + T / 2, HZ - T / 2, y0, y1, [], 'plaster', k);
  /* its skin of stone towards the yard */ wall('x', HZ + T / 2 + 0.04, -HX - T / 2 - 0.08, HX + T / 2 + 0.08, y0, y1, outS, 'stone', -1, 0.08); wall('x', -HZ - T / 2 - 0.04, -HX - T / 2 - 0.08, HX + T / 2 + 0.08, y0, y1, outN, 'stone', -1, 0.08); for (const s of [-1, 1]) wall('z', s * (HX + T / 2 + 0.04), -HZ - T / 2, HZ + T / 2, y0, y1, [], 'stone', -1, 0.08);
  /* in: the rooms' walls */ const inN = k ? CX.map((q) => door(q)) : [door(CX[0], 1.5), door(CX[2])], inS = k ? CX.map((q) => door(q)) : [door(CX[0], 1.5), { at: 0, w: 3.0, y0: y, y1: y + 2.6 }, door(CX[2])];
  for (const [s, l] of [[-1, inN], [1, inS]] as const) { wall('x', s * RZ, -HX + T / 2, HX - T / 2, y, y1, l, k ? 'paper' : 'plaster', k, 0.2); for (const x of [-RX, RX]) if (k || s > 0 || x > 0) wall('z', x, ...((s > 0 ? [RZ + 0.1, HZ - T / 2] : [-HZ + T / 2, -RZ - 0.1]) as [number, number]), y, y1, [], k ? 'paper' : 'plaster', k, 0.2); }
  for (const s of [-1, 1] as const) for (let i = 0; i < 3; i++) { if (!k && s < 0 && i === 1) continue; const n = k ? numberOf(k, s, i) : 0, name = k ? `room ${n}` : s > 0 ? ['parlour', 'hall', 'salt store'][i] : ['dining room', '', 'kitchen'][i], r: Room = { id: k ? `${k}${s < 0 ? 'N' : 'S'}${i}` : name, n, k, i, s, x: X + CX[i], z: s * 7.8, x0: X + CX[i] - 3, x1: X + CX[i] + 3, name }; ROOMS.push(r); if (k || i !== 1 && !(s < 0 && i === 0) && !(s > 0 && i === 0)) SLIDES.push({ id: `door_${r.id}`, k, x: X + CX[i], z: s * RZ, s, w: 1.2, room: r }); }
  for (const s of [-1, 1] as const) for (let i = 0; i < 3; i++) { if (!k && s > 0 && i === 2) continue; const kind = !k && s > 0 && i === 1 ? 'front' : !k && s < 0 && i === 2 ? 'back' : 'window'; GAPS.push({ id: `${k}${s < 0 ? 'n' : 's'}${i}`, k, i, x: X + CX[i], z: s * HZ, s, w: kind === 'front' ? 1.7 : kind === 'back' ? 1.2 : 1.15, y0: kind === 'window' ? y + 0.3 : y, y1: y + (kind === 'front' ? 2.5 : 2.3), kind, name: kind === 'front' ? 'front door' : kind === 'back' ? 'back door' : k ? `window of room ${numberOf(k, s, i)}` : s > 0 ? 'parlour window' : i ? 'dining room, right window' : 'dining room, left window' }); }
  /* the floor of this storey */ const a = y - SLAB, F: Mat = 'floor'; if (!k) box(-HX + T / 2, HX - T / 2, 0, y, -HZ + T / 2, HZ - T / 2, 'stone', 0); else slab(a, y, F, k);
}
function slab(a: number, y: number, F: Mat, k: number, shut = false) { const x = HX - T / 2, z = HZ - T / 2; box(-x, x, a, y, -z, -VZ, F, k); box(-x, x, a, y, VZ, z, F, k); for (const s of [-1, 1]) { const p = (u: number, v: number): [number, number] => (s < 0 ? [-v, -u] : [u, v]); box(...p(VX, SX), a, y, -VZ, VZ, F, k); if (shut) box(...p(SX, x), a, y, -VZ, VZ, F, k); else { box(...p(SX, x), a, y, -VZ, -SL, F, k); box(...p(SX, x), a, y, SL, VZ, F, k); } } }
/* the ceiling of the last floor, a glass roof over the middle */ slab(TOPY, TOPY + SLAB, 'plaster', 4, true);
/** the steps: in the west they go up towards the fields, in the east towards the road */
export interface Step { x: number; z: number; hx: number; hz: number; y: number; k: number; i: number; side: -1 | 1 } export const STEPS: Step[] = [];
for (let k = 0; k < 3; k++) for (const side of [-1, 1] as const) for (let i = 0; i < NS; i++) { const run = (SL * 2) / NS, q = SL - (i + 0.5) * run; STEPS.push({ x: X + side * (SX + HX - T / 2) / 2, z: side < 0 ? q : -q, hx: (HX - T / 2 - SX) / 2, hz: run / 2, y: floorY(k) + (FH / NS) * (i + 1), k, i, side }); }
export const inStairs = (x: number, z: number) => Math.abs(x - X) > SX - 0.1 && Math.abs(x - X) < HX && Math.abs(z) < SL + 0.6;
/** foot and head of a flight, a step away from it */ export const foot = (side: -1 | 1, k: number): P3 => ({ x: X + side * 8.5, y: floorY(k), z: -side * 3.1 }), head = (side: -1 | 1, k: number): P3 => ({ x: X + side * 8.5, y: floorY(k + 1), z: side * 3.1 });
/** the cage */ export const LIFT = { x: X, z: 2.12, hx: 0.95, hz: 1.0 };
export const inside = (x: number, z: number) => Math.abs(x - X) < HX + 0.1 && Math.abs(z) < HZ + 0.1;
/** what stands in the house */
export interface Thing { k: 'bed' | 'wardrobe' | 'wash' | 'chair' | 'table' | 'bench' | 'desk' | 'stove' | 'well' | 'sacks' | 'dresser' | 'clock' | 'hearth' | 'armchair' | 'barrel' | 'shelf'; x: number; y: number; z: number; turn: number; f: number; n: number }
export const SIZE: Record<Thing['k'], [number, number, number]> = { bed: [0.52, 0.62, 1.02], wardrobe: [0.55, 2.0, 0.28], wash: [0.36, 0.82, 0.24], chair: [0.22, 0.95, 0.24], table: [0.42, 0.78, 1.2], bench: [0.16, 0.46, 1.1], desk: [1.35, 1.08, 0.33], stove: [0.42, 1.0, 0.95], well: [0.66, 0.82, 0.66], sacks: [0.55, 0.85, 1.1], dresser: [0.6, 1.95, 0.24], clock: [0.28, 2.15, 0.22], hearth: [0.3, 1.35, 0.95], armchair: [0.4, 0.98, 0.42], barrel: [0.34, 0.85, 0.34], shelf: [0.2, 2.0, 1.3] };
export const THINGS: Thing[] = []; { let n = 0; const add = (k: Thing['k'], x: number, z: number, turn: number, f: number) => THINGS.push({ k, x: X + x, z, y: floorY(f), turn, f, n: n++ });
  for (const r of ROOMS) if (r.k) { const x = r.x - X, s = r.s, e = r.i === 1 ? 2.42 : 2.3; add('bed', x - e, s * 8.1, s > 0 ? 0 : Math.PI, r.k); if (r.k < 3 || r.i !== 1) add('bed', x + e, s * 8.1, s > 0 ? 0 : Math.PI, r.k); add('wardrobe', x - 2.35, s * 5.5, s > 0 ? 0 : Math.PI, r.k); add('wash', x + 1.45, s * 10.1, s > 0 ? Math.PI : 0, r.k); if ((r.k + r.i) % 2) add('chair', x - 1.5, s * 9.9, 0.4 * s, r.k); }
  for (const [x, z] of [[-3.7, -7.6], [-1.5, -7.6], [0.9, -7.6]]) { add('table', x, z, 0, 0); add('bench', x - 0.72, z, 0, 0); if (x > 0) add('bench', x + 0.72, z, 0, 0); } add('dresser', 1.6, -10.1, 0, 0); add('hearth', -9.0, -7.8, Math.PI / 2, 0);
  add('desk', 0, -3.75, 0, 0); add('clock', -3.0, -4.75, 0, 0); add('well', 4.25, -8.9, 0, 0); add('stove', 8.85, -8.3, 0, 0); add('dresser', 8.0, -5.5, Math.PI, 0); add('barrel', 3.7, -5.75, 0, 0); add('barrel', 4.45, -5.65, 0, 0);
  add('hearth', -9.0, 7.8, Math.PI / 2, 0); add('armchair', -7.9, 6.3, 2.2, 0); add('armchair', -8.0, 9.3, 0.9, 0); add('table', -4.2, 8.0, 0, 0); add('sacks', 8.7, 7.4, 0, 0); add('sacks', 7.5, 9.2, Math.PI / 2, 0); add('sacks', 3.95, 8.7, 0, 0); add('clock', 2.6, 5.55, Math.PI, 0); }
/** the yard: a wall round it, the house at its north side */
export const YARD = { x: 24, z1: 36, wall: 2.3 }, COACH = { x: X + 5.6, z: 23.5, turn: 0.5, hx: 1.05, hz: 2.3 }, POSTS = [{ x: X - 2.6, z: 14.6 }, { x: X + 2.6, z: 14.6 }], TROUGH = { x: X - 7.2, z: 17.5, hx: 0.45, hz: 1.4, h: 0.62 };
export function ground(x: number, z: number) { return inside(x, z) ? 0 : 0; }
/** a solid that comes and goes, by its name */
export interface Built { gap: Record<string, Solid>; slide: Record<string, Solid>; gate: Solid[]; cage: Solid[]; things: Map<Thing, Solid> }
export function build(s: Solids): Built {
  const o: Built = { gap: {}, slide: {}, gate: [], cage: [], things: new Map() }; for (const b of WALLS) s.add({ x: b.x, z: b.z, turn: 0, hx: b.hx, hz: b.hz, y0: b.y - b.hy, y1: b.y + b.hy, id: 'door_wall' });
  for (const t of STEPS) { s.add({ x: t.x, z: t.z, turn: 0, hx: t.hx, hz: t.hz, y0: t.k ? t.y - 0.26 : 0, y1: t.y }); /* the panel on its inner side */ s.add({ x: X + t.side * SX, z: t.z, turn: 0, hx: 0.04, hz: t.hz, y0: floorY(t.k) - (t.k ? SLAB : 0), y1: t.y + 0.95, id: 'gate_rail', thin: true }); }
  /* where the last flight ends nothing goes on: a rail round the hole */ for (const side of [-1, 1]) { s.add({ x: X + side * SX, z: 0, turn: 0, hx: 0.04, hz: SL, y0: floorY(3) - SLAB, y1: floorY(3) + 1.0, id: 'gate_rail', thin: true }); s.add({ x: X + side * (SX + HX - T / 2) / 2, z: -side * SL, turn: 0, hx: (HX - T / 2 - SX) / 2, hz: 0.04, y0: floorY(3) - SLAB, y1: floorY(3) + 1.0, id: 'gate_rail', thin: true }); }
  for (let k = 1; k < 4; k++) { const y = floorY(k), r = (x: number, z: number, hx: number, hz: number) => s.add({ x: X + x, z, turn: 0, hx, hz, y0: y - SLAB, y1: y + 1.02, id: 'gate_rail', thin: true }); for (const q of [-1, 1]) r(q * VX, 0, 0.04, VZ); r(0, -VZ, VX, 0.04); for (const q of [-1, 1]) r(q * (VX + 1.05) / 2, VZ, (VX - 1.05) / 2, 0.04); }
  for (let k = 0; k < 4; k++) o.gate.push(s.add({ x: X, z: VZ, turn: 0, hx: 1.05, hz: 0.035, y0: floorY(k), y1: floorY(k) + 1.3, id: 'gate_lift', thin: true }));
  /* the cage: its floor, its roof and its three sides go up and down (index 0 is the floor) */ const L = LIFT; o.cage.push(s.add({ x: L.x, z: L.z, turn: 0, hx: L.hx, hz: L.hz, y0: 0, y1: B, id: 'gate_cage' }), s.add({ x: L.x - L.hx, z: L.z, turn: 0, hx: 0.035, hz: L.hz, y0: B, y1: B + 1.05, id: 'gate_cage', thin: true }), s.add({ x: L.x + L.hx, z: L.z, turn: 0, hx: 0.035, hz: L.hz, y0: B, y1: B + 1.05, id: 'gate_cage', thin: true }), s.add({ x: L.x, z: L.z - L.hz, turn: 0, hx: L.hx, hz: 0.035, y0: B, y1: B + 1.05, id: 'gate_cage', thin: true }));
  for (const g of GAPS) o.gap[g.id] = s.add({ x: g.x, z: g.z, turn: 0, hx: g.w / 2, hz: 0.06, y0: g.y0, y1: g.y1, id: `leaf_${g.id}` });
  for (const d of SLIDES) { const y = floorY(d.k); o.slide[d.id] = s.add({ x: d.x + 1.3, z: d.z + d.s * 0.14, turn: 0, hx: 0.66, hz: 0.03, y0: y, y1: y + 2.3, id: d.id }); }
  for (const t of THINGS) { const [a, h, b] = SIZE[t.k]; o.things.set(t, s.add({ x: t.x, z: t.z, turn: t.turn, hx: a, hz: b, y0: t.y, y1: t.y + h, id: t.k === 'desk' ? 'counter_desk' : 'counter_' + t.k, ...(t.k === 'chair' ? { thin: true } : {}) })); }
  /* the yard */ const w = (x: number, z: number, hx: number, hz: number, h = YARD.wall) => s.add({ x: X + x, z, turn: 0, hx, hz, y0: 0, y1: h, id: 'gate_wall' }); w(-YARD.x, (YARD.z1 + HZ) / 2, 0.3, (YARD.z1 - HZ) / 2 + 0.3); w(YARD.x, (YARD.z1 + HZ) / 2, 0.3, (YARD.z1 - HZ) / 2 + 0.3); w(0, YARD.z1, YARD.x, 0.3); for (const q of [-1, 1]) w(q * (YARD.x + HX) / 2, HZ, (YARD.x - HX) / 2, 0.3); s.add({ x: COACH.x, z: COACH.z, turn: COACH.turn, hx: COACH.hx, hz: COACH.hz, y0: 0, y1: 2.4, id: 'gate_coach' }); for (const p of POSTS) s.add({ x: p.x, z: p.z, turn: 0, hx: 0.09, hz: 0.09, y0: 0, y1: 2.9, id: 'gate_post' }); s.add({ x: TROUGH.x, z: TROUGH.z, turn: 0, hx: TROUGH.hx, hz: TROUGH.hz, y0: 0, y1: TROUGH.h, id: 'counter_trough' });
  return o;
}
