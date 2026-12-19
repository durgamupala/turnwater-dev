import * as THREE from 'three';
import { loadModel, type Model } from '../assets';
import type { Terrain } from '../world/terrain';

// The frozen silver_birch_fall (nature thread): a stump plus tree_top, whose 'fall' clip swings it about the break at
// 0.5 m. The clip ends with the crown held in the air on flat studio ground, so on the valley the end pose is finished
// here: the top keeps turning about the clip's own hinge axis until its crown rests (crushed) on the real terrain.
export class FallingTree {
  root: THREE.Group; private top: THREE.Object3D | null; private mixer: THREE.AnimationMixer | null = null;
  private act: THREE.AnimationAction | null = null; fallen = false; settled = false;
  private constructor(public m: Model, private terrain: Terrain) {
    this.root = m.root; this.top = m.root.getObjectByName('tree_top') ?? null;
    const clip = m.gltf.animations.find((a) => /fall/i.test(a.name)) ?? m.gltf.animations[0];
    if (clip && this.top) { this.mixer = new THREE.AnimationMixer(m.root); this.act = this.mixer.clipAction(clip); this.act.setLoop(THREE.LoopOnce, 1); this.act.clampWhenFinished = true; }
  }
  /** ?fell: skip straight to the settled pose (shots/tests) */
  skip() { if (!this.act) return; this.fallen = true; this.act.play(); this.mixer!.setTime(this.act.getClip().duration); this.mixer = null; this.settle(); }
  static async load(terrain: Terrain, p: THREE.Vector3, yaw: number) {
    const m = await loadModel('silver_birch_fall'); const t = new FallingTree(m, terrain);
    m.root.position.set(p.x, terrain.heightAt(p.x, p.z) - m.box.min.y - 0.05, p.z); m.root.rotation.y = yaw; return t;
  }
  /** the strike: the trunk breaks and the top goes over */
  fall() { if (this.fallen || !this.act) return; this.fallen = true; this.act.reset().play(); }
  update(dt: number) {
    if (!this.mixer || !this.fallen || this.settled) return; this.mixer.update(dt);
    if (this.act!.time >= this.act!.getClip().duration - 1e-3) { this.mixer = null; this.settle(); }   // the clamped end pose stays on the node
  }
  /** lowest gap between the top's vertices and the ground (sampled, world space) */
  private gap() {
    this.top!.updateWorldMatrix(true, true); let g = Infinity; const v = new THREE.Vector3();
    this.top!.traverse((o) => { const mesh = o as THREE.Mesh; if (!mesh.isMesh) return; const P = mesh.geometry.attributes.position; const step = Math.max(1, Math.floor(P.count / 1500));
      for (let i = 0; i < P.count; i += step) { v.fromBufferAttribute(P, i).applyMatrix4(mesh.matrixWorld); g = Math.min(g, v.y - this.terrain.heightAt(v.x, v.z)); } });
    return g;
  }
  settle() {
    if (!this.top) return; this.settled = true;
    // the clip's hinge axis (parent space) from its end rotation; keep turning the same way until the crown rests
    const q = this.top.quaternion.clone(); const s = Math.sqrt(Math.max(1e-9, 1 - q.w * q.w)); const axis = new THREE.Vector3(q.x / s, q.y / s, q.z / s).normalize();
    const base = q.clone(), step = new THREE.Quaternion(); let lo = -0.35, hi = 0.6;   // radians past the clip's end
    const at = (a: number) => { step.setFromAxisAngle(axis, a); this.top!.quaternion.copy(step).multiply(base); return this.gap(); };
    const REST = -0.5;   // a felled crown crushes: its lowest twigs bend half a metre into the ground line, the trunk comes down
    if (at(0) < REST) hi = 0; else lo = 0;
    for (let i = 0; i < 18; i++) { const mid = (lo + hi) / 2; if (at(mid) > REST) lo = mid; else hi = mid; }
    at(hi);
  }
}
