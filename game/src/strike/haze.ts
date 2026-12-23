import type * as THREE from 'three';
import { HAZE as THICK } from '../proof/common';
/** how far the air lets you see: the stage's own 400 m, thinner through the long lens so what falls keeps its blacks */
export const uClear = { value: 400 };
const thin = (s: string) => s.replace('uniform vec3 uSun;', 'uniform float uClear; uniform vec3 uSun;').replace('/ 400.0', '/ uClear');
export const HAZE = thin(THICK);
/** the same for a material the stage made */
export const clear = (m: THREE.ShaderMaterial) => { m.fragmentShader = thin(m.fragmentShader); m.uniforms.uClear = uClear; };
