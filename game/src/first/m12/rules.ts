import { talk } from '../talk';
import { Late } from '../late/late';
import { apart } from '../m2/apart';
import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import type { Sim } from '../sim';
import { day } from './day';
import { herd } from './herd';
import { last } from './last';
import { night } from './night';
import { BOX, height, ray, ring, river, X } from './plan';
import { Plain } from './state';
import { wind } from './wind';
/** everything of mission 12 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  talk(S, 'p_12_', { town: ['“Smells of grass and horse. I could get used to one of them.”', '“I’ve slept in a bakery, a cellar and a school. A tent’s new.”', '“Out here you see Monday coming on Sunday.”', '“Somebody has to sit by the fire. I’ll do it.”', '“If the bells ring, I’m up. If a goat rings them, I’m angry.”'], p_12_herd: ['“Slowly with the pale one. She decides, not you.”', '“A horse hears your heart. So have a calm one.”'], p_12_wind: ['“Hold something! Anything that’s tied down!”'], '*': ['“The sky’s too big here. Where do they keep the edges?”'] }); const M = new Plain(S), late = new Late(S, { free: (f) => S.solids.near(f.x, f.z, 1).size === 0 }), cast = S.solids.ray.bind(S.solids), move = S.solids.move.bind(S.solids), ground = S.solids.ground;
  S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; }; S.solids.move = (p, r, dx, dz, tall) => ((p as unknown) === S.you && M.H.fixed ? false : move(p, r, dx, dz, tall)); void ground;
  const wet = (x: number, z: number) => { const [r, a] = ring(x, z); return river(r, a); }, nav = new Nav(S.solids, { y: height, steep: (x, z) => (wet(x, z) > 0.4 ? [2, 0] : [0, 0]) }, [BOX[0], BOX[1], BOX[2], BOX[3]]); walkers(S, nav);
  /* the shared contact rule asks for the name of a part of mission 2 */ const like = Object.create(S, { phase: { get: () => 'p_2_like' } }) as Sim;
  const step = S.step.bind(S); let told = -99; S.step = (dt, i) => { const on = S.phase.startsWith('p_12_'); if (on && M.H.fixed) i.jump = false; step(dt, i); if (!on) return; const y = S.you; if (!M.H.fixed) { const c = y.climb; if (c && (ring(c.b.x, c.b.z)[0] > 1.02 || c.b.x > 2110.5)) { y.climb = null; y.vy = 0; } if (M.bank(y, 1.012) && (S.t - told > 9 || S.t < told)) { told = S.t; S.say(y.x > 2100 ? 'Out there are three hundred riders. In here there’s grass up to your chest.' : 'The river pulls at your legs. Nobody swims that, not even the goats.'); } } if (M.site && /day|herd|night/.test(S.phase)) { const n = S.offers.length; M.shops.step(S, dt * S.slow, !S.busy && !M.H.mine); /* at the chest the buttons are only his */ if (S.offers.length > n) S.offers = S.offers.slice(n); } /* the Late keep themselves apart; everybody else here */ if (S.phase !== 'p_12_late') apart(like, M.H); };
  Object.assign(S.parts, day(M), night(M), herd(M), wind(M), last(M, late, k)); void X; return { M, late, nav };
}
