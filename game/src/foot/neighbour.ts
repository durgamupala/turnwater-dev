import { putHands, type Hands, type Skinned } from './skinhand';
import { darkSpots } from './spots';
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { airOn } from '../next/cine';
import { calmClip, stillShade } from './calmclip';
import type { Skin } from './skin';
import type { Solids } from './solids';
import { Hem } from './hem';
import { Stops } from './stops';
import { wx, wz } from './town';
/* Somebody else who lives here: an old engineer who takes his walk along your side of the street and back. He lets you pass, looks at you
   when you come near, and turns round when you stay in his way. His shoes hold the stones: a foot that is down stays where it is while the
   body goes on over it, and when he stands still he puts his feet right with small steps. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
/** His way, street metres: up the gutter side, a wide turn at each end. It ends before your door: there he stood between you and the picture. */
const WAY = [[34, -4.75], [30, -4.75], [25, -4.75], [22, -4.8], [20.3, -4.7], [18.8, -4.3], [17.5, -3.5], [17.1, -2.5], [17.9, -1.9], [18.9, -2.3], [19.6, -3.6], [20.6, -4.65], [22, -4.8], [25, -4.75], [29, -4.7], [31.5, -4.1], [33.2, -3], [34.8, -2.4], [36, -3.1], [35.6, -4.3]];
/** who it is: the file, the way there and back, the speed that fits the recorded steps, m/s, and up to where the near figure is drawn, m */
interface Who { file: string; /** her hands: real ones with nails, in this size and skin */ hands?: Skinned; way: number[][]; pace: number; near: number; /** the way is a round, or goes there and back with a rest at both ends, s */ rest?: number; /** what holds the eyes at the near end of it */ face?: number[]; /** a shy one: comes no nearer than this, m, and runs home along this way, at this speed */ shy?: number; /** her skirt is wide: the arms swing this much further out, walking and running, rad */ wide?: [number, number]; home?: number[][]; run?: number; /** how thick an arm in its sleeve is, 1 for a child's (stops.ts) */ /** how near he comes, m: her skirt, and what both carry before them */ room?: number; arm?: number; /** how her skirt hangs, where it is not a child's (hem.ts) */ hem?: ConstructorParameters<typeof Hem>[1] }
export const ENGINEER: Who = { file: 'foot/senior.glb', hands: { size: 1.02, tint: new THREE.Color(0.95, 0.88, 0.84), deep: 1.5 }, way: WAY, pace: 1.08, near: 9 };
/** Pia, ten: she stands at the baker's door, walks down to the quiet end of the street and back, and when you come close she runs home, between the last house and the garden wall */
export const PIA: Who = { file: 'foot/pia.glb', hands: { size: 0.78, from: 0.018, tint: new THREE.Color(1.06, 1.03, 1.02), deep: 0.35 }, room: 0.64, way: [[14.95, 6.05], [13.7, 5.7], [12.4, 5], [11.2, 4.3], [9.2, 3.7], [6, 2.8], [2.6, 2.3], [0.4, 2.7]], pace: 0.95, near: 7, rest: 7, face: [15.2, 8], shy: 5.8, home: [[-0.6, 3.4], [-3, 4.8], [-5.6, 4.9], [-7.5, 5], [-8.15, 6], [-8.05, 9], [-8, 16], [-7.7, 17.9], [-6.6, 18.3]], run: 2.9, wide: [0.38, 0.6] };
/** Old Tove, on the morning when only her doorstep is left: she stands before it, sweeps, and stays (tovelife.ts) */
export const TOVE: Who = { file: 'foot/tove.glb', hands: { size: 0.92, from: -0.03, cloth: /coat/, tint: new THREE.Color(0.98, 0.93, 0.9), deep: 2 }, way: [[27.45, 24.3], [27.05, 24.3]], pace: 0.8, near: 7, rest: 7, arm: 1.05, room: 0.64, hem: { out: 0.13, long: 0.84, thigh: 0.074, knee: 0.068, calf: 0.060, ankle: 0.062, hip: 0.35, tone: [1, 1, 1, 0.62, 1.04] } };
/** a sole is down below this height, m, and up above the second */ const DOWN = 0.03, UP = 0.045; /** the ankle's height when the heel meets the ground */ const HEEL = 0.1;
interface Foot { side: 'l' | 'r'; /** which part of the shoe is held */ on: 'heel' | 'ball'; /** and where */ pin: THREE.Vector3 | null; /** what is left of the way back from there to the recorded step */ off: THREE.Vector3; /** seconds since it was let go */ t: number; lift: number; /** the stone under it */ up: number }
/** dark wool is not a hole in the picture */
function wool(m: THREE.MeshStandardMaterial) {
  if (m.userData.wool) return; m.userData.wool = true; const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey();
  m.onBeforeCompile = (s, r) => { was(s, r); s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb += vec3(.030, .026, .022) * (1. - smoothstep(.02, .08, diffuseColor.g));'); };
  m.customProgramCacheKey = () => key + 'wool';
}
/** Cloth that has no seams in its picture: the wool is laid on from three sides by where a point is on the figure at rest (a tile of `tile` of its measure), and its threads catch the light */
function woollen(m: THREE.MeshStandardMaterial, tile = 0.2) {
  if (m.userData.woollen) return; m.userData.woollen = true; const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey(); if (m.map) { m.map.wrapS = m.map.wrapT = THREE.RepeatWrapping; m.map.anisotropy = 4; m.map.needsUpdate = true; }
  m.onBeforeCompile = (s, r) => { was(s, r); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt; varying vec3 vOut;').replace('#include <begin_vertex>', `#include <begin_vertex>\nvAt = position / ${tile.toFixed(3)}; vOut = normal;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt; varying vec3 vOut; float wool0 = 0.;').replace('#include <map_fragment>', `{ vec3 w = pow(abs(normalize(vOut)), vec3(4.)); w /= w.x + w.y + w.z; vec3 c = texture2D(map, vAt.zy).rgb * w.x + texture2D(map, vAt.xz + .37).rgb * w.y + texture2D(map, vAt.xy + .71).rgb * w.z; wool0 = c.r; diffuseColor.rgb *= c * 1.06; }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ vec3 px = dFdx(-vViewPosition), py = dFdy(-vViewPosition); float hx = dFdx(wool0), hy = dFdy(wool0), k = .006; vec3 r1 = cross(py, normal), r2 = cross(normal, px); float det = dot(px, r1); vec3 g = sign(det) * (hx * r1 + hy * r2) * k; normal = normalize(max(abs(det), 1e-9) * normal - g); }`); };
  m.customProgramCacheKey = () => key + 'woollen'; }
export class Neighbour {
  /** her skirt lies on her legs (hem.ts); his arms stop at his own clothes (stops.ts) */ hem: Hem | null = null; stops: Stops | null = null;
  /** dark under his shoes and under him: in the evening he looked pasted on the street */ private spots = darkSpots(3);
  root = new THREE.Group(); private man = new THREE.Group(); private mix: THREE.AnimationMixer | null = null; private walk!: THREE.AnimationAction; private run: THREE.AnimationAction | null = null; private idle!: THREE.AnimationAction;
  private fine: THREE.Mesh[] = []; private light: THREE.Mesh[] = []; private shut: [THREE.Mesh, number][] = []; private bones = new Map<string, THREE.Object3D>(); private keep = new Map<THREE.Object3D, THREE.Quaternion>();
  private way!: THREE.CatmullRomCurve3; private long = 0; /** 0 up and down, 1 running home, 2 indoors */ private off = 0; private rest = 0; /** metres along his way */ along = 0; private dir = 1;
  private body: Solids['bodies'][number] = { x: 0, z: 0, r: -9 }; private v = 0; private yaw = 0; private wait = 0; private gaze = 0; private lid = 2; private here = false; private seen = { value: 1 }; private covers = 0;
  private feet: Foot[] = (['l', 'r'] as const).map((side) => ({ side, on: 'ball', pin: null, off: V(), t: 9, lift: 0, up: 0 }));
  /** she has a place and something to do there (pialife.ts): stands at `post`, turned as `want` says, until she is sent home */ life: { want: number; plan(dt: number, you: { x: number; y: number; z: number }): void; pose(dt: number, run: number, cam: THREE.Vector3, camYaw: number, near: boolean): void } | null = null; post: number[] | null = null; camYaw = 0;
  get ready() { return !!this.mix; } get gone() { return this.off; }
  /** what pialife.ts works with */ get rig() { const n = this; return { man: this.man, root: this.root, get yaw() { return n.yaw; }, face: this.fine, bone: (k: string) => this.bone(k), save: (o: THREE.Object3D) => this.save(o) }; }
  /** home she runs, from where she stands */ private home() { const p = this.way.getPointAt(this.part()); this.off = 1; this.go([p.clone(), ...[...this.who.way, ...this.who.home!].filter(([s]) => wx(s) < p.x - 0.5).map(([s, w]) => V(wx(s), 0, wz(w)))], false); this.rest = 0; }
  leave() { if (!this.off && this.here) this.home(); }
  constructor(private solids: Solids, private who: Who = ENGINEER) { this.root.visible = false; this.root.add(this.man, this.spots); this.spots.visible = false; this.go(who.way.map(([s, w]) => V(wx(s), 0, wz(w))), !who.rest); if (who.room) this.body.most = 0.06; solids.bodies.push(this.body); }
  private go(p: THREE.Vector3[], round: boolean) { this.way = new THREE.CatmullRomCurve3(p, round, 'centripetal'); this.way.arcLengthDivisions = 600; this.long = this.way.getLength(); this.along = 0; this.dir = 1; }
  /** 0 to 1 along the way: a round begins again, a way there and back ends */
  private part() { const u = this.along / this.long; return this.way.closed ? (u % 1 + 1) % 1 : Math.max(0, Math.min(1, u)); }
  /** real hands with nails */ hands: Hands | null = null;
  async load(gl: THREE.WebGLRenderer) {
    const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(gl), g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).setKTX2Loader(kt).loadAsync(this.who.file); kt.dispose();
    g.scene.traverse((o) => {
      this.bones.set(o.name, o); const m = o as THREE.SkinnedMesh; if (!m.isMesh) return; const a = m.material as THREE.MeshStandardMaterial; stillShade(a, true, this.seen); a.userData.calm = true; /* the grade would take his skin for the kite's red */ a.metalness = 0; a.roughness = 1; if (/body/.test(a.name)) wool(a); if (/coat/.test(a.name)) woollen(a);
      m.frustumCulled = false; m.castShadow = m.receiveShadow = true; if (/lod1/.test(m.name + (m.parent?.name ?? ''))) { this.light.push(m); return; } this.fine.push(m); { const i = m.morphTargetDictionary?.smile; if (i !== undefined && this.who.shy) m.morphTargetInfluences![i] = 0.3; } for (const b of ['blink_L', 'blink_R']) { const i = m.morphTargetDictionary?.[b]; if (i !== undefined) this.shut.push([m, i]); }
    });
    this.man.add(g.scene); if (this.who.hands) { this.hands = await putHands(g.scene, (n) => this.bones.get(n), { far: true, ...this.who.hands }, gl, g.animations, this.seen); if (this.hands) this.fine.push(this.hands.l, this.hands.r); }
    const worn = [...this.fine, ...this.light].filter((m) => m.geometry.getAttribute('_skirt')); if (worn.length) { this.hem = new Hem((k) => this.bone(k), this.who.hem); this.man.updateWorldMatrix(true, true); for (const m of worn as THREE.SkinnedMesh[]) { this.hem.dress(m, undefined, this.fine.includes(m)); this.hem.shade(m); } }
    { const body = (this.fine.find((m) => /coat/.test((m.material as THREE.Material).name)) ?? this.fine.find((m) => /body/.test((m.material as THREE.Material).name) && !/pencil/.test(m.name))) as THREE.SkinnedMesh | undefined; this.man.updateWorldMatrix(true, true); if (body) this.stops = new Stops((k) => this.bone(k), (o) => this.save(o), body, this.hem, this.who.arm ?? (this.who.shy ? 1 : 1.35)); }
    this.mix = new THREE.AnimationMixer(g.scene); const clip = (n: string) => g.animations.find((a) => a.name === n)!;
    this.walk = this.mix.clipAction(calmClip(clip('Walk'), 0.02)); this.idle = this.mix.clipAction(calmClip(clip('Idle'), 0.12)); this.walk.play(); this.idle.play(); if (this.who.run) { this.run = this.mix.clipAction(calmClip(clip('Run'), 0.02)); this.run.play(); this.run.setEffectiveWeight(0); } airOn(this.root);
  }
  /** he is out for his walk, or at home; he comes at the end of the street that is further from you */
  private come(on: boolean, you: { x: number }) { if (on === this.here) return; this.here = this.root.visible = on; this.body.r = on ? this.who.room ?? 0.3 : -9; if (!on) return; const far = Math.abs(you.x - wx(33)) > Math.abs(you.x - wx(18)); if (this.who.rest) { this.go((this.post ? [this.post, [this.post[0] - 0.4, this.post[1]]] : this.who.way).map(([s, w]) => V(wx(s), 0, wz(w))), false); this.off = 0; } this.rest = this.who.rest ?? 0; this.along = far || this.rest ? 0 : this.long * 0.46; this.dir = 1; this.v = this.rest ? 0 : this.who.pace; this.wait = 0; const t = this.way.getTangentAt(this.along / this.long); { const f = this.rest ? this.who.face : undefined, a = this.who.way[0]; this.yaw = this.post && this.life ? this.life.want : f ? Math.atan2(wx(f[0]) - wx(a[0]), wz(f[1]) - wz(a[1])) : Math.atan2(t.x, t.z); } for (const f of this.feet) { f.pin = null; f.off.set(0, 0, 0); f.t = 9; } }
  private bone(k: string) { return this.bones.get(k)!; }
  /** how steeply it goes down from the ankle to the ball of the foot in a shoe that stands flat: a child's more than a man's */
  private slope0: number | null = null; private slope() { if (this.slope0 !== null) return this.slope0; const m = [...this.fine, ...this.light].find((o) => (o as THREE.SkinnedMesh).isSkinnedMesh) as THREE.SkinnedMesh | undefined, S = m?.skeleton, at = (n: string) => { const i = S!.bones.findIndex((b) => b.name === n); return i < 0 ? null : new THREE.Vector3().setFromMatrixPosition(S!.boneInverses[i].clone().invert()); }; if (!S) return 0.5; const H = at('Head'), A = at('foot_l'), B = at('ball_l'); if (!H || !A || !B) return this.slope0 = 0.5; const up = H.clone().sub(A), d = B.clone().sub(A); /* upright is the nearest axis */ const k = [Math.abs(up.x), Math.abs(up.y), Math.abs(up.z)], i = k.indexOf(Math.max(...k)), sign = Math.sign(up.getComponent(i)), y = d.getComponent(i) * sign, flat = Math.sqrt(Math.max(1e-9, d.lengthSq() - y * y)); return this.slope0 = Math.atan2(-y, flat); }
  private at(k: string) { return V().setFromMatrixPosition(this.bone(k).matrixWorld); }
  /** what is drawn, as something a shoe can stand on (skin.ts) */ skin: Skin | null = null; private level: number | null = null; private s0 = V(); private s1 = V();
  /** the stone he sees himself standing on, not the plain ground below it: cobbles, kerb, step */
  private stone(x: number, z: number) { const g = this.solids.ground(x, z), t = this.skin?.cut(this.s0.set(x, g + 0.4, z), this.s1.set(x, g - 0.2, z)); return t === null || t === undefined || t < 0.18 ? g : g + 0.4 - t; }
  update(dt: number, on: boolean, you: { x: number; y: number; z: number }, cam: THREE.Vector3, /** you look out from a room */ room = false) {
    if (!this.mix) return; if (!on) this.off = 0; this.come(on && this.off < 2, you); if (!this.here) return; const { pace, near: close, shy, run } = this.who;
    const u = this.part(), p = this.way.getPointAt(u), t = this.way.getTangentAt(u).multiplyScalar(this.dir), dx = you.x - p.x, dz = you.z - p.z, d = Math.hypot(dx, dz), front = (dx * t.x + dz * t.z) / Math.max(d, 1e-3), aside = Math.abs(dx * t.z - dz * t.x);
    /* you stand in his way: he stops short of you, waits, and at last goes back the way he came */
    const post = this.post && this.life && !this.off ? this.life : null; if (post) post.plan(dt, you); else if (shy && !this.off && d < shy) { /* off she goes: from where she stands into the lane */ this.home(); return; }
    if (this.off && u >= 1) { this.off = 2; return; }
    if (this.who.rest && !this.off && !post) { if (this.rest > 0) { this.rest -= dt; if (this.rest <= 0) this.dir = u > 0.5 ? -1 : 1; } else if (this.dir > 0 ? u > 0.97 : u < 0.03) this.rest = this.who.rest; }
    const face = this.rest > 0 && u < 0.5 ? this.who.face : undefined, stop = !!post || this.rest > 0 || !this.off && (d < 0.85 || front > 0 && aside < 0.7 && d < 1.75), top = this.off ? run! : pace, want = post ? post.want : face ? Math.atan2(wx(face[0]) - p.x, wz(face[1]) - p.z) : Math.atan2(t.x, t.z), turn = Math.atan2(Math.sin(want - this.yaw), Math.cos(want - this.yaw)); this.wait = stop && this.rest <= 0 ? this.wait + dt : 0; if (this.wait > 5 && front > 0) { this.dir *= -1; this.wait = 0; }
    this.yaw += Math.sign(turn) * Math.min(Math.abs(turn), dt * (this.off ? 7 : 1.9)) * (this.rest > 0 && !face && !post ? 0 : 1); const to = stop || Math.abs(turn) > 0.7 ? 0 : top; this.v += Math.max(-dt * 2.6, Math.min(dt * (this.off ? 5 : 1.5), to - this.v)); this.along += this.v * dt * this.dir;
    const q = this.way.getPointAt(this.part()); this.body.x = q.x; this.body.z = q.z; const near0 = Math.hypot(cam.x - q.x, cam.z - q.z) < 32, g0 = near0 ? this.stone(q.x, q.z) : this.solids.ground(q.x, q.z); this.level = this.level === null || !near0 ? g0 : this.level + (g0 - this.level) * Math.min(1, dt * 9); const y = this.level; this.man.position.set(q.x, y, q.z); this.man.rotation.y = this.yaw;
    const far = cam.distanceTo(V(q.x, y + 1.2, q.z)), near = far < (room ? 5 : post ? 14 : close); for (const m of this.fine) m.visible = near && !(this.life && /pencil/.test(m.name)); for (const m of this.light) m.visible = !near && far < 60; this.melt(dt, you, cam, q); if (far > 60) { this.spots.visible = false; for (const f of this.feet) { f.pin = null; f.off.set(0, 0, 0); f.t = 9; } return; }
    for (const [o, r] of this.keep) o.quaternion.copy(r); this.keep.clear(); const w = Math.min(1, this.v / pace), r = run ? Math.max(0, Math.min(1, (this.v - pace * 1.1) / (run * 0.75 - pace * 1.1))) : 0; this.walk.setEffectiveWeight(w * (1 - r)); this.run?.setEffectiveWeight(r); this.idle.setEffectiveWeight(1 - w); this.walk.timeScale = Math.max(0.35, this.v / pace > 1.4 ? 1.4 : this.v / pace); if (this.run) this.run.timeScale = Math.max(0.7, this.v / run!); this.mix.update(dt); this.man.updateWorldMatrix(true, true); if (this.who.wide && w > 0.01) { const a = w * (this.who.wide[0] * (1 - r) + this.who.wide[1] * r), f = V(Math.sin(this.yaw), 0, Math.cos(this.yaw)); for (const [e, s] of [['l', 1], ['r', -1]] as const) { const o = this.bone('upperarm_' + e); this.save(o); const P = o.parent!.getWorldQuaternion(new THREE.Quaternion()), q = new THREE.Quaternion().setFromAxisAngle(f, a * s); o.quaternion.premultiply(P.clone().invert().multiply(q).multiply(P)); o.updateWorldMatrix(false, true); } }
    if (far < 30 && r < 0.3) { for (const f of this.feet) this.hold(f, dt, w, y); if (!this.life) this.look(dt, you); } else for (const f of this.feet) f.pin = null; this.dark(far < 30, y); /* too far off to see a shoe slide */
    this.lid -= dt; if (this.lid < -0.17) this.lid = 1.6 + Math.random() * 3.6; const k = this.lid < 0 ? Math.max(0, 1 - Math.abs(this.lid + 0.075) / 0.075) : 0; if (near) for (const [m, i] of this.shut) m.morphTargetInfluences![i] = k; if (this.life && far < 40) this.life.pose(dt, r, cam, this.camYaw, far < 24);
    if (this.hem || this.stops) { this.man.updateWorldMatrix(true, true); this.hem?.sway.lerp(V(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)).multiplyScalar(Math.min(0.16, this.v * 0.055)), Math.min(1, dt * 4)); this.hem?.set((near ? this.fine : this.light)[0]); if (far < 25) this.stops?.apply(); }
  }
  /** he melts away when the picture looks through him at you, as Bram does */
  private melt(dt: number, you: { x: number; z: number }, cam: THREE.Vector3, p: THREE.Vector3) { const ux = you.x - cam.x, uz = you.z - cam.z, s = ((p.x - cam.x) * ux + (p.z - cam.z) * uz) / Math.max(ux * ux + uz * uz, 1e-3), off = s > 0.02 && s < 1.02 ? Math.hypot(cam.x + ux * s - p.x, cam.z + uz * s - p.z) : 9; this.covers = off < 0.2 ? this.covers + dt : 0; const to = this.covers > 0.6 || Math.hypot(p.x - cam.x, p.z - cam.z) < 0.9 ? 0 : 1; this.seen.value += Math.max(-dt * 20, Math.min(dt * 12, to - this.seen.value)); }
  /** One foot: held while it is down, brought back softly when it lifts. First the heel holds, then the ball, over which the shoe rolls up. */
  private hold(f: Foot, dt: number, w: number, y: number) {
    const heel = this.at('foot_' + f.side), ball = this.at('ball_' + f.side), other = this.feet[f.side === 'l' ? 1 : 0], still = w < 0.05, on = f.on === 'heel' ? heel : ball; f.t += dt;
    const flat = ball.y - y < DOWN, rise = () => { /* ball and heel: the higher stone carries the shoe */ const a = this.stone(ball.x + f.off.x, ball.z + f.off.z), b = this.stone(heel.x + f.off.x, heel.z + f.off.z); f.up += (Math.max(a, b) - y - f.up) * Math.min(1, dt * 16); const least = Math.max(f.up, Math.max(a, b) - y - 0.015), /* the shoe rolls up over its toe: the tip points down, but it stays on the stone */ along = ball.clone().sub(heel), dip = Math.max(0, Math.atan2(-along.y, Math.hypot(along.x, along.z)) - this.slope()), tip = along.setY(0).setLength(0.075 * Math.cos(dip)).add(ball).setY(ball.y - 0.075 * Math.sin(dip)), low = Math.min(tip.y, ball.y) - 0.022 + least; return least + Math.max(0, Math.min(0.09, this.stone(tip.x + f.off.x, tip.z + f.off.z) - low)); }; /* the stone under this very foot */
    if (f.pin) {
      f.off.copy(f.pin).sub(on).setY(0); const L = f.off.length(), up = f.on === 'ball' ? ball.y - y > UP : !flat && heel.y - y > HEEL + 0.03;
      if (L > 0.45) { /* he was out of the picture meanwhile, his shoes stayed behind and he hung over them */ f.pin = null; f.off.set(0, 0, 0); f.t = 9; f.lift = 0; } else if (up || L > (/* he sets off: both shoes stood and he fell forward over them; one of them steps at once */ w < 0.9 && other.pin ? 0.08 : 0.24) || still && L > 0.045 && other.t > 0.4) { f.pin = null; f.t = 0; f.lift = still || !up ? 0.045 : 0; } else if (f.on === 'heel' && flat) { f.on = 'ball'; f.pin = ball.clone().add(f.off); }
    } else {
      f.off.multiplyScalar(Math.exp(-dt * (f.lift ? 9 : 14))); const heelFirst = !flat && heel.y - y < HEEL && ball.y > heel.y - 0.02; if ((flat || heelFirst) && f.t > (f.lift ? 0.34 : 0.12)) { f.on = flat ? 'ball' : 'heel'; f.pin = (flat ? ball : heel).clone().add(f.off); f.lift = 0; }
    }
    const up = f.lift ? f.lift * Math.sin(Math.min(1, f.t / 0.34) * Math.PI) : 0, d = V(f.off.x, rise() + up, f.off.z); if (d.lengthSq() > 1e-7) this.leg(f.side, d);
  }
  private dark(on: boolean, y: number) {
    this.spots.visible = on; if (!on) return; const put = (i: number, x: number, z: number, wide: number, long: number, yaw: number, k: number) => { const m = this.spots.children[i] as THREE.Mesh; m.visible = k > 0.02; m.position.set(x, this.solids.ground(x, z) + 0.012, z); m.rotation.y = yaw; m.scale.set(wide, 1, long); (m.material as THREE.MeshBasicMaterial).opacity = k * this.seen.value; };
    this.feet.forEach((f, i) => { const b = this.at('ball_' + f.side), h = this.at('foot_' + f.side), up = Math.max(0, Math.min(b.y - y - 0.02, h.y - y - 0.09)); put(i, b.x * 0.62 + h.x * 0.38, b.z * 0.62 + h.z * 0.38, 0.34 + 0.8 * up, 0.56 + 0.8 * up, Math.atan2(b.x - h.x, b.z - h.z), Math.max(0, 1 - up / 0.16)); }); const p = this.man.position; put(2, p.x, p.z, 1.3, 1.3, 0, 0.5);
  }
  private save(o: THREE.Object3D) { if (!this.keep.has(o)) this.keep.set(o, o.quaternion.clone()); }
  /** hip and knee turn so that the ankle lands `d` further on, the foot turned as before */
  private leg(e: 'l' | 'r', d: THREE.Vector3) {
    const [a, b, c] = ['thigh_', 'calf_', 'foot_'].map((n) => this.bone(n + e)), A = this.at('thigh_' + e), B = this.at('calf_' + e), C = this.at('foot_' + e), was = c.getWorldQuaternion(new THREE.Quaternion()); for (const o of [a, b, c]) this.save(o);
    const l1 = A.distanceTo(B), l2 = B.distanceTo(C), t = C.clone().add(d).sub(A), L = Math.min(t.length(), (l1 + l2) * 0.998); t.normalize(); const x = (l1 * l1 + L * L - l2 * l2) / (2 * L), k = B.clone().sub(A); k.addScaledVector(t, -k.dot(t)); if (k.lengthSq() < 1e-6) k.set(Math.sin(this.yaw), 0, Math.cos(this.yaw)); k.normalize();
    const E = A.clone().addScaledVector(t, x).addScaledVector(k, Math.sqrt(Math.max(0, l1 * l1 - x * x))), T = A.clone().addScaledVector(t, L);
    const spin = (o: THREE.Object3D, from: THREE.Vector3, to: THREE.Vector3) => { const P = o.parent!.getWorldQuaternion(new THREE.Quaternion()), q = new THREE.Quaternion().setFromUnitVectors(from.normalize(), to.normalize()); o.quaternion.premultiply(P.clone().invert().multiply(q).multiply(P)); o.updateWorldMatrix(false, true); };
    spin(a, B.sub(A), E.sub(A)); const B2 = this.at('calf_' + e); spin(b, this.at('foot_' + e).sub(B2), T.sub(B2)); c.quaternion.copy(b.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(was)); c.updateWorldMatrix(false, true);
  }
  /** his head goes with you when you pass close by */
  private look(dt: number, you: { x: number; z: number }) {
    const p = this.man.position, d = Math.hypot(you.x - p.x, you.z - p.z), a = Math.atan2(you.x - p.x, you.z - p.z) - this.yaw, e = Math.atan2(Math.sin(a), Math.cos(a)), to = d < (this.who.shy ? 9 : 3.6) && Math.abs(e) < 1.7 ? Math.max(-0.95, Math.min(0.95, e)) : 0; this.gaze += (to - this.gaze) * Math.min(1, dt * 3); if (Math.abs(this.gaze) < 0.01) return;
    for (const [n, part] of [['neck_01', 0.4], ['Head', 0.6]] as const) { const o = this.bone(n); this.save(o); const P = o.parent!.getWorldQuaternion(new THREE.Quaternion()), q = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), this.gaze * part); o.quaternion.premultiply(P.clone().invert().multiply(q).multiply(P)); o.updateWorldMatrix(false, true); }
  }
}
