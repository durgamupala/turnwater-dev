import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
/* THE WHITE ENGINE OF S15, with its tender (model "BR 01 german steam locomotive" by tomm8, CC BY 4.0, turned white; see the credits). One model, cut in two between tender and cab, because each leans over the edge by itself. */
export interface Engine { engine: THREE.Group; tender: THREE.Group; free: () => void }
/** both halves in the train's own metres: x across, y from the top of the rails, z along the line. `cutZ` = where the tender ends */
export async function whiteEngine(midZ: number, foot: number, cutZ: number): Promise<Engine> {
  const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('inch/more/white_engine.glb'), engine = new THREE.Group(), tender = new THREE.Group(), gone: { dispose: () => void }[] = []; scene.updateMatrixWorld(true);
  scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const mat = m.material as THREE.MeshStandardMaterial; mat.userData.noskin = true; gone.push(mat); for (const t of [mat.map, mat.normalMap, mat.roughnessMap, mat.metalnessMap, mat.aoMap, mat.emissiveMap]) if (t) gone.push(t);
    /* whole numbers become metres once, so that both halves lie where they belong */ const q = m.geometry, P = q.getAttribute('position'), N = q.getAttribute('normal'), v = new THREE.Vector3(), at = new Float32Array(P.count * 3), no = new Float32Array(P.count * 3), turn = new THREE.Matrix3().getNormalMatrix(m.matrixWorld); for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld); at.set([v.x, v.y + foot, v.z + midZ], i * 3); v.fromBufferAttribute(N, i).applyMatrix3(turn).normalize(); no.set([v.x, v.y, v.z], i * 3); }
    const I = q.index!, half: [number[], number[]] = [[], []]; for (let i = 0; i < I.count; i += 3) { const a = I.getX(i), b = I.getX(i + 1), c = I.getX(i + 2); half[/kohle|^cole$/.test(mat.name) || mat.name === 'rader' && (at[a * 3 + 2] + at[b * 3 + 2] + at[c * 3 + 2]) / 3 < cutZ ? 1 : 0].push(a, b, c); }
    half.forEach((l, k) => { if (!l.length) return; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(at, 3)); g.setAttribute('normal', new THREE.BufferAttribute(no, 3)); for (const n of ['uv', 'uv1'] as const) { const u = q.getAttribute(n); if (u) g.setAttribute(n, u); } g.setIndex(l); gone.push(g); const w = new THREE.Mesh(g, mat); w.name = (k ? 'far_tender_' : 'far_engine_') + mat.name; w.castShadow = l.length > 600; w.receiveShadow = true; (k ? tender : engine).add(w); }); });
  return { engine, tender, free: () => { for (const d of gone) d.dispose(); } };
}
