import * as THREE from 'three';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { currentLook, type Look } from '../look';

// The Hollow Night's time powers, as they look (the fight's rules live in fight.ts; this only listens and draws).
//   FREEZE  the Hollow stops mid-pose inside a skin of time-glass: a fresnel-lit crystalline shell grown out from the
//           chest in 0.15 s, its dust and breath hanging in the air, a cold ring of clock ticks on the ground where time
//           stopped, a one-frame cold shock across the screen. When it ends the glass cracks along its facets and falls
//           away in shards, the motes drop.
//   REWIND  (0.6 s) a ripple runs inward, the frame streaks toward its centre in warm sepia with the last frames left
//           behind as ghosts, then a snap (a small zoom punch and flash) when you land 4 s ago.
//   DYING   (the lethal-blow slow motion) colour drains, the edges close with a quickening heartbeat, and the only warm
//           light left is the pool round the Rewind button.
//   LOOP    (1 s) the moment you fell winds back into your body in a spiral, your fallen silhouette flashes gold where
//           you stood, and the new start unwinds out of the sepia and settles.
// Screen work is one block in Look's camera-post pass plus at most one half-res pass a frame; all of it is off unless
// a power is active.

type AnyUnit = { root: THREE.Object3D; frozen: number; state: string };
type Fight = { t: number; units: AnyUnit[]; me?: AnyUnit; camera: THREE.PerspectiveCamera | null; group: THREE.Group } & Record<string, unknown>;
const fight = () => (window as unknown as { __f1?: Fight }).__f1;
const ICE = new THREE.Color(0.5, 0.78, 1.0);
const sm = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

const SKIN_VS = /* glsl */ `
  #include <common>
  #include <skinning_pars_vertex>
  uniform float uInfl; varying vec3 vWP, vVN, vVV;
  void main(){
    #include <beginnormal_vertex>
    #include <skinbase_vertex>
    #include <skinnormal_vertex>
    #include <begin_vertex>
    #include <skinning_vertex>
    transformed += normalize(objectNormal) * uInfl;
    vec4 wp = modelMatrix * vec4(transformed, 1.0); vWP = wp.xyz;
    vec4 mv = viewMatrix * wp; vVV = -mv.xyz; vVN = normalize(normalMatrix * objectNormal);
    gl_Position = projectionMatrix * mv;
  }`;
const HASH = /* glsl */ `
  float th(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  vec3 tvor(vec3 p){ vec3 i = floor(p), f = fract(p); float d1 = 8.0, d2 = 8.0, id = 0.0;
    for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec3 g = vec3(x, y, z), c = i + g;
      vec3 r = g + vec3(th(c), th(c + 17.1), th(c + 31.7)) - f; float d = dot(r, r);
      if (d < d1) { d2 = d1; d1 = d; id = th(c + 5.3); } else if (d < d2) d2 = d; }
    return vec3(sqrt(d1), sqrt(d2), id); }`;

/** the time-glass shell: crystalline facets (3D Voronoi in world space), fresnel, glints, a growth front, crack lines */
function shellMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { uInfl: { value: 0.014 }, uOn: { value: 0 }, uCrack: { value: 0 }, uE: { value: 1 }, uO: { value: new THREE.Vector3() }, uT: { value: 0 } },
    vertexShader: SKIN_VS, transparent: true, depthWrite: false, blending: THREE.NormalBlending, side: THREE.FrontSide,
    fragmentShader: /* glsl */ `uniform float uOn, uCrack, uE, uT; uniform vec3 uO; varying vec3 vWP, vVN, vVV; ${HASH}
      void main(){
        vec3 N = normalize(vVN), V = normalize(vVV); float nv = clamp(abs(dot(N, V)), 0.0, 1.0); float fr = pow(1.0 - nv, 2.4);
        vec3 c = tvor(vWP * 10.0); float edge = 1.0 - smoothstep(0.0, 0.05, c.y - c.x);
        // each facet sits at its own tilt, so it catches the light (a glint) at its own angle
        float gl = pow(fract(c.z * 7.13 + dot(N, vec3(0.6, 0.75, 0.25)) * 1.7 + dot(V, vec3(0.3, 0.1, 0.5))), 18.0);
        float dist = length(vWP - uO) + th(floor(vWP * 22.0)) * 0.12, front = uOn * 1.6;
        if (dist > front) discard;
        float frontL = exp(-pow((front - dist) / 0.06, 2.0)) * (1.0 - smoothstep(0.85, 1.0, uOn) * 0.85);
        if (uCrack > 0.0 && c.z < uCrack * 1.2 - 0.15) discard;   // facets fall away one by one
        float crackL = uCrack > 0.0 ? edge * 2.6 * (1.0 - uCrack) : 0.0;
        // a glass skin over the body: deep cold in the facets' faces (it dims the body's own ice glow so the facets read),
        // bright at the grazing edges, the facet seams and glints
        float tone = 0.75 + 0.5 * th(vec3(c.z * 91.0));
        vec3 col = vec3(0.05, 0.11, 0.2) * tone + vec3(0.45, 0.72, 1.0) * (fr * 0.6 + edge * (0.1 + 0.4 * fr)) + vec3(0.85, 0.95, 1.0) * (gl * (0.2 + fr) * 0.8 + frontL * 1.6 + crackL * 0.8);
        float al = clamp(0.62 + fr * 0.3 + edge * 0.3 + frontL + crackL, 0.0, 0.95);
        gl_FragColor = vec4(col * uE, al); }`,
  });
}
/** the fallen life's silhouette: warm gold fill and rim, on top of everything, dissolving into motes */
function ghostMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { uInfl: { value: 0.0 }, uA: { value: 0 }, uFl: { value: 0 }, uCut: { value: 0 }, uE: { value: 1 } },
    vertexShader: SKIN_VS, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    fragmentShader: /* glsl */ `uniform float uA, uFl, uCut, uE; varying vec3 vWP, vVN, vVV; ${HASH}
      void main(){
        vec3 N = normalize(vVN), V = normalize(vVV); float fr = pow(1.0 - clamp(abs(dot(N, V)), 0.0, 1.0), 2.0);
        float n = th(floor(vWP * 30.0)); if (n < uCut) discard;
        vec3 col = vec3(1.0, 0.72, 0.32) * (0.12 + fr * 1.4) + vec3(1.0, 0.92, 0.75) * uFl * (0.6 + fr);
        gl_FragColor = vec4(col * uA * uE, 1.0); }`,
  });
}
/** the cold ring on the ground where time stopped: a thin line with clock ticks inside it and faint frost */
function ringMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { uR: { value: 0 }, uA: { value: 0 }, uE: { value: 1 }, uS: { value: 3.6 } },
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -4,
    vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `uniform float uR, uA, uE, uS; varying vec2 vU; ${HASH}
      void main(){
        vec2 p = (vU - 0.5) * uS; float r = length(p), a = atan(p.y, p.x) / 6.2831853 + 0.5;
        float line = exp(-pow((r - uR) / 0.018, 2.0));
        float f = fract(a * 60.0), f12 = fract(a * 12.0); float tick = 1.0 - smoothstep(0.08, 0.16, min(f, 1.0 - f));
        float big = 1.0 - smoothstep(0.006, 0.014, min(f12, 1.0 - f12));
        float tk = max(tick, big) * step(uR - mix(0.11, 0.22, big), r) * step(r, uR - 0.04);
        float frost = (1.0 - smoothstep(uR * 0.2, uR, r)) * smoothstep(0.55, 1.0, th(floor(vec3(p * 40.0, 1.0)))) * 0.5;
        float v = (line * 0.8 + tk * 0.45 + frost * 0.18) * step(r, uR + 0.08);
        gl_FragColor = vec4(vec3(0.5, 0.78, 1.0) * v * uA * uE, 1.0); }`,
  });
}

/** world-space glints, ash, breath and shards (CPU-moved, one draw) */
class Motes {
  N = 640; n = 0; p = new Float32Array(this.N * 3); v = new Float32Array(this.N * 3); c = new Float32Array(this.N * 3); s = new Float32Array(this.N);
  life = new Float32Array(this.N); age = new Float32Array(this.N); g = new Float32Array(this.N); held = new Uint8Array(this.N); tw = new Float32Array(this.N); owner = new Int32Array(this.N);
  base = new Float32Array(this.N * 3); size = new Float32Array(this.N);
  geo = new THREE.BufferGeometry(); mat: THREE.ShaderMaterial; points: THREE.Points;
  constructor() {
    this.geo.setAttribute('position', new THREE.BufferAttribute(this.p, 3).setUsage(THREE.DynamicDrawUsage));
    this.geo.setAttribute('aC', new THREE.BufferAttribute(this.c, 3).setUsage(THREE.DynamicDrawUsage));
    this.geo.setAttribute('aS', new THREE.BufferAttribute(this.s, 1).setUsage(THREE.DynamicDrawUsage));
    this.mat = new THREE.ShaderMaterial({ uniforms: { uPx: { value: 400 }, uE: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'attribute vec3 aC; attribute float aS; uniform float uPx; varying vec3 vC; void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_PointSize = max(1.5, aS * uPx / max(-mv.z, 0.1)); vC = aC; gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'uniform float uE; varying vec3 vC; void main(){ vec2 d = gl_PointCoord - 0.5; float a = exp(-dot(d, d) * 16.0); gl_FragColor = vec4(vC * a * uE, 1.0); }' });
    this.points = new THREE.Points(this.geo, this.mat); this.points.frustumCulled = false; this.points.renderOrder = 5;
  }
  /** kind: 0 ice glint, 1 ash, 2 breath, 3 shard, 4 gold mote */
  add(x: number, y: number, z: number, vx: number, vy: number, vz: number, kind: number, life: number, owner: number, held: boolean) {
    if (this.n >= this.N) return; const i = this.n++;
    this.p.set([x, y, z], i * 3); this.base.set([x, y, z], i * 3); this.v.set([vx, vy, vz], i * 3); this.life[i] = life; this.age[i] = 0; this.owner[i] = owner; this.held[i] = held ? 1 : 0;
    this.g[i] = kind === 3 ? -6 : kind === 1 ? -0.25 : kind === 4 ? 0.6 : -0.4; this.tw[i] = Math.random() * 10;
    const col = kind === 0 ? [0.75, 0.9, 1.0] : kind === 1 ? [0.16, 0.15, 0.15] : kind === 2 ? [0.12, 0.15, 0.2] : kind === 3 ? [0.8, 0.92, 1.0] : [1.0, 0.75, 0.35];
    this.c.set(col, i * 3); this.size[i] = kind === 0 ? 0.018 + Math.random() * 0.02 : kind === 1 ? 0.03 + Math.random() * 0.03 : kind === 2 ? 0.12 + Math.random() * 0.1 : kind === 3 ? 0.04 + Math.random() * 0.04 : 0.035;
  }
  release(owner: number, from: THREE.Vector3) {
    for (let i = 0; i < this.n; i++) if (this.owner[i] === owner && this.held[i]) { this.held[i] = 0; this.age[i] = 0; this.life[i] = 0.45 + Math.random() * 0.35;
      const dx = this.p[i * 3] - from.x, dz = this.p[i * 3 + 2] - from.z, L = Math.max(0.2, Math.hypot(dx, dz)); this.v[i * 3] = dx / L * 0.6; this.v[i * 3 + 1] = 0.2; this.v[i * 3 + 2] = dz / L * 0.6; }
  }
  drop(owner: number) { for (let i = 0; i < this.n; i++) if (this.owner[i] === owner) this.life[i] = 0; }
  update(dt: number, t: number) {
    let j = 0;
    for (let i = 0; i < this.n; i++) {
      if (!this.held[i]) { this.age[i] += dt; if (this.age[i] >= this.life[i]) continue; }
      if (j !== i) { for (let k = 0; k < 3; k++) { this.p[j * 3 + k] = this.p[i * 3 + k]; this.v[j * 3 + k] = this.v[i * 3 + k]; this.c[j * 3 + k] = this.c[i * 3 + k]; this.base[j * 3 + k] = this.base[i * 3 + k]; }
        this.life[j] = this.life[i]; this.age[j] = this.age[i]; this.g[j] = this.g[i]; this.held[j] = this.held[i]; this.tw[j] = this.tw[i]; this.owner[j] = this.owner[i]; this.size[j] = this.size[i]; }
      if (this.held[j]) {
        // held motes: they drift in for the first instant, then hang dead still; glints still catch the light
        const v = Math.hypot(this.v[j * 3], this.v[j * 3 + 1], this.v[j * 3 + 2]); const k = Math.exp(-dt * 30);
        for (let a = 0; a < 3; a++) { this.p[j * 3 + a] += this.v[j * 3 + a] * dt; this.v[j * 3 + a] *= k; } void v;
        this.s[j] = this.size[j] * (0.7 + 0.6 * Math.pow(0.5 + 0.5 * Math.sin(this.tw[j] + t * 2.3), 6));
      } else {
        this.v[j * 3 + 1] += this.g[j] * dt; const drag = Math.exp(-dt * 1.5);
        for (let a = 0; a < 3; a++) { this.p[j * 3 + a] += this.v[j * 3 + a] * dt; this.v[j * 3 + a] *= drag; }
        const f = 1 - this.age[j] / this.life[j]; this.s[j] = this.size[j] * (0.5 + 0.5 * f) * Math.min(1, f * 3);
      }
      j++;
    }
    this.n = j; this.geo.setDrawRange(0, this.n);
    for (const a of ['position', 'aC', 'aS']) (this.geo.getAttribute(a) as THREE.BufferAttribute).needsUpdate = true;
  }
}

type Frz = { id: number; unit: AnyUnit; shells: THREE.Mesh[]; mat: THREE.ShaderMaterial; ring: THREE.Mesh; rmat: THREE.ShaderMaterial; t: number; rel: number; shatter: boolean; at: THREE.Vector3; chest: THREE.Vector3 };

export class TimeFx {
  group = new THREE.Group(); private motes = new Motes(); private frz: Frz[] = []; private nid = 1;
  private look: Look | null = null; private scene: THREE.Scene | null = null; private lastT = -1; private wall = performance.now();
  // rewind
  private rwT = -1; private rwEnd = -1;
  // dying
  private dieK = 0; private beat = 0; private beatPh = 0;
  // loop
  private loopT = -1; private loopC = new THREE.Vector2(0.5, 0.5); private sil: THREE.Object3D | null = null; private silMat: THREE.ShaderMaterial | null = null; private silRel = new THREE.Matrix4(); private silBase = new THREE.Vector3();
  private onsetT = 9; private onsetUv = new THREE.Vector2(0.5, 0.5); private ringGeo = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
  active = false;

  constructor() {
    this.group.add(this.motes.points); this.group.name = 'timefx';
    addEventListener('tw:fx', (e) => { const d = (e as CustomEvent).detail as { id: string; x: number; y: number; z: number }; if (!d?.id?.startsWith('f_')) return; this.attach();
      if (d.id === 'f_freeze') this.onFreeze(new THREE.Vector3(d.x, d.y, d.z));
      else if (d.id === 'f_rewind') this.rewindStart();
      else if (d.id === 'f_loop') this.onLoop(); });
    (window as unknown as { __timefx: unknown }).__timefx = this;
  }
  /** hook into the Look's frame (first time a fight event arrives) */
  attach() { if (this.look || !currentLook) return; this.look = currentLook; this.look.time.pre = (s, c) => this.frame(s, c); }

  rewindStart() { this.attach(); this.rwT = 0; this.rwEnd = -1; }
  rewindEnd() { if (this.rwT >= 0 && this.rwEnd < 0) this.rwEnd = 0; }

  private ev() { const f = fight(); const e = f && typeof f.ev === 'function' ? Math.pow(2, -(f.ev as () => number)()) : 1; return e; }

  private onFreeze(at: THREE.Vector3) {
    const f = fight(); if (!f) return;
    let u: AnyUnit | null = null, bd = 0.25; for (const x of f.units) { const d = x.root.position.distanceTo(at); if (d < bd && x.frozen > 0) { bd = d; u = x; } }
    if (!u) return; for (const z of this.frz) if (z.unit === u) this.endFrz(z, true);
    const mat = shellMaterial(); const shells: THREE.Mesh[] = [];
    u.root.updateMatrixWorld(true);
    u.root.traverse((o) => { const m = o as THREE.SkinnedMesh; if (!m.isMesh || m.userData.timefx) return;
      let s: THREE.Mesh; if (m.isSkinnedMesh) { const k = new THREE.SkinnedMesh(m.geometry, mat); k.bind(m.skeleton, m.bindMatrix); s = k; } else s = new THREE.Mesh(m.geometry, mat);
      s.position.copy(m.position); s.quaternion.copy(m.quaternion); s.scale.copy(m.scale); s.frustumCulled = false; s.renderOrder = 4; s.userData.timefx = true; s.castShadow = false;
      m.parent?.add(s); shells.push(s); });
    const sc = u.root.scale.y, chest = new THREE.Vector3(at.x, at.y + 1.15 * sc, at.z);
    const rmat = ringMaterial(); const ring = new THREE.Mesh(this.ringGeo, rmat); ring.scale.setScalar(3.6); ring.position.set(at.x, at.y + 0.04, at.z); ring.renderOrder = 3; this.group.add(ring);
    const id = this.nid++; const z: Frz = { id, unit: u, shells, mat, ring, rmat, t: 0, rel: -1, shatter: false, at: at.clone(), chest };
    mat.uniforms.uO.value.copy(chest); this.frz.push(z);
    // motes: ice glints in a loose column round the body, ash at all heights, a breath cloud just ahead of the face
    const fwd = new THREE.Vector3(Math.sin(u.root.rotation.y), 0, Math.cos(u.root.rotation.y)); const M = this.motes;
    for (let i = 0; i < 70; i++) { const a = Math.random() * 6.283, r = 0.35 + Math.pow(Math.random(), 0.7) * 0.75, y = Math.random() * 2.0 * sc;
      M.add(at.x + Math.cos(a) * r, at.y + y, at.z + Math.sin(a) * r, Math.cos(a) * 0.6, 0.15, Math.sin(a) * 0.6, 0, 9, id, true); }
    for (let i = 0; i < 26; i++) { const a = Math.random() * 6.283, r = 0.3 + Math.random() * 0.9;
      M.add(at.x + Math.cos(a) * r, at.y + 0.2 + Math.random() * 1.8 * sc, at.z + Math.sin(a) * r, (Math.random() - 0.5) * 0.8, -0.2, (Math.random() - 0.5) * 0.8, 1, 9, id, true); }
    const mouth = new THREE.Vector3(at.x, at.y + 1.6 * sc, at.z).addScaledVector(fwd, 0.22);
    for (let i = 0; i < 9; i++) { const k = i / 9; M.add(mouth.x + fwd.x * k * 0.35 + (Math.random() - 0.5) * 0.12, mouth.y - k * 0.06 + (Math.random() - 0.5) * 0.08, mouth.z + fwd.z * k * 0.35 + (Math.random() - 0.5) * 0.12,
      fwd.x * 1.2, 0, fwd.z * 1.2, 2, 9, id, true); }
    this.onsetT = 0; this.project(chest, this.onsetUv);
  }
  private endFrz(z: Frz, now = false) {
    for (const s of z.shells) s.removeFromParent(); this.group.remove(z.ring); z.mat.dispose(); z.rmat.dispose();
    if (now) this.motes.drop(z.id); this.frz = this.frz.filter((x) => x !== z);
  }
  private project(p: THREE.Vector3, out: THREE.Vector2) { const c = fight()?.camera; if (!c) { out.set(0.5, 0.5); return; } const v = p.clone().project(c); out.set(v.x * 0.5 + 0.5, v.y * 0.5 + 0.5); }

  private onLoop() {
    const f = fight(); if (!f || !this.look) return; this.loopT = 0; this.look.time.snap = true;
    const cam = f.camera, me = f.me; this.clearSil();
    if (cam && me) {
      me.root.updateMatrixWorld(true); cam.updateMatrixWorld();
      const sil = cloneSkinned(me.root); const mat = ghostMaterial(); this.silMat = mat;
      sil.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.material = mat; m.renderOrder = 990; m.frustumCulled = false; m.castShadow = false; } });
      this.silRel.copy(cam.matrixWorld).invert().multiply(me.root.matrixWorld); sil.matrixAutoUpdate = false; this.sil = sil; this.group.add(sil);
      const c = me.root.position.clone(); c.y += 1.0; this.project(c, this.loopC); this.silBase.copy(me.root.position);
    }
    for (const z of [...this.frz]) this.endFrz(z, true);
  }
  private clearSil() { if (this.sil) { this.group.remove(this.sil); this.silMat?.dispose(); this.sil = null; this.silMat = null; } }

  /** every Look.render: advance the effects by the fight's own clock and set the screen uniforms */
  private frame(scene: THREE.Scene, camera: THREE.Camera) {
    const f = fight(); const T = this.look!.time;
    if (scene !== this.scene) { this.scene?.remove(this.group); scene.add(this.group); this.scene = scene; }
    const now = performance.now(); let dt = f ? (this.lastT < 0 ? 0 : f.t - this.lastT) : (now - this.wall) / 1000; this.wall = now; if (f) this.lastT = f.t;
    dt = Math.max(0, Math.min(0.1, dt)); const E = this.ev(); const t = f?.t ?? now / 1000;
    const r = (this.look as unknown as { renderer: THREE.WebGLRenderer }).renderer; const pc = camera as THREE.PerspectiveCamera;
    this.motes.mat.uniforms.uPx.value = r.getDrawingBufferSize(new THREE.Vector2()).y * (pc.projectionMatrix?.elements[5] ?? 1) / 2; this.motes.mat.uniforms.uE.value = E;

    // ---- freeze ----
    for (const z of [...this.frz]) {
      const u = z.unit; z.t += dt; const live = f && f.units.includes(u) && u.state !== 'dead';
      if (!live) { this.endFrz(z, true); continue; }
      if (z.rel < 0 && (u.frozen <= 0 || u.state === 'dying')) { z.rel = 0; z.shatter = u.state === 'dying'; this.motes.release(z.id, z.at);
        // the glass breaks: shards fly from the body
        const n = z.shatter ? 30 : 44; const sc = u.root.scale.y;
        for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, y = 0.2 + Math.random() * 1.6 * sc, sp = 1.2 + Math.random() * 2.2;
          this.motes.add(z.at.x + Math.cos(a) * 0.25, z.at.y + y, z.at.z + Math.sin(a) * 0.25, Math.cos(a) * sp, 0.8 + Math.random() * 1.8, Math.sin(a) * sp, 3, 0.4 + Math.random() * 0.4, z.id, false); } }
      const on = 1 - Math.pow(1 - Math.min(1, z.t / 0.15), 3);
      z.mat.uniforms.uOn.value = on; z.mat.uniforms.uE.value = E; z.mat.uniforms.uT.value = t;
      let ringR = 1.1 * on, ringA = on < 1 ? 1.2 : 0.4 + 0.06 * Math.sin(t * 3);
      if (z.rel >= 0) { z.rel += dt; const d = z.shatter ? 0.16 : 0.32, k = Math.min(1, z.rel / d);
        z.mat.uniforms.uCrack.value = Math.max(0.02, k); ringR = 1.1 + z.rel * 2.5; ringA = Math.max(0, 1.2 - z.rel * 2.6);
        for (const s of z.shells) s.visible = k < 1;
        if (z.rel > 0.5) { this.group.remove(z.ring); }
        if (z.rel > 0.85) { this.endFrz(z, true); continue; } }
      z.rmat.uniforms.uR.value = ringR; z.rmat.uniforms.uA.value = ringA; z.rmat.uniforms.uE.value = E;
    }
    this.motes.update(dt, t);
    // onset shock across the screen (0.35 s)
    if (this.onsetT < 0.3) { this.onsetT += dt; const k = Math.max(0, 1 - this.onsetT / 0.26); T.frz.set(this.onsetUv.x, this.onsetUv.y, k * k, 0.04 + (1 - k) * 0.32); } else T.frz.set(0, 0, 0, 0);

    // ---- rewind ----
    const rewinding = f ? (f.rewinding as number) >= 0 : false;
    if (rewinding && this.rwT < 0) this.rewindStart(); if (!rewinding && this.rwT >= 0 && this.rwEnd < 0) this.rewindEnd();
    let ghost = 0;
    if (this.rwT >= 0) { this.rwT += dt; if (this.rwEnd >= 0) this.rwEnd += dt;
      const kin = Math.min(1, this.rwT / 0.08), kout = this.rwEnd < 0 ? 1 : Math.max(0, 1 - this.rwEnd / 0.16), k = kin * kout;
      const rp = Math.min(1, this.rwT / 0.32); const snap = this.rwEnd < 0 ? 0 : Math.exp(-this.rwEnd / 0.07) * (this.rwEnd < 0.3 ? 1 : 0);
      T.rw.set(k, rp < 1 ? 1.05 * (1 - rp) : 0, rp < 1 ? Math.sin(rp * Math.PI) : 0, snap); ghost = Math.max(ghost, k);
      if (this.rwEnd > 0.35) { this.rwT = -1; this.rwEnd = -1; T.rw.set(0, 0, 0, 0); } }
    else T.rw.set(0, 0, 0, 0);

    // ---- dying (slow motion) ----
    const dying = f ? (f.dying as number) : -1;
    if (dying >= 0) { const want = 0.62 + 0.38 * sm(0, 1.4, dying); this.dieK += (want - this.dieK) * Math.min(1, dt * 14);
      // the heartbeat quickens from 70 to ~150 bpm
      const bpm = 70 + 80 * sm(0, 1.5, dying); this.beatPh += dt * bpm / 60; const ph = this.beatPh % 1;
      this.beat = Math.exp(-ph * 14) + 0.6 * (ph > 0.2 ? Math.exp(-(ph - 0.2) * 16) : 0); }
    else { this.dieK = Math.max(0, this.dieK - dt / 0.15); if (this.dieK === 0) this.beatPh = 0; this.beat *= Math.exp(-dt * 10); }
    if (this.dieK > 0) { const el = (f?.el as Record<string, HTMLElement> | undefined)?.rewind; let bx = 0.85, by = 0.2;
      if (el) { const b = el.getBoundingClientRect(); if (b.width) { bx = (b.left + b.width / 2) / innerWidth; by = 1 - (b.top + b.height / 2) / innerHeight; } }
      T.die.set(this.dieK, this.beat, bx, by); } else T.die.set(0, 0, 0.85, 0.2);

    // ---- time loop ----
    if (this.loopT >= 0) { this.loopT += dt; const lt = this.loopT; ghost = Math.max(ghost, 1 - sm(0.4, 1.0, lt));
      T.loop.set(Math.min(1, lt), this.loopC.x, this.loopC.y, Math.exp(-Math.pow((lt - 0.42) / 0.07, 2)));
      if (this.sil && this.silMat) { const cam = camera; this.sil.matrix.multiplyMatrices(cam.matrixWorld, this.silRel); this.sil.matrixWorldNeedsUpdate = true;
        const U = this.silMat.uniforms; U.uE.value = E; U.uA.value = sm(0.18, 0.4, lt) * (1 - sm(0.75, 1.1, lt)); U.uFl.value = 0.6 * Math.exp(-Math.pow((lt - 0.45) / 0.08, 2)); U.uCut.value = sm(0.55, 1.1, lt);
        if (lt > 0.55 && lt < 1.05) { const p = new THREE.Vector3().setFromMatrixPosition(this.sil.matrix);
          for (let i = 0; i < 3; i++) this.motes.add(p.x + (Math.random() - 0.5) * 0.5, p.y + Math.random() * 1.7, p.z + (Math.random() - 0.5) * 0.5, (Math.random() - 0.5) * 0.3, 0.4 + Math.random() * 0.5, (Math.random() - 0.5) * 0.3, 4, 0.6 + Math.random() * 0.4, 0, false); } }
      if (lt >= 1.15) { this.loopT = -1; this.clearSil(); } }
    if (this.loopT < 0) T.loop.set(-1, 0.5, 0.5, 0);

    T.ghost = ghost; T.ghostDecay = T.ghostDecay === 0 ? 0.0001 : Math.exp(-dt / 0.09) * 0.97;
    const screen = T.rw.x > 0 || T.rw.z > 0 || T.rw.w > 0.002 || T.die.x > 0 || T.loop.x >= 0 || T.frz.z > 0.001;
    T.on = screen ? 1 : 0; this.active = screen || this.frz.length > 0 || this.motes.n > 0 || !!this.sil;
    this.group.visible = !T.bypass;
    if (ghost === 0) T.ghostDecay = 0;   // next ghost run starts from the current frame
  }

  /** for the gate: what is live now */
  state() { const T = this.look?.time; return { on: T?.on ?? 0, active: this.active, freezes: this.frz.length, motes: this.motes.n, sil: !!this.sil, rw: T?.rw.toArray(), die: T?.die.toArray(), loop: T?.loop.toArray(), frz: T?.frz.toArray(), ghost: T?.ghost }; }
}

export const timeFx = new TimeFx();
void ICE;
