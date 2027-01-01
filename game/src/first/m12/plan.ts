import type { Solid, Solids } from '../../foot/solids';
/* THE PLAIN, as numbers: a loop of a fast river with grass up to the chest in it. In the east a neck of dry land, and two fords only the riders know. No pictures here.
   x and z in metres, the middle is X, 0; + z is north. */
export const X = 2000, AX = 112, AZ = 92, WATER = -1.15, BOX: [number, number, number, number] = [1882, 2126, -100, 100];
const mix = (a: number, b: number, t: number) => a + (b - a) * t; export const sm = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const h2 = (i: number, j: number) => { let n = Math.imul(i, 374761393) + Math.imul(j, 668265263); n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
export const noise = (x: number, y: number) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, s = f * f * (3 - 2 * f), t = g * g * (3 - 2 * g); return mix(mix(h2(i, j), h2(i + 1, j), s), mix(h2(i, j + 1), h2(i + 1, j + 1), s), t); };
/** how far out (1 = this side's bank) and in which direction, 0 = east */ export const ring = (x: number, z: number): [number, number] => { const u = (x - X) / AX, v = z / AZ, a = Math.atan2(v, u); return [Math.hypot(u, v) - 0.035 * Math.sin(3 * a + 1) - 0.02 * Math.sin(5 * a), a]; };
/** where on the ring */ export const onRing = (a: number, r: number): [number, number] => { const q = r + 0.035 * Math.sin(3 * a + 1) + 0.02 * Math.sin(5 * a); return [X + Math.cos(a) * q * AX, Math.sin(a) * q * AZ]; };
export const MID = 1.085, HALF = 0.085, FORD = [1.85, -1.75], NECK = 0.36;
/** 0 dry .. 1 the middle of the river */ export const river = (r: number, a: number) => (1 - sm(0.42, 1, Math.abs(r - MID) / HALF)) * sm(NECK, NECK + 0.16, Math.abs(a));
/** the nearest place in the middle of the river, for the mark */ export const stream = (p: { x: number; z: number }) => { let a = ring(p.x, p.z)[1]; if (Math.abs(a) < NECK + 0.25) a = (a < 0 ? -1 : 1) * (NECK + 0.25); const [x, z] = onRing(a, MID); return { x, y: height(x, z) + 2.4, z }; };
export const MOUND = { x: 1984, z: -40, r: 17, h: 3.0 };
export const height = (x: number, z: number) => { const [r, a] = ring(x, z), inn = 1 - sm(0.72, 0.95, r), out = sm(1.2, 3.2, r), m = Math.hypot(x - MOUND.x, z - MOUND.z) / MOUND.r, ford = FORD.reduce((b, f) => Math.max(b, 1 - sm(0.05, 0.13, Math.abs(a - f))), 0);
  return inn * (0.9 * (noise(x / 26 + 5, z / 26) - 0.5) + 0.25 * (noise(x / 7, z / 7 + 9) - 0.5)) + MOUND.h * (1 - sm(0.42, 1, m)) + out * (3 + 17 * noise(x / 150 + 3, z / 150)) * sm(1.2, 6, r) - river(r, a) * mix(2.7, 1.55, ford) - 0.25 * sm(0.9, 1, r) * (1 - out); };
/** three places for the camp */ export interface Site { id: 'stones' | 'mound' | 'bend'; name: string; x: number; z: number; /** sides that nature shuts, 0..7, 0 = east, on to the north */ shut: number[]; good: string }
export const SITES: Site[] = [
  { id: 'stones', name: 'The ring of stones', x: 1958, z: 14, shut: [2, 5, 7], good: 'Three sides stand already. But it lies in the open.' },
  { id: 'mound', name: 'The mound', x: MOUND.x, z: MOUND.z, shut: [], good: 'You see everybody first, and horses tire on the way up. No side is shut.' },
  { id: 'bend', name: 'The bend', x: 1927, z: 49, shut: [3, 4], good: 'The river guards your back. Nobody can get away there either.' }];
export const SIDES = ['east', 'northeast', 'north', 'northwest', 'west', 'southwest', 'south', 'southeast'], ROUND = 11.5;
/** where a side of the camp is, and how it lies */ export const side = (s: { x: number; z: number }, k: number, r = ROUND): [number, number, number] => { const a = k * Math.PI / 4; return [s.x + Math.cos(a) * r, s.z + Math.sin(a) * r, -a + Math.PI / 2]; };
export type Kind = 'stone' | 'rock' | 'wreck' | 'thorn' | 'drift' | 'log' | 'tent' | 'fence' | 'stakes';
export interface Thing { k: Kind; x: number; z: number; hx: number; hz: number; h: number; turn: number; id?: string; site?: string; s?: Solid; gone?: boolean; /** how much is left to take from it */ left?: number; seed: number }
const T = (k: Kind, x: number, z: number, hx: number, hz: number, h: number, turn = 0, more: Partial<Thing> = {}): Thing => ({ k, x, z, hx, hz, h, turn, seed: Math.round(x * 7 + z * 3), ...more });
/** what stands there from the start */
export function things(): Thing[] { const l: Thing[] = [];
  { const s = SITES[0]; for (const k of s.shut) { const a = k * Math.PI / 4; for (const [e, w, h] of [[-0.27, 1.3, 1.5], [0, 1.5, 1.75], [0.27, 1.35, 1.35]] as const) { const b = a + e; l.push(T('stone', s.x + Math.cos(b) * ROUND, s.z + Math.sin(b) * ROUND, w, 0.55, h, -b + Math.PI / 2)); } } l.push(T('stone', s.x - 8.2, s.z + 9, 0.8, 0.5, 2.3, 0.5)); }
  for (const [x, z, n, a] of [[2006, 22, 4, 0.5], [1968, -14, 4, 2.2], [2042, -26, 5, 1.1], [2030, 48, 4, 2.7]] as const) l.push(T('wreck', x, z, 0.85, 1.75, 1.3, a, { left: n, id: 'wreck' }));
  for (const [x, z] of [[1978, 30], [1987, 36], [1994, 6], [2016, -6], [2024, 12], [1940, -10], [1947, -22], [1962, -44], [2006, -48], [2022, -58], [1948, 40], [1968, 58], [1990, 62], [2050, 20], [2060, -8], [2020, 70], [1916, 12], [1922, -18]]) l.push(T('thorn', x, z, 0.95, 0.95, 1.5, x, { left: 2, id: 'thorn' }));
  for (const a of [2.3, 2.75, 3.3, -2.5, -2.1, -1.25, 1.3]) { const [x, z] = onRing(a, 0.955); l.push(T('drift', x, z, 1.5, 0.28, 0.5, -a, { left: 2, id: 'drift' })); }
  /* the neck: broken sandstone from bank to bank, one gap where the old road goes through */ for (let i = 0; i < 22; i++) { const z = -37 + i * 3.55; if (Math.abs(z) < 5) continue; l.push(T('rock', 2114 + 2.4 * Math.sin(i * 2.1), z, 1.9, 1.5, 1.9 + (i * 7 % 5) * 0.2, i * 1.3)); }
  for (const [x, z, h] of [[2034, 6, 1.3], [2066, 16, 1.6], [2078, -24, 1.5], [2012, 38, 1.2], [1990, -14, 1.2], [2052, -44, 1.5], [1934, 22, 1.2], [2088, 4, 1.4], [1972, -66, 1.4]]) l.push(T('rock', x, z, 1.2, 0.95, h, x * 1.7)); return l; }
export function add(S: Solids, t: Thing) { const y = height(t.x, t.z); t.s = S.add({ x: t.x, z: t.z, turn: t.turn, hx: t.hx, hz: t.hz, y0: y - 1, y1: y + t.h, id: t.id ?? t.k, ...(t.k === 'thorn' ? { round: t.hx } : {}) } as Solid); return t; }
export function drop(S: Solids, t: Thing) { t.gone = true; if (t.s) S.remove(t.s); t.s = undefined; }
/** how far a ray gets before the ground */ export function ray(o: { x: number; y: number; z: number }, d: { x: number; y: number; z: number }, max: number) { let t = 0.5; while (t < max) { const h = o.y + d.y * t - height(o.x + d.x * t, o.z + d.z * t); if (h < 0) return t; t += Math.max(0.4, h * 0.6); } return max; }
