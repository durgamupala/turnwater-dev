import * as THREE from 'three';
import { JOINTS } from '../../foot/motion';
import type { Playing } from '../../foot/woman';
import type { Take } from '../../foot/take';
/* Movements already fitted to one body. Fitting (foot/take.ts) takes 2 to 7 s for each movement: that is done beforehand on our machine (lab/inch_moves/bake.cjs), and the phone reads the result.
   File: length of the head, head (JSON), then for every picture 22 turns (Int16), hips x y z and way x z heading (Float32), and six bytes: palm l r, heel of the hand l r, foot down l r. */
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), clamp = THREE.MathUtils.clamp, K = 22, BYTES = 6;
export interface Clip { name: string; at: number; n: number; chair?: { x: number; z: number; yaw: number; y: number } }
interface Head { fps: number; n: number; body: string; clips: Clip[] }
export function pack(body: string, takes: Take[]): ArrayBuffer {
  let n = 0; const clips: Clip[] = takes.map((t) => { const c: Clip = { name: t.name, at: n, n: t.n }; if (t.chair) c.chair = t.chair; n += t.n; return c; }), text = JSON.stringify({ fps: takes[0].fps, n, body, clips } satisfies Head), head = new TextEncoder().encode(text + ' '.repeat((4 - text.length % 4) % 4)), out = new ArrayBuffer(4 + head.length + n * (K * 8 + 24 + BYTES)); new DataView(out).setUint32(0, head.length, true); new Uint8Array(out, 4, head.length).set(head);
  let o = 4 + head.length; const q = new Int16Array(out, o, n * K * 4); o += n * K * 8; const f = new Float32Array(out, o, n * 6); o += n * 24; const b = new Uint8Array(out, o, n * BYTES);
  takes.forEach((t, c) => { const at = clips[c].at; for (let i = 0; i < t.n * K * 4; i++) q[at * K * 4 + i] = Math.round(clamp(t.q[i], -1, 1) * 32767); for (let i = 0; i < t.n; i++) { for (let k = 0; k < 3; k++) { f[(at + i) * 6 + k] = t.p[i * 3 + k]; f[(at + i) * 6 + 3 + k] = t.way[i * 3 + k]; } b.set([t.palm.l[i] * 255, t.palm.r[i] * 255, (t.heel.l[i] || 0) * 100, (t.heel.r[i] || 0) * 100, t.down.l[i], t.down.r[i]], (at + i) * BYTES); } }); return out;
}
const W4 = [0, 0, 0, 0], weights = (u: number) => { const v = u * u, w = v * u; W4[0] = (-w + 2 * v - u) / 2; W4[1] = (3 * w - 5 * v + 2) / 2; W4[2] = (-3 * w + 4 * v + u) / 2; W4[3] = (w - v) / 2; return W4; };
export class Fits {
  readonly fps: number; readonly clips: Clip[]; readonly body: string; private q: Int16Array; private f: Float32Array; private b: Uint8Array;
  constructor(b: ArrayBuffer) { const l = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, l))) as Head; let o = 4 + l; this.fps = h.fps; this.clips = h.clips; this.body = h.body; this.q = new Int16Array(b, o, h.n * K * 4); o += h.n * K * 8; this.f = new Float32Array(b, o, h.n * 6); o += h.n * 24; this.b = new Uint8Array(b, o, h.n * BYTES); }
  static async read(url: string) { const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`); return new Fits(await r.arrayBuffer()); }
  get(name: string): Fit { const c = this.clips.find((x) => x.name === name); if (!c) throw new Error('no such movement: ' + name); return new Fit(this, c); }
  has(name: string) { return this.clips.some((x) => x.name === name); }
  /** picture i to i + 1, u between them, on a smooth curve through the pictures beside them (i0 to i1 is the whole movement): along straight lines every joint would jerk 30 times a second */
  turn(i: number, u: number, j: number, out: THREE.Quaternion, i0 = i, i1 = i + 1) { const a = this.q, W = weights(u); let x = 0, y = 0, z = 0, w = 0; const m = (i * K + j) * 4; for (let n = 0; n < 4; n++) { const k = (clamp(i + n - 1, i0, i1) * K + j) * 4, s = a[k] * a[m] + a[k + 1] * a[m + 1] + a[k + 2] * a[m + 2] + a[k + 3] * a[m + 3] < 0 ? -W[n] : W[n]; x += a[k] * s; y += a[k + 1] * s; z += a[k + 2] * s; w += a[k + 3] * s; } return out.set(x, y, z, w).normalize(); }
  num(i: number, u: number, k: number, i0 = i, i1 = i + 1) { const W = weights(u); let x = 0; for (let n = 0; n < 4; n++) x += W[n] * this.f[clamp(i + n - 1, i0, i1) * 6 + k]; return x; }
  byte(i: number, k: number) { return this.b[i * BYTES + k]; }
}
/** one fitted movement; can be played by Woman as a Take can */
export class Fit implements Playing {
  readonly name: string; readonly long: number; readonly heel = { l: new Float32Array([2]), r: new Float32Array([3]) };
  constructor(private f: Fits, readonly clip: Clip) { this.name = clip.name; this.long = (clip.n - 1) / f.fps; }
  private at(t: number): [number, number] { const x = clamp(t * this.f.fps, 0, this.clip.n - 1), i = Math.min(this.clip.n - 2, Math.floor(x)); return [this.clip.at + i, x - i]; }
  turn(t: number, j: number, out: THREE.Quaternion) { const [i, u] = this.at(t); return this.f.turn(i, u, j, out, this.clip.at, this.clip.at + this.clip.n - 1); }
  hips(t: number, out: THREE.Vector3) { const [i, u] = this.at(t); const n = (k: number) => this.f.num(i, u, k, this.clip.at, this.clip.at + this.clip.n - 1); return out.set(n(0), n(1), n(2)); }
  way(t: number) { const [i, u] = this.at(t); const n = (k: number) => this.f.num(i, u, k, this.clip.at, this.clip.at + this.clip.n - 1); return { x: n(3), z: n(4), yaw: n(5) }; }
  /** 0 to 1: that hand lies flat on something */ palm(t: number, s: 'l' | 'r') { const [i, u] = this.at(t), k = s === 'l' ? 0 : 1; return (this.f.byte(i, k) * (1 - u) + this.f.byte(i + 1, k) * u) / 255; }
  lift(t: number, s: 'l' | 'r') { const [i, u] = this.at(t), k = s === 'l' ? 2 : 3; return (this.f.byte(i, k) * (1 - u) + this.f.byte(i + 1, k) * u) / 100; }
  /** 1 heel, 2 ball lies on the ground */ down(t: number, s: 'l' | 'r') { const [i, u] = this.at(t); return this.f.byte(u > 0.5 ? i + 1 : i, s === 'l' ? 4 : 5); }
  hand(t: number, s: 'l' | 'r', p?: Float32Array) { return p === this.heel[s] ? this.lift(t, s) : this.palm(t, s); }
  wear(t: number, bones: Record<string, THREE.Object3D>) { const q = Q(); JOINTS.forEach((n, j) => bones[n].quaternion.copy(this.turn(t, j, q))); bones.pelvis.position.copy(this.hips(t, V())); return this.way(t); }
}
