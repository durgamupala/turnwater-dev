import { Late } from '../late/late';
import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import { near } from '../near';
import { spare } from '../spare';
import type { Sim } from '../sim';
import { land } from '../world';
import { battle } from './battle';
import { hush } from './hush';
import { last } from './last';
import { BOX, build, ground, hyp, ray, SEATS, X } from './plan';
import { quiet } from './quiet';
import { Storm } from './state';
export const under = (x: number, z: number) => (x > 1100 ? ground(x, z) : x < -9.5 ? land(x, z) : 0);
/** everything of mission 46 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { spare(S, 'p_46_', { inside: /./ }); build(S.solids); const cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const nav = new Nav(S.solids, { y: ground, steep: () => [0, 0] }, [X - BOX, X + BOX, -BOX, BOX]); walkers(S, nav); const M = new Storm(S, nav); M.seats = SEATS.filter(([u, z]) => !S.solids.touches(X + u, z, ground(X + u, z), 0.5)); const late = new Late(S, { way: (f, p) => { const [x, z] = nav.next(f, p.x, p.z, S.t); return { x, z }; }, free: (f) => S.solids.near(f.x, f.z, 1).size === 0, hunt: false }); M.late = late; Object.assign(S.parts, battle(M), hush(M), quiet(M, late), last(M, k));
  near(S, 'p_46_', { radu: ['Radu: “My ear’s still ringing. You’ve got hands like a door.”', 'Radu: “If it moves again, I didn’t do it.”'], jonah: ['Jonah: “I haven’t touched anything!”'], selim: ['Selim: “I’d sing something. But we’d better find out first whether it likes that.”'], matvei: ['Matvei: “Four hundred dinners with that pot. It’s never saved my life before.”'], brown: ['“He’s from Dala. He’s got a photo of his dog. It’s a good dog.”', '“I can sit still. I worked in an office.”', '“My foot’s asleep. It’s the only one here who’s lucky.”'], grey: ['“Is it true that you people eat pears with salt?”', '“I shot at that barn all morning. I’d like to say sorry to it.”', '“Shh.”'], beaten: ['“Good punch.” He means it.', '“I’ll just stay here, if that’s all right.”'], bruno: ['Bruno: “I came to fetch my people. I can’t tell which ones they are.”'], ainur: ['Ainur: “I’ve never seen a retreat in which everybody smiles.”'], ulan: ['Ulan: “You could have let go. I’d have let go.”'] }, ['p_46_late', 'p_46_still']);
  let told = -99; const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on && M.job) { i.jump = false; i.fire = false; } const empty = on && (!!S.part?.bare || !!M.job); if (empty) { i.fire = false; y.gun = 'hammer'; } else if (on && y.gun === 'hammer' && M.armed) y.gun = 'rifle'; step(dt, i); if (!M.on || S.dead) return; M.step(dt * S.slow); if (S.offers.length && S.offer?.k !== 'part' && S.offer?.k !== 'hit') S.offer = { k: 'part', s: S.offers[0].s };
    /* without a storm: the box */ const d = hyp(y.x - X, y.z), R = 73; if (d > R) { S.solids.move(y, 0.3, (X - y.x) / d * (d - R), -y.z / d * (d - R)); if (S.t - told > 12 || S.t < told) { told = S.t; S.say('Further on there are stakes with skulls painted on them. Nobody goes there, neither ours nor theirs.'); } } };
  return { M, nav, late }; }
