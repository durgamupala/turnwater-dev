import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { url } from '../assets';
import { fitClip } from '../world/tribe';
import { lodScale } from '../tier';

// A battle line on a phone: 60 to 240 animated fighters in a handful of draw calls.
//   - Bodies are light copies of the game's people (tools/game/crowd: three detail levels, one texture each, 23 bones).
//   - Every clip is baked once per body into bone matrices at load. Each frame the CPU mixes two baked frames per fighter
//     (about 550 numbers) into one row of a data texture, and the vertex shader skins from that row. No mixers, no bones,
//     no scene objects per fighter.
//   - Fighters that share a body, a look and a detail level are one instanced draw. Shadows use the lightest level.
// The battle owns every position, clip and time. Nothing here moves on its own, so Freeze and Rewind are just the
// caller's clock standing still or running back.

export type CrowdKind = 'band' | 'echo' | 'hollow' | 'champion';
export type CrowdClip = 'Idle' | 'Walk' | 'Run' | 'Sprint' | 'Chop' | 'HitReact' | 'Stagger' | 'Throw' | 'Fall' | 'GetUp';
export interface CrowdFx { ice?: number; cut?: number; heat?: number; flash?: number }

const LOOPS: Partial<Record<CrowdClip, number>> = { Idle: 30, Walk: 30, Run: 30, Sprint: 30 };
const ONCE: Partial<Record<CrowdClip, number>> = { Chop: 60, HitReact: 60, Stagger: 30, Throw: 30, Fall: 30, GetUp: 30 };
const FADE: Partial<Record<CrowdClip, number>> = { Chop: 0.05, HitReact: 0.05 };
/** ground speed at time rate 1, so the caller can match feet to ground */
export const STRIDE = { Walk: 1.3, Run: 3.59, Sprint: 4.58 };

const BONES = 23, ROW = BONES * 12, TEXELS = BONES * 3 + 4;   // per fighter: 3 texels a bone, then place, look, rim, tint
const SCALE: Record<CrowdKind, number> = { band: 1, echo: 1, hollow: 1, champion: 1.45 };
const COLD = new THREE.Color(0.35, 0.55, 1.0), HOT = new THREE.Color(2.4, 0.75, 0.18), GOLD = new THREE.Color(1.9, 1.25, 0.5);

interface Clip { at: number; n: number; fps: number; dur: number; loop: boolean }
interface Lod { full: THREE.BufferGeometry; bare: THREE.BufferGeometry; map: THREE.Texture }
interface Body { lods: Lod[]; frames: Float32Array; clips: Record<string, Clip>; eyes: THREE.Vector3[]; height: number }
interface Draw { mesh: THREE.Mesh; geo: THREE.InstancedBufferGeometry; rows: THREE.InstancedBufferAttribute; n: number }
interface Fighter {
  id: number; row: number; body: Body; b: number; kind: CrowdKind; on: boolean; x: number; y: number; z: number; yaw: number; clip: CrowdClip; time: number;
  ice: number; cut: number; heat: number; flash: number; lod: number; size: number; tint: THREE.Color; from: Float32Array | null; fade: number; fadeLen: number; posed: boolean;
}

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const glb = new Map<string, Promise<GLTF>>();
const get = (f: string) => { let p = glb.get(f); if (!p) { p = loader.loadAsync(url('people/' + f)); glb.set(f, p); p.catch(() => glb.delete(f)); } return p; };
/** 'hollow/t_man2.glb' and 'david_d16i_lod0.glb' name the same people here */
const light = (f: string) => 'crowd/' + f.replace(/^.*\//, '').replace(/(_lod\d)?\.glb$/, '') + '.glb';
const FALLBACK = 'crowd/t_man5.glb';   // the scanned people are private files that a build can be missing

// ---------- baking ----------
/** combat clips keep their authored heading and planted feet: only the pelvis height is scaled (fight.ts combatClip) */
function planted(clip: THREE.AnimationClip, k: number) {
  const c = clip.clone(); c.tracks = c.tracks.filter((t) => !/\.(position|scale)$/.test(t.name) || /pelvis\.position$/.test(t.name));
  for (const t of c.tracks) if (/pelvis\.position$/.test(t.name)) { t.values = t.values.slice(); for (let i = 0; i < t.values.length; i++) t.values[i] *= k; }
  return c;
}

function bake(g: GLTF, motion: GLTF, combat: GLTF): Pick<Body, 'frames' | 'clips' | 'eyes'> {
  const root = g.scene; let skin!: THREE.SkinnedMesh; root.traverse((o) => { if (!skin && (o as THREE.SkinnedMesh).isSkinnedMesh) skin = o as THREE.SkinnedMesh; });
  const bones = skin.skeleton.bones, inv = skin.skeleton.boneInverses, names = new Set(bones.map((b) => b.name)); root.updateMatrixWorld(true);
  if (bones.length !== BONES) throw new Error(`crowd: ${bones.length} bones, expected ${BONES}`);
  const bone = (n: string) => bones.find((b) => b.name === n), pz = bone('pelvis')?.position.z ?? 0.931, mz = motion.scene.getObjectByName('pelvis')?.position.z ?? 0.931, k = pz / mz;
  const head = bone('Head')!.getWorldPosition(new THREE.Vector3()), eyes = [-0.034, 0.034].map((x) => head.clone().add(new THREE.Vector3(x, 0.075, 0.1)));
  const stoop = String(root.userData.stoop ?? '').split(',').filter(Boolean).map((s) => { const [n, ax, d] = s.split(':'); return { b: bone(n), q: new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(+(ax === 'x'), +(ax === 'y'), +(ax === 'z')), THREE.MathUtils.degToRad(+d)) }; });
  const rest = bones.map((b) => ({ p: b.position.clone(), q: b.quaternion.clone() })), mixer = new THREE.AnimationMixer(root);
  const find = (src: GLTF, n: string) => src.animations.find((c) => c.name === n || c.name.startsWith(n + '_')), known = (c: THREE.AnimationClip) => { c.tracks = c.tracks.filter((t) => names.has(t.name.split('.')[0])); return c; };
  const list: [CrowdClip, THREE.AnimationClip, number, boolean][] = [];
  for (const [set, loop] of [[LOOPS, true], [ONCE, false]] as const) for (const [n, fps] of Object.entries(set) as [CrowdClip, number][]) {
    const src = n === 'Walk' ? find(motion, 'Walk_Loop') : find(combat, n === 'Idle' ? 'Ready' : n); if (!src) { console.warn('crowd: no clip', n); continue; }
    list.push([n, known(n === 'Walk' ? fitClip(src, Math.round(k * 100) / 100, true).clone() : planted(src, k)), fps, loop]); }
  const IDLE_S = 3.2, clips: Record<string, Clip> = {}; let total = 0;
  for (const [n, c, fps, loop] of list) { const dur = n === 'Idle' ? IDLE_S : c.duration, cnt = Math.max(1, Math.round(dur * fps)); clips[n] = { at: total, n: loop ? cnt : cnt + 1, fps: cnt / dur, dur, loop }; total += clips[n].n; }
  const frames = new Float32Array(total * ROW), m = new THREE.Matrix4(), q = new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0);
  for (const [n, c] of list) { const C = clips[n]; bones.forEach((b, i) => { b.position.copy(rest[i].p); b.quaternion.copy(rest[i].q); });
    const a = mixer.clipAction(c); a.reset().setLoop(THREE.LoopOnce, 1).play(); a.clampWhenFinished = true;
    for (let f = 0; f < C.n; f++) {
      a.paused = false; a.enabled = true; a.time = n === 'Idle' ? 0 : Math.min(c.duration - 1e-4, f / C.fps); mixer.update(0);
      const keep = bones.map((b) => b.quaternion.clone());   // the mixer skips bones whose value did not change, so what is added below must come off again
      if (n === 'Idle') {   // the guard stance, breathing: chest and shoulders rise, the head answers, the feet stay planted
        const w = (f / C.n) * Math.PI * 2, turn = (b: THREE.Bone | undefined, ax: THREE.Vector3, r: number) => { if (b) b.quaternion.multiply(q.setFromAxisAngle(ax, r)); };
        turn(bone('spine_02'), X, 0.022 * Math.sin(w)); turn(bone('spine_03'), X, 0.03 * Math.sin(w + 0.4)); turn(bone('neck_01'), X, -0.035 * Math.sin(w + 0.7)); turn(bone('Head'), Y, 0.1 * Math.sin(w - 1)); turn(bone('spine_01'), Y, 0.03 * Math.sin(w - 0.6));
        turn(bone('upperarm_l'), X, 0.04 * Math.sin(w + 0.9)); turn(bone('upperarm_r'), X, 0.04 * Math.sin(w + 1.3)); }
      for (const s of stoop) s.b?.quaternion.multiply(s.q);
      root.updateMatrixWorld(true); let o = (C.at + f) * ROW;
      for (let i = 0; i < BONES; i++) { const e = m.multiplyMatrices(bones[i].matrixWorld, inv[i]).elements;
        frames[o++] = e[0]; frames[o++] = e[4]; frames[o++] = e[8]; frames[o++] = e[12]; frames[o++] = e[1]; frames[o++] = e[5]; frames[o++] = e[9]; frames[o++] = e[13]; frames[o++] = e[2]; frames[o++] = e[6]; frames[o++] = e[10]; frames[o++] = e[14]; }
      bones.forEach((b, i) => b.quaternion.copy(keep[i])); }
    a.stop(); mixer.uncacheClip(c); }
  return { frames, clips, eyes };
}

// ---------- shaders ----------
const SKIN = /* glsl */ `
  attribute vec4 cIdx, cWgt; attribute float cRow; uniform highp sampler2D uPose; varying vec4 vCfx; varying vec3 vCrim, vCrest, vCtint; varying float vCghost;
  vec3 crowdP, crowdN;
  void crowdSkin(vec3 p, vec3 n) {
    int y = int(cRow + 0.5); vec4 a = vec4(0.0), b = vec4(0.0), c = vec4(0.0);
    for (int i = 0; i < 4; i++) { float w = cWgt[i]; if (w <= 0.0) continue; int x = int(cIdx[i] + 0.5) * 3;
      a += w * texelFetch(uPose, ivec2(x, y), 0); b += w * texelFetch(uPose, ivec2(x + 1, y), 0); c += w * texelFetch(uPose, ivec2(x + 2, y), 0); }
    int t = ${BONES * 3}; vec4 pl = texelFetch(uPose, ivec2(t, y), 0), lk = texelFetch(uPose, ivec2(t + 1, y), 0), rm = texelFetch(uPose, ivec2(t + 2, y), 0), tn = texelFetch(uPose, ivec2(t + 3, y), 0);
    vec4 q = vec4(p, 1.0); vec3 s = vec3(dot(a, q), dot(b, q), dot(c, q)) * tn.w, m = vec3(dot(a.xyz, n), dot(b.xyz, n), dot(c.xyz, n));
    float sy = sin(pl.w), cy = cos(pl.w);
    crowdP = vec3(cy * s.x + sy * s.z, s.y, cy * s.z - sy * s.x) + pl.xyz; crowdN = vec3(cy * m.x + sy * m.z, m.y, cy * m.z - sy * m.x);
    vCfx = lk; vCrim = rm.rgb; vCghost = rm.w; vCtint = tn.rgb; vCrest = p; }`;
const NOISE = /* glsl */ `
  float hwH(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  float hwN(vec3 x){ vec3 i = floor(x), f = fract(x), s = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hwH(i), hwH(i + vec3(1,0,0)), s.x), mix(hwH(i + vec3(0,1,0)), hwH(i + vec3(1,1,0)), s.x), s.y),
               mix(mix(hwH(i + vec3(0,0,1)), hwH(i + vec3(1,0,1)), s.x), mix(hwH(i + vec3(0,1,1)), hwH(i + vec3(1,1,1)), s.x), s.y), s.z); }`;

/** the same skin as fight.ts hollowSkin (near-black, fresnel rim, noise dissolve, frost, ghost dither), or a lit person */
function material(u: Record<string, THREE.IUniform>, map: THREE.Texture | null, eyeR: number) {
  const lit = !!map, m = new THREE.MeshStandardMaterial(lit ? { map, roughness: 0.85, metalness: 0, side: THREE.DoubleSide } : { color: new THREE.Color(0.018, 0.02, 0.026), roughness: 0.55, metalness: 0 });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u, { uEyeR: { value: eyeR } });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vHw;' + SKIN)
      .replace('#include <beginnormal_vertex>', 'crowdSkin(position, normal); vec3 objectNormal = crowdN;')
      .replace('#include <begin_vertex>', 'vec3 transformed = crowdP; vHw = crowdP;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
        varying vec3 vHw; varying vec4 vCfx; varying vec3 vCrim, vCrest, vCtint; varying float vCghost; uniform float uGlow, uT, uEyeR; uniform vec3 uEyeA, uEyeB;` + NOISE)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        float hwEdge = 0.0;
        if (vCfx.y > 0.004) { float hwn = hwN(vHw * 7.0 + vec3(0.0, uT * 0.6, 0.0)), hwc = vCfx.y * 1.1 - 0.05; if (hwn < hwc) discard; hwEdge = 1.0 - smoothstep(0.0, 0.06, hwn - hwc); }
        if (vCghost > 0.0 && hwH(floor(gl_FragCoord.xyz * vec3(1.0, 1.0, 0.0)) + floor(uT * 30.0)) < vCghost) discard;`)
      .replace('#include <map_fragment>', '#include <map_fragment>\n' + (lit ? 'diffuseColor.rgb *= vCtint;' : ''))
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        vec3 hwV = normalize(vViewPosition); float hwR = pow(1.0 - clamp(abs(dot(normalize(vNormal), hwV)), 0.0, 1.0), 2.2);
        ${lit ? 'totalEmissiveRadiance += vCrim * hwR * vCfx.w * uGlow;' : `float hwF = 0.82 + 0.18 * sin(uT * 23.0 + vHw.y * 9.0);
        totalEmissiveRadiance += vCrim * hwR * 1.3 * hwF * uGlow;
        if (vCghost == 0.0 && min(distance(vCrest, uEyeA), distance(vCrest, uEyeB)) < uEyeR) totalEmissiveRadiance += vec3(3.0, 0.9, 0.2) * uGlow;`}
        totalEmissiveRadiance += (vCrim * hwEdge * 3.0 + vec3(0.55, 0.8, 1.0) * vCfx.x * (0.12 + hwR * 0.8)) * uGlow;`);
  };
  m.customProgramCacheKey = () => (lit ? 'crowd-lit' : 'crowd-hollow'); return m;
}
function shadowMaterial(u: Record<string, THREE.IUniform>) {
  const m = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide });
  m.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, u); sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>' + SKIN).replace('#include <begin_vertex>', 'crowdSkin(position, vec3(0.0, 1.0, 0.0)); vec3 transformed = crowdP;'); };
  m.customProgramCacheKey = () => 'crowd-shadow'; return m;
}

// ---------- the crowd ----------
export class Crowd {
  group = new THREE.Group();
  /** what the last update() drew: for tests and the ?stats readout */
  stats = { drawn: 0, lods: [0, 0, 0], shadows: 0, tris: 0, calls: 0 };
  /** detail switches, metres at a 50 degree field of view; and how far fighters cast shadows */
  near = 10 * lodScale(); far = 26 * lodScale(); shadowFar = 60 * lodScale();
  private bodies = new Map<string, Body>(); private list: Body[] = []; private men: Fighter[] = []; private byId = new Map<number, Fighter>(); private next = 1; private free: number[] = [];
  private data: Float32Array; private tex: THREE.DataTexture; private U: Record<string, THREE.IUniform>; private draws = new Map<string, Draw>(); private t = 0;
  private frustum = new THREE.Frustum(); private pv = new THREE.Matrix4(); private ball = new THREE.Sphere(); private c = new THREE.Color();

  static async load(files: string[], ground: (x: number, z: number) => number, max: number) {
    const [motion, combat] = await Promise.all([get('tribe/tribe_motion.glb'), get('tribe/tribe_combat.glb')]); const cr = new Crowd(ground, max);
    const want = [...new Set(files)], got = await Promise.all(want.map((f) => get(light(f)).then((g) => [light(f), g] as const).catch(() => { console.warn('crowd: no light body for', f, 'using', FALLBACK); return get(FALLBACK).then((g) => [FALLBACK, g] as const); })));
    for (let i = 0; i < want.length; i++) { const [key, g] = got[i]; let b = cr.list.find((x) => (x as Body & { key?: string }).key === key);
      if (!b) { b = Object.assign(cr.body(g, motion, combat), { key }); cr.list.push(b); await new Promise((r) => setTimeout(r)); }
      cr.bodies.set(want[i], b); }
    return cr;
  }

  private constructor(private ground: (x: number, z: number) => number, private max: number) {
    this.data = new Float32Array(TEXELS * 4 * max); this.tex = new THREE.DataTexture(this.data, TEXELS, max, THREE.RGBAFormat, THREE.FloatType); this.tex.needsUpdate = true;
    this.U = { uPose: { value: this.tex }, uGlow: { value: 1 }, uT: { value: 0 } }; for (let i = max - 1; i >= 0; i--) this.free.push(i); this.group.name = 'crowd';
  }

  private body(g: GLTF, motion: GLTF, combat: GLTF): Body {
    const lods: Lod[] = []; let height = 1.8;
    for (let L = 0; L < 3; L++) { const m = g.scene.getObjectByName('LOD' + L) as THREE.SkinnedMesh, s = m.geometry, axe = Number(m.userData.axe ?? s.index!.count);
      const make = (n: number) => { const o = new THREE.BufferGeometry(); o.setIndex(s.index); for (const [to, from] of [['position', 'position'], ['normal', 'normal'], ['uv', 'uv'], ['cIdx', 'skinIndex'], ['cWgt', 'skinWeight']]) o.setAttribute(to, s.getAttribute(from)); o.setDrawRange(0, n); return o; };
      const map = (m.material as THREE.MeshStandardMaterial).map!; map.anisotropy = 4; s.computeBoundingBox(); if (!L) height = s.boundingBox!.max.y; lods.push({ full: make(s.index!.count), bare: make(axe), map }); }
    return { lods, height, ...bake(g, motion, combat) };
  }

  /** one instanced draw: a body, armed or not, lit or Hollow, at a detail level; or its shadow */
  private draw(b: number, L: number, armed: boolean, lit: boolean, shadow: boolean): Draw {
    const key = `${b}|${L}|${+armed}|${shadow ? 's' : +lit}`; let d = this.draws.get(key); if (d) return d;
    const body = this.list[b], src = armed ? body.lods[L].full : body.lods[L].bare, geo = new THREE.InstancedBufferGeometry(); geo.setIndex(src.index); for (const [n, a] of Object.entries(src.attributes)) geo.setAttribute(n, a);
    geo.setDrawRange(src.drawRange.start, src.drawRange.count); const rows = new THREE.InstancedBufferAttribute(new Float32Array(this.max), 1).setUsage(THREE.DynamicDrawUsage); geo.setAttribute('cRow', rows); geo.instanceCount = 0;
    const u = { ...this.U, uEyeA: { value: body.eyes[0] }, uEyeB: { value: body.eyes[1] } };
    const mesh = new THREE.Mesh(geo, shadow ? new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }) : material(u, lit ? body.lods[L].map : null, [0.02, 0.028, 0.045][L]));
    mesh.frustumCulled = false; mesh.castShadow = shadow; mesh.receiveShadow = lit; mesh.name = 'crowd ' + key; d = { mesh, geo, rows, n: 0 };
    if (shadow) { const D = d; mesh.customDepthMaterial = shadowMaterial(u); mesh.renderOrder = -1;   // drawn in the shadow maps only: no instances outside them
      mesh.onBeforeShadow = () => { geo.instanceCount = D.n; }; mesh.onAfterShadow = () => { geo.instanceCount = 0; }; }
    this.draws.set(key, d); this.group.add(mesh); return d;
  }

  add(file: string, kind: CrowdKind): number {
    const body = this.bodies.get(file), row = this.free.pop(); if (!body) throw new Error(`crowd: ${file} was not in load()`); if (row === undefined) throw new Error(`crowd: more than ${this.max} fighters`);
    const id = this.next++, r = (n: number) => { const s = Math.sin(id * 12.9898 + n * 78.233) * 43758.5453; return s - Math.floor(s); };   // the same fighter looks the same on every run
    const v = 0.82 + r(1) * 0.34, f: Fighter = { id, row, body, b: this.list.indexOf(body), kind, on: true, x: 0, y: 0, z: 0, yaw: 0, clip: 'Idle', time: 0, ice: 0, cut: 0, heat: 0, flash: 0, lod: -1,
      size: SCALE[kind] * (kind === 'band' || kind === 'hollow' ? 0.96 + r(2) * 0.08 : 1), tint: new THREE.Color(v * (1 + (r(3) - 0.5) * 0.12), v, v * (1 - (r(3) - 0.5) * 0.12)), from: null, fade: 0, fadeLen: 0, posed: false };
    // every mesh this fighter can need exists from the start: the world's sun shadows sign up new materials only once a second
    const armed = kind === 'band' || kind === 'echo'; for (let L = 0; L < 3; L++) this.draw(f.b, L, armed, kind === 'band', false); this.draw(f.b, 2, armed, kind === 'band', true);
    this.men.push(f); this.byId.set(id, f); return id;
  }

  /** where a fighter is and what it is doing: loops wrap, the rest hold their last frame, a change of clip blends over */
  set(id: number, x: number, z: number, yaw: number, clip: CrowdClip, time: number) {
    const f = this.byId.get(id); if (!f) return; if (x !== f.x || z !== f.z || !f.posed) { f.x = x; f.z = z; f.y = this.ground(x, z); } f.yaw = yaw;
    if (clip !== f.clip) { if (f.posed) { const o = f.row * TEXELS * 4; f.from ??= new Float32Array(ROW); f.from.set(this.data.subarray(o, o + ROW)); f.fade = 0; f.fadeLen = FADE[clip] ?? 0.12; } f.clip = clip; }
    f.time = time;
  }
  fx(id: number, o: CrowdFx) { const f = this.byId.get(id); if (!f) return; if (o.ice !== undefined) f.ice = o.ice; if (o.cut !== undefined) f.cut = o.cut; if (o.heat !== undefined) f.heat = o.heat; if (o.flash !== undefined) f.flash = o.flash; }
  show(id: number, on: boolean) { const f = this.byId.get(id); if (f) f.on = on; }
  remove(id: number) { const f = this.byId.get(id); if (!f) return; this.byId.delete(id); this.men.splice(this.men.indexOf(f), 1); this.free.push(f.row); }
  get count() { return this.men.length; }

  private pose(f: Fighter) {
    const C = f.body.clips[f.clip] ?? f.body.clips.Idle, F = f.body.frames, D = this.data, o = f.row * TEXELS * 4; let s = f.time * C.fps;
    if (C.loop) { s %= C.n; if (s < 0) s += C.n; } else s = Math.max(0, Math.min(C.n - 1, s));
    const i = Math.min(C.n - 1, Math.floor(s)), k = s - i, a = (C.at + i) * ROW, b = (C.at + (C.loop ? (i + 1) % C.n : Math.min(C.n - 1, i + 1))) * ROW;
    if (f.from && f.fade < f.fadeLen) { const w = f.fade / f.fadeLen, h = w * w * (3 - 2 * w), P = f.from; for (let j = 0; j < ROW; j++) { const v = F[a + j] + (F[b + j] - F[a + j]) * k; D[o + j] = P[j] + (v - P[j]) * h; } }
    else for (let j = 0; j < ROW; j++) D[o + j] = F[a + j] + (F[b + j] - F[a + j]) * k;
    f.posed = true;
  }

  /** once a frame, after every set() */
  update(camera: THREE.PerspectiveCamera, dt: number, ev: number) {
    this.t += dt; this.U.uT.value = this.t; this.U.uGlow.value = Math.pow(2, -ev); camera.updateMatrixWorld(); this.frustum.setFromProjectionMatrix(this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const zoom = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / Math.tan(THREE.MathUtils.degToRad(25)), e = camera.matrixWorld.elements, S = this.stats, D = this.data;
    for (const d of this.draws.values()) d.n = 0; S.drawn = S.shadows = S.tris = S.calls = 0; S.lods[0] = S.lods[1] = S.lods[2] = 0;
    for (const f of this.men) {
      f.fade += dt; if (!f.on || f.cut >= 0.999) { f.lod = -1; continue; }
      const dist = Math.hypot(f.x - e[12], f.y + 1 - e[13], f.z - e[14]) * zoom; this.ball.center.set(f.x, f.y + 0.9 * f.size, f.z); this.ball.radius = 1.4 * f.size;
      const seen = this.frustum.intersectsSphere(this.ball), casts = dist < this.shadowFar && f.cut < 0.5; if (!seen && !casts) { f.lod = -1; continue; }
      this.pose(f); let o = f.row * TEXELS * 4 + ROW; const lit = f.kind === 'band', ghost = f.kind === 'echo';
      D[o++] = f.x; D[o++] = f.y; D[o++] = f.z; D[o++] = f.yaw; D[o++] = f.ice; D[o++] = f.cut; D[o++] = f.heat; D[o++] = f.flash;
      const rim = this.c.copy(ghost ? GOLD : f.kind === 'champion' ? HOT : COLD).lerp(HOT, ghost ? 0 : f.heat); if (f.flash > 0 || lit) rim.lerp(WHITE, lit ? 1 : f.flash);
      D[o++] = rim.r; D[o++] = rim.g; D[o++] = rim.b; D[o++] = ghost ? 0.35 : 0; D[o++] = f.tint.r; D[o++] = f.tint.g; D[o++] = f.tint.b; D[o++] = f.size;
      const armed = lit || ghost;
      if (seen) { const g = 1.08, L = f.lod < 0 ? (dist < this.near ? 0 : dist < this.far ? 1 : 2) : dist < this.near * (f.lod === 0 ? g : 1 / g) ? 0 : dist < this.far * (f.lod <= 1 ? g : 1 / g) ? 1 : 2;   // a little stickiness, so nobody flickers on a boundary
        f.lod = L; const d = this.draw(f.b, L, armed, lit, false); d.rows.array[d.n++] = f.row; S.lods[L]++; S.drawn++; } else f.lod = -1;
      if (casts) { const d = this.draw(f.b, 2, armed, lit, true); d.rows.array[d.n++] = f.row; S.shadows++; }
    }
    for (const d of this.draws.values()) { const sh = d.mesh.castShadow; d.mesh.visible = d.n > 0; d.geo.instanceCount = sh ? 0 : d.n; if (d.n) { d.rows.clearUpdateRanges(); d.rows.addUpdateRange(0, d.n); d.rows.needsUpdate = true; if (!sh) { S.calls++; S.tris += d.n * d.geo.drawRange.count / 3; } } }
    this.tex.needsUpdate = true;
  }

  dispose() { for (const d of this.draws.values()) { d.geo.dispose(); (d.mesh.material as THREE.Material).dispose(); d.mesh.customDepthMaterial?.dispose(); } this.tex.dispose(); this.group.removeFromParent(); }
}
const WHITE = new THREE.Color(4, 4, 4);
