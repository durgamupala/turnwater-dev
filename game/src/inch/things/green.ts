import { wall, type Thing } from './list';
import type { Box, Ivy, Pot } from '../places/green';
/* Plants at the houses of Oven Street. The boxes hang there already (tools/game/walkstreet kit.py, home.py); the ivy and the pots are solid like everything else */
const b = (x0: number, x1: number, y: number, z: number, kind?: 0 | 1): Box => ({ x0, x1, y, z: Math.abs(z) * Math.sign(z), out: z > 0 ? -1 : 1, kind });
export const BOXES: Box[] = [b(9.57, 10.93, 1.11, 7.07, 0), b(17.02, 18.38, 1.11, 7.07, 0), b(0.86, 1.78, 4.39, 6.27, 1), b(6.08, 7, 4.4, 6.29, 1), b(32.01, 32.91, 4.39, 6.25, 0), b(37.08, 37.98, 4.4, 6.3, 0), b(57.08, 58.18, 4.27, 6.69, 0), b(60.04, 61.15, 4.27, 6.71, 0), b(63.02, 64.11, 4.27, 6.71, 0),
  b(1.83, 3.04, 4.23, -6.8, 1), b(4.51, 5.7, 4.24, -6.87, 1), b(7.34, 8.54, 4.25, -6.88, 1)];
export const IVY: Ivy[] = [{ x0: 0.38, x1: 1.0, y1: 6.6, z: -6.71, out: 1, seed: 3 }, { x0: -0.82, x1: -0.22, y1: 5.4, z: 6.71, out: -1, seed: 8 }];
export const POTS: Pot[] = [];
export const GREEN: Record<'street' | 'yard' | 'lane' | 'bridge', { boxes?: Box[]; ivy: Ivy[]; pots: Pot[] }> = {
  street: { boxes: BOXES, ivy: IVY, pots: POTS },
  yard: { ivy: [{ x0: -23.3, x1: -21.0, y1: 2.75, z: 65, out: -1, turn: true, seed: 2 }, { x0: 62.0, x1: 63.6, y1: 2.45, z: -31, out: 1, seed: 5 }], pots: [{ x: 58.0, z: -17.27, r: 0.16, h: 0.27 }, { x: 58.46, z: -17.24, r: 0.13, h: 0.22 }, { x: 58.92, z: -17.27, r: 0.15, h: 0.25 }] },
  lane: { ivy: [{ x0: 38.3, x1: 39.5, y1: 4.6, z: -21.9, out: 1, seed: 4 }], pots: [] },
  bridge: { ivy: [{ x0: 91.5, x1: 92.3, y1: 5.0, z: -43, out: 1, turn: true, seed: 6 }], pots: [] },
};
export const plants = (place: keyof typeof GREEN): Thing[] => { const g = GREEN[place]; return [/* boxes low enough to touch */ ...(g.boxes ?? []).filter((q) => q.y < 2).map((q, i) => { const w = (q.x1 - q.x0) * 0.09, a = q.z - q.out * 0.12, b = q.z + q.out * 0.24; return wall(`${place}_flowers_${i + 1}`, q.x0 - w, q.x1 + w, Math.min(a, b), Math.max(a, b), q.y - 0.22, q.y + 0.62); }), ...g.ivy.map((v, i) => { const a = Math.min(v.z, v.z + v.out * 0.16), b = Math.max(v.z, v.z + v.out * 0.16), c = v.x0 - 0.42, d = v.x1 + 0.42; return v.turn ? wall(`${place}_ivy_${i + 1}`, a, b, c, d, 0, Math.min(3, v.y1)) : wall(`${place}_ivy_${i + 1}`, c, d, a, b, 0, Math.min(3, v.y1)); }), ...g.pots.map((p, i): Thing => ({ id: `pot_${i + 1}`, x: p.x, z: p.z, y: p.y ?? 0, size: [p.r * 2.9, p.h + p.r * 2.4, p.r * 2.9], kind: 'heavy', round: true, note: 'a flower pot with its plant' }))]; };
