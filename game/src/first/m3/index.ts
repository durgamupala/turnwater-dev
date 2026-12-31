import * as THREE from 'three';
import type { Outdoors } from '../../inch/places/light';
import { toSun } from '../../inch/places/light';
import type { Mission, Stage } from '../missions';
import { buildAll } from './build';
import { stuffs, Valley } from './look_valley';
import { ground, Nav, X } from './map';
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** a hard sun in the middle of a storm */
const noon: Outdoors = { dir: toSun(150, 38), sun: { color: C(1, 0.92, 0.78), power: 5.6 }, env: 0.9, eye: 1.0, sky: { zenith: C(0.16, 0.27, 0.46), mid: C(0.34, 0.45, 0.60), low: C(0.60, 0.66, 0.72), glow: C(1.0, 0.92, 0.78), disc: C(70, 60, 44), cloudLit: C(1.35, 1.3, 1.24), cloudDark: C(0.40, 0.44, 0.50), ground: C(0.13, 0.135, 0.10), cover: 0.62, seed: 3.3, scale: 0.9 }, air: { cool: C(0.36, 0.43, 0.52), warm: C(0.46, 0.41, 0.33), haze: 0.0011, from: 0 }, walls: { sky: C(0.79, 0.79, 0.815), noon: 1, lamps: 0.2 }, hills: null };
export const mission: Mission = { n: 3, name: 'Nothing in your hands', first: 'p_3_valley', sky: noon,
  async make(k) {
    const { S, world, view } = k, place = buildAll(S.solids), v = new Valley(await stuffs(world.stuff), place.built, place.out, world); await v.load(); for (const t of v.trees) S.solids.add({ x: t.x, z: t.z, turn: 0, hx: t.r, hz: t.r, round: t.r, y0: ground(t.x, t.z) - 1, y1: ground(t.x, t.z) + 6 }); const nav = new Nav(); nav.fill(S.solids.list);
    S.parts.p_3_valley = { start(S) { Object.assign(S.you, { x: X - 60, z: 2, y: ground(X - 60, 2), yaw: Math.PI / 2, pitch: 0, gun: 'rifle', ammo: 10 }); }, step() {} };
    const stage: Stage = { group: v.group, ground, update(dt) { v.update(dt, { x: X, z: 0, r: 185 }, view['cam'].position); } }; Object.assign(window, { m3: { place, nav, v } }); return stage;
  } };
