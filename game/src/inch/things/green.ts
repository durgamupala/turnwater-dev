import { wall, type Thing } from './list';
import type { Box, Ivy, Pot } from '../places/green';
/* Plants at the houses of Oven Street. The boxes hang there already (tools/game/walkstreet kit.py, home.py); the ivy and the pots are solid like everything else */
const b = (x0: number, x1: number, y: number, z: number, kind?: 0 | 1): Box => ({ x0, x1, y, z: Math.abs(z) * Math.sign(z), out: z > 0 ? -1 : 1, kind });
export const BOXES: Box[] = [b(9.57, 10.93, 1.11, 7.07, 0), b(17.02, 18.38, 1.11, 7.07, 0), b(0.86, 1.78, 4.39, 6.27, 1), b(6.08, 7, 4.4, 6.29, 1), b(32.01, 32.91, 4.39, 6.25, 0), b(37.08, 37.98, 4.4, 6.3, 0), b(57.08, 58.18, 4.27, 6.69, 0), b(60.04, 61.15, 4.27, 6.71, 0), b(63.02, 64.11, 4.27, 6.71, 0),
  b(1.83, 3.04, 4.23, -6.8, 1), b(4.51, 5.7, 4.24, -6.87, 1), b(7.34, 8.54, 4.25, -6.88, 1)];
export const IVY: Ivy[] = [{ x0: 0.38, x1: 1.0, y1: 6.6, z: -6.71, out: 1, seed: 3 }, { x0: -0.82, x1: -0.22, y1: 5.4, z: 6.71, out: -1, seed: 8 }];
export const POTS: Pot[] = [];
export const plants: Thing[] = [...IVY.map((v, i) => wall(`ivy_${i + 1}`, v.x0 - 0.1, v.x1 + 0.1, Math.min(v.z, v.z + v.out * 0.13), Math.max(v.z, v.z + v.out * 0.13), 0, 3)), ...POTS.map((p, i): Thing => ({ id: `pot_${i + 1}`, x: p.x, z: p.z, y: p.y ?? 0, size: [p.r * 2, p.h, p.r * 2], kind: 'heavy', round: true, note: 'a flower pot; the leaves above it give way' }))];
