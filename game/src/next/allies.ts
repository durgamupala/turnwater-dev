import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn, type Puffs } from './cine';
import { loadKit } from './kit';
import { box, join, part, solid, gunGeo, sandbagGeo } from './geo';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const WARM = new THREE.Color(12, 6, 2), SMOKE = new THREE.Color(0.55, 0.52, 0.48), EARTH = new THREE.Color(0.25, 0.19, 0.13);
const rnd = (w: number) => (Math.random() - 0.5) * w;

/** What the town built, seen fighting: a battery dug in behind your men, and a pair of biplanes that dive on their line. */
export class Allies {
  readonly group = new THREE.Group();
  private guns: THREE.Vector3[] = []; private recoil: number[] = []; private gunMesh?: THREE.InstancedMesh; private bags?: THREE.Mesh;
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
    this.bags = bags; this.group.add(this.gunMesh, bags); airOn(this.gunMesh); airOn(bags); this.pose();
  }

  /** show or hide the battery (it only stands when it fights today) */
  batteryShow(on: boolean) { if (this.gunMesh) { this.gunMesh.visible = on; if (this.bags) this.bags.visible = on; } }

  async air() {
    if (this.planes.length) return;
    const g = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('next/home/era6_biplane.glb')).scene;
    g.position.set(-3.8, -1.4, 5); g.traverse((o) => { o.castShadow = (o as THREE.Mesh).isMesh; });
    for (const [lag, side] of [[0, 0], [0.5, -8]]) { const o = new THREE.Group(), turn = new THREE.Group(), c = lag ? g.clone() : g; turn.rotation.y = -Math.PI / 2; turn.add(c); o.add(turn); o.visible = false; airOn(o); this.group.add(o); this.planes.push({ o, prop: c.getObjectByName('propeller'), lag, side }); }
  }

  get busy() { return this.shells.length > 0 || this.run.t >= 0 || this.rail.t >= 0; }
  /** your shells are in the air: hold the view that shows both your guns and where they land */
  get firing() { return this.shells.length > 0; }

  private train?: THREE.Group; private rail = { t: -1, side: 1, x0: 0, fired: 0, hit: () => {} };
  /** a branch line laid between the two armies, and the armoured train your station sends down it */
  async station(z: number) {
    if (this.train) return; this.train = new THREE.Group(); this.train.visible = false; this.group.add(this.train);
    const g: THREE.BufferGeometry[] = []; const y = (x: number) => this.on(x, z);
    for (let x = -100; x < 100; x += 4) { const a = y(x), b = y(x + 4), tilt = Math.atan2(b - a, 4); for (const d of [-1.45, 1.45]) g.push(part(box(4.06, 0.2, 0.17), 0xb4b8bb, { p: [x + 2, (a + b) / 2 + 0.42, z + d], r: [0, 0, tilt] })); for (let i = 0; i < 3; i++) g.push(part(box(0.42, 0.22, 3.9), 0x2b221b, { p: [x + i * 1.33, a + (b - a) * i / 3 + 0.22, z] })); }
    const steel = solid({ rough: 0.5, metal: 0.6, wear: 0.5 }), line = new THREE.Mesh(join(g), steel); line.receiveShadow = true; airOn(line); this.group.add(line);
    const kit = await loadKit(), cars = [new THREE.Group()], lo = new THREE.Mesh(kit.engine.g, kit.engine.mat()); lo.rotation.y = Math.PI / 2; cars[0].add(lo); for (let i = 1; i < 4; i++) { const k = i === 3 ? kit.wagon : kit.gunwagon, c = new THREE.Group(), w = new THREE.Mesh(k.g, k.mat()); w.rotation.y = Math.PI / 2; c.add(w); cars.push(c); }
    for (const c of cars) { c.traverse((o) => { o.castShadow = (o as THREE.Mesh).isMesh; }); this.train.add(c); } airOn(this.train); this.train.userData.z = z;
  }

  /** it comes through from the far side and fires a broadside as it goes; `hit` runs with the first gun. side = the end of their line it rakes */
  steam(x: number, side: number, hit: () => void) { if (!this.train?.children.length) return false; this.rail = { t: 0, side, x0: x - side * 34, fired: 0, hit }; return true; }
  get steaming() { return this.rail.t >= 0 ? this.rail.side : 0; }
  private roll(dt: number) {
    const r = this.rail, T = this.train!, z = T.userData.z as number; r.t += dt; const head = r.x0 + r.side * r.t * 21; T.visible = true;
    T.children.forEach((c, i) => { const x = head - r.side * (i ? 11.2 + (i - 1) * 9.1 : 0), y = (q: number) => this.on(q, z); c.position.set(x, (y(x - 4) + y(x + 4)) / 2 + 0.5, z); c.rotation.set(0, r.side > 0 ? 0 : Math.PI, Math.atan2(y(x + 4) - y(x - 4), 8) * r.side); });
    if (Math.random() < dt * 45) this.puffs.add({ p: V(head + r.side * 4.8, this.on(head, z) + 6.4, z), v: V(-r.side * 3, 5, 1), life: 3, size: 1.3, grow: 2.4, drag: 0.9, col: new THREE.Color(0.2, 0.18, 0.17), a: 0.6 });
    while (r.fired < 6 && r.t > 1.7 + r.fired * 0.13) { const c = T.children[1 + r.fired % 3], a = c.position.clone().add(V(rnd(5), 3, 2.4)); this.puffs.add({ p: a, life: 0.16, size: 5.5, col: WARM, kind: 1 }); for (let k = 0; k < 7; k++) this.puffs.add({ p: a.clone(), v: V(rnd(2) + r.side * 6, 0.8, 5 + k), life: 2, size: 1, grow: 2.2, drag: 1.8, col: SMOKE, a: 0.5 }); if (!r.fired) r.hit(); r.fired++; }
    if (r.t > 5.6) { r.t = -1; T.visible = false; }
  }

  private bits: { p: THREE.Vector3; v: THREE.Vector3; q: THREE.Quaternion; ax: THREE.Vector3; w: number; s: THREE.Vector3; t: number }[] = []; private bitMesh?: THREE.InstancedMesh;
  /** clods, planks and broken rifles thrown up where something lands */
  debris(at: THREE.Vector3, n: number, wide = 9) {
    if (!this.bitMesh) { this.bitMesh = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.62, 0), solid({ rough: 0.9, metal: 0, vertex: false }), 120); this.bitMesh.castShadow = true; this.bitMesh.frustumCulled = false; airOn(this.bitMesh); this.group.add(this.bitMesh); for (let i = 0; i < 120; i++) this.bitMesh.setColorAt(i, new THREE.Color([0x3a2a1c, 0x4a3422, 0x2a2420, 0x5c4630][i % 4])); }
    for (let i = 0; i < n; i++) { const stick = i % 3 === 0; this.bits.push({ p: at.clone().add(V(rnd(wide), 0.4, rnd(4))), v: V(rnd(13), 7 + Math.random() * 11, rnd(9) - 2), q: new THREE.Quaternion(), ax: V(rnd(1), rnd(1), rnd(1)).normalize(), w: 4 + Math.random() * 9, s: stick ? V(0.09, 0.09, 1.3) : V(0.2 + Math.random() * 0.14, 0.13, 0.24).multiplyScalar(0.5 + Math.random() * 1.1), t: 0 }); }
    if (this.bits.length > 120) this.bits.splice(0, this.bits.length - 120);
  }
  private scatter(dt: number) {
    if (!this.bitMesh) return; const q = new THREE.Quaternion(); this.bits = this.bits.filter((b) => (b.t += dt) < 7);
    this.bits.forEach((b, i) => { const g = this.on(b.p.x, b.p.z) + 0.08; if (b.p.y > g || b.v.y > 0) { b.v.y -= 15 * dt; b.p.addScaledVector(b.v, dt); b.q.premultiply(q.setFromAxisAngle(b.ax, b.w * dt)); if (b.p.y < g) { b.p.y = g; if (b.v.y < -5) { b.v.multiplyScalar(0.35); b.v.y *= -0.7; } else b.v.set(0, 0, 0); } } this.bitMesh!.setMatrixAt(i, this.m.compose(b.p, b.q, b.s)); });
    this.bitMesh.count = this.bits.length; this.bitMesh.instanceMatrix.needsUpdate = true;
  }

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
      if (was <= 0 && s.t > 0) { const g = this.guns.findIndex((p) => p.x === s.from.x); this.recoil[g] = 1.5; this.puffs.add({ p: s.from.clone(), life: 0.2, size: 3.4, col: WARM, kind: 1 }); for (let k = 0; k < 9; k++) this.puffs.add({ p: s.from.clone().add(V(rnd(1.2), rnd(0.8), k * 0.35)), v: V(rnd(2), 0.6 + Math.random(), 2 + k * 0.9), life: 2 + Math.random(), size: 0.9, grow: 1.7, drag: 1.5, col: SMOKE, a: 0.42 }); }
      if (s.t <= 0) return true;
      const k = s.t / fly; if (k >= 1) { this.burst(s.to); if (i === 0) { this.landed?.(); this.landed = undefined; } return false; }
      const p = this.arc(s, k), d = this.arc(s, Math.min(1, k + 0.02)).sub(p).normalize(); this.q.setFromUnitVectors(V(0, 0, 1), d); this.shellMesh.setMatrixAt(n++, this.m.compose(p, this.q, V(1, 1, 1))); return true;
    });
    this.shellMesh.count = n; this.shellMesh.instanceMatrix.needsUpdate = true;
    if (this.run.t >= 0) this.pass(dt); if (this.rail.t >= 0) this.roll(dt); this.scatter(dt);
  }

  private arc(s: { from: THREE.Vector3; to: THREE.Vector3 }, k: number) { const p = s.from.clone().lerp(s.to, k); p.y += Math.sin(k * Math.PI) * 13; return p; }

  private burst(at: THREE.Vector3) {
    this.puffs.add({ p: at.clone().setY(at.y + 1.5), life: 0.26, size: 11, col: WARM, kind: 1 }); this.debris(at, 9, 3);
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
