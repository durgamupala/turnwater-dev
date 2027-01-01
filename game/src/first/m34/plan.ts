import type { Solid, Solids } from '../../foot/solids';
/* Mission 34, Two letters: the town hall that stands exactly halfway, as numbers. u = along the way from our town (west, minus) to Dala (east, plus), z = across it. The same list makes what one bumps into, what one sees and what the daylight falls through. */
export const X = 2000, hyp = Math.hypot, clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
/** the house, the hall in its middle, the garden round it */
export const HU = 20, HZ = 11, TOP = 5.2, LU = 8, LZ = 7.15, CEIL = 5.0, WING = 3.8, GU = 46, GZ = 34, GAP = 6;
/** the glass over the hall */ export const SKY = { u: 3, z: 1.6 }, CUP = { u: 3.3, z: 1.9, top: 12.4 };
export const EAVE = 5.35, RU = 20.6, RZ = 11.6, SLOPE = 0.42, RIDGE = EAVE + RZ * SLOPE;
/** how high the tiles lie */ export const roofAt = (u: number, z: number) => (Math.abs(u) < RU && Math.abs(z) < RZ ? EAVE + (RZ - Math.abs(z)) * SLOPE : -99);
/** he is up on the roof: then the ground under him is the roof */ export const up = { on: false };
/** meadows round the garden, rising slowly to woods */
export function land(u: number, z: number) { const d = hyp(Math.max(0, Math.abs(u) - GU - 1), Math.max(0, Math.abs(z) - GZ - 1)); if (d <= 0) return 0; const k = Math.min(1, d / 40); return k * k * (0.9 * Math.sin(u * 0.031 + 1) * Math.sin(z * 0.037 + 2) - 0.5) + 15 * Math.pow(Math.max(0, d - 40) / 160, 1.6); }
export function ground(x: number, z: number) { const u = x - X; if (up.on) { const r = roofAt(u, z); if (r > 0) return r; } return land(u, z); }
export const indoors = (u: number, z: number) => Math.abs(u) < HU && Math.abs(z) < HZ;

export type Room = 'hall' | 'gang' | 'hohl' | 'ante' | 'porch' | 'corner' | 'out';
export const room = (u: number, z: number): Room => { const a = Math.abs(u), b = Math.abs(z); if (a > HU || b > HZ) return 'out'; if (a < 8.15) return b < 7.25 ? 'hall' : b < 8.75 ? 'hohl' : 'gang'; if (b < 4.15) return a < 14 ? 'ante' : 'porch'; return 'corner'; };
/** the eight corner rooms, by what they are for */
export const ROOMS: { id: string; name: string; u: number; z: number }[] = [{ id: 'archive', name: 'Archive', u: -17, z: 7.5 }, { id: 'writing', name: 'Writing room', u: -11, z: 7.5 }, { id: 'kitchen', name: 'Kitchen', u: -17, z: -7.5 }, { id: 'pantry', name: 'Pantry', u: -11, z: -7.5 }, { id: 'court', name: 'Judge’s room', u: 17, z: 7.5 }, { id: 'weights', name: 'Weights and measures', u: 11, z: 7.5 }, { id: 'wash', name: 'Wash room', u: 17, z: -7.5 }, { id: 'lamps', name: 'Lamp room', u: 11, z: -7.5 }];
export const where = (u: number, z: number) => ROOMS.find((r) => Math.abs(r.u - u) < 3 && Math.abs(r.z - z) < 3.4);

export interface Box { x: number; y: number; z: number; hx: number; hy: number; hz: number; /** outer wall, inner wall, panelling of the hall, ceiling */ k: 'out' | 'in' | 'panel' | 'ceil' }
export const WALLS: Box[] = [];
interface Hole { m: number; w: number; lo?: number; hi: number }
const box = (u0: number, u1: number, y0: number, y1: number, z0: number, z1: number, k: Box['k']) => { if (u1 - u0 < 0.01 || y1 - y0 < 0.01 || z1 - z0 < 0.01) return; WALLS.push({ x: X + (u0 + u1) / 2, y: (y0 + y1) / 2, z: (z0 + z1) / 2, hx: (u1 - u0) / 2, hy: (y1 - y0) / 2, hz: (z1 - z0) / 2, k }); };
/** a wall that runs along 'u' or 'z' at c, from a to b, with holes in it */
function wall(ax: 'u' | 'z', c: number, a: number, b: number, y1: number, holes: Hole[], k: Box['k'], t: number) { const put = (p: number, q: number, lo: number, hi: number) => (ax === 'u' ? box(p, q, lo, hi, c - t / 2, c + t / 2, k) : box(c - t / 2, c + t / 2, lo, hi, p, q, k)); let p = a; for (const h of [...holes].sort((m, n) => m.m - n.m)) { put(p, h.m - h.w / 2, -0.3, y1); if (h.lo) put(h.m - h.w / 2, h.m + h.w / 2, -0.3, h.lo); put(h.m - h.w / 2, h.m + h.w / 2, h.hi, y1); p = h.m + h.w / 2; } put(p, b, -0.3, y1); }
/** windows: where the middle is, how large, which way the light comes in */
export interface Window { u: number; z: number; w: number; y0: number; y1: number; nx: number; nz: number }
export const WINDOWS: Window[] = []; const win = (u: number, z: number, w = 1.5): Hole => { const end = Math.abs(u) > HU - 0.5; WINDOWS.push({ u, z, w, y0: 0.95, y1: 2.85, nx: end ? -Math.sign(u) : 0, nz: end ? 0 : -Math.sign(z) }); return { m: end ? z : u, w, lo: 0.95, hi: 2.85 }; };
/** doors: where the middle is, how wide and high, whether they run along u or z */
export interface Gate { id: string; u: number; z: number; w: number; h: number; ax: 'u' | 'z'; /** where the hinge is, and to which side it opens */ hinge: 1 | -1; to: 1 | -1; two?: boolean; secret?: boolean }
export const GATES: Gate[] = [
  { id: 'fw', u: -HU, z: 0, w: 2.2, h: 2.8, ax: 'z', hinge: 1, to: 1, two: true }, { id: 'fe', u: HU, z: 0, w: 2.2, h: 2.8, ax: 'z', hinge: 1, to: -1, two: true }, { id: 'hw', u: -8.15, z: 0, w: 2, h: 2.8, ax: 'z', hinge: 1, to: -1, two: true }, { id: 'he', u: 8.15, z: 0, w: 2, h: 2.8, ax: 'z', hinge: 1, to: 1, two: true },
  { id: 'gn', u: 0, z: HZ, w: 1.8, h: 2.6, ax: 'u', hinge: 1, to: -1, two: true }, { id: 'gs', u: 0, z: -HZ, w: 1.8, h: 2.6, ax: 'u', hinge: 1, to: 1, two: true },
  ...([['pnw', -1, 1], ['pne', 1, 1], ['psw', -1, -1], ['pse', 1, -1]] as const).map(([id, s, e]): Gate => ({ id, u: s * 8.15, z: e * 8, w: 0.94, h: 2.1, ax: 'z', hinge: e as 1 | -1, to: s as 1 | -1, secret: true }))];
/** slits in the panelling: u of each, on both long sides */ export const SLITS = [-5, 0, 5], SLIT = { w: 0.56, y0: 1.18, y1: 1.64 };
{ const g = (id: string) => { const q = GATES.find((o) => o.id === id)!; return { m: q.ax === 'u' ? q.u : q.z, w: q.w, hi: q.h }; };
  /* outside */ for (const s of [-1, 1]) { wall('u', s * HZ, -HU - 0.15, HU + 0.15, TOP, [g(s > 0 ? 'gn' : 'gs'), ...[-17, -11, -5, 5, 11, 17].map((u) => win(u, s * HZ))], 'out', 0.3); wall('z', s * HU, -HZ + 0.15, HZ - 0.15, TOP, [g(s > 0 ? 'fe' : 'fw'), win(s * HU, 7.5), win(s * HU, -7.5)], 'out', 0.3); }
  /* the hall: panelling, the hollow behind it, the two passages to the garden */ for (const e of [-1, 1]) { wall('u', e * 7.25, -8, 8, CEIL + 0.2, SLITS.map((m) => ({ m, w: SLIT.w, lo: SLIT.y0, hi: SLIT.y1 })), 'panel', 0.2); wall('u', e * 8.75, -8, 8, WING + 0.2, [], 'in', 0.2); }
  for (const s of [-1, 1]) { wall('z', s * 8.15, -HZ + 0.15, HZ - 0.15, CEIL + 0.2, [g(s > 0 ? 'he' : 'hw'), { m: 8, w: 0.94, hi: 2.1 }, { m: -8, w: 0.94, hi: 2.1 }, { m: 9.87, w: 1.3, hi: 2.3 }, { m: -9.87, w: 1.3, hi: 2.3 }], 'in', 0.3); wall('z', s * 14, -HZ + 0.15, HZ - 0.15, WING + 0.2, [{ m: 0, w: 1.9, hi: 2.7 }, { m: 7.5, w: 1.5, hi: 2.3 }, { m: -7.5, w: 1.5, hi: 2.3 }], 'in', 0.24); for (const e of [-1, 1]) wall('u', e * 4.15, Math.min(s * 8.3, s * 19.85), Math.max(s * 8.3, s * 19.85), WING + 0.2, [{ m: s * 9.3, w: 1.3, hi: 2.3 }, { m: s * 17, w: 1.3, hi: 2.3 }], 'in', 0.2); }
  /* ceilings */ for (const s of [-1, 1]) { box(Math.min(s * 8.3, s * 19.85), Math.max(s * 8.3, s * 19.85), WING, WING + 0.2, -10.85, 10.85, 'ceil'); for (const e of [-1, 1]) { const a = e * 8.65, b = e * 7.35; box(-8, 8, 2.9, 3.1, Math.min(a, b), Math.max(a, b), 'ceil'); } box(-8, 8, WING, WING + 0.2, Math.min(s * 8.85, s * 10.85), Math.max(s * 8.85, s * 10.85), 'ceil'); box(Math.min(s * SKY.u, s * 8), Math.max(s * SKY.u, s * 8), CEIL, CEIL + 0.2, -LZ, LZ, 'ceil'); box(-SKY.u, SKY.u, CEIL, CEIL + 0.2, Math.min(s * SKY.z, s * LZ), Math.max(s * SKY.z, s * LZ), 'ceil'); } }

/** what stands about. hx, hz = half sizes before it is turned, h = its height; free = one walks through it (a rug, a picture) */
export interface Thing { k: string; u: number; z: number; yaw: number; hx: number; hz: number; h: number; y?: number; n: number; free?: boolean; thin?: boolean; /** it can be moved or go away: its solid has this name */ id?: string }
export const THINGS: Thing[] = []; let num = 0; const t = (k: string, u: number, z: number, yaw: number, hx: number, hz: number, h: number, o: Partial<Thing> = {}) => { THINGS.push({ k, u, z, yaw, hx, hz, h, n: ++num, ...o }); }, Q = Math.PI / 2;
/** the two halves of the table: each town brought one */ export const HALF = { hu: 0.68, hz: 2.2, h: 0.78, at: [2.27, -2.27] }, SEATS = [-3.6, -2.5, -1.25, 1.25, 2.5, 3.6];
{ /* the hall */ for (const s of [-1, 1]) { for (const e of [-1, 1]) { t('pillar', s * 6.1, e * 3.6, 0, 0.3, 0.3, 5); t('stove', s * 7.45, e * 5.9, -s * Q, 0.5, 0.42, 2.3); } t('bench', s * 7.55, 2.6, Q, 1.1, 0.24, 0.47); t('bench', s * 7.55, -2.6, Q, 1.1, 0.24, 0.47); }
  for (const e of [-1, 1]) for (const u of [-2.5, 2.5]) { t('clockbank', u, e * 6.85, e > 0 ? Math.PI : 0, 1.0, 0.26, 0.9); }
  /* the ante rooms: racks, benches, a desk */ for (const s of [-1, 1]) { t('rack', s * 11.2, 3.78, Math.PI, 1.0, 0.24, 1.55, { id: 'rack' }); t('bench', s * 11.2, -3.72, 0, 1.1, 0.24, 0.47); t('coats', s * 16.9 + s * 2.1, 3.1, -s * Q, 0.8, 0.2, 1.8); t('desk', s * 18.9, -2.7, -s * Q, 0.85, 0.42, 0.78); }
  /* archive */ for (const z of [5.9, 7.1, 8.3]) t('files', -16.6, z, 0, 1.3, 0.2, 2.05); t('chest', -19.3, 10.2, Q, 0.55, 0.3, 0.6);
  /* writing room */ for (const u of [-12.5, -10.0]) { t('desk', u, 9.95, Math.PI, 0.85, 0.42, 0.78); t('chair', u, 9.05, Math.PI, 0.24, 0.24, 0.92, { thin: true }); } t('files', -12.84, 4.55, 0, 1.0, 0.2, 2.05);
  /* kitchen */ t('range', -19.2, -6.0, Q, 0.9, 0.42, 0.9); t('table', -16.8, -7.6, 0, 1.1, 0.5, 0.8); t('dresser', -17.6, -10.5, 0, 0.75, 0.26, 1.95); t('barrel', -14.7, -10.3, 0, 0.32, 0.32, 0.9);
  /* pantry */ t('files', -11.4, -10.5, 0, 1.3, 0.2, 2.05); t('sacks', -13.2, -5.2, 0, 0.5, 0.45, 0.75); t('barrel', -9.0, -10.3, 0, 0.32, 0.32, 0.9); t('crate', -13.2, -9.9, 0.2, 0.42, 0.42, 0.7);
  /* judge's room */ t('desk', 17, 9.3, Math.PI, 1.1, 0.5, 0.8); t('chair', 17, 10.25, Math.PI, 0.26, 0.26, 1.15, { thin: true }); t('files', 19.45, 5.2, -Q, 0.75, 0.2, 2.05);
  /* weights */ t('scales', 11.2, 7.4, 0, 0.75, 0.4, 1.0); t('files', 12.84, 4.55, 0, 1.0, 0.2, 2.05); t('chest', 13.3, 10.2, 0, 0.5, 0.3, 0.6);
  /* wash room */ t('tub', 17.6, -9.6, 0, 0.9, 0.42, 0.62); t('pump', 19.3, -5.2, -Q, 0.28, 0.28, 1.2); t('table', 15.3, -10.2, 0, 0.8, 0.42, 0.8);
  /* lamp room */ t('lampshelf', 11.6, -10.5, 0, 1.3, 0.2, 2.05); t('barrel', 13.3, -9.6, 0, 0.32, 0.32, 0.9); t('barrel', 13.4, -6.4, 0, 0.32, 0.32, 0.9); t('crate', 13.2, -5.0, 0.1, 0.42, 0.42, 0.7); }
/* the garden: the same on both sides of the line, as two towns would have it */
for (const s of [-1, 1]) for (const e of [-1, 1]) { t('box', s * 9, e * 17.5, 0, 1.5, 0.55, 1.0); t('box', s * 20, e * 17.5, 0, 1.5, 0.55, 1.0); t('box', s * 27.5, e * 8.5, Q, 1.5, 0.55, 1.0); t('hedge', s * 14, e * 24.5, 0, 4.2, 0.5, 1.15); t('hedge', s * 33.5, e * 17, Q, 4.2, 0.5, 1.15); t('seat', s * 5.2, e * 13.2, e > 0 ? Math.PI : 0, 0.95, 0.3, 0.48); t('hedge', s * 33.5, e * 6, Q, 2.6, 0.5, 1.15); }
for (const s of [-1, 1]) { t('cart', s * 25, 27, 0.15 * s, 1.9, 0.95, 1.9); t('cart', s * 24, -27.5, -0.2 * s, 1.9, 0.95, 1.9); t('wagon', s * 40.3, 2.2, 0.25, 2.1, 1.0, 1.75); t('wagon', s * 40.6, -3.4, -0.18, 2.1, 1.0, 1.75); }
for (const s of [-1, 1]) { t('tall', s * 7.62, 4.4, s * Q, 0.3, 0.2, 2.25); for (const z of [15.87, -16.17]) t('post', s * 2.2, z, 0, 0.6, 0.06, 1.7); } t('ammo', 1.9, 12.3, 0, 0.42, 0.3, 0.62); t('well', 0, 24.8, 0, 0.95, 0.95, 0.85); t('statue', 0, -21, 0, 0.9, 0.9, 1.1);
/** trees: u, z, kind (2 = poplar), size */ export const TREES: [number, number, number, number][] = []; for (const s of [-1, 1]) for (const e of [-1, 1]) { for (let i = 0; i < 4; i++) TREES.push([s * (12 + i * 9.4), e * 31.2, 2, 0.95 + 0.06 * ((i * 7) % 4)]); TREES.push([s * 21.5, e * 23.4, 0, 1.0], [s * 38.5, e * 25.5, 0, 1.1], [s * 7.6, e * 28.4, 1, 1.0]); }
/** chimneys and dormers up on the roof: u, z, hu, hz, top */ export const STACKS: [number, number, number, number, number][] = [[-15.5, 2.2, 0.55, 0.42, 11.6], [15.5, -2.2, 0.55, 0.42, 11.6], [-8.2, -3.4, 0.55, 0.42, 11.0], [8.2, 3.4, 0.55, 0.42, 11.0], [-11.8, 6.4, 0.8, 1.0, 9.3], [11.8, 6.4, 0.8, 1.0, 9.3], [-11.8, -6.4, 0.8, 1.0, 9.3], [11.8, -6.4, 0.8, 1.0, 9.3]];
export const FLAGS: [number, number][] = [[-19.6, 0], [19.6, 0]];
/** the hole in the north wall when the pale column comes */ export const RUBBLE: [number, number, number, number, number][] = [[-5.0, 34.2, 1.0, 0.9, 1.0], [5.1, 34.0, 0.95, 0.9, 1.1], [-3.0, 31.6, 0.8, 0.5, 0.8], [3.4, 31.4, 0.9, 0.5, 0.75]];
export interface Built { gates: Record<string, { shut: Solid; open: Solid[] }>; gap: Solid; rubble: Solid[]; halves: Solid[]; box: Solid; /** the house as one sees it from above */ }
/** everything solid */
export function build(q: Solids): Built { const add = (u: number, z: number, hx: number, hz: number, y0: number, y1: number, id: string, more: Partial<Solid> = {}) => q.add({ x: X + u, z, hx, hz, y0, y1, turn: 0, id, ...more });
  for (const w of WALLS) q.add({ x: w.x, z: w.z, hx: w.hx, hz: w.hz, y0: w.y - w.hy, y1: w.k === 'ceil' ? w.y + w.hy : w.y + w.hy >= WING ? TOP : w.y + w.hy, turn: 0, id: 'wall34' });
  /* glass in the windows: nobody climbs through */ for (const w of WINDOWS) add(w.u, w.z, w.nz ? w.w / 2 : 0.05, w.nz ? 0.05 : w.w / 2, w.y0, w.y1, 'pane', { thin: true });
  for (const g of THINGS) { if (g.free) continue; add(g.u, g.z, g.hx, g.hz, g.y ?? 0, (g.y ?? 0) + g.h, g.id ?? g.k, { turn: g.yaw, thin: g.thin, ...(g.k === 'well' || g.k === 'statue' || g.k === 'barrel' || g.k === 'pillar' ? { round: g.hx } : {}) }); }
  for (const [u, z, , s] of TREES) add(u, z, 0.3 * s, 0.3 * s, -0.5, 5, 'tree', { round: 0.3 * s });
  /* the wall round the garden, too high to climb */ for (const s of [-1, 1]) { for (const e of [-1, 1]) add(s * GU, e * (GZ + 2.4) / 2, 0.3, (GZ - 2.4) / 2 + 0.3, -1, 3.4, 'ring'); add(s * GU, 0, 0.35, 2.5, -1, 3.4, 'ringgate'); } add(0, -GZ, GU, 0.3, -1, 3.4, 'ring'); for (const s of [-1, 1]) add(s * (GU + GAP) / 2, GZ, (GU - GAP) / 2, 0.3, -1, 3.4, 'ring'); const gap = add(0, GZ, GAP, 0.3, -1, 3.4, 'gap');
  const rubble = RUBBLE.map(([u, z, a, b, h]) => add(u, z, a, b, -0.5, h, 'rubble', { off: true }));
  const halves = HALF.at.map((z) => add(0, z, HALF.hu, HALF.hz, 0, HALF.h, 'half'));
  /* the roof: in steps just under the tiles, so that nobody shoots through it */ for (const e of [-1, 1]) for (let i = 0; i < 12; i++) { const z0 = RZ * i / 12, z1 = RZ * (i + 1) / 12, y = EAVE + (RZ - z1) * SLOPE - 0.03; if (i < 2) { for (const s of [-1, 1]) add(s * (RU + CUP.u) / 2, e * (z0 + z1) / 2, (RU - CUP.u) / 2, (z1 - z0) / 2, EAVE - 0.05, y, 'tiles'); } else add(0, e * (z0 + z1) / 2, RU, (z1 - z0) / 2, EAVE - 0.05, y, 'tiles'); }
  for (const s of [-1, 1]) { add(s * (CUP.u - 0.1), 0, 0.1, CUP.z, 5.2, CUP.top, 'cupola'); add(0, s * (CUP.z - 0.1), CUP.u, 0.1, 5.2, CUP.top, 'cupola'); add(s * 1.65, 0, 1.65, CUP.z, CUP.top - 0.1, CUP.top + 1.2, 'cupola'); }
  for (const [u, z, a, b, h] of STACKS) add(u, z, a, b, EAVE, h, 'stack'); for (const [u, z] of FLAGS) add(u, z, 0.07, 0.07, EAVE, 14.5, 'pole', { round: 0.07 });
  const gates: Built['gates'] = {}; for (const g of GATES) { const H = g.w / 2, along = g.ax === 'u', shut = add(g.u, g.z, along ? H : 0.06, along ? 0.06 : H, 0, g.h, g.id), leaves = g.two ? [-1, 1] : [g.hinge], L = g.two ? H : g.w, open = leaves.map((s) => { const a = s * (H - 0.03), b = g.to * (L / 2 + 0.1); return along ? add(g.u + a, g.z + b, 0.03, L / 2, 0, g.h, g.id + 'o', { thin: true, off: true }) : add(g.u + b, g.z + a, L / 2, 0.03, 0, g.h, g.id + 'o', { thin: true, off: true }); }); gates[g.id] = { shut, open }; }
  return { gates, gap, rubble, halves, box: add(0, -6.75, 0.3, 0.21, 0, 1.05, 'sealbox', { off: true }) }; }
