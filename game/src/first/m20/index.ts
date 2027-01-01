import * as THREE from 'three';
import { fewAll, ready, seen } from '../cull';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Outdoors } from '../../inch/places/light';
import { toSun } from '../../inch/places/light';
import type { Mission, Stage } from '../missions';
import { CartLook } from './look_carts';
import { GorgeLook } from './look_place';
import { ThingLook } from './look_things';
import { ground, X } from './place';
import { rules } from './rules';
/* Mission 20, The salt road: place.ts is the gorge as numbers, west, high and east what happens there one after another, look_*.ts how it is seen. */
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** a clear winter morning: a low sun from the side of the road, blue in the shade */
const frost: Outdoors = { dir: toSun(128, 31), sun: { color: C(1, 0.90, 0.76), power: 5.2 }, env: 1.0, eye: 0.92, sky: { zenith: C(0.12, 0.26, 0.54), mid: C(0.34, 0.51, 0.75), low: C(0.72, 0.79, 0.85), glow: C(1.0, 0.92, 0.80), disc: C(70, 60, 45), cloudLit: C(1.4, 1.36, 1.32), cloudDark: C(0.52, 0.58, 0.68), ground: C(0.42, 0.45, 0.50), cover: 0.30, seed: 3.3, scale: 1.1 }, air: { cool: C(0.46, 0.57, 0.70), warm: C(0.55, 0.50, 0.42), haze: 0.0026, from: 0 }, walls: { sky: C(0.80, 0.83, 0.88), noon: 1, lamps: 0.1 }, hills: null };
export const mission: Mission = { n: 20, name: 'The salt road', first: 'p_20_fall', sky: frost,
  async make(k) { const { S, world } = k, M = rules(S, k.done), gl = new GLTFLoader(), L = new GorgeLook(M.place), carts = new CartLook(M, world.stuff); await L.load(gl); await carts.load(gl); const things = new ThingLook(M, L, carts, k); await things.load(gl); L.group.add(carts.group, things.group); await ready(); fewAll(L.group); world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(X + 700, -30, 0), s: 0.01 });
    /* a new part begins, also by a button: he looks where it wants him to */ const start = S.start.bind(S), eye = (a: number, b: number) => (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(a, b); M.eye = eye; S.start = (p) => { start(p); if (String(p).startsWith('p_20_')) eye(S.you.yaw, S.you.pitch); };
    const cam = k.view['cam'] as THREE.PerspectiveCamera, stage: Stage = { group: L.group, ground: (x, z) => ground(x, z), light: (f) => { const g = f.cine.grade; g.bloom *= 0.8; g.shafts *= 0.5; g.light.lerp(new THREE.Color(1.02, 1.0, 0.97), 0.7); g.shadow.lerp(new THREE.Color(0.96, 1.0, 1.05), 0.4); f.sun.color.setRGB(1, 0.91, 0.79); f.sun.intensity *= 0.92; }, leave: () => things.leave(), update(dt) { seen(L.group); if (M.turnTo) { eye(...M.turnTo); M.turnTo = null; } const w = dt * (S.dead ? 0.25 : S.slow); L.update(w, cam.position, String(S.phase), M.race.w, M.flood); things.update(dt); carts.update(w, cam); } }; Object.assign(window, { m20: { M, L, carts, things, X } }); return stage;
  } };
