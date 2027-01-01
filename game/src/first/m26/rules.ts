import { signs } from '../signs';
import { near } from '../near';
import { Nav, walkers } from '../m2/nav';
import { rows } from '../m20/rules';
import type { Sim } from '../sim';
import { CHAT } from './chat';
import { flee } from './flee';
import { land } from './land';
import { earth, ground, Place, X } from './place';
import { Isle } from './state';
import { water } from './water';
const ROWS = 96, HOLD = (s: string) => 1.3 + s.length * 0.05;
/** everything of mission 26 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const place = new Place(S.solids), cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = earth(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  let M!: Isle; const steep = (x: number, z: number): [number, number] => { const g = ground(x, z); if (M && M.water - g > 0.55) return [9, 0]; for (const [a, b] of [[0.7, 0], [-0.7, 0], [0, 0.7], [0, -0.7]]) if (Math.abs(ground(x + a, z + b) - g) > 0.8) return [9, 0]; return [0, 0]; }; const nav = new Nav(S.solids, { y: ground, steep }, [X - 96, X + 200, -146, 64]); walkers(S, nav);
  M = new Isle(place, nav); Object.assign(S.parts, land(M), flee(M), water(M, done)); const step = S.step.bind(S), mine = () => String(S.phase).startsWith('p_26_');
  S.step = (dt, i) => { if (!mine()) return step(dt, i); /* at the helm the stick steers the boat, not his feet */ if (M.helm.on) { M.helm.x = i.mx; M.helm.y = i.my; i = { ...i, mx: 0, my: 0, jump: false }; } step(dt, i); if (!mine() || S.dead) return; M.step(S, dt * S.slow); M.tidy(S); M.later(S); for (const b of M.balls) { b.t += dt * S.slow; if (b.t >= b.T) S.blast(b.to, 5, true); } M.balls = M.balls.filter((b) => b.t < b.T); if (M.quiet) for (const e of S.ev) if (e.k === 'myshot') { e.k = 'sound'; e.s = 'tick'; e.n = 0.8; } };
  /* on an upright phone a line has three rows at most: what's longer comes in two or three, one after the other */ const say = S.say.bind(S), rest: string[] = []; let restT = 0, restAge = 0; S.say = (s) => { if (!mine() || s.length <= ROWS) { if (restAge > 7 || !s) rest.length = 0; say(s); restT = HOLD(s); return; } const l = rows(s); rest.length = 0; rest.push(...l.slice(1)); restAge = 0; say(l[0]); restT = HOLD(l[0]); };
  const old = S.step.bind(S); S.step = (dt, i) => { old(dt, i); if (!rest.length) return; restT -= dt; restAge += dt; if (restT < 0) { const s = rest.shift()!; say(s); restT = HOLD(s); } };
  /* whoever falls goes on in the same part; the third time the others carry him on to the next one */ const NEXT: Record<string, string> = { p_26_ferry: 'p_26_land', p_26_land: 'p_26_tree', p_26_tree: 'p_26_gloves', p_26_gloves: 'p_26_raft', p_26_raft: 'p_26_board', p_26_board: 'p_26_boat', p_26_boat: 'p_26_last', p_26_last: 'p_26_end' }, again = S.again.bind(S);
  S.again = () => { const to = NEXT[String(S.phase)]; if (!to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('The others didn’t wait for you to get up. They carried you, and they complained the whole way.'); };
  signs(S, 'p_26_', { 'Fell the poplar': 'The big poplar', 'Hold the end of the bridge': 'End of the bridge', 'Over the trunk': 'Other bank', 'Cut the trunk through': 'The trunk', 'Into the willows': 'The willows', 'The small gun in the grass': 'Small gun', 'To the raft by the water': 'The raft', 'To the island': 'The island', 'Back to the house!': 'The house', 'On to the big poplar': 'The big poplar', 'On to the grey boat': 'Grey boat', 'To the chapel, the last ones are there': 'The chapel', 'Ring for the boat': 'The bell', 'Clear the quay!': 'The quay', 'Hold the quay, they’re getting on': 'The quay', 'Now you as well: on to the boat!': 'Your boat', 'Keep the quay clear': 'The quay' }); near(S, 'p_26_', CHAT, ['p_26_gloves', 'p_26_board'], ['henk']); return M; }
