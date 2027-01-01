import * as THREE from 'three';
import { one } from './things';
/* FEWER TRIANGLES WITHOUT ANYBODY NOTICING, for every mission: many small things of one stuff (goods on stalls, baskets, pots) are one single drawing call, each kept twice, finely and plainly made.
   Only those close to the eye are drawn finely; the list of triangles is written anew when somebody comes or goes, which is seldom. They throw no shadow of their own unless told to.
   Make both with the same code: put `detail(0.4, () => ...)` round it, and let the code ask fine(n) for the number of corners. */
type G = THREE.BufferGeometry; let D = 1;
/** everything made inside has so much of its corners */ export function detail<T>(k: number, f: () => T): T { const was = D; D = k; try { return f(); } finally { D = was; } }
export const fine = (n: number, least = 5) => (D === 1 ? n : Math.max(least, Math.round(n * D))), plain = () => D < 1;
export interface Pair { x: number; y: number; z: number; full: G[]; lean: G[] }
export class Two {
  mesh: THREE.Mesh; private at: { x: number; y: number; z: number; f: [number, number]; l: [number, number] }[] = []; private on = ''; private ix: Uint32Array; private wait = 0;
  constructor(list: Pair[], mat: THREE.Material, name: string, /** finely made when nearer than this */ private near = 5.5, private most = 2, cast = false) {
    const all: G[] = []; let n = 0; const add = (l: G[]): [number, number] => { if (!l.length) return [n, 0]; const g = one(l), c = g.getAttribute('position').count; all.push(g); n += c; return [n - c, c]; }; for (const p of list) this.at.push({ x: p.x, y: p.y, z: p.z, f: add(p.full), l: add(p.lean) });
    const g = one(all); this.ix = new Uint32Array(this.at.reduce((a, q) => a + Math.max(q.f[1], q.l[1]), 0)); const i = new THREE.BufferAttribute(this.ix, 1); i.setUsage(THREE.DynamicDrawUsage); g.setIndex(i); g.computeBoundingSphere(); this.mesh = new THREE.Mesh(g, mat); this.mesh.name = name; this.mesh.castShadow = cast; this.mesh.receiveShadow = true; this.fill([]);
  }
  private fill(near: number[]) { let n = 0; this.at.forEach((q, k) => { const [a, c] = near.includes(k) ? q.f : q.l; for (let i = 0; i < c; i++) this.ix[n++] = a + i; }); this.mesh.geometry.index!.needsUpdate = true; this.mesh.geometry.setDrawRange(0, n); }
  update(dt: number, c: { x: number; y: number; z: number }, zoom = 1) { if ((this.wait -= dt) > 0) return; this.wait = 0.2; const l = this.at.map((q, k) => [Math.hypot(q.x - c.x, q.y - c.y, q.z - c.z), k]).filter(([d, k]) => d < this.near * zoom * (this.on.split(',').includes(String(k)) ? 1.15 : 1)).sort((a, b) => a[0] - b[0]).slice(0, this.most).map((q) => q[1]).sort((a, b) => a - b), s = l.join(); if (s === this.on) return; this.on = s; this.fill(l); }
}
/** a shape made lighter by lab/first/lighter.mjs: wears the stuff of the full one */ export async function small(url: string): Promise<THREE.BufferGeometry> { const d = await (await fetch(url)).arrayBuffer(), [v, n] = new Uint32Array(d, 0, 2), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(d, 8, v * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(d, 8 + v * 12, v * 3), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(d, 8 + v * 24, v * 2), 2)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(d, 8 + v * 32, n), 1)); return g; }
