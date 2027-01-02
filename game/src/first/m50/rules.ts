import { how } from '../hows';
import { things } from './answers';
import { HOWS } from './hows';
import { calmer } from '../calmer';
import { gentle } from '../gentle';
import { Nav, walkers } from '../m2/nav';
import { rows } from '../m20/rules';
import { near } from '../near';
import type { Foe, Sim } from '../sim';
import { CHAT } from './chat';
import { quiet } from './five';
import { north } from './four';
import { morning } from './one';
import { build, END, FOOT, GORGE, ground, HILL, inHill, land, planks, raw, SHED, SOUTH, wide, X } from './plan';
import { Rails } from './state';
import { hill } from './three';
import { evening } from './two';
const ROWS = 96, HOLD = (s: string) => 1.3 + s.length * 0.05;
export const ORDER = ['first', 'pegs', 'lay', 'soup', 'car', 'drive', 'bridge', 'white', 'dig', 'hall', 'ways', 'sarka', 'wire', 'last', 'meet'].map((s) => 'p_50_' + s);
/** everything of mission 50 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const B = build(S.solids), mine = () => String(S.phase).startsWith('p_50_'); S.solids.ground = ground;
  const slope = (x: number, z: number): [number, number] => { const u = x - X; if (planks(u, z) || z > GORGE.z0 - 3 && z < GORGE.z1 + 3 && Math.abs(u - FOOT.u) < FOOT.half - 0.1) return [0, 0]; if (z > GORGE.z0 - 0.6 && z < GORGE.z1 + 0.6) return [3, 0]; return [raw(u + 0.5, z) - raw(u - 0.5, z), raw(u, z + 0.5) - raw(u, z - 0.5)]; };
  const nav = new Nav(S.solids, { y: ground, steep: slope }, [X - 36, X + 36, SOUTH, END]); walkers(S, nav); { const fl = S.floor.bind(S); S.floor = (f) => (mine() ? S.solids.floor(f.x, f.z, f.y + 0.1) : fl(f)); }
  const M = new Rails(S, nav, B); Object.assign(S.parts, morning(M), evening(M), hill(M), north(M, done), quiet(M)); gentle(S, 'p_50_'); calmer(S, 'p_50_');
  const step = S.step.bind(S), L = ORDER; S.step = (dt, i) => { step(dt, i); if (!mine() || S.dead) return; M.step(S, dt * S.slow); M.tidy(S); };
  const say = S.say.bind(S), rest: string[] = []; let restT = 0, restAge = 0; S.say = (s) => { if (!mine() || s.length <= ROWS) { if (restAge > 7 || !s) rest.length = 0; say(s); restT = HOLD(s); return; } const l = rows(s); rest.length = 0; rest.push(...l.slice(1)); restAge = 0; say(l[0]); restT = HOLD(l[0]); };
  const old = S.step.bind(S); S.step = (dt, i) => { old(dt, i); if (!rest.length) return; restT -= dt; restAge += dt; if (restT < 0) { const s = rest.shift()!; say(s); restT = HOLD(s); } };
  /* whoever falls goes on in the same part; the third time the others carry him on to the next one */ const again = S.again.bind(S); S.again = () => { M.flow = false; const k = L.indexOf(String(S.phase)), to = L[k + 1]; if (k < 0 || !to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('You wake up among blankets on the wagon. “We’ve managed that bit,” says Ottla. “Both towns,” says Bertok. “You snored.”'); };
  /* nobody of ours can be killed here */ const kill = S.kill.bind(S); S.kill = (f: Foe, ...a) => { if (mine() && f.side === 0) { f.hp = 900; return; } kill(f, ...a); };
  how(S, 'p_50_', HOWS); near(S, 'p_50_', CHAT, ['p_50_car', 'p_50_drive', 'p_50_ways'], []); things(S, M); void HILL; void inHill; void land; void SHED; void wide; return M; }
export type Rules = ReturnType<typeof rules>;
