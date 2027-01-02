import { how } from '../hows';
import { things } from './answers';
import { HOWS } from './hows';
import { calmer } from '../calmer';
import { gentle } from '../gentle';
import { signs, lines } from '../signs';
import { fewAll } from '../cull';
import { near } from '../near';
import { CHAT } from './chat';
import * as THREE from 'three';
import type { Outdoors } from '../../inch/places/light';
import { toSun } from '../../inch/places/light';
import type { Mission, Stage } from '../missions';
import { buildAll } from './build';
import { stuffs, Valley } from './look_valley';
import { PlayLook } from './look_play';
import { ground } from './map';
import { People } from './people';
import { parts } from './play';
import { State } from './state';
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** a hard sun in the middle of a storm */
const noon: Outdoors = { dir: toSun(150, 38), sun: { color: C(1, 0.92, 0.78), power: 5.6 }, env: 0.9, eye: 1.0, sky: { zenith: C(0.16, 0.27, 0.46), mid: C(0.34, 0.45, 0.60), low: C(0.60, 0.66, 0.72), glow: C(1.0, 0.92, 0.78), disc: C(70, 60, 44), cloudLit: C(1.35, 1.3, 1.24), cloudDark: C(0.40, 0.44, 0.50), ground: C(0.13, 0.135, 0.10), cover: 0.62, seed: 3.3, scale: 0.9 }, air: { cool: C(0.36, 0.43, 0.52), warm: C(0.46, 0.41, 0.33), haze: 0.0011, from: 0 }, walls: { sky: C(0.79, 0.79, 0.815), noon: 1, lamps: 0.2 }, hills: null };
export const mission: Mission = { n: 3, name: 'Nothing in your hands', thanks: 'With thanks to DZs (wooden cart) and longtail (railway carriage), Sketchfab, CC BY 4.0, changed for this game.', first: 'p_3_float', sky: noon,
  async make(k) {
    const { S, world, view, film } = k, place = buildAll(S.solids), v = new Valley(await stuffs(world.stuff), place.built, place.out, world); await v.load(); for (const t of v.trees) S.solids.add({ x: t.x, z: t.z, turn: 0, hx: t.r, hz: t.r, round: t.r, y0: ground(t.x, t.z) - 1, y1: ground(t.x, t.z) + 6 }); 
    const M = new State(S, place), P = new People(M), look = new PlayLook(S, M, view, v, world.stuff); await look.load(); v.group.add(look.group); fewAll(v.group); Object.assign(S.parts, parts(M, P, k.done)); gentle(S, 'p_3_'); calmer(S, 'p_3_', { home: (x, _y, z) => !!M.houseOf(x, z) });
    /* a new part begins, also by a button: he looks where it wants him to */ const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_3_')) (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(S.you.yaw, S.you.pitch); };
    /* the storm is the edge of the valley: into it a little way, never out on the other side, not by jumping either */ { const last = { x: 0, z: 0 }; let told = -99; S.hooks.push(() => { const p = S.phase as string, y = S.you, g = M.ring; if (p !== 'p_3_valley' && p !== 'p_3_yard') return; const cap = g.r + (p === 'p_3_yard' ? 10 : 42), d = Math.hypot(y.x - g.x, y.z - g.z); if (d <= cap) { last.x = y.x; last.z = y.z; return; } if (Math.hypot(last.x - g.x, last.z - g.z) < cap && Math.hypot(last.x - y.x, last.z - y.z) < 3) { y.x = last.x; y.z = last.z; } else { y.x = g.x + (y.x - g.x) * (cap - 0.1) / d; y.z = g.z + (y.z - g.z) * (cap - 0.1) / d; } if (M.ride) { M.ride.x = y.x; M.ride.z = y.z; M.ride.v = 0; } if (S.time0 - told > 12) { told = S.time0; S.say('The storm stands like a wall here. Nobody gets any further.'); } }); }
    signs(S, 'p_3_', { 'Push their cart to the bank, or go on': 'Their cart', 'A jam! Push it away with your hand': 'Jam', 'Stay in the light': 'The light', 'Back into the light': 'The light', 'The storm’s coming. Go': 'Next light', 'The storm moves soon': 'Next light', 'Out of the storm: a crate': 'A crate', 'Sami’s whistling': 'Sami', 'Somebody’s calling from the river': 'A boat', 'Somebody’s behind that wall': 'Behind the wall', 'The church key is out in the storm': 'Church key', 'To the church. It’s all that’s left': 'The church', 'Find Matis by the train': 'Matis', 'Matis’ horse': 'Matis’ horse', 'Into the church, up the steps': 'Church door', 'Four can go. There are five of you': 'The door', 'Hold it open for all of them': 'The door', 'Through': 'The door' }); lines(S, 'p_3_'); how(S, 'p_3_', HOWS); near(S, 'p_3_', CHAT, ['p_3_float', 'p_3_count', 'p_3_storm']); things(S, M);
    let base = 0; const stage: Stage = { group: v.group, ground, light() { base = 0; }, leave() { look.leave(); }, update(dt) { v.update(dt, { x: M.ring.x, z: M.ring.z, r: S.phase === 'p_3_float' ? 185 : M.ring.r, tall: S.phase === 'p_3_float' ? 232 : 340 }, view['cam'].position); look.update(dt); const g = film.cine.grade; base = base || g.exposure; g.exposure = base * (1 + 0.55 * look.inside); } }; Object.assign(window, { m3: { place, M, P, v, look } }); return stage;
  } };
