import { how } from '../hows';
import { HOWS } from './hows';
import { calmer } from '../calmer';
import { gentle } from '../gentle';
import { Nav, walkers } from '../m2/nav';
import { rows } from '../m20/rules';
import { near } from '../near';
import type { Foe, Sim } from '../sim';
import { CHAT } from './chat';
import { begin } from './one';
import { more } from './five';
import { away } from './four';
import { build, ground, roomOf, X } from './plan';
import { Garden } from './state';
import { night } from './three';
import { middle } from './two';
const ROWS = 96, HOLD = (s: string) => 1.3 + s.length * 0.05;
export const ORDER = ['gate', 'yard', 'stare', 'cages', 'beside', 'leaves', 'bed', 'list', 'valves', 'frost', 'name', 'herd', 'pond', 'statue', 'hose', 'hunt', 'parrots', 'orders', 'sledge', 'stove', 'wagon'].map((s) => 'p_57_' + s);
/** everything of mission 57 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const B = build(S.solids), mine = () => String(S.phase).startsWith('p_57_'); S.solids.ground = ground;
  const nav = new Nav(S.solids, { y: ground, steep: () => [0, 0] }, [X - 31, X + 31, -62, 156]); walkers(S, nav);
  const M = new Garden(S, nav, B); Object.assign(S.parts, begin(M), middle(M), night(M), more(M), away(M, done)); gentle(S, 'p_57_'); calmer(S, 'p_57_', { home: (x, y, z) => roomOf(x - X, y, z) > 0, task: ['hose', 'hunt'] });
  const step = S.step.bind(S); S.step = (dt, i) => { step(dt, i); if (!mine() || S.dead) return; if (M.working) S.offers = []; M.step(S, dt * S.slow); M.tidy(S); };
  const say = S.say.bind(S), rest: string[] = []; let restT = 0, restAge = 0; S.say = (s) => { if (!mine() || s.length <= ROWS) { if (restAge > 7 || !s) rest.length = 0; say(s); restT = HOLD(s); return; } const l = rows(s); rest.length = 0; rest.push(...l.slice(1)); restAge = 0; say(l[0]); restT = HOLD(l[0]); };
  const old = S.step.bind(S); S.step = (dt, i) => { old(dt, i); if (!rest.length) return; restT -= dt; restAge += dt; if (restT < 0) { const s = rest.shift()!; say(s); restT = HOLD(s); } };
  /* whoever falls goes on in the same part; the third time he wakes up beyond it */ const again = S.again.bind(S); S.again = () => { M.flow = false; const k = ORDER.indexOf(String(S.phase)), to = ORDER[k + 1]; if (k < 0 || !to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('You wake up, and something rough and warm is washing your face. It’s a tongue as wide as a shovel. The worst is over, and you slept through it.'); };
  const kill = S.kill.bind(S); S.kill = (f: Foe, ...a) => { if (mine() && f.side === 0) { f.hp = 900; return; } kill(f, ...a); };
  how(S, 'p_57_', HOWS); near(S, 'p_57_', CHAT, ['p_57_stare', 'p_57_name', 'p_57_list', 'p_57_bed'], []); return M; }
export type Rules = ReturnType<typeof rules>;
