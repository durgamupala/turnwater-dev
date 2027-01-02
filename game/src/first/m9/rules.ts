import { how } from '../hows';
import { things } from './answers';
import { HOWS } from './hows';
import { calmer } from '../calmer';
import { gentle } from '../gentle';
import { signs, lines } from '../signs';
import { near } from '../near';
import { CHAT } from './chat';
import { SH, shaft, shaftSolids } from './shaft';
import { Nav, walkers } from '../m2/nav';
import type { Sim } from '../sim';
import { balloon } from './balloon';
import { belly } from './belly';
import { duel } from './duel';
import { field } from './field';
import { BELLY, clamp, earth, GUN, ground, land, Place, TOP, WIRE, X } from './place';
import { ruins } from './ruins';
import { squads } from './squads';
import { Hill } from './state';
import { muzzle, top } from './top';
import { truce } from './truce';
import { wings } from './wings';
/** everything of mission 9 that needs no picture */
export function rules(S: Sim, done: (t: string, w: string) => void) { const place = new Place(S.solids), cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = earth(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  /* the shells in their chains can be bumped into */ for (const h of place.hang) S.solids.add({ x: h.x, z: h.z, turn: 0, hx: 0.2, hz: 0.2, round: 0.2, y0: h.y, y1: h.y + 1.35, thin: true, id: 'shell9_gate' /* nobody climbs up a shell */ });
  const box: [number, number, number, number] = [X - 8, X + 400, -44, 44], steep = (x: number, z: number): [number, number] => { /* nobody walks over the edge of a trench by himself, nor up the cliff */ const g = ground(x, z); for (const [a, b] of [[0.62, 0], [-0.62, 0], [0, 0.62], [0, -0.62]]) if (Math.abs(ground(x + a, z + b) - g) > 0.75) return [9, 0]; return [0, 0]; };
  const nav = new Nav(S.solids, { y: ground, steep }, box), under = new Nav(S.solids, { y: () => 0, steep: () => [0, 0] }, [BELLY.x - 1, BELLY.x + 86, -11, 11]); walkers(S, nav); walkers(S, under);
  const M = new Hill(place, nav); M.under = under; for (const z of [0, ...Array.from({ length: 10 }, (_, k) => 3 + 4 * k), ...Array.from({ length: 10 }, (_, k) => -3 - 4 * k)]) { const g = land(WIRE, z), w = z ? 2 : 1; M.wire.push({ z, open: 0, s: S.solids.add({ x: WIRE, z, turn: 0, hx: 0.5, hz: w, y0: g - 0.3, y1: g + 1.25, thin: true, id: 'gate9' }) }); }
  Object.assign(S.parts, ruins(M), field(M), balloon(M), squads(M), truce(M), belly(M), wings(M), duel(M, muzzle), top(M, done), shaft(M)); gentle(S, 'p_9_'); calmer(S, 'p_9_', { minds: true }); shaftSolids(place); let told = -99; const step = S.step.bind(S);
  S.step = (dt, i) => { step(dt, i); const p = String(S.phase); if (!p.startsWith('p_9_') || S.dead) return; M.step(S, dt, i); M.tidy(S); const y = S.you; /* how far one can go in each piece */ const [x0, x1, w] = p === 'p_9_ruins' ? [X - 8.5, X + 69.6, 20.6] : p === 'p_9_grass' ? [X + 74, X + 170, 42] : p === 'p_9_trench' || p === 'p_9_phone' ? [X + 140, X + 176, 41] : p === 'p_9_winch' ? [X + 159.6, X + 194, 41] : p === 'p_9_sky' ? [X + 150, X + 214, 60] : p === 'p_9_squads' || p === 'p_9_down' || p === 'p_9_door' || p === 'p_9_truce' ? [X + 146, X + 217.4, 42] : p === 'p_9_belly' ? [BELLY.x + 0.3, BELLY.x + 83.6, 9.7] : p === 'p_9_shaft' ? [SH.x - 2.05, SH.x + 2.05, 2.05] : p === 'p_9_column' ? [X + 247, X + 258, 41] : p === 'p_9_blow' ? [X + 246, X + 398, y.x > X + 312 ? 13 : 30] : [X + 243.5, X + 309, 29.5]; const x = clamp(y.x, x0, x1), z = clamp(y.z, -w, w); if ((x !== y.x || z !== y.z) && !y.climb) { y.x = x; y.z = z; if (S.t - told > 9 || S.t < told) { told = S.t; S.say(p === 'p_9_ruins' ? 'Walls and thorn. The hill’s the other way.' : p === 'p_9_grass' ? 'Rocks, and nobody on your side of them. Stay with the others.' : 'That way it only goes down.'); } } };
  /* whoever falls goes on in the same part; the third time the others carry him on to the next one */ const NEXT: Record<string, string> = { p_9_ruins: 'p_9_grass', p_9_grass: 'p_9_trench', p_9_trench: 'p_9_phone', p_9_winch: 'p_9_sky', p_9_sky: 'p_9_squads', p_9_squads: 'p_9_down', p_9_down: 'p_9_door', p_9_belly: 'p_9_noon', p_9_shaft: 'p_9_noon', p_9_noon: 'p_9_column', p_9_truce: 'p_9_door', p_9_column: 'p_9_wings', p_9_wings: 'p_9_duel', p_9_duel: 'p_9_keep', p_9_keep: 'p_9_home', p_9_blow: 'p_9_home' }, again = S.again.bind(S);
  S.again = () => { const to = NEXT[String(S.phase)]; if (!to || S.fails < 2) return again(); S.downs++; if (S.phase === 'p_9_squads') { M.men = Math.max(M.men, 14); M.reserve = 0; } if (S.phase === 'p_9_duel') M.kept = 'keep'; S.fails = 0; S.start(to as Parameters<typeof S.start>[0]); S.say('The others didn’t wait for you to get up. They took you along.'); };
  signs(S, 'p_9_', { 'The basket': 'The basket', 'Their guns in the valley': 'A far gun', 'Stop the column': 'First lorry', 'Into the trench!': 'The trench', 'Through the gap': 'Gap in the wire', 'Look round first, or pick it up': 'Telephone', 'Her': 'Saltanat', 'Give him his spanner back': 'The brake', 'Somebody’s round the corner': 'A corner', 'A door in the hill': 'Iron door', 'Talk him out of it': 'His rifle', 'Get the long rifle': 'Long rifle', 'Take the winch': 'The winch', 'Hold the hill': 'They come here', 'Up the stairs': 'The stairs' }); lines(S, 'p_9_'); how(S, 'p_9_', HOWS); near(S, 'p_9_', CHAT, ['p_9_truce', 'p_9_blow']); things(S, M);
  void TOP; void GUN; return M; }
