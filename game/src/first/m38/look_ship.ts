import * as THREE from 'three';
import type { Stuff } from '../things';
export class ShipLook { group = new THREE.Group(); constructor(public stuff: Stuff) {} async load() {} }
