import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn } from '../../next/cine';
import { Eyes } from '../../foot/eyes';
import { Face, breathe, type Feeling } from '../../foot/face';
import { flesh, mouthShade } from '../../foot/flesh';
import { hairOn } from '../../foot/hair';
import { edges } from '../../foot/rim';
import { idleFingers } from '../../foot/skinhand';
import { gone, stands } from '../../foot/sky';
import type { Kit, Person } from '../contract';
import type { Who } from '../map';
/* NORA, 9, in her bed (S21 to S28, S34). She lies or sits against her pillow, always in her long nightshirt and under a knitted blanket; no recording is needed for that, so she is one file and no fits.
   Her place: `bed` = the middle of the sheet under her pelvis, height of the sheet, and which way her head points (yaw: 0 = +z). */
export interface Bed { x: number; y: number; z: number; yaw: number }
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1), D = Math.PI / 180;
export class Nora implements Person {
  who = 'x_nora' as Who; root = new THREE.Group(); pos = V(); yaw = 0; height = 1.34; held: THREE.Object3D[] = []; readonly bones: Record<string, THREE.Object3D> = {}; readonly bed: Bed = { x: 0, y: 0.6, z: 0, yaw: 0 }; face!: Face; eyes!: Eyes; /** her own knitted blanket; hide it where the scene has a quilt */ blanket!: THREE.Mesh;
  /** 0 lies flat, 1 sits up against the pillows */ up = 0; /** 0..1 how much her head follows her eyes */ own = 0.8; private asleep = false; private far: THREE.Vector3 | null = null; private rest = new Map<THREE.Object3D, [THREE.Quaternion, THREE.Vector3]>(); private say: { left: number; loud: () => number } | null = null; private laugh = 0; private t = 0; private body!: THREE.Object3D; private made = -1; private hold: Partial<Record<'left' | 'right', THREE.Vector3>> = {};
  async load(gl: THREE.WebGLRenderer, file = 'foot/nora.glb') {
    const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(gl), g = await new GLTFLoader().setKTX2Loader(kt).setMeshoptDecoder(MeshoptDecoder).loadAsync(file); kt.dispose(); this.body = g.scene; this.root.add(g.scene); this.root.name = 'x_nora';
    g.scene.traverse((o) => { this.bones[o.name] = o; const m = o as THREE.SkinnedMesh; if (!m.isMesh) return; m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.layers.enable(6); const a = m.material as THREE.MeshStandardMaterial; a.shadowSide = THREE.DoubleSide; if (a.map) a.map.anisotropy = 4;
      if (/eyes/.test(m.name) && a.map) { a.map.minFilter = THREE.LinearFilter; a.map.generateMipmaps = false; } else if (/teeth|tongue/.test(m.name)) { mouthShade(m); a.color.setRGB(1, 0.94, 0.86); } else if (/head|hands/.test(m.name)) flesh(a, 0.35); if (!/eye|lash|hair/.test(m.name)) a.side = THREE.DoubleSide; if (/lash/.test(m.name)) m.castShadow = false; });
    airOn(g.scene); hairOn(g.scene); this.root.updateMatrixWorld(true); g.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh && /head|shirt|collar/.test(o.name)) edges((o as THREE.Mesh).material as THREE.MeshStandardMaterial); if ((o as THREE.Bone).isBone) this.rest.set(o, [o.quaternion.clone(), o.position.clone()]); });
    this.face = new Face(this.root); this.face.ease0 = 0.1; this.eyes = new Eyes(this.bones.Head, this.bones); for (const [b, [a]] of idleFingers((n) => this.bones[n], -0.25)) this.rest.get(b)![0].copy(a);
    this.blanket = new THREE.Mesh(new THREE.PlaneGeometry(1, 1, 56, 72), new THREE.MeshStandardMaterial({ map: knit(), roughness: 0.95, side: THREE.DoubleSide })); const m = this.blanket.material as THREE.MeshStandardMaterial; m.bumpMap = m.map; m.bumpScale = 2.5; airOn(this.blanket); this.blanket.name = 'nora_blanket'; this.blanket.castShadow = this.blanket.receiveShadow = true; this.blanket.frustumCulled = false; this.root.add(this.blanket); stands(this.root, this.bones); return this;
  }
  /** turn a bone about an axis of the world she was made in */ private spin = (b: THREE.Object3D, q: THREE.Quaternion) => { const p = b.parent!.getWorldQuaternion(Q()); b.quaternion.premultiply(p.clone().invert().multiply(q).multiply(p)); b.updateMatrixWorld(true); };
  private pose() {
    const b = this.bones, B = this.bed, up = this.up; for (const [o, [q, p]] of this.rest) { o.quaternion.copy(q); o.position.copy(p); }
    /* standing, her face to +z: onto her back, then round to where the head belongs */ this.body.position.set(0, 0, 0); this.body.quaternion.setFromAxisAngle(Y, B.yaw + Math.PI).multiply(Q().setFromAxisAngle(X, -Math.PI / 2)); this.root.updateMatrixWorld(true); const h = V().setFromMatrixPosition(b.pelvis.matrixWorld); this.body.position.set(B.x - h.x, B.y + 0.085 - h.y, B.z - h.z); this.root.updateMatrixWorld(true);
    const side = X.clone().applyAxisAngle(Y, B.yaw + Math.PI), turn = (n: string, a: number, ax = side) => { if (b[n]) this.spin(b[n], Q().setFromAxisAngle(ax, a * D)); }, long = Z.clone().applyAxisAngle(Y, B.yaw);
    /* up against the pillows: hips, loins, chest, each its share; the head always lies a little higher than the back */ turn('spine_01', 24 * up + 2); turn('spine_02', 20 * up + 3); turn('spine_03', 10 * up + 4); turn('neck_01', 5 + 4 * up); turn('Head', 5 + 3 * up - (this.asleep ? 2 : 0)); if (this.asleep) { turn('neck_01', -10, long); turn('Head', -13, long); }
    turn('thigh_l', 5 + 9 * up); turn('thigh_r', 9 + 9 * up); turn('calf_l', -12 - 14 * up); turn('calf_r', -20 - 12 * up);
    /* arms: down beside her, forearms over the blanket on her lap */ for (const [s, k] of [['l', 1], ['r', -1]] as const) { const at = (n: string) => V().setFromMatrixPosition(b[n + '_' + s].matrixWorld), aim = (n: string, to: string, d: THREE.Vector3) => this.spin(b[n + '_' + s], Q().setFromUnitVectors(at(to).sub(at(n)).normalize(), d.normalize())), out = side.clone().multiplyScalar(k), feet = long.clone().negate(), chest = at('clavicle').sub(V().setFromMatrixPosition(b.spine_02.matrixWorld)).normalize(), down = chest.clone().negate();
      const goal = this.hold[s === 'l' ? 'left' : 'right']; if (goal) { const S = at('upperarm'), a = at('lowerarm').distanceTo(S), c = at('hand').distanceTo(at('lowerarm')), to = goal.clone().sub(S), L = Math.min(to.length(), (a + c) * 0.985), u = to.normalize(), x = (a * a - c * c + L * L) / (2 * L), y = Math.sqrt(Math.max(0, a * a - x * x)), bend = out.clone().addScaledVector(Y, -0.6); bend.addScaledVector(u, -bend.dot(u)).normalize(); const E = S.clone().addScaledVector(u, x).addScaledVector(bend, y); aim('upperarm', 'lowerarm', E.clone().sub(S)); aim('lowerarm', 'hand', S.clone().addScaledVector(u, L).sub(at('lowerarm'))); continue; }
      aim('clavicle', 'upperarm', out.clone().addScaledVector(down, 0.16 + (s === 'l' ? 0.02 : 0)).addScaledVector(Y, 0.02)); aim('upperarm', 'lowerarm', down.clone().addScaledVector(out, 0.42).addScaledVector(Y, -0.10 * (1 - up) - 0.05)); aim('lowerarm', 'hand', feet.clone().addScaledVector(out, s === 'l' ? -0.62 : -0.8).addScaledVector(Y, 0.42 + 0.1 * (1 - up)));
      /* the palm down on the blanket */ const H = at('hand'), palm = at('index_01').sub(H).cross(at('pinky_01').sub(H)).normalize().multiplyScalar(k), f = at('middle_01').sub(H).normalize(), want = Y.clone().addScaledVector(f, -Y.dot(f)).normalize(), a = Math.atan2(V().crossVectors(palm, want).dot(f), palm.dot(want)); this.spin(b['lowerarm_' + s], Q().setFromAxisAngle(f, a * 0.5)); this.spin(b['hand_' + s], Q().setFromAxisAngle(f, a * 0.5)); const f2 = at('middle_01').sub(at('hand')).normalize(); this.spin(b['hand_' + s], Q().setFromUnitVectors(f2, f2.clone().setY(-0.12).normalize())); }
    this.root.updateMatrixWorld(true);
  }
  /** the blanket falls over her as she lies now: over every bone a round back, elsewhere the sheet, and everything soft between. It ends under her arms */
  private cover() {
    const G = this.blanket.geometry, p = G.getAttribute('position'), nx = 57, nz = 73, W = 1.0, B = this.bed, b = this.bones, long = Z.clone().applyAxisAngle(Y, B.yaw), side = X.clone().applyAxisAngle(Y, B.yaw), at = (n: string) => V().setFromMatrixPosition(b[n].matrixWorld), o = V().set(B.x, B.y, B.z), L = (n: string) => { const v = at(n).sub(o); return [v.dot(side), v.y, v.dot(long)] as const; };
    const balls: [number, number, number, number][] = [], seg = (a: string, c: string, r0: number, r1: number, to = 1) => { const A = L(a), C = L(c); for (let i = 0; i <= 10; i++) { const k = i / 10 * to; balls.push([A[0] + (C[0] - A[0]) * k, A[1] + (C[1] - A[1]) * k, A[2] + (C[2] - A[2]) * k, r0 + (r1 - r0) * k]); } }; for (const s of ['l', 'r']) { seg('thigh_' + s, 'calf_' + s, 0.088, 0.066); seg('calf_' + s, 'foot_' + s, 0.066, 0.05); seg('foot_' + s, 'ball_' + s, 0.052, 0.045, 1.4); } seg('pelvis', 'spine_02', 0.125, 0.125); seg('spine_02', 'spine_03', 0.125, 0.13);
    const z1 = L('spine_03')[2] + 0.03, z0 = Math.min(L('ball_l')[2], L('ball_r')[2]) - 0.16, H = new Float32Array(nx * nz); for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const x = (i / (nx - 1) - 0.5) * W, z = z1 + (z0 - z1) * j / (nz - 1); let h = 0.012; for (const c of balls) { const dx = (x - c[0]) / 1.15, dz = z - c[2], q = c[3] * c[3] - dx * dx - dz * dz; if (q > 0) h = Math.max(h, c[1] + Math.sqrt(q) + 0.014); } H[j * nx + i] = h; }
    /* cloth hangs from high to high: smooth, but never under what carries it */ const F = H.slice(); for (let n = 0; n < 26; n++) { const O = H.slice(); for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = (J: number, I: number) => O[Math.min(nz - 1, Math.max(0, J)) * nx + Math.min(nx - 1, Math.max(0, I))], m = (a(j - 1, i) + a(j + 1, i) + a(j, i - 1) + a(j, i + 1)) / 4; H[j * nx + i] = Math.max(F[j * nx + i] - 0.004, m - 0.0006); } }
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const x = (i / (nx - 1) - 0.5) * W, z = z1 + (z0 - z1) * j / (nz - 1), e = Math.max(0, Math.abs(x) - 0.43) / 0.07, fold = 0.006 * Math.sin(x * 17 + Math.sin(z * 9) * 1.7) * Math.sin(z * 8 + x * 4) + 0.004 * Math.sin(x * 31 - z * 13), roll = j < 2 ? -0.02 * (2 - j) / 2 : 0; const v = V().copy(o).addScaledVector(side, x * (1 - 0.0 * e) + 0.006 * Math.sin(z * 14)).addScaledVector(long, z + 0.014 * Math.sin(x * 9 + 1) * (1 - j / nz)).addScaledVector(Y, H[j * nx + i] + fold + 0.004 + roll - 0.11 * e * e); p.setXYZ(j * nx + i, v.x, v.y, v.z); }
    p.needsUpdate = true; G.computeVertexNormals(); this.made = this.up;
  }
  step(dt: number) {
    this.t += dt; this.pose(); const b = this.bones; if (Math.abs(this.made - this.up) > 0.01) this.cover();
    breathe(b, this.face.air, this.face.hard, this.spin, this.bed.yaw + Math.PI);
    /* eyes and head reckon with somebody upright; in bed the look is taken in the frame of her chest */ const words = this.say ? this.say.loud() : undefined; if (this.say && (this.say.left -= dt) <= 0) this.say = null;
    if (this.laugh > 0) { this.laugh -= dt; const k = Math.sin(this.t * 24) * 0.9 * Math.min(1, this.laugh); this.spin(b.spine_03, Q().setFromAxisAngle(X.clone().applyAxisAngle(Y, this.bed.yaw + Math.PI), k * D)); if (this.laugh <= 0) this.face.feels('joy', 0); }
    if (!this.asleep) this.gaze(dt); this.eyes.balls(dt, this.asleep); this.face.step(dt, { lids: this.eyes.lids, blink: this.eyes.blink, words, asleep: this.asleep }); this.eyes.blink = false; this.root.updateMatrixWorld(true); this.pos.set(this.bed.x, this.bed.y, this.bed.z); this.yaw = this.bed.yaw;
  }
  private turn = [0, 0]; private idle: { at: THREE.Vector3; left: number } | null = null;
  private gaze(dt: number) {
    const H = this.bones.Head, f = Z.clone().applyQuaternion(H.getWorldQuaternion(Q())), u = Y.clone().applyQuaternion(H.getWorldQuaternion(Q())), s = V().crossVectors(u, f), h = V().setFromMatrixPosition(H.matrixWorld).addScaledVector(u, 0.04).addScaledVector(f, 0.07); let to = this.far; if (!to) { if (!this.idle || (this.idle.left -= dt) <= 0) this.idle = { left: 1.2 + Math.random() * 3, at: h.clone().addScaledVector(f, 2.2).addScaledVector(s, (Math.random() - 0.5) * 1.6).addScaledVector(u, (Math.random() - 0.7) * 0.8) }; to = this.idle.at; }
    const d = to.clone().sub(h).normalize(), a = Math.atan2(d.dot(s), Math.max(0.05, d.dot(f))), c = Math.asin(THREE.MathUtils.clamp(d.dot(u), -1, 1)), want = [Math.sign(a) * Math.min(0.95, Math.max(0, Math.abs(a) - 0.09)) * this.own, THREE.MathUtils.clamp(c * 0.6 * this.own, -0.32, 0.25)]; for (const i of [0, 1]) this.turn[i] += (want[i] - this.turn[i]) * (1 - Math.exp(-dt * 5));
    for (const [n, k] of [[this.bones.neck_01, 0.4], [H, 0.6]] as const) { this.spin(n, Q().setFromAxisAngle(u, this.turn[0] * k)); this.spin(n, Q().setFromAxisAngle(s, -this.turn[1] * k)); } this.eyes.at.copy(to);
  }
  look(at: THREE.Vector3 | null) { this.far = at ? at.clone() : null; } feels(f: Feeling, k: number) { this.face.feels(f, k); }
  talk(seconds: number, loud: () => number) { this.say = { left: seconds, loud }; }
  /** 'lie', 'sit' (against the pillows) and 'laugh' are what she does; everything else leaves her as she is */ move(m: string) { if (m === 'lie') this.up = 0; else if (m === 'sit') this.up = 1; else if (m === 'laugh') { this.laugh = 2.2; this.face.feels('joy', 1); } }
  sleep(on = true) { this.asleep = on; }
  /** a hand goes to this place in the map (null: back on the blanket) */ reach(side: 'left' | 'right', at: THREE.Vector3 | null) { if (at) this.hold[side] = at.clone(); else delete this.hold[side]; }
  hand(side: 'left' | 'right') { return V().setFromMatrixPosition(this.bones['middle_01_' + side[0]].matrixWorld); } holds() {}
  /** the splinter below her throat, map metres */ get splinter() { const m = this.bones.nora_splinter as THREE.SkinnedMesh; return m.getVertexPosition(0, V()).applyMatrix4(m.matrixWorld); }
  free() { gone(this.root); this.root.removeFromParent(); this.root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; m.geometry.dispose(); const a = m.material as THREE.MeshStandardMaterial; for (const t of [a.map, a.normalMap, a.roughnessMap, a.metalnessMap]) t?.dispose(); a.dispose(); }); }
}
/** knitted wool, plain stitches in two quiet colours, drawn once */
function knit() {
  const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d')!, n = 32, w = 512 / n; g.fillStyle = '#3c4a52'; g.fillRect(0, 0, 512, 512); g.lineCap = 'round';
  for (let j = 0; j < n * 1.25; j++) for (let i = 0; i < n; i++) { const y = j * w * 0.8, x = i * w, band = j % 20, A = band < 3 || band === 5 ? [196, 178, 140] : [92, 112, 122], k = 0.82 + 0.3 * Math.abs(Math.sin(i * 12.9898 + j * 78.233) * 43758.5453 % 1); for (const s of [-1, 1]) { for (const [wd, l] of [[0.44, 0.72], [0.28, 1], [0.08, 1.2]] as const) { g.strokeStyle = `rgb(${A.map((v) => Math.min(255, v * k * l) | 0).join()})`; g.lineWidth = w * wd; g.beginPath(); g.moveTo(x + w / 2 + s * w * 0.32, y - w * 0.12); g.quadraticCurveTo(x + w / 2 + s * w * 0.27, y + w * 0.35, x + w / 2 + s * w * 0.06, y + w * 0.66); g.stroke(); } } }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(4, 5); t.anisotropy = 8; return t;
}
export async function nora(kit: Pick<Kit, 'renderer'>, bed: Bed): Promise<Nora> { const n = await new Nora().load(kit.renderer); Object.assign(n.bed, bed); n.step(1 / 60); return n; }
