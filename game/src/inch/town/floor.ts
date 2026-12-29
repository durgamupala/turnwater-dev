import { ground } from '../edges';
import { street } from '../things/street';
/* The ground a foot meets in Oven Street: road, pavement, the steps before the doors and the floors behind them. */
const flats = street.filter((t) => /_(step\d|floor)$/.test(t.id)).map((t) => ({ x0: t.x - t.size[0] / 2, x1: t.x + t.size[0] / 2, z0: t.z - t.size[2] / 2, z1: t.z + t.size[2] / 2, y: (t.y ?? 0) + t.size[1] }));
export const standOn = (x: number, z: number): number => { let y = ground(x, z); for (const f of flats) if (x > f.x0 && x < f.x1 && z > f.z0 && z < f.z1 && f.y > y) y = f.y; return y; };
