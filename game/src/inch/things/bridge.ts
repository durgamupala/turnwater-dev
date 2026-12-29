import { BRIDGE as B } from '../map';
import { plants } from './green';
import { wall, type Thing, built } from './list';
/* The bridge gate. Owner: part E. Mist: nothing beyond 25 metres has to be more than a shape */
const [x0, x1, , z1] = B.road, d = B.deck;
export const bridge: Thing[] = built([
  ...plants('bridge'),
  { opens: [{ x: -41.98, z: z1, turn: 1.5 }], id: 'gate_left', x: -41, z: z1, y: 0.05, size: [2, 2.85, 0.08], kind: 'move', note: 'iron bars, shut; a hand passes between them, a body does not' }, { opens: [{ x: -38.02, z: z1, turn: -1.5 }], id: 'gate_right', x: -39, z: z1, y: 0.05, size: [2, 2.85, 0.08], kind: 'move' }, wall('gate_post_left', x0, -42, z1 - 0.5, z1 + 0.5, 0, 3.6), wall('gate_post_right', -38, x1, z1 - 0.5, z1 + 0.5, 0, 3.6),
  wall('bridge_wall_left', x0 - 20, x0, z1 - 0.4, z1 + 0.4, 0, 5), wall('bridge_wall_right', x1, x1 + 20, z1 - 0.4, z1 + 0.4, 0, 5), wall('rail_left', d[0], d[0] + 0.4, z1 + 0.5, d[3], 0, 1.1), wall('rail_right', d[1] - 0.4, d[1], z1 + 0.5, d[3], 0, 1.1), wall('toll_house', -49, x0, 100, z1 - 0.4, 0, 4.5, { note: 'guards inside' }), wall('road_house', x1, -31, 98, z1 - 0.4, 0, 5),
  // farther back only shapes: two houses with yards between them
  wall('bridge_house_left', -49, x0, 84, 96, 0, 6), wall('bridge_house_right', x1, -31, 84, 94, 0, 6), wall('bridge_yard_left', -49.3, -49, 96, 100, 0, 2.6), wall('bridge_yard_right', -31, -30.7, 94, 98, 0, 2.6), wall('road_wall_left', x0 - 0.3, x0, 78, 84, 0, 3), wall('road_wall_right', x1, x1 + 0.3, 78, 84, 0, 3),
  wall('road_end', x0, x1, 77.6, 78, 0, 6.4, { note: 'the gatehouse; its doors are barred behind you' }),
  { id: 'fire_wood', x: -37.52, z: 104.13, size: [0.86, 0.55, 0.54], kind: 'heavy' }, { id: 'guard_stool', x: -39.4, z: 105.6, size: [0.34, 0.45, 0.34], kind: 'heavy', round: true },
  { id: 'brazier', x: -38.6, z: 106.2, size: [0.55, 0.85, 0.55], kind: 'heavy', round: true, use: ['BURN'], note: 'burning, for the guards' },
  { id: 'envelope', x: -40.5, z: z1 - 0.06, y: 1.25, size: [0.23, 0.16, 0.01], kind: 'loose', soft: true, use: ['OPEN'], in: ['S7'], note: 'sticks between the bars; then in Adam\u2019s hand' }, { id: 'letter', x: -40, z: 106.4, y: 1.3, size: [0.21, 0.297, 0.002], kind: 'loose', soft: true, use: ['BURN'], in: ['S7'], note: 'real paper: bends, light shines through when it burns; the word Nora far down on the second side' },
]);
