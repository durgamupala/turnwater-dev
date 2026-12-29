import { BAKERY as B, CHURCH as C, CUTS, H, HOME } from '../map';
import { bakery } from './bakery';
import { clear, opened } from './doors';
import { fronts } from './fronts';
import { plants } from './green';
import { wall, type Thing, built } from './list';
/* Oven Street. Owner: part E. Every house has a door that opens (doors.ts) */
/** how far back each front stands behind z = 6.7: they were not built with a ruler */ const F = 6.7, house = (id: string, x0: number, x1: number, side: 1 | -1, h: number, back = 0, more: Partial<Thing> = {}) => side > 0 ? wall(id, x0, x1, F + back, F + 9.1, 0, h, more) : wall(id, x0, x1, -F - 9.1, -F - back, 0, h, more);
/** the houses as whole blocks: what throws the shadow */ export const whole: Thing[] = [];
export const street: Thing[] = built(([
  // your side, from the wall to the church. Your own front stands 0.7 m back
  house('house_n1', -7, 0, 1, 10), house('house_n1b', 0, 7.8, 1, 10, 0.16), wall('home_front', HOME[0], HOME[1], HOME[2], HOME[3], 0, 6.2, { use: ['OPEN'], note: 'your door at x = 12.8; behind it the kitchen, which S2 does not load' }),
  house('house_n2', 22.6, 31.2, 1, 11, 0, { note: 'Lina\u2019s, door at x = 26.8' }), house('house_n3', 31.2, 38.8, 1, 12, 0.16), house('house_n4', 38.8, 48, 1, 10.5, 0.05), house('house_n5', 48, 56.2, 1, 12, 0.22), house('house_n6', 56.2, 65, 1, 10.5), house('house_n7', 65, 73.6, 1, 10.5, 0.16),
  wall('path_gate', 20.2, 22.6, 6.9, 6.96, 0.12, 1.88, { opens: [{ x: 20.21, z: 6.95, turn: -1.5 }], kind: 'move', use: ['OPEN'], note: 'the passage beside your house, to the hens' }), wall('garden_end', 19.7, 24.7, 23, 23.3, 0, 2.3), wall('garden_west', 19.7, 20, 16.4, 23, 0, 2.3), wall('garden_east', 24.4, 24.7, 15.6, 23, 0, 2.3), wall('garden_house', 22.6, 24.4, 15.6, 15.9, 0, 3.2), wall('path_side', 19.9, 20.2, 15.2, 16.9, 0, 3.2), wall('hen_house', 20.4, 23.2, 20.4, 23, 0, 1.75, { use: ['OPEN'], note: 'hens inside' }),
  // the bakery side
  house('house_s1', -7, 1, -1, 11), house('house_s1b', 1, B.house[0], -1, 11, 0.16), ...bakery, house('house_s2', B.house[1], CUTS.mid[0], -1, 10.5),
  house('house_s3', CUTS.mid[1], 38.6, -1, 10.5), house('house_s3b', 38.6, 45.6, -1, 10.5, 0.16), house('house_s4', 45.6, 53.2, -1, 12, 0.05), house('house_s5', 53.2, CUTS.yard[0], -1, 10.5, 0.22), house('house_s6', CUTS.yard[1], 73.6, -1, 12), ...clear(fronts), ...plants('street'),
  wall('mid_gate', CUTS.mid[0], CUTS.mid[1], -9.1, -9.0, 0, 2.2, { kind: 'move', note: 'to the lane, locked on day 1: "Wall duty only", somebody calls' }),
  // both ends
  wall('town_wall', -10, -9, -20, 20, 0, 5.5, { note: 'with the town gate, shut' }), 
  // the church: three steps, the west wall with its buttresses, the tower's portal, low walls on both sides
  wall('porch_step1', 72.2, 72.8, -7.3, 7.0, 0, 0.2), wall('porch_step2', 72.8, 73.2, -7.3, 6.6, 0, 0.355), wall('porch', 73.2, 78, -6.7, 6.5, 0, 0.52), wall('church_front', 76.4, 78, -8.6, 0.8, 0, 14), wall('church_buttress1', 75.3, 76.4, -4, -2.95, 0, 9), wall('church_buttress2', 74.9, 76.4, 0.2, 0.8, 0, 9),
  wall('church_tower1', 73.95, 75, 0.8, 2.12, 0, C.height), wall('church_tower2', 74, 75, 5.2, 6.4, 0, C.height), wall('church_tower', 75, 84, 0.8, 2.35, 0, C.height), wall('church_tower3', 75, 84, 4.95, 7.1, 0, C.height), wall('church_portal1', 75.3, 84, 2.35, 2.6, 0, C.height), wall('church_portal2', 75.3, 84, 4.75, 4.95, 0, C.height), wall('church_door', 75.55, 84, 2.6, 4.75, 0, C.height, { use: ['OPEN'], note: 'shut: a rehearsal, somebody inside says quiet' }),
  wall('church_foot1', 75.2, 75.3, -4.17, -2.78, 0, 0.94), wall('church_foot2', 75.3, 76.4, -2.95, -2.78, 0, 0.94), wall('church_foot3', 73.9, 75, 2.12, 2.28, 0, 0.77), wall('church_foot4', 75, 75.3, 2.35, 2.48, 0, 0.77), wall('front_frame', 37.9, 38.05, -6.7, -6.6, 1.5, 1.95), wall('front_sign', 37.98, 38.14, 6.55, 6.71, 2.0, 2.35), wall('hen_eaves', 20.15, 23.45, 20.12, 21, 1.52, 1.82),
  wall('church_wall_south', 73.6, 76.4, -6.75, -6.28, 0, 2.4), wall('church_wall_north', 73.6, 74, 6.2, 6.6, 0, 2.4),
  // what stands about
  { id: 'pump', x: 38.5, z: -4.6, y: 0, size: [0.44, 1.3, 0.44], kind: 'heavy', round: true, use: ['OPEN'], note: 'water comes' }, { id: 'cart', x: 49, z: 3.4, size: [2.6, 1.2, 1.3], kind: 'heavy', note: 'mattresses on it' },
  { id: 'wash_post1', x: 21.6, z: 5.9, size: [0.09, 2.42, 0.09], kind: 'heavy', thin: true, round: true }, { id: 'wash_post2', x: 26.6, z: 5.9, size: [0.09, 2.42, 0.09], kind: 'heavy', thin: true, round: true }, { id: 'washing', x: 24.1, z: 5.905, y: 1.21, size: [4.05, 1.07, 0.03], kind: 'move', thin: true }, { id: 'wash_basket', x: 26.9, z: 5.45, y: 0.12, size: [0.62, 0.39, 0.42], kind: 'loose', thin: true },
  { id: 'armband_basket', x: 32.4, z: -2.5, size: [0.62, 0.39, 0.42], kind: 'loose', thin: true, use: ['TAKE'] }, { id: 'ladder', x: 42.2, z: 4.56, y: 0.72, size: [3.2, 0.42, 0.07], kind: 'loose', thin: true, note: 'held by two women' },
  { id: 'loaf', x: 13.5, z: -6.3, y: 1.0, size: [0.3, 0.13, 0.17], kind: 'loose', soft: true, use: ['TAKE'], note: 'Leo holds it out' }, { id: 'yard_way', x: 62.4, z: -16.95, size: [2.4, 0.02, 0.1], kind: 'move', soft: true, note: 'the end of S2: from here on it is the yard' },
  wall('yard_way_left', 60.2, 60.4, -16.75, -15, 0, 2.8), wall('yard_way_right', 64.4, 64.6, -16.75, -15, 0, 2.8), wall('beyond_wall1', 49, 60.4, -17, -16.75, 0, 2.8), wall('beyond_wall2', 64.4, 67, -17, -16.75, 0, 2.8), wall('beyond_gate', 60.4, 60.47, -16.9, -14.92, 0, 2.2, { kind: 'heavy', note: 'the yard gate stands open' }), wall('beyond_gate2', 64.33, 64.4, -16.9, -14.92, 0, 2.2, { kind: 'heavy', note: 'drawn as the second leaf of beyond_gate' }),
  // in the bakery: on or in something that has its own edge
  { id: 'slate', x: 14.285, z: -10.556, y: 1.38, size: [0.5, 0.76, 0.01], kind: 'heavy', thin: true, soft: true, note: 'on the wall behind the counter' }, { id: 'brass', x: 12.83, z: -8.77, y: 1.235, size: [1.51, 0.385, 0.205], kind: 'heavy', thin: true, soft: true, note: 'scales and till on the counter' }, { id: 'oven_door_l', x: 12.02, z: -12.376, y: 1.154, size: [0.44, 0.5, 0.05], kind: 'heavy', soft: true, note: 'in the front of the oven' }, { id: 'oven_door_r', x: 12.55, z: -12.376, y: 1.154, size: [0.5, 0.5, 0.05], kind: 'heavy', soft: true, note: 'in the front of the oven' },
  wall('wall_way_north', -9, -7, 11.5, 11.8, 0, 3), wall('wall_way_south', -9, -7, -11.8, -11.5, 0, 3),
] as Thing[]).flatMap((t) => { whole.push(t); return opened(t); }));
