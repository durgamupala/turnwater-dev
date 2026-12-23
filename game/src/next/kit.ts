import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { solid } from './geo';

/** The finished rolling stock and crates (made by tools/game/train_kit.mjs): each has a near and a far mesh. Feet or rails at y 0, facing +z. */
export type KitName = 'wagon' | 'gunwagon' | 'crates' | 'engine';
export interface Piece { g: THREE.BufferGeometry; lod: THREE.BufferGeometry; /** a new material, so each can heat and cool by itself */ mat: () => THREE.MeshStandardMaterial }
let kit: Promise<Record<KitName, Piece>> | null = null, tower: Promise<Piece> | null = null, car: Promise<Piece> | null = null;
export const loadKit = () => (kit ??= pieces('next/kit.glb', ['wagon', 'gunwagon', 'crates', 'engine']));
/** the watchtower with its torn root, 205 m with its middle at 0: only the bridge battle needs it */
export const loadTower = () => (tower ??= pieces('next/tower.glb', ['tower']).then((p) => p.tower));
/** the motor wagon that stands about to be thrown: bridge battle only */
export const loadCar = () => (car ??= pieces('next/car.glb', ['car']).then((p) => p.car));
async function pieces<K extends string>(url: string, names: readonly K[]) {
  const s = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url)).scene, out = {} as Record<K, Piece>; s.updateMatrixWorld(true);
  const flat = (me: THREE.Mesh) => { const g = me.geometry.clone(); for (const k of Object.keys(g.attributes)) { const a = g.getAttribute(k); if (a.array instanceof Float32Array && !(a as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute) continue; const n = new Float32Array(a.count * a.itemSize); for (let i = 0; i < a.count; i++) for (let j = 0; j < a.itemSize; j++) n[i * a.itemSize + j] = a.getComponent(i, j); g.setAttribute(k, new THREE.BufferAttribute(n, a.itemSize)); } return g.applyMatrix4(me.matrixWorld); };
  for (const n of names) {
    const near = s.getObjectByName('ds_' + n) as THREE.Mesh, far = s.getObjectByName('ds_' + n + '_lod') as THREE.Mesh, src = near.material as THREE.MeshStandardMaterial;
    out[n] = { g: flat(near), lod: flat(far), mat: () => { const m = solid({ map: src.map, mr: src.roughnessMap, nm: src.normalMap, vertex: !!near.geometry.getAttribute('color'), rough: 1, metal: 1, wear: 0.12 }); if (src.emissiveMap) { m.emissiveMap = src.emissiveMap; m.emissive.setRGB(1, 1, 1); m.emissiveIntensity = 3; } const k = 0.86 + Math.random() * 0.24; m.color.setRGB(k, k * (0.96 + Math.random() * 0.06), k * (0.94 + Math.random() * 0.1)); return m; } };
  }
  return out;
}
