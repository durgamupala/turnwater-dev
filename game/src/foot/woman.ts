import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { airOn } from '../next/cine';
import { Eyes, type Sees } from './eyes';
import { breathe, Face } from './face';
import { Mover, recorded, type Recorded } from './motion';
import { idleFingers } from './skinhand';
import { hull, Take, type Body, type Sole } from './take';
/* A grown woman who moves as a real woman was recorded (woman.bin): whole movements, fitted to her own legs (take.ts), eyes that live, fingers at ease. */
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion();
export class Woman {
  readonly o = new THREE.Group(); readonly bones: Record<string, THREE.Object3D> = {}; mover!: Mover; private db!: Recorded; private body!: Body; private takes = new Map<string, Take>(); eyes!: Eyes; private fingers = new Map<THREE.Object3D, [THREE.Quaternion, THREE.Quaternion, THREE.Quaternion]>();
  /** where the movement began, and which way she faced */ from = { x: 0, y: 0, z: 0, yaw: 0 }; now: { take: Take; t: number } | null = null; readonly at = { x: 0, z: 0, yaw: 0 }; readonly skins: THREE.SkinnedMesh[] = [];
  /** 0 fingers at ease, 1 half a fist */ loose = 0.2; private spun: [THREE.Object3D, THREE.Quaternion][] = [];
  async load(file: string, gl: THREE.WebGLRenderer) {
    const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(gl), l = new GLTFLoader().setKTX2Loader(kt).setMeshoptDecoder(MeshoptDecoder), [g, db] = await Promise.all([l.loadAsync(file), recorded('woman.bin')]); kt.dispose(); if (!db) throw new Error('no recordings'); this.db = db; const root = g.scene; this.o.add(root);
    root.traverse((x) => { this.bones[x.name] = x; const m = x as THREE.SkinnedMesh; if (m.isMesh) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; } if (m.isSkinnedMesh) this.skins.push(m); }); airOn(root); this.o.updateMatrixWorld(true);
    for (const [b, [a, e]] of idleFingers((n) => this.bones[n], -0.25)) this.fingers.set(b, [a, e, b.quaternion.clone()]); this.mover = new Mover(db, this.bones, this.o); this.eyes = new Eyes(this.bones.Head, this.bones); this.face = new Face(root); this.level = this.bones.Head.getWorldQuaternion(Q()).invert(); for (const s of ['l', 'r']) { /* flat is when heel and ball are on the floor together, however the figure was made to stand */ const f = this.sole(s), A = this.bones['foot_' + s], B = this.bones['ball_' + s], h = A.localToWorld(f.heel.clone()), t = B.localToWorld(f.toe.clone()), a = Math.atan2(h.y - t.y, Math.hypot(h.x - t.x, h.z - t.z)), X = V().set(t.z - h.z, 0, h.x - t.x).normalize(), q = Q().setFromAxisAngle(X, -a); A.userData.flat = q.clone().multiply(A.getWorldQuaternion(Q())); B.userData.flat = B.getWorldQuaternion(Q()); A.userData.high = V().setFromMatrixPosition(A.matrixWorld).sub(h).applyQuaternion(q).y; A.userData.tilt = a; }
    this.body = { root: this.o, bones: this.bones, soles: { l: this.sole('l'), r: this.sole('r') }, hull: hull(this.o, this.bones, this.skins) }; for (const [s, j] of [['l', 9], ['r', 13]] as const) { const h = this.bones['hand_' + s], y = V().setFromMatrixPosition(h.matrixWorld).y; h.userData.flat = h.getWorldQuaternion(Q()); h.userData.high = y - Math.min(...this.body.hull.get(j)!.map((p) => h.localToWorld(p.clone()).y)); }
  }
  /** the lowest points of a shoe: under heel and ball, and its two ends */
  private sole(s: string): Sole {
    const A = this.bones['foot_' + s], B = this.bones['ball_' + s], a = V().setFromMatrixPosition(A.matrixWorld), b = V().setFromMatrixPosition(B.matrixWorld), go = b.clone().sub(a).setY(0).normalize(), P: THREE.Vector3[] = []; for (const m of this.skins) for (let i = 0; i < m.geometry.getAttribute('position').count; i++) { const v = m.getVertexPosition(i, V()).applyMatrix4(m.matrixWorld); if (v.y < a.y && Math.hypot(v.x - a.x, v.z - a.z) < 0.24 && Math.abs((v.x - a.x) * go.z - (v.z - a.z) * go.x) < 0.07) P.push(v); }
    const f = (v: THREE.Vector3) => (v.x - a.x) * go.x + (v.z - a.z) * go.z, L = b.clone().sub(a).setY(0).length(), low = (p: THREE.Vector3[]) => p.reduce((x, y) => (y.y < x.y ? y : x)).clone(), floor = Math.min(...P.map((p) => p.y)), near = P.filter((p) => p.y < floor + 0.02);
    const end = near.reduce((x, y) => (f(y) < f(x) ? y : x)).clone(), tip = near.reduce((x, y) => (f(y) > f(x) ? y : x)).clone(); return { heel: A.worldToLocal(low(P.filter((p) => Math.abs(f(p)) < 0.03))), end: A.worldToLocal(end), toe: B.worldToLocal(low(P.filter((p) => Math.abs(f(p) - L) < 0.03))), tip: B.worldToLocal(tip) };
  }
  get names() { return this.db.clips.filter((c) => c.kind === 'take').map((c) => c.name); }
  take(name: string) { let t = this.takes.get(name); if (!t) this.takes.set(name, t = new Take(this.db, name, this.mover, this.body)); return t; }
  /** she does this now, from where she stands */
  play(name: string) { this.from.x = this.at.x || this.from.x; this.now = { take: this.take(name), t: 0 }; return this.now.take; }
  put(x: number, y: number, z: number, yaw: number) { Object.assign(this.from, { x, y, z, yaw }); }
  step(dt: number, sees: Partial<Sees> = {}) {
    const n = this.now; if (!n) return; n.t = Math.min(n.take.long, n.t + dt); const w = n.take.wear(n.t, this.bones), f = this.from, c = Math.cos(f.yaw), s = Math.sin(f.yaw); this.at.x = f.x + w.x * c + w.z * s; this.at.z = f.z + w.z * c - w.x * s; this.at.yaw = f.yaw + w.yaw; this.o.position.set(this.at.x, f.y, this.at.z); this.o.rotation.y = this.at.yaw;
    this.o.updateMatrixWorld(true); const spin = (b: THREE.Object3D, q: THREE.Quaternion) => { const P = b.parent!.getWorldQuaternion(Q()); b.quaternion.premultiply(P.clone().invert().multiply(q).multiply(P)); b.updateMatrixWorld(true); };
    /* running and getting up are work: it shows in the face at once, and in the breath for a while after */ if (dt > 0) { const hy = this.bones.pelvis.getWorldPosition(V()).y - f.y, v = Math.hypot(this.at.x - this.was.x, this.at.z - this.was.z) / dt, rise = Math.max(0, (hy - this.was.y) / dt), low = Math.max(0, 1 - hy / (this.mover.leg * 0.85)), jump = v > 9; const work = jump ? 0 : Math.min(1, Math.max(0, v - 1.8) / 2.2 + rise * low * 2.2 + low * 0.15); this.work += (work - this.work) * Math.min(1, dt * (work > this.work ? 6 : 1.5)); this.face.hard += (this.work - this.face.hard) * Math.min(1, dt * (this.work > this.face.hard ? 0.5 : 0.12)); this.face.feels('effort', Math.min(0.9, this.work)); this.was = { x: this.at.x, z: this.at.z, y: hy }; }
    breathe(this.bones, this.face.air, this.face.hard, spin, this.at.yaw); const grip = this.loose + 0.5 * Math.min(1, this.work); const lie = { l: n.take.hand(n.t, 'l'), r: n.take.hand(n.t, 'r') }; for (const [b, [a, e, z]] of this.fingers) { b.quaternion.copy(a).slerp(e, grip); const k = lie[b.name.slice(-1) as 'l' | 'r']; if (k > 0.001) b.quaternion.slerp(z, k); } this.o.updateMatrixWorld(true);
    /* where her head points in the recording is where she looks; her eyes are alive within that */ const z = V().set(0, 0, 1).applyQuaternion(this.bones.Head.getWorldQuaternion(Q()).multiply(this.level)), yaw = Math.atan2(z.x, z.z), eye = this.bones.Head.getWorldPosition(V()).y + 0.09; this.eyes.heads(dt, { x: this.at.x, y: eye - 1.55 - z.y * 5, z: this.at.z, yaw, speed: 0, turn: 0, people: [], ...sees }, 0, spin); this.eyes.balls(dt); this.face.step(dt, { lids: this.eyes.lids, blink: this.eyes.blink }); this.eyes.blink = false;
  }
  face!: Face; /** how hard she works now, 0 to 1 */ work = 0; private was = { x: 0, y: 0, z: 0 }; /** what turns her head bone into the way her face looks */ private level = Q();
}
