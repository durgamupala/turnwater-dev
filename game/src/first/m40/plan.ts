import type { Solid, Solids } from '../../foot/solids';
/* Mission 40, The burning archive: a library six floors high round an open well, as numbers. u = west (minus) to east, z = north (minus) to south, k = the floor, 0 to 5. The same lists make what one bumps into and what one sees. */
export const X = 2000, hyp = Math.hypot, clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
/** half the house inside, the thickness of its walls, a storey, how thick a floor is */
export const HU = 13, HZ = 9, T = 0.5, H = 4.2, SL = 0.34, N = 6, TOP = N * H;
/** the open well in the middle */ export const WU = 4.5, WZ = 3.2;
/** the stairs: east goes up towards the south, west towards the north */
export const STAIR = { u0: 11.35, u1: HU, a: -4, b: 2.95, n: 21 };
/** the square round it lies lower; its edge */ export const LOW = -0.6, GU = 27, GN = 21, GS = 34;
/** the book lift in the north wall */ export const LIFT = { u: 0, z: -8.35, hu: 0.75, hz: 0.65, at: [0, -6.95] as [number, number] };
export const inside = (u: number, z: number) => Math.abs(u) < HU + T && Math.abs(z) < HZ + T;
export const well = (u: number, z: number, m = 0) => Math.abs(u) < WU - m && Math.abs(z) < WZ - m;
/** over the hole a stair comes up through; side 1 east, -1 west */
export const hole = (u: number, z: number, m = 0) => { const s = Math.sign(u), q = z * s; return Math.abs(u) > STAIR.u0 - m && Math.abs(u) < STAIR.u1 && q > STAIR.a - m && q < STAIR.b + m; };
export const level = (y: number) => clamp(Math.floor((y + 0.7) / H), 0, N - 1);
/** the ground with nothing on it: the lowest floor; all upper floors are solid things (Solids.floor finds them) */
export function ground(x: number, z: number) { return inside(x - X, z) ? 0 : LOW; }
/** a floor is there at this place on floor k */ export const floorAt = (k: number, u: number, z: number) => Math.abs(u) < HU && Math.abs(z) < HZ && (k === 0 || !well(u, z) && !hole(u, z));

// ---------- floors, cut round well and stairs ----------
export interface Flat { u0: number; u1: number; z0: number; z1: number }
export const FLAT: Flat[] = [
  { u0: -HU, u1: HU, z0: -HZ, z1: -STAIR.b - 1.05 }, { u0: -HU, u1: HU, z0: 4, z1: HZ },
  /* between: north strip, south strip, left and right of the well */ { u0: -STAIR.u0, u1: STAIR.u0, z0: -4, z1: -WZ }, { u0: -STAIR.u0, u1: STAIR.u0, z0: WZ, z1: 4 }, { u0: -STAIR.u0, u1: -WU, z0: -WZ, z1: WZ }, { u0: WU, u1: STAIR.u0, z0: -WZ, z1: WZ },
  /* where one arrives */ { u0: STAIR.u0, u1: HU, z0: STAIR.b, z1: 4 }, { u0: -HU, u1: -STAIR.u0, z0: -4, z1: -STAIR.b }];

// ---------- doors and windows ----------
export interface Gate { id: string; u: number; z: number; w: number; h: number; s: 1 | -1 }
/** the front, to the square, and the small one at the back */
export const GATES: Gate[] = [{ id: 'front', u: 0, z: HZ + T / 2, w: 2.4, h: 3.0, s: 1 }, { id: 'back', u: -6.5, z: -HZ - T / 2, w: 1.3, h: 2.3, s: -1 }];
export interface Window { u: number; z: number; k: number; w: number; y0: number; y1: number; nx: number; nz: number }
export const WINDOWS: Window[] = [];
for (let k = 0; k < N; k++) { for (const s of [-1, 1]) { for (const u of [-10, -5, 0, 5, 10]) { if (!u && (s < 0 || k === 0)) continue; WINDOWS.push({ u, z: s * (HZ + T / 2), k, w: 1.5, y0: 1.0, y1: 3.3, nx: 0, nz: -s }); } for (const z of [-6.6, 6.6]) WINDOWS.push({ u: s * (HU + T / 2), z, k, w: 1.3, y0: 1.0, y1: 3.3, nx: -s, nz: 0 }); } }
/** the window on the first floor that one reaches from the cart of hay */ export const LOW_WINDOW = { u: 10, k: 1 };

// ---------- what stands about ----------
export type Kind = 'rack' | 'wall' | 'table' | 'chest' | 'desk' | 'draw' | 'counter' | 'globe' | 'bench' | 'cart' | 'seat' | 'stand';
/** half sizes along its own x, its own z, height */
export const SIZE: Record<Kind, [number, number, number]> = { rack: [1.1, 0.29, 2.3], wall: [0.82, 0.21, 3.0], table: [1.3, 0.5, 0.78], chest: [0.78, 0.48, 1.08], desk: [0.85, 0.42, 1.08], draw: [0.8, 0.5, 1.05], counter: [1.5, 0.36, 1.12], globe: [0.42, 0.42, 1.25], bench: [1.0, 0.22, 0.46], cart: [0.5, 0.3, 0.95], seat: [0.22, 0.22, 0.46], stand: [0.17, 0.17, 1.03] };
export interface Thing { k: number; t: Kind; u: number; z: number; yaw: number; n: number }
/** little round stands: with a bell on the maps floor, with things of hers on the drawings floor */ export const BELLS: [number, number][] = [[-10.2, 4.9], [10.2, -4.9], [1.5, 5.5]], HERS: [number, number][] = [[-6.4, 0], [6.4, 0], [2.3, 4.9]], CANS: [number, number][] = [[-1.0, 4.6], [-1.45, 4.2], [1.5, 4.4], [-3.0, -4.2], [3.0, -4.6]];
/** boxes of sand against fire, in two corners of every upper floor */ export const SAND: [number, number][] = [[12.3, -8.45], [-12.3, 8.45]];
export const THINGS: Thing[] = []; const Q = Math.PI / 2; let nr = 0;
const put = (k: number, t: Kind, u: number, z: number, yaw = 0) => { THINGS.push({ k, t, u, z, yaw, n: nr++ }); }, both = (f: (s: 1 | -1) => void) => { f(1); f(-1); };
/** everything full of paper: it burns */ export const PAPER: Kind[] = ['rack', 'wall', 'chest', 'draw'];
for (let k = 0; k < N; k++) both((s) => { /* tall shelves between the windows */ for (const u of [6.66, 8.34]) { put(k, 'wall', s * u, HZ - 0.22, Math.PI); if (k || s * u !== -6.66) put(k, 'wall', s * u, -HZ + 0.22, 0); } for (const u of [1.72, 3.38]) { if (k || u > 2) put(k, 'wall', s * u, HZ - 0.22, Math.PI); put(k, 'wall', s * u, -HZ + 0.22, 0); } });
/* 5 births */ for (const u of [5.2, 7.2, 9.2]) both((s) => { put(5, 'rack', s * u, 5.9, Q); put(5, 'rack', s * u, -5.9, Q); }); put(5, 'desk', 0, 5.6, 0); both((s) => { put(5, 'table', s * 8, 0, Q); put(5, 'globe', s * 2.6, 5.8); put(5, 'cart', s * 3.2, -5.0, 0.3 * s); });
/* 4 newspapers: long lanes */ both((s) => { for (const z of [-1.9, 0, 1.9]) { put(4, 'rack', s * 7.0, z, 0); put(4, 'rack', s * 9.25, z, 0); } for (const u of [3.4, 5.6, 7.8]) { put(4, 'rack', s * u, 5.9, Q); put(4, 'rack', s * u, -5.9, Q); } put(4, 'bench', s * 1.5, 5.4, Q); });
/* 3 maps: low chests, one can see over them */ both((s) => { for (const u of [6.6, 9.0]) for (const z of [-1.7, 1.0]) put(3, 'chest', s * u, z, 0); for (const u of [3.2, 6.0, 8.8]) { put(3, 'chest', s * u, 5.6, 0); } put(3, 'rack', s * 5.2, -5.9, Q); put(3, 'rack', s * 7.2, -5.9, Q); put(3, 'rack', s * 9.2, -5.9, Q); put(3, 'globe', s * 9.9, 7.2); }); put(3, 'desk', 0, 5.9, 0); for (const [u, z] of BELLS) put(3, 'stand', u, z);
/* 2 letters: racks behind one another like dominoes */ both((s) => { for (const u of [1.9, 3.8, 5.7, 7.6, 9.5]) put(2, 'rack', s * u, 5.9, Q); for (const u of [3.8, 5.7, 7.6, 9.5]) put(2, 'rack', s * u, -5.9, Q); put(2, 'counter', s * 7.7, -1.5, 0); put(2, 'counter', s * 7.7, 1.5, 0); });
/* 1 drawings */ both((s) => { for (const u of [6.4, 9.0]) for (const z of [-1.5, 1.5]) put(1, 'draw', s * u, z, 0); for (const u of [5.2, 7.4, 9.6]) put(1, 'chest', s * u, 5.7, Q); for (const u of [4.0, 6.0, 8.0]) put(1, 'rack', s * u, -5.9, Q); put(1, 'globe', s * 2.9, 6.6); }); put(1, 'desk', 0, 5.7, 0); for (const [u, z] of HERS) put(1, 'stand', u, z);
/* 0 the reading hall: also where the well stands open above */ both((s) => { for (const z of [-4.9, -1.6, 1.7]) put(0, 'table', s * 7.4, z, 0); put(0, 'counter', s * 3.3, 5.6, 0); put(0, 'bench', s * 11.9, 7.2, Q); put(0, 'rack', s * 9.6, 5.9, Q); put(0, 'table', s * 1.9, 0, Q); });
export const things = (k: number, ...t: Kind[]) => THINGS.filter((q) => q.k === k && (!t.length || t.includes(q.t)));
/** lamps with green shades hang here on every floor: u, height over the floor, z */
export const LAMPS: [number, number, number][] = [[-8, 2.95, 5.4], [0, 2.95, 5.4], [8, 2.95, 5.4], [-8, 2.95, -5.4], [0, 2.95, -5.9], [8, 2.95, -5.4], [-8, 2.95, 0], [8, 2.95, 0]];

// ---------- things outside ----------
export interface Out { t: 'cart' | 'truck' | 'bench' | 'well' | 'tree' | 'lamp' | 'crate' | 'board'; u: number; z: number; yaw: number; hx: number; hz: number; h: number }
export const OUT: Out[] = [{ t: 'cart', u: 10.0, z: 11.35, yaw: 0, hx: 1.6, hz: 0.95, h: 1.75 }, { t: 'crate', u: 12.2, z: 11.2, yaw: 0, hx: 0.5, hz: 0.5, h: 0.85 }, { t: 'truck', u: -7, z: 16, yaw: 0.0, hx: 3.0, hz: 1.05, h: 2.5 }, { t: 'well', u: 0, z: 23, yaw: 0, hx: 1.9, hz: 1.9, h: 0.75 }, { t: 'bench', u: 6, z: 20.5, yaw: 0.5, hx: 1.0, hz: 0.24, h: 0.46 }, { t: 'bench', u: -6.5, z: 24.5, yaw: -0.5, hx: 1.0, hz: 0.24, h: 0.46 }, { t: 'crate', u: -2.9, z: 13.6, yaw: 0.3, hx: 0.5, hz: 0.5, h: 0.95 }, { t: 'crate', u: 4.2, z: 14.4, yaw: -0.2, hx: 0.5, hz: 0.5, h: 0.95 }, { t: 'crate', u: -9.2, z: -12.2, yaw: 0.2, hx: 0.5, hz: 0.5, h: 0.95 },
  ...([[-15, 12], [15, 12], [-15, 27], [15, 27]] as const).map(([u, z]): Out => ({ t: 'tree', u, z, yaw: u, hx: 0.26, hz: 0.26, h: 4 })), ...([[-4.2, 12.2], [7.2, 12.4], [-18, 20], [18, 20]] as const).map(([u, z]): Out => ({ t: 'lamp', u, z, yaw: 0, hx: 0.12, hz: 0.12, h: 3.6 })), { t: 'board', u: -2.6, z: 11.3, yaw: 0, hx: 0.55, hz: 0.12, h: 1.9 }];
/** houses round the square: what closes it */ export interface House { u: number; z: number; hx: number; hz: number; h: number; face: 0 | 1 | 2 | 3; c: number }
export const HOUSES: House[] = []; { const C = [0xcabf9f, 0xb9c0b0, 0xc9b091, 0xbfb8a8, 0xd2c6a8, 0xaeb6b8]; let i = 0; for (let u = -24; u <= 24; u += 8) { HOUSES.push({ u, z: GS + 4, hx: 4, hz: 4, h: 6.7 + (i * 37 % 7) * 0.62, face: 0, c: C[i++ % 6] }); HOUSES.push({ u, z: -GN - 4, hx: 4, hz: 4, h: 6.7 + (i * 53 % 7) * 0.62, face: 2, c: C[i++ % 6] }); } for (const s of [-1, 1]) for (let z = -GN + 3.5; z < GS + 3; z += 7.9) HOUSES.push({ u: s * (GU + 4), z: z + 0.45, hx: 4, hz: 3.95, h: 6.8 + (i * 29 % 7) * 0.62, face: s > 0 ? 1 : 3, c: C[i++ % 6] }); }
/** four half columns in front of the library: u, z */ export const PILLARS: [number, number][] = [-3.55, -2.05, 2.05, 3.55].map((u) => [u, HZ + T + 0.36]);

/** everything one bumps into */
export interface Built { gates: Record<string, Solid>; things: Map<number, Solid>; flip: Solid; beams: Solid[]; window: Solid }
export const edge = { rail: 1.08 };
export function build(S: Solids): Built {
  const box = (u0: number, u1: number, y0: number, y1: number, z0: number, z1: number, more: Partial<Solid> = {}) => S.add({ x: X + (u0 + u1) / 2, z: (z0 + z1) / 2, turn: 0, hx: (u1 - u0) / 2, hz: (z1 - z0) / 2, y0, y1, ...more });
  /* walls: whole, the panes are as hard as the bricks; only the doors are open, and one window */
  const wall = (s: 1 | -1) => { const g = GATES.find((q) => q.s === s)!, z0 = s > 0 ? HZ : -HZ - T, z1 = z0 + T, lw = s > 0 ? [LOW_WINDOW.u - 0.75, LOW_WINDOW.u + 0.75, H + 1.0, H + 3.3] : null; const e = HU + T; box(-e, g.u - g.w / 2, LOW - 0.3, TOP + 1, z0, z1); box(g.u - g.w / 2, g.u + g.w / 2, g.h, TOP + 1, z0, z1); if (lw) { box(g.u + g.w / 2, lw[0], LOW - 0.3, TOP + 1, z0, z1); box(lw[0], lw[1], LOW - 0.3, lw[2], z0, z1); box(lw[0], lw[1], lw[3], TOP + 1, z0, z1); box(lw[1], e, LOW - 0.3, TOP + 1, z0, z1); } else box(g.u + g.w / 2, e, LOW - 0.3, TOP + 1, z0, z1); };
  wall(1); wall(-1); for (const s of [-1, 1]) box(s > 0 ? HU : -HU - T, s > 0 ? HU + T : -HU, LOW - 0.3, TOP + 1, -HZ, HZ);
  const window = box(LOW_WINDOW.u - 0.75, LOW_WINDOW.u + 0.75, H + 1.0, H + 3.3, HZ + 0.2, HZ + 0.3, { id: 'lowwin' });
  for (let k = 1; k <= N; k++) for (const f of k === N ? [{ u0: -HU, u1: HU, z0: -HZ, z1: -WZ }, { u0: -HU, u1: HU, z0: WZ, z1: HZ }, { u0: -HU, u1: -WU, z0: -WZ, z1: WZ }, { u0: WU, u1: HU, z0: -WZ, z1: WZ }] : FLAT) box(f.u0, f.u1, k * H - SL, k * H, f.z0, f.z1);
  /* rails: round the well, along the stairs; and across the top where no stair goes on */
  for (let k = 1; k < N; k++) { const y = k * H, r = 0.07; for (const s of [-1, 1]) { box(-WU - r, WU + r, y, y + 1.08, s * WZ - r, s * WZ + r, { thin: true }); box(s * WU - r, s * WU + r, y, y + 1.08, -WZ, WZ, { thin: true }); } }
  for (const s of [-1, 1]) for (let k = 0; k < N; k++) { const y = k * H, e = s * (STAIR.u0 - 0.06), zz = (a: number, b: number): [number, number] => (s > 0 ? [a, b] : [-b, -a]); { const [a, b] = zz(STAIR.a, STAIR.b); box(e - 0.06, e + 0.06, y - (k ? SL : 0), y + 1.08, a, b, { thin: true }); } if (k === N - 1) { const [a, b] = zz(STAIR.a - 0.12, STAIR.a); box(Math.min(s * STAIR.u0, s * HU), Math.max(s * STAIR.u0, s * HU), y, y + 1.08, a, b, { thin: true }); }
    if (k < N - 1) { const n = STAIR.n, d = (STAIR.b - STAIR.a) / n, rise = H / n; for (let i = 0; i < n; i++) { const [a, b] = zz(STAIR.a + i * d, STAIR.a + (i + 1) * d), top = y + (i + 1) * rise; box(Math.min(s * STAIR.u0, s * HU), Math.max(s * STAIR.u0, s * HU), k ? top - 0.42 : 0, i === n - 1 ? top : top, a, b); } /* the string beside the flight, as high as a hand-rail: he doesn't fall off sideways */ for (let i = 0; i < 7; i++) { const [a, b] = zz(STAIR.a + i * d * 3, STAIR.a + (i + 1) * d * 3), yy = y + i * 3 * rise; box(e - 0.06, e + 0.06, yy, yy + 1.5, a, b, { thin: true }); } } }
  /* the shaft of the book lift goes through all floors */ box(LIFT.u - LIFT.hu, LIFT.u + LIFT.hu, 0, TOP, LIFT.z - LIFT.hz, LIFT.z + LIFT.hz);
  const things = new Map<number, Solid>(); for (const q of THINGS) { const [a, b, h] = SIZE[q.t], y = q.k * H; things.set(q.n, S.add({ x: X + q.u, z: q.z, turn: q.yaw, hx: a, hz: b, y0: y, y1: y + h, ...(q.t === 'globe' ? { round: 0.42 } : {}) })); }
  for (let k = 1; k < N; k++) for (const [u, z] of SAND) box(u - 0.5, u + 0.5, k * H, k * H + 0.62, z - 0.36, z + 0.36);
  /* the big wheel under the north window, and its pipe */ box(-5.65, -4.68, 0, 1.1, -HZ, -HZ + 0.42);
  /* outside: three steps, and what stands in the square */ for (let i = 0; i < 2; i++) { box(-4.05 - 0.35 * (1 - i), 4.05 + 0.35 * (1 - i), LOW - 0.2, LOW + 0.2 * (i + 1), HZ + T, HZ + T + 0.4 * (2 - i)); box(-7.5 - 0.35 * (1 - i), -5.5 + 0.35 * (1 - i), LOW - 0.2, LOW + 0.2 * (i + 1), -HZ - T - 0.4 * (2 - i), -HZ - T); }
  for (const [u, z] of PILLARS) { box(u - 0.39, u + 0.39, LOW - 0.2, LOW + 0.94, HZ + T, z + 0.39); box(u - 0.33, u + 0.33, LOW + 0.9, 8.6, HZ + T, z + 0.33); }
  for (const o of OUT) S.add({ x: X + o.u, z: o.z, turn: o.yaw, hx: o.hx, hz: o.hz, y0: LOW - 0.2, y1: LOW + o.h, ...(o.t === 'well' ? { round: 1.9 } : {}), ...(o.t === 'lamp' ? { thin: true } : {}) });
  for (const h of HOUSES) box(h.u - h.hx, h.u + h.hx, LOW - 1, LOW + h.h, h.z - h.hz, h.z + h.hz);
  const gates: Record<string, Solid> = {}; for (const g of GATES) gates[g.id] = box(g.u - g.w / 2, g.u + g.w / 2, 0, g.h, g.z - 0.06, g.z + 0.06, { id: g.id });
  const flip = S.add({ x: X + 300, z: 300, turn: 0, hx: 0.1, hz: 0.1, y0: -50, y1: -49, id: 'flip40', off: true });
  /* burning beams that shut a stair behind him, one for each side: laid where they're wanted */ const beams = [1, -1].map((s) => S.add({ x: X + s * 12.1, z: s * 3.4, turn: 0, hx: 0.85, hz: 0.3, y0: -60, y1: -59, off: true, id: 'beam40' }));
  return { gates, things, flip, beams, window };
}
