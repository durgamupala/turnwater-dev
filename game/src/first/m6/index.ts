import * as THREE from 'three';
import type { Kit, Mission, Stage } from '../missions';
import { height } from './field';
import { FieldLook, GOLD } from './look_field';
import { rules } from './rules';
export const mission: Mission = { n: 6, name: 'Harvest', first: 'p_6_torch', sky: GOLD,
  async make(k: Kit) { const { F } = rules(k.S, k), look = new FieldLook(F, k.world.stuff), cam = () => (window as never as { first: { cam: THREE.PerspectiveCamera } }).first?.cam; await look.load(); k.world.fires.length = 0; k.world.fires.push({ p: new THREE.Vector3(2169, height(2169, -5), -5), s: 0.25 }); let t = 0; (window as never as { field: unknown }).field = F;
    const stage: Stage = { group: look.group, ground: height, update(dt) { const c = cam(); if (!c) return; t += dt; look.update(dt * k.S.slow, c, 0.35 + 0.35 * Math.max(0, Math.sin(t * 0.7)) * F.wind.v); } }; return stage; } };
