import { how } from '../hows';
import { things } from './answers';
import { HOWS } from './hows';
import { calmer } from '../calmer';
import { gentle } from '../gentle';
import { Nav, walkers } from '../m2/nav';
import { rows } from '../m20/rules';
import { knock, latch } from '../around';
import { near } from '../near';
import { Shops } from '../shop';
import { signs } from '../signs';
import type { Sim } from '../sim';
import { CHAT } from './chat';
import { deep } from './deep';
import { down } from './down';
import { folk, STALLS } from './folk';
import { more } from './more';
import { BRICK, last } from './last';
import { build, GATES, ground, hyp, ROOMS, THINGS, X } from './plan';
import { vaultAt } from './look_place';
import { Under, V } from './state';
const ROWS = 96, HOLD = (s: string) => 1.3 + s.length * 0.05;
/** everything of mission 31 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const gates = build(S.solids); S.solids.ground = ground;
  /* the vault comes down towards the walls: in strips, so that no camera and no bullet gets above it */ for (const r of ROOMS) { if (r.house || r.up || r.id === 'e1' || r.id === 'pu2' || THINGS.some((t) => t.k === 'pillar' && t.u > r.u0 && t.u < r.u1 && t.z > r.z0 && t.z < r.z1)) continue; const along = r.u1 - r.u0 > r.z1 - r.z0, lo = along ? r.z0 : r.u0, hi = along ? r.z1 : r.u1, w = hi - lo; let a = 0; for (const b of [0.05, 0.12, 0.22, 0.36]) { for (const e of [0, 1]) { const p = e ? hi - a * w : lo + a * w, q = e ? hi - b * w : lo + b * w, h = along ? vaultAt(r, (r.u0 + r.u1) / 2, q) : vaultAt(r, q, (r.z0 + r.z1) / 2), c = (p + q) / 2, k = Math.abs(q - p) / 2; S.solids.add({ x: X + (along ? (r.u0 + r.u1) / 2 : c), z: along ? c : (r.z0 + r.z1) / 2, turn: 0, hx: along ? (r.u1 - r.u0) / 2 : k, hz: along ? k : (r.z1 - r.z0) / 2, y0: h, y1: r.y + r.h + 3, id: 'vault' }); } a = b; } }
  const wall = S.solids.add({ x: X + BRICK.u, z: 0, turn: 0, hx: 0.16, hz: 1.5, y0: -0.3, y1: 0.1, id: 'bricks31' });
  const nav = new Nav(S.solids, { y: ground, steep: (x, z): [number, number] => { const g = ground(x, z); for (const [a, b] of [[0.5, 0], [-0.5, 0], [0, 0.5], [0, -0.5]]) if (Math.abs(ground(x + a, z + b) - g) > 0.75) return [9, 0]; return [0, 0]; } }, [X - 2, X + 1716, -36, 36]); walkers(S, nav);
  const M = new Under(S, nav, gates), shops = new Shops(STALLS.map((q) => ({ id: q.id, name: q.name, at: V(X + q.u, 0, q.z), on: V(X + q.on[0], 0.9, q.on[1]), goods: q.goods, open: () => M.sold === 1 }))); M.clearAt = (u, z) => !S.solids.touches(X + u, z, ground(X + u, z), 0.34);
  Object.assign(S.parts, down(M), folk(M, shops), deep(M), more(M), last(M, done)); gentle(S, 'p_31_'); calmer(S, 'p_31_', { minds: true }); const mine = () => String(S.phase).startsWith('p_31_'), step = S.step.bind(S); let wy = 0, told = -99, side = 1;
  /* his head stops at the vault: he never jumps into it, and it never pushes him out through a wall */ const head = (y: { x: number; y: number; z: number; vy: number; air: number }) => { const g = ground(y.x, y.z); if (M.ride || y.y < g + 0.02) return; let top = 99; for (const q of S.solids.near(y.x, y.z, 0.34)) if (q.id === 'vault' && q.y0 > g + 1.2) top = Math.min(top, q.y0); const m = Math.max(g, top - 1.82); if (y.y > m) { y.y = m; if (y.vy > 0) y.vy = 0; } };
  S.step = (dt, i) => { step(dt, i); if (!mine() || S.dead) return; const d = dt * S.slow, y = S.you, p = S.phase as string; M.step(S, d); M.tidy(S); shops.step(S, d, p === 'p_31_market'); if (Math.abs(M.wall - wy) > 0.01) { wy = M.wall; wall.y1 = Math.max(0.05, BRICK.h * M.wall); } wall.off = p !== 'p_31_wall';
    /* and nobody stands on top of the new bricks with his head in the vault */ if (!wall.off && !M.ride) { const e = y.x - wall.x; if (Math.abs(e) > 0.47) side = Math.sign(e); else if (wall.y1 > 0.3 && !y.climb) y.x = wall.x + side * 0.48; }
    /* nobody gets out of these tunnels by jumping */ if (!M.ride) { const u = y.x - X, g = ground(y.x, y.z); if (y.y < g - 1.2 || u < 0.3) { y.y = Math.max(y.y, g); if (u < 0.3) y.x = X + 0.5; } } head(y); void told; void hyp; };
  const say = S.say.bind(S), rest: string[] = []; let restT = 0, restAge = 0; S.say = (s) => { if (!mine() || s.length <= ROWS) { if (restAge > 7 || !s) rest.length = 0; say(s); restT = HOLD(s); return; } const l = rows(s); rest.length = 0; rest.push(...l.slice(1)); restAge = 0; say(l[0]); restT = HOLD(l[0]); };
  const old = S.step.bind(S); S.step = (dt, i) => { old(dt, i); if (!rest.length) return; restT -= dt; restAge += dt; if (restT < 0) { const s = rest.shift()!; say(s); restT = HOLD(s); } };
  /* whoever falls goes on in the same part; the third time the others carry him on to the next one */ const L = ['mouth', 'cross', 'coach', 'laundry', 'market', 'raid', 'punt', 'basin', 'cistern', 'pumps', 'stair', 'under', 'wall', 'chute', 'end'].map((s) => 'p_31_' + s), again = S.again.bind(S); S.again = () => { const k = L.indexOf(String(S.phase)), to = L[k + 1]; if (k < 0 || !to || S.fails < 2) return again(); S.downs++; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('Temir carried you this far. “You’re heavier when you’re asleep,” he says.'); };
  signs(S, 'p_31_', {}); { /* a shut gate answers, from either side */ const grid = knock(S, ['You shake it. The chain’s on the other side.', 'It moves the width of a finger, and no more.', 'Somebody’s bent this lock on purpose.', 'Not this way. And not without waking everybody.']), wood = knock(S, ['“Wrong door!” somebody calls from behind it.', 'Nobody answers. But somebody’s breathing.']); latch(S, 'p_31_', () => GATES.filter((g) => g.zone === M.zone && M.gate[g.id].k < 0.5 && !M.working).map((g) => ({ x: X + g.u, y: g.y, z: g.z, r: 1.9, s: g.id === 'dtop' ? 'KNOCK' : 'TRY\nTHE GATE', go: g.id === 'dtop' ? wood : grid }))); } { /* without this the button of a shut gate never shows */ const was = S.step; S.step = (dt, i) => { was(dt, i); if (mine() && !S.offer && !S.busy && !S.dead && S.offers.length) S.offer = { k: 'part', s: S.offers[0].s }; }; } how(S, 'p_31_', HOWS); near(S, 'p_31_', CHAT, ['p_31_market']); things(S, M); return Object.assign(M, { shops }); }
export type Rules = ReturnType<typeof rules>;
