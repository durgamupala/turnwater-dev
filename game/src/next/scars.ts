import * as THREE from 'three';
import type { Puffs } from './cine';
/* What a hit leaves on the field: a burnt bowl with a rim of thrown earth, still smoking. They stay until the battle ends,
   the oldest making room. One mesh, laid over the ground it was made on. */
const N = 14, RINGS = 7, SEG = 22, VERTS = (RINGS + 1) * SEG;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export class Scars {
  mesh: THREE.Mesh; private next = 0; private live: { p: THREE.Vector3; r: number; t: number; due: number }[] = []; private pos: THREE.BufferAttribute; private col: THREE.BufferAttribute; private geo = new THREE.BufferGeometry();
  constructor(private on: (x: number, z: number) => number) {
    const g = this.geo; this.pos = new THREE.BufferAttribute(new Float32Array(N * VERTS * 3), 3); this.col = new THREE.BufferAttribute(new Float32Array(N * VERTS * 4), 4); g.setAttribute('position', this.pos); g.setAttribute('color', this.col); const ix: number[] = [];
    for (let k = 0; k < N; k++) for (let r = 0; r < RINGS; r++) for (let s = 0; s < SEG; s++) { const a = k * VERTS + r * SEG + s, b = k * VERTS + r * SEG + (s + 1) % SEG; ix.push(a, b, a + SEG, b, b + SEG, a + SEG); }
    g.setIndex(ix); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(N * VERTS * 3), 3));
    this.mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, transparent: true, depthWrite: false, roughness: 1, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 })); this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.visible = false;
  }
  add(x: number, z: number, r: number) { r *= 1.7;
    const k = this.next++ % N, seed = Math.random() * 99; for (let i = 0; i <= RINGS; i++) for (let s = 0; s < SEG; s++) {
      const a = (s / SEG) * Math.PI * 2, ray = 1 + 0.16 * Math.sin(a * 3 + seed) + 0.12 * Math.sin(a * 7 + seed * 2) + 0.1 * Math.sin(a * 11 + seed * 3), u = i / RINGS, d = u * r * (u > 0.4 ? ray : 1), px = x + Math.cos(a) * d, pz = z + Math.sin(a) * d, rim = Math.exp(-(((u - 0.40) / 0.10) ** 2));
      const v = k * VERTS + i * SEG + s; this.pos.setXYZ(v, px, this.on(px, pz) + 0.04 + rim * r * 0.05 * (0.7 + 0.3 * Math.sin(a * 5 + seed)), pz);
      const e = rim * 0.45; this.col.setXYZW(v, 0.012 + e * 0.085, 0.010 + e * 0.058, 0.009 + e * 0.036, u < 0.5 ? 0.96 : 0.96 * Math.max(0, 1 - (u - 0.5) / 0.5)); }
    this.pos.needsUpdate = this.col.needsUpdate = true; this.geo.computeVertexNormals(); this.mesh.visible = true;
    this.live.push({ p: V(x, this.on(x, z), z), r, t: 0, due: 0.6 }); if (this.live.length > 5) this.live.shift();
  }
  /** the last few keep smoking, thinner as they cool */
  update(dt: number, puffs: Puffs) {
    for (const s of this.live) { s.t += dt; s.due -= dt; if (s.due > 0 || s.t > 26) continue; s.due = 0.30 + s.t * 0.02; const cool = 1 - s.t / 28;
      puffs.add({ p: s.p.clone().add(V((Math.random() - 0.5) * s.r * 0.3, 0.4, (Math.random() - 0.5) * s.r * 0.3)), v: V(0.9 + Math.random() * 0.5, 1.5 + Math.random() * 0.7, 0.2), life: 5.5, size: 0.8 + s.r * 0.12, grow: 2.6, col: new THREE.Color(0.10, 0.085, 0.08), a: 0.62 * cool }); }
  }
  clear() { this.live = []; this.next = 0; this.col.array.fill(0); this.col.needsUpdate = true; this.mesh.visible = false; }
}
