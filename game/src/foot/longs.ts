import * as THREE from 'three';
import { box, cyl, join, part } from '../next/geo';
import type { Long } from './rules';

/* The two other long guns, as what is different about them. All three have the same wood under the hands, so every way of holding his rifle
   holds these too, his and the soldiers'. Along the gun: z ahead, y up, metres, the lock at 0; `end` = where the barrel ends (his 0.96, theirs 0.86). */
const IRON = 0x24272b, DULL = 0x3a3e43, ROUND = [Math.PI / 2, 0, 0] as [number, number, number];
const one = (g: THREE.BufferGeometry[]) => join(g.map((x) => (x.index ? x.toNonIndexed() : x)));
/** the iron the barrels sit in, its edges worn round */
function lock() { const s = new THREE.Shape([[0.044, -0.008], [0.044, 0.027], [0.03, 0.0295], [-0.026, 0.028], [-0.058, 0.0205], [-0.082, 0.008], [-0.078, -0.004], [-0.03, -0.012]].map(([z, y]) => new THREE.Vector2(z, y))), g = new THREE.ExtrudeGeometry(s, { depth: 0.036, bevelEnabled: true, bevelThickness: 0.005, bevelSize: 0.004, bevelSegments: 3 }); g.translate(0, 0, -0.018); g.rotateY(-Math.PI / 2); return g; }
/** two barrels side by side with a flat rib between them, on a deep iron lock with two hammers */
function twin(end: number) {
  const l = end - 0.045, z = 0.045 + l / 2, two = [-1, 1], blued = 0x1e2126;
  return one([...two.flatMap((s) => [part(cyl(0.0112, 0.0128, l, 14), blued, { p: [s * 0.0126, 0.022, z], r: ROUND }), /* the mouths are dark */ part(new THREE.CircleGeometry(0.0085, 14), 0x020202, { p: [s * 0.0126, 0.022, end + 0.0006] }),
    /* a hammer on each side, and the spur to draw it back by */ part(box(0.007, 0.026, 0.011), DULL, { p: [s * 0.0125, 0.037, -0.05], r: [-0.4, 0, 0] }), part(box(0.009, 0.005, 0.014), DULL, { p: [s * 0.0125, 0.0475, -0.061], r: [0.3, 0, 0] })]),
    part(box(0.007, 0.004, l * 0.985), IRON, { p: [0, 0.0315, z] }), part(new THREE.SphereGeometry(0.0032, 8, 6), 0xa08a50, { p: [0, 0.035, end - 0.02] }),
    part(lock(), DULL)]);
}
/** a tube with a glass at each end, held over the lock by two rings, and the knob that sets it */
function scope() {
  const y = 0.074, tube = (r0: number, r1: number, l: number, z: number, c = IRON) => part(cyl(r0, r1, l, 18), c, { p: [0, y, z], r: ROUND });
  return one([tube(0.0125, 0.0125, 0.25, 0.03), tube(0.0185, 0.0128, 0.05, 0.165), tube(0.0185, 0.0185, 0.035, 0.2), tube(0.0128, 0.0168, 0.035, -0.108), tube(0.0168, 0.0168, 0.022, -0.136),
    ...[-0.035, 0.095].flatMap((z) => [tube(0.0155, 0.0155, 0.016, z, DULL), part(box(0.012, 0.04, 0.014), DULL, { p: [0, 0.045, z] }), part(cyl(0.004, 0.004, 0.012, 8), DULL, { p: [0.0185, y, z], r: [0, 0, Math.PI / 2] })]), part(cyl(0.0085, 0.0085, 0.014, 14), DULL, { p: [0, y + 0.018, 0.03] }),
    part(new THREE.CircleGeometry(0.0165, 18), 0x18222c, { p: [0, y, 0.2182] }), part(new THREE.CircleGeometry(0.0145, 18), 0x10161c, { p: [0, y, -0.1478], r: [0, Math.PI, 0] })]);
}
/** where the front glass is, along the gun */ export const LENS = [0, 0.074, 0.22] as const;
export const extra = (k: Long, end: number) => (k === 'scatter' ? twin(end) : k === 'glass' ? scope() : null);
