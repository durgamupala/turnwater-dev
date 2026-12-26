import { far } from './weigh';
import { BramLife, type Rig } from './bramlife';
import { paper } from './bread';
import { breadLook } from '../next/cosy';
import { calmClip, stillShade } from './calmclip';
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { airOn, Puffs, seeded } from '../next/cine';
import { scan } from '../next/place';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import type { Solid, Solids } from './solids';
import { HALF, PAVE, wx, wz, Y } from './town';
/* Bram the baker, his bread table and his sign. One evening he gives you a loaf; what you hold while you sleep is still there in the
   morning, and what nobody held is not. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), S = 13.9, W = HALF - 1.45;
/** a round country loaf: floured crust, a cross cut into it, the crumb showing where it burst */
export function loafGeo(seed = 1, fine = false) {
  const g = new THREE.SphereGeometry(1, fine ? 120 : 40, fine ? 80 : 28), p = g.getAttribute('position'), c = new Float32Array(p.count * 3), R = seeded(seed), a = R() * 6, v = V(), crust = new THREE.Color(0x74451f), pale = new THREE.Color(0xc9a573), dark = new THREE.Color(0x3a1e0e), k = new THREE.Color();
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const up = v.y, x = v.x * Math.cos(a) - v.z * Math.sin(a), z = v.x * Math.sin(a) + v.z * Math.cos(a), cut = up > 0.25 ? Math.max(Math.exp(-((x / 0.09) ** 2)) * (Math.abs(z) < 0.72 ? 1 : 0), Math.exp(-((z / 0.09) ** 2)) * (Math.abs(x) < 0.72 ? 1 : 0)) : 0, lump = 1 + 0.025 * Math.sin(v.x * 7 + seed) * Math.cos(v.z * 6 + seed * 2) + 0.006 * Math.sin(v.x * 19 + 3 * Math.sin(v.z * 7)) * Math.sin(v.z * 23); p.setXYZ(i, v.x * 0.125 * lump, (up > 0 ? up * 0.092 : up * 0.034) * lump - cut * 0.013 + 0.034, v.z * 0.118 * lump); k.copy(crust).lerp(dark, Math.max(0, up - 0.5) * 0.7 + 0.35 * Math.max(0, Math.sin(v.x * 4 + 3 * Math.sin(v.z * 3 + seed)) * Math.sin(v.z * 5 + 2 * Math.sin(v.x * 6)))).lerp(pale, Math.max(cut * 0.9, up < 0.15 && up > -0.5 ? 0.35 : 0, 0.6 * THREE.MathUtils.smoothstep(up, 0.35, 0.9) * (0.5 + 0.5 * Math.sin(v.x * 13 + 2 * Math.sin(v.z * 9)) * Math.sin(v.z * 11 + 2 * Math.sin(v.x * 7))))); if (fine) k.setRGB(Math.min(1, cut * 1.1), Math.max(0, Math.min(1, up * 0.5 + 0.5)), 0); k.toArray(c, i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeVertexNormals(); return g;
}
/** Neck, chest and hands are painted redder than his face: here they get the face's skin colour. And his waistcoat is dark wool, not a hole. */
/** His eyes were painted nearly black all over: a brown ring round the pupil, darker at its rim. */
function brownEyes(m: THREE.MeshStandardMaterial) {
  if (!/head/.test(m.name) || m.userData.even) return; const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey(); m.userData.even = true;
  m.onBeforeCompile = (s, r) => { was(s, r); s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
{ float e = min(distance(vMapUv, vec2(.5256, .0358)), distance(vMapUv, vec2(.9565, .6906))) / .0134; if (e < 1.) diffuseColor.rgb = mix(mix(vec3(.004), mix(vec3(.115, .055, .023), vec3(.03, .014, .007), smoothstep(.55, .95, e)), smoothstep(.40, .48, e)), diffuseColor.rgb, smoothstep(.92, 1., e)); }`); };
  m.customProgramCacheKey = () => key + 'eyes';
}
function evenSkin(m: THREE.MeshStandardMaterial) {
  if (!/body/.test(m.name)) return; const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey();
  if (m.userData.even) return; m.userData.even = true; m.onBeforeCompile = (s, r) => { was(s, r); s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
{ vec3 c = diffuseColor.rgb; float skin = smoothstep(2.1, 2.7, c.r / max(c.b, .002)) * smoothstep(1.7, 2.05, c.r / max(c.g, .002)) * smoothstep(.05, .1, c.r); diffuseColor.rgb = mix(c + vec3(.034, .027, .022) * (1. - smoothstep(.015, .06, c.g)), c * vec3(1.489, 1.762, 1.891), skin); }`); };
  m.customProgramCacheKey = () => key + 'skin';
}
export class Bram {
  /** what he does with his day, and what he says (bramlife.ts); only behind his own counter */ life = new BramLife(this as unknown as Rig);
  root = new THREE.Group(); at = { x: wx(S + 1.35), z: wz(W + 0.42) }; /** where the loaf for you lies */ loaf = V(wx(S - 0.15), Y + PAVE + 0.86, wz(W - 0.12)); stand: [number, number] = [wx(S - 0.15), wz(W - 0.95)]; mine!: THREE.Mesh; private crust!: THREE.MeshStandardMaterial; private box!: Solid; private body: { x: number; z: number; r: number; give?: number } = { x: 0, z: 0, r: 0.3 }; private yaw = Math.PI; private steam = 0; up = true;
  constructor(private solids: Solids) { }
  /** the loaf for you gets a real loaf's shape and crust; its paper stays */
  wear(m: THREE.Mesh) { this.mine.geometry = m.geometry; this.mine.material = m.material; airOn(this.mine); }
  private inShop = false;
  /** his furnished house stands: he is behind the counter, and the loaf for you lies on it */
  shop(top: number) { this.inShop = true; this.top = top; this.at = { x: wx(13.1), z: wz(9.34) }; this.loaf.set(wx(13.035), top, wz(8.91)); /* clear of the till's corner */ this.stand = [wx(13.1), wz(8.08)]; }
  load(tl: THREE.TextureLoader) {
    const wood = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/wood_d', true, 1), color: 0x9c8468, roughness: 0.85 }), y = Y + PAVE, boards: THREE.BufferGeometry[] = [], B = (w: number, h: number, d: number, x: number, u: number, z: number, r = 0) => { const g = new THREE.BoxGeometry(w, h, d); g.rotateZ(r); g.translate(x, u, z); boards.push(g); };
    for (let i = 0; i < 4; i++) B(1.7, 0.035, 0.168, 0, 0.83, -0.27 + i * 0.18); for (const x of [-0.62, 0.62]) { for (const z of [-0.26, 0.26]) { B(0.05, 0.86, 0.05, x - 0.14, 0.41, z, 0.24); B(0.05, 0.86, 0.05, x + 0.14, 0.41, z, -0.24); } B(0.06, 0.05, 0.6, x, 0.79, 0); }
    const table = new THREE.Mesh(mergeGeometries(boards)!, wood); table.position.set(wx(S), y, wz(W)); table.castShadow = table.receiveShadow = true; if (!this.inShop) this.root.add(table); this.box = this.solids.add({ x: wx(S), z: wz(W), turn: 0, hx: 0.85, hz: 0.36, y0: Y, y1: y + 0.85, thin: true });
    this.crust = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 }); const R = seeded(5), gs = ([[-0.6, 0.13], [-0.32, 0.17], [0.16, 0.16], [0.45, 0.12], [0.62, -0.12], [0.33, -0.14], [-0.55, -0.15], [0.47, 0, 0.1]] as number[][]).map(([x, z, h = 0], i) => { const g = loafGeo(i + 2); g.rotateY(R() * 6); g.translate(x, 0.85 + h, z); return g; }), rest = new THREE.Mesh(mergeGeometries(gs)!, this.crust); rest.position.copy(table.position); rest.castShadow = rest.receiveShadow = true; if (!this.inShop) this.root.add(rest);
    this.mine = new THREE.Mesh(loafGeo(1, true), breadLook()); this.mine.castShadow = true; this.mine.position.copy(this.loaf); this.mine.add(paper()); this.root.add(this.mine); this.mine.traverse((o) => { if ((o as THREE.Mesh).isMesh) far(o as THREE.Mesh, { to: 11, cast: 5, moves: true }); });
    const c = document.createElement('canvas'); c.width = 512; c.height = 128; const x = c.getContext('2d')!; x.fillStyle = '#5a2f22'; x.fillRect(0, 0, 512, 128); x.strokeStyle = '#d9b978'; x.lineWidth = 5; x.strokeRect(10, 10, 492, 108); x.fillStyle = '#ecd29a'; x.font = '700 70px Georgia, "Times New Roman", serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('BAKER', 256, 68); const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 4; const sign = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.56, 0.05), [0, 1, 2, 3, 4, 5].map((i) => (i === 4 || i === 5 ? new THREE.MeshStandardMaterial({ map, roughness: 0.7 }) : new THREE.MeshStandardMaterial({ color: 0x4a2a1e, roughness: 0.8 })))); sign.position.set(wx(12.8), y + 3.05, wz(HALF - 0.84)); sign.castShadow = true; if (!this.inShop) this.root.add(sign);
    this.body.x = this.at.x; this.body.z = this.at.z; this.solids.bodies.push(this.body); if (this.inShop) this.life.begin(); airOn(this.root);
  }
  /** himself, with his own two moves: he stands, and he hands you a loaf */
  async come(gl: THREE.WebGLRenderer) {
    const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(gl), g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).setKTX2Loader(kt).loadAsync('foot/bram3.glb'); kt.dispose(); this.man.add(g.scene); this.root.add(this.man);
    g.scene.traverse((o) => { if (o.name === 'hand_l_attach') this.hand = o; const m = o as THREE.SkinnedMesh; if (!m.isMesh) return; stillShade(m.material as THREE.Material, true, this.seen); (m.material as THREE.Material).userData.calm = true; /* no taming of colours on skin: it takes red for the kite's and made him grey */ m.frustumCulled = false; if (/lod1/.test(m.name + (m.parent?.name ?? ''))) { this.light.push(m); return; } this.fine.push(m); m.receiveShadow = true; m.castShadow = false; for (const b of ['blink_L', 'blink_R']) { const i = m.morphTargetDictionary?.[b]; if (i !== undefined) this.shut.push([m, i]); } });
    this.mix = new THREE.AnimationMixer(g.scene); const clip = (n: string) => g.animations.find((a) => a.name === n)!; this.idle = this.mix.clipAction(calmClip(clip('Idle'), 0.12)); this.idle.play(); this.gives = this.mix.clipAction(/* untouched: the loaf is keyed to his palms */ clip('Give_Loaf')); this.gives.setLoop(THREE.LoopOnce, 1); this.gives.timeScale = Bram.PACE; this.gives.clampWhenFinished = true; airOn(this.man); for (const m of [...this.fine, ...this.light]) { evenSkin(m.material as THREE.MeshStandardMaterial); brownEyes(m.material as THREE.MeshStandardMaterial); }
    { /* the dark where he meets the floor */ const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d')!, r = x.createRadialGradient(32, 32, 2, 32, 32, 31); r.addColorStop(0, 'rgba(0,0,0,.85)'); r.addColorStop(0.55, 'rgba(0,0,0,.5)'); r.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = r; x.fillRect(0, 0, 64, 64); const mat = new THREE.MeshBasicMaterial({ color: 0, map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, fog: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -12 }), geo = new THREE.PlaneGeometry(0.3, 0.46).rotateX(-Math.PI / 2); g.scene.traverse((o) => { if (o.name === 'foot_l' || o.name === 'foot_r') { const ball = g.scene.getObjectByName(o.name.replace('foot', 'ball'))!, m = new THREE.Mesh(geo, mat); m.renderOrder = 1; this.root.add(m); this.soles.push([o, ball, m]); } }); }
  }
  /** each foot, its ball, and the dark under it */ private soles: [THREE.Object3D, THREE.Object3D, THREE.Mesh][] = [];
  private man = new THREE.Group(); private hand: THREE.Object3D | null = null; private mix: THREE.AnimationMixer | null = null; private gives: THREE.AnimationAction | null = null; private idle: THREE.AnimationAction | null = null; private shut: [THREE.Mesh, number][] = []; /** close up, and from across the street */ private fine: THREE.Mesh[] = []; private light: THREE.Mesh[] = []; private lid = 2; /** seconds since he began to hand it over */ private giving = -1;
  /** how much faster than recorded he hands it over, and when he lets go (frame 84 of 30 a second) */ static readonly PACE = 1.2; static readonly RELEASE = 84 / 30 / Bram.PACE;
  /** he takes the loaf from the counter with both hands, lifts it and holds it out; take it from him at RELEASE */
  give() { if (!this.gives) return; this.giving = 0; this.life.serve = 0; this.gives.reset().play(); this.gives.crossFadeFrom(this.idle!, 0.2, false); }
  /** he stands at his counter with free hands (called while you wait for the loaf: he comes) */ ready(dt: number) { if (!this.inShop || !this.mix) return true; this.life.serve = 0.5; this.waits += dt; return this.life.ready() || this.waits > 6; } private waits = 0;
  /** he, his house and his bread are here, or never were */
  set(up: boolean) { this.up = up; this.waits = 0; if (!up) this.life.silence(); this.root.visible = up; this.box.off = !up || this.inShop; /* behind his counter he stands close to it, so that you can pass between him and his shelves */ this.body.r = up ? (this.inShop ? 0.22 : 0.3) : -9; }
  /** a warm loaf smokes a little in the cold morning */
  warm(dt: number, hand: THREE.Object3D, puffs: Puffs) { this.steam -= dt; if (this.steam > 0) return; this.steam = 0.06; const p = this.mine.getWorldPosition(V()); void hand; puffs.add({ p: p.add(V((Math.random() - 0.5) * 0.1, 0.09, (Math.random() - 0.5) * 0.1)), v: V(0, 0.12, 0), life: 1.3, size: 0.05, grow: 1.1, drag: 0.6, up: 0.1, col: new THREE.Color(0.75, 0.74, 0.72), a: 0.025 }); }
  /** The bone of the clip is the middle of the loaf on every frame, but his recorded counter is another one. So his arms go on to where the loaf
      really lies, take it, and hold it out as far as you can reach: hands and loaf always make the same way together. */
  private carry(t: number) {
    this.man.updateWorldMatrix(true, true); const ss = THREE.MathUtils.smoothstep, get = ss(t, 0.02, 0.36) * (1 - ss(t, 0.6, 1.25)), give = ss(t, 1.1, 1.75) * (1 - ss(t, Bram.RELEASE + 0.12, Bram.RELEASE + 0.6)), side = V(Math.cos(this.yaw), 0, -Math.sin(this.yaw));
    /* he bends over his counter a little, his eyes stay where they were */ this.turn('spine_01', side, 0.2 * get + 0.17 * give); this.turn('spine_02', side, 0.2 * get + 0.17 * give); this.turn('neck_01', side, -0.22 * get - 0.24 * give); const up = V(0, 0.062, 0), bone = this.hand!.getWorldPosition(V()), rest = this.loaf.clone().add(up).sub(bone), out = V(this.stand[0], this.loaf.y + 0.17, this.at.z + (this.stand[1] - this.at.z) * 0.43).add(up).sub(bone);
    const d = rest.multiplyScalar(get).addScaledVector(out, give);
    for (const e of ['l', 'r'] as const) { this.arm(e, d); if (!this.inShop) continue; /* over the edge of his counter, not through it: whatever of the hand is past the edge must be above the wood */ let up2 = 0; for (const [n, r] of [['hand_', 0.032], ['middle_01_', 0.022], ['middle_03_', 0.012], ['middle_04_leaf_', 0.008], ['pinky_04_leaf_', 0.008], ['thumb_04_leaf_', 0.008]] as const) { const p = V().setFromMatrixPosition(this.joint(n + e).matrixWorld); up2 = Math.max(up2, (this.loaf.y + r - p.y) * ss(p.z, wz(9.15), wz(9.075))); } if (up2 > 0.0005) this.arm(e, V(0, up2, 0)); } if (this.mine.parent !== this.root || t > Bram.RELEASE) return;
    this.mine.position.lerpVectors(this.loaf, this.hand!.getWorldPosition(V()).sub(up), ss(t, 0.42, 0.75));
  }
  private joints = new Map<string, THREE.Object3D>(); private joint(k: string) { if (!this.joints.has(k)) this.joints.set(k, this.man.getObjectByName(k)!); return this.joints.get(k)!; }
  private eyes = V(); /** where his face is, while he is there (nothing may be drawn over it) */ face() { return this.up && this.mix ? this.joint('Head').getWorldPosition(this.eyes) : null; }
  private turn(k: string, axis: THREE.Vector3, a: number) { if (Math.abs(a) < 1e-4) return; const o = this.joint(k), P = o.parent!.getWorldQuaternion(new THREE.Quaternion()), q = new THREE.Quaternion().setFromAxisAngle(axis, a); o.quaternion.premultiply(P.clone().invert().multiply(q).multiply(P)); o.updateWorldMatrix(false, true); }
  /** shoulder and elbow turn so that the hand lands `d` further on, the way it was turned before */
  private arm(e: 'l' | 'r', d: THREE.Vector3) {
    const [a, b, c] = ['upperarm_', 'lowerarm_', 'hand_'].map((n) => this.joint(n + e)), at = (o: THREE.Object3D) => V().setFromMatrixPosition(o.matrixWorld), was = c.getWorldQuaternion(new THREE.Quaternion());
    const A = at(a), B = at(b), C = at(c), l1 = A.distanceTo(B), l2 = B.distanceTo(C), t = C.clone().add(d).sub(A), L = Math.min(t.length(), (l1 + l2) * 0.985); t.normalize(); const x = (l1 * l1 + L * L - l2 * l2) / (2 * L), p = B.clone().sub(A); p.addScaledVector(t, -p.dot(t)).normalize(); const E = A.clone().addScaledVector(t, x).addScaledVector(p, Math.sqrt(Math.max(0, l1 * l1 - x * x))), T = A.clone().addScaledVector(t, L);
    const spin = (o: THREE.Object3D, from: THREE.Vector3, to: THREE.Vector3) => { const P = o.parent!.getWorldQuaternion(new THREE.Quaternion()), q = new THREE.Quaternion().setFromUnitVectors(from.normalize(), to.normalize()); o.quaternion.premultiply(P.clone().invert().multiply(q).multiply(P)); o.updateWorldMatrix(false, true); };
    spin(a, B.sub(A), E.sub(A)); const B2 = at(b); spin(b, at(c).sub(B2), T.sub(B2)); c.quaternion.copy(b.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(was)); c.updateWorldMatrix(false, true);
  }
  /** the top of his counter */ private top = 0; private rest = new Map<THREE.Object3D, THREE.Quaternion>();
  /** he stands close to his counter: a hand that would hang into it hangs before it, by as much as it needs and no more */
  private lean() {
    this.man.updateWorldMatrix(true, true); const at = (n: string) => V().setFromMatrixPosition(this.joint(n).matrixWorld), EDGE = wz(9.085), F = V(Math.sin(this.yaw), 0, Math.cos(this.yaw)); if (this.giving >= 0) return;
    for (const e of ['l', 'r'] as const) { if (e === 'r' && this.life.hands) /* it lies on the wood, or is on its way there over the edge */ continue; let deep = 0; for (const [n, r] of [['hand_', 0.045], ['pinky_01_', 0.03], ['middle_01_', 0.035], ['middle_03_', 0.022], ['index_04_leaf_', 0.016], ['pinky_04_leaf_', 0.016], ['thumb_02_', 0.022], ['thumb_04_leaf_', 0.016]] as const) { const p = at(n + e); if (p.y < this.top + 0.04) deep = Math.max(deep, p.z + r - EDGE); } if (deep < 0.001) continue;
      for (const n of ['upperarm_', 'lowerarm_', 'hand_']) { const o = this.joint(n + e); this.rest.set(o, o.quaternion.clone()); } this.arm(e, V(0, 0.01, -deep).addScaledVector(F, deep * 0.5)); }
  }
  /** 1 = there, less = he melts away while he stands between the camera and you */ private seen = { value: 1 }; /** for how long he has hidden you now, s */ private covers = 0;
  before(dt: number, you: { x: number; z: number }, cam?: THREE.Vector3, camYaw = 0) {
    if (cam) { const ux = you.x - cam.x, uz = you.z - cam.z, L = ux * ux + uz * uz, s = ((this.at.x - cam.x) * ux + (this.at.z - cam.z) * uz) / Math.max(L, 1e-3), off = s > 0.02 && s < 1.02 ? Math.hypot(cam.x + ux * s - this.at.x, cam.z + uz * s - this.at.z) : 9, near = Math.hypot(this.at.x - cam.x, this.at.z - cam.z), was = this.seen.value < 0.5, /* only when he really stands before you, or the lens would go through him, and then he is gone at once: half of him looked like a ghost */ covers = this.covers = off < (was ? 0.2 : 0.13) ? this.covers + dt : 0, to = (covers > 0.8 || near < (was ? 0.46 : 0.36)) && this.giving < 0 ? 0 : 1; this.seen.value += Math.max(-dt * 20, Math.min(dt * 12, to - this.seen.value)); }
    this.man.visible = this.up; if (!this.up || !this.mix) return; const far = Math.hypot(you.x - this.at.x, you.z - this.at.z); if (this.inShop) this.life.drive(dt, you); else { const to = far < 7 ? Math.atan2(you.x - this.at.x, you.z - this.at.z) : 0, e = Math.atan2(Math.sin(to - this.yaw), Math.cos(to - this.yaw)); this.yaw += Math.sign(e) * Math.min(Math.abs(e), dt * (this.giving < 0 ? 1.8 : 3)); }
    this.man.position.set(this.at.x, this.inShop ? /* his soles on the boards */ this.solids.floor(this.at.x, this.at.z, Y + 0.6) + 0.018 : this.solids.ground(this.at.x, this.at.z), this.at.z); this.man.rotation.y = this.yaw; for (const m of this.fine) m.visible = far < 3.8; for (const m of this.light) m.visible = far >= 3.8 && far < 26; if (far > 26) return; for (const [o, q] of this.rest) o.quaternion.copy(q); this.rest.clear(); this.life.undo(); this.mix.update(dt); if (this.inShop) { this.life.pose(dt, cam, camYaw); this.lean(); } if (this.soles.length) { this.man.updateWorldMatrix(true, true); const y = this.man.position.y - (this.inShop ? 0.018 : 0) + 0.004; for (const [a, b, m] of this.soles) { const p = V().setFromMatrixPosition(a.matrixWorld), q = V().setFromMatrixPosition(b.matrixWorld); m.position.set(p.x + (q.x - p.x) * 0.75, y, p.z + (q.z - p.z) * 0.75); m.rotation.y = Math.atan2(q.x - p.x, q.z - p.z); } }
    this.lid -= dt; if (this.life.blink) { this.life.blink = false; if (this.lid > 0) this.lid = 0; } if (this.lid < -0.17) this.lid = 1.6 + Math.random() * 3.6; const k = this.lid < 0 ? Math.max(0, 1 - Math.abs(this.lid + 0.075) / 0.075) : 0; for (const [m, i] of this.shut) m.morphTargetInfluences![i] = k + (1 - k) * this.life.lids;
    if (this.giving >= 0) { this.giving += dt; if (this.giving > 3.0) { this.giving = -1; this.idle!.reset().play(); this.idle!.crossFadeFrom(this.gives!, 0.3, false); } else if (this.hand) this.carry(this.giving); }
  }
}
