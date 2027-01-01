import * as THREE from 'three';
import type { Sim } from '../sim';
import type { View } from '../view';
import type { Lamp } from './light';
import type { Kit57 } from './look_kit';
import type { Garden } from './state';
export class LiveLook { group = new THREE.Group(); lamps: Lamp[] = []; constructor(private M: Garden, private K: Kit57, private view: View, private S: Sim) { this.group.name = 'live57'; } update(dt: number, cam: THREE.Vector3) { void dt; void cam; void this.M; void this.K; void this.view; void this.S; } leave() {} }
