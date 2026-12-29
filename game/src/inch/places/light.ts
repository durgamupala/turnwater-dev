import * as THREE from 'three';
import type { SceneId } from '../scenes';
/* The light out of doors in each scene, for the page (which owns sun, sky, air and film grade) and for the places' own baked walls. Colours are neutral;
   the film grade comes on top. Morning: the sun stands where the street was baked, behind your left shoulder as you walk to the church. Grey: no sun at all, one white sky. */
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b), rad = Math.PI / 180;
/** towards the sun, from compass and height in degrees, as the street was baked (az 158, el 33) */
export const toSun = (az: number, el: number) => new THREE.Vector3(Math.cos(az * rad) * Math.cos(el * rad), Math.sin(el * rad), -Math.sin(az * rad) * Math.cos(el * rad));
export interface Outdoors {
  /** to the sun */ dir: THREE.Vector3; sun: { color: THREE.Color; power: number };
  sky: { zenith: THREE.Color; mid: THREE.Color; low: THREE.Color; glow: THREE.Color; disc: THREE.Color; cloudLit: THREE.Color; cloudDark: THREE.Color; cover: number; seed: number; scale: number; ground: THREE.Color };
  /** environmentIntensity */ env: number;
  /** AIR of next/cine.ts: colour away from and towards the sun, thickness, from how far away */ air: { cool: THREE.Color; warm: THREE.Color; haze: number; from: number };
  /** how wide the eye opens (grade.exposure) */ eye: number;
  /** the baked walls (Baked.hour): light of the sky on them, 1 = the sun stands where it was baked, lamps behind windows */ walls: { sky: THREE.Color; noon: number; lamps: number };
  /** near and far hills behind the roofs; null = the mist hides them */ hills: [THREE.Color, THREE.Color] | null;
}
const morning: Outdoors = {
  dir: toSun(158, 33), sun: { color: C(1, 0.91, 0.76), power: 5.4 }, env: 0.95, eye: 1.02,
  sky: { zenith: C(0.13, 0.27, 0.56), mid: C(0.34, 0.50, 0.74), low: C(0.72, 0.79, 0.86), glow: C(1.05, 0.95, 0.80), disc: C(70, 60, 44), cloudLit: C(1.45, 1.38, 1.30), cloudDark: C(0.52, 0.55, 0.60), ground: C(0.15, 0.145, 0.135), cover: 0.56, seed: 5.4, scale: 0.9 },
  air: { cool: C(0.42, 0.48, 0.56), warm: C(0.46, 0.42, 0.36), haze: 0.0016, from: 0 }, walls: { sky: C(0.79, 0.79, 0.815), noon: 1, lamps: 0.22 }, hills: [C(0.15, 0.17, 0.18), C(0.50, 0.55, 0.61)],
};
/** day 3: a closed sky before rain. Nothing throws a hard shadow; the far end of the lane is a little paler than the near one */
const grey: Outdoors = {
  dir: toSun(158, 33), sun: { color: C(1, 0.99, 0.97), power: 0.22 }, env: 0.9, eye: 1.0,
  sky: { zenith: C(0.40, 0.43, 0.47), mid: C(0.50, 0.53, 0.56), low: C(0.60, 0.62, 0.64), glow: C(0.63, 0.63, 0.62), disc: C(0, 0, 0), cloudLit: C(0.66, 0.67, 0.68), cloudDark: C(0.36, 0.38, 0.41), ground: C(0.13, 0.13, 0.125), cover: 0.92, seed: 2.2, scale: 1.1 },
  air: { cool: C(0.46, 0.48, 0.50), warm: C(0.49, 0.49, 0.49), haze: 0.006, from: 4 }, walls: { sky: C(1.52, 1.55, 1.60), noon: 0, lamps: 0.12 }, hills: [C(0.18, 0.19, 0.20), C(0.46, 0.48, 0.50)],
};
/** day 4, early: mist in the gorge. The gate is clear, the first arch is grey, the other town is not there */
const mist: Outdoors = {
  dir: toSun(158, 18), sun: { color: C(1, 0.96, 0.90), power: 0.35 }, env: 0.9, eye: 1.08,
  sky: { zenith: C(0.47, 0.51, 0.56), mid: C(0.57, 0.60, 0.63), low: C(0.62, 0.64, 0.66), glow: C(0.68, 0.67, 0.65), disc: C(0, 0, 0), cloudLit: C(0.66, 0.67, 0.68), cloudDark: C(0.52, 0.54, 0.57), ground: C(0.14, 0.14, 0.14), cover: 0.3, seed: 1.7, scale: 1 },
  air: { cool: C(0.53, 0.555, 0.58), warm: C(0.60, 0.60, 0.59), haze: 0.052, from: 5 }, walls: { sky: C(1.45, 1.49, 1.55), noon: 0, lamps: 0.5 }, hills: null,
};
export const OUTDOORS: Partial<Record<SceneId, Outdoors>> = { S1: morning, S2: morning, S3: morning, S5: grey, S6: grey, S7: mist };
