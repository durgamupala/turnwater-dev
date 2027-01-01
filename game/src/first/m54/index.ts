import * as THREE from 'three';
import type { Mission, Stage } from '../missions';
import { SKY } from '../m50';
import { ground, X } from './plan';
import { rules } from './rules';
export const mission: Mission = { n: 54, name: 'Nine tunnels', first: 'p_54_first', sky: SKY.day, async make(k) { const { S } = k, M = rules(S, k.done), group = new THREE.Group(); group.name = 'm54'; const start = S.start.bind(S), eye = (a: number, b: number) => (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(a, b); M.eye = eye; S.start = (p) => { const flow = M.flow; start(p); if (String(p).startsWith('p_54_') && !flow) eye(S.you.yaw, S.you.pitch); }; const stage: Stage = { group, ground: () => ground(), light: () => {}, leave: () => {}, update() {} }; Object.assign(window, { m54: { M, X, S } }); return stage; } };
