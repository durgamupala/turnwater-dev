import * as THREE from 'three';
import type { Outdoors } from '../../inch/places/light';
import { DAWN as D0, DAY as Y0, NIGHT as N0, STORM as S0 } from '../m12/look_plain';
import type { Sky } from './state';
/* Eight kinds of light over the same snow. */
const K = (r: number, g: number, b: number) => new THREE.Color(r, g, b), D = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).normalize();
const night: Outdoors = { ...N0, dir: D(-0.45, 0.55, -0.55), sun: { color: K(0.58, 0.73, 1), power: 1.7 }, env: 0.5, eye: 1.18, sky: { ...N0.sky, cover: 0.45, ground: K(0.08, 0.10, 0.13) }, air: { cool: K(0.050, 0.068, 0.096), warm: K(0.070, 0.084, 0.108), haze: 0.0075, from: 12 } };
export const SKY: Record<Sky, Outdoors> = {
  storm: { ...S0, dir: D(-0.6, 0.5, 0.45), sun: { color: K(0.86, 0.90, 0.98), power: 1.6 }, env: 0.8, eye: 1.0, sky: { ...S0.sky, zenith: K(0.20, 0.23, 0.28), mid: K(0.28, 0.31, 0.36), low: K(0.42, 0.45, 0.49), cloudLit: K(0.46, 0.49, 0.53), cloudDark: K(0.24, 0.27, 0.32), ground: K(0.34, 0.37, 0.41) }, air: { cool: K(0.36, 0.40, 0.45), warm: K(0.43, 0.45, 0.48), haze: 0.030, from: 7 } },
  eve: { ...D0, dir: D(-0.86, 0.20, 0.40), sun: { color: K(1, 0.62, 0.40), power: 3.4 }, env: 0.75, eye: 1.04, sky: { ...D0.sky, ground: K(0.40, 0.38, 0.42) }, air: { cool: K(0.29, 0.33, 0.43), warm: K(0.66, 0.47, 0.38), haze: 0.0058, from: 16 } },
  night, moon: { ...night, dir: D(0.35, 0.62, -0.5), sun: { color: K(0.62, 0.77, 1), power: 2.3 }, env: 0.56, eye: 1.2, sky: { ...night.sky, cover: 0.18 }, air: { ...night.air, haze: 0.0048 } },
  dawn: { ...D0, dir: D(0.88, 0.17, 0.44), env: 0.85, sky: { ...D0.sky, ground: K(0.44, 0.43, 0.45) } },
  day: { ...Y0, dir: D(0.35, 0.36, 0.72), sun: { color: K(1, 0.90, 0.76), power: 3.7 }, env: 0.8, eye: 0.74, sky: { ...Y0.sky, zenith: K(0.12, 0.22, 0.42), mid: K(0.32, 0.43, 0.58), low: K(0.70, 0.73, 0.75), cover: 0.35, ground: K(0.46, 0.49, 0.54) }, air: { cool: K(0.48, 0.55, 0.64), warm: K(0.86, 0.80, 0.70), haze: 0.0042, from: 20 } },
  white: { ...S0, dir: D(0.5, 0.6, 0.4), sun: { color: K(0.94, 0.96, 1), power: 1.8 }, env: 0.8, eye: 0.86, sky: { ...S0.sky, zenith: K(0.34, 0.37, 0.41), mid: K(0.42, 0.45, 0.49), low: K(0.52, 0.55, 0.58), cloudLit: K(0.56, 0.58, 0.61), cloudDark: K(0.38, 0.41, 0.45), ground: K(0.42, 0.45, 0.48) }, air: { cool: K(0.47, 0.50, 0.54), warm: K(0.54, 0.56, 0.58), haze: 0.014, from: 10 } },
  morning: { ...D0, dir: D(0.72, 0.28, 0.55), sun: { color: K(1, 0.80, 0.58), power: 3.8 }, env: 0.8, eye: 0.82, sky: { ...D0.sky, ground: K(0.48, 0.47, 0.47) }, air: { cool: K(0.45, 0.50, 0.58), warm: K(0.88, 0.72, 0.56), haze: 0.0040, from: 20 } } };
/** how much light lies on people */ export const LIT: Record<Sky, [number, number, number]> = { storm: [0.42, 0.44, 0.46], eve: [0.46, 0.40, 0.37], night: [0.17, 0.19, 0.22], moon: [0.20, 0.22, 0.25], dawn: [0.44, 0.41, 0.40], day: [0.47, 0.46, 0.44], white: [0.46, 0.47, 0.48], morning: [0.48, 0.44, 0.40] };
