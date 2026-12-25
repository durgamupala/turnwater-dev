import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { Solids } from './solids';
import { shadeOnly } from './town';
/* You, seen from behind: a body on recorded moves. The feet decide the speed of the clip, so they do not slide: how far each
   recorded step carries is measured from the clip itself, on this body, when it loads. */
export const PACE = { walk: 1.5, jog: 3.1, run: 4.7 };
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a)), L = () => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
/** where each move is found: file and the name inside it. A later body brings its own */
export interface Moves { [k: string]: { file: string; clip: string; /** seconds of it to use, there and back again */ upTo?: number } }
export const MOVES: Moves = { idle: { file: 'people/tribe/tribe_motion.glb', clip: 'Idle_Talk', upTo: 5.5 }, walk: { file: 'people/tribe/tribe_motion.glb', clip: 'Walk_Loop' }, jog: { file: 'people/tribe/tribe_combat_v8_david.glb', clip: 'Run' }, run: { file: 'people/tribe/tribe_combat_v8_david.glb', clip: 'Sprint' }, carry: { file: 'people/tribe/tribe_motion.glb', clip: 'Carry_Loop' }, hurt: { file: 'people/tribe/tribe_combat_v8_david.glb', clip: 'HitReact' } };
/** Pia's brother in the animated-film look, body and moves in one file */ const H4 = 'foot/hero4.glb', own = (clip: string) => ({ file: H4, clip });
export const HERO4: Moves = { idle: own('Idle'), walk: own('Walk'), jog: own('Jog'), run: own('Run'), carry: own('Carry_Loaf'), hurt: own('HitReact'), stop: own('Stop_Hand'), send: own('Send'), push: own('Door_Push'), pick: own('PickUp_Table') };
const GAITS = ['walk', 'jog', 'run'] as const;
interface Move { a: THREE.AnimationAction; w: number; v: number; len: number }
/** the cloak is blue, also with the sun on it: warm light turned the grey wool to khaki. Its gold edge stays gold */
function blue(m: THREE.MeshStandardMaterial) { const c = m.clone(); c.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n{ vec3 k = diffuseColor.rgb; float gold = smoothstep(1.25, 1.7, k.r / max(k.b, 0.004)); diffuseColor.rgb = mix(k * vec3(0.63, 0.85, 1.32), k, gold); }'); }; c.customProgramCacheKey = () => 'cloak-blue'; return c; }
/** a standing body never jumps: a single key that leaves its neighbours and comes straight back is a fault of the recording (every fifth
    key of hero v4's idle turned the hips by 28 degrees, which flickered on a phone). Such keys are put back between their neighbours */
export function steady(c: THREE.AnimationClip, most = 0.007) {
  const A = new THREE.Quaternion(), B = new THREE.Quaternion(), M = new THREE.Quaternion(); let n = 0;
  for (const t of c.tracks) { const q = /quaternion$/.test(t.name), w = q ? 4 : 3, v = t.values, T = t.times, N = v.length / w; if (!q && !/position$/.test(t.name)) continue; for (let pass = 0; pass < 2; pass++) for (let i = 1; i < N - 1; i++) { const k = (T[i] - T[i - 1]) / (T[i + 1] - T[i - 1]);
    if (q) { A.fromArray(v, (i - 1) * 4); B.fromArray(v, (i + 1) * 4); M.fromArray(v, i * 4); const gap = A.angleTo(B); A.slerp(B, k); if (A.angleTo(M) > most + gap) { A.toArray(v, i * 4); n++; } }
    else { const p = [0, 1, 2].map((j) => v[(i - 1) * 3 + j] * (1 - k) + v[(i + 1) * 3 + j] * k), off = Math.hypot(...p.map((x, j) => x - v[i * 3 + j])), gap = Math.hypot(...[0, 1, 2].map((j) => v[(i + 1) * 3 + j] - v[(i - 1) * 3 + j])); if (off > 0.003 + gap) { p.forEach((x, j) => { v[i * 3 + j] = x; }); n++; } } } }
  return n;
}
/** his trouser legs lie a hand further back than they are, wherever the coat covers them: a swinging thigh came through the cloth at every step.
    Marks the legs: everything joined to the trousers that lies above the hem. 1 = well under the coat */
function underCoat(o: THREE.SkinnedMesh) {
  const g = o.geometry, p = g.getAttribute('position'), ix = g.index; if (!ix) return; const n = p.count, P = Int32Array.from({ length: n }, (_, i) => i), f = (i: number) => { while (P[i] !== i) i = P[i] = P[P[i]]; return i; }, v = new THREE.Vector3(), H = new Float32Array(n), at = new Map<string, number>();
  for (let i = 0; i < n; i++) { v.fromBufferAttribute(p, i).applyMatrix4(o.bindMatrix); H[i] = v.y; const k = `${Math.round(v.x * 2000)},${Math.round(v.y * 2000)},${Math.round(v.z * 2000)}`, q = at.get(k); if (q === undefined) at.set(k, i); else P[f(i)] = f(q); }
  for (let i = 0; i < ix.count; i += 3) { const a = f(ix.getX(i)); P[f(ix.getX(i + 1))] = a; P[f(ix.getX(i + 2))] = a; } const lo = new Map<number, [number, number, number]>(); for (let i = 0; i < n; i++) { const r = f(i), b = lo.get(r) ?? [9, -9, 0]; b[0] = Math.min(b[0], H[i]); b[1] = Math.max(b[1], H[i]); b[2]++; lo.set(r, b); }
  const U = new Float32Array(n); for (let i = 0; i < n; i++) { const b = lo.get(f(i))!; if (b[2] > 300 && b[1] - b[0] > 0.8 && b[0] < -0.7) U[i] = THREE.MathUtils.smoothstep(H[i], -0.5, -0.3); } g.setAttribute('aUnder', new THREE.BufferAttribute(U, 1));
}
/** how far he has gone since the shadows were last drawn: his own shadow on him goes along, or it jumps over his back */ export const GONE = { value: new THREE.Vector3() };
export class Hero {
  o = new THREE.Group(); pos = this.o.position; yaw = 0; /** m/s along the ground */ speed = 0; vx = 0; vz = 0; r = 0.27; bones: Record<string, THREE.Object3D> = {}; mix!: THREE.AnimationMixer; private m: Record<string, Move> = {}; private once: { k: string; t: number; d: number; done: () => void } | null = null; private phase = 0; private lean = 0; private body = new THREE.Group(); /** told at each footfall */ onStep: ((left: boolean, speed: number) => void) | null = null; private st = 0; arms = 0;
  private blink = 2; constructor(public solids: Solids) { this.o.add(this.body); }
  async load(url = H4, moves = url === H4 ? HERO4 : MOVES, gl?: THREE.WebGLRenderer) {
    const kt = gl && new KTX2Loader().setTranscoderPath('basis/').detectSupport(gl), once = new Map<string, Promise<GLTF>>(), get = (f: string) => { let q = once.get(f); if (!q) { const l = L(); if (kt) l.setKTX2Loader(kt); once.set(f, q = l.loadAsync(f)); } return q; };
    const files = [...new Set(Object.values(moves).map((m) => m.file))], [b, ...c] = await Promise.all([url, ...files].map(get)), root = b.scene; kt?.dispose(); this.body.add(root); root.traverse((o) => { this.bones[o.name] = o; const m = o as THREE.SkinnedMesh; if (m.isMesh) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; const n = (m.material as THREE.Material).name; for (const b of ['blink_L', 'blink_R']) { const i = m.morphTargetDictionary?.[b]; if (i !== undefined) this.shut.push([m, i]); } if (/lod1/.test(m.name + (m.parent?.name ?? ''))) { /* the lighter body throws his shadow, and is not seen itself */ if (url === H4) shadeOnly(m); else { m.visible = false; m.castShadow = false; } } else if (/^hero_(body|head|hair)$/.test(n) && url === H4) { /* its own colours, a little lighter: dark wool went black in the shade */ m.castShadow = false; const c = (m.material as THREE.MeshStandardMaterial).color; if (n === 'hero_body') c.setRGB(1.7, 1.62, 1.55); /* under the low sun his skin and scarf burnt orange */ const mm = m.material as THREE.Material, was = mm.onBeforeCompile.bind(mm); if (n === 'hero_body') underCoat(m); mm.onBeforeCompile = (s, r) => { was(s, r); s.uniforms.uGone = GONE; s.vertexShader = 'uniform vec3 uGone;\n' + s.vertexShader.replace('#include <shadowmap_vertex>', 'worldPosition.xyz -= uGone;\n#include <shadowmap_vertex>\nworldPosition.xyz += uGone;'); if (n === 'hero_body') s.vertexShader = 'attribute float aUnder;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\nif (aUnder > 0.0) { vec4 far = projectionMatrix * vec4(mvPosition.xyz * (1.0 + 0.13 * aUnder / max(0.3, length(mvPosition.xyz))), 1.0); gl_Position.z = far.z / far.w * gl_Position.w; }'); s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n{ vec3 k = diffuseColor.rgb; float l = dot(k, vec3(0.3, 0.55, 0.15)), hot = smoothstep(1.5, 3.0, k.r / max(k.b, 0.004)); diffuseColor.rgb = mix(k, vec3(l) * vec3(1.18, 0.96, 0.8), 0.42 * hot); }'); }; mm.customProgramCacheKey = () => 'hero_calm' + n; } else if ((m.material as THREE.Material).name === 'hero_glow') m.visible = false; else m.material = blue(m.material as THREE.MeshStandardMaterial); /* the lit bars on the wrist belong to an older story */ } });
    root.updateMatrixWorld(true); const pel = this.bones.pelvis, rest = pel.position.clone(); this.mix = new THREE.AnimationMixer(root);
    for (const [k, w] of Object.entries(moves)) { const g = c[files.indexOf(w.file)], src = g.animations.find((a) => a.name === w.clip) ?? g.animations.find((a) => a.name.startsWith(w.clip)); if (!src) { console.warn('no move', k); continue; } const clip = this.fit(w.upTo ? THREE.AnimationUtils.subclip(src, k, 0, Math.round(w.upTo * 30), 30) : src, rest, k === 'idle'), a = this.mix.clipAction(clip); if (w.upTo) a.setLoop(THREE.LoopPingPong, Infinity); a.play(); a.setEffectiveWeight(0); this.m[k] = { a, w: 0, v: 0, len: clip.duration }; }
    for (const k of GAITS) if (this.m[k]) this.m[k].v = this.carries(this.m[k], root);
    this.m.idle.w = 1; this.pose(0);
  }
  /** a clip recorded on another body: keep the turns, and only the pelvis's height, scaled to these legs */
  private fit(src: THREE.AnimationClip, rest: THREE.Vector3, calm = false) {
    const c = src.clone(); c.tracks = c.tracks.filter((t) => this.bones[t.name.split('.')[0]] && (/quaternion$/.test(t.name) || /pelvis\.position$/.test(t.name)) && !/_leaf|_0[1-4]_?[lr]?\.(quat|pos)/.test(t.name.replace(/(spine|neck)_0\d/, '$1')) && !/^root/.test(t.name)); const q = c.tracks.find((t) => /pelvis\.quaternion$/.test(t.name)); let yaw = 0;
    if (q) { const v = q.values, Q = new THREE.Quaternion(), f = new THREE.Vector3(); let sx = 0, sy = 0; for (let i = 0; i < v.length; i += 4) { Q.fromArray(v, i); f.set(0, 0, 1).applyQuaternion(Q); const h = Math.atan2(f.x, -f.y); sx += Math.sin(h); sy += Math.cos(h); } yaw = Math.atan2(sx, sy); const u = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -yaw), out = v.slice(); for (let i = 0; i < v.length; i += 4) Q.fromArray(v, i).premultiply(u).toArray(out, i); q.values = out; }
    for (const t of c.tracks) if (/pelvis\.position$/.test(t.name)) { const v = t.values = t.values.slice(), n = v.length / 3; let mx = 0, my = 0, mz = 0; for (let i = 0; i < n; i++) { mx += v[i * 3] / n; my += v[i * 3 + 1] / n; mz = Math.max(mz, v[i * 3 + 2]); } const k = rest.z / Math.max(0.5, mz), cs = Math.cos(-yaw), sn = Math.sin(-yaw), x0 = v[0], y0 = v[1], dx = (v[(n - 1) * 3] - x0) / (n - 1), dy = (v[(n - 1) * 3 + 1] - y0) / (n - 1), far = Math.hypot(dx, dy) * (n - 1) > 0.25; for (let i = 0; i < n; i++) { const x = v[i * 3] - (far ? x0 + dx * i : mx), y = v[i * 3 + 1] - (far ? y0 + dy * i : my); v[i * 3] = rest.x + (cs * x - sn * y) * k; v[i * 3 + 1] = rest.y + (sn * x + cs * y) * k; v[i * 3 + 2] = v[i * 3 + 2] * k; } }
    // some takes open with the arms still swinging in: blend the first keys from the last
    for (const t of c.tracks) if (/(clavicle|upperarm|lowerarm|hand)_[lr]\.quaternion$/.test(t.name)) { const v = t.values = t.values.slice(), n = v.length / 4, at = (i: number) => new THREE.Quaternion().fromArray(v, i * 4); let N = 0; for (let i = 1; i < Math.min(12, n - 1); i++) if (at(i - 1).angleTo(at(i)) > 0.14) N = i; if (N) { const a = at(n - 1), b = at(N); for (let i = 0; i < N; i++) a.clone().slerp(b, (i + 1) / (N + 1)).toArray(v, i * 4); } }
    if (calm) steady(c); c.resetDuration(); return c;
  }
  /** metres a second this clip walks at: how fast the foot that carries you goes backwards under you */
  private carries(m: Move, root: THREE.Object3D) { const N = 60, p = new THREE.Vector3(), F = ['foot_l', 'foot_r'].map((n) => this.bones[n]), was = F.map(() => new THREE.Vector3()), v: number[] = []; for (const q of Object.values(this.m)) q.a.setEffectiveWeight(q === m ? 1 : 0); const low = [9, 9]; const S: { y: number; v: number }[][] = [[], []]; for (let i = 0; i <= N; i++) { m.a.time = m.len * i / N * 0.999; this.mix.update(0); root.updateMatrixWorld(true); F.forEach((f, j) => { p.setFromMatrixPosition(f.matrixWorld); if (i) S[j].push({ y: (p.y + was[j].y) / 2, v: (p.z - was[j].z) / (m.len / N) }); low[j] = Math.min(low[j], p.y); was[j].copy(p); }); } S.forEach((s, j) => { for (const q of s) if (q.y < low[j] + 0.035) v.push(-q.v); }); m.a.setEffectiveWeight(0); v.sort((a, b) => a - b); return Math.max(0.3, v[v.length >> 1] ?? 1); }
  get speeds() { return Object.fromEntries(Object.entries(this.m).map(([k, m]) => [k, +m.v.toFixed(2)])); }
  has(k: string) { return !!this.m[k]; }
  /** one move from start to end over whatever the legs do */
  play(k: string, rate = 1): Promise<void> { const m = this.m[k]; if (!m) return Promise.resolve(); this.once?.done(); return new Promise((done) => { m.a.time = 0; m.a.timeScale = rate; this.once = { k, t: 0, d: m.len / rate, done }; }); }
  private shove: { dx: number; dz: number; v: number; t: number; d: number; up: number; y: number } | null = null; /** a roll or a climb is moving you; the stick waits */ get pushed() { return !!this.shove; }
  /** moves you `far` metres along (dx, dz) in `sec` seconds; with `up` you go over anything lower than that */
  push(dx: number, dz: number, far: number, sec: number, up = 0) { const L = Math.hypot(dx, dz) || 1; this.shove = { dx: dx / L, dz: dz / L, v: far / sec, t: 0, d: sec, up, y: this.pos.y }; }
  /** (dx, dz) unit way in the world, want m/s. Turns, speeds up, slides along walls, keeps to the floor */
  walk(dt: number, dx: number, dz: number, want: number) {
    const u = this.shove; if (u) { const m = Math.min(dt, u.d - u.t); u.t += dt; const p = this.pos, y = p.y; if (u.up) p.y = Math.max(y, u.y + u.up); this.solids.move(p, this.r, u.dx * u.v * m, u.dz * u.v * m); this.vx = u.dx * u.v; this.vz = u.dz * u.v; const h = this.solids.floor(p.x, p.z, u.up ? u.y + u.up : y); p.y = u.up ? Math.max(h, u.y + u.up * Math.sin(Math.PI * Math.min(1, u.t / u.d))) : h; if (u.t >= u.d) { this.shove = null; this.speed = Math.min(u.v, PACE.jog); } this.pose(dt); return; }
    const go = want > 0.05; if (go) { [dx, dz] = this.round(dx, dz); const a = wrap(Math.atan2(dx, dz) - this.yaw), k = Math.min(Math.abs(a), dt * (this.speed < 0.6 ? 11 : 7.5 - Math.min(3, this.speed * 0.5)) * Math.min(1, 0.35 + Math.abs(a))); this.yaw = wrap(this.yaw + Math.sign(a) * k); this.lean += (Math.max(-1, Math.min(1, a * 1.6)) * Math.min(0.13, this.speed * 0.028) - this.lean) * Math.min(1, dt * 6); if (Math.abs(a) > 1.9) want *= 0.25; } else this.lean *= Math.exp(-dt * 7);
    const acc = want > this.speed ? 7.5 : 11; this.speed += Math.max(-acc * dt, Math.min(acc * dt, want - this.speed)); if (this.speed < 0.02) this.speed = 0; const x = this.pos.x, z = this.pos.z, m = this.speed * dt; this.solids.move(this.pos, this.r, Math.sin(this.yaw) * m, Math.cos(this.yaw) * m);
    if (dt > 0) { this.vx = (this.pos.x - x) / dt; this.vz = (this.pos.z - z) / dt; const real = Math.hypot(this.vx, this.vz); if (real < this.speed * 0.8) this.speed += (real - this.speed) * Math.min(1, dt * 12); } const h = this.solids.floor(this.pos.x, this.pos.z, this.pos.y), y = this.pos.y; this.pos.y = h > y ? Math.min(h, y + dt * 4.2) : Math.max(h, y - dt * 4.6); this.pose(dt);
  }
  /** someone else moves you (a fight): stand here, chest that way, `lift` off the floor. The legs follow the ground covered, backwards too */
  glide(dt: number, x: number, z: number, yaw: number, lift = 0) {
    const p = this.pos; if (dt > 0) { this.vx = (x - p.x) / dt; this.vz = (z - p.z) / dt; const v = Math.min(6.5, Math.hypot(this.vx, this.vz)); this.speed += (v - this.speed) * Math.min(1, dt * 14); if (this.speed < 0.05) this.speed = 0; } p.x = x; p.z = z; this.yaw = wrap(yaw); this.lean *= Math.exp(-dt * 7); const h = this.solids.floor(x, z, p.y - this.lift), y = p.y - this.lift; this.lift = lift; p.y = lift + (h > y ? Math.min(h, y + dt * 2.6) : Math.max(h, y - dt * 3.4));
    this.back = this.speed > 0.3 && Math.cos(wrap(Math.atan2(this.vx, this.vz) - this.yaw)) < -0.25; this.pose(dt); this.back = false;
  }
  private lift = 0; private back = false;
  private pose(dt: number) {
    const s = this.speed, W: Record<string, number> = {}, g = GAITS.filter((k) => this.m[k]); let rate = 0;
    // between two gaits both keep the same step, so the legs never cross
    if (s < 0.12) W.idle = 1; else { const P = g.map((k) => PACE[k]); let i = 0; while (i < g.length - 1 && s > P[i + 1]) i++; const a = g[i], b = g[Math.min(i + 1, g.length - 1)]; let k = s <= P[0] || a === b ? 0 : Math.min(1, (s - P[i]) / (P[i + 1] - P[i])); k = Math.max(0, Math.min(1, (k - 0.25) / 0.5)); const f = Math.min(1, (s - 0.12) / 0.5); W[a] = (1 - k) * f; W[b] = (W[b] ?? 0) + k * f; W.idle = 1 - f; const A = this.m[a], B = this.m[b]; rate = (1 - k) * (s / A.v / A.len) + k * (s / B.v / B.len); }
    const one = this.once; let over = 0; if (one) { one.t += dt; over = Math.min(1, one.t / 0.14, (one.d - one.t) / 0.2); if (one.t >= one.d) { this.once = null; one.done(); over = 0; } }
    this.phase = (this.phase + (this.back ? 1 - (rate * dt) % 1 : rate * dt)) % 1; const pull = 1 - Math.exp(-dt * 11); for (const [k, m] of Object.entries(this.m)) { const base = (W[k] ?? 0) * (1 - over); m.w = dt ? m.w + (base - m.w) * pull : base; let w = m.w; if (one?.k === k) w = over; m.a.setEffectiveWeight(w); if ((g as string[]).includes(k)) { m.a.timeScale = 0; m.a.time = this.phase * m.len; } }
    this.mix?.update(dt); this.wink(dt); this.arm(); this.body.rotation.z = -this.lean; this.o.rotation.y = this.yaw; if (this.speed > 0.4 && this.bones.foot_l) { this.st += rate * dt * 2 * Math.max(1, Math.round((this.m.walk?.w > 0.5 ? this.m.walk.len : this.m.jog?.len ?? 1) / 1.15)); if (this.st >= 1) { this.st -= Math.floor(this.st); this.left = !this.left; this.onStep?.(this.left, this.speed); } }
  }
  /** the lids close for a moment every few seconds */ private wink(dt: number) { this.blink -= dt; if (this.blink < -0.17) this.blink = 1.8 + Math.random() * 4; if (!this.shut.length) return; const k = this.blink < 0 ? Math.max(0, 1 - Math.abs(this.blink + 0.075) / 0.075) : 0; for (const [m, i] of this.shut) m.morphTargetInfluences![i] = k; }
  private shut: [THREE.Mesh, number][] = []; private side = 1;
  /** small things in your way: go round them on the side that is open, as anyone would. A wall still stops you */
  private round(dx: number, dz: number): [number, number] {
    const p = this.pos, r = this.r * 0.92, ok = (c: number, n: number) => { const x = dx * c + dz * n, z = dz * c - dx * n; for (const d of [0.28, 0.6, 0.95]) if (this.solids.touches(p.x + x * d, p.z + z * d, p.y, r)) return false; return true; };
    if (ok(1, 0)) return [dx, dz]; for (const a of [0.3, 0.6, 0.9, 1.2]) for (const s of [this.side, -this.side]) { const c = Math.cos(a), n = Math.sin(a) * s; if (ok(c, n)) { this.side = s; return [dx * c + dz * n, dz * c - dx * n]; } } return [dx, dz];
  }
  private left = false;
  private want: [{ p: THREE.Vector3; k: number }, { p: THREE.Vector3; k: number }] = [{ p: new THREE.Vector3(), k: 0 }, { p: new THREE.Vector3(), k: 0 }];
  /** hold this hand (0 left, 1 right) out towards a place in the world; k 0..1 */
  reach(h: 0 | 1, to: THREE.Vector3, k: number) { this.want[h].p.copy(to); this.want[h].k = k; }
  private arm() {
    if (this.want[0].k < 0.01 && this.want[1].k < 0.01) return; this.o.rotation.y = this.yaw; this.o.updateMatrixWorld(true); const A = new THREE.Vector3(), B = new THREE.Vector3(), q = new THREE.Quaternion(), P = new THREE.Quaternion(), W = new THREE.Quaternion();
    this.want.forEach((w, h) => { if (w.k < 0.01) return; const s = h ? 'r' : 'l'; for (const [a, b, bend] of [['upperarm_' + s, 'lowerarm_' + s, 0.28], ['lowerarm_' + s, 'hand_' + s, 0]] as const) { const u = this.bones[a], v = this.bones[b]; if (!u || !v) continue; A.setFromMatrixPosition(u.matrixWorld); B.setFromMatrixPosition(v.matrixWorld).sub(A).normalize(); const d = w.p.clone().sub(A).normalize(); d.y -= bend; d.normalize(); q.setFromUnitVectors(B, d); u.getWorldQuaternion(W); u.parent!.getWorldQuaternion(P); const to = P.invert().multiply(q.multiply(W)); u.quaternion.slerp(to, w.k); u.updateMatrixWorld(true); } });
  }
  hide(h: boolean) { this.body.visible = !h; }
}
