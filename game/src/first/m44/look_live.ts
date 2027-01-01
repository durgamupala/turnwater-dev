import * as THREE from 'three';
import type { Kit } from '../missions';
import type { PlaceLook } from './look_place';
import type { Third } from './state';
export class LiveLook { group = new THREE.Group(); constructor(public M: Third, public k: Kit, public L: PlaceLook) {} make() {} update(_dt: number, _c: THREE.Camera) {} leave() {} }
