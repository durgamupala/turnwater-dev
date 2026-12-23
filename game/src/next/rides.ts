import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { ease, wrap, type Body } from './body';
import { hookAir, Puffs, rnd } from './cine';
import { glb, type Use } from './home';
import type { HouseSound, Loop } from './housesound';
import type { Hud } from './livehud';
import { groundAt, roadDist, track, TRACK_L } from './place';

/* Anything you can get into. Every ride is one line in RIDES: its model, where you sit, how it moves (wheels, legs, rails or wings)
   and how fast. Getting in, looking round, the pedals, getting out and parking are the same for all of them, so a new one is a new line. */
type V3 = THREE.Vector3; const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export interface Spec {
  id: string; name: string; file: string; kind: 'wheels' | 'legs' | 'rails' | 'wings'; /** the words on the dots */ on: string; off: string; go: string; no: string;
  /** the point of the model (model metres) that stands on the ground under you, and which way the model faces */ origin: [number, number, number]; along: 'x' | 'z';
  /** your eyes, model metres */ eye: [number, number, number]; pitch: number; /** half width, nose and tail from the origin */ box: [number, number, number];
  top: number; acc: number; brake: number; back: number; base: number; steer: number; /** where it stands: x, z, heading */ spot: [number, number, number]; sound: Loop; far: number; /** where you wait to get on, from the origin: right, forward */ step: [number, number];
}
export const RIDES: Spec[] = [
  { id: 'car', name: 'car', file: 'era5_motorcar', kind: 'wheels', on: 'Drive the car', off: 'Get out', go: 'GO', no: 'STOP', origin: [0.492, 0, -0.80], along: 'x', eye: [0.58, 1.78, -0.55], pitch: -0.13, box: [0.8, 2.6, 0.5], top: 17, acc: 4.2, brake: 11, back: 3, base: 2.0, steer: 0.60, spot: [-57.5, 247, Math.PI / 2], sound: 'engine', far: 40, step: [1.35, 0.6] },
  { id: 'horse', name: 'horse', file: 'wild_horse', kind: 'legs', on: 'Ride the horse', off: 'Get down', go: 'GO', no: 'WHOA', origin: [0, 0, 0], along: 'z', eye: [0, 2.36, 0.10], pitch: -0.12, box: [0.45, 1.35, 1.0], top: 12, acc: 3.4, brake: 7, back: 0.8, base: 1.3, steer: 0.62, spot: [-50.2, 254.6, Math.PI], sound: 'wind', far: 40, step: [1.1, 0.1] },
  { id: 'train', name: 'train', file: 'era4_locomotive', kind: 'rails', on: 'Drive the train', off: 'Climb down', go: 'GO', no: 'BRAKE', origin: [3.95, 0, -1.45], along: 'x', eye: [2.55, 2.98, 0.16], pitch: -0.05, box: [1.5, 3.8, 4.0], top: 24, acc: 1.9, brake: 5, back: 4, base: 2.4, steer: 0, spot: [0, 0, 0], sound: 'steam', far: 150, step: [2.3, -1.6] },
  { id: 'plane', name: 'plane', file: 'era6_biplane', kind: 'wings', on: 'Fly the plane', off: 'Climb out', go: 'UP', no: 'DOWN', origin: [6.216, 0, -5.0], along: 'x', eye: [4.2, 2.13, -5.0], pitch: -0.06, box: [4.9, 1.6, 6.2], top: 40, acc: 6, brake: 7, back: 0, base: 5, steer: 0.4, spot: [128, 172, 0], sound: 'aero', far: 170, step: [1.7, -2.4] },
];
const TWh = (o: THREE.Object3D) => { const t = o.userData.tw_hinge; try { return typeof t === 'string' ? JSON.parse(t) : t; } catch { return null; } };

const HELM = V(0.84, -0.54, 0).normalize();   // the way the steering column points, away from you
export class Ride {
  o = new THREE.Group(); body = new THREE.Group(); v = 0; yaw = 0; steer = 0; roll = 0; pitch = 0; s = 0; air = 0; vy = 0; bank = 0; parked = true; shade = true; busy = false; far = 0; private wheels: { o: THREE.Object3D; ax: V3; R: number; front: boolean; q: THREE.Quaternion; a: number }[] = []; private mix?: THREE.AnimationMixer; private act: Record<string, THREE.AnimationAction> = {}; private w: Record<string, number> = {}; private hoof = 0; private bob = 0; private bobV = 0; private dust = 0; private t = 0; private chuff = 0; prop?: THREE.Mesh; private blade?: THREE.Object3D; private helm?: THREE.Object3D; mood = 0;
  constructor(public k: Spec, g: GLTF) {
    const m = g.scene, n = new THREE.Group(); m.position.set(-k.origin[0], -k.origin[1], -k.origin[2]); n.add(m); if (k.along === 'x') n.rotation.y = -Math.PI / 2; this.body.add(n); this.o.add(this.body); this.inner = n; this.model = m;
    m.traverse((x) => { const h = TWh(x); if (h?.kind === 'wheel') this.wheels.push({ o: x, ax: V(...(h.axis_gltf as [number, number, number])).normalize(), R: h.R_m, front: !!h.steer_axis_gltf, q: x.quaternion.clone(), a: 0 }); const q = x as THREE.Mesh; if (q.isMesh) { for (const mt of Array.isArray(q.material) ? q.material : [q.material]) hookAir(mt); if ((q as THREE.SkinnedMesh).isSkinnedMesh) q.frustumCulled = false; } });
    this.blade = m.getObjectByName('propeller'); this.helm = m.getObjectByName('steering'); m.traverse((x) => { const q = (x as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (q && /glass|celluloid/.test(q.name) && !/lamp|gauge/.test(q.name)) { q.transparent = true; q.opacity = 0.10; q.depthWrite = false; q.color.set(0xffffff); q.map = null; q.roughness = 0.04; (x as THREE.Mesh).castShadow = false; } });
    if (g.animations.length) { this.mix = new THREE.AnimationMixer(m); for (const a of g.animations) { const c = this.act[a.name] = this.mix.clipAction(a); c.play(); c.setEffectiveWeight(0); this.w[a.name] = 0; } this.w[k.kind === 'legs' ? 'graze' : 'idle'] = 1; }
    this.home();
  }
  inner: THREE.Object3D; model: THREE.Object3D;
  /** back to where it is kept */
  /** the armoured train your people took: grey, at the crossing by the lane, its nose towards the bridge */
  taken = false; take(on: boolean) { if (on === this.taken) return; this.taken = on; this.o.traverse((n) => { const m = n as THREE.Mesh; if (m.isMesh) for (const q of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) if (/lacquer/.test(q.name)) { q.userData.was ??= q.color.clone(); if (on) q.color.setRGB(0.50, 0.30, 0.36); else q.color.copy(q.userData.was); } }); this.home(); }
  home() { this.v = this.steer = this.roll = this.pitch = this.air = this.vy = this.bank = 0; if (this.k.kind === 'rails') { this.s = this.taken ? 69 : this.k.spot[0] || 42; } else { this.o.position.set(this.k.spot[0], 0, this.k.spot[1]); this.yaw = this.k.spot[2]; } this.settle(1); }
  eye(out = V()) { return this.inner.localToWorld(out.set(...this.k.eye).sub(V(...this.k.origin))); }
  /** a point beside it, on the ground */
  beside(r = this.k.step[0], f = this.k.step[1]): [number, number] { const c = Math.cos(this.yaw), s = Math.sin(this.yaw); return [this.o.position.x - c * r + s * f, this.o.position.z + s * r + c * f]; }
  floor(x: number, z: number) { return groundAt(x, z) + (this.k.kind === 'wings' && Math.abs(x - 128) < 10 && z > 145 && z < 400 ? 0.36 : 0); }
  /** lie on the ground as it slopes */
  private settle(k: number) {
    const p = this.o.position, K = this.k; if (K.kind === 'rails') { const a = track(this.s), b = track(this.s + 1.2), c = track(this.s - 1.2); p.set(a.x, a.y, a.z); this.yaw = Math.atan2(b.x - c.x, b.z - c.z) + (this.taken ? Math.PI : 0); this.pitch = -Math.atan2(b.y - c.y, 2.4) * (this.taken ? -1 : 1); this.o.rotation.set(this.pitch, this.yaw, 0, 'YXZ'); this.o.updateMatrixWorld(true); return; }
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw), L = K.kind === 'legs' ? 0.75 : K.base, w = K.box[0] > 2 ? 0.86 : K.box[0] * 0.85, back = K.kind === 'legs' ? 0.75 : K.kind === 'wings' ? 4 : 0, F = this.floor(p.x + s * L, p.z + c * L), B = this.floor(p.x - s * back, p.z - c * back), l = this.floor(p.x + c * w, p.z - s * w), r = this.floor(p.x - c * w, p.z + s * w), g = this.floor(p.x, p.z);
    if (this.air > 0.02) { this.o.rotation.set(this.pitch, this.yaw, this.bank, 'YXZ'); } else { p.y += (g - p.y) * (k >= 1 ? 1 : Math.min(1, k * 1.4)); const pt = K.kind === 'wings' ? 0.0 : -Math.atan2(F - B, L + back), rl = K.kind === 'legs' ? 0 : Math.atan2(l - r, w * 2); this.pitch += (pt - this.pitch) * k; this.roll += (rl - this.roll) * k; this.o.rotation.set(this.pitch, this.yaw, this.roll, 'YXZ'); } this.o.updateMatrixWorld(true);
  }
  /** one step of the clock. st: steering -1 left .. 1 right, go and no: pedals */
  update(dt: number, st: number, go: boolean, no: boolean, hits: (r: Ride, d: number) => boolean, puffs: Puffs, snd: HouseSound, me: Body | null, tall: (a: V3, dx: number, dz: number, r: number) => boolean) {
    this.t += dt; const K = this.k, p = this.o.position; if (this.parked && !this.mix) return;
    if (!this.parked) {
      this.steer += (st - this.steer) * Math.min(1, dt * (K.kind === 'wings' ? 2.4 : 5)); const road = K.kind === 'wheels' ? roadDist(p.x, p.z) < 3.8 : true, top = K.top * (road ? 1 : 0.55); const up = Math.max(0, 1 - this.v / top);
      if (K.kind === 'wings' && this.air > 0.02) { this.v += (32 - this.v) * dt * 0.4; } else if (go) this.v += (this.v < 0 ? K.brake : K.acc * (0.25 + 0.75 * up) * (this.v < top ? 1 : 0)) * dt; else if (no) { this.v = this.v > 0.05 ? Math.max(0, this.v - K.brake * dt) : Math.max(-K.back, this.v - K.acc * 0.5 * dt); } else { const d = K.kind === 'rails' ? 0.12 : K.kind === 'legs' ? 0.7 : 0.9; this.v -= Math.sign(this.v) * Math.min(Math.abs(this.v), (d + Math.abs(this.v) * 0.05) * dt); }
      if (this.v > top) this.v += (top - this.v) * Math.min(1, dt * 1.2);
      if (K.kind === 'rails') { this.s = ((this.s + this.v * dt) % TRACK_L + TRACK_L) % TRACK_L; this.far += Math.abs(this.v) * dt; this.settle(1); }
      else if (K.kind === 'wings') {
        const h = this.floor(p.x, p.z); if (this.air <= 0.02) { this.yaw = wrap(this.yaw - this.steer * dt * Math.min(0.6, Math.abs(this.v) * 0.05)); p.x += Math.sin(this.yaw) * this.v * dt; p.z += Math.cos(this.yaw) * this.v * dt; this.bank = 0; this.settle(Math.min(1, dt * 8)); if (this.v > 25 && go) { this.air = 0.05; this.vy = 1.2; p.y = h + 0.06; } }
        else { let want = go ? 7.5 : no ? -6 : 0; { let hi = -99; for (let i = 1; i <= 5; i++) hi = Math.max(hi, this.floor(p.x + Math.sin(this.yaw) * this.v * i * 0.9, p.z + Math.cos(this.yaw) * this.v * i * 0.9)); if (p.y < hi + 9 && (!no || hi > h + 5)) want = Math.max(want, Math.min(17, 5 + (hi + 9 - p.y) * 0.7)); if (tall(p, Math.sin(this.yaw), Math.cos(this.yaw), 75)) want = Math.max(want, 11); } this.vy += (want - this.vy) * Math.min(1, dt * 1.3); if (p.y > 260) this.vy = Math.min(this.vy, 0); this.bank += (this.steer * 0.62 - this.bank) * Math.min(1, dt * 2.2); const far = Math.hypot(p.x, p.z - 260); let y = Math.tan(this.bank) * 9.8 / Math.max(20, this.v); if (far > 620) { const w = wrap(Math.atan2(-p.x, 260 - p.z) - this.yaw); y = -Math.sign(w) * Math.min(0.5, Math.abs(w)); this.bank += (Math.sign(-w) * 0.4 - this.bank) * Math.min(1, dt); } this.yaw = wrap(this.yaw - y * dt); p.x += Math.sin(this.yaw) * this.v * dt; p.z += Math.cos(this.yaw) * this.v * dt; p.y += this.vy * dt; this.pitch += (-Math.atan2(this.vy, this.v) * 0.55 + 0.02 - this.pitch) * Math.min(1, dt * 2.5); this.air = p.y - h;
          if (this.air < 0.5 && this.vy < 0 && !go) { this.vy = Math.max(this.vy, -1.2 - this.air * 6); } if (this.air <= 0.03) { p.y = h; this.air = 0; this.vy = 0; this.bank = 0; snd.play('bump', 0.7); this.bobV -= 0.5; for (let i = 0; i < 14; i++) puffs.add({ p: V(p.x + rnd(-1.2, 1.2), h + 0.1, p.z + rnd(-1, 1)), v: V(rnd(-1, 1), rnd(0.3, 1), rnd(-1, 1)), life: 1.4, size: 0.5, grow: 3, up: 0.2, col: new THREE.Color(0.32, 0.28, 0.22), a: 0.3 }); } else this.settle(1); }
        this.far += this.v * dt;
      } else {
        const vv = this.v, dl = this.steer * K.steer / (1 + Math.abs(vv) * (K.kind === 'legs' ? 0.10 : 0.16)), y = K.kind === 'legs' ? this.steer * (0.75 + 0.55 / (1 + Math.abs(vv) * 0.4)) * Math.min(1, 0.35 + Math.abs(vv)) : vv * Math.tan(dl) / K.base; const oy = this.yaw, ox = p.x, oz = p.z; this.yaw = wrap(this.yaw - y * dt); p.x += Math.sin(this.yaw) * vv * dt; p.z += Math.cos(this.yaw) * vv * dt;
        if (Math.abs(vv) > 0.01 && hits(this, Math.sign(vv))) { p.x = ox; p.z = oz; this.yaw = oy; if (Math.abs(vv) > 2.5) snd.play(K.kind === 'legs' ? 'neigh' : 'bump', Math.min(1, Math.abs(vv) / 8)); this.v = -vv * (K.kind === 'legs' ? 0.0 : 0.18); this.bobV -= Math.abs(vv) * 0.03; } else this.far += Math.abs(vv) * dt;
        p.x = Math.max(-215, Math.min(215, p.x)); p.z = Math.max(56, Math.min(480, p.z)); this.settle(Math.min(1, dt * 9));
        const kick = road ? 0.25 : 1; if (K.kind === 'wheels') { this.bobV += rnd(-1, 1) * Math.min(1, Math.abs(vv) / 8) * kick * dt * 3.2; const lat = vv * y; this.body.rotation.z += (-lat * 0.012 - this.body.rotation.z) * Math.min(1, dt * 5); this.body.rotation.x += ((go ? -0.012 : no && vv > 0.5 ? 0.022 : 0) - this.body.rotation.x) * Math.min(1, dt * 5); }
        if ((this.dust -= dt * Math.abs(vv)) < 0 && Math.abs(vv) > 2.5) { this.dust = 1.0; const s = Math.sin(this.yaw), c = Math.cos(this.yaw); for (const w of [-0.6, 0.6]) puffs.add({ p: V(p.x + c * w - s * 0.4, p.y + 0.1, p.z - s * w - c * 0.4), v: V(rnd(-0.4, 0.4), rnd(0.2, 0.7), rnd(-0.4, 0.4)), life: rnd(1, 2), size: 0.35, grow: 4, up: 0.15, col: new THREE.Color(0.33, 0.29, 0.22), a: 0.16 }); }
      }
      this.bobV += (-this.bob * 130 - this.bobV * 9) * dt; this.bob += this.bobV * dt; this.body.position.y = this.bob;
      const rv = K.kind === 'rails' ? Math.abs(this.v) / K.top : K.kind === 'wings' ? (this.air > 0.02 ? 0.85 + (go ? 0.15 : no ? -0.25 : 0) : go ? 1 : 0.25 + this.v / 60) : Math.min(1, Math.abs(this.v) / K.top * 0.75 + (go ? 0.22 : 0)); if (K.sound !== 'wind') snd.loop(K.sound, K.kind === 'wings' ? 0.55 : 0.6, rv); snd.loop('gravel', (K.kind === 'wheels' || K.kind === 'wings') && this.air < 0.03 ? Math.min(0.5, Math.abs(this.v) * 0.05) : 0);
      if (K.kind === 'rails' && (this.chuff -= dt * (0.7 + rv * 7)) < 0) { this.chuff = 1; const c = this.inner.localToWorld(V(6.95, 3.75, -1.45).sub(V(...K.origin))); for (let i = 0; i < 3; i++) puffs.add({ p: c.clone().add(V(rnd(-0.1, 0.1), rnd(0, 0.3), rnd(-0.1, 0.1))), v: V(Math.sin(this.yaw) * this.v * 0.55 + rnd(-0.4, 0.4), rnd(3, 5), Math.cos(this.yaw) * this.v * 0.55 + rnd(-0.4, 0.4)), life: rnd(2, 3.4), size: 0.6, grow: 5, up: 0.9, drag: 1.1, col: new THREE.Color(0.46, 0.46, 0.47), a: 0.34 }); }
    } else { this.v = 0; this.steer *= Math.exp(-dt * 4); }
    for (const w of this.wheels) { w.a += this.v * dt / w.R; w.o.quaternion.copy(w.q); if (w.front) w.o.quaternion.premultiply(new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), -this.steer * this.k.steer * 0.8)); const roll = V().crossVectors(V(0, 1, 0), V(1, 0, 0)); w.o.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(w.ax, -w.a * Math.sign(w.ax.dot(roll) * -1 || 1) * -1)); }
    if (this.helm) this.helm.quaternion.setFromAxisAngle(HELM, this.steer * 1.5);
    if (this.prop) { this.prop.visible = !this.parked; if (this.blade) this.blade.visible = this.parked; this.prop.rotation.x += dt * 40; }
    if (this.mix) { const v = Math.abs(this.v), W: Record<string, number> = { idle: 0, graze: 0, walk: 0, trot: 0, gallop: 0, alert: 0, lie_rest: 0 }; if (this.parked) { W[this.mood > 0 ? 'idle' : 'graze'] = 1; this.mood = Math.max(0, this.mood - dt); } else if (v < 0.15) W.idle = 1; else if (v < 1.2) { W.walk = Math.min(1, v / 0.7); W.idle = 1 - W.walk; } else if (v < 2.6) { W.trot = (v - 1.2) / 1.4; W.walk = 1 - W.trot; } else if (v < 5) W.trot = 1; else if (v < 7) { W.gallop = (v - 5) / 2; W.trot = 1 - W.gallop; } else W.gallop = 1;
      for (const [n, a] of Object.entries(this.act)) { this.w[n] += ((W[n] ?? 0) - this.w[n]) * Math.min(1, dt * 5); a.setEffectiveWeight(this.w[n]); } this.act.walk?.setEffectiveTimeScale(Math.max(0.5, v / 1.15)); this.act.trot?.setEffectiveTimeScale(Math.max(0.6, v / 3.8)); this.act.gallop?.setEffectiveTimeScale(Math.max(0.55, v / 12)); this.mix.update(dt);
      if (!this.parked && v > 0.3) { const f = v < 1.6 ? 3.6 * v / 1.15 : v < 5 ? 5.2 * (0.7 + v / 12) : 7.4 * (0.6 + v / 24); this.hoof += f * dt; if (this.hoof > 1) { this.hoof -= 1; if (!(v > 5 && Math.floor(this.t * 2.2 * 4) % 4 === 3)) snd.play('hoof', 0.5 + v * 0.05); } } } void me; void ease;
  }
}

export class Rides {
  root = new THREE.Group(); all: Ride[] = []; cur: Ride | null = null; look = { y: 0, p: 0, t: 0 }; /** metres ridden today */ get far() { return this.all.reduce((s, r) => s + r.far, 0); }
  constructor(private me: Body, private snd: HouseSound, private puffs: Puffs, private hud: Hud) { }
  async load(only?: string[]) { await Promise.all(RIDES.filter((k) => !only || only.includes(k.id)).map(async (k) => { const g = await glb(k.file); const r = new Ride(k, g); this.all.push(r); this.root.add(r.o); this.block(r, 1); if (k.id === 'plane') this.blades(r); })); this.all.sort((a, b) => RIDES.indexOf(a.k) - RIDES.indexOf(b.k)); }
  /** the turning propeller is a soft disc */
  private blades(r: Ride) { const m = new THREE.Mesh(new THREE.CircleGeometry(1.25, 48).rotateY(Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, vertexShader: 'varying vec2 q; void main(){ q = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: 'varying vec2 q; void main(){ float r = length(q), a = atan(q.y, q.x); float b = pow(abs(cos(a)), 6.0); gl_FragColor = vec4(vec3(0.10, 0.085, 0.07), (0.10 + 0.22 * b) * smoothstep(1.0, 0.94, r)); }' })); m.position.set(7.52, 1.62, -5.0); m.visible = false; r.model.add(m); r.prop = m; }
  private bit(r: Ride) { return 2 << RIDES.indexOf(r.k); }
  private block(r: Ride, on: 1 | -1) { const k = r.k, L = k.box[1] + k.box[2], c = (k.box[1] - k.box[2]) / 2, s = Math.sin(r.yaw), q = Math.cos(r.yaw); this.me.nav.rect(r.o.position.x + s * c, r.o.position.z + q * c, k.box[0] > 2 ? 1.2 : k.box[0] * 2, L, r.yaw, 0.2, on * this.bit(r)); }
  /** does it run into anything solid? */
  wall: (a: V3, dx: number, dz: number, r: number) => boolean = () => false;
  private hits = (r: Ride, d: number) => { const k = r.k, s = Math.sin(r.yaw), c = Math.cos(r.yaw), n = d > 0 ? k.box[1] : -k.box[2], p = r.o.position; for (const w of [-k.box[0], 0, k.box[0]]) { const x = p.x + s * n + c * w, z = p.z + c * n - s * w; if (!this.me.nav.free(x, z)) return true; } return this.wall(V(p.x, p.y + 1.0, p.z), s * d, c * d, Math.abs(n) + 0.2); };
  uses(): Use[] { return this.all.map((r) => ({ id: r.k.id, say: () => r.k.on, p: () => r.o.localToWorld(V(0, r.k.kind === 'rails' ? 2.6 : 1.5, r.k.kind === 'wings' ? -2 : 0.4)), get from() { return r.beside(); }, near: 7, far: r.k.far, on: () => !this.cur && this.me.mode === 'walk', run: () => this.board(r) })); }
  async board(r: Ride) {
    const me = this.me, k = r.k; r.busy = true; this.block(r, -1); r.mood = 9; me.look(r.eye()); if (k.kind === 'wheels' || k.kind === 'wings') this.snd.play('start'); else if (k.kind === 'legs') this.snd.play('cloth'); if (me.hand.children.length === 0) await me.wait(0.2);
    await me.wait(0.05); { const e = r.eye(); me.look(e.clone().add(V(Math.sin(r.yaw) * 20, k.pitch * 20, Math.cos(r.yaw) * 20))); await me.to(e, 1.2, 'ride'); } me.look(null); r.parked = false; r.busy = false; this.cur = r; this.look = { y: wrap(me.yaw - r.yaw), p: me.pitch - k.pitch, t: 9 }; this.hud.ride(true, k.off, k.go, k.no, k.kind !== 'rails'); if (k.kind === 'rails') this.snd.play('whistle'); }
  async leave() { const r = this.cur; if (!r || Math.abs(r.v) > 1.2 || r.air > 0.05) return; r.v = 0; this.cur = null; this.hud.ride(false); this.snd.loop(r.k.sound, 0); this.snd.loop('gravel', 0); r.parked = true; r.mood = 6; this.me.fov = 0; const yaw = this.me.yaw; let b = r.beside(); if (!this.me.nav.free(...b)) b = r.beside(-r.k.step[0], r.k.step[1]); this.block(r, 1); this.me.mode = 'still'; await this.me.stand(...b, 0.9); this.me.yaw = yaw; }
  /** drop everything and go home: rides return to where they are kept */
  reset() { const r = this.cur; if (r) { this.cur = null; this.hud.ride(false); this.snd.loop(r.k.sound, 0); this.snd.loop('gravel', 0); r.parked = true; } for (const q of this.all) { this.block(q, -1); q.parked = true; q.home(); this.block(q, 1); } this.me.fov = 0; this.me.roll = 0; }
  turn(dx: number, dy: number) { this.look.y = Math.max(-2.7, Math.min(2.7, this.look.y + dx)); this.look.p = Math.max(-0.9, Math.min(0.8, this.look.p + dy)); this.look.t = 0; }
  update(dt: number, st: number, go: boolean, no: boolean, touching: boolean) {
    for (const r of this.all) { const d = Math.hypot(r.o.position.x - this.me.eye.x, r.o.position.z - this.me.eye.z); r.o.visible = r === this.cur || d < 320; const sh = d < 45 && !this.me.indoors(this.me.eye.x, this.me.eye.z); if (r.shade !== sh) { r.shade = sh; r.model.traverse((x) => { x.castShadow = sh; }); } }
    if (this.way && this.cur?.k.kind === 'legs') [st, go, no] = this.knows(dt, this.cur, st, go, no); else { this.at = this.side = 0; this.halt = false; }
    for (const r of this.all) r.update(dt, r === this.cur ? st : 0, r === this.cur && go, r === this.cur && no, this.hits, this.puffs, this.snd, this.me, this.wall); const r = this.cur; if (!r) return; const me = this.me, L = this.look; if (!touching) L.t += dt; if (L.t > 1.2 && (Math.abs(r.v) > 0.8 || L.t > 8)) { const k = Math.exp(-dt * 2.2); let gy = 0, gp = 0; if (this.gaze) { const g = this.gaze, d = Math.hypot(g.x - me.eye.x, g.z - me.eye.z), n = Math.min(1, Math.max(0, (75 - d) / 30)), a = wrap(Math.atan2(g.x - me.eye.x, g.z - me.eye.z) - r.yaw); if (Math.abs(a) < 1.6) { gy = Math.max(-0.75, Math.min(0.75, a)) * n; gp = Math.min(0.42, Math.atan2(g.y - me.eye.y, d)) * n; } } L.y = gy + (L.y - gy) * k; L.p = gp + (L.p - gp) * k; }
    r.eye(me.eye); if (r.k.kind === 'legs') { const v = Math.abs(r.v), t = performance.now(); void t; me.eye.y += Math.sin(this.gait += dt * (v < 1.6 ? 7 * v : v < 5.5 ? 15 : 13.5)) * Math.min(0.055, 0.008 * v); }
    const e = new THREE.Euler().setFromQuaternion(r.body.getWorldQuaternion(new THREE.Quaternion()), 'YXZ'); me.yaw = wrap(r.yaw + L.y - r.steer * 0.10 * Math.min(1, Math.abs(r.v) / 5)); me.pitch = r.k.pitch - e.x * 0.85 + L.p; me.roll = -e.z * (r.k.kind === 'wings' ? 0.92 : 0.6); const w = Math.min(1, Math.abs(r.v) / r.k.top); me.fov += (w * 9 - me.fov) * Math.min(1, dt * 2);
    this.hud.speed(Math.abs(r.v) * 3.6); this.hud.off(Math.abs(r.v) < 1 && r.air < 0.05); }
  /** a road the horse knows: it sets off and keeps to it by itself. Your left and right still move it across the road, GO gallops, WHOA stops */
  /** what you ride to: your head turns to it as it comes near */ gaze: V3 | null = null;
  way: [number, number][] | null = null; private halt = false; private at = 0; private side = 0; private still = 0;
  private knows(dt: number, r: Ride, st: number, go: boolean, no: boolean): [number, boolean, boolean] {
    const W = this.way!, p = r.o.position; if (no) this.halt = true; else if (go) this.halt = false; let b = this.at, bd = 1e9; for (let i = Math.max(0, this.at - 4); i < Math.min(W.length, this.at + 14); i++) { const d = Math.hypot(W[i][0] - p.x, W[i][1] - p.z); if (d < bd) { bd = d; b = i; } } this.at = b;
    // up against something all the same: two steps back, to the middle of the road, and on
    this.still = this.still < 0 ? Math.min(0, this.still + dt) : !this.halt && Math.abs(r.v) < 0.3 ? this.still + dt : 0; if (this.still > 0.8) { this.still = -2.4; this.side = 0; } if (this.still < 0) return [0, false, true];
    const need = 3.2 + Math.abs(r.v) * 0.55; let i = b, L = 0; while (i < W.length - 1 && L < need) { L += Math.hypot(W[i + 1][0] - W[i][0], W[i + 1][1] - W[i][1]); i++; } this.side = Math.max(-1.3, Math.min(1.3, this.side + st * dt * 2.4)); const j = Math.max(1, i), dx = W[j][0] - W[j - 1][0], dz = W[j][1] - W[j - 1][1], l = Math.hypot(dx, dz) || 1, tight = Math.min(1, b / 14), tx = W[i][0] - dz / l * this.side * tight, tz = W[i][1] + dx / l * this.side * tight, e = wrap(Math.atan2(tx - p.x, tz - p.z) - r.yaw), s = Math.max(-1, Math.min(1, -e * 2.2));
    const left = Math.hypot(W[W.length - 1][0] - p.x, W[W.length - 1][1] - p.z), top = left < 5 ? 0 : Math.abs(e) > 0.7 ? 2.4 : 6.6; return [s, !this.halt && (go && Math.abs(e) < 0.7 && left > 12 || r.v < top), no || !go && r.v > top + 1.2 || left < 5]; }
  private gait = 0;
}
