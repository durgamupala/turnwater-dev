/* what stands round a point: node near.cjs u v r */
import { Solids } from '../../../src/foot/solids'; import { Sim } from '../../../src/first/sim'; import { rules } from '../../../src/first/m11/rules';
const [u, v, r] = process.argv.slice(2).map(Number), S = new Sim(new Solids(), 1); rules(S, { done: () => {} }); for (const s of S.solids.near(2000 + u, v, r)) console.log(s.id, (s.x - 2000).toFixed(2), s.z.toFixed(2), 'h', s.hx.toFixed(2), s.hz.toFixed(2), 'y', s.y0.toFixed(2), s.y1.toFixed(2), s.off ? 'off' : '', s.thin ? 'thin' : '');
