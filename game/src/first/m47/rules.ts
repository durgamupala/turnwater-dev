import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import { near } from '../near';
import type { Sim } from '../sim';
import { land } from '../world';
import { chase } from './chase';
import { crate } from './crate';
import { five } from './five';
import { fight } from './out';
import { build, ground, LOW, MID, ray, X } from './plan';
import { more } from './more';
import { Keep } from './state';
import { up } from './up';
import { word } from './word';
export const under = (x: number, z: number) => (x > 1100 ? ground(x, z) : x < -9.5 ? land(x, z) : 0);
/** everything of mission 47 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { build(S.solids); const cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const nav = new Nav(S.solids, { y: ground, steep: () => [0, 0] }, [X - 28, X + 28, -50, 46]); walkers(S, nav); const M = new Keep(S, nav); Object.assign(S.parts, up(M), chase(M), five(M), fight(M), word(M, k), more(M), crate(M));
  near(S, 'p_47_', { radu: ['Radu: “I told my wife I’m on guard tonight. It isn’t even a lie.”', 'Radu: “If we get shot, I’d like it to be because of the turnips.”'], rank: ['“My bolt’s being oiled.” – “Mine too.” – “Who’s actually on guard?”', '“The captains are having dumplings. I’ve smelt it.”', '“Left foot, right foot. I’ve been here for two years.”', '“Was that the horn?” – “That’s Yuri, blowing his nose.”'], babur: ['The sergeant: “Armourer! If one of them squeaks, you’ll oil me next!”'], hungry: ['“Is that for us?” He holds out his cup already.'], grey: ['“Cold, isn’t it?” – “Colder than yesterday.” That’s the whole conversation, every night.'], sleepy: ['“Is it morning?” – “No.” – “Then why’s everybody running?”', '“That’s my left boot. And that’s my left boot, too.”'], washer: ['“Out of my laundry!” she calls. Not to you. To the ones behind you.'], old: ['“I’ll raise you two buttons,” says the one. “Those are mine,” says the other.'], saltanat: ['Saltanat: “I never miss. It’s a nuisance, if one doesn’t want to hit.”'], rustem: ['Rustem: “I’ve planned for everything. Not for a stationery cupboard.”'], kuat: ['Kuat: “Has anybody thought of breakfast?”'], bolat: ['“My hand still hurts,” he says. He says it like a compliment.'], madina: ['Madina: “Snow. That’s just water that can’t make up its mind.”'] }, ['p_47_chase', 'p_47_roofs', 'p_47_five', 'p_47_hose']);
  const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on) { M.before(i); i.fire = false; y.gun = 'hammer'; } step(dt, i); if (!M.on || S.dead) return; M.step(dt * S.slow); /* over the edge: there's no way back up the rock on foot, so somebody fetches him */ { const ph = String(S.phase).slice(5), up3 = /^(five|lamp|pens)$/.test(ph), off = ph === 'hoist' ? y.y < LOW + 2 && (Math.abs(y.x - X) > 26.8 || y.z > 47 || y.z < 29) : y.y < (up3 ? MID + 1.5 : -4); if (off && y.air <= 0 && !M.zip && !S.lead) M.lost(y.y < -4 ? 'Deep snow, luckily. Radu lets down a rope, says nothing, and pulls. Once more.' : 'Over the wall, and into a heap of snow. Radu: “That was the quick way down. Now the other way.”'); } if (S.offers.length && S.offer?.k !== 'part') S.offer = { k: 'part', s: S.offers[0].s }; else if (!S.offers.length && S.offer) S.offer = null; };
  return { M, nav }; }
