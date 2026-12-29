/* AN INCH: the one map. Metres, for everybody.
     x  runs along Oven Street: 0 near the town wall, 76 at the church steps
     z  runs across it: your own side is z > 0, the bakery side z < 0. The hill, the gorge and Halden lie far out in +z
     y  is up. 0 = the crown of the road. The pavement is 0.12, your kitchen floor 0.30
   A turn ("yaw") is three.js rotation.y: 0 looks to +z, +PI/2 looks to +x.
   The old street (foot/town.ts) fits by a shift alone: x = s, z = -w. Put its group at (-S0, -Y, -WC). Its house stands here with its middle at (14, 11.9). */
export type P2 = [x: number, z: number];
export type Rect = [x0: number, x1: number, z0: number, z1: number];
export type PlaceId = 'kitchen' | 'street' | 'yard' | 'lane' | 'bridge' | 'air' | /* a place of a later scene */ `x_${string}`;
export const YAW = { north: 0, east: Math.PI / 2, south: Math.PI, west: -Math.PI / 2 } as const;

/** heights */
export const H = { road: 0, pave: 0.12, floor: 0.3, room: 2.75, eye: 1.6 } as const;
/** the kitchen: 4 by 5 metres inside. It is a wing of its own, so that it can fly */
export const KITCHEN = {
  room: [10.8, 14.8, 7.65, 12.65] as Rect, walls: 0.25,
  /** front door, to the street */ door: { x: 12.8, z: 7.525, w: 1.0, h: 2.1 },
  /** the window over the table, to the gorge. Heights above the floor */ window: { x: 12.4, z: 12.775, w: 1.5, y0: 1.0, y1: 2.2 },
  /** the hole the shell makes, height above the road */ hole: [12.47, 2.18, 12.775] as [number, number, number],
  /** the middle of the shell: its tip is an inch from your eyes, a little left of and below the middle of the picture */ hang: [12.36, 1.88, 9.87] as [number, number, number],
};
export const HOME: Rect = [8, 20, 7.4, 16.4];
/** Oven Street between its two ends; its house fronts stand at z = 6.7 and z = -6.7 */
export const STREET: Rect = [-9, 73, -6.7, 6.7];
export const BAKERY = { house: [9.3, 16.3, -16.5, -6.7] as Rect, door: [15.2, -6.7] as P2, back: [15.2, -16.5] as P2 };
export const CHURCH = { porch: [73.2, 78, -6, 6] as Rect, tower: [77, 84, 0, 7.2] as Rect, height: 33.6 };
/** passages from the street to the lane and the yard */
export const CUTS = { /** at its lane end a wooden gate, shut in S5 */ mid: [27, 31.2, -18.9, -6.7] as Rect, /** the way to the workshop */ yard: [60.4, 64.4, -17, -6.7] as Rect };
/** the workshop building and its yard. The brothers' door to the lane is at x = 50 */
export const WORKSHOP = { house: [50, 55, -25, -17] as Rect, laneDoor: [50, -20.4] as P2, yardDoor: [55, -21] as P2 };
export const YARD: Rect = [55, 65, -31, -17];
/** over the yard's back wall: Mr Brandt's glass frames */
export const CUCUMBERS: Rect = [55, 65, -43, -31.3];
/** the lane behind the bakery: 40 metres, 3 wide, from the corner at x = 10 to the workshop door at x = 50 */
export const LANE: Rect = [10, 50, -21.9, -18.9];
/** where the six come round the corner */ export const CORNER: Rect = [6, 10, -30, -18.9];
/** the bridge gate, out of sight of the street */
export const BRIDGE = { road: [-43, -37, 84, 108] as Rect, gate: [-40, 108] as P2, gateW: 4, deck: [-43, -37, 108, 150] as Rect, gorge: [-400, 400, 112, 148] as Rect, deep: 60 };
/** seen from far off */
export const FAR = { hill: [35, 62, 612] as [number, number, number], gun: [35, 63, 608] as [number, number, number], /** red, beside the gun, high up, S1 only */ kite: [46, 96, 604] as [number, number, number], halden: [-220, 260, 150, 330] as Rect, belmar: [-140, 180, -140, 100] as Rect, moon: [6, 78, -430] as [number, number, number] };
/** S4: the kitchen stays where it is and everything outside goes down by this much. It turns too, seen from the door: the town first, then the gorge with both towns' lamps */
export const LIFT = { high: 40, turn: Math.PI };

/** Where people stand. yaw as above. You is always the player */
export type Who = 'you' | 'maia' | 'adam' | 'theo' | 'jonas' | 'leo' | 'lina' | 'armbands' | 'ladder1' | 'ladder2' | 'guard1' | 'guard2' | 'brandt' | 'soldier1' | 'soldier2' | 'soldier3' | 'soldier4' | 'soldier5' | /* somebody of a later scene */ `x_${string}`;
export interface Spot { x: number; z: number; yaw: number; note?: string }
const at = (x: number, z: number, yaw: number, note?: string): Spot => ({ x, z, yaw, note });
const { north, east, south, west } = YAW;
export const SPOTS: Record<string, Partial<Record<Who, Spot>>> = {
  S1: { you: at(12.345, 9.425, north, 'at the short end of the table, cutting bread, facing the window'), maia: at(12.4, 10.75, north, 'under the table, boots towards you') },
  S2: { you: at(13.2, 3.9, south, 'two steps from your own door: nearer, its canopy hangs in the picture'), maia: at(16.2, 3.4, south, 'already down on the street, off to race you'), leo: at(15.2, -6.2, north, 'before the bakery door'), lina: at(23.5, 5.6, south, 'taking in washing'), armbands: at(33, -2.2, west, 'washing basket at the feet'), ladder1: at(41, 4.9, east), ladder2: at(43.4, 4.9, west, 'the ladder is between them'), guard1: at(-7.6, 0.8, east, 'at the wall'), guard2: at(71.5, -1.2, west, 'before the church') },
  S3: { you: at(60.8, -20.8, south, 'just inside the yard'), maia: at(63.8, -18.2, south, 'on the pile of planks'), theo: at(58.7, -28.3, north), adam: at(62.4, -28.7, north), brandt: at(60, -34, north, 'behind the wall, only his voice') },
  S4: { you: at(12.4, 11.85, south, 'behind the table, facing the front door'), maia: at(13.32, 10.6, west), adam: at(11.48, 10.6, east), theo: at(13.38, 9.04, north, 'stands with his bowl, beside the door frame, the doorway stays free to look out') },
  S5: { you: at(34.6, -20.35, west), maia: at(32.0, -19.6, west, 'hops ahead of you'), adam: at(31.2, -21.3, west, 'to the right, so that all three bullets are seen from your eyes'), theo: at(27.9, -19.75, west, 'on the far side of the handcart'), jonas: at(12.2, -20.3, east, 'the one who stays'), /* where town/soldiers.ts brings them */ soldier1: at(14.05, -21.12, east), soldier2: at(11.2, -21.0, east), soldier3: at(9.9, -20.2, east), soldier4: at(9.75, -21.0, east), soldier5: at(11.2, -19.65, east) },
  S6: { you: at(28.1, -20.0, west, 'at his shoulders'), theo: at(27.5, -19.25, south, 'against the wall'), jonas: at(26.5, -19.8, east, 'at his feet'), maia: at(27.4, -20.9, north), adam: at(29.0, -21.2, west, 'holds the cap') },
  S7: { you: at(-40, 105.9, north), adam: at(-41.3, 106.4, east), maia: at(12.8, 9, north, 'asleep at home, not seen') },
};
/** the walk that S2 and S6 ask for, for the thin line and for robots */
export const WAYS: Record<string, P2[]> = {
  S2: [[12.8, 7], [12.8, 4.6], [24, 1.2], [45, 0.5], [59, -2], [62.4, -6.7], [62.4, -16.4], [60.8, -20.8]],
  S6: [[28.1, -20.0], [28.2, -21.0], [31.5, -21.0], [40, -20.4], [49.2, -20.4]],
};
/** the next corner of the way from here; null where a part has no way, or at its end */ export const ahead = (scene: string, x: number, z: number): P2 | null => { const w = WAYS[scene]; if (!w) return null; let best = 1e9, n = -1; for (let i = 1; i < w.length; i++) { const [ax, az] = w[i - 1], ux = w[i][0] - ax, uz = w[i][1] - az, k = Math.max(0, Math.min(1, ((x - ax) * ux + (z - az) * uz) / (ux * ux + uz * uz))), d = Math.hypot(ax + ux * k - x, az + uz * k - z); if (d < best) { best = d; n = i; } } if (n < 0) return null; if (Math.hypot(w[n][0] - x, w[n][1] - z) < 0.9 && n < w.length - 1) n++; return w[n]; };
export const inside = (r: Rect, x: number, z: number, more = 0) => x >= r[0] - more && x <= r[1] + more && z >= r[2] - more && z <= r[3] + more;
