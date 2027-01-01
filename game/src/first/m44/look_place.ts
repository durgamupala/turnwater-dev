import * as THREE from 'three';
import { MORNING } from '../m10/sky';
import type { Stuff } from '../things';
import type { Third } from './state';
export const SKY = { noon: MORNING, gold: MORNING };
export class PlaceLook { group = new THREE.Group(); constructor(public stuff: Stuff, public M: Third) {} async load() {} update(_dt: number, _c: THREE.Camera) {} }
