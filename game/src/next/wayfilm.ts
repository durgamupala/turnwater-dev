import * as THREE from 'three';
import type { Plate } from './gunplate';
import { openPicture, readFilm } from './walkout';

/* The run from one barricade to the next (advance.ts), drawn picture by picture along the eye's own path (lab/gunfights/place/way.py). Fourteen pictures a second are enough: each carries its
   depth, so between two of them the plate moves the nearer one to where the eye is now (uMove in gunplate.ts), and the living men stand in it. */
interface Pose { /** along the run, 0 to 1 */ u: number; /** the eye and what it looks at, metres along the whole street */ e: [number, number, number]; l: [number, number, number] }
interface Head { asp: number; fov: number; near: number; far: number; path: Pose[]; len: number[] }
const tex = (f: THREE.MagnificationTextureFilter) => { const t = new THREE.Texture(); t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = f; t.flipY = false; return t; };

export class WayFilm {
  private got = new Map<number, [ImageBitmap, ImageBitmap] | null>(); private shown = -1; private C = tex(THREE.LinearFilter); private Z = tex(/* blended, or every edge is a staircase */ THREE.LinearFilter); private half = new THREE.DataTexture(new Uint8Array([115, 115, 115, 255]), 1, 1); private kept: THREE.Texture[] | null = null; private gone = false; /** pictures it is late by: the run waits a little (guns.ts) */ behind = 0;
  static async load(name: string, dir = 'next/plate/') { const { head, pics } = await readFilm<Head>(`${dir}${name}.bin`), f = new WayFilm(head, pics); f.ahead(0); await f.first; return f; }
  private first: Promise<void>; private ready1!: () => void;
  constructor(private head: Head, private pics: Blob[]) { this.half.needsUpdate = true; this.first = new Promise((ok) => { this.ready1 = ok; }); }
  /** opens the next few pictures before they are due */
  private ahead(k: number) { for (let i = k; i < Math.min(this.head.path.length, k + 9); i++) if (!this.got.has(i)) { this.got.set(i, null); void Promise.all([openPicture(this.pics[i * 2]), openPicture(this.pics[i * 2 + 1])]).then((b) => { if (this.gone) { b[0].close(); b[1].close(); return; } this.got.set(i, b); if (!i) this.ready1(); }); } }
  /** the street at u of the run, on this plate, while you have gained `ground` metres */
  show(p: Plate, u: number, ground: number, /** the still pictures at both ends, and the sharpness of the screen: its height in points over the view's slope */ from: Plate | null = null, to: Plate | null = null, px = 1) {
    const { path, asp, fov } = this.head, U = p.mat.uniforms; let want = Math.min(path.length - 1, Math.round(u * (path.length - 1))); const due = want; while (want > this.shown && !this.got.get(want)) want--; this.behind = due - want; if (want < 0) return; /* late: what has gone by is not opened any more */ this.ahead(Math.max(want + 1, due));
    if (want > this.shown) { const b = this.got.get(want)!; for (const [i, o] of this.got) if (i < want && o) { o[0].close(); o[1].close(); this.got.set(i, null); } this.C.image = b[0]; this.Z.image = b[1]; this.C.needsUpdate = this.Z.needsUpdate = true; this.shown = want; }
    if (!this.kept) this.kept = [U.tC.value, U.tZ.value, U.tS.value]; U.tC.value = this.C; U.tZ.value = this.Z; U.tS.value = this.half; const { e, l } = path[this.shown]; p.pose(new THREE.Vector3(e[0], e[1], e[2] - ground), new THREE.Vector3(l[0], l[1], l[2] - ground), fov, asp); U.uMove.value = 1; p.beside(from, to, ground, px); U.uZ.value.set(this.head.near, this.head.far / this.head.near);
  }
  /** gives the plate its own still picture back, and the film's memory to the phone */
  end(p: Plate | null) { this.gone = true; if (p && this.kept) { const U = p.mat.uniforms; [U.tC.value, U.tZ.value, U.tS.value] = this.kept; p.still(); } this.kept = null; for (const o of this.got.values()) if (o) { o[0].close(); o[1].close(); } this.got.clear(); this.C.dispose(); this.Z.dispose(); this.half.dispose(); }
}
