import * as THREE from 'three';
import type { MakePlace } from '../contract';
import { thingsIn } from '../things';
import { cut, Doors, type Cut } from './cut';
import { OUTDOORS } from './light';
import { plant } from './green';
import { Props } from './props';
import { Walls, shade } from './walls';
import { workshop } from './workshop';
/* The lane behind the bakery, S5 and S6: grey light, no sun. Walls, stones, handcart and what stands about are one baked piece (tools/game/inch_places/lane.py). */
export const make: MakePlace = async (kit) => {
  const root = new THREE.Group(), W = new Walls(kit.renderer, OUTDOORS[kit.scene]!), list = thingsIn('lane', kit.scene), P = new Props(W, list), D = new Doors(); root.name = 'lane';
  const [a, b] = await Promise.all([W.piece('inch_lane').then((m) => cut(m, 'lane_ground', list.filter((t) => !t.id.startsWith('lane_ws_')))), workshop(W, list, 'lane_ws_', 'bar_lane'), P.scan('lane_bucket', 'bucket'), ...list.filter((t) => t.id.startsWith('plank_')).map((t) => P.plank(t.id))]) as unknown as [Cut, Cut];
  const time = { value: 0 }; root.add(await plant(W, 'lane', time), a.root, b.root, P.done()); D.add(a.part.lane_door, 'lane_door', [{ dx: 0, dz: 0.95 }]);
  shade(root, list, OUTDOORS[kit.scene]!, W);
  return { root, step: (dt) => { time.value += dt; }, open: (id, k) => D.set(id, k), free: () => W.free(root) };
};
