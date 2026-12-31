import * as THREE from 'three';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Stuff } from '../things';
import type { View } from '../view';
import type { Valley } from './valley';
export class MillsLook { group = new THREE.Group(); constructor(private Q: Valley, private view: View, private stuff: Stuff) { void this.Q; void this.view; void this.stuff; } async load(_l: GLTFLoader) {} update(_dt: number, _c: THREE.PerspectiveCamera) {} leave() {} }
