import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { url } from '../assets';
import type { Terrain } from '../world/terrain';

// The riverside megacity of era VI, built only from the frozen e8_highward_tower (PRELAUNCH shell, 28.6 m, 7 floors).
// A city tower is that building stacked 1-6 high at true floor scale (the site paving only on the bottom unit, the roof
// only on the top one), so the skyline is tall without stretching a single texture. Three levels of detail were derived
// offline from the same glb (public/era6/tower_*.glb: small interior fittings dropped, meshopt-simplified to ~30 k,
// ~10 k and ~8.5 k triangles, textures 512/256/128 px). Every unit is an instance; each frame a unit draws at the detail
// its distance from the camera allows. Towers stand on the lowest point of their footprint (no floating corners).
export interface TowerSpot { x: number; z: number; yaw: number; s: number; n: number }
interface Part { geo: THREE.BufferGeometry; mat: THREE.Material; local: THREE.Matrix4; only: 'base' | 'top' | '' }
const H = 28.6, R = 12.5;   // unit height and half-footprint (frozen model's bounds)

async function parts(file: string): Promise<Part[]> {
  const g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url('era6/' + file));
  g.scene.updateMatrixWorld(true); const out: Part[] = [];
  g.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return;
    const mt = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.MeshStandardMaterial;
    const only = /ext_ground|site_path/.test(mt.name) ? 'base' : /tarred_gravel|roof_paver/.test(mt.name) ? 'top' : '';
    out.push({ geo: m.geometry, mat: mt, local: m.matrixWorld.clone(), only }); });
  return out;
}

export class City {
  static force = Number(new URLSearchParams(location.search).get('e6lod') ?? -1);
  group = new THREE.Group(); towers: { x: number; z: number; y: number; r: number; top: number }[] = [];
  private units: { m: THREE.Matrix4; c: THREE.Vector3; base: boolean; top: boolean }[] = [];
  private lods: { parts: Part[]; ims: THREE.InstancedMesh[]; d: number }[] = []; private tmp = new THREE.Matrix4();
  static async load(terrain: Terrain, spots: TowerSpot[], phone: boolean) {
    const c = new City(); const files = await Promise.all(['tower_mid.glb', 'tower_far.glb', 'tower_far2.glb'].map(parts));
    for (const s of spots) {
      const cs = Math.cos(s.yaw), sn = Math.sin(s.yaw); let y = Infinity;
      for (const [dx, dz] of [[0, 0], [-1, -1], [1, -1], [-1, 1], [1, 1], [0, 1], [1, 0], [0, -1], [-1, 0]]) { const lx = dx * R * s.s, lz = dz * R * s.s; y = Math.min(y, terrain.heightAt(s.x + lx * cs + lz * sn, s.z - lx * sn + lz * cs)); }
      y -= 0.4 * s.s; const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), s.yaw), sc = new THREE.Vector3(s.s, s.s, s.s);
      for (let k = 0; k < s.n; k++) { const p = new THREE.Vector3(s.x, y + k * (H - 0.35) * s.s, s.z);
        c.units.push({ m: new THREE.Matrix4().compose(p, q, sc), c: p.clone().add(new THREE.Vector3(0, H * s.s / 2, 0)), base: k === 0, top: k === s.n - 1 }); }
      c.towers.push({ x: s.x, z: s.z, y, r: R * s.s * 1.4, top: y + H * s.s * s.n });
    }
    const n = c.units.length; const dist = phone ? [200, 550, Infinity] : [320, 1300, Infinity];
    files.forEach((ps, li) => { const ims = ps.map((p) => { const im = new THREE.InstancedMesh(p.geo, p.mat, n); im.count = 0; im.castShadow = li === 0 && !phone; im.receiveShadow = true; im.frustumCulled = false;
      im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); c.group.add(im); return im; }); c.lods.push({ parts: ps, ims, d: dist[li] }); });
    return c;
  }
  update(cam: THREE.Vector3) {
    const cnt = this.lods.map((l) => l.ims.map(() => 0));
    for (const u of this.units) {
      const d = u.c.distanceTo(cam); const li = City.force >= 0 ? City.force : this.lods.findIndex((l) => d < l.d); const L = this.lods[li];
      L.parts.forEach((p, i) => { if ((p.only === 'base' && !u.base) || (p.only === 'top' && !u.top)) return; L.ims[i].setMatrixAt(cnt[li][i]++, this.tmp.multiplyMatrices(u.m, p.local)); });
    }
    this.lods.forEach((l, li) => l.ims.forEach((im, i) => { im.count = cnt[li][i]; im.instanceMatrix.needsUpdate = true; }));
  }
  /** keeps a point out of the towers (the jet slides along a wall rather than passing through it) */
  pushOut(p: THREE.Vector3) {
    for (const t of this.towers) { if (p.y > t.top + 2) continue; const dx = p.x - t.x, dz = p.z - t.z, d = Math.hypot(dx, dz);
      if (d < t.r && d > 1e-3) { p.x = t.x + dx / d * t.r; p.z = t.z + dz / d * t.r; return true; } }
    return false;
  }
}
