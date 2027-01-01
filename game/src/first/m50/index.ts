import * as THREE from 'three';
import type { Mission, Stage } from '../missions';
import { ground, X } from './plan';
import { rules } from './rules';
export const mission: Mission = { n: 50, name: 'The first forty kilometres', first: 'p_50_first',
  async make(k) { const { S } = k, M = rules(S, k.done), group = new THREE.Group(); group.name = 'm50'; const start = S.start.bind(S), eye = (a: number, b: number) => (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(a, b); M.eye = eye; S.start = (p) => { const flow = M.flow; start(p); if (String(p).startsWith('p_50_') && !flow) eye(S.you.yaw, S.you.pitch); }; const stage: Stage = { group, ground: (x, z) => ground(x, z), light: () => {}, leave: () => {}, update() {} }; Object.assign(window, { m50: { M, X } }); return stage; } };
