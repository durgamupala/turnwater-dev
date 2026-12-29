import { WORKSHOP as W, YARD as Y } from '../map';
import { plants } from './green';
import { wall, type Thing, built } from './list';
import { workshop } from './workshop';
/* The brothers' yard, 10 by 14 metres. Owner: part E. The middle, x 56.5 to 63.5 and z -29 to -18.5, stays clear: that is where they throw */
const [x0, x1, z0, z1] = Y;
export const yard: Thing[] = built([
  ...plants('yard'),
  // door to the yard at (55, -21); inside: bench, forge, anvil, wheels, the window sill with their cups
  ...workshop('ws_', 'yard'), wall('workshop_shed', 50, x0, z0, W.house[2], 0, 3), { opens: [{ dx: 0, dz: 1.05 }], id: 'workshop_door', x: 55.071, z: -21, y: -0.04, size: [0.076, 2.146, 1.1], kind: 'move', use: ['OPEN'] },
  wall('yard_wall_back', 50, x1 + 0.25, z0 - 0.3, z0, 0, 2.3, { note: 'Mr Brandt\u2019s cucumbers behind it' }), wall('yard_wall_east', x1, x1 + 0.25, z0, z1, 0, 2.6), wall('yard_wall_front', x0, 60.4, z1, z1 + 0.25, 0, 2.8), wall('yard_wall_front2', 64.4, x1 + 0.25, z1, z1 + 0.25, 0, 2.8), { opens: [{ x: 60.42, z: -16.9, turn: -1.5, wide: 1.98 }, { x: 64.38, z: -16.9, turn: 1.5, wide: 1.98 }], id: 'yard_gate', x: 62.4, z: z1 + 0.1, size: [4, 2.2, 0.08], kind: 'move', use: ['OPEN'], note: 'closes softly behind you in S3; OPEN leaves' },
  wall('glass_frames', 57, 63, -38, -34, 0, 0.5, { note: 'one pane breaks when a ball lands here' }), wall('brandt_house', 55, 65, -47, -43, 0, 6), wall('garden_wall', 49.7, 50, -41, -31.3, 0, 2.3), wall('house_east1', 66.6, 70, -36, -27, 0, 6.2), wall('house_east2', 66.2, 70, -26.4, -15.4, 0, 5.4),
  { id: 'yard_wheels', x: 64.872, z: -28.4965, size: [0.224, 1.12, 2.333], kind: 'heavy', note: 'waiting for the carts' }, { id: 'soup_pipe', x: 60.2, z: -30.85, y: 0.44, size: [0.12, 0.12, 0.3], kind: 'heavy', soft: true },
  { id: 'cart_a', x: 64.0, z: -25.4, size: [1.5, 1.1, 2.6], kind: 'heavy', note: 'no wheels, on blocks' }, { id: 'cart_b', x: 56.0, z: -29.9, size: [1.8, 1.0, 1.5], kind: 'heavy', note: 'no wheels' },
  { id: 'planks', x: 64.1, z: -18.4, size: [1.5, 0.55, 2.2], kind: 'heavy', note: 'Maia sits on them' }, { id: 'grindstone', x: 55.7, z: -24.168, size: [0.82, 0.98, 0.536], kind: 'heavy' }, { id: 'yard_bench', x: 55.4, z: -18.6, size: [0.6, 0.8, 1.6], kind: 'heavy', note: 'tools' },
  { id: 'soup_stove', x: 60.2, z: -30.4, size: [0.6, 0.7, 0.6], kind: 'heavy' }, { id: 'soup_pot', x: 60.2, z: -30.4, y: 0.7, size: [0.42, 0.32, 0.42], kind: 'loose', round: true, soft: true, note: 'Theo stirs, Maia tastes' },
  { id: 'bucket', x: 57.5, z: -28.2, size: [0.32, 0.34, 0.32], kind: 'loose', round: true, note: 'Theo falls over it. The same one stands in the lane on day 3' },
  { id: 'ball1', x: 58.9, z: -28.1, y: 1.1, size: [0.14, 0.14, 0.14], kind: 'loose', round: true, soft: true, use: ['HOLD', 'SEND', 'TAKE', 'THROW'], note: 'leather, 14 cm' }, { id: 'ball2', x: 62.6, z: -28.5, y: 1.1, size: [0.14, 0.14, 0.14], kind: 'loose', round: true, soft: true, use: ['HOLD', 'SEND', 'TAKE', 'THROW'] }, { id: 'ball3', x: 62.2, z: -28.5, y: 1.0, size: [0.14, 0.14, 0.14], kind: 'loose', round: true, soft: true, use: ['HOLD', 'SEND', 'TAKE', 'THROW'] },
]);
