import * as THREE from 'three';
import { harder } from '../harder';
import type { Kit, Mission, Stage } from '../missions';
import { plain } from '../plain';
import { voices } from '../voices';
import { SKY as S51 } from '../m51/look_out';
import { X } from './plan';
import { rules, under } from './rules';
export const mission: Mission = { n: 59, name: 'Under the big city', first: 'p_59_down', sky: S51.night,
  async make(k: Kit) { const { S, view } = k; voices(view.snd); const { M } = rules(S, k), group = new THREE.Group(); Object.assign(window, { m59: { M, k, X } }); const first = () => (window as never as { first?: { set(y: number, p: number): void } }).first; const stage: Stage = { group, ground: under, update() { if (M.turnTo) { first()?.set(...M.turnTo); M.turnTo = null; } } }; harder(S, 'p_59_', 1.2); plain(S, 59); return stage; } };
