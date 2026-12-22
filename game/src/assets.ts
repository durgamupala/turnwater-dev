import * as THREE from 'three';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { lodScale } from './tier';
import { retexOn, applyRetex } from './retex';
import { surfOn, applySurface } from './surface';
// qa/prop_shot.py GLOSSY_OK (same list as qa/low_spec.py)
const GLOSSY = /flint|chert|obsidian|wax|glaz|glass|wet|water|lacquer|polish|ice|metal|varnish|oil|enamel|gem|leaf|skin|eye|hair/i;

// Only frozen pipeline output can enter the game (owner 10 Dec: game scenes come ONLY from pipeline assets).
// tools/game/freeze.py writes public/freeze/manifest.json from the owner's decisions; anything else is refused.

export interface FrozenItem { status: 'final' | 'prelaunch' | 'postlaunch'; pipeline: string; src: string; file: string; note: string }
export interface Manifest { agole_commit: string; items: Record<string, FrozenItem>; not_loadable: Record<string, { status: string; pipeline: string; why: string }> }

const base = import.meta.env.BASE_URL;
export const url = (p: string) => base + p;

let manifest: Manifest | null = null;
export async function getManifest(): Promise<Manifest> {
  if (!manifest) manifest = await (await fetch(url('freeze/manifest.json'))).json();
  return manifest!;
}

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const cache = new Map<string, Promise<GLTF>>();

export interface Model {
  id: string; item: FrozenItem; root: THREE.Group; gltf: GLTF;
  size: THREE.Vector3; box: THREE.Box3;
  uses: Record<string, THREE.Object3D>;   // use_* empties: where a hand/body goes to use the item (ITEM_CHECKLIST)
  movers: Record<string, THREE.Object3D>; // *_mv_* nodes: doors, hatches, wheels, with their hinge at the pivot
}

// Pipelines export every part three times (name_LOD0/1/2). Join each triple into one THREE.LOD so far things get
// cheaper with no pop the pipeline did not test (LOD distances from the part's size: LOD1 at 12x, LOD2 at 40x).
function joinLods(root: THREE.Object3D) {
  const groups = new Map<THREE.Object3D, Map<string, THREE.Object3D[]>>();
  // switch distances from the whole thing's size, not the part's: a 2 cm lever paddle sized on its own dropped to LOD2
  // at 0.8 m (toaster lever and dial vanished in render-match)
  root.updateMatrixWorld(true); const R = new THREE.Box3().setFromObject(root).getSize(new THREE.Vector3()).length() || 1;
  root.traverse((o) => {
    const m = /^(.*)_LOD([0-2])$/.exec(o.name); if (!m || !o.parent) return;
    const byParent = groups.get(o.parent) ?? new Map(); groups.set(o.parent, byParent);
    const arr = byParent.get(m[1]) ?? []; arr[Number(m[2])] = o; byParent.set(m[1], arr);
  });
  for (const [parent, byName] of groups) for (const [name, lods] of byName) {
    const l0 = lods[0]; if (!l0) continue;
    const lod = new THREE.LOD(); lod.name = name;
    // each level keeps its own node transform (LOD1/2 of a part can carry a different one: the toaster's bread slices)
    lods.forEach((o, i) => { if (!o) return; parent.remove(o); lod.addLevel(o, [0, R * 12, R * 40][i] * lodScale()); });   // lodScale: desktop 4K tier x2
    parent.add(lod);
  }
}

/** `light`: a small copy of the same item under public/ (tools/game/lite_glb.mjs) for scenes that cannot wait for the full file */
export async function loadModel(id: string, light?: string): Promise<Model> {
  const man = await getManifest();
  const item = man.items[id];
  if (!item) throw new Error(`"${id}" is not in the frozen pipeline set (tools/game/freeze.py)`);
  const key = light ?? id; let p = cache.get(key);
  if (!p) { p = loader.loadAsync(url(light ?? 'freeze/' + item.file)); cache.set(key, p); }
  const gltf = await p;
  // SkeletonUtils.clone: a plain clone leaves skinned meshes bound to the cached scene's bones (every rigged animal then
  // drew at the world origin, whatever its root's position)
  const root = (cloneSkinned(gltf.scene) as THREE.Group); root.name = id;
  joinLods(root);
  const uses: Record<string, THREE.Object3D> = {}, movers: Record<string, THREE.Object3D> = {};
  root.traverse((o) => {
    if (o.name.startsWith('use_')) uses[o.name.slice(4)] = o;
    const mv = /_mv_(.+)$/.exec(o.name); if (mv && !/_LOD\d$/.test(o.name)) movers[mv[1]] = o;
    const m = o as THREE.Mesh;
    // skinned bounds are bind-pose (and an armature scale can put them far off): never cull a rigged animal by them
    if ((o as THREE.SkinnedMesh).isSkinnedMesh) o.frustumCulled = false;
    if (m.isMesh) { m.castShadow = m.receiveShadow = true;
      // prop_shot.py caps dielectric specular at SPEC_MAX 0.2 (Blender 'Specular IOR Level'; 0.5 = glTF factor 1) on every
      // subject material whose name is not in its glossy list: the judged sheets carry that cap, so the game does too
      const mats = (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[];
      const capped = mats.map((mt) => {
        if (!mt?.isMeshStandardMaterial || mt.metalness >= 0.5 || mt.metalnessMap || GLOSSY.test(mt.name)) return mt;
        let p = mt as THREE.MeshPhysicalMaterial;
        if (!(mt as THREE.MeshPhysicalMaterial).isMeshPhysicalMaterial) { p = new THREE.MeshPhysicalMaterial(); THREE.MeshStandardMaterial.prototype.copy.call(p, mt); p.defines = { STANDARD: '', PHYSICAL: '' }; p.name = mt.name; }
        p.specularIntensity = Math.min(p.specularIntensity, 0.4); return p;
      });
      m.material = Array.isArray(m.material) ? capped : capped[0];
      // Cycles (the judged sheets) never uses glTF occlusion; three would darken indirect light with it (render-match)
      for (const mt of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) if (mt.aoMap && new URLSearchParams(location.search).get('mao') === '0') { mt.aoMap = null; mt.needsUpdate = true; } }
  });
  root.updateMatrixWorld(true); if (retexOn) await applyRetex(id, root); if (surfOn) await applySurface(id, root);
  // size from the most detailed level only
  const box = new THREE.Box3();
  root.traverse((o) => { if ((o as THREE.Mesh).isMesh) { const lod = o.parent as THREE.LOD; if (lod?.isLOD && lod.levels[0]?.object !== o) return; box.expandByObject(o, true); } });
  return { id, item, root, gltf, size: box.getSize(new THREE.Vector3()), box, uses, movers };
}
