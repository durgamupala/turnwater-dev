import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import { near } from '../near';
import type { Sim } from '../sim';
import { spare } from '../spare';
import { land } from '../world';
import { four } from './four';
import { one } from './one';
import { BOX, build, ground, X } from './plan';
import { Works } from './state';
import { three } from './three';
import { two } from './two';
export const under = (x: number, z: number) => (x > 1100 ? ground(x, z) : x < -9.5 ? land(x, z) : 0);
/** everything of mission 58 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { spare(S, 'p_58_', { inside: /mill|tap|hammer|crane|stairs|office|tram|beam/ }); build(S.solids);
  const nav = new Nav(S.solids, { y: ground, steep: () => [0, 0] }, [X + BOX.u0 - 4, X + BOX.u1 + 4, BOX.z0 - 4, BOX.z1 + 4]); walkers(S, nav); const M = new Works(S, nav); Object.assign(S.parts, one(M), two(M), three(M, k), four(M));
  near(S, 'p_58_', { striker: ['“Eleven years at the rollers. I’ve never heard it so quiet.”', '“My feet are cold. That’s new. They’ve been too hot since I was fifteen.”', '“Nobody’s ever seen him. The boss. Have you?”', '“We’re not shouting. He’d have to answer if we were shouting.”', '“My cousin’s in the guard. The left one. He’s waved.”', '“Nine letters. I wrote number six. It had a poem in it.”'], asks: ['“Have you come to buy rails? Get in line behind the whole world.”', '“If you’ve got bread on you: Hanne’s mother’s over by the stove.”'], hanne: ['Hanne: “From up in the crane everybody’s the same size. That’s why I like it up there.”'], tobit: ['Tobit: “She’s forty years old, my furnace. I’ve never once let her go cold.”'], soup: ['Hanne’s mother: “Turnip. Yesterday it was turnip as well, but tomorrow it’ll be turnip.”'], store: ['The man at the stall: “All of it honest. Some of it’s even new.”'], rope: ['“When you shout, we pull. Simple as that. Just don’t shout by mistake.”'], roller: ['“They said: roll. So we’re rolling.”', '“Keep your arm away from it. An arm’s length, that’s where the name comes from.”', '“That one there’s going to be a bridge. You can tell by looking.”'], smelter: ['“Don’t look into it for too long. You’ll see it in bed.”'], shift: ['“WHAT? SAY IT AGAIN!”', '“I’ve counted eleven thousand blows. Then I started on the bricks.”', '“I’m going to sleep for a week, beside a clock that doesn’t tick.”'], lenz: ['Captain Lenz: “I’ve got two sisters in there. In the third row.”'], row: ['“I only joined because of the boots.”', '“Is it true there’s nobody up there?”', '“My mother’s looking at me. Please, don’t turn round.”'] }, ['p_58_front']);
  /* who doesn't know yet where he is isn't shot down: a part begins gently and is in earnest after a quarter of a minute */ let since = 99; const start = S.start.bind(S), hurt = S.hurt.bind(S); S.start = (p) => { start(p); since = 0; }; S.hurt = (n, from) => hurt(M.on ? n * Math.min(1, 0.3 + since * since / 320) : n, from);
  let told = -99; const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on && (M.job || S.busy || M.cable)) { i.jump = false; i.fire = false; i.mx = i.my = 0; } const empty = on && (!!S.part?.bare || !!M.job || !!M.cable); if (empty) { i.fire = false; y.gun = 'hammer'; } else if (on && y.gun === 'hammer' && M.armed) y.gun = 'rifle'; since += dt; step(dt, i); if (!M.on || S.dead) return; M.step(dt * S.slow); M.doorHere(); if (S.offers.length && S.offer?.k !== 'part' && S.offer?.k !== 'hit') S.offer = { k: 'part', s: S.offers[0].s };
    /* as far as it goes, and why */ const tell = (s: string) => { if (S.t - told > 12 || S.t < told) { told = S.t; S.say(s); } }, u = y.x - X; if (u < -93) { S.solids.move(y, 0.3, -93 - u, 0); tell('That’s the way back to the railway, and there are no rails for it yet. You turn round.'); } };
  return { M, nav }; }
