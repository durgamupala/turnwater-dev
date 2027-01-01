import * as THREE from 'three';
import type { Kit, Mission, Stage } from '../missions';
import { rules, under } from './rules';
export const mission: Mission = { n: 41, name: 'The giant', first: 'p_41_steps',
  async make(k: Kit) { const { S } = k, { M, nav, late } = rules(S, k), group = new THREE.Group(); const first = () => (window as never as { first?: { set(y: number, p: number): void } }).first; Object.assign(window, { m41: { M, nav, late, k } }); const stage: Stage = { group, ground: under, update() { const f = first(); if (f && M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } } }; return stage; } };
