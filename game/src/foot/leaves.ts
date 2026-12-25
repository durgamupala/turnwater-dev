import * as THREE from 'three';
import type { Solid, Solids } from './solids';
/* Door leaves are things too: they open away from whoever comes, stop before they would go through him, and he goes round an open one. */
const A = new THREE.Vector3(), B = new THREE.Vector3(), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3();
interface Kept { end: THREE.Vector3; box: Solid }
export class Leaves {
  /** where he stands */ who: () => { x: number; y: number; z: number } = () => ({ x: 1e6, y: 0, z: 0 }); private all = new Map<THREE.Object3D, Kept>();
  constructor(private solids: Solids) { }
  /** hinge and far edge, in the world, as if it were turned like this */
  private at(o: THREE.Object3D, turn: THREE.Quaternion) { let k = this.all.get(o); if (!k) { const b = new THREE.Box3(), v = new THREE.Vector3(), end = new THREE.Vector3(); o.updateMatrixWorld(true); const inv = o.matrixWorld.clone().invert(); o.traverse((c) => { const m = c as THREE.Mesh; if (!m.isMesh) return; const p = m.geometry.getAttribute('position'), w = inv.clone().multiply(m.matrixWorld); for (let i = 0; i < p.count; i++) b.expandByPoint(v.fromBufferAttribute(p, i).applyMatrix4(w)); }); /* the far edge lies along the longer level side */ const x = Math.abs(b.max.x) > Math.abs(b.min.x) ? b.max.x : b.min.x, y = b.getCenter(v).y, z = Math.abs(b.max.z) > Math.abs(b.min.z) ? b.max.z : b.min.z; if (Math.abs(x) > Math.abs(z)) end.set(x, y, 0); else end.set(0, y, z); this.all.set(o, k = { end, box: { x: 0, z: 0, turn: 0, hx: 0.1, hz: 0.03, y0: 0, y1: 0, thin: true, off: true } }); this.solids.add(k.box); }
    o.parent!.updateWorldMatrix(true, false); M.compose(o.position, turn, S.copy(o.scale)).premultiply(o.parent!.matrixWorld); A.setFromMatrixPosition(M); B.copy(k.end).applyMatrix4(M); return k; }
  private gap(p: { x: number; z: number }) { const dx = B.x - A.x, dz = B.z - A.z, u = Math.max(0, Math.min(1, ((p.x - A.x) * dx + (p.z - A.z) * dz) / (dx * dx + dz * dz))); return Math.hypot(A.x + dx * u - p.x, A.z + dz * u - p.z); }
  /** may the leaf turn like this now? */ free(o: THREE.Object3D, turn: THREE.Quaternion) { this.at(o, turn); return this.gap(this.who()) > 0.33; }
  /** +1 or -1: the way that opens away from him */ away(o: THREE.Object3D, turn: (side: number) => THREE.Quaternion) { this.at(o, turn(1)); const a = this.gap(this.who()); this.at(o, turn(-1)); return a >= this.gap(this.who()) ? 1 : -1; }
  /** after it has turned: what stands in the way now */ moved(o: THREE.Object3D, open: boolean) { const k = this.at(o, Q.copy(o.quaternion)), b = k.box; this.solids.remove(b); b.x = (A.x + B.x) / 2; b.z = (A.z + B.z) / 2; b.hx = Math.max(0.05, Math.hypot(B.x - A.x, B.z - A.z) / 2 - 0.02); b.turn = Math.atan2(-(B.z - A.z), B.x - A.x); b.y0 = A.y - 0.5; b.y1 = A.y + 2.2; b.off = !open; this.solids.add(b); }
}
