import * as THREE from 'three';
import { fewAll, seen } from '../cull';
import type { Outdoors } from '../../inch/places/light';
import { toSun } from '../../inch/places/light';
import type { Mission, Stage } from '../missions';
import { HillLook, mats } from './look_place';
import { PlayLook } from './look_play';
import { SkyLook } from './look_sky';
import { ground, X } from './place';
import { rules } from './rules';
/* Mission 9, Every noon: place.ts is the hill as numbers, ruins, field, squads, belly and top what happens there one after another, look_*.ts how it is seen. */
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** not quite noon: a high white sun behind your back, a few clouds, the hill in full light */
const late: Outdoors = { dir: toSun(146, 47), sun: { color: C(1, 0.95, 0.85), power: 5.4 }, env: 0.95, eye: 0.98, sky: { zenith: C(0.13, 0.27, 0.52), mid: C(0.32, 0.48, 0.70), low: C(0.66, 0.73, 0.79), glow: C(1.0, 0.94, 0.82), disc: C(76, 68, 52), cloudLit: C(1.45, 1.41, 1.35), cloudDark: C(0.46, 0.51, 0.58), ground: C(0.14, 0.14, 0.10), cover: 0.46, seed: 7.7, scale: 1.0 }, air: { cool: C(0.40, 0.49, 0.60), warm: C(0.47, 0.44, 0.38), haze: 0.0012, from: 0 }, walls: { sky: C(0.79, 0.79, 0.815), noon: 1, lamps: 0.2 }, hills: null };
export const mission: Mission = { n: 9, name: 'Every noon', first: 'p_9_ruins', sky: late,
  async make(k) {
    const { S, world } = k, M = rules(S, k.done), L = new HillLook(M.place, await mats(world.stuff), world.stuff); await L.load(); const play = new PlayLook(M, L, k, await SkyLook.plane()); L.group.add(play.group); fewAll(L.group); world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(X + 36, 0.4, -36), s: 1.8 }, { p: new THREE.Vector3(X + 54, 0.4, 38), s: 1.6 });
    /* a new part begins, also by a button: he looks where it wants him to */ const start = S.start.bind(S), eye = (a: number, b: number) => (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(a, b); S.start = (p) => { start(p); if (String(p).startsWith('p_9_')) eye(S.you.yaw, S.you.pitch); };
    const stage: Stage = { group: L.group, ground: (x, z) => ground(x, z), light: (f) => play.light(f), leave: () => play.leave(), update(dt) { seen(L.group); if (M.turnTo) { eye(...M.turnTo); M.turnTo = null; } play.update(dt); } }; Object.assign(window, { m9: { M, L, play, X } }); return stage;
  } };
