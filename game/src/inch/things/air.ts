import { CHURCH as C, FAR } from '../map';
import { wall, type Thing } from './list';
/* The town from above, S4. Owner: part D. Only ever seen from 10 to 40 metres up, so roofs and lamps are enough. Everything here goes down, the kitchen stays */
export const air: Thing[] = [
  wall('air_tower', ...C.tower, 0, C.height, { soft: true }), wall('air_belmar', ...FAR.belmar, -0.2, 0, { soft: true, note: 'roofs up to 12 m, about 45 buildings, small lamps along the gorge' }), wall('air_halden', ...FAR.halden, -0.2, 0, { soft: true, note: 'the same kits, the same lamps' }), wall('air_gorge', -400, 400, 112, 148, -60, -59, { soft: true }),
  { id: 'small_moon', x: FAR.moon[0], z: FAR.moon[2], y: FAR.moon[1] - 30, size: [60, 60, 60], kind: 'heavy', soft: true, round: true, note: 'a row of white lights on it: the hospital' },
];
