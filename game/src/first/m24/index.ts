import * as THREE from 'three';
import type { Kit, Mission, Stage } from '../missions';
import { BELL, height, HOUSES, NAVE, RUNGS, seat, TOWER, X } from './plan';
import { WAY } from './dam';
import { rules } from './rules';
export const mission: Mission = { n: 24, name: 'The drowned village', first: 'p_24_dam',
  async make(k: Kit) { const { S } = k, { Q, nav } = rules(S, k); (window as never as { m24: unknown }).m24 = { Q, nav, k, WAY, HOUSES, BELL, TOWER, NAVE, RUNGS, seat, X, height }; const g = new THREE.Group(); const stage: Stage = { group: g, ground: (x, z) => Q.ground(x, z), update() { const f = (window as never as { first?: { set(y: number, p: number): void } }).first; if (f && Q.turnTo !== null) { f.set(Q.turnTo, Q.pitchTo); Q.turnTo = null; Q.pitchTo = 0; } } }; return stage; } };
