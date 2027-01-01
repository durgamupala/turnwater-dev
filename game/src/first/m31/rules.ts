import { Nav, walkers } from '../m2/nav';
import { rows } from '../m20/rules';
import { near } from '../near';
import { Shops } from '../shop';
import { signs } from '../signs';
import type { Sim } from '../sim';
import { CHAT } from './chat';
import { deep } from './deep';
import { down } from './down';
import { folk, STALLS } from './folk';
import { BRICK, last } from './last';
import { build, ground, hyp, X } from './plan';
import { Under, V } from './state';
const ROWS = 96, HOLD = (s: string) => 1.3 + s.length * 0.05;
/** everything of mission 31 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const gates = build(S.solids); S.solids.ground = ground;
  const wall = S.solids.add({ x: X + BRICK.u, z: 0, turn: 0, hx: 0.16, hz: 1.5, y0: -0.3, y1: 0.1, id: 'bricks31' });
  const nav = new Nav(S.solids, { y: ground, steep: (x, z): [number, number] => { const g = ground(x, z); for (const [a, b] of [[0.5, 0], [-0.5, 0], [0, 0.5], [0, -0.5]]) if (Math.abs(ground(x + a, z + b) - g) > 0.75) return [9, 0]; return [0, 0]; } }, [X - 2, X + 772, -36, 36]); walkers(S, nav);
  const M = new Under(S, nav, gates), shops = new Shops(STALLS.map((q) => ({ id: q.id, name: q.name, at: V(X + q.u, 0, q.z), on: V(X + q.on[0], 0.9, q.on[1]), goods: q.goods, open: () => M.sold === 1 }))); M.clearAt = (u, z) => !S.solids.touches(X + u, z, ground(X + u, z), 0.34);
  Object.assign(S.parts, down(M), folk(M, shops), deep(M), last(M, done)); const mine = () => String(S.phase).startsWith('p_31_'), step = S.step.bind(S); let wy = 0, told = -99;
  S.step = (dt, i) => { step(dt, i); if (!mine() || S.dead) return; const d = dt * S.slow, y = S.you, p = S.phase as string; M.step(S, d); M.tidy(S); shops.step(S, d, p === 'p_31_market'); if (Math.abs(M.wall - wy) > 0.01) { wy = M.wall; wall.y1 = Math.max(0.05, BRICK.h * M.wall); } wall.off = p !== 'p_31_wall';
    /* nobody gets out of these tunnels by jumping */ if (!M.ride) { const u = y.x - X, g = ground(y.x, y.z); if (y.y < g - 1.2 || u < 0.3) { y.y = Math.max(y.y, g); if (u < 0.3) y.x = X + 0.5; } } void told; void hyp; };
  const say = S.say.bind(S), rest: string[] = []; let restT = 0, restAge = 0; S.say = (s) => { if (!mine() || s.length <= ROWS) { if (restAge > 7 || !s) rest.length = 0; say(s); restT = HOLD(s); return; } const l = rows(s); rest.length = 0; rest.push(...l.slice(1)); restAge = 0; say(l[0]); restT = HOLD(l[0]); };
  const old = S.step.bind(S); S.step = (dt, i) => { old(dt, i); if (!rest.length) return; restT -= dt; restAge += dt; if (restT < 0) { const s = rest.shift()!; say(s); restT = HOLD(s); } };
  /* whoever falls goes on in the same part; the third time the others carry him on to the next one */ const L = ['mouth', 'cross', 'coach', 'market', 'raid', 'basin', 'cistern', 'stair', 'under', 'wall', 'chute', 'end'].map((s) => 'p_31_' + s), again = S.again.bind(S); S.again = () => { const k = L.indexOf(String(S.phase)), to = L[k + 1]; if (k < 0 || !to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('Temir carried you this far. “You’re heavier when you’re asleep,” he says.'); };
  signs(S, 'p_31_', {}); near(S, 'p_31_', CHAT, ['p_31_market']); return Object.assign(M, { shops }); }
export type Rules = ReturnType<typeof rules>;
