import { CORNER as C, CUTS, LANE as L } from '../map';
import { plants } from './green';
import { wall, type Thing, built } from './list';
import { workshop } from './workshop';
/* The lane behind the bakery, 40 by 3 metres. Owner: part E */
const [x0, x1, z0, z1] = L;
export const lane: Thing[] = built([
  ...plants('lane'),
  wall('lane_wall_bakery', x0, CUTS.mid[0], z1, z1 + 2.4, 0, 7, { note: 'back walls; the bakery\u2019s back door at x = 12.8' }), wall('lane_wall_mid', CUTS.mid[0], 29.6, z1, z1 + 0.4, 0, 3, { note: 'Theo sits against this one' }), wall('lane_gate', 29.6, CUTS.mid[1], z1 - 0.037, z1 + 0.07, -0.04, 2.395, { kind: 'move', note: 'shut; the handcart stands before it' }), wall('lane_wall_south', CUTS.mid[1], x1, z1, z1 + 2.4, 0, 7), wall('lane_wall_north', x0, x1, z0 - 3, z0, 0, 6),
  ...workshop('lane_ws_', 'lane'), { opens: [{ dx: 0, dz: 0.95 }], id: 'lane_door', x: x1 - 0.066, z: -20.4, y: -0.03, size: [0.078, 2.133, 1.106], kind: 'move', use: ['OPEN'], note: 'Adam goes in first in S6' },
  wall('corner_wall_west', C[0] - 0.4, C[0], C[2], C[3] + 0.4, 0, 6), wall('corner_wall_south', C[0] - 0.4, C[1], C[3], C[3] + 0.4, 0, 6, { note: 'the six come from the north, z = -30, round the corner at (10, -21.9)' }),
  // where they come from: the way goes on to z = -34 and turns off to the west
  wall('corner_wall_east', C[1], C[1] + 4, -34, z0 - 3, 0, 6), wall('corner_wall_north', -5, C[1] + 4, -34.4, -34, 0, 6.4), wall('corner_way_south', -5, C[0] - 0.4, C[2], C[2] + 0.4, 0, 6), wall('corner_way_end', -5.4, -5, -34, C[2], 0, 6),
  { id: 'lane_barrel1', x: 21.4, z: -21.5, size: [0.6, 0.9, 0.6], kind: 'heavy', round: true }, { id: 'lane_barrel2', x: 20.7, z: -21.52, size: [0.56, 0.82, 0.56], kind: 'heavy', round: true }, { id: 'lane_crate1', x: 44.65, z: -21.525, size: [0.9, 0.55, 0.65], kind: 'heavy' }, { id: 'lane_crate2', x: 44.6, z: -21.55, y: 0.55, size: [0.6, 0.41, 0.5], kind: 'heavy' }, { id: 'corner_crate', x: 6.4, z: -20.8, size: [0.7, 0.5, 0.8], kind: 'heavy' },
  { id: 'handcart', x: 29.7, z: -19.65, size: [1.7, 0.81, 1.06], kind: 'heavy', thin: true, note: 'planks on it; Theo is on its far side in S5. A metre of room beside it' }, { id: 'lane_bucket', x: 13.3, z: -21.35, size: [0.32, 0.34, 0.32], kind: 'loose', round: true, thin: true, note: 'the bucket from the yard; a soldier falls over it' },
  { id: 'lane_planks', x: 36.8, z: -19.2, size: [2.4, 0.37, 0.35], kind: 'heavy' }, { id: 'plank_you', x: 34.6, z: -20.35, y: 1.45, size: [2.4, 0.04, 0.2], kind: 'loose', soft: true, in: ['S5'], note: 'on your shoulder' }, { id: 'plank_adam', x: 31.2, z: -20.7, y: 1.45, size: [2.4, 0.04, 0.2], kind: 'loose', soft: true, in: ['S5'] }, { id: 'plank_theo', x: 28.2, z: -19.5, y: 1.5, size: [2.4, 0.04, 0.2], kind: 'loose', soft: true, in: ['S5'], note: 'slide off his shoulder one after another' },
]);
