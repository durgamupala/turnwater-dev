import * as THREE from 'three';
import type { Kit, Mission, Stage } from '../missions';
import { airOn } from '../../next/cine';
import { ground, WALLS, X } from './plan';
import { EIGHT } from './house';
import { rules } from './rules';
export const mission: Mission = { n: 29, name: 'White flags', first: 'p_29_stretch', async make(k: Kit) { const { S } = k, { H, litter } = rules(S, k); (window as never as { m29: unknown }).m29 = { H, litter, EIGHT }; const first = () => (window as never as { first?: { set(y: number, p: number): void } }).first; const group = new THREE.Group(); void airOn; void WALLS; void X; const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_29_')) first()?.set(S.you.yaw, S.you.pitch); }; const stage: Stage = { group, ground, update() { if (H.turnTo !== null) { first()?.set(H.turnTo, H.pitchTo); H.turnTo = null; H.pitchTo = 0; } } }; return stage; } };
