import * as THREE from 'three';
import type { Kit } from '../contract';
import type { Spot } from '../map';
import { human, type Human } from '../moves/human';
import { Apron } from './apron';
/* ADAM: his own figure, moved like everybody else (moves/human.ts); below the waist his leather apron is live cloth (apron.ts). */
export const ADAM = { file: 'foot/adam.glb', fits: 'inch/adam_fits.bin', walks: 'man.bin', cut: 'foot/adam_apron.json' };
export async function adam(kit: Kit, at: Spot, file = ADAM.file): Promise<Human & { apron: Apron }> {
  const [h, cut] = await Promise.all([human(kit, 'adam', at, file, ADAM.fits, ADAM.walks), fetch(ADAM.cut).then((r) => { if (!r.ok) throw new Error(`${ADAM.cut}: ${r.status}`); return r.json(); })]), A = new Apron(h.body.o, h.bones, cut), hip = new THREE.Vector3(), was = new THREE.Vector3(1e9, 0, 0);
  /* the hide lies on his lap: his hands lie on it */ h.onLap = 0.05;
  h.dress = (dt) => {
    A.from = h.away; A.floor = h.floor; hip.setFromMatrixPosition(h.bones.pelvis.matrixWorld); /* put somewhere else, or from standing to sitting in one picture: nobody moves his hips faster than this */ if (was.distanceTo(hip) > Math.max(0.12, dt * 5)) A.reset(); was.copy(hip);
    /* on a chair nothing hangs through the seat: it is as high as the chair he was recorded on */ const seat = h.seated; if (seat === null) A.seat = null; else { const f = h.dir(0, 0, 1).multiplyScalar(0.03); A.seat = { box: new THREE.Box3(new THREE.Vector3(hip.x + f.x - 0.2, h.floor, hip.z + f.z - 0.2), new THREE.Vector3(hip.x + f.x + 0.2, h.floor + seat, hip.z + f.z + 0.2)) }; }
    A.step(dt);
  };
  h.over1 = () => (h.seated === null ? A.net : null);
  return Object.assign(h, { apron: A });
}
