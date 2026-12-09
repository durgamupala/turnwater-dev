import * as THREE from 'three';
import { gltf, asset } from './loader';

// Tidewright scans: Poly Haven CC0 photo-scanned rocks, cliffs, logs and plants, decimated and compressed
// (tools/art/scans.py). Each loads as one mesh; the node keeps its dequantising transform, so we wrap, never rescale it.
export type Scan = { mesh: THREE.Mesh; size: THREE.Vector3; center: THREE.Vector3 };
const cache = new Map<string, Promise<Scan>>();
export function scan(name: string): Promise<Scan> {
  if (!cache.has(name)) cache.set(name, gltf().loadAsync(asset(`models/scan/${name}.glb`)).then((gl) => {
    gl.scene.updateMatrixWorld(true);
    let mesh: THREE.Mesh | null = null; gl.scene.traverse((o) => { if (!mesh && (o as THREE.Mesh).isMesh) mesh = o as THREE.Mesh; });
    const m = mesh! as THREE.Mesh;
    const box = new THREE.Box3().setFromObject(m);
    (m.material as THREE.MeshStandardMaterial).envMapIntensity = 1;
    return { mesh: m, size: box.getSize(new THREE.Vector3()), center: box.getCenter(new THREE.Vector3()) };
  }));
  return cache.get(name)!;
}
/** A placeable copy: a group whose origin is the scan's base centre (or its middle, for things that roll). */
export function place(s: Scan, middle = false) {
  const g = new THREE.Group(); const m = s.mesh.clone();
  m.matrixAutoUpdate = false; m.matrix.copy(s.mesh.matrixWorld);
  const inner = new THREE.Group(); inner.add(m); inner.position.set(-s.center.x, middle ? -s.center.y : 0, -s.center.z);
  m.castShadow = m.receiveShadow = true; g.add(inner); return g;
}
/** Many copies as one instanced mesh: matrices are placements; the scan's own node transform is folded in. */
export function instanced(s: Scan, placements: THREE.Matrix4[]) {
  const im = new THREE.InstancedMesh(s.mesh.geometry, s.mesh.material, placements.length);
  const node = new THREE.Matrix4().makeTranslation(-s.center.x, 0, -s.center.z).multiply(s.mesh.matrixWorld);
  placements.forEach((p, i) => im.setMatrixAt(i, p.clone().multiply(node)));
  im.castShadow = im.receiveShadow = true; im.frustumCulled = false; return im;
}
