import * as THREE from 'three';
import { fire } from '../../foot/litroom';
import type { MakePlace } from '../contract';
import { thingsIn } from '../things';
import { cut, Doors } from './cut';
import { OUTDOORS } from './light';
import { plant } from './green';
import { Props } from './props';
import { Walls, shade } from './walls';
/* The bridge gate, S7: early, mist in the gorge. The road, two houses, the gate of iron bars and the empty bridge behind it are one baked piece (tools/game/inch_places/bridge.py). */
export const make: MakePlace = async (kit) => {
  const root = new THREE.Group(), W = new Walls(kit.renderer, OUTDOORS[kit.scene]!), list = thingsIn('bridge', kit.scene), P = new Props(W, list), D = new Doors(); root.name = 'bridge';
  const a = cut(await W.piece('inch_bridge'), 'bridge_ground', list); if (list.some((t) => t.id === 'envelope')) { P.paper('envelope', 0xe2dac8, true); P.paper('letter'); }
  const time = { value: 0 }; root.add(await plant(W, 'bridge', time), a.root, P.done()); D.add(a.part.gate_left, 'gate_left', [{ x: -41.98, z: 108, turn: 1.5 }]); D.add(a.part.gate_right, 'gate_right', [{ x: -38.02, z: 108, turn: -1.5 }]);
  /* the fire in the basket: filmed flames on three sheets that turn to whoever looks, the bed of coals under them, warm light on hands, faces and the wall beside it */
  const basket = P.thing('brazier'), F = new THREE.Group(), m = W.keep(fire(kit.now, 'inch/fire.webp')), sheet = (z: number, w: number, h: number, y: number) => { const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h).translate(0, h / 2 + y, z), m); o.renderOrder = 5; F.add(o); return o; }; F.name = 'flame'; F.position.set(basket.x, 0, basket.z);
  const one = sheet(-0.07, 0.40, 0.52, 0.56); sheet(0.013, 0.46, 0.66, 0.54); sheet(0.08, 0.34, 0.42, 0.56); const eye = new THREE.Vector3(); one.onBeforeRender = (_r, _s, cam) => { eye.setFromMatrixPosition(cam.matrixWorld); F.rotation.y = Math.atan2(eye.x - basket.x, eye.z - basket.z); };
  const bed = new THREE.CircleGeometry(0.2, 20).rotateX(-Math.PI / 2).translate(0, 0.625, 0), U = bed.getAttribute('uv'); for (let i = 0; i < U.count; i++) U.setXY(i, 2.2 + U.getX(i) * 0.36, 0.08 + U.getY(i) * 0.4); F.add(new THREE.Mesh(bed, m)); const glow = new THREE.PointLight(0xff8a3c, 2.6, 6, 1.8); glow.name = 'flame'; glow.position.set(basket.x, 1.05, basket.z); root.add(F, glow);
  const flicker = () => { const t = kit.now(); glow.intensity = 2.5 + 0.35 * Math.sin(t * 9.1) + 0.3 * Math.sin(t * 14.7 + 1) + 0.25 * Math.sin(t * 5.3 + 2); };
  shade(root, list, OUTDOORS[kit.scene]!, W);
  return { root, step: (dt) => { time.value += dt; flicker(); }, open: (id, k) => D.set(id, k), free: () => W.free(root) };
};
