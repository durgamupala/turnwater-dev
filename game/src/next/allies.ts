import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn, type Puffs } from './cine';
import { join, solid, gunGeo, sandbagGeo } from './geo';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const WARM = new THREE.Color(12, 6, 2), SMOKE = new THREE.Color(0.55, 0.52, 0.48), EARTH = new THREE.Color(0.25, 0.19, 0.13);
const rnd = (w: number) => (Math.random() - 0.5) * w;

/** What the town built, seen fighting: a battery dug in behind your men, and a pair of biplanes that dive on their line. */
export class Allies {
  readonly group = new THREE.Group();
  private guns: THREE.Vector3[] = []; private recoil: number[] = []; private gunMesh?: THREE.InstancedMesh;
  private shells: { t: number; from: THREE.Vector3; to: THREE.Vector3 }[] = []; private shellMesh: THREE.InstancedMesh; private landed?: () => void;
  private planes: { o: THREE.Object3D; prop?: THREE.Object3D; lag: number; side: number }[] = [];
  private run = { t: -1, from: V(), at: V(), done: false, hit: () => {} };
  private m = new THREE.Matrix4(); private q = new THREE.Quaternion();

  constructor(private puffs: Puffs, private on: (x: number, z: number) => number) {
    this.shellMesh = new THREE.InstancedMesh(new THREE.BoxGeometry(0.34, 0.34, 5), new THREE.MeshBasicMaterial({ color: new THREE.Color(14, 7, 2.2), toneMapped: false }), 4);
    this.shellMesh.count = 0; this.shellMesh.frustumCulled = false; this.group.add(this.shellMesh);
  }

  /** four field guns behind sandbags, just behind where your men stand */
  battery(z: number) {
    if (this.gunMesh) return;
    const mat = solid({ rough: 0.45, metal: 0.7, wear: 0.4 }), dirt = solid({ rough: 0.95, metal: 0, wear: 0.6 });
    this.guns = [-14, -9, -3.5, 1.5].map((x) => V(x, this.on(x, z), z)); this.recoil = this.guns.map(() => 0);
    this.gunMesh = new THREE.InstancedMesh(gunGeo(), mat, this.guns.length); this.gunMesh.castShadow = true; this.gunMesh.frustumCulled = false;
    const bags = new THREE.Mesh(join(this.guns.map((g) => sandbagGeo(4).clone().translate(g.x, g.y, g.z + 2.6))), dirt); bags.castShadow = bags.receiveShadow = true;
    this.group.add(this.gunMesh, bags); airOn(this.gunMesh); airOn(bags); this.pose();
  }

  async air() {
    if (this.planes.length) return;
    const g = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('next/home/era6_biplane.glb')).scene;
    g.position.set(-3.8, -1.4, 5); g.traverse((o) => { o.castShadow = (o as THREE.Mesh).isMesh; });
    for (const [lag, side] of [[0, 0], [0.5, -8]]) { const o = new THREE.Group(), turn = new THREE.Group(), c = lag ? g.clone() : g; turn.rotation.y = -Math.PI / 2; turn.add(c); o.add(turn); o.visible = false; airOn(o); this.group.add(o); this.planes.push({ o, prop: c.getObjectByName('propeller'), lag, side }); }
  }

  get busy() { return this.shells.length > 0 || this.run.t >= 0; }

  /** the battery fires over your men; `landed` runs when the shells come down round `at` */
  fire(at: THREE.Vector3, landed: () => void) {
    this.landed = landed;
    this.guns.forEach((g, i) => this.shells.push({ t: -i * 0.11, from: g.clone().add(V(0, 2.1, 3)), to: V(at.x + (i - 1.5) * 5, at.y, at.z + rnd(4)) }));
  }

  /** the pair comes in over your shoulder, rakes the line at `at` and climbs away; `hit` runs as the first one crosses it */
  strafe(eye: THREE.Vector3, at: THREE.Vector3, hit: () => void) {
    if (!this.planes.length) return false;
    this.run = { t: 0, from: V(eye.x + 8, eye.y + 13, eye.z - 25 * Math.sign(at.z - eye.z || 1)), at: at.clone(), done: false, hit }; return true;
  }

  private pose() { this.guns.forEach((g, i) => this.gunMesh!.setMatrixAt(i, this.m.makeRotationX(-0.12).setPosition(g.x, g.y + 0.1, g.z - this.recoil[i]))); this.gunMesh!.instanceMatrix.needsUpdate = true; }

  update(dt: number) {
    if (this.gunMesh && this.recoil.some((r) => r > 0)) { this.recoil = this.recoil.map((r) => Math.max(0, r - dt * 1.3)); this.pose(); }
    let n = 0; const fly = 1.15;
    this.shells = this.shells.filter((s, i) => {
      const was = s.t; s.t += dt;
      if (was <= 0 && s.t > 0) { const g = this.guns.findIndex((p) => p.x === s.from.x); this.recoil[g] = 0.9; this.puffs.add({ p: s.from.clone(), life: 0.16, size: 5, col: WARM, kind: 1 }); for (let k = 0; k < 9; k++) this.puffs.add({ p: s.from.clone().add(V(rnd(1.2), rnd(0.8), k * 0.35)), v: V(rnd(2), 0.6 + Math.random(), 2 + k * 0.9), life: 2 + Math.random(), size: 0.9, grow: 1.7, drag: 1.5, col: SMOKE, a: 0.42 }); }
      if (s.t <= 0) return true;
      const k = s.t / fly; if (k >= 1) { this.burst(s.to); if (i === 0) { this.landed?.(); this.landed = undefined; } return false; }
      const p = this.arc(s, k), d = this.arc(s, Math.min(1, k + 0.02)).sub(p).normalize(); this.q.setFromUnitVectors(V(0, 0, 1), d); this.shellMesh.setMatrixAt(n++, this.m.compose(p, this.q, V(1, 1, 1))); return true;
    });
    this.shellMesh.count = n; this.shellMesh.instanceMatrix.needsUpdate = true;
    if (this.run.t >= 0) this.pass(dt);
  }

  private arc(s: { from: THREE.Vector3; to: THREE.Vector3 }, k: number) { const p = s.from.clone().lerp(s.to, k); p.y += Math.sin(k * Math.PI) * 13; return p; }

  private burst(at: THREE.Vector3) {
    this.puffs.add({ p: at.clone().setY(at.y + 1.5), life: 0.2, size: 8, col: WARM, kind: 1 });
    for (let i = 0; i < 12; i++) this.puffs.add({ p: at.clone().add(V(rnd(3), 0.5, rnd(3))), v: V(rnd(6), 6 + Math.random() * 9, rnd(5)), life: 1.8 + Math.random(), size: 1.2, grow: 2.4, drag: 1.3, col: EARTH, a: 0.75 });
  }

  private pass(dt: number) {
    const r = this.run, dive = 1.9; r.t += dt; let alive = false;
    for (const p of this.planes) {
      const t = r.t - p.lag, k = t / dive; p.o.visible = t > 0 && k < 2.6; if (t <= 0) { alive = true; continue; } if (!p.o.visible) continue; alive = true;
      const place = (k: number) => { const u = Math.min(1, k), e = u * u * (3 - 2 * u), up = Math.max(0, k - 0.95); return V(r.from.x + p.side + (r.at.x - r.from.x) * e + up * up * 14 * (p.side ? 1 : -1), r.from.y + (r.at.y + 10 - r.from.y) * e + up * up * 26, r.from.z + (r.at.z - r.from.z) * k); };
      const a = place(k), d = place(k + 0.03).sub(a).normalize(); p.o.position.copy(a);
      p.o.rotation.set(-Math.asin(d.y), Math.atan2(d.x, d.z), (p.side ? 0.5 : -0.5) * Math.max(0, k - 0.9) + Math.sin(t * 5 + p.lag) * 0.05, 'YXZ'); if (p.prop) p.prop.rotation.x += dt * 47;
      // the guns: earth stitched up in a line that runs through their men just ahead of the plane
      if (k > 0.5 && k < 1.02) for (let i = 0; i < 2; i++) { const z = a.z + (24 + Math.random() * 6) * Math.sign(r.at.z - r.from.z), x = a.x + rnd(1.6), g = V(x, this.on(x, z), z); this.puffs.add({ p: g, v: V(rnd(1.5), 5 + Math.random() * 4, 2), life: 1.1, size: 0.6, grow: 1.6, drag: 1.4, col: EARTH, a: 0.8 }); const m = a.clone().lerp(g, 0.15 + Math.random() * 0.8); this.puffs.add({ p: m, v: g.clone().sub(a).multiplyScalar(4), life: 0.09, size: 0.7, col: WARM, kind: 1 }); this.puffs.add({ p: a.clone().addScaledVector(d, 4), life: 0.06, size: 1.6, col: WARM, kind: 1 }); }
      if (!p.lag && k > 0.8 && !r.done) { r.done = true; r.hit(); }
    }
    if (!alive) { r.t = -1; for (const p of this.planes) p.o.visible = false; }
  }
}
