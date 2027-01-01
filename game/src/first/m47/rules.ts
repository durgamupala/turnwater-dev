import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import { near } from '../near';
import type { Sim } from '../sim';
import { land } from '../world';
import { chase } from './chase';
import { five } from './five';
import { fight } from './out';
import { build, ground, ray, X } from './plan';
import { Keep } from './state';
import { up } from './up';
import { word } from './word';
export const under = (x: number, z: number) => (x > 1100 ? ground(x, z) : x < -9.5 ? land(x, z) : 0);
/** everything of mission 47 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { build(S.solids); const cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const nav = new Nav(S.solids, { y: ground, steep: () => [0, 0] }, [X - 28, X + 28, -50, 46]); walkers(S, nav); const M = new Keep(S, nav); Object.assign(S.parts, up(M), chase(M), five(M), fight(M), word(M, k));
  near(S, 'p_47_', { radu: ['Radu: “I told my wife I’m on guard tonight. It isn’t even a lie.”', 'Radu: “If we get shot, I’d like it to be because of the turnips.”'], rank: ['“My bolt’s being oiled.” – “Mine too.” – “Who’s actually on guard?”', '“The captains are having dumplings. I’ve smelt it.”', '“Left foot, right foot. I’ve been here for two years.”', '“Was that the horn?” – “That’s Yuri, blowing his nose.”'], babur: ['The sergeant: “Armourer! If one of them squeaks, you’ll oil me next!”'], hungry: ['“Is that for us?” He holds out his cup already.'], grey: ['“Cold, isn’t it?” – “Colder than yesterday.” That’s the whole conversation, every night.'], sleepy: ['“Is it morning?” – “No.” – “Then why’s everybody running?”', '“That’s my left boot. And that’s my left boot, too.”'], washer: ['“Out of my laundry!” she calls. Not to you. To the ones behind you.'], old: ['“I’ll raise you two buttons,” says the one. “Those are mine,” says the other.'], saltanat: ['Saltanat: “I never miss. It’s a nuisance, if one doesn’t want to hit.”'], rustem: ['Rustem: “I’ve planned for everything. Not for a stationery cupboard.”'], kuat: ['Kuat: “Has anybody thought of breakfast?”'], bolat: ['“My hand still hurts,” he says. He says it like a compliment.'], madina: ['Madina: “Snow. That’s just water that can’t make up its mind.”'] }, ['p_47_chase', 'p_47_roofs', 'p_47_five', 'p_47_hose']);
  const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on) { M.before(i); i.fire = false; y.gun = 'hammer'; } step(dt, i); if (!M.on || S.dead) return; M.step(dt * S.slow); if (S.offers.length && S.offer?.k !== 'part') S.offer = { k: 'part', s: S.offers[0].s }; else if (!S.offers.length && S.offer) S.offer = null; };
  return { M, nav }; }
