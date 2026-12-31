/* Where the second half of mission 1 happens, in the map's metres (inch/map.ts).
   THE DRAIN lies by itself 1000 m to the east, so that nothing of the street is in its way: x = 1000 + metres along it. */
export const D = 1000;
/** its straight runs: from, to, inside width */
export const RUNS: { x0: number; z0: number; x1: number; z1: number }[] = [{ x0: D - 2, z0: 0, x1: D + 23.2, z1: 0 }, { x0: D + 22, z0: 1.2, x1: D + 22, z1: -10 }, { x0: D + 25, z0: -13, x1: D + 46.2, z1: -13 }, { x0: D + 45, z0: -11.8, x1: D + 45, z1: -23 }];
export const WIDE = 2.3, KNEE = 1.3, /** the room in the middle */ ROOM = { x0: D + 19, x1: D + 25, z0: -16, z1: -10, h: 2.9 };
/** gratings to the street: whoever stands over one sees who's under it */
export const GRATES = [{ x: D + 6, z: 0 }, { x: D + 12.5, z: 0 }, { x: D + 18.2, z: 0 }, { x: D + 30.5, z: -13 }, { x: D + 37.5, z: -13 }];
export const GRATE = 0.95, STREET_Y = 3.1;
export const UP = { x: D + 45, z: -22 };
/** the yard */
export const WELL = { x: 60.2, z: -25.2, r: 0.85 }, BARREL = { x: 55.62, z: -19.95 }, OIL = { x: 63.2, z: -20.9 }, DOOR = { x: 55, z: -21 };
/** where a man may stand in the yard and shoot at the workshop: x, z, on his knee */
export const YARD: [number, number, boolean?][] = [[61.4, -25.6, true], [60.6, -23.7], [58.3, -28.2], [62.2, -27.5], [62.0, -23.4, true], [58.8, -25.6], [59.6, -28.6, true], [62.6, -18.6], [60.4, -18.3], [58.2, -23.0], [60.6, -20.6], [61.9, -29.2]];
/** and in the east half of the street, looking west */
export const EAST: [number, number, boolean?][] = [[46.4, 3.6, true], [50.6, 4.6], [53.2, -2.9, true], [56.4, 2.5, true], [57.2, 5.5], [52.6, -5.5], [61.2, 0.4, true], [64.8, -5.4], [66.9, 3.0, true], [60.0, 5.5]];
/** what one hides behind there */
export const EAST_COVER: { x: number; z: number; hx: number; hz: number; h: number; k: 'bags' | 'crates' | 'barrels' }[] = [{ x: 45.3, z: 3.6, hx: 0.45, hz: 1.4, h: 1.05, k: 'bags' }, { x: 44.6, z: -3.2, hx: 0.5, hz: 0.95, h: 1.1, k: 'crates' }, { x: 52.0, z: -2.9, hx: 0.45, hz: 1.4, h: 1.05, k: 'bags' }, { x: 55.2, z: 2.5, hx: 0.5, hz: 0.95, h: 1.1, k: 'crates' }, { x: 60.0, z: 0.4, hx: 0.45, hz: 1.1, h: 1, k: 'barrels' }, { x: 65.7, z: 3.0, hx: 0.45, hz: 1.4, h: 1.05, k: 'bags' }];
