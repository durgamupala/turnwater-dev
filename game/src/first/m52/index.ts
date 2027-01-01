import * as THREE from 'three';
import type { Kit, Mission, Stage } from '../missions';
import { rules, under } from './rules';
export const mission: Mission = { n: 52, name: 'Snowed in', first: 'p_52_rope', async make(k: Kit) { const { M, nav } = rules(k.S, k), group = new THREE.Group(); Object.assign(window, { m52: { M, nav } }); const stage: Stage = { group, ground: under, light: () => {}, update() {}, leave() {} }; return stage; } };
