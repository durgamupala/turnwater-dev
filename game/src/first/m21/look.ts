import * as THREE from 'three';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { FROST } from '../m17/look_field';
import type { Stuff } from '../things';
import type { Valley } from './valley';
export const MORNING = FROST, DUSK = FROST;
export class ValleyLook { group = new THREE.Group(); constructor(private Q: Valley, private stuff: Stuff) { void this.Q; void this.stuff; } async load(_l: GLTFLoader) {} update(_dt: number, _c: THREE.PerspectiveCamera) {} }
