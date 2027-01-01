import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import { near } from '../near';
import type { Foe, Sim } from '../sim';
import { land } from '../world';
import { in_ } from './in';
import { last } from './last';
import { mock } from './mock';
import { night } from './night';
import { build, ground, hold, ray } from './plan';
import { Fake, hyp, out, X } from './state';
/** how high the ground is, here and in the real town */ export const under = (x: number, z: number) => (x > 1100 ? ground(x, z) : x < -9.5 ? land(x, z) : 0);
/** everything of mission 37 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { build(S.solids); const cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const steep = (x: number, z: number): [number, number] => { const g = ground(x, z); for (const [a, b] of [[0.6, 0], [-0.6, 0], [0, 0.6], [0, -0.6]]) if (Math.abs(ground(x + a, z + b) - g) > 0.72) return [9, 0]; return [0, 0]; }, nav = new Nav(S.solids, { y: ground, steep }, [X - 150, X + 92, -52, 52]); walkers(S, nav); const M = new Fake(S, nav); Object.assign(S.parts, in_(M), mock(M), night(M), last(M, k));
  near(S, 'p_37_', { mate: ['“Is that spoon yours? Mine’s got a hole in it.”', '“I know that street better than my own. I’ve fallen over in every corner of it.”', '“In the real one there’s a bakery, they say. With real bread.”', '“Nine weeks. My mother thinks I’m in the cavalry.”', '“Whoever plays Zora gets the pan. I want to play Zora.”'], galym: ['Galym: “Stand up straight. Straighter. That’s enough, or you’ll fall over.”', 'Galym: “I once knew somebody who died of an untied shoelace. Nearly.”'], yura: ['Yura: “Do you think they’re nice? The people in the real one?”', 'Yura: “I always get shot by the bakery. Always.”'], dina: ['Dina: “I’ve counted them: six hundred and eleven bowls. Nobody brings one back.”'], cook: ['The cook: “If you don’t like it, there’s a second sort. It’s the same.”'], tailor: ['The tailor: “Don’t lean on that. It’s only pinned.”'], laundry: ['The washerwoman: “Grey in, grey out. They call that clean.”'], tala: ['The false Tala: “Stop! You see? It works sometimes.”'], rustem: ['Rustem: “A street’s like a person. You have to know where it hurts.”'], guard: [], eater: ['“Is there more?”', '“Don’t ask what’s in it.”'], chalked: ['“I’m dead. Don’t talk to me.”', '“Chalk in my ear again.”'], zora: ['Zora: “You’ve got sawdust in your hair. And is that soap?”'], osk: ['Osk: “They’ve painted me? Younger or older?”'], temir: ['Temir: “Sleep first. Then we’ll count the days till it snows.”'] }, ['p_37_shell', 'p_37_out']);
  let told = -99; const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on && (M.job || M.tray)) { i.fire = false; i.jump = false; } const empty = on && (!!S.part?.bare || !!M.job); if (empty) { i.fire = false; y.gun = 'hammer'; } step(dt, i); if (!M.on || S.dead) return; if (!empty && S.part && !S.part.bare && y.gun === 'hammer') y.gun = 'rifle'; y.full = M.tray; if (y.x < 1100) { if (y.x < 20) S.solids.move(y, 0.3, 20 - y.x, 0); return; }
    const ph = String(S.phase), calm = !S.busy && !M.job && !M.tray && !S.lead; M.step(dt * S.slow, calm); M.tidy(); const quiet = !S.foes.some((f: Foe) => f.side === 1 && !out(f) && f.st !== 'yield' && hyp(f.x - y.x, f.z - y.z) < 26); M.shops.step(S, dt * S.slow, calm && quiet && /range|first|soup|rustem|tala/.test(ph)); if (S.offers.length && S.offer?.k !== 'part' && S.offer?.k !== 'hit') S.offer = { k: 'part', s: S.offers[0].s };
    if (hold(y) && (S.t - told > 12 || S.t < told)) { told = S.t; S.say('The valley’s steep here. That’s why they picked it: nobody looks in, and nobody gets out.'); } };
  return { M, nav }; }
