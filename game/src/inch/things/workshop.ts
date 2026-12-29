import { WORKSHOP } from '../map';
import { wall, type Thing } from './list';
/* The brothers' workshop from inside. Owner: part E. The yard and the lane each load it with their own names (p) and their own door open; the other door is barred from inside there. */
const [x0, x1, z0, z1] = WORKSHOP.house, T = 0.3;
export const workshop = (p: string, opens: 'yard' | 'lane'): Thing[] => {
  const h = (id: string, x: number, z: number, size: [number, number, number], more: Partial<Thing> = {}): Thing => ({ id: p + id, x, z, y: 0, size, kind: 'heavy', ...more });
  return [
    wall(p + 'wall_lane1', x0, x0 + T, z0, -20.9, 0, 5.2), wall(p + 'wall_lane2', x0, x0 + T, -19.9, z1, 0, 5.2), wall(p + 'wall_lane3', x0, x0 + T, -20.9, -19.9, 2.05, 5.2),
    wall(p + 'wall_yard1', x1 - T, x1, z0, -24.1, 0, 5.2), wall(p + 'wall_yard2', x1 - T, x1, -24.1, -22.5, 0, 0.95), wall(p + 'wall_yard3', x1 - T, x1, -24.1, -22.5, 2.25, 5.2), wall(p + 'wall_yard4', x1 - T, x1, -22.5, -21.5, 0, 5.2), wall(p + 'wall_yard5', x1 - T, x1, -21.5, -20.5, 2.05, 5.2), wall(p + 'wall_yard6', x1 - T, x1, -20.5, z1, 0, 5.2),
    wall(p + 'window', x1 - T + 0.14, x1 - T + 0.2, -24.1, -22.5, 0.95, 2.25, { note: 'a window with two cups on its sill' }), wall(p + 'wall_south', x0 + T, x1 - T, z1 - T, z1, 0, 5.2), wall(p + 'wall_north', x0 + T, x1 - T, z0, z0 + T, 0, 5.2), wall(p + 'ceiling', x0 + T, x1 - T, z0 + T, z1 - T, 2.8, 5.2),
    opens === 'yard' ? wall(p + 'bar_lane', x0 + 0.13, x0 + 0.2, -20.9, -19.9, 0, 2.05, { note: 'barred from inside: the lane is another day' }) : wall(p + 'bar_yard', x1 - 0.2, x1 - 0.13, -21.5, -20.5, 0, 2.05, { note: 'barred from inside' }),
    h('bench', 52.5, -17.65, [3, 0.84, 0.7], { note: 'vice, hammer, plane, chisels; tools on the wall over it' }), h('vice', 51.375, -17.855, [0.21, 0.2, 0.27], { y: 0.84 }), h('tools', 52.8, -17.65, [2.4, 0.2, 0.7], { y: 0.84, soft: true }), h('tool_board', 52.5, -17.34, [2.8, 0.75, 0.08], { y: 1.25, soft: true }), h('forge', 50.9, -24.15, [1.2, 0.88, 1.1], { note: 'cold' }), wall(p + 'hood', x0 + T, x0 + T + 1.2, z0 + T, z0 + T + 1.11, 2, 2.8),
    h('anvil', 52.34, -23.7, [0.5, 0.78, 0.44], { note: 'on its block' }), h('wheels', 53.52, -24.6, [1.9, 1.05, 0.2]), h('shelf', 50.47, -22.3, [0.34, 1.95, 1.2]), h('sill', 54.63, -23.3, [0.15, 0.05, 1.6], { y: 0.9, shape: 'free' }), h('cups', 54.76, -23.36, [0.1, 0.1, 0.5], { y: 0.95, kind: 'loose', soft: true }),
    h('stove', 54.3, -18.9, [0.46, 0.8, 0.46], { round: true }), h('stove_pipe', 54.3, -18.9, [0.12, 2, 0.12], { y: 0.8, round: true, shape: 'free' }), h('stool1', 53.5, -18.95, [0.34, 0.45, 0.34], { round: true }), h('stool2', 54.3, -19.75, [0.34, 0.45, 0.34], { round: true }),
  ];
};
