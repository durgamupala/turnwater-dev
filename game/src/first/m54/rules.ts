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
import { last } from './four';
import { begin } from './one';
import { build, ground, TR, X } from './plan';
import { High } from './state';
import { gunfire } from './three';
import { middle } from './two';
const ROWS = 96, HOLD = (s: string) => 1.3 + s.length * 0.05;
export const ORDER = ['first', 'plank', 'steam', 'many', 'snow', 'coat', 'ears', 'smoke', 'plates', 'storm', 'gun', 'third', 'roll', 'brakes', 'nine'].map((s) => 'p_54_' + s);
/** everything of mission 54 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const B = build(S.solids), mine = () => String(S.phase).startsWith('p_54_'); S.solids.ground = ground;
  const nav = new Nav(S.solids, { y: ground, steep: () => [0, 0] }, [X - 1.875, X + TR + 1.875, -61.125, 61.125]); walkers(S, nav); { const fl = S.floor.bind(S); S.floor = (f) => (mine() ? 0 : fl(f)); }
  const M = new High(S, nav, B); Object.assign(S.parts, begin(M), middle(M), gunfire(M), last(M, done)); gentle(S, 'p_54_'); calmer(S, 'p_54_');
  /* where his shots went, for lamps, pins and signals */ const step = S.step.bind(S); S.step = (dt, i) => { const e0 = S.eye(); step(dt, i); if (!mine() || S.dead) { M.hits = []; return; } M.hits = S.ev.filter((v) => v.k === 'wallhit' && v.q && v.n !== undefined).map((v) => ({ o: e0, d: v.q! })); if (M.working) S.offers = []; M.step(S, dt * S.slow); M.tidy(S); };
  const say = S.say.bind(S), rest: string[] = []; let restT = 0, restAge = 0; S.say = (s) => { if (!mine() || s.length <= ROWS) { if (restAge > 7 || !s) rest.length = 0; say(s); restT = HOLD(s); return; } const l = rows(s); rest.length = 0; rest.push(...l.slice(1)); restAge = 0; say(l[0]); restT = HOLD(l[0]); };
  const old = S.step.bind(S); S.step = (dt, i) => { old(dt, i); if (!rest.length) return; restT -= dt; restAge += dt; if (restT < 0) { const s = rest.shift()!; say(s); restT = HOLD(s); } };
  /* whoever falls goes on in the same part; the third time the others manage it for him */ const again = S.again.bind(S); S.again = () => { M.flow = false; const k = ORDER.indexOf(String(S.phase)), to = ORDER[k + 1]; if (k < 0 || !to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('You wake up on the cot beside the stove. “We’ve managed that bit,” says Ottla. “You were a great help. You didn’t get in the way.”'); };
  const kill = S.kill.bind(S); S.kill = (f: Foe, ...a) => { if (mine() && f.side === 0) { f.hp = 900; return; } kill(f, ...a); };
  how(S, 'p_54_', HOWS); near(S, 'p_54_', CHAT, ['p_54_many', 'p_54_gun', 'p_54_roll', 'p_54_third'], []); things(S, M); return M; }
export type Rules = ReturnType<typeof rules>;
