import { far } from './weigh';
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
export class Bram {
  root = new THREE.Group(); at = { x: wx(S + 1.35), z: wz(W + 0.42) }; /** where the loaf for you lies */ loaf = V(wx(S - 0.15), Y + PAVE + 0.86, wz(W - 0.12)); stand: [number, number] = [wx(S - 0.15), wz(W - 0.95)]; mine!: THREE.Mesh; private crust!: THREE.MeshStandardMaterial; private box!: Solid; private body = { x: 0, z: 0, r: 0.3 }; private yaw = Math.PI; private steam = 0; up = true;
  constructor(private solids: Solids) { }
  private inShop = false;
  /** his furnished house stands: he is behind the counter, and the loaf for you lies on it */
  shop(top: number) { this.inShop = true; this.at = { x: wx(13.1), z: wz(9.42) }; this.loaf.set(wx(13.1), top, wz(8.72)); this.stand = [wx(13.1), wz(8.08)]; }
  load(tl: THREE.TextureLoader) {
    const wood = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/wood_d', true, 1), color: 0x9c8468, roughness: 0.85 }), y = Y + PAVE, boards: THREE.BufferGeometry[] = [], B = (w: number, h: number, d: number, x: number, u: number, z: number, r = 0) => { const g = new THREE.BoxGeometry(w, h, d); g.rotateZ(r); g.translate(x, u, z); boards.push(g); };
    for (let i = 0; i < 4; i++) B(1.7, 0.035, 0.168, 0, 0.83, -0.27 + i * 0.18); for (const x of [-0.62, 0.62]) { for (const z of [-0.26, 0.26]) { B(0.05, 0.86, 0.05, x - 0.14, 0.41, z, 0.24); B(0.05, 0.86, 0.05, x + 0.14, 0.41, z, -0.24); } B(0.06, 0.05, 0.6, x, 0.79, 0); }
    const table = new THREE.Mesh(mergeGeometries(boards)!, wood); table.position.set(wx(S), y, wz(W)); table.castShadow = table.receiveShadow = true; if (!this.inShop) this.root.add(table); this.box = this.solids.add({ x: wx(S), z: wz(W), turn: 0, hx: 0.85, hz: 0.36, y0: Y, y1: y + 0.85, thin: true });
    this.crust = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 }); const R = seeded(5), gs = ([[-0.6, 0.13], [-0.32, 0.17], [0.16, 0.16], [0.45, 0.12], [0.62, -0.12], [0.33, -0.14], [-0.55, -0.15], [0.47, 0, 0.1]] as number[][]).map(([x, z, h = 0], i) => { const g = loafGeo(i + 2); g.rotateY(R() * 6); g.translate(x, 0.85 + h, z); return g; }), rest = new THREE.Mesh(mergeGeometries(gs)!, this.crust); rest.position.copy(table.position); rest.castShadow = rest.receiveShadow = true; if (!this.inShop) this.root.add(rest);
    this.mine = new THREE.Mesh(loafGeo(1, true), breadLook()); this.mine.castShadow = true; this.mine.position.copy(this.loaf); this.mine.add(paper()); this.root.add(this.mine); this.mine.traverse((o) => { if ((o as THREE.Mesh).isMesh) far(o as THREE.Mesh, { to: 11, cast: 5, moves: true }); });
    const c = document.createElement('canvas'); c.width = 512; c.height = 128; const x = c.getContext('2d')!; x.fillStyle = '#5a2f22'; x.fillRect(0, 0, 512, 128); x.strokeStyle = '#d9b978'; x.lineWidth = 5; x.strokeRect(10, 10, 492, 108); x.fillStyle = '#ecd29a'; x.font = '700 70px Georgia, "Times New Roman", serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('BAKER', 256, 68); const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 4; const sign = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.56, 0.05), [0, 1, 2, 3, 4, 5].map((i) => (i === 4 || i === 5 ? new THREE.MeshStandardMaterial({ map, roughness: 0.7 }) : new THREE.MeshStandardMaterial({ color: 0x4a2a1e, roughness: 0.8 })))); sign.position.set(wx(12.8), y + 3.05, wz(HALF - 0.84)); sign.castShadow = true; if (!this.inShop) this.root.add(sign);
    this.body.x = this.at.x; this.body.z = this.at.z; this.solids.bodies.push(this.body); airOn(this.root);
  }
  /** himself, with his own two moves: he stands, and he hands you a loaf */
  async come(gl: THREE.WebGLRenderer) {
    const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(gl), g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).setKTX2Loader(kt).loadAsync('foot/bram1.glb'); kt.dispose(); this.man.add(g.scene); this.root.add(this.man);
    g.scene.traverse((o) => { if (o.name === 'hand_l_attach') this.hand = o; const m = o as THREE.SkinnedMesh; if (!m.isMesh) return; stillShade(m.material as THREE.Material); m.frustumCulled = false; if (/lod1/.test(m.name + (m.parent?.name ?? ''))) { this.light.push(m); return; } this.fine.push(m); m.receiveShadow = true; m.castShadow = false; for (const b of ['blink_L', 'blink_R']) { const i = m.morphTargetDictionary?.[b]; if (i !== undefined) this.shut.push([m, i]); } });
    this.mix = new THREE.AnimationMixer(g.scene); const clip = (n: string) => g.animations.find((a) => a.name === n)!; this.idle = this.mix.clipAction(calmClip(clip('Idle'), 0.12)); this.idle.play(); this.gives = this.mix.clipAction(calmClip(clip('Give_Loaf'), 0.03, false)); this.gives.setLoop(THREE.LoopOnce, 1); airOn(this.man);
    { /* the dark where he meets the floor */ const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d')!, r = x.createRadialGradient(32, 32, 2, 32, 32, 31); r.addColorStop(0, 'rgba(0,0,0,.85)'); r.addColorStop(0.55, 'rgba(0,0,0,.5)'); r.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = r; x.fillRect(0, 0, 64, 64); const mat = new THREE.MeshBasicMaterial({ color: 0, map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, fog: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -12 }), geo = new THREE.PlaneGeometry(0.3, 0.46).rotateX(-Math.PI / 2); g.scene.traverse((o) => { if (o.name === 'foot_l' || o.name === 'foot_r') { const ball = g.scene.getObjectByName(o.name.replace('foot', 'ball'))!, m = new THREE.Mesh(geo, mat); m.renderOrder = 1; this.root.add(m); this.soles.push([o, ball, m]); } }); }
  }
  /** each foot, its ball, and the dark under it */ private soles: [THREE.Object3D, THREE.Object3D, THREE.Mesh][] = [];
  private man = new THREE.Group(); private hand: THREE.Object3D | null = null; private mix: THREE.AnimationMixer | null = null; private gives: THREE.AnimationAction | null = null; private idle: THREE.AnimationAction | null = null; private shut: [THREE.Mesh, number][] = []; /** close up, and from across the street */ private fine: THREE.Mesh[] = []; private light: THREE.Mesh[] = []; private lid = 2; /** seconds since he began to hand it over */ private giving = -1;
  /** he takes the loaf from the counter and holds it out; take it from his hand after about 1.1 s */
  give() { if (!this.gives) return; this.giving = 0; this.gives.reset().play(); this.gives.crossFadeFrom(this.idle!, 0.2, false); }
  /** he, his house and his bread are here, or never were */
  set(up: boolean) { this.up = up; this.root.visible = up; this.box.off = !up || this.inShop; this.body.r = up ? 0.3 : -9; }
  /** a warm loaf smokes a little in the cold morning */
  warm(dt: number, hand: THREE.Object3D, puffs: Puffs) { this.steam -= dt; if (this.steam > 0) return; this.steam = 0.06; const p = this.mine.getWorldPosition(V()); void hand; puffs.add({ p: p.add(V((Math.random() - 0.5) * 0.1, 0.09, (Math.random() - 0.5) * 0.1)), v: V(0, 0.12, 0), life: 1.3, size: 0.05, grow: 1.1, drag: 0.6, up: 0.1, col: new THREE.Color(0.75, 0.74, 0.72), a: 0.025 }); }
  before(dt: number, you: { x: number; z: number }) {
    this.man.visible = this.up; if (!this.up || !this.mix) return; const far = Math.hypot(you.x - this.at.x, you.z - this.at.z), to = far < 7 ? Math.atan2(you.x - this.at.x, you.z - this.at.z) : 0, e = Math.atan2(Math.sin(to - this.yaw), Math.cos(to - this.yaw)); this.yaw += Math.sign(e) * Math.min(Math.abs(e), dt * (this.giving < 0 ? 1.8 : 3));
    this.man.position.set(this.at.x, this.inShop ? /* his soles on the boards */ this.solids.floor(this.at.x, this.at.z, Y + 0.6) + 0.018 : this.solids.ground(this.at.x, this.at.z), this.at.z); this.man.rotation.y = this.yaw; for (const m of this.fine) m.visible = far < 3.8; for (const m of this.light) m.visible = far >= 3.8 && far < 26; if (far > 26) return; this.mix.update(dt); if (this.soles.length) { this.man.updateWorldMatrix(true, true); const y = this.man.position.y - (this.inShop ? 0.018 : 0) + 0.004; for (const [a, b, m] of this.soles) { const p = V().setFromMatrixPosition(a.matrixWorld), q = V().setFromMatrixPosition(b.matrixWorld); m.position.set(p.x + (q.x - p.x) * 0.75, y, p.z + (q.z - p.z) * 0.75); m.rotation.y = Math.atan2(q.x - p.x, q.z - p.z); } }
    this.lid -= dt; if (this.lid < -0.17) this.lid = 1.6 + Math.random() * 3.6; const k = this.lid < 0 ? Math.max(0, 1 - Math.abs(this.lid + 0.075) / 0.075) : 0; for (const [m, i] of this.shut) m.morphTargetInfluences![i] = k;
    if (this.giving >= 0) { this.giving += dt; if (this.giving > 2.7) { this.giving = -1; this.idle!.reset().play(); this.idle!.crossFadeFrom(this.gives!, 0.3, false); } else if (this.hand && this.mine.parent === this.root) { this.man.updateWorldMatrix(true, true); const p = this.hand.getWorldPosition(V()); p.y += 0.075; const q = Math.min(1, Math.max(0, (this.giving - 0.35) / 0.4)); this.mine.position.lerpVectors(this.loaf, p, q * q * (3 - 2 * q)); } }
  }
}
