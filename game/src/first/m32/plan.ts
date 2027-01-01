/* Mission 32 in numbers. The street is mission 1's own (x along it from the town wall at -9 to the church at 73, z across, your side z > 0). */
export const WEST = -6.6, EAST = 70.5, /** how far from the middle people walk between the stalls */ FREE = 3.25;
export type Ware = 'bread' | 'cheese' | 'cloth' | 'pots' | 'melons' | 'honey' | 'hats' | 'lamps' | 'flowers' | 'fish' | 'nuts' | 'pies' | 'boots' | 'tools' | 'carpets' | 'apples' | 'baskets' | 'clocks';
export interface Stall { x: number; /** 1 = z > 0 */ side: 1 | -1; w: Ware; /** half its length */ h: number; /** what's painted on the board */ name: string; /** the cloth over it */ cloth: [number, number] }
const C: [number, number][] = [[0xd9cfb4, 0x4f6a58], [0xe0d6bd, 0x3f5d78], [0xd8c9a2, 0xb07f2e], [0xe2dac6, 0x6b5a78], [0xdccfae, 0x7a5a3a], [0xd5d0c0, 0x2f6b6b]];
const s = (x: number, side: 1 | -1, w: Ware, name: string, c: number, h = 1.35): Stall => ({ x, side, w, h, name, cloth: C[c] });
/** both sides of the road, never before a door, the steps to the wall or the pump */
export const STALLS: Stall[] = [
  s(5.0, 1, 'melons', 'MELONS', 0), s(10.6, 1, 'pots', 'POTS', 1), s(15.6, 1, 'cloth', 'CLOTH', 2), s(20.6, 1, 'honey', 'HONEY', 4), s(31.4, 1, 'hats', 'HATS', 3), s(41.4, 1, 'pies', 'PIES', 2), s(53.4, 1, 'carpets', 'CARPETS', 5), s(58.4, 1, 'apples', 'APPLES', 0),
  s(-0.3, -1, 'baskets', 'BASKETS', 4, 1.1), s(6.6, -1, 'cheese', 'CHEESE', 2), s(11.4, -1, 'bread', 'BREAD', 0), s(19.3, -1, 'flowers', 'FLOWERS', 1), s(26.8, -1, 'boots', 'BOOTS', 3), s(33.0, -1, 'fish', 'FISH', 5), s(45.6, -1, 'nuts', 'NUTS', 4), s(53.0, -1, 'lamps', 'LAMPS', 2), s(60.6, -1, 'tools', 'TOOLS', 1), s(66.2, -1, 'clocks', 'CLOCKS', 3)];
/** the table: from the road's edge inwards */ export const TABLE = { z: 4.3, hz: 0.46, y: 0.86 }, POLE = { front: 3.72, back: 5.02, y: 2.55 };
/** what stands in the road since mission 1 and isn't a stall: x, half length, and how far it leaves free */ const STANDS: [number, number, number, number][] = [[49, 1.75, -FREE, 2.25], [52.9, 0.95, -FREE, 1.85], [4.8, 0.95, -2.35, FREE]];
/** where people can be between the tables */ export const between = (x: number): [number, number] => { for (const [a, h, lo, hi] of STANDS) if (Math.abs(x - a) < h) return [lo, hi]; return [-FREE, FREE]; };
/** how high the ground lies */ export const walkY = (x: number, z: number) => (Math.abs(z) > 5.2 && Math.abs(z) < 7.4 && x > -9 && x < 73 ? 0.12 : 0);

/** the doors of the street: along it, and which side */ export const DOORS: [number, 1 | -1][] = [[-1.75, 1], [1.28, 1], [26.76, 1], [37.5, 1], [45.5, 1], [63.1, 1], [67.3, 1], [2.75, -1], [15.2, -1], [23, -1], [37.4, -1], [42.1, -1], [49.4, -1], [56.8, -1]];
/** the eight marks on the road; the eighth one's way begins at the first number and ends wherever his steps take him */ export const MARKS: [number, number, string][] = [[15.2, -2.9, 'the door'], [9.2, 2.6, 'the window'], [24.5, 2.4, 'the cart'], [20.5, -2.6, 'the lamp'], [34.5, 1.6, 'the church bell'], [29.6, -2.4, 'the neighbours'], [4.0, -1.6, 'the sky']], GO = { x: -2.2, z: 0.2 };
/** where the hay carts stand */ export const HAY: [number, number][] = [[67.1, 1.95], [67.1, -1.95]];
