import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { indoor } from '../next/indoor';
import { far } from './weigh';
/* Cloth at home, made 3D from pictures (tools/game/things): an overcoat and a jacket with a scarf on the stand by the door, a striped cushion on the settle. */
type Set3 = { geo: Map<string, THREE.BufferGeometry>; col: THREE.Texture; nor: THREE.Texture };
const DIR = 'foot/things/', V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), sets = new Map<string, Promise<Set3>>();
/** a packed set: its shapes by name (coat_near, coat_mid, …) with real sizes, foot at 0, and its two pictures */
export function thingSet(name: string, kt: KTX2Loader): Promise<Set3> {
  const make = async (): Promise<Set3> => {
    const tex = async (f: string, srgb: boolean) => { const t = await kt.loadAsync(DIR + f); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = 4; return t; };
    const [g, col, nor] = await Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`${DIR}${name}.glb`), tex(`${name}_col.ktx2`, true), tex(`${name}_nor.ktx2`, false)]), geo = new Map<string, THREE.BufferGeometry>();
    g.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; /* unpacked: packed numbers need their node's stretch */ m.updateWorldMatrix(true, false); const q = m.geometry, P = q.getAttribute('position'), a = new Float32Array(P.count * 3), v = V(); for (let i = 0; i < P.count; i++) v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld).toArray(a, i * 3); q.setAttribute('position', new THREE.BufferAttribute(a, 3)); q.boundingBox = q.boundingSphere = null; geo.set(m.name, q); });
    return { geo, col, nor };
  }; let s = sets.get(name); if (!s) sets.set(name, s = make()); return s;
}
/** a thing in its three versions; the finest is drawn close by */
function put(s: Set3, kind: string, mat: THREE.Material, root: THREE.Object3D, p: THREE.Vector3, q: THREE.Quaternion) {
  const at = [2.2, 6]; ['near', 'mid', 'far'].forEach((lod, i) => { const m = new THREE.Mesh(s.geo.get(`${kind}_${lod}`)!, mat); m.name = `${kind}_${lod}`; m.position.copy(p); m.quaternion.copy(q); m.castShadow = m.receiveShadow = true; root.add(m); m.geometry.computeBoundingSphere(); far(m, { from: i ? at[i - 1] : -1, to: at[i] ?? 1e9 }); });
}
/** `stand`, `settle` = the furniture (middle of its foot) in the house's own frame */
/** He takes the other coat from the stand, and his own hangs there instead: the same cut, brown wool for blue. */
export class Wardrobe {
  worn: 'blue' | 'brown' = 'blue'; busy = false; private coat: THREE.MeshStandardMaterial | null = null; at = V();
  constructor(private wool: { value: THREE.Vector3 }) { }
  take(root: THREE.Object3D, stand: THREE.Object3D) { stand.getWorldPosition(this.at); root.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (m?.name === 'cloth of the coat') this.coat = m; }); }
  swap() { const b = this.worn = this.worn === 'blue' ? 'brown' : 'blue'; if (b === 'brown') { this.wool.value.set(2.9, 1.95, 1.25); this.coat?.color.setRGB(0.42, 0.72, 2.1); } else { this.wool.value.set(0.72, 0.90, 1.24); this.coat?.color.setRGB(1, 1, 1); } }
}
export async function dressHome(root: THREE.Object3D, stand: THREE.Object3D, settle: THREE.Object3D, kt: KTX2Loader) {
  const s = await thingSet('cloths', kt), mat = indoor(new THREE.MeshStandardMaterial({ map: s.col, normalMap: s.nor, normalScale: new THREE.Vector2(1, -1), roughness: 0.95, side: THREE.DoubleSide })), old = root.getObjectByName('kcloth'); old?.removeFromParent(); /* the drawn coats. The hat hangs on a free peg, tipped, the peg's end inside its crown; the umbrella (a bare grey rod) goes */ const loose: THREE.Object3D[] = []; stand.traverse((o) => { const m = o as THREE.Mesh, n = m.isMesh ? (m.material as THREE.Material).name : ''; if (/^(umbrella canopy|tip metal)/.test(n)) loose.push(m); if (!/^hat felt/.test(n)) return; m.updateWorldMatrix(true, false); const c = stand.getWorldPosition(V()), b = new THREE.Box3().setFromObject(m), h = b.getCenter(V()); h.y = b.min.y; const out = V(Math.sin(-Math.PI / 3), 0, Math.cos(-Math.PI / 3)), axis = out.clone().multiplyScalar(Math.cos(0.8)).setY(Math.sin(0.8)), tip = c.clone().add(out.multiplyScalar(0.165)).add(V(0, 1.80, 0)), T = new THREE.Matrix4().makeTranslation(tip.addScaledVector(axis, -0.036)).multiply(new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), axis))).multiply(new THREE.Matrix4().makeTranslation(-h.x, -h.y, -h.z)); m.applyMatrix4(m.parent!.matrixWorld.clone().invert().multiply(T).multiply(m.parent!.matrixWorld)); }); for (const o of loose) o.removeFromParent(); mat.name = 'cloth'; /* the coat he can take has a colour of its own */ const own = indoor(new THREE.MeshStandardMaterial({ map: s.col, normalMap: s.nor, normalScale: new THREE.Vector2(1, -1), roughness: 0.95, side: THREE.DoubleSide })); own.name = 'cloth of the coat';
  /** hung on one of the stand's pegs: a direction (0 = into the house's z), the height of the peg's hollow */
  const hang = (kind: string, turn: number, y: number, r: number) => { const g = s.geo.get(kind + '_near')!, P = g.getAttribute('position'); g.computeBoundingBox(); const top = g.boundingBox!.max.y, loop = V(); let n = 0; for (let i = 0; i < P.count; i++) if (P.getY(i) > top - 0.035) { loop.add(V(P.getX(i), 0, P.getZ(i))); n++; } loop.divideScalar(n); loop.y = top; const q = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), turn); put(s, kind, kind === 'coat' ? own : mat, root, stand.position.clone().add(V(Math.sin(turn) * r, y, Math.cos(turn) * r)).sub(loop.applyQuaternion(q)), q); };
  hang('coat', -Math.PI * 5 / 6, 1.785, 0.12); hang('jacket', -Math.PI / 12, 1.70, 0.12);
  /* the cushion stands in the settle's corner, on the seat and against the back; its own weight presses it flat a little where it touches */
  const seat = 0.493, back = 0.293, tilt = new THREE.Matrix4().makeRotationY(-0.10).multiply(new THREE.Matrix4().makeRotationZ(Math.PI / 2 - 0.52)), in_ = V(), box = new THREE.Box3(), first = s.geo.get('cushion_near')!.getAttribute('position'); for (let i = 0; i < first.count; i++) box.expandByPoint(in_.fromBufferAttribute(first, i).applyMatrix4(tilt));
  const go = V(back + 0.02 - box.max.x, seat - 0.034 - box.min.y, -0.915 - box.min.z + 0.02); for (const lod of ['near', 'mid', 'far']) { const g = s.geo.get('cushion_' + lod)!, P = g.getAttribute('position') as THREE.BufferAttribute; g.applyMatrix4(tilt); for (let i = 0; i < P.count; i++) { in_.fromBufferAttribute(P, i).add(go); P.setXYZ(i, Math.min(in_.x, back - 0.0005), Math.max(in_.y, seat + 0.0005), in_.z); } g.boundingBox = g.boundingSphere = null; }
  put(s, 'cushion', mat, root, settle.position.clone(), new THREE.Quaternion());
}
