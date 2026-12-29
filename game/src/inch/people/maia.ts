import * as THREE from 'three';
import { Worn } from '../../foot/maia';
import type { Kit } from '../contract';
import type { Spot } from '../map';
import { human, type Human } from '../moves/human';
/* MAIA: her own figure, moved like everybody else (moves/human.ts); her linen skirt and her two plaits are live cloth and hair (foot/maia.ts). */
export const MAIA = { file: 'foot/maia.glb', fits: 'inch/maia2_fits.bin', walks: 'woman.bin' };
/** the cloth's net is coarse and cuts corners: over the back edge of a seat it needs this much room, m */ const EDGE = 0.025;
export async function maia(kit: Kit, at: Spot, file = MAIA.file): Promise<Human & { worn: Worn }> {
  let W!: Worn; const h = await human(kit, 'maia', at, file, MAIA.fits, MAIA.walks, undefined, (w) => { W = new Worn(w); }), was = new THREE.Vector3(1e9, 0, 0), hip = new THREE.Vector3(); let on = '';
  h.dress = (dt) => {
    hip.setFromMatrixPosition(h.bones.pelvis.matrixWorld); const far = was.distanceTo(hip) > 0.5; was.copy(hip);
    /* the seat that stands there, or the one she was recorded on */ const s = h.seat, key = s ? [s.x, s.z, s.top, s.yaw].map((x) => x.toFixed(3)).join() : ''; if (key !== on) { on = key; W.sits(s ? [{ box: new THREE.Box3(new THREE.Vector3(-s.across / 2 - EDGE, -0.2, -s.deep / 2 - EDGE), new THREE.Vector3(s.across / 2 + EDGE, 0.004, s.deep / 2)), at: new THREE.Matrix4().makeRotationY(s.yaw).setPosition(s.x, s.top, s.z) }] : []); }
    if (far) { W.skirt?.reset(); W.plaits.forEach((t) => t.reset()); }
    W.step(dt, h.floor);
  };
  return Object.assign(h, { worn: W });
}
