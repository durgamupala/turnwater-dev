import * as THREE from 'three';
import type { MakePlace } from '../contract';
import { thingsIn } from '../things';
import { OUTDOORS } from './light';
import { Walls } from './walls';
/* Oven Street, S2. Its walls, stones and light are the baked street (tools/game/walkstreet), which already lies in map metres. */
export const make: MakePlace = async (kit) => {
  const root = new THREE.Group(), W = new Walls(kit.renderer, OUTDOORS[kit.scene]!); root.name = 'street';
  await Promise.all(['ground', 'near', 'deep', 'home', 'far', 'far2', 'bram', 'church', 'walls'].map(async (n) => root.add(await W.piece(n))));
  void thingsIn;
  return { root, free: () => W.free(root) };
};
