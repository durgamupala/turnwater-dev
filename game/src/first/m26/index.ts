import * as THREE from 'three';
import { fewAll, ready } from '../cull';
import type { Outdoors } from '../../inch/places/light';
import { toSun } from '../../inch/places/light';
import { AIR } from '../../next/cine';
import { stuffs } from '../m3/look_valley';
import type { Mission, Stage } from '../missions';
import { IsleLook } from './look_place';
import { ThingLook } from './look_things';
import { ground, X } from './place';
import { rules } from './rules';
/* Mission 26, The island: place.ts is the island as numbers, land, flee and water what happens there one after another, look_*.ts how it is seen. */
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** an autumn morning after days of rain: a low golden sun, mist over brown water */
const autumn: Outdoors = { dir: toSun(118, 23), sun: { color: C(1, 0.80, 0.56), power: 5.6 }, env: 0.92, eye: 1.0, sky: { zenith: C(0.16, 0.28, 0.48), mid: C(0.42, 0.52, 0.64), low: C(0.80, 0.76, 0.68), glow: C(1.0, 0.82, 0.56), disc: C(70, 54, 34), cloudLit: C(1.45, 1.28, 1.08), cloudDark: C(0.44, 0.46, 0.52), ground: C(0.16, 0.13, 0.08), cover: 0.46, seed: 6.1, scale: 1.0 }, air: { cool: C(0.46, 0.50, 0.55), warm: C(0.62, 0.50, 0.34), haze: 0.0034, from: 0 }, walls: { sky: C(0.82, 0.80, 0.80), noon: 1, lamps: 0.2 }, hills: null };
export const mission: Mission = { n: 26, name: 'The island', first: 'p_26_ferry', sky: autumn,
  async make(k) { const { S, world } = k, M = rules(S, k.done), L = new IsleLook(M, await stuffs(world.stuff), world); await L.load(); const things = new ThingLook(M, L, k); await things.load(); L.group.add(things.group); await ready(); fewAll(L.group);
    /* a new part begins, also by a button: he looks where it wants him to */ const start = S.start.bind(S), eye = (a: number, b: number) => (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(a, b); M.eye = eye; S.start = (p) => { start(p); if (String(p).startsWith('p_26_')) eye(S.you.yaw, S.you.pitch); };
    const cam = k.view['cam'] as THREE.PerspectiveCamera; let haze = -1; const stage: Stage = { group: L.group, ground: (x, z) => ground(x, z), light: (f) => { haze = -1; const g = f.cine.grade; g.bloom *= 0.85; g.shafts *= 0.6; f.sun.color.setRGB(1, 0.83, 0.62); }, leave: () => things.leave(), update(dt) { const w = dt * (S.dead ? 0.25 : S.slow), a = AIR.uAirD.value; /* fog from the reeds */ if (haze < 0) haze = a.x; a.x = haze * (1 + 16 * M.fog * M.fog); L.update(w, cam.position); things.update(dt); } }; Object.assign(window, { m26: { M, L, things, X } }); return stage;
  } };
