import * as THREE from 'three';
import type { Kit } from '../missions';
import type { PlaceLook } from './look_place';
import type { Keep } from './state';
export class LiveLook { group = new THREE.Group(); constructor(private M: Keep, private k: Kit, private L: PlaceLook) { this.group.name = 'live47'; } async make() {} update(_dt: number, _c: THREE.PerspectiveCamera) { void this.M; void this.k; void this.L; } clear() {} }
