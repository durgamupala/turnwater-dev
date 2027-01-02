import { how } from '../hows';
import { things } from './answers';
import { HOWS } from './hows';
import { calmer } from '../calmer';
import { gentle } from '../gentle';
import { knock, latch } from '../around';
import { Nav, walkers } from '../m2/nav';
import { rows } from '../m20/rules';
import { near } from '../near';
import type { Foe, Sim } from '../sim';
import { CHAT } from './chat';
import { ending } from './end';
import { floors } from './floors';
import { two } from './more';
import { begin } from './start';
import { build, floorAt, GATES, GN, ground, GS, GU, H, hyp, inside, LOW, well, WU, WZ, X } from './plan';
import { Archive } from './state';
const ROWS = 96, HOLD = (s: string) => 1.3 + s.length * 0.05;
export const ORDER = ['door', 'up', 'births', 'news', 'maps', 'over', 'letters', 'drawings', 'eighth', 'hall', 'out'].map((s) => 'p_40_' + s);
/** everything of mission 40 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const B = build(S.solids), mine = () => String(S.phase).startsWith('p_40_'); S.solids.ground = ground; let M: Archive;
  const nav = new Nav(S.solids, { y: (x, z) => { const u = x - X; return inside(u, z) ? (M?.k ?? 0) * H : Math.abs(z) < 10.5 && Math.abs(u) < 7.9 ? LOW + 0.3 : LOW; }, steep: (x, z) => (inside(x - X, z) && !floorAt(M?.k ?? 0, x - X, z) && Math.abs(z) < 9 && Math.abs(x - X) < 13 ? [2, 0] : [0, 0]) }, [X - GU - 1, X + GU + 1, -GN - 1, GS + 1]);
  /* feet: every floor above the lowest is a solid thing, so whoever walks keeps the height he had */ const level = (f: Foe, y0: number) => { if (f.y < y0 - 0.4 && f.st !== 'fly' && !f.late) f.y = S.solids.floor(f.x, f.z, y0 + 0.1); }; walkers(S, nav); { const go = S.go.bind(S); S.go = (f, x, z, dt, slide) => { const y0 = f.y, r = go(f, x, z, dt, slide); if (mine()) level(f, y0); return r; }; const q = S as unknown as { man(f: Foe, dt: number): void }, man = q.man.bind(S); q.man = (f, dt) => { const y0 = f.y; man(f, dt); if (mine()) level(f, y0); }; const fl = S.floor.bind(S); S.floor = (f) => (mine() ? S.solids.floor(f.x, f.z, f.y + 0.1) : fl(f)); }
  M = new Archive(S, nav, B); Object.assign(S.parts, begin(M), floors(M), two(M), ending(M, done)); gentle(S, 'p_40_'); calmer(S, 'p_40_', { minds: true }); const step = S.step.bind(S), L = ORDER;
  S.step = (dt, i) => { step(dt, i); if (!mine() || S.dead) return; const d = dt * S.slow, y = S.you; M.step(S, d); M.tidy(S);
    /* the square ends at its houses */ if (Math.abs(y.x - X) > GU - 0.4) y.x = X + Math.sign(y.x - X) * (GU - 0.4); if (y.z > GS - 0.4) y.z = GS - 0.4; if (y.z < -GN + 0.4) y.z = -GN + 0.4; void hyp;
    /* over the rail: the net, or the floor of the hall */ if (well(y.x - X, y.z, 0.2) && y.y < M.y - 2.2 && M.k > 0 && y.vy < -4) { const east = (y.x - X) * M.net > 0; if (y.y < 2.2) { if (east) { const k = M.k, s = y.x > X ? 1 : -1; Object.assign(y, { x: X + s * (WU + 0.8), z: Math.sign(y.z || 1) * (WZ + 0.7), y: k * H, vy: 0, air: 0, peak: k * H }); S.hurt(25, { ...y }); S.ev.push({ k: 'fade', n: 0 }, { k: 'thud', p: { x: X, y: 1, z: 0 } }); S.say('The net holds. “That’s for BOOKS!” shouts Sami. You climb all the stairs again, out of breath.'); } else S.hurt(400, { x: X, y: 0, z: 0 }); } } };
  const say = S.say.bind(S), rest: string[] = []; let restT = 0, restAge = 0; S.say = (s) => { if (!mine() || s.length <= ROWS) { if (restAge > 7 || !s) rest.length = 0; say(s); restT = HOLD(s); return; } const l = rows(s); rest.length = 0; rest.push(...l.slice(1)); restAge = 0; say(l[0]); restT = HOLD(l[0]); };
  const old = S.step.bind(S); S.step = (dt, i) => { old(dt, i); if (!rest.length) return; restT -= dt; restAge += dt; if (restT < 0) { const s = rest.shift()!; say(s); restT = HOLD(s); } };
  /* whoever falls goes on in the same part; the third time he is carried on to the next one */ const again = S.again.bind(S); S.again = () => { M.flow = false; const k = L.indexOf(String(S.phase)), to = L[k + 1]; if (k < 0 || !to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say(to === 'p_40_out' ? 'When you can see again, it’s raining indoors. Somebody else has found the wheel, and the people have saved what they could.' : 'When you can see again, somebody has carried you a floor further down. Your ears are still ringing.'); };
  { const bar = knock(S, ['Shut. Through the keyhole it smells of old paper.', 'You push. The library doesn’t move.', 'Locked from the other side.']); latch(S, 'p_40_', () => GATES.filter((g) => M.gate[g.id].k < 0.5 && !M.working).map((g) => ({ x: X + g.u, y: Math.abs(S.you.z) < 9 ? 0 : LOW, z: g.z, r: 1.9, s: 'TRY\nTHE DOOR', go: () => { /* from inside a bolt is enough */ if (Math.abs(S.you.z) < 9) { M.open(g.id); S.ev.push({ k: 'sound', s: 'metal', n: 0.5 }); } else bar(); } }))); }
  /* nobody of ours, and nobody of the town, can be killed here */ const kill = S.kill.bind(S); S.kill = (f, ...a) => { if (mine() && f.side === 0) { f.hp = 900; return; } kill(f, ...a); };
  how(S, 'p_40_', HOWS); near(S, 'p_40_', CHAT, [], ['seat']); things(S, M); return M; }
export type Rules = ReturnType<typeof rules>;
