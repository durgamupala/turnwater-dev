import * as THREE from 'three';
import type { Kit } from '../missions';
import type { Film } from '../../inch/film';
import { NIGHT as N0, EVENING, DAWN as D0 } from '../m22/look_river';
import type { Ship } from './ship';
import type { ShipLook } from './look_ship';
export const NIGHT = N0, DAWN = D0, DAY = EVENING, SKIES = { night: NIGHT, dawn: DAWN, day: DAY };
export class PlayLook { group = new THREE.Group(); constructor(private k: Kit, private T: Ship, private L: ShipLook) {} async load() {} reset() {} light(_f: Film, _h: string) {} leave() {} update(_dt: number, _c: THREE.PerspectiveCamera) { void this.k; void this.T; void this.L; } }
