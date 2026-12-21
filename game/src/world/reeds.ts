import * as THREE from 'three';
import type { Terrain } from './terrain';
import { windMaterial } from './scatter';
import { url } from '../assets';

// Common reed (Phragmites) along the river margins: stands in shallow water (<0.4 m) and on the bank lip up to ~0.6 m
// above the water, in patchy beds, 1.6-2.4 m tall, purple-brown plumes. Each stem clump is two crossed cards from the
// plants pipeline's reed atlas (GPU leafgen photos re-cut on CPU, nature branch ld250h; 4 cells = 4 instanced draws),
// swaying in the shared wind (tall and soft, so they move most). Placed per 1 m world cell from a hash, kept to ~60 m
// (phones ~40 m) around the walker.
const hash = (a: number, b: number, c: number) => {
  let h = (Math.imul(a | 0, 0x27d4eb2d) ^ Math.imul(b | 0, 0x165667b1) ^ Math.imul(c | 0, 0x9e3779b1)) >>> 0;
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b) >>> 0; h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35) >>> 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

export class Reeds {
  /** circles kept free of reeds (a trampled ford) */
  clear: { x: number; z: number; r: number }[] = [];
  group = new THREE.Group(); private meshes: THREE.InstancedMesh[] = []; private last = new THREE.Vector3(1e9, 0, 0); private R: number;
  private constructor(private terrain: Terrain, quality: number, tex: THREE.Texture) {
    this.R = 40 + 20 * Math.min(1, quality);
    const base = new THREE.MeshStandardMaterial({ map: tex, color: new THREE.Color(0.62, 0.66, 0.5), alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.75 })   // flat-lay photos are lit flat and bright; a standing bed shades itself and its plumes read brown, not lilac;
    const mat = windMaterial(base, true, { h: 2.0, amp: 0.16, flutter: 0.02 });
    const cap = Math.ceil(Math.PI * this.R * this.R * 0.6);
    for (let c = 0; c < 4; c++) {
      const u0 = (c % 2) * 0.5, v0 = c < 2 ? 0.5 : 0;   // cells: 0 top-left, 1 top-right, 2 bottom-left, 3 bottom-right (uv y up)
      const pos: number[] = [], uv: number[] = [], nrm: number[] = [], idx: number[] = [];
      for (let k = 0; k < 2; k++) {   // two crossed cards, 1 m wide x 2 m tall (the plume is compact in the photos; real Phragmites plumes are longer)
        const a = k * Math.PI / 2 + 0.3, cx = Math.cos(a) * 0.5, cz = Math.sin(a) * 0.5, b = pos.length / 3;
        pos.push(-cx, 0, -cz, cx, 0, cz, cx, 2, cz, -cx, 2, -cz); uv.push(u0, v0, u0 + 0.5, v0, u0 + 0.5, v0 + 0.5, u0, v0 + 0.5);
        for (let i = 0; i < 4; i++) nrm.push(0, 1, 0); idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
      }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
      g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3)); g.setIndex(idx);
      const im = new THREE.InstancedMesh(g, mat, cap); im.count = 0; im.frustumCulled = false; im.castShadow = quality >= 0.5; im.receiveShadow = true; im.name = 'reeds' + c;
      im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.meshes.push(im); this.group.add(im);
    }
  }
  static async load(terrain: Terrain, quality = 1) {
    const tex = await new THREE.TextureLoader().loadAsync(url('scatter/reed_atlas.webp')); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    return new Reeds(terrain, quality, tex);
  }
  private nearWater(x: number, z: number) {
    const T = this.terrain; let w = -Infinity;
    for (const [dx, dz] of [[0, 0], [2, 0], [-2, 0], [0, 2], [0, -2]]) w = Math.max(w, T.waterAt(x + dx, z + dz));
    return w;
  }
  update(cam: THREE.Vector3) {
    if (cam.distanceTo(this.last) < 4) return; this.last.copy(cam);
    const T = this.terrain, R = this.R, m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new THREE.Vector3(), p = new THREE.Vector3();
    const n = [0, 0, 0, 0];
    for (let cz = Math.floor(cam.z - R); cz < cam.z + R; cz++) for (let cx = Math.floor(cam.x - R); cx < cam.x + R; cx++) {
      if ((cx + 0.5 - cam.x) ** 2 + (cz + 0.5 - cam.z) ** 2 > R * R) continue;
      const w = this.nearWater(cx + 0.5, cz + 0.5); if (w === -Infinity) continue;
      if (this.clear.length && this.clear.some((c) => Math.hypot(cx + 0.5 - c.x, cz + 0.5 - c.z) < c.r)) continue;
      const d = w - T.heightAt(cx + 0.5, cz + 0.5); if (d > 0.4 || d < -0.6) continue;
      const bed = hash(cx >> 4, cz >> 4, 77); if (bed < 0.25) continue;   // reeds grow in beds, with open margins between
      const k = Math.floor(9 * bed * bed + hash(cx, cz, 3));
      for (let i = 0; i < k; i++) {
        const x = cx + hash(cx, cz, i * 4 + 1), z = cz + hash(cx, cz, i * 4 + 2), c = Math.floor(hash(cx, cz, i * 4 + 3) * 4) & 3; if (n[c] >= this.meshes[c].instanceMatrix.count) continue;
        const hgt = 0.8 + 0.4 * hash(cx, cz, i * 4 + 4);
        e.set((hash(cx, cz, i + 9) - 0.5) * 0.12, hash(cx, cz, i + 8) * Math.PI * 2, (hash(cx, cz, i + 7) - 0.5) * 0.12); q.setFromEuler(e);
        m.compose(p.set(x, T.heightAt(x, z) - 0.05, z), q, s.set(0.9 + 0.3 * hash(cx, cz, i + 6), hgt, 0.9 + 0.3 * hash(cx, cz, i + 6))); this.meshes[c].setMatrixAt(n[c]++, m);
      }
    }
    this.meshes.forEach((im, i) => { im.count = n[i]; im.instanceMatrix.needsUpdate = true; });
  }
}
