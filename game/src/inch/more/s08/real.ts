import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { Stage } from './stage';
/* Real houses and things in place of boxes, from what the game already has. The hard edges stay those of the boxes; a model is drawn inside them. */
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), files = new Map<string, Promise<THREE.Group>>();
const get = (f: string) => { let p = files.get(f); if (!p) files.set(f, (p = loader.loadAsync(`foot/${f}.glb`).then((g) => g.scene))); return p; };
/** each scene its own copy, so that freeing one takes nothing from the next */
const copy = (s: Stage, src: THREE.Group) => { const o = src.clone(); o.traverse((q) => { const m = q as THREE.Mesh; if (!m.isMesh) return; m.castShadow = m.receiveShadow = true; m.frustumCulled = true; }); void s; return o; };
/** half width, foot, back and front of the houses, m */ const HOUSE: Record<string, [number, number, number, number]> = { a: [4.4, -0.22, -4.02, 4.123], b: [2.98, -0.48, -4.74, 5.323], c: [3.94, -0.14, -4.26, 5.36], d: [5.82, -0.32, -4.74, 4.883], f: [4.516, -0.32, -4.72, 4.783] };
export async function houses(s: Stage) {
  const kinds = Object.keys(HOUSE); let turn = 0; const jobs: Promise<void>[] = [];
  for (const q of s.fronts) { const L = q.z1 - q.z0; let n = Math.max(1, Math.round(L / 8.6)); const each = L / n; for (let i = 0; i < n; i++) { /* the kind whose width fits best, never the same twice running */ const k = kinds.map((c, j) => ({ c, j, e: Math.abs(HOUSE[c][0] * 2 - each) + ((j + turn) % 3) * 0.7 })).sort((a, b) => a.e - b.e)[0].c; turn++; const [w, low, , front] = HOUSE[k]; jobs.push(get('town_house_' + k).then((src) => { const g = new THREE.Group(); g.name = `${q.id}_model${i}`; g.add(copy(s, src)); g.scale.set(each / (w * 2), 1, 1); g.rotation.y = q.side > 0 ? Math.PI / 2 : -Math.PI / 2; g.position.set(q.x - q.side * (front - 0.42), 0.1 - low, q.z0 + (i + 0.5) * each); s.root.add(g); })); } n = 0; }
  await Promise.all(jobs); for (const q of s.fronts) { const box = s.root.getObjectByName(q.id) as THREE.Mesh | undefined; /* the box stays as shadow and edge only */ if (box) { box.scale.set(0.9, 0.97, 1); box.position.x -= q.side * 0.1; box.material = s.mat(0x2a2623); box.visible = false; } for (const o of [...s.root.children]) if (o.name === q.id + '_roof' || o.name.startsWith(q.id + '_front') || o.name === q.id + '_sill') o.visible = false; s.list = s.list.filter((t) => !t.id.startsWith(q.id + '_front')); }
}
/** the model fills the box of what stood there; `turn` about the upright first */
export async function dress(s: Stage, o: THREE.Object3D, file: 'p_cart' | 'p_barrel' | 'p_bench' | 'p_ladder' | 'p_crate', turn = 0) {
  const src = await get(file); const old = o.children.slice(), was = { p: o.position.clone(), q: o.quaternion.clone(), up: o.parent }; o.removeFromParent(); o.position.set(0, 0, 0); o.quaternion.identity(); o.updateMatrixWorld(true); const want = new THREE.Box3().setFromObject(o); const m = new THREE.Group(); m.name = o.name + '_model'; m.add(copy(s, src)); m.rotation.y = turn; m.updateMatrixWorld(true); const has = new THREE.Box3().setFromObject(m), a = want.getSize(new THREE.Vector3()), b = has.getSize(new THREE.Vector3()), k = Math.min(a.x / b.x, a.y / b.y, a.z / b.z) || 1; m.scale.setScalar(file === 'p_barrel' ? Math.max(a.y / b.y, k) : k); m.updateMatrixWorld(true); has.setFromObject(m); m.position.set((want.min.x + want.max.x) / 2 - (has.min.x + has.max.x) / 2, want.min.y - has.min.y, (want.min.z + want.max.z) / 2 - (has.min.z + has.max.z) / 2);
  for (const q of old) q.visible = false; const M = o as THREE.Mesh; if (M.isMesh) { M.geometry = new THREE.BufferGeometry(); } o.add(m); o.position.copy(was.p); o.quaternion.copy(was.q); was.up?.add(o);
}
