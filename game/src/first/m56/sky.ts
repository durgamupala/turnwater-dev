import * as THREE from 'three';
import type { Outdoors } from '../../inch/places/light';
import { DAWN as D0, DAY as Y0, NIGHT as N0, STORM as S0 } from '../m12/look_plain';
import type { Sky } from './state';
/* Seven kinds of light over the same roofs. */
const K = (r: number, g: number, b: number) => new THREE.Color(r, g, b), D = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).normalize(), STONE = K(0.22, 0.21, 0.20);
const night: Outdoors = { ...N0, dir: D(-0.45, 0.62, 0.45), sun: { color: K(0.56, 0.70, 1), power: 1.25 }, env: 0.42, eye: 1.22, sky: { ...N0.sky, cover: 0.5, ground: K(0.05, 0.055, 0.065) }, air: { cool: K(0.040, 0.050, 0.068), warm: K(0.075, 0.070, 0.066), haze: 0.0075, from: 12 } };
export const SKY: Record<Sky, Outdoors> = {
  grey: { ...S0, dir: D(-0.5, 0.62, 0.5), sun: { color: K(0.90, 0.93, 0.98), power: 1.5 }, env: 0.9, eye: 1.0, sky: { ...S0.sky, zenith: K(0.27, 0.30, 0.34), mid: K(0.36, 0.39, 0.43), low: K(0.50, 0.52, 0.54), cloudLit: K(0.54, 0.56, 0.59), cloudDark: K(0.31, 0.34, 0.38), ground: STONE }, air: { cool: K(0.38, 0.41, 0.44), warm: K(0.46, 0.47, 0.48), haze: 0.009, from: 14 } },
  day: { ...Y0, dir: D(0.42, 0.62, 0.55), sun: { color: K(1, 0.93, 0.80), power: 4.4 }, env: 0.9, eye: 0.92, sky: { ...Y0.sky, zenith: K(0.12, 0.23, 0.44), mid: K(0.33, 0.45, 0.60), low: K(0.70, 0.73, 0.75), cover: 0.42, ground: STONE }, air: { cool: K(0.48, 0.54, 0.62), warm: K(0.84, 0.78, 0.68), haze: 0.0042, from: 20 } },
  eve: { ...D0, dir: D(-0.80, 0.34, 0.34), sun: { color: K(1, 0.64, 0.40), power: 3.4 }, env: 0.8, eye: 1.04, sky: { ...D0.sky, ground: STONE }, air: { cool: K(0.27, 0.30, 0.38), warm: K(0.62, 0.45, 0.35), haze: 0.0062, from: 16 } },
  night, moon: { ...night, dir: D(0.30, 0.66, 0.42), sun: { color: K(0.62, 0.76, 1), power: 2.0 }, env: 0.5, sky: { ...night.sky, cover: 0.2 }, air: { ...night.air, haze: 0.0055 } },
  dawn: { ...D0, dir: D(0.50, 0.30, 0.62), env: 0.85, sky: { ...D0.sky, ground: STONE } },
  morning: { ...D0, dir: D(-0.52, 0.42, 0.62), sun: { color: K(1, 0.82, 0.60), power: 4.2 }, env: 0.9, eye: 0.94, sky: { ...D0.sky, ground: STONE }, air: { cool: K(0.45, 0.50, 0.57), warm: K(0.88, 0.72, 0.56), haze: 0.0040, from: 20 } } };
/** how much light lies on people */ export const LIT: Record<Sky, [number, number, number]> = { grey: [0.46, 0.47, 0.48], day: [0.47, 0.46, 0.44], eve: [0.44, 0.39, 0.36], night: [0.20, 0.20, 0.22], moon: [0.21, 0.22, 0.25], dawn: [0.44, 0.41, 0.40], morning: [0.48, 0.44, 0.40] };
