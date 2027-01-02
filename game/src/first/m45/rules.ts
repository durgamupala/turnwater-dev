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
import { morning } from './morning';
import { outside } from './out';
import { build, END, GAP, GATES, ground, house, inTower, land, RING, ringAt, road, roadY, roomOf, TW, X } from './plan';
import { siege } from './siege';
import { begin } from './start';
import { Convent } from './state';
const ROWS = 96, HOLD = (s: string) => 1.3 + s.length * 0.05;
export const ORDER = ['path', 'supper', 'wall', 'man', 'well', 'roofs', 'kitchen', 'parley', 'sheet', 'gun', 'names', 'page'].map((s) => 'p_45_' + s);
/** everything of mission 45 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const B = build(S.solids), mine = () => String(S.phase).startsWith('p_45_'); S.solids.ground = ground; let M: Convent;
  const slope = (x: number, z: number): [number, number] => { const u = x - X; return house(u, z, 0.4) ? [0, 0] : [land(u + 0.5, z) - land(u - 0.5, z), land(u, z + 0.5) - land(u, z - 0.5)]; };
  /** on the bridge the ground is its planks */ const BU = road((GAP.z0 + GAP.z1) / 2), BY = roadY(GAP.z0), deck = (x: number, z: number) => z > GAP.z0 - 1.4 && z < GAP.z1 + 1.4 && Math.abs(x - X - BU) < GAP.half;
  const nav0 = new Nav(S.solids, { y: (x, z) => (deck(x, z) ? BY + 0.05 : ground(x, z)), steep: (x, z) => (deck(x, z) ? (M?.planks === false && z < 96 && z > 83 ? [2, 0] : [0, 0]) : slope(x, z)) }, [X - 19, X + 19, -27, END]), nav1 = new Nav(S.solids, { y: () => RING, steep: (x, z) => (ringAt(x - X, z) ? [0, 0] : [2, 0]) }, [X - 18, X + 18, -14, 16]);
  /** two storeys: whoever's on the roofs walks by the upper plan */ const both = { box: nav0.box, next: (who: Foe, x: number, z: number, t: number): [number, number] => (who.y > RING - 1 && house(who.x - X, who.z) ? nav1 : nav0).next(who, x, z, t) } as unknown as Nav;
  const level = (f: Foe, y0: number) => { if (f.y < y0 - 0.4 && f.st !== 'fly' && f.st !== 'dead' && !f.late) f.y = S.solids.floor(f.x, f.z, y0 + 0.1); }; walkers(S, both); { const go = S.go.bind(S); S.go = (f, x, z, dt, slide) => { const y0 = f.y, r = go(f, x, z, dt, slide); if (mine()) level(f, y0); return r; }; const q = S as unknown as { man(f: Foe, dt: number): void }, man = q.man.bind(S); q.man = (f, dt) => { const y0 = f.y; man(f, dt); if (mine()) level(f, y0); }; const fl = S.floor.bind(S); S.floor = (f) => (mine() ? S.solids.floor(f.x, f.z, f.y + 0.1) : fl(f)); }
  M = new Convent(S, nav0, nav1, B); Object.assign(S.parts, begin(M), siege(M), outside(M), morning(M, done)); gentle(S, 'p_45_'); calmer(S, 'p_45_', { home: (x, y, z) => roomOf(x - X, y + 0.5, z) > 0, task: ['kitchen'] }); const step = S.step.bind(S), L = ORDER; let good = { x: X, y: 0, z: 8 };
  S.step = (dt, i) => { step(dt, i); if (!mine() || S.dead) return; M.step(S, dt * S.slow); M.tidy(S); const y = S.you, u = y.x - X;
    if (Math.hypot(y.x - good.x, y.z - good.z) > 12) good = { x: y.x, y: y.y, z: y.z }; /* over the edge of the mountain: back where he last stood firmly */ const g = ground(y.x, y.z); if (!y.air && y.y > g - 0.3 && (house(u, y.z) || Math.hypot(...slope(y.x, y.z)) < 0.7 || (y.z > 83 && y.z < 96 && y.y > -20))) good = { x: y.x, y: y.y, z: y.z }; if (y.y < good.y - 7 && !house(u, y.z)) { Object.assign(y, { ...good, vy: 0, air: 0, peak: good.y }); const d = Math.hypot(u - road(y.z), 0) || 1; if (!house(good.x - X, good.z)) S.solids.move(y, 0.3, -(good.x - X - road(good.z)) / d * 0.8, 0); S.ev.push({ k: 'fade', n: 0 }, { k: 'thud', p: { ...good } }); S.hurt(18, { ...good }); S.say('You hang by your fingers over four hundred metres of evening. Then you’re up again, and your knees take a while longer.'); } void inTower; void TW; };
  const say = S.say.bind(S), rest: string[] = []; let restT = 0, restAge = 0; S.say = (s) => { if (!mine() || s.length <= ROWS) { if (restAge > 7 || !s) rest.length = 0; say(s); restT = HOLD(s); return; } const l = rows(s); rest.length = 0; rest.push(...l.slice(1)); restAge = 0; say(l[0]); restT = HOLD(l[0]); };
  const old = S.step.bind(S); S.step = (dt, i) => { old(dt, i); if (!rest.length) return; restT -= dt; restAge += dt; if (restT < 0) { const s = rest.shift()!; say(s); restT = HOLD(s); } };
  /* whoever falls goes on in the same part; the third time he is carried on to the next one */ const again = S.again.bind(S); S.again = () => { M.flow = false; const k = L.indexOf(String(S.phase)), to = L[k + 1]; if (k < 0 || !to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('When you can see again, you smell soup. The nuns have held out without you. “We didn’t want to wake you,” says Osip.'); };
  { const bar = knock(S, ['Shut. Behind it somebody says: “We’re closed!”', 'You push. The gate’s older than you, and stronger.', 'Bolted. And on the other side somebody’s breathing.']); latch(S, 'p_45_', () => GATES.filter((g) => M.gate[g.id].k < 0.5 && !M.working).map((g) => ({ x: X + g.u, y: g.y, z: g.z, r: 1.9, s: S.you.z > g.z && S.phase !== 'p_45_path' ? 'LET\nME IN!' : 'TRY\nTHE GATE', go: () => { if (S.you.z > g.z && S.phase !== 'p_45_path') M.letIn(S); else if (S.you.z < g.z && S.phase !== 'p_45_path') S.say('The beam’s across it, and out there are sixty men. Leave it shut.'); else bar(); } }))); }
  /* nobody of ours can be killed here */ const kill = S.kill.bind(S); S.kill = (f, ...a) => { if (mine() && f.side === 0) { f.hp = 900; return; } kill(f, ...a); };
  how(S, 'p_45_', HOWS); near(S, 'p_45_', CHAT, ['p_45_well'], []); things(S, M); return M; }
export type Rules = ReturnType<typeof rules>;
