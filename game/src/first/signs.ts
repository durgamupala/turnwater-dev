import { rows } from './m20/rules';
import type { Sim } from './sim';
/* Two small things for any mission. signs(): the name over the sign of the place to go to, told by what the goal says (Raju, 1 Jan: a place to bring something to is visible, close and named). lines(): a long line comes in two or three pieces, one after the other, so that it never covers the picture. */
export function signs(S: Sim, prefix: string, names: Record<string, string>) { S.hooks.push(() => { if (!S.goal.at || S.goal.name || !String(S.phase).startsWith(prefix)) return; const n = names[S.goal.s]; if (n) S.goal.name = n; }); }
export function lines(S: Sim, prefix: string, most = 96) { const say = S.say.bind(S), hold = (s: string) => 1.3 + s.length * 0.05; let rest: string[] = [], t = 0, age = 0;
  S.say = (s) => { const l = s && s.length > most && String(S.phase).startsWith(prefix) ? rows(s) : [s]; rest = l.slice(1); age = 0; say(l[0]); t = hold(l[0]); };
  S.hooks.push((_S, dt) => { if (!rest.length) return; t -= dt; age += dt; if (S.dead) { rest = []; return; } if (t < 0) { const s = rest.shift()!; say(s); t = hold(s); } }); }
