import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn } from '../next/cine';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { boxOf, loaves, without, type Lie } from './loaves';
import LIST from './breads.json';
import ROLLS from './rolls.json';
import { chimney, loadRoom, type Room } from './litroom';
import { Shell } from './shell';
import type { Leaves } from './leaves';
import GAPS from './gaps.json';
import { gaps, type Solid, type Solids } from './solids';
import { DEEP } from './deeper';
import { HALF, PAVE, PLACE, wx, wz, Y } from './town';
/* Bram's bakery: in from the street, out to the lane, up two stairs to the roof. Doors open for you as you come. */
/** taken out with the plain loaves: the wooden box with thin ones, the broken bowl with three rolls */
const OLD = [{ lo: [10.29, 0.85, 6.9], hi: [10.71, 1.14, 7.485] }, { lo: [12.48, 0.8955, 7.06], hi: [12.82, 1.0, 7.4] }, /* a coarse tub with its lid on the shelf */ { lo: [10.575, 0.8215, 10.195], hi: [10.94, 1.05, 10.52] }];
const BESIDE = (LIST as Lie[]).find((l) => l.at[0] === 12.249)!.light, /** and a plaited loaf with two rolls where the bowl was */ MORE: Lie[] = [{ kind: 'plait', at: [12.655, 0.895, 7.27], size: [0.36, 0.1, 0.165], along: 's', light: BESIDE }, { kind: 'bun', at: [12.56, 0.895, 7.115], size: [0.095, 0.054, 0.09], along: 's', yaw: 0.4, light: BESIDE }, { kind: 'bun', at: [12.67, 0.895, 7.12], size: [0.092, 0.052, 0.088], along: 's', yaw: 2.5, light: BESIDE }];
/** the basket of rolls, with the light of the wooden box that stood there (bread_light.cjs prints it); the rolls were dropped into it by calculation (rolls.py) */
const IN_BOX = [0.0914, 0.0935, 0.0991, -0.007, -0.0071, -0.0074, 0.0521, 0.0564, 0.0636, 0.0571, 0.0611, 0.0682, 0.0086, 0.0111, 0.0116], SMALL = 0.93, BASKET: Lie = { kind: 'basket', at: [10.503, 0.895, 7.23], size: [0.528 * SMALL, 0.276 * SMALL, 0.42 * SMALL], along: 'w', yaw: Math.PI / 2, light: IN_BOX },
  /** a smaller one on the lowest shelf, half full */ TUB: Lie = { kind: 'basket', at: [10.75, 0.822, 10.36], size: [0.37, 0.194, 0.295], along: 's', yaw: 0.12, light: (LIST as Lie[]).find((l) => l.at[1] === 0.821)!.light };
const filled = (b: Lie, n: number): Lie[] => { const k = b.size[0] / 0.528, c = Math.cos(b.yaw!), s = Math.sin(b.yaw!); return (ROLLS as number[][]).slice(0, n).map(([x, y, z, yaw, p, q]) => ({ kind: 'bun', at: [b.at[0] + (x * c + z * s) * k, b.at[1] + y * k, b.at[2] - (z * c - x * s) * k], size: [0.094 * k, 0.054 * k, 0.09 * k], along: 's', yaw, lean: [p, 0, q], light: b.light })); };
interface Leaf { side?: number; o: THREE.Object3D; axis: THREE.Vector3; open: number; k: number; at: THREE.Vector3; mid: THREE.Vector3; q: THREE.Quaternion }
export class Bakery {
  root = new THREE.Group(); shell!: Shell; leaves: Leaf[] = []; use: Record<string, { verbs: string[]; stand: THREE.Vector3; look: THREE.Vector3 }> = {}; at = new THREE.Vector3(wx((PLACE.bakery[0] + PLACE.bakery[1]) / 2), Y + PAVE, wz(HALF)); gone = false;
  /** they know where he stands */ turns: Leaves | null = null; sound: ((shut: boolean) => void) | null = null; private gaps: Solid[] = []; /** how much of the room's light the street side of the door keeps: it stands as dark as the front round it (only with the far row in real depth) */ private street = { value: new THREE.Vector3(1, 1, 1) }; private room: Room | null = null; constructor(private gl: THREE.WebGLRenderer) { }
  /** a door's outer face belongs to the street */
  private outer(m: THREE.Mesh) { const was = m.material as THREE.Material, own = was.clone(), street = this.street; own.onBeforeCompile = (s, gl) => { was.onBeforeCompile(s, gl); s.uniforms.uStreet = street; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vOuter;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOuter = normal.z;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vOuter; uniform vec3 uStreet;').replace('#include <opaque_fragment>', 'outgoingLight *= mix(vec3(1.0), uStreet, smoothstep(-0.2, 0.3, vOuter));\n#include <opaque_fragment>'); }; own.customProgramCacheKey = () => was.customProgramCacheKey() + ' outer'; m.material = own; }
  /** the baked light follows the hour */ hour(dusk: boolean) { const r = this.room; if (!r) return; r.inside.value = dusk ? 3.4 : 5; r.outside.value = dusk ? 0.42 : 1.35; r.tintOut.value.setRGB(1, dusk ? 0.92 : 1, dusk ? 0.86 : 1); if (dusk) this.street.value.set(0.30, 0.38, 0.50); else this.street.value.set(0.56, 0.58, 0.60); if (dusk) r.tint.value.setRGB(1, 0.78, 0.56); else r.tint.value.setRGB(1, 0.98, 0.92); }
  async load(solids: Solids) {
    const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(this.gl), R = this.room = await loadRoom('foot/bakery/', 'bakery', new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), kt), g = R.root; this.root.position.copy(this.at); this.root.add(g); this.root.updateMatrixWorld(true); const P: number[] = [], v = new THREE.Vector3(), cut: THREE.Object3D[] = [];
    /* the only glass inside is the lamps' */ for (const n of ['glass_ground', 'glass_upper']) { const m = g.getObjectByName(n) as THREE.Mesh | undefined; if (!m?.isMesh) continue; const b = new THREE.Box3().setFromObject(m), z = b.getSize(new THREE.Vector3()); if (z.x < 0.2 && z.z < 0.2) m.material = chimney(b.getCenter(new THREE.Vector3()), z.y); }
    g.traverse((o) => { const m = o as THREE.Mesh, tw = typeof o.userData.tw === 'string' ? JSON.parse(o.userData.tw) : {}; if (tw.stand) this.use[o.name] = { verbs: tw.verbs, stand: new THREE.Vector3(...tw.stand as [number, number, number]).add(this.at), look: new THREE.Vector3(...tw.look as [number, number, number]).add(this.at) }; if (o.name.startsWith('col_')) cut.push(o); if (tw.joint === 'hinge') { const at = o.getWorldPosition(new THREE.Vector3()), b = new THREE.Box3().setFromObject(o); this.leaves.push({ o, axis: new THREE.Vector3(...tw.axis as [number, number, number]), open: tw.open_deg * Math.PI / 180, k: 0, at, mid: b.getCenter(new THREE.Vector3()), q: o.quaternion.clone() }); }  });
    if (DEEP.far) g.traverse((o) => { /* its new front is a piece of the street (tools/game/walkstreet/bram.py): the old one, from a hand before the wall to the glass, is left out */ const m = o as THREE.Mesh; if (o.name === 'door_street_leaf' && m.isMesh) this.outer(m); if (!/^(shell|thing)_outside/.test(o.name) || !m.isMesh || !m.geometry.index) return; const p = m.geometry.getAttribute('position'), I = m.geometry.index, keep: number[] = [], old = (i: number) => { const out = v.fromBufferAttribute(p, I.getX(i)).applyMatrix4(m.matrixWorld).z - this.at.z; return out > -0.181 && out < 0.35; }; for (let i = 0; i < I.count; i += 3) if (!(old(i) && old(i + 1) && old(i + 2))) keep.push(I.getX(i), I.getX(i + 1), I.getX(i + 2)); m.geometry.setIndex(keep); });
    for (const c of cut) { c.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const p = m.geometry.getAttribute('position'), I = m.geometry.index, n = I ? I.count : p.count; for (let i = 0; i < n; i++) { v.fromBufferAttribute(p, I ? I.getX(i) : i).applyMatrix4(m.matrixWorld); P.push(v.x, v.y, v.z); } }); c.parent!.remove(c); }
    this.broom(g); if (!new URLSearchParams(location.search).has('oldbread')) await this.bread(g, kt); kt.dispose(); this.shell = new Shell(P); solids.shells.push(this.shell); this.gaps = gaps(solids, GAPS.b, Y, (s, w) => ({ x: wx(s), z: wz(w) })); airOn(this.root);
  }
  /** real loaves where plain ones were baked into the room */
  private async bread(g: THREE.Object3D, kt: KTX2Loader) {
    const m = g.getObjectByName('thing_ground') as THREE.Mesh | undefined, R = this.room!; if (!m?.isMesh) return; without(m, [...(LIST as Lie[]).map(boxOf), ...OLD], (x) => x - wx(0), (z) => wz(0) - z);
    const L = await loaves('breads', [...(LIST as Lie[]), ...MORE, ...filled(BASKET, 99)], kt, R.inside, R.tint, (a) => new THREE.Vector3(wx(a[0]), a[1], wz(a[2]))); L.position.copy(this.at).negate(); this.root.add(L); const B = await loaves('cloths', [BASKET, TUB], kt, R.inside, R.tint, (a) => new THREE.Vector3(wx(a[0]), a[1], wz(a[2]))); B.position.copy(L.position); this.root.add(B);
  }
  /** his broom leaned away from the wall into the room: turned half round and set against it */
  private broom(g: THREE.Object3D) { const m = g.getObjectByName('thing_ground') as THREE.Mesh | undefined; if (!m?.isMesh) return; const p = m.geometry.getAttribute('position'), n = m.geometry.getAttribute('normal'), v = new THREE.Vector3(), cx = wx(15.795), cz = wz(11.7), back = m.matrixWorld.clone().invert(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); if (v.x < wx(15.55) || v.x > wx(15.84) || Math.abs(v.z - cz) > 0.2 || v.y < Y + 0.25 || v.y > Y + 1.75) continue; v.set(2 * cx - v.x, v.y, 2 * cz - v.z).applyMatrix4(back); p.setXYZ(i, v.x, v.y, v.z); if (n) n.setXYZ(i, -n.getX(i), n.getY(i), -n.getZ(i)); } p.needsUpdate = true; if (n) n.needsUpdate = true; }
  /** day 5: grass, and more light */
  vanish(on: boolean) { this.gone = this.shell.off = on; for (const s of this.gaps) s.off = on; this.root.visible = !on; }
  update(dt: number, p: THREE.Vector3) { for (const l of this.leaves) { if (!l.o.name.startsWith('door')) continue; const L = this.turns, turn = (k: number, side = l.side ?? 1) => l.q.clone().multiply(new THREE.Quaternion().setFromAxisAngle(l.axis, side * l.open * k * k * (3 - 2 * k))); let to: number;
    if (L) { l.side ??= L.side(l.o, (q) => turn(0.6, q)); to = L.drive(l.o, dt, l.k, turn, (shut) => this.sound?.(shut)); } else { const want = Math.hypot(p.x - l.mid.x, p.z - l.mid.z) < 1.7 && Math.abs(p.y + 1 - l.mid.y) < 1.4 ? 1 : 0; to = l.k + Math.sign(want - l.k) * Math.min(Math.abs(want - l.k), dt * 1.8); }
    if (to === l.k) continue; l.k = to; l.o.quaternion.copy(turn(to)); L?.moved(l.o, to > 0.04); } }
}
