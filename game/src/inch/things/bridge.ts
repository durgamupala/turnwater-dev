import { BRIDGE as B } from '../map';
import { wall, type Thing } from './list';
/* The bridge gate. Owner: part E. Mist: nothing beyond 25 metres has to be more than a shape */
const [x0, x1, , z1] = B.road, d = B.deck;
export const bridge: Thing[] = [
  { id: 'gate_left', x: -41, z: z1, size: [2, 2.9, 0.08], kind: 'move', note: 'iron bars, shut; a hand passes between them, a body does not' }, { id: 'gate_right', x: -39, z: z1, size: [2, 2.9, 0.08], kind: 'move' }, wall('gate_post_left', x0, -42, z1 - 0.5, z1 + 0.5, 0, 3.6), wall('gate_post_right', -38, x1, z1 - 0.5, z1 + 0.5, 0, 3.6),
  wall('bridge_wall_left', x0 - 20, x0, z1 - 0.4, z1 + 0.4, 0, 5), wall('bridge_wall_right', x1, x1 + 20, z1 - 0.4, z1 + 0.4, 0, 5), wall('rail_left', d[0], d[0] + 0.4, z1 + 0.5, d[3], 0, 1.1), wall('rail_right', d[1] - 0.4, d[1], z1 + 0.5, d[3], 0, 1.1), wall('toll_house', -49, x0, 100, z1 - 0.4, 0, 4.5, { note: 'guards inside' }), wall('road_house', x1, -31, 98, z1 - 0.4, 0, 5),
  { id: 'brazier', x: -38.6, z: 106.2, size: [0.55, 0.85, 0.55], kind: 'heavy', round: true, use: ['BURN'], note: 'burning, for the guards' },
  { id: 'envelope', x: -40.5, z: z1 - 0.06, y: 1.25, size: [0.23, 0.16, 0.01], kind: 'loose', soft: true, use: ['OPEN'], in: ['S7'], note: 'sticks between the bars; then in Adam\u2019s hand' }, { id: 'letter', x: -40, z: 106.4, y: 1.3, size: [0.21, 0.297, 0.002], kind: 'loose', soft: true, use: ['BURN'], in: ['S7'], note: 'real paper: bends, light shines through when it burns; the word Nora far down on the second side' },
];
