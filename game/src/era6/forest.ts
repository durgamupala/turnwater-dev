import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { url } from '../assets';
import { Impostor, type ImpPart } from '../world/impostor';
import type { Terrain } from '../world/terrain';
import type { Sky } from '../look';

// Woods for flying over: the scatter pipeline's own oak and birch (public/scatter), placed from the region's woods cover
// over the whole valley. Seen from a jet, nearly every tree is far: each is an impostor baked at load from its LOD0
// (world/impostor.ts, the same cards the valley uses past 120 m); only trees within ~110 m of the camera draw as the
// real LOD1 tree (casting shadows). ~13 k trees cost ~26 k triangles as cards.
interface Variant { lod0: ImpPart[]; lod1: ImpPart[]; height: number }
function bakeGeo(g: THREE.BufferGeometry, local: THREE.Matrix4) {
  const c = new THREE.BufferGeometry();
  for (const [k, a] of Object.entries(g.attributes)) { const src = a as THREE.BufferAttribute; const out = new Float32Array(src.count * src.itemSize);
    for (let i = 0; i < src.count; i++) for (let j = 0; j < src.itemSize; j++) out[i * src.itemSize + j] = src.getComponent(i, j); c.setAttribute(k, new THREE.BufferAttribute(out, src.itemSize)); }
  if (g.index) c.setIndex(g.index.clone()); c.applyMatrix4(local); return c;
}
async function variants(name: string): Promise<Variant[]> {
  const g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url(`scatter/${name}.glb`)); g.scene.updateMatrixWorld(true);
  const byV = new Map<string, Variant>();
  g.scene.traverse((o) => { const m = /_v(\d+)_LOD([01])$/.exec(o.name); if (!m) return;
    const v = byV.get(m[1]) ?? { lod0: [], lod1: [], height: 0 }; byV.set(m[1], v);
    const p = new THREE.Vector3().setFromMatrixPosition(o.matrixWorld); const back = new THREE.Matrix4().makeTranslation(-p.x, -p.y, -p.z);
    o.traverse((c) => { const mesh = c as THREE.Mesh; if (!mesh.isMesh) return; const geo = bakeGeo(mesh.geometry, new THREE.Matrix4().multiplyMatrices(back, mesh.matrixWorld));
      (m[2] === '0' ? v.lod0 : v.lod1).push({ geo, mat: mesh.material as THREE.Material, local: new THREE.Matrix4() });
      if (m[2] === '0') { geo.computeBoundingBox(); v.height = Math.max(v.height, geo.boundingBox!.max.y); } }); });
  return [...byV.values()].filter((v) => v.lod0.length && v.lod1.length);
}
function hash(x: number, y: number, k: number) { const s = Math.sin(x * 12.9898 + y * 78.233 + k * 37.719) * 43758.5453; return s - Math.floor(s); }

export class Forest {
  group = new THREE.Group(); private vs: Variant[] = []; private imps: Impostor[] = []; private near: THREE.InstancedMesh[][] = [];
  private trees: { m: THREE.Matrix4; v: number; x: number; y: number; z: number }[] = []; private last = new THREE.Vector3(1e9, 0, 0);
  nearDist = 110;
  static async load(renderer: THREE.WebGLRenderer, terrain: Terrain, keepOut: (x: number, z: number) => boolean, phone: boolean) {
    const f = new Forest(); const kinds = await Promise.all(['oak_tree', 'birch_tree'].map((n) => variants(n).catch(() => [] as Variant[])));
    f.vs = kinds.flat(); if (!f.vs.length) return f;
    const H = terrain.half - 20, step = phone ? 15 : 12;
    for (let z = -H; z < H; z += step) for (let x = -H; x < H; x += step) {
      const px = x + (hash(x, z, 1) - 0.5) * step, pz = z + (hash(x, z, 2) - 0.5) * step; const C = terrain.coverAt(px, pz);
      if (hash(px, pz, 3) > C.woods * 1.15 + C.scrub * 0.25) continue;
      if (terrain.waterAt(px, pz) > -Infinity || terrain.normalAt(px, pz).y < 0.8 || keepOut(px, pz)) continue;
      const v = Math.floor(hash(px, pz, 4) * f.vs.length) % f.vs.length; const want = THREE.MathUtils.clamp(C.canopy * 25, 12, 24) * (0.8 + 0.4 * hash(px, pz, 5));
      const s = want / (f.vs[v].height || 15), y = terrain.heightAt(px, pz) - 0.1 * s;
      const m = new THREE.Matrix4().compose(new THREE.Vector3(px, y, pz), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), hash(px, pz, 6) * 6.283), new THREE.Vector3(s, s, s));
      f.trees.push({ m, v, x: px, y: y + want * 0.5, z: pz });
    }
    const per = f.vs.map((_, i) => f.trees.filter((t) => t.v === i).length);
    f.vs.forEach((v, i) => { const imp = Impostor.bake(renderer, v.lod0, per[i] + 4); f.imps.push(imp); f.group.add(imp.mesh);
      f.near.push(v.lod1.map((p) => { const im = new THREE.InstancedMesh(p.geo, p.mat, 160); im.count = 0; im.castShadow = !phone; im.receiveShadow = true; im.frustumCulled = false; im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); f.group.add(im); return im; })); });
    f.nearDist = Number(new URLSearchParams(location.search).get('e6near') ?? 0);   // 0: cards only (one consistent look from the air; the real trees read brighter than their cards)
    return f;
  }
  get count() { return this.trees.length; }
  light(sky: Sky) { for (const p of this.imps) { p.light(sky); (p as any).u.uSkyE.value.multiplyScalar(2); (p as any).u.uSunE.value.multiplyScalar(1.1); } }   // cards seen from a jet are mostly their shaded side: lift the sky term (the real tree gets bounce the card cannot)
  update(cam: THREE.Vector3) {
    if (!this.imps.length || cam.distanceToSquared(this.last) < 64) return; this.last.copy(cam);
    const ci = this.imps.map(() => 0), cn = this.near.map(() => 0); const d2 = this.nearDist * this.nearDist;
    for (const t of this.trees) { const dx = t.x - cam.x, dy = t.y - cam.y, dz = t.z - cam.z;
      if (dx * dx + dy * dy + dz * dz < d2 && cn[t.v] < 160) { const k = cn[t.v]++; for (const im of this.near[t.v]) im.setMatrixAt(k, t.m); }
      else this.imps[t.v].mesh.setMatrixAt(ci[t.v]++, t.m); }
    this.imps.forEach((p, i) => { p.mesh.count = ci[i]; p.mesh.instanceMatrix.needsUpdate = true; });
    this.near.forEach((ims, i) => ims.forEach((im) => { im.count = cn[i]; im.instanceMatrix.needsUpdate = true; }));
  }
}
