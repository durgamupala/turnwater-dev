import * as THREE from 'three';
import type { MakePlace } from '../contract';
import { thingsIn } from '../things';
import { cut, Doors, type Cut } from './cut';
import { OUTDOORS } from './light';
import { plant } from './green';
import { Props } from './props';
import { Walls, shade } from './walls';
import { workshop } from './workshop';
/* The brothers' yard, S3: morning sun over the shed. One baked piece (tools/game/inch_places/yard.py), the workshop from inside, and what hands can take. */
export const make: MakePlace = async (kit) => {
  const root = new THREE.Group(), W = new Walls(kit.renderer, OUTDOORS[kit.scene]!), list = thingsIn('yard', kit.scene), P = new Props(W, list), D = new Doors(); root.name = 'yard';
  const [a, b] = await Promise.all([W.piece('inch_yard').then((m) => cut(m, 'yard_ground', list.filter((t) => !t.id.startsWith('ws_') && t.id !== 'soup_pot' /* it is a pot of its own */))), workshop(W, list, 'ws_', 'bar_yard'), P.scan('bucket', 'bucket'), P.ball('ball1'), P.ball('ball2'), P.ball('ball3')]) as unknown as [Cut, Cut]; P.pot('soup_pot');
  const time = { value: 0 }; root.add(await plant(W, 'yard', time), a.root, b.root, P.done()); D.add(a.part.workshop_door, 'workshop_door', [{ dx: 0, dz: 1.05 }]); D.add(a.part.yard_gate, 'yard_gate', [{ x: 60.42, z: -16.9, turn: -1.5, half: 'left', mid: 62.4 }, { x: 64.38, z: -16.9, turn: 1.5, half: 'right', mid: 62.4 }]);
  shade(root, list, OUTDOORS[kit.scene]!, W);
  return { root, step: (dt) => { time.value += dt; }, open: (id, k) => D.set(id, k), free: () => W.free(root) };
};
