import * as THREE from 'three';
import type { MakePlace } from '../contract';
import { thingsIn } from '../things';
import { cut, Doors } from './cut';
import { OUTDOORS } from './light';
import { Props } from './props';
import { Walls } from './walls';
/* The bridge gate, S7: early, mist in the gorge. The road, two houses, the gate of iron bars and the empty bridge behind it are one baked piece (tools/game/inch_places/bridge.py). */
export const make: MakePlace = async (kit) => {
  const root = new THREE.Group(), W = new Walls(kit.renderer, OUTDOORS[kit.scene]!), list = thingsIn('bridge', kit.scene), P = new Props(W, list), D = new Doors(); root.name = 'bridge';
  const a = cut(await W.piece('inch_bridge'), 'bridge_ground', list); if (list.some((t) => t.id === 'envelope')) { P.paper('envelope', 0xe2dac8, true); P.paper('letter'); }
  root.add(a.root, P.done()); D.add(a.part.gate_left, 'gate_left', [{ x: -41.98, z: 108, turn: 1.5 }]); D.add(a.part.gate_right, 'gate_right', [{ x: -38.02, z: 108, turn: -1.5 }]);
  return { root, open: (id, k) => D.set(id, k), free: () => W.free(root) };
};
