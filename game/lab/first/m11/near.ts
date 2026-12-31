import { Solids } from '../../../src/foot/solids';
import { AT, Dala } from '../../../src/first/m11/town';
import { Nav } from '../../../src/first/m2/nav';
const S = new Solids(), D = new Dala(S), a = process.argv.slice(2).map(Number); void D;
for (let i = 0; i + 1 < a.length; i += 2) { console.log('at', a[i], a[i + 1]); for (const s of S.near(AT + a[i], a[i + 1], 1.6)) console.log('  ', s.id, (s.x - AT).toFixed(2), s.z.toFixed(2), 'half', s.hx.toFixed(2), s.hz.toFixed(2), 'turn', s.turn.toFixed(2), 'y', s.y0, s.y1, s.off ? 'off' : '', s.thin ? 'thin' : ''); }
void Nav;
