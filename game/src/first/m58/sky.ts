import * as THREE from 'three';
import type { Outdoors } from '../../inch/places/light';
import { DAWN as D0, DAY as Y0, STORM as S0 } from '../m12/look_plain';
import type { Sky } from './state';
/* Four hours of one clear winter day: for the first time in forty years no smoke stands over Kardum. In the evening there's some again. */
const K = (r: number, g: number, b: number) => new THREE.Color(r, g, b), D = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).normalize(), SOOT = K(0.17, 0.16, 0.15);
export const SKY: Record<Sky, Outdoors> = {
  morning: { ...S0, dir: D(-0.62, 0.40, 0.52), sun: { color: K(1, 0.86, 0.68), power: 3.2 }, env: 0.9, eye: 0.98, sky: { ...S0.sky, zenith: K(0.20, 0.26, 0.35), mid: K(0.36, 0.42, 0.49), low: K(0.62, 0.60, 0.57), cloudLit: K(0.66, 0.64, 0.61), cloudDark: K(0.33, 0.36, 0.41), ground: SOOT }, air: { cool: K(0.42, 0.46, 0.51), warm: K(0.66, 0.60, 0.53), haze: 0.0075, from: 16 } },
  day: { ...Y0, dir: D(-0.34, 0.58, 0.60), sun: { color: K(1, 0.92, 0.80), power: 4.2 }, env: 0.9, eye: 0.93, sky: { ...Y0.sky, zenith: K(0.13, 0.22, 0.38), mid: K(0.34, 0.44, 0.56), low: K(0.68, 0.69, 0.68), cover: 0.45, ground: SOOT }, air: { cool: K(0.46, 0.51, 0.58), warm: K(0.78, 0.72, 0.63), haze: 0.0052, from: 18 } },
  noon: { ...Y0, dir: D(0.10, 0.66, 0.62), sun: { color: K(1, 0.95, 0.86), power: 4.6 }, env: 0.92, eye: 0.9, sky: { ...Y0.sky, zenith: K(0.13, 0.24, 0.43), mid: K(0.34, 0.46, 0.60), low: K(0.68, 0.72, 0.74), cover: 0.34, ground: SOOT }, air: { cool: K(0.47, 0.53, 0.61), warm: K(0.80, 0.76, 0.68), haze: 0.0044, from: 20 } },
  eve: { ...D0, dir: D(-0.72, 0.28, 0.52), sun: { color: K(1, 0.66, 0.42), power: 3.4 }, env: 0.8, eye: 1.04, sky: { ...D0.sky, ground: SOOT }, air: { cool: K(0.27, 0.29, 0.35), warm: K(0.60, 0.45, 0.35), haze: 0.0068, from: 16 } } };
/** how much light lies on people */ export const LIT: Record<Sky, [number, number, number]> = { morning: [0.47, 0.45, 0.42], day: [0.47, 0.46, 0.43], noon: [0.47, 0.46, 0.44], eve: [0.44, 0.39, 0.36] };
