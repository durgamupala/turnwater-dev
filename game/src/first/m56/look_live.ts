import * as THREE from 'three';
import type { Kit } from '../missions';
import type { TownLook } from './look_town';
import type { City } from './state';
export class LiveLook { group = new THREE.Group(); constructor(private M: City, private k: Kit, private C: TownLook) { this.group.name = 'live56'; void this.M; void this.k; void this.C; } async load() { /* to come */ } burning(): [number, number, number, number][] { return []; } update(dt: number, cam: THREE.PerspectiveCamera) { void dt; void cam; } clear() { /* to come */ } }
