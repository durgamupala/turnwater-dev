// A plain stand-in for fight/crowd.ts with the same shape: one skinned body per fighter. Correct but slow (tests and
// stills); the crowd thread's instanced bodies replace it on phones.
import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { url } from '../assets';
import { hollowSkin, type HollowU } from './fight';

export type CrowdKind = 'band' | 'echo' | 'hollow' | 'champion';
export type CrowdClip = 'Idle' | 'Walk' | 'Run' | 'Sprint' | 'Chop' | 'HitReact' | 'Stagger' | 'Throw' | 'Fall' | 'GetUp';
/** what the battle needs from a crowd; crowd.ts and this file both fit it */
export interface CrowdApi {
  group: THREE.Object3D;
  add(file: string, kind: CrowdKind): number;
  set(id: number, x: number, z: number, yaw: number, clip: CrowdClip, time: number): void;
  fx(id: number, o: { ice?: number; cut?: number; heat?: number; flash?: number }): void;
  show(id: number, on: boolean): void;
  remove(id: number): void;
  update(camera: THREE.Camera, dt: number, ev: number): void;
}
/** no bodies at all: the rules run without drawing (tools/game/sim_fight.mjs) */
export const noCrowd = (): CrowdApi => { let n = 0; return { group: new THREE.Group(), add: () => ++n, set() { /**/ }, fx() { /**/ }, show() { /**/ }, remove() { /**/ }, update() { /**/ } }; };

const COLD = new THREE.Color(0.35, 0.55, 1), HOT = new THREE.Color(2.4, 0.75, 0.18), GOLD = new THREE.Color(1.9, 1.25, 0.5);
const NAMES: Record<CrowdClip, RegExp> = { Idle: /^Walk_Loop/, Walk: /^Walk_Loop/, Run: /^Run/, Sprint: /^Sprint/, Chop: /^Chop/, HitReact: /^HitReact/, Stagger: /^Stagger/, Throw: /^Throw/, Fall: /^Fall/, GetUp: /^GetUp/ };
const LOOP = /Idle|Walk|Run|Sprint/;
type Body = { root: THREE.Object3D; mixer: THREE.AnimationMixer; acts: Partial<Record<CrowdClip, THREE.AnimationAction>>; cur: CrowdClip | null; u: HollowU | null; heat: number; flash: number };

export class StandInCrowd implements CrowdApi {
  group = new THREE.Group(); private bodies = new Map<number, Body>(); private n = 0; private glbs = new Map<string, GLTF>(); private clips: THREE.AnimationClip[] = [];
  private constructor(private ground: (x: number, z: number) => number) {}
  static async load(files: string[], ground: (x: number, z: number) => number) {
    const c = new StandInCrowd(ground), L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), get = (f: string) => L.loadAsync(url('people/' + (f.includes('/') ? f : 'tribe/' + f)));
    await Promise.all(files.map(async (f) => { c.glbs.set(f, await get(f)); })); const [m, k] = await Promise.all([get('tribe_motion.glb'), get('tribe_combat.glb')]); c.clips = [...m.animations, ...k.animations]; return c;
  }
  add(file: string, kind: CrowdKind) {
    const root = cloneSkinned(this.glbs.get(file)!.scene), hollow = kind === 'hollow' || kind === 'champion', u = kind === 'band' ? null : hollowSkin(root, hollow ? COLD : GOLD, hollow ? 0 : 0.35);
    if (u) u.uCut.value = 0; else root.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = true; m.frustumCulled = false; } }); if (kind === 'champion') root.scale.setScalar(1.45);
    this.group.add(root); this.bodies.set(++this.n, { root, mixer: new THREE.AnimationMixer(root), acts: {}, cur: null, u, heat: 0, flash: 0 }); return this.n;
  }
  set(id: number, x: number, z: number, yaw: number, clip: CrowdClip, time: number) {
    const b = this.bodies.get(id); if (!b) return; b.root.position.set(x, this.ground(x, z), z); b.root.rotation.y = yaw; if (!b.root.visible) return;
    let a = b.acts[clip]; if (!a) { const src = this.clips.find((c) => NAMES[clip].test(c.name))!, c = src.clone(); c.tracks = c.tracks.filter((t) => !/(index|middle|ring|pinky|thumb)_0\d/.test(t.name) && (!/\.(position|scale)$/.test(t.name) || /pelvis\.position$/.test(t.name))); a = b.acts[clip] = b.mixer.clipAction(c); }
    if (b.cur !== clip) { if (b.cur) b.acts[b.cur]!.stop(); a.play(); b.cur = clip; }
    const D = a.getClip().duration; a.time = LOOP.test(clip) ? (clip === 'Idle' ? 0.02 : ((time % D) + D) % D) : Math.max(0, Math.min(D - 1e-3, time)); b.mixer.update(0);
  }
  fx(id: number, o: { ice?: number; cut?: number; heat?: number; flash?: number }) { const b = this.bodies.get(id); if (!b?.u) return; if (o.ice !== undefined) b.u.uIce.value = o.ice; if (o.cut !== undefined) b.u.uCut.value = o.cut; if (o.heat !== undefined) b.heat = o.heat; if (o.flash !== undefined) b.flash = o.flash; }
  show(id: number, on: boolean) { const b = this.bodies.get(id); if (b) b.root.visible = on; }
  remove(id: number) { const b = this.bodies.get(id); if (b) { this.group.remove(b.root); this.bodies.delete(id); } }
  private t = 0;
  update(_c: THREE.Camera, dt: number, ev: number) { this.t += dt; const e = Math.pow(2, -ev); for (const b of this.bodies.values()) { if (!b.u) continue; b.u.uT.value = this.t; b.u.uGlow.value = e; if (b.u.uGhost.value > 0) continue; b.u.uRim.value.copy(COLD).lerp(HOT, b.heat); if (b.flash > 0.3) b.u.uRim.value.setRGB(4, 4, 4); } }
}
