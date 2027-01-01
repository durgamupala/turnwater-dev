import * as THREE from 'three';
import type { Outdoors } from '../../inch/places/light';
import { OUTDOORS, toSun } from '../../inch/places/light';
import { U } from './light';
import { setMood } from '../mood';
import { fewAll, ready } from '../cull';
import { LateLook } from '../late/look_late';
import type { Mission, Stage } from '../missions';
import { LibLook } from './look_lib';
import { ThingLook } from './look_things';
import { ground, HU, HZ, T, TOP, X } from './plan';
import { rules } from './rules';
/* Mission 40, The burning archive: plan.ts is the library as numbers, state.ts what the scenes share, the scenes stand in order in start, floors and end.ts, light.ts and look_*.ts are the picture. */
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** half past four in summer: the sky is lighter than the square */
const EARLY: Outdoors = { dir: toSun(78, 7), sun: { color: C(1, 0.70, 0.48), power: 0.55 }, env: 0.62, eye: 1.0, sky: { zenith: C(0.055, 0.085, 0.16), mid: C(0.13, 0.17, 0.25), low: C(0.34, 0.30, 0.30), glow: C(0.85, 0.52, 0.30), disc: C(0, 0, 0), cloudLit: C(0.42, 0.33, 0.32), cloudDark: C(0.10, 0.12, 0.17), ground: C(0.05, 0.055, 0.06), cover: 0.5, seed: 8.1, scale: 1.0 }, air: { cool: C(0.13, 0.16, 0.22), warm: C(0.34, 0.25, 0.20), haze: 0.006, from: 8 }, walls: { sky: C(0.5, 0.55, 0.65), noon: 0.2, lamps: 1 }, hills: null };
/** five o'clock: the sun stands over the roofs, smoke lies over the square */
const MORNING: Outdoors = { ...EARLY, dir: toSun(-38, 17), sun: { color: C(1, 0.80, 0.58), power: 2.9 }, env: 1.0, sky: { ...EARLY.sky, zenith: C(0.16, 0.30, 0.55), mid: C(0.36, 0.48, 0.64), low: C(0.78, 0.66, 0.54), glow: C(1.5, 0.95, 0.52), disc: C(5, 3.6, 2.2), cloudLit: C(0.95, 0.78, 0.64), cloudDark: C(0.36, 0.38, 0.46), ground: C(0.16, 0.15, 0.13), cover: 0.42 }, air: { cool: C(0.42, 0.47, 0.54), warm: C(0.80, 0.60, 0.42), haze: 0.006, from: 10 } };
export const mission: Mission = { n: 40, name: 'The burning archive', thanks: 'Movements of the Late: 100STYLE by Ian Mason, Sebastian Starke and Taku Komura, CC BY 4.0', first: 'p_40_door', sky: EARLY,
  async make(k) { const { S, view, film } = k, M = rules(S, k.done), L = new LibLook(); await L.load(); const Th = new ThingLook(M, L, view, S); Th.make(); const late = new LateLook(view, M.late), group = new THREE.Group(); group.name = 'm40'; group.add(L.group, Th.group, late.group); view.looks.push(late); await ready(); fewAll(group, { not: /40/ });
    const start = S.start.bind(S), eye = (a: number, b: number) => (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(a, b); M.eye = eye; S.start = (p) => { const flow = M.flow; start(p); if (String(p).startsWith('p_40_') && !flow) eye(S.you.yaw, S.you.pitch); };
    const cam = view['cam'] as THREE.PerspectiveCamera, at = new THREE.Vector3(); let inn = 0, day = false; const sun = () => { film.sun.castShadow = true; view.air = 0.35; }; const stage: Stage = { group, ground: (x, z) => ground(x, z), light: () => { day = false; sun(); }, leave: () => { view.air = 1; view.lit(null); Th.leave(); }, update(dt) { U.soot.value = M.soot; if (M.dawn > 0.5 !== day) { day = !day; OUTDOORS.S6 = day ? MORNING : EARLY; film.set('S6'); setMood(film); sun(); } const w = dt * (S.dead ? 0.25 : S.slow); cam.getWorldPosition(at); let s: THREE.Object3D | null = group; while (s && !(s as THREE.Scene).isScene) s = s.parent; const r = Math.abs(at.x - X) < HU + T / 2 && Math.abs(at.z) < HZ + T / 2 && at.y < TOP + 1 ? 1 : 0; inn += (r - inn) * Math.min(1, dt * 4); if (s) { (s as THREE.Scene).environmentIntensity = (day ? MORNING : EARLY).env * (1 - 0.35 * inn); } view.lit(inn > 0.5 ? [0.40, 0.27, 0.16] : day ? [0.8, 0.6, 0.42] : [0.22, 0.20, 0.20]); Th.update(w, cam, EARLY); L.update(M.k, at, M.lamps.map((v, i) => v * (M.lost(i) > 0.85 && i < 5 ? 0 : 1))); } };
    Object.assign(window, { m40: { M, L, Th, X } }); return stage; } };
