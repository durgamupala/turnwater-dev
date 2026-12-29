import { H, KITCHEN as K } from '../map';
import { wall, type Thing } from './list';
/* The kitchen, 4 by 5 metres. Owner: part D. Heights are above the road; the floor is 0.30 */
const [x0, x1, z0, z1] = K.room, t = K.walls, f = H.floor, top = f + H.room, d = K.door, w = K.window;
export const kitchen: Thing[] = [
  wall('kitchen_floor', x0 - t, x1 + t, z0 - t, z1 + t, 0, f), wall('kitchen_ceiling', x0 - t, x1 + t, z0 - t, z1 + t, top, top + 0.2, { soft: true, note: 'beams; the roof above goes up with it in S4' }),
  wall('wall_west', x0 - t, x0, z0 - t, z1 + t, f, top), wall('wall_east', x1, x1 + t, z0 - t, z1 + t, f, top),
  wall('wall_door_left', x0, d.x - d.w / 2, z0 - t, z0, f, top), wall('wall_door_right', d.x + d.w / 2, x1, z0 - t, z0, f, top), wall('wall_over_door', d.x - d.w / 2, d.x + d.w / 2, z0 - t, z0, f + d.h, top),
  wall('wall_window_left', x0, w.x - w.w / 2, z1, z1 + t, f, top), wall('wall_window_right', w.x + w.w / 2, x1, z1, z1 + t, f, top), wall('wall_under_window', w.x - w.w / 2, w.x + w.w / 2, z1, z1 + t, f, f + w.y0), wall('wall_over_window', w.x - w.w / 2, w.x + w.w / 2, z1, z1 + t, f + w.y1, top),
  wall('window_glass', w.x - w.w / 2, w.x + w.w / 2, w.z - 0.01, w.z + 0.01, f + w.y0, f + w.y1, { in: ['S1'], thin: true, note: 'breaks at 0:12 of S1: the hole is KITCHEN.hole, pieces hang in the curtain' }), wall('window_plank', w.x - w.w / 2 - 0.1, w.x + w.w / 2 + 0.1, z1 - 0.03, z1, f + w.y0 - 0.05, f + w.y1 + 0.05, { in: ['S4'] }),
  { id: 'front_door', x: d.x, z: d.z, y: f, size: [d.w, d.h, 0.05], kind: 'move', use: ['OPEN'], note: 'hinge at x = 12.3, opens inwards against the west side; stands open in S4' },
  { id: 'doorstep', x: d.x, z: 7.05, y: 0, size: [1.4, 0.17, 0.7], kind: 'heavy', note: 'cracked after S4, for the rest of the game. Goes up with the kitchen? No: it stays below' },
  { id: 'table', x: 12.4, z: 10.6, size: [0.8, 0.75, 1.5], kind: 'heavy', note: 'Maia fits under it' },
  { id: 'bench_west', x: 11.62, z: 10.6, size: [0.3, 0.45, 1.3], kind: 'heavy', thin: true }, { id: 'bench_east', x: 13.18, z: 10.6, size: [0.3, 0.45, 1.3], kind: 'heavy', thin: true },
  { id: 'stove', x: 11.15, z: 9.0, size: [0.7, 0.85, 0.8], kind: 'heavy', use: ['OPEN'], note: 'its door opens to the east; fire inside' }, { id: 'stove_pipe', x: 10.9, z: 9.0, y: f + 0.85, size: [0.14, 1.9, 0.14], kind: 'heavy', round: true },
  { id: 'sink', x: 11.1, z: 12.3, size: [0.6, 0.9, 0.6], kind: 'heavy', use: ['OPEN'], note: 'tap runs' },
  { id: 'dresser', x: 14.58, z: 10.4, size: [0.44, 0.9, 1.3], kind: 'heavy', use: ['OPEN'], note: 'drawers' }, { id: 'plate_shelf', x: 14.68, z: 10.4, y: f + 1.45, size: [0.24, 0.45, 1.3], kind: 'heavy', soft: true, note: 'on the wall over the dresser, plates in it' }, { id: 'radio', x: 14.55, z: 10.75, y: f + 0.9, size: [0.24, 0.26, 0.4], kind: 'loose', soft: true, note: 'on the dresser. Silent until S10' },
  { id: 'bed', x: 14.0, z: 8.15, size: [1.6, 0.55, 0.9], kind: 'heavy', note: 'the bed corner, with a curtain on a rail' }, { id: 'curtain', x: 13.4, z: 8.7, y: f + 0.3, size: [0.3, 1.8, 0.08], kind: 'move', use: ['OPEN'], soft: true, note: 'drawn aside' },
  { id: 'window_bars', x: w.x, z: w.z, y: f + w.y0, size: [w.w, w.y1 - w.y0, 0.045], kind: 'wall', soft: true, note: 'the frame: three panes wide, two high. The hole is in the middle one of the upper row' },
  { id: 'curtain_left', x: 11.6, z: 12.57, y: f + 0.82, size: [0.3, 1.5, 0.1], kind: 'move', use: ['OPEN'], soft: true, note: 'at the window; glass hangs in it after S1' }, { id: 'curtain_right', x: 13.2, z: 12.57, y: f + 0.82, size: [0.3, 1.5, 0.1], kind: 'move', use: ['OPEN'], soft: true }, { id: 'curtain_rod', x: 12.4, z: 12.57, y: f + 2.32, size: [1.96, 0.03, 0.03], kind: 'heavy', soft: true },
  ...[8.4, 9.6, 10.8, 12.0].map((z, i): Thing => ({ id: 'beam' + (i + 1), x: 12.8, z, y: top - 0.17, size: [4, 0.17, 0.15], kind: 'wall', soft: true, note: 'over your head' })),
  { id: 'wood_basket', x: 11.02, z: 8.2, size: [0.38, 0.3, 0.3], kind: 'heavy', thin: true, note: 'logs for the stove' }, { id: 'water_bucket', x: 11.02, z: 11.7, size: [0.36, 0.34, 0.36], kind: 'heavy', thin: true, round: true }, { id: 'broom', x: 14.6, z: 12.5, size: [0.3, 1.45, 0.16], kind: 'loose', soft: true, use: ['TAKE'], note: 'stands in the corner; Maia sweeps with it' },
  { id: 'shelf_west', x: 10.89, z: 10.6, y: f + 1.42, size: [0.18, 0.4, 1.3], kind: 'heavy', soft: true, note: 'jars and pots' }, { id: 'dresser_basket', x: 14.56, z: 10.06, y: f + 0.9, size: [0.27, 0.16, 0.36], kind: 'loose', soft: true, note: 'onions' },
  { id: 'kitchen_soup', x: 11.24, z: 8.86, y: f + 0.85, size: [0.26, 0.24, 0.26], kind: 'loose', soft: true, round: true, in: ['S4'] },
  { id: 'lamp', x: 12.4, z: 10.6, y: f + 1.98, size: [0.26, 0.3, 0.26], kind: 'loose', soft: true, round: true, note: 'hangs over the table, swings in S4' },
  // on the table and the stove
  { id: 'kettle', x: 11.27, z: 9.15, y: f + 0.85, size: [0.22, 0.22, 0.18], kind: 'loose', soft: true, use: ['TAKE'], note: 'sings from the first second' },
  { id: 'board', x: 12.4, z: 10.02, y: f + 0.75, size: [0.34, 0.02, 0.22], kind: 'loose', soft: true, in: ['S1'] }, { id: 'bread', x: 12.36, z: 10.02, y: f + 0.77, size: [0.26, 0.11, 0.14], kind: 'loose', soft: true, use: ['EAT'], in: ['S1'] }, { id: 'knife', x: 12.62, z: 10.0, y: f + 0.77, size: [0.03, 0.02, 0.28], kind: 'loose', soft: true, in: ['S1'] },
  { id: 'cup', x: 12.7, z: 10.9, y: f + 0.75, size: [0.08, 0.09, 0.08], kind: 'loose', soft: true, round: true, use: ['HOLD'], in: ['S1'], note: 'rolls to the edge; caught or broken' },
  { id: 'bowl1', x: 12.2, z: 10.6, y: f + 0.75, size: [0.16, 0.07, 0.16], kind: 'loose', soft: true, round: true }, { id: 'bowl2', x: 12.6, z: 10.6, y: f + 0.75, size: [0.16, 0.07, 0.16], kind: 'loose', soft: true, round: true }, { id: 'bowl3', x: 12.4, z: 11.15, y: f + 0.75, size: [0.16, 0.07, 0.16], kind: 'loose', soft: true, round: true, in: ['S4'] }, { id: 'bowl4', x: 12.4, z: 10.05, y: f + 0.75, size: [0.16, 0.07, 0.16], kind: 'loose', soft: true, round: true, in: ['S4'] },
  { id: 'plate', x: 12.65, z: 11.1, y: f + 0.75, size: [0.2, 0.02, 0.2], kind: 'loose', soft: true, round: true, in: ['S4'], note: 'breaks if you set the kitchen down too fast' },
  { id: 'shell', x: K.hang[0], z: K.hang[2], y: K.hang[1] - 0.055, size: [0.11, 0.11, 0.42], kind: 'loose', soft: true, use: ['HOLD', 'SEND'], in: ['S1'], note: 'as long as a forearm, scratched, a number in chalk' },
];
