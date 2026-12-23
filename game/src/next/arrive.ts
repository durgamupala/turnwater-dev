import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn, hookAir, type Puffs } from './cine';
import type { Crowd } from './crowd';
import { flagCloth, wave } from './fields';
import { seeded } from './cine';
import type { Stage } from './stage';
import { build, ground, on, V } from './town';
import type { Site } from './worldsave';

/* DAY 2 begins in the cab. The armoured train your people took stands at your own station; you open the throttle and ride it
   down the line, between your own houses and out through the town wall, to the edge of the gorge. The camera then rises out of
   the cab into the place the bridge battle is played from: one shot, one world, no cut. */
const EYE = V(2.55, 2.98, 0.16), ORIGIN = V(3.95, 0, -1.45), /** at the platform */ FROM = 236, /** at the edge of the gorge */ TO = 47, TOP = 27, ACC = 5.5, BRAKE = 8.5, RISE = 1.9;
const soft = (k: number) => { const t = Math.min(1, Math.max(0, k)); return t * t * (3 - 2 * t); };
export class Arrival {
  on = false; /** it stands at the platform until the throttle is touched */ waiting = true; t = 0; private z = FROM; private v = 0; private up = 0; private chuff = 0; private root = new THREE.Group(); private train = new THREE.Group(); private folk: { id: number; x: number; z: number; a: number; walk: boolean }[] = []; private loco = new THREE.Group(); private lamp = 0;
  /** who waits at the bridge, once you know the train is yours */ news: [string, string] | null = null;
  constructor(private st: Stage, private crowd: Crowd, private puffs: Puffs, private built: Site[]) {}
  async load() {
    const s = this.root, tl = new THREE.TextureLoader(); s.add(ground(tl)); for (const k of new Set<Site>(['town', 'wall', 'rail', ...this.built])) s.add(build(k)); for (const x of [-8, 8]) { const f = flagCloth(5.4, 3.6, 0); f.position.set(x + 2.7, on(x, 64) + 18.5, 64); s.add(f); }
    const g = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('next/home/era4_locomotive.glb')).scene; g.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.castShadow = false; if (m.isMesh) for (const q of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) { if (/glass/.test(q.name)) { m.visible = false; continue; } /* real glass would draw the whole town twice */ hookAir(q); if (/lacquer/.test(q.name)) q.color.setRGB(0.50, 0.30, 0.36); /* the same engine under grey war paint */ } }); g.position.copy(ORIGIN).negate(); this.loco.add(g); this.loco.rotation.y = Math.PI / 2; /* its nose towards the bridge */ this.train.add(this.loco); s.add(this.train);
    airOn(s); const R = seeded(9), C = [0xd8c8a8, 0xc05a3c, 0x5f8fa8, 0xd09a4a, 0x8aa06a, 0xb8a0b0, 0x9a4a4a]; for (let i = 0; i < 90; i++) { const sd = i % 2 ? 1 : -1; this.folk.push({ id: this.crowd.add('civilian', { coat: C[i % C.length], gear: 0x8a6a4a }), x: sd * (7.5 + R() * R() * 9), z: 76 + R() * 118, a: sd > 0 ? -Math.PI / 2 : Math.PI / 2, walk: R() < 0.25 }); }
    this.st.scene.add(s); s.visible = false; this.place();
  }
  private place() { const y = on(0, this.z) + 0.55, y2 = on(0, this.z - 6) + 0.55; this.train.position.set(0, y, this.z); this.train.rotation.x = Math.atan2(y2 - y, 6) * 0.7; this.train.updateMatrixWorld(true); }
  begin() { this.on = true; this.waiting = true; this.t = this.up = this.v = 0; this.z = FROM; this.root.visible = true; this.place(); this.sun(true); }
  /** a touch opens the throttle; a second one hurries the last stretch */
  touch() { if (this.waiting) { this.waiting = false; this.t = 0; } else if (this.t > 1.2 && this.z > 120) { this.z = 120; this.v = TOP; } }
  /** the shadows travel with the train, then go back to the battlefield */
  private sun(here: boolean) { const L = this.st.sun, z = here ? this.z - 42 : -40; L.target.position.set(0, 0, z); L.position.copy(this.st.lightDir).multiplyScalar(160).add(V(0, 0, z)); L.target.updateMatrixWorld(); }
  /** words over the picture */
  get say(): [string, string] | null { return this.waiting ? this.news ?? ['YOUR PEOPLE TOOK THEIR ARMOURED TRAIN', 'Tap to take it to the bridge'] : null; }
  get speed() { return this.v / TOP; }
  frame(dt: number, cam: THREE.PerspectiveCamera, home: THREE.Vector3, at: THREE.Vector3) {
    if (!this.on) return; this.t += dt; const S = this.crowd.stride; wave(this.t + this.lamp);
    if (!this.waiting) { const left = this.z - TO; if (left > 0.02) { const stop = Math.sqrt(2 * BRAKE * left); this.v = Math.min(stop, this.v + ACC * dt * (0.35 + 0.65 * Math.min(1, this.t / 1.5)), TOP); this.z = Math.max(TO, this.z - Math.max(0.15, this.v) * dt); } else { this.v = 0; this.up += dt; } }
    this.place(); if (this.up < 0.1) this.sun(true);
    for (const f of this.folk) { const d = this.z - f.z, seen = d > 8 || this.up > 0; if (f.walk) { const a = f.a + Math.PI / 2; this.crowd.set(f.id, f.x, on(f.x, f.z), f.z, a, 'Walk', this.t * 0.9 + f.z); } else this.crowd.set(f.id, seen ? f.x : 0, seen ? on(f.x, f.z) : -400, f.z, Math.atan2(-f.x, this.z - 10 - f.z), 'Stand', this.t + f.z); }
    void S; if (!this.waiting && (this.chuff -= dt * (1 + this.speed * 7)) < 0 && this.up < 0.3) { this.chuff = 1; const c = this.loco.localToWorld(V(3.0, 3.8, 0)); for (let i = 0; i < 2; i++) this.puffs.add({ p: c.clone(), v: V((Math.random() - 0.5) * 0.8, 5 + Math.random() * 2, -this.v * 0.75), life: 1.6 + Math.random(), size: 0.7, grow: 5, up: 1.1, drag: 1.1, col: new THREE.Color(0.5, 0.48, 0.46), a: 0.26 }); }
    // your own eyes in the cab, then up and out to the place the battle is seen from
    const k = soft(this.up / RISE), eye = this.loco.localToWorld(EYE.clone().sub(ORIGIN)), sh = this.speed * (1 - k); eye.y += Math.sin(this.t * 21) * 0.012 * sh; eye.x += Math.sin(this.t * 13.7) * 0.01 * sh;
    const look = V(eye.x * 0.4, eye.y - 1.2 + k * 4, eye.z - 40); cam.position.copy(eye); cam.lookAt(look); const q0 = cam.quaternion.clone(); cam.position.copy(home); cam.lookAt(at); const q1 = cam.quaternion.clone(); cam.position.lerpVectors(eye, home, k); cam.position.y += Math.sin(k * Math.PI) * 5; cam.quaternion.slerpQuaternions(q0, q1, k); cam.fov = (cam.aspect < 0.8 ? 68 : 56) + this.speed * 6 * (1 - k) + (this.st.fovNow - (cam.aspect < 0.8 ? 68 : 56)) * k; cam.near = 0.05 + k * 0.45; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    if (this.up > RISE) { this.on = false; this.sun(false); cam.near = 0.5; cam.updateProjectionMatrix(); for (const f of this.folk) this.crowd.set(f.id, 0, -400, 0, 0, 'Stand', 0); this.root.visible = false; }
  }
}
