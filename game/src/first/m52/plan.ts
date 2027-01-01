import type { Solid, Solids } from '../../foot/solids';
import { clamp, mix, noise, sm } from '../m18/plan';
import { at0, C, CARS, HORSE_AT, THINGS as IN51, type Piece } from '../m51/plan';
/* THE WHITE PLAIN, as numbers: u = x - 2000. North (- z) the line with its two tracks, where nothing is but a place for trains to pass each other. South of it the camp: seventeen carriages dragged over the snow into a ring, one gate towards the line, two small ones. West of it a birch wood. All of it ends where the snow stands up like a wave. No pictures here. */
export { C, CARS, clamp, mix, noise, sm }; export type P3 = { x: number; y: number; z: number }; export const X = 2000, hyp = Math.hypot, V = (x = 0, y = 0, z = 0): P3 => ({ x, y, z });
/** as far as he can go */ export const BOX = { u0: -150, u1: 104, z0: -86, z1: 92 };
/** the ring: how far its carriages stand from the middle, how many places it has, how high their floor lies above the snow */ export const RING = { R: 41.4, n: 18, y: 0.62, L: C.L - C.gap }, TRACK = [-61.2, -66.4] as const, LINE = { u0: -160.4 };
/** the platform he builds */ export const PLAT = { u0: -11, u1: 11, z0: -59.35, z1: -53.6, h: 0.34 };
const Q = Math.PI / 2, rad = Math.PI / 180;
/** the middle of a place in the ring, by its number (0 = the big gate, then clockwise as seen from above), and how the carriage is turned there */
export const slot = (s: number) => { const a = s * 20 * rad; return { u: RING.R * Math.sin(a), z: -RING.R * Math.cos(a), yaw: -a, a }; };
/** between place g and place g + 1 */ export const gap = (g: number) => { const a = (g + 0.5) * 20 * rad, r = RING.R / Math.cos(10 * rad); return { u: r * Math.sin(a), z: -r * Math.cos(a), yaw: -a, a }; };
/** the gaps that stay open: a sledge stands across them */ export const SMALL = [6, 11] as const; /** a point so far from the middle, in the direction of a gap */ export const atGap = (g: number, r: number): [number, number] => { const a = (g + 0.5) * 20 * rad; return [r * Math.sin(a), -r * Math.cos(a)]; };
/** in which place carriage i stands: the guard's van beside the gate, the major on its other side */ export const slotOf = (i: number) => i + 1, carAt = (s: number) => s - 1;
/** the carriage by what it is */ export const car = (k: string) => CARS.findIndex((c) => c.k === k);
/** where carriage i stands on the line (its middle) */ export const onLine = (i: number) => ({ u: LINE.u0 + 6.25 + i * C.L, z: TRACK[1], yaw: 0 }); export const ENGINE = onLine(17);

// ---------- the ground ----------
const height = (u: number, z: number) => { const r = hyp(u, z), edge = Math.max(BOX.u0 - u, u - BOX.u1, BOX.z0 - z, z - BOX.z1), flat = Math.max(sm(58, 49, r), sm(9, 5.5, Math.abs(z + 63.4)) * 1, sm(5, 2, Math.abs(z + 52)) * sm(22, 12, Math.abs(u)));
  let y = 1.5 * (noise(u / 27 + 4, z / 19 + 8) - 0.42) + 0.34 * (noise(u / 6.5 + 3, z / 5 + 1) - 0.5); /* ridges the wind has made */ y += 0.26 * (1 - Math.abs(2 * noise(u / 13 + z / 40, z / 6.5 + 7) - 1)); y *= 1 - flat; y += 3.4 * sm(-7, 5, edge) + 0.8 * sm(-7, 5, edge) * (noise(u / 9, z / 9) - 0.5); return y; };
const G = 1.25, U0 = -165, Z0 = -101.25, NU = 229, NZ = 167; let A: Float32Array | null = null;
export const NET = { G, U0, Z0, NU, NZ };
/** the drawn net itself: what one sees is what one stands on */
export const ground = (x: number, z: number) => { if (!A) { A = new Float32Array(NU * NZ); for (let j = 0; j < NZ; j++) for (let i = 0; i < NU; i++) A[j * NU + i] = height(U0 + i * G, Z0 + j * G); } const a = clamp((x - X - U0) / G, 0, NU - 1.001), b = clamp((z - Z0) / G, 0, NZ - 1.001), i = Math.floor(a), j = Math.floor(b), p = a - i, q = b - j, k = j * NU + i; return p + q < 1 ? A[k] + (A[k + 1] - A[k]) * p + (A[k + NU] - A[k]) * q : A[k + NU + 1] + (A[k + NU] - A[k + NU + 1]) * (1 - p) + (A[k + 1] - A[k + NU + 1]) * (1 - q); };
/** how far a ray gets before the ground */ export function ray(o: P3, d: P3, max: number) { let t = 0.35; while (t < max) { const h = o.y + d.y * t - ground(o.x + d.x * t, o.z + d.z * t); if (h < 0) return t; t += Math.max(0.3, h * 0.4); } return max; }

// ---------- a carriage, round its own middle ----------
export interface Bit { a: number; b: number; hx: number; hz: number; y0: number; y1: number; id: string; turn: number; round?: number }
/** in carriage i: what one bumps into. a along it, b across it (+ = towards the middle of the ring), y from its floor */
export function bits(i: number): Bit[] { const c = CARS[i], l: Bit[] = [], L = RING.L, h = L / 2, t = C.t / 2, W = C.W + t, H = C.H, add = (a: number, b: number, hx: number, hz: number, y0: number, y1: number, id: string, turn = 0, round?: number) => l.push({ a, b, hx, hz, y0, y1, id, turn, round });
  for (const s of [-1, 1]) { if (i === 0 && s > 0) { add(-h + 2.875, W, 2.875, t, -0.62, H + 0.1, 'gate_side'); add(h - 2.625, W, 2.625, t, -0.62, H + 0.1, 'gate_side'); add(0.25, W, 0.75, t, C.dh, H + 0.1, 'gate_side'); } else add(0, s * W, h, t, -0.62, H + 0.1, 'gate_side'); }
  add(0, 0, h, C.W, -0.34, 0, 'floor'); add(0, 0, h + 0.03, W + 0.1, H, H + 0.36, 'roof');
  for (const [e, a] of [[0, -h + t], [1, h - t]] as const) { const door = !(i === 17 && e); if (!door) { add(a, 0, t, C.W, -0.62, H, 'gate_end'); continue; } for (const s of [-1, 1]) add(a, s * (C.d + C.W) / 2, t, (C.W - C.d) / 2, -0.62, H, 'gate_end'); add(a, 0, t, C.d, C.dh, H, 'gate_end'); if (i === 0 && !e) add(a, 0, t, C.d, -0.62, C.dh, 'gate_end'); }
  const u0 = at0(i) + h; for (const g of IN51) { if (g.car !== i || g.air) continue; add(g.u - u0, g.z, g.hx, g.hz, g.y ? g.y : -0.3, g.y + g.h, 'in_' + g.k, Math.abs(g.turn) === Q ? 0 : g.turn, (['stove', 'stool', 'tuba'] as Piece[]).includes(g.k) ? g.hx : undefined); if (g.k === 'bench') add(g.u - Math.sin(g.turn) * 0.27 - u0, g.z, 0.035, g.hz, 0.3, 1.18, 'in_back'); }
  if (c.k === 'horse') for (const a of HORSE_AT) add(a - h, 0.86, 1.02, 0.33, 0, 1.75, 'gate_horse'); if (i === 17) { /* the front of the engine */ add(12.7 - h, 0, 3.1, 1.55, -0.9, 2.1, 'gate_boiler'); } return l; }
/** from a carriage's own place to the plain */ export const out = (p: { u: number; z: number; yaw: number }, a: number, b: number): [number, number] => { const c = Math.cos(p.yaw), s = Math.sin(p.yaw); return [p.u + a * c + b * s, p.z - a * s + b * c]; };

// ---------- what stands about ----------
export type Prop = 'birch' | 'fir' | 'fence' | 'pole' | 'poledown' | 'stack' | 'kettle' | 'log' | 'mast' | 'tent' | 'stone' | 'crate' | 'barrel' | 'post' | 'rail' | 'buffer' | 'heap';
export interface Thing { k: Prop; u: number; z: number; hx: number; hz: number; h: number; turn: number; round?: number; n: number; s?: Solid; /** only once the camp stands */ camp?: boolean }
const rnd = (() => { let s = 5281; return () => ((s = (s * 48271) % 2147483647) / 2147483647); })(); let num = 0;
const T = (k: Prop, u: number, z: number, hx: number, hz: number, h: number, turn = 0, round?: number, camp = false): Thing => ({ k, u, z, hx, hz, h, turn, round, n: num++, camp });
/** the wood in the west */ export const WOOD: [number, number][] = []; for (let i = 0; i < 4000 && WOOD.length < 96; i++) { const u = -146 + rnd() * 62, z = -34 + rnd() * 118; if (noise(u / 17 + 2, z / 17 + 5) < 0.44 + 0.3 * sm(-104, -86, u) || hyp(u + 118, z - 52) < 9 || WOOD.some(([a, b]) => hyp(a - u, b - z) < 3.1)) continue; WOOD.push([u, z]); }
/** the big fire in the middle, the small ones he can make outside: in front of the gates, and round the camp */ export const HEARTH = { u: 0, z: 0 }, PITS: [number, number][] = [...[0.5, 2.5, 4.5, 7.5, 9.5, 13, 15.5].map((s) => { const a = s * 20 * rad + 0.17; return [61 * Math.sin(a), -61 * Math.cos(a)] as [number, number]; })].map(([u, z]) => (z < -48 ? [u + Math.sign(u) * 6, -47] : [u, z]) as [number, number]);
export const TENT = { u: -118, z: 52, r: 2.6 }, WIND = { u: 62, z: 6 }; 
export const THINGS: Thing[] = [...WOOD.map(([u, z], i) => T(i % 7 === 3 ? 'fir' : 'birch', u, z, 0.17, 0.17, 5, i * 2.3, i % 7 === 3 ? 0.24 : 0.15)),
  /* a fence of old boards against the snow */ ...[0, 1, 2, 3, 4, 5].map((i) => T('fence', WIND.u + (i % 2) * 0.5, WIND.z - 10 + i * 3.1, 0.07, 1.35, 1.5, 0.12 * Math.sin(i * 2))),
  /* telegraph poles along the line; one lies */ ...[-140, -104, -68, 4, 40, 76].map((u) => T('pole', u, -70.6, 0.13, 0.13, 6.4, 0, 0.13)), T('poledown', -37.5, -50.3, 3.1, 0.14, 0.34, 0.16),
  T('tent', TENT.u, TENT.z, TENT.r, TENT.r, 3.2, 0, TENT.r), T('stone', -72, 30, 1.2, 0.9, 1.0, 0.4), T('stone', 70, 46, 1.5, 1.1, 1.3, 1.2), T('stone', 34, 74, 1.3, 1.2, 1.1, 2.2), T('stone', -46, 66, 1.1, 1.0, 0.9, 0.1),
  /* in the camp */ T('stack', -7.5, 4.5, 1.5, 0.65, 1.25, 0.5, undefined, true), T('kettle', 3.4, 2.6, 0.5, 0.5, 1.1, 0, 0.5, true), T('mast', -4.5, -7.5, 0.1, 0.1, 5.4, 0, 0.1, true), ...[0, 1, 2, 3, 4].map((i) => { const a = 0.5 + i * 1.26; return T('log', 3.5 * Math.sin(a) * 1.25, 3.5 * Math.cos(a) * 1.25, 0.95, 0.19, 0.42, a, undefined, true); }), T('crate', 9.5, -9, 0.5, 0.5, 0.9, 0.3, undefined, true), T('crate', 10.6, -8.2, 0.5, 0.5, 0.9, 0.1, undefined, true), T('barrel', -12, -3, 0.34, 0.34, 0.9, 0, 0.34, true), T('barrel', -12.9, -2.6, 0.34, 0.34, 0.9, 0, 0.34, true), T('heap', 15, 14, 1.8, 1.5, 1.15, 0.6, undefined, true), T('heap', -17, 12, 2.0, 1.4, 1.0, 1.9, undefined, true), T('heap', 6, 22, 1.6, 1.4, 1.2, 0.2, undefined, true), T('heap', -26, -12, 1.9, 1.3, 1.05, 2.6, undefined, true)];
export const thing = (k: Prop) => THINGS.find((t) => t.k === k)!;
const MOVE = new Set<Prop>(['birch', 'fir', 'pole', 'tent', 'mast', 'kettle']);

// ---------- what the ring is shut with ----------
export interface Wall { k: 'snow' | 'porch' | 'step' | 'sledge'; u: number; z: number; hx: number; hz: number; y0: number; y1: number; yaw: number; g: number }
export const WALLS: Wall[] = []; { const W = (k: Wall['k'], g: number, a: number, b: number, hx: number, hz: number, y0: number, y1: number) => { const p = gap(g), [u, z] = out(p, a, b); WALLS.push({ k, u, z, hx, hz, y0, y1, yaw: p.yaw, g }); };
  for (let g = 1; g < 17; g++) { if ((SMALL as readonly number[]).includes(g)) { W('sledge', g, 0, -1.15, 1.25, 0.42, -0.1, 0.98); continue; } W('porch', g, 0, 0.1, 0.98, 1.42, -0.5, 0.62); W('step', g, 0, 1.78, 0.72, 0.28, -0.5, 0.31); W('snow', g, 0, -1.05, 1.08, 0.46, -0.5, 2.25); W('snow', g, 0, -1.74, 1.5, 0.24, -0.5, 2.25); }
  { const [u, z] = out(slot(1), 0.25, 1.84); WALLS.push({ k: 'step', u, z, hx: 0.8, hz: 0.32, y0: -0.5, y1: 0.31, yaw: slot(1).yaw, g: 1 }); }
  /* the big gate: a wall of snow from both sides, four metres open */ const s0 = slot(0); for (const e of [-1, 1]) WALLS.push({ k: 'snow', u: e * 4.9, z: s0.z - 0.4, hx: 2.75, hz: 0.42, y0: -0.5, y1: 2.0, yaw: 0, g: 0 }); }
/** the gate's own sledge: pushed across it when it has to be shut */ export const BAR = { u: 0, z: slot(0).z - 0.4, hx: 2.1, hz: 0.45, h: 1.0 };

// ---------- the station ----------
export interface Piece52 { k: 'deck' | 'bench' | 'sign' | 'lamp' | 'bell' | 'hut' | 'clock'; u: number; z: number; hx: number; hz: number; y0: number; y1: number; round?: number }
/** what stands on the platform, in the order it is built */ export const STATION: Piece52[] = [{ k: 'deck', u: 0, z: (PLAT.z0 + PLAT.z1) / 2, hx: 11, hz: (PLAT.z1 - PLAT.z0) / 2, y0: -0.5, y1: PLAT.h }, { k: 'sign', u: 0, z: -54.3, hx: 1.9, hz: 0.1, y0: PLAT.h, y1: 3.1 }, { k: 'hut', u: 7.6, z: -55.0, hx: 1.9, hz: 1.0, y0: PLAT.h, y1: 2.75 }, { k: 'lamp', u: -5.2, z: -54.3, hx: 0.1, hz: 0.1, y0: PLAT.h, y1: 3.4, round: 0.1 }, { k: 'bell', u: -7.6, z: -54.3, hx: 0.14, hz: 0.14, y0: PLAT.h, y1: 2.5, round: 0.14 }, { k: 'bench', u: -2.9 - 7.0, z: -55.0, hx: 0.75, hz: 0.24, y0: PLAT.h, y1: 0.8 }];

// ---------- where they stand ----------
/** the Late, frozen: round the camp, all of them looking in */ export const ICE: { u: number; z: number; r: number }[] = []; { const ok = (u: number, z: number, d: number) => Math.abs(z + 63.5) > 6 && !(Math.abs(u) < 14 && z < -43) && u > BOX.u0 + 6 && u < BOX.u1 - 6 && z > BOX.z0 + 4 && z < BOX.z1 - 6 && !PITS.some((p) => hyp(p[0] - u, p[1] - z) < 2.4) && !THINGS.some((t) => hyp(t.u - u, t.z - z) < Math.max(t.hx, t.hz) + 0.8) && !ICE.some((q) => hyp(q.u - u, q.z - z) < d) && !(hyp(u - WIND.u, z - WIND.z) < 6) && ![6, 11].some((g) => { const [a, b] = atGap(g, 1); return (u * a + z * b) > 0 && Math.abs(u * b - z * a) < 1.6; }); for (let i = 0; i < 9000 && ICE.length < 330; i++) { const a = rnd() * 6.283, r = 51 + 44 * rnd() ** 1.25, u = r * Math.sin(a), z = r * Math.cos(a); if (ok(u, z, 1.25)) ICE.push({ u, z, r }); } ICE.sort((a, b) => a.r - b.r); }

export function build(q: Solids) { for (const t of THINGS) { const y = ground(X + t.u, t.z); t.s = q.add({ x: X + t.u, z: t.z, hx: t.hx, hz: t.hz, y0: y - 0.8, y1: y + t.h, turn: t.turn, id: MOVE.has(t.k) ? 'gate_' + t.k : t.k, ...(t.round ? { round: t.round } : {}) } as Solid); } }
export const inRing = (u: number, z: number, r = 39.5) => hyp(u, z) < r;
/** which carriage he's inside of, if they stand in the ring */ export const inside = (u: number, z: number, y: number) => { if (y < 0.5 || y > 2.6) return -1; for (let i = 0; i < 17; i++) { const p = slot(slotOf(i)), c = Math.cos(p.yaw), s = Math.sin(p.yaw), dx = u - p.u, dz = z - p.z, a = dx * c - dz * s, b = dx * s + dz * c; if (Math.abs(a) < RING.L / 2 && Math.abs(b) < C.W) return i; } return -1; };
