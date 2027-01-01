import { spare } from '../spare';
import type { Kit } from '../missions';
import type { Input, Sim } from '../sim';
import { near } from '../near'; import { through } from '../through';
import { camp } from './camp';
import { field } from './field';
import { gate } from './gate';
import { goran } from './goran';
import { ground } from './plan';
import { Relief } from './state';
import { wall } from './wall';
import { yard } from './yard';
/** everything of mission 39 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { spare(S, 'p_39_', { inside: /yard|goran/ }); const M = new Relief(S); Object.assign(S.parts, yard(M), goran(M), field(M), camp(M), gate(M), wall(M, k.done)); through(S, 'p_39_', () => false);
  /* the ground stops a shot and a camera too */ const cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thin = 0, all = false) => { const q = cast(o, d, max, thin, all); if (o.x < 1500 || d.y > -1e-4) return q; let t = (ground(o.x, o.z) - o.y) / d.y; if (t < 0) return q; for (let i = 0; i < 4; i++) t = Math.max(0, (ground(o.x + d.x * t, o.z + d.z * t) - o.y) / d.y); return t < q.t ? { t, hit: null } : q; };
  const step = S.step.bind(S); S.step = (dt: number, inp: Input) => { if (!M.on) { step(dt, inp); return; } step(dt, inp); if (!M.on) return; M.after(dt * S.slow, !!S.part?.still); if (S.offers.length > 3) S.offers.length = 3; if (S.offers.length && !S.offer) S.offer = { k: 'part', s: S.offers[0].s }; };
  near(S, 'p_39_', {
    driver: ['“I drove hay for twenty years. Hay never shot at me.”', '“My wife thinks I’m in the brickworks tonight.”', '“If you put your hand up, I stop. If I stop, the one behind me swears.”', '“My cousin lives over there. I owe him a ladder.”', '“She pulls to the left. So do I.”'],
    friend: ['“Mine’s the loaf with the burnt corner. Tell them that one’s the best.”', '“Forty trucks. And all of them borrowed.”', '“If Goran asks, you never saw me.”'],
    watch: ['“I haven’t seen you. I haven’t seen forty of you.”', '“It’s quiet tonight. I’d leave it like that.”'],
    dalas: ['“I had you in my sights at noon. Good thing I’m short-sighted.”', '“Is there any more of the dark bread?”', '“My boy’s asleep with a loaf in his arm.”'],
  }, ['p_39_share', 'p_39_throw'], ['driver']);
  return { M, ground }; }
