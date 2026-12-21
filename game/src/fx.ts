import * as THREE from 'three';

// Effects pipeline flipbooks (tools/pipes/effects/atlas.py -> <id>_atlas.webp + <id>.fx.json): grid, fps, size in
// metres, pivot, blend, loop. Played as camera-facing cards (upright media turn about y only), in world time so Hold
// freezes them. Frames are premultiplied RGBA. Scattering media (steam, smoke, dust, snow) are lit: the frame is an
// albedo-like value times the scene's sun+sky irradiance / pi; emitters (fire, sparks, embers, lightning) are radiance in
// display units, scaled by `emit` (the caller passes 2^-EV so they sit at the same exposure as the frame they came from).
export type FxMeta = { id: string; kind: string; atlas: string; cols: number; rows: number; frames: number; fps: number; size_m: number[]; pivot?: string; blend?: string; loop?: boolean };
const EMITTERS = new Set(['fire', 'sparks', 'embers', 'lightning', 'explosion']);
const cache = new Map<string, Promise<{ meta: FxMeta; tex: THREE.Texture }>>();

export class Flipbook {
  mesh: THREE.Mesh; t = 0; private u: Record<string, THREE.IUniform>;
  constructor(public meta: FxMeta, tex: THREE.Texture, light: THREE.Color, pivotX = 0) {
    const [w, h] = meta.size_m.length ? meta.size_m : [1, 1]; const g = new THREE.PlaneGeometry(w, h);
    if ((meta.pivot ?? 'bottom_centre') === 'bottom_centre') g.translate(-pivotX, h / 2, 0);   // pivotX: a point on the card's base (m from centre) to stand on the ground point
    this.u = { tAtlas: { value: tex }, uGrid: { value: new THREE.Vector2(meta.cols, meta.rows) }, uFrame: { value: 0 }, uNext: { value: 1 }, uMix: { value: 0 }, uLight: { value: light }, uOpacity: { value: 1 } };
    const m = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, premultipliedAlpha: true, fog: false,
      blending: meta.blend === 'additive' ? THREE.AdditiveBlending : THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform sampler2D tAtlas; uniform vec2 uGrid; uniform float uFrame, uNext, uMix, uOpacity; uniform vec3 uLight; varying vec2 vUv;
        vec4 cell(float f) { vec2 c = vec2(mod(f, uGrid.x), floor(f / uGrid.x)); return texture2D(tAtlas, (c + vec2(vUv.x, 1.0 - vUv.y)) / uGrid); }   // row 0 = top of the atlas (flipY off)
        void main() { vec4 a = cell(uFrame), b = cell(uNext); vec4 c = mix(a, b, uMix);
          c.rgb = pow(max(c.rgb, 0.0), vec3(2.2)) * uLight; gl_FragColor = c * uOpacity; }` });
    m.side = THREE.DoubleSide; tex.flipY = false; this.u = m.uniforms;   // the material may hold its own copy
    this.mesh = new THREE.Mesh(g, m); this.mesh.frustumCulled = false;
    this.mesh.onBeforeRender = (_r, _s, cam) => { // face the camera about the vertical axis
      const p = new THREE.Vector3().setFromMatrixPosition(this.mesh.matrixWorld); this.mesh.rotation.set(0, Math.atan2(cam.position.x - p.x, cam.position.z - p.z), 0); this.mesh.updateMatrixWorld(); };
  }
  static async load(base: string, id: string, light: THREE.Color, pivotX = 0) {
    let p = cache.get(base + id);
    if (!p) { p = (async () => { const meta = (await (await fetch(base + id + '.fx.json')).json()) as FxMeta; const tex = await new THREE.TextureLoader().loadAsync(base + meta.atlas); tex.colorSpace = THREE.NoColorSpace; tex.generateMipmaps = true; return { meta, tex }; })(); cache.set(base + id, p); }
    const { meta, tex } = await p; const f = new Flipbook(meta, tex, light, pivotX); f.id = id; return f;
  }
  get done() { return this.meta.loop === false && this.t * this.meta.fps >= this.meta.frames; }
  id = '';
  play() { this.t = 0; const p = new THREE.Vector3().setFromMatrixPosition(this.mesh.matrixWorld); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: this.id, x: p.x, y: p.y, z: p.z } })); }   // sound (src/audio)
  get emitter() { return EMITTERS.has(this.meta.kind); }
  set opacity(v: number) { this.u.uOpacity.value = v; this.mesh.visible = v > 0.003; }
  update(dt: number) {
    this.t += dt; const f = this.t * this.meta.fps, n = this.meta.frames; const loop = this.meta.loop !== false;
    const i = loop ? Math.floor(f) % n : Math.min(n - 1, Math.floor(f)); this.u.uFrame.value = i; this.u.uNext.value = loop ? (i + 1) % n : Math.min(n - 1, i + 1); this.u.uMix.value = f - Math.floor(f);
  }
}

// A cloud-to-ground flash in time (s from the first return stroke): the strokes of one flash, each a 1-3 frame peak that
// lights the whole scene, the channel glowing dimmer between them (continuing current), 4-6 strokes over ~0.3-0.8 s as
// real multi-stroke flashes. channel: the channel's brightness 0-1; flash: the scene flash 0-1. dur cuts the flash short.
// FLASH_EV: how far a full return-stroke flash lifts the frame (views/world.ts); the channel's own radiance is divided by it
export const FLASH_EV = 1.5;
const STROKES: [number, number][] = [[0, 1], [0.085, 0.55], [0.19, 0.9], [0.34, 0.5], [0.52, 0.75], [0.71, 0.45]];
export function strikeEnvelope(t: number, dur: number) {
  if (!(t >= 0 && t < dur)) return { channel: 0, flash: 0 };
  let ch = 0, fl = 0;
  for (const [s, p] of STROKES) { if (t < s || s >= dur) continue; const d = t - s, k = d < 0.045 ? 1 : Math.exp(-(d - 0.045) / 0.035);
    fl = Math.max(fl, p * k); ch = Math.max(ch, p * (0.45 + 0.55 * k)); }
  const tail = Math.min(1, (dur - t) / 0.12); return { channel: ch * tail, flash: fl * tail };
}

// The lightning bolt as the effects pipeline's own 3D channel (lightning_strike_bolt.json: segments a->b in metres,
// x across, y depth, z up, with each segment's share of the current), drawn as screen-space ribbons: a hard white core
// that never gets wider than ~2-3 px however close the camera is (a real channel is centimetres across; what a camera
// sees is its saturated core plus a soft glow), and a faint violet-white glow. Width and brightness follow the current,
// so branches thin and fade toward their tips. Max blending: the thousands of short pieces overlap at every joint
// without beading. The solver's 3.75 m lattice is broken up (joints jittered, every piece kinked by multi-octave
// midpoint displacement) and the solver's branches are joined by recursive procedural ones (more of them high up, as in
// photos). Strike point at the group's origin.
type Seg = { a: THREE.Vector3; b: THREE.Vector3; c: number };
export class BoltMesh {
  group = new THREE.Group(); height = 0; private u: Record<string, THREE.IUniform>; private topXZ = new THREE.Vector2();
  constructor(path: { segments: { a: number[]; b: number[]; current: number; main: boolean }[] }, seed0 = 7) {
    const low = path.segments.filter((g) => g.main).reduce((m, g) => (g.b[2] < m.b[2] ? g : m)).b;
    let seed = seed0; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, sr = () => rnd() - 0.5;
    const v = (p: number[]) => new THREE.Vector3(p[0] - low[0], p[2] - low[2], -(p[1] - low[1]));   // strike point at the origin
    const jit = new Map<string, THREE.Vector3>();
    const J = (p: number[]) => { const k = p.map((x) => Math.round(x * 100)).join(); let o = jit.get(k); const q = v(p);
      if (!o) { const s = Math.min(1, q.y / 12); o = new THREE.Vector3(sr(), sr() * 0.7, sr()).multiplyScalar(1.8 * s); jit.set(k, o); } return q.add(o); };   // the strike point stays put
    const segs: Seg[] = [];
    const split = (a: THREE.Vector3, b: THREE.Vector3, c: number, d: number, amp: number) => { if (d === 0) { segs.push({ a, b, c }); return; }
      const ab = b.clone().sub(a), L = ab.length(); const r = new THREE.Vector3(sr(), sr(), sr()); r.addScaledVector(ab, -r.dot(ab) / Math.max(L * L, 1e-9));
      const m = a.clone().lerp(b, 0.4 + 0.2 * rnd()).addScaledVector(r, L * amp * 2); split(a, m, c, d - 1, amp * 0.92); split(m, b, c, d - 1, amp * 0.92); };
    for (const g of path.segments) split(J(g.a), J(g.b), g.current, g.current > 0.3 ? 4 : 3, 0.19);
    const main = segs.filter((s) => s.c > 0.3); this.height = Math.max(...segs.map((s) => Math.max(s.a.y, s.b.y)));
    // procedural branches: a kinked random walk down and out from the channel, current falling to its tip, forking again
    const grow = (p: THREE.Vector3, dir: THREE.Vector3, len: number, c: number, gen: number) => {
      const q = p.clone(), d = dir.clone(); let w = 0;
      while (w < len && q.y > 1) { const step = 0.8 + rnd() * 2.2; d.add(new THREE.Vector3(sr(), sr() * 0.8, sr()).multiplyScalar(1.1)).normalize(); if (d.y > -0.12) { d.y = -0.12 - rnd() * 0.3; d.normalize(); }
        const n = q.clone().addScaledVector(d, step); const cc = c * (1 - 0.9 * Math.min(1, w / len)); split(q.clone(), n, cc, 1, 0.2); q.copy(n); w += step;
        if (gen < 3 && rnd() < 0.035 - gen * 0.008) { const h = new THREE.Vector3(sr(), 0, sr()).normalize(); grow(q, d.clone().addScaledVector(h, 0.9).normalize(), (len - w) * (0.3 + 0.4 * rnd()), cc * 0.55, gen + 1); } } };
    for (const s of main) { const h = s.a.y / this.height; if (h < 0.03 || rnd() > 0.002 + 0.006 * h) continue;
      const out = new THREE.Vector3(sr(), 0, sr()).normalize().multiplyScalar(0.6 + 0.6 * rnd()), dir = out.add(new THREE.Vector3(0, -(0.5 + 0.7 * rnd()), 0)).normalize();
      grow(s.a, dir, 12 + rnd() * (30 + 170 * h), 0.12 + 0.2 * rnd(), 0); }
    const top = main.reduce((m, s) => (s.a.y > m.y ? s.a : m), main[0].a); this.topXZ.set(top.x, top.z);
    // ribbons: 4 vertices per piece (end 0/1, side -1/1), both ends on every vertex so the vertex shader can build the
    // piece's screen-space normal
    const n = segs.length, A = new Float32Array(n * 12), B = new Float32Array(n * 12), Q = new Float32Array(n * 8), C = new Float32Array(n * 4), H = new Float32Array(n * 4), I = new Uint32Array(n * 6);
    segs.forEach((s, i) => { for (let k = 0; k < 4; k++) { const j = i * 4 + k; A.set([s.a.x, s.a.y, s.a.z], j * 3); B.set([s.b.x, s.b.y, s.b.z], j * 3); Q.set([k >> 1, k & 1 ? 1 : -1], j * 2); C[j] = s.c; H[j] = (k >> 1 ? s.b.y : s.a.y) / this.height; }
      I.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3], i * 6); });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(A, 3)); g.setAttribute('aB', new THREE.BufferAttribute(B, 3)); g.setAttribute('aQ', new THREE.BufferAttribute(Q, 2));
    g.setAttribute('aC', new THREE.BufferAttribute(C, 1)); g.setAttribute('aH', new THREE.BufferAttribute(H, 1)); g.setIndex(new THREE.BufferAttribute(I, 1));
    const m = new THREE.ShaderMaterial({ side: THREE.DoubleSide, transparent: true, depthWrite: false, depthTest: true, fog: false, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
      uniforms: { uRes: { value: new THREE.Vector2(390, 844) }, uRad: { value: 1 }, uGlow: { value: new THREE.Color(0.78, 0.74, 1.0) }, uGlowK: { value: 0.05 }, uCoreMax: { value: 0.9 }, uGlowMax: { value: 9 } },
      vertexShader: /* glsl */ `attribute vec3 aB; attribute vec2 aQ; attribute float aC, aH; uniform vec2 uRes; uniform float uCoreMax, uGlowMax; varying float vX, vHc, vHg, vI;
        void main() {
          vec4 ca = projectionMatrix * modelViewMatrix * vec4(position, 1.0), cb = projectionMatrix * modelViewMatrix * vec4(aB, 1.0);
          const float nw = 0.05; if (ca.w < nw && cb.w < nw) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
          if (ca.w < nw) ca = mix(ca, cb, (nw - ca.w) / (cb.w - ca.w)); else if (cb.w < nw) cb = mix(cb, ca, (nw - cb.w) / (ca.w - cb.w));
          vec2 hr = 0.5 * uRes, d = (cb.xy / cb.w - ca.xy / ca.w) * hr; float L = length(d); vec2 dir = L > 1e-4 ? d / L : vec2(0.0, 1.0), nrm = vec2(-dir.y, dir.x);
          vec4 c = aQ.x < 0.5 ? ca : cb; float pxm = hr.y * projectionMatrix[1][1] / c.w, cs = sqrt(aC);   // px per metre here
          vHc = clamp((0.03 + 0.12 * cs) * pxm, 0.42, uCoreMax) * (0.6 + 0.4 * cs);
          vHg = clamp(2.0 * cs * pxm, 1.2, uGlowMax * (0.35 + 0.65 * cs));
          float hw = 2.0 * vHc + 3.0 * vHg;
          c.xy += (nrm * aQ.y * hw + dir * (aQ.x * 2.0 - 1.0) * min(hw, 3.0) * 0.5) / hr * c.w;
          gl_Position = c; vX = aQ.y * hw; vI = pow(aC, 0.8) * smoothstep(1.0, 0.8, aH);   // the top fades into the cloud base
        }`,
      fragmentShader: /* glsl */ `uniform float uRad, uGlowK; uniform vec3 uGlow; varying float vX, vHc, vHg, vI;
        void main() { float core = exp(-vX * vX / (vHc * vHc)), glow = exp(-abs(vX) / vHg);
          gl_FragColor = vec4(uRad * vI * (vec3(core) + uGlow * glow * uGlowK), 1.0); }` });
    this.u = m.uniforms; const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false;
    mesh.onBeforeRender = (r) => { r.getDrawingBufferSize(this.u.uRes.value); };
    this.group.add(mesh); this.group.visible = false;
  }
  /** turn the channel about its strike point so its top lies away from the camera (lean: radians off that line): up
   *  close the channel comes down out of the cloud toward you instead of wandering off the frame */
  face(cam: THREE.Vector3, lean = 0) { const p = this.group.position, want = Math.atan2(p.x - cam.x, p.z - cam.z) + lean, have = Math.atan2(this.topXZ.x, this.topXZ.y);
    this.group.rotation.y = want - have; }
  set radiance(k: number) { this.u.uRad.value = k; }
  set visible(on: boolean) { this.group.visible = on; }
}
