import { BAKERY as B, CHURCH as C, CUTS, H, HOME } from '../map';
import { wall, type Thing } from './list';
/* Oven Street. Owner: part E. Houses are whole blocks here; every one of them has a door that opens or somebody who answers */
const F = 6.7, house = (id: string, x0: number, x1: number, side: 1 | -1, h: number, more: Partial<Thing> = {}) => side > 0 ? wall(id, x0, x1, F, F + 9.5, 0, h, { use: ['OPEN'], ...more }) : wall(id, x0, x1, -F - 9.5, -F, 0, h, { use: ['OPEN'], ...more });
export const street: Thing[] = [
  // your side, from the wall to the church. Your own front stands 0.7 m back
  house('house_n1', -7, 7.6, 1, 10), wall('home_front', HOME[0], HOME[1], HOME[2], HOME[3], 0, 6.2, { use: ['OPEN'], note: 'your door at x = 12.8; behind it the kitchen, which S2 does not load' }),
  house('house_n2', 22.6, 32, 1, 11, { note: 'Lina\u2019s, door at x = 25' }), house('house_n3', 32, 42, 1, 12), house('house_n4', 42, 51, 1, 10.5), house('house_n5', 51, 61, 1, 12), house('house_n6', 61, 73, 1, 10.5),
  wall('path_gate', 20.2, 22.6, 6.9, 7.0, 0, 1.9, { kind: 'move', use: ['OPEN'], note: 'the passage beside your house, to the hens' }),
  // the bakery side
  house('house_s1', -7, B.house[0], -1, 11), wall('bakery', B.house[0], B.house[1], B.house[2], B.house[3], 0, 9, { note: 'can be entered: door at x = 12.8, counter, oven room behind. Part E puts its inner walls here' }), house('house_s2', B.house[1], CUTS.mid[0], -1, 10.5),
  house('house_s3', CUTS.mid[1], 41, -1, 10.5), house('house_s4', 41, 51, -1, 12), house('house_s5', 51, CUTS.yard[0], -1, 10.5), house('house_s6', CUTS.yard[1], 73, -1, 12),
  wall('mid_gate', CUTS.mid[0], CUTS.mid[1], -9.1, -9.0, 0, 2.2, { kind: 'move', note: 'to the lane, locked on day 1: "Wall duty only", somebody calls' }),
  // both ends
  wall('town_wall', -10, -9, -20, 20, 0, 5.5, { note: 'with the town gate, shut' }), wall('church_front', C.porch[0] + 1.6, C.porch[1], -6, 6, 0, 14), wall('church_tower', ...C.tower, 0, C.height), wall('porch_step1', C.porch[0] - 0.9, C.porch[0] + 1.6, -6, 6, 0, 0.17), wall('porch_step2', C.porch[0] - 0.4, C.porch[0] + 1.6, -6, 6, 0.17, 0.34), wall('church_side', 73, 78, -7.2, -6, 0, 8),
  // what stands about
  { id: 'pump', x: 38.5, z: -4.6, y: H.pave, size: [0.5, 1.3, 0.5], kind: 'heavy', round: true, use: ['OPEN'], note: 'water comes' }, { id: 'cart', x: 49, z: 3.4, size: [2.6, 1.2, 1.3], kind: 'heavy', note: 'mattresses on it' },
  { id: 'wash_post1', x: 21.6, z: 5.9, size: [0.09, 2.3, 0.09], kind: 'heavy', thin: true, round: true }, { id: 'wash_post2', x: 26.6, z: 5.9, size: [0.09, 2.3, 0.09], kind: 'heavy', thin: true, round: true }, { id: 'washing', x: 24.1, z: 5.9, y: 0.95, size: [4.4, 1.2, 0.03], kind: 'move', soft: true, thin: true }, { id: 'wash_basket', x: 24.4, z: 5.2, size: [0.6, 0.35, 0.42], kind: 'loose', thin: true },
  { id: 'armband_basket', x: 32.4, z: -2.5, size: [0.6, 0.35, 0.42], kind: 'loose', thin: true, use: ['TAKE'] }, { id: 'ladder', x: 42.2, z: 4.9, y: 1.0, size: [3.2, 0.08, 0.42], kind: 'loose', soft: true, note: 'held by two women' },
  { id: 'loaf', x: 13.5, z: -6.3, y: 1.0, size: [0.3, 0.13, 0.17], kind: 'loose', soft: true, use: ['TAKE'], note: 'Leo holds it out' }, { id: 'yard_way', x: 62.4, z: -16.95, size: [2.4, 0.02, 0.1], kind: 'move', soft: true, note: 'the end of S2: from here on it is the yard' },
  wall('yard_way_left', 60.2, 60.4, -17, -16.2, 0, 3), wall('yard_way_right', 64.4, 64.6, -17, -16.2, 0, 3),
];
