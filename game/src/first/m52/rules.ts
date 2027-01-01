import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import { near } from '../near';
import type { Sim } from '../sim';
import { spare } from '../spare';
import { land } from '../world';
import { first } from './first';
import { BOX, build, ground, hyp, ray, X } from './plan';
import { second } from './second';
import { Camp } from './state';
import { third } from './third';
import { wolves } from './wolves';
export const under = (x: number, z: number) => (x > 1100 ? ground(x, z) : x < -9.5 ? land(x, z) : 0);
/** everything of mission 52 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { spare(S, 'p_52_'); build(S.solids); const cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const nav = new Nav(S.solids, { y: ground, steep: () => [0, 0] }, [X + BOX.u0 - 8, X + BOX.u1 + 8, BOX.z0 - 8, BOX.z1 + 8]); walkers(S, nav); const M = new Camp(S, nav); M.stand('ring'); Object.assign(S.parts, first(M), wolves(M), second(M), third(M, k));
  near(S, 'p_52_', { grey: ['“I’ve got three pairs of socks on. Two of them are mine.”', '“At home I’d be complaining about the heat now.”', '“If you don’t move your nose, it stays on.”', '“My grandfather got lost in the snow. He always said it was nice and quiet.”', '“I sneezed, and it clinked.”'], pohl: ['Pohl: “I’ve been counting them. I can’t stop. It always comes out too many.”', 'Pohl: “A sergeant doesn’t freeze. He gets stiffer.”'], stoker: ['Ilo: “Coal’s like people. You’ve got to let some air at it.”'], cook: ['The cook: “There’s soup. There’s always soup. Today it’s more of an idea.”'], major: ['The major: “In the plan it’s spring.”'], goose: ['Klara the goose looks at you as if you were weather.'], tea: ['The tea woman: “Two hands on the cup. That’s what they’re for.”'], groom: ['The groom: “They’re afraid of wolves, of gusts and of the trumpet. Otherwise they’re heroes.”'], trum: ['The trumpeter: “My lips freeze on. Last time I played for two hours.”'], guard: ['The guard: “We’re two days late. Sign here, please.”'], master: ['The stationmaster: “The 2.10’s on time. For the first time.”'], oyma: ['Oyma: “Snow’s only water that’s thinking.”'] }, ['p_52_roll', 'p_52_train', 'p_52_stop']);
  let told = -99; const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on && M.job) { i.jump = false; i.fire = false; } const empty = on && (!!S.part?.bare || !!M.job || M.hold !== null); if (empty) { i.fire = false; y.gun = 'hammer'; } else if (on && y.gun === 'hammer' && M.armed) y.gun = 'rifle'; if (on && M.cold > 0.8) { i.mx *= 0.82; i.my *= 0.82; } if (on && !S.dead) M.late.step(dt * S.slow); step(dt, i); if (!M.on) { M.leave(); return; } if (S.dead) return; M.step(dt * S.slow); if (S.offers.length && S.offer?.k !== 'part' && S.offer?.k !== 'hit') S.offer = { k: 'part', s: S.offers[0].s };
    /* as far as it goes, and why */ const tell = (s: string) => { if (S.t - told > 12 || S.t < told) { told = S.t; S.say(s); } }; const u = y.x - X, a = BOX.u0 + 3, b = BOX.u1 - 3, c = BOX.z0 + 3, d = BOX.z1 - 3; if (u < a) S.solids.move(y, 0.3, a - u, 0); if (u > b) S.solids.move(y, 0.3, b - u, 0); if (y.z < c) S.solids.move(y, 0.3, 0, c - y.z); if (y.z > d) S.solids.move(y, 0.3, 0, d - y.z); if (u < a || u > b || y.z < c || y.z > d) tell(y.z < c ? 'Here the snow stands up like a wave. Behind it there’s only more of it.' : u > b ? 'Further on the ground ends, and the bridge isn’t there any more. You turn round.' : 'The wind has piled up a wall here, higher than a house. Nobody gets over it. You turn round.'); void hyp; };
  return { M, nav }; }
