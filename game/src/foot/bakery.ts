import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn } from '../next/cine';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { loadRoom, type Room } from './litroom';
import { Shell } from './shell';
import type { Leaves } from './leaves';
import GAPS from './gaps.json';
import { gaps, type Solid, type Solids } from './solids';
import { HALF, PAVE, PLACE, wx, wz, Y } from './town';
/* Bram's bakery: in from the street, out to the lane, up two stairs to the roof. Doors open for you as you come. */
interface Leaf { side?: number; o: THREE.Object3D; axis: THREE.Vector3; open: number; k: number; at: THREE.Vector3; mid: THREE.Vector3; q: THREE.Quaternion }
export class Bakery {
  root = new THREE.Group(); shell!: Shell; leaves: Leaf[] = []; use: Record<string, { verbs: string[]; stand: THREE.Vector3; look: THREE.Vector3 }> = {}; at = new THREE.Vector3(wx((PLACE.bakery[0] + PLACE.bakery[1]) / 2), Y + PAVE, wz(HALF)); gone = false;
  /** they know where he stands */ turns: Leaves | null = null; private gaps: Solid[] = []; private room: Room | null = null; constructor(private gl: THREE.WebGLRenderer) { }
  /** the baked light follows the hour */ hour(dusk: boolean) { const r = this.room; if (!r) return; r.inside.value = dusk ? 3.4 : 5; r.outside.value = dusk ? 0.42 : 1.35; r.tintOut.value.setRGB(1, dusk ? 0.92 : 1, dusk ? 0.86 : 1); if (dusk) r.tint.value.setRGB(1, 0.78, 0.56); else r.tint.value.setRGB(1, 0.98, 0.92); }
  async load(solids: Solids) {
    const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(this.gl), R = this.room = await loadRoom('foot/bakery/', 'bakery', new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), kt), g = R.root; kt.dispose(); this.root.position.copy(this.at); this.root.add(g); this.root.updateMatrixWorld(true); const P: number[] = [], v = new THREE.Vector3(), cut: THREE.Object3D[] = [];
    g.traverse((o) => { const m = o as THREE.Mesh, tw = typeof o.userData.tw === 'string' ? JSON.parse(o.userData.tw) : {}; if (tw.stand) this.use[o.name] = { verbs: tw.verbs, stand: new THREE.Vector3(...tw.stand as [number, number, number]).add(this.at), look: new THREE.Vector3(...tw.look as [number, number, number]).add(this.at) }; if (o.name.startsWith('col_')) cut.push(o); if (tw.joint === 'hinge') { const at = o.getWorldPosition(new THREE.Vector3()), b = new THREE.Box3().setFromObject(o); this.leaves.push({ o, axis: new THREE.Vector3(...tw.axis as [number, number, number]), open: tw.open_deg * Math.PI / 180, k: 0, at, mid: b.getCenter(new THREE.Vector3()), q: o.quaternion.clone() }); }  });
    for (const c of cut) { c.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const p = m.geometry.getAttribute('position'), I = m.geometry.index, n = I ? I.count : p.count; for (let i = 0; i < n; i++) { v.fromBufferAttribute(p, I ? I.getX(i) : i).applyMatrix4(m.matrixWorld); P.push(v.x, v.y, v.z); } }); c.parent!.remove(c); }
    this.broom(g); this.shell = new Shell(P); solids.shells.push(this.shell); this.gaps = gaps(solids, GAPS.b, Y, (s, w) => ({ x: wx(s), z: wz(w) })); airOn(this.root);
  }
  /** his broom leaned away from the wall into the room: turned half round and set against it */
  private broom(g: THREE.Object3D) { const m = g.getObjectByName('thing_ground') as THREE.Mesh | undefined; if (!m?.isMesh) return; const p = m.geometry.getAttribute('position'), n = m.geometry.getAttribute('normal'), v = new THREE.Vector3(), cx = wx(15.795), cz = wz(11.7), back = m.matrixWorld.clone().invert(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); if (v.x < wx(15.55) || v.x > wx(15.84) || Math.abs(v.z - cz) > 0.2 || v.y < Y + 0.25 || v.y > Y + 1.75) continue; v.set(2 * cx - v.x, v.y, 2 * cz - v.z).applyMatrix4(back); p.setXYZ(i, v.x, v.y, v.z); if (n) n.setXYZ(i, -n.getX(i), n.getY(i), -n.getZ(i)); } p.needsUpdate = true; if (n) n.needsUpdate = true; }
  /** day 5: grass, and more light */
  vanish(on: boolean) { this.gone = this.shell.off = on; for (const s of this.gaps) s.off = on; this.root.visible = !on; }
  update(dt: number, p: THREE.Vector3) { for (const l of this.leaves) { if (!l.o.name.startsWith('door')) continue; let want = Math.hypot(p.x - l.mid.x, p.z - l.mid.z) < 1.7 && Math.abs(p.y + 1 - l.mid.y) < 1.4 && (l.k > 0 || !this.turns || this.turns.ready(l.o, this.turns.speed())) ? 1 : 0; const one = this.turns, push = p.z > l.mid.z; if (one) { /* one way only, away from the street and out to the lane; it stays as he left it */ if (l.k > 0) want = 1; const q = one.unseen(l.o, push, l.k); if (q !== null) { if (q && l.k === 0) l.side = (push ? 1 : -1) * one.away(l.o, (v) => l.q.clone().multiply(new THREE.Quaternion().setFromAxisAngle(l.axis, v * l.open * 0.6))); l.k = q ? 0.999 : 0.001; want = q; } } if (l.k === want) continue; const L = this.turns, turn = (k: number, side = l.side ?? 1) => l.q.clone().multiply(new THREE.Quaternion().setFromAxisAngle(l.axis, side * l.open * k * k * (3 - 2 * k))); if (L && l.k === 0) l.side = L.away(l.o, (q) => turn(0.6, q)); const to = l.k + Math.sign(want - l.k) * Math.min(Math.abs(want - l.k), dt * 1.8); if (L && !L.free(l.o, turn(to))) continue; l.k = to; l.o.quaternion.copy(turn(to)); L?.moved(l.o, to > 0.04); } }
}
