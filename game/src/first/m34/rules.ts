import { how } from '../hows';
import { things } from './answers';
import { HOWS } from './hows';
import { calmer } from '../calmer';
import { gentle } from '../gentle';
import { knock, latch } from '../around';
import { Nav, walkers } from '../m2/nav';
import { rows } from '../m20/rules';
import { near } from '../near';
import type { Sim } from '../sim';
import { CHAT } from './chat';
import { after } from './after';
import { fight } from './fight';
import { more } from './more';
import { talk } from './talk';
import { build, GATES, ground, GU, GZ, hyp, indoors, roofAt, up, X } from './plan';
import { Halfway } from './state';
const ROWS = 96, HOLD = (s: string) => 1.3 + s.length * 0.05;
export const ORDER = ['line', 'search', 'table', 'shots', 'wing', 'who', 'doors', 'inside', 'fire', 'roof', 'hold', 'sign'].map((s) => 'p_34_' + s);
/** everything of mission 34 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const B = build(S.solids); const mine = () => String(S.phase).startsWith('p_34_'); S.solids.ground = ground; const nav = new Nav(S.solids, { y: (x, z) => (up.on && roofAt(x - X, z) > 0 ? 0 : ground(x, z)), steep: () => [0, 0] }, [X - GU - 2, X + GU + 2, -GZ - 2, GZ + 14]); walkers(S, nav); const M = new Halfway(S, nav, B);
  Object.assign(S.parts, talk(M), fight(M), more(M), after(M, done)); gentle(S, 'p_34_'); calmer(S, 'p_34_', { home: (x, y, z) => indoors(x - X, z) && y < 5, task: ['line', 'search', 'table', 'shots', 'wing', 'who', 'doors', 'inside', 'fire'] }); const step = S.step.bind(S), L = ORDER; S.step = (dt, i) => { step(dt, i); if (!mine()) { up.on = false; return; } if (S.dead) return; const d = dt * S.slow, y = S.you; M.step(S, d); M.tidy(S);
    /* the garden's wall is the end of it */ if (Math.abs(y.x - X) > GU - 0.7) y.x = X + Math.sign(y.x - X) * (GU - 0.7); if (Math.abs(y.z) > GZ - 0.7) { if (M.broken && y.z > 0) S.hint = 'Stay inside: out there are two hundred of them'; y.z = Math.sign(y.z) * (GZ - 0.7); } void hyp; };
  const say = S.say.bind(S), rest: string[] = []; let restT = 0, restAge = 0; S.say = (s) => { if (!mine() || s.length <= ROWS) { if (restAge > 7 || !s) rest.length = 0; say(s); restT = HOLD(s); return; } const l = rows(s); rest.length = 0; rest.push(...l.slice(1)); restAge = 0; say(l[0]); restT = HOLD(l[0]); };
  const old = S.step.bind(S); S.step = (dt, i) => { old(dt, i); if (!rest.length) return; restT -= dt; restAge += dt; if (restT < 0) { const s = rest.shift()!; say(s); restT = HOLD(s); } };
  /* whoever falls goes on in the same part; the third time he is carried on to the next one */ const again = S.again.bind(S); S.again = () => { const k = L.indexOf(String(S.phase)), to = L[k + 1]; if (k < 0 || !to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('Temir had you over his shoulder for a while. “You’re no lighter than last time,” he says.'); };
  { const bar = knock(S, ['Something’s leaning against it from the other side.', 'Shut. Somebody turned the key from outside.', 'You push. The door pushes back.']); latch(S, 'p_34_', () => GATES.filter((g) => !g.secret && M.gate[g.id].k < 0.5 && !M.working && !up.on).map((g) => ({ x: X + g.u, y: 0, z: g.z, r: 1.9, s: 'TRY\nTHE DOOR', go: bar }))); }
  /* in this house nobody of ours, nobody of Dala who listens and no boy can be killed */ const kill = S.kill.bind(S); S.kill = (f, ...a) => { if (mine() && (f.side === 0 || f.own === 'thief')) { f.hp = 900; return; } kill(f, ...a); };
  how(S, 'p_34_', HOWS); near(S, 'p_34_', CHAT, ['p_34_table', 'p_34_who'], ['seat']); things(S, M); return M; }
export type Rules = ReturnType<typeof rules>;
