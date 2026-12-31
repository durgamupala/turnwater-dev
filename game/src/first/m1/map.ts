/* Where the second half of mission 1 happens, in the map's metres (inch/map.ts). */
/** the roofers' scaffold on top of the yard's east wall: its boards, from z0 to z1 */
export const DECK = { x: 65.45, y: 2.8, z0: -27.6, z1: -17.7, x0: 64.72, x1: 66.18 };
/** the way out of the shed, behind their backs, round the well and the carts, to the street */
export const OUT: [number, number][] = [[55.6, -27.2], [57.2, -28.7], [60.2, -28.9], [62.0, -28.0], [62.35, -26.2], [62.3, -23.2], [61.7, -21.6], [61.7, -19.6], [62.4, -17.6], [62.4, -13]];
/** the yard */
export const WELL = { x: 60.2, z: -25.2, r: 0.85 }, BARREL = { x: 55.62, z: -19.95 }, OIL = { x: 63.2, z: -20.9 }, DOOR = { x: 55, z: -21 };
/** where a man may stand in the yard and shoot at the workshop: x, z, on his knee */
export const YARD: [number, number, boolean?][] = [[61.4, -25.6, true], [60.6, -23.7], [58.3, -28.2], [62.2, -27.5], [62.0, -23.4, true], [58.8, -25.6], [59.6, -28.6, true], [62.6, -18.6], [60.4, -18.3], [58.2, -23.0], [60.6, -20.6], [61.9, -29.2]];
/** and in the east half of the street, looking west */
export const EAST: [number, number, boolean?][] = [[46.4, 3.6, true], [50.6, 4.6], [53.2, -2.9, true], [56.4, 2.5, true], [57.2, 5.5], [52.6, -5.5], [61.2, 0.4, true], [64.8, -5.4], [66.9, 3.0, true], [60.0, 5.5]];
/** what one hides behind there */
export const EAST_COVER: { x: number; z: number; hx: number; hz: number; h: number; k: 'bags' | 'crates' | 'barrels' }[] = [{ x: 45.3, z: 3.6, hx: 0.45, hz: 1.4, h: 1.05, k: 'bags' }, { x: 44.6, z: -3.2, hx: 0.5, hz: 0.95, h: 1.1, k: 'crates' }, { x: 52.0, z: -2.9, hx: 0.45, hz: 1.4, h: 1.05, k: 'bags' }, { x: 55.2, z: 2.5, hx: 0.5, hz: 0.95, h: 1.1, k: 'crates' }, { x: 60.0, z: 0.4, hx: 0.45, hz: 1.1, h: 1, k: 'barrels' }, { x: 65.7, z: 3.0, hx: 0.45, hz: 1.4, h: 1.05, k: 'bags' }];
