import * as THREE from 'three';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import { ultra, ultraDpr } from './tier';
import { installRealChunks, REAL, part, REAL_TONE_PARS, REAL_TONE, REAL_CONTACT_PARS, REAL_CONTACT, RealCam } from './realframe';

// The game draws the way the asset pipelines render (owner 10 Dec: in-game rendering must match pipeline renders).
// Numbers from tools/pipes/GAME_FREEZE.json "render" + qa/light.py, the light every judged sheet used:
//  - world = the captured sky with its sun cut out (public/sky/env_<time>.hdr, strength 1)
//  - sun = a directional light of irradiance mean(sun_irradiance_rgb), colour rgb/max(rgb), from sky.json
//  - exposure EV = log2(pi / (E_sun sin(el) + E_sky)) (an 18% grey card on flat ground = mid grey), then field shots
//    meter the frame to mean output luma 0.44 (Meter below, like a camera / the eye adapting)
//  - AgX with the look "AgX - Medium High Contrast" (Blender: contrast 1.2 in AgX log space about middle grey)
// three.js uses the same physical units (DirectionalLight intensity = irradiance, Lambert = albedo/pi), so the numbers
// carry over 1:1. Sun direction = Blender's formula d = (-cos az cos el, sin az cos el, sin el) mapped (x, z, -y); three's
// equirect then puts the env's circumsolar glow on that sun with no extra turn (render-match on hide_tent: the opposite
// guess lit the subject from the blue side, +11-20%). yaw_deg was only the pipeline's camera framing and is not applied.

// The view transform is Blender's own (AgX, look "AgX - Medium High Contrast"), baked by tools/game/bake_view_lut.py
// into a 33^3 LUT over log2 scene values and applied in a final full-screen pass. three's AgX approximation measured
// 15-25% brighter and ~20% flatter than the pipeline renders on the same scene (render-match, hide_tent grey pass).
const LUT_N = 33, LOG_MIN = -12, LOG_MAX = 10;
let lutData: Float32Array | null = null;
export async function loadLut(base: string) {
  const h = new Uint16Array(await (await fetch(base + 'look/agx_mhc.bin')).arrayBuffer());
  lutData = new Float32Array(h.length); for (let i = 0; i < h.length; i++) lutData[i] = THREE.DataUtils.fromHalfFloat(h[i]);
  // half floats: iPhones can't filter 32-bit float textures (no OES_texture_float_linear), a FloatType LUT drew black there
  const rgba = new Uint16Array(LUT_N ** 3 * 4); for (let i = 0; i < LUT_N ** 3; i++) { rgba[i * 4] = h[i * 3]; rgba[i * 4 + 1] = h[i * 3 + 1]; rgba[i * 4 + 2] = h[i * 3 + 2]; rgba[i * 4 + 3] = 0x3c00; }
  const t = new THREE.Data3DTexture(rgba, LUT_N, LUT_N, LUT_N); t.type = THREE.HalfFloatType; t.format = THREE.RGBAFormat;
  t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.needsUpdate = true; t.colorSpace = THREE.NoColorSpace;
  if (part('g')) { const g = await fetch(base + 'look/real_day.bin'); if (g.ok) {   // ?real: the same LUT with the photo-fitted grade baked in (tools/game/fit_real_lut.py); the meter keeps the old one, so exposure does not move
    const k = new Uint16Array(await g.arrayBuffer()); for (let i = 0; i < LUT_N ** 3; i++) for (let c = 0; c < 3; c++) rgba[i * 4 + c] = k[i * 3 + c]; } }
  return t;
}
// the same transform on the CPU (metering): scene linear in, display-linear out (trilinear in the LUT)
export function viewTransform(rgb: number[]): number[] {
  const L = lutData!; const t = rgb.map((x) => Math.min(1, Math.max(0, (Math.log2(Math.max(x, 2 ** LOG_MIN)) - LOG_MIN) / (LOG_MAX - LOG_MIN))) * (LUT_N - 1));
  const i0 = t.map((x) => Math.min(LUT_N - 2, Math.floor(x))), f = t.map((x, k) => x - i0[k]); const out = [0, 0, 0];
  for (let dr = 0; dr < 2; dr++) for (let dg = 0; dg < 2; dg++) for (let db = 0; db < 2; db++) {
    const w = (dr ? f[0] : 1 - f[0]) * (dg ? f[1] : 1 - f[1]) * (db ? f[2] : 1 - f[2]); const idx = ((i0[0] + dr) * LUT_N * LUT_N + (i0[1] + dg) * LUT_N + (i0[2] + db)) * 3;
    out[0] += w * L[idx]; out[1] += w * L[idx + 1]; out[2] += w * L[idx + 2];
  }
  return out;
}
const toSrgb = (x: number) => (x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055);

// Renders the scene in scene-linear light to a float target, then exposure + Blender's view transform to the screen.
// Blender's view transform (baked LUT), then what qa/camera_post.py adds to every pipeline photo (prop_shot CAMERA_POST=1:
// the judged sheets all carry it): lateral chromatic aberration, 3x3 lens softness mixed 35%, cos^4-like vignette (25% at
// the corners), the in-camera tanh S-curve about the frame's mean luma (TONE 1.7) and luminance-dependent sensor noise.
// Pass 1: scene HDR -> exposure -> view LUT -> display sRGB into a mipmapped target (its top mip = the frame mean).
// Pass 2: the camera post, display-referred, exactly as the numpy code. ?post=0 turns pass 2 off (strength 0).
// Time powers (fight/timefx.ts drives these): one display-referred block inside the camera-post pass (no extra full
// pass), plus at most one half-resolution pass a frame (the ghost-trail history, or a one-off snapshot). All zero = off:
// the shader branch is skipped and the frame is exactly the camera post.
// the time powers' block of the camera-post shader (uniforms set by TimeGrade; see fight/timefx.ts for the timing)
const TIME_GLSL = /* glsl */ `
  uniform float uTOn, uTG; uniform vec4 uTR, uTD, uTL, uTF; uniform sampler2D tHist, tSnap;
  vec2 twA(){ return vec2(uRes.x / uRes.y, 1.0); }
  vec2 twRot(vec2 d, float a){ float c = cos(a), s = sin(a); return vec2(c * d.x - s * d.y, s * d.x + c * d.y); }
  vec3 twSep(vec3 c){ float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); l = l * l * (3.0 - 2.0 * clamp(l, 0.0, 1.0)) * 0.6 + l * 0.4; return vec3(l * 1.12 + 0.015, l * 0.93 + 0.008, l * 0.68); }
  vec2 twWarp(vec2 uv){
    vec2 A = twA(); float z = 0.0;
    // freeze: one cold shock ring out from the frozen Hollow (a refraction, 0.35 s)
    if (uTF.z > 0.0) { vec2 d = (uv - uTF.xy) * A; float r = length(d); float g = exp(-pow((r - uTF.w) / 0.035, 2.0)); uv -= d / max(r, 1e-4) / A * g * 0.012 * uTF.z; }
    // rewind start: a ripple that runs inward, the wave of a moment going backwards
    if (uTR.z > 0.0) { vec2 d = (uv - 0.5) * A; float r = length(d); float g = exp(-pow((r - uTR.y) / 0.07, 2.0)); uv += d / max(r, 1e-4) / A * g * 0.03 * uTR.z; }
    // the snap at the rewind's end and the heartbeat: a small zoom punch about the centre
    z += 0.07 * uTR.w + 0.016 * uTD.x * uTD.y;
    // time loop: the live frame unwinds out of a vortex about the fallen body and eases to rest
    if (uTL.x >= 0.0) { float q = 1.0 - smoothstep(0.3, 1.0, uTL.x); vec2 d = (uv - uTL.yz) * A; float r = length(d);
      uv = uTL.yz + twRot(d, q * q * 0.55 * exp(-r * 2.5)) / A; z += 0.06 * q * q; }
    return 0.5 + (uv - 0.5) * (1.0 - z);
  }
  float twCA(){ return 0.007 * uTR.w + 0.0035 * uTR.x + 0.004 * uTD.x * uTD.y + (uTL.x >= 0.0 ? 0.012 * (1.0 - smoothstep(0.3, 1.0, uTL.x)) : 0.0); }
  vec3 twGrade(vec3 o, vec2 U){
    vec2 A = twA(); float r0 = length((U - 0.5) * A); float l0 = dot(o, vec3(0.2126, 0.7152, 0.0722));
    // freeze onset: inside the shock ring the frame drains cold for an instant; the ring's edge is a thin ice line
    if (uTF.z > 0.0) { vec2 d = (U - uTF.xy) * A; float r = length(d); float inside = 1.0 - smoothstep(uTF.w - 0.04, uTF.w + 0.04, r);
      o = mix(o, l0 * vec3(0.8, 0.95, 1.18), 0.55 * uTF.z * inside); o += vec3(0.6, 0.85, 1.0) * exp(-pow((r - uTF.w) / 0.01, 2.0)) * 0.14 * uTF.z; }
    // rewind
    float k = uTR.x, sk = max(k, 0.35 * uTD.x * (0.4 + uTD.y));
    if (sk > 0.0) {
      // radial time-smear toward the centre: 8 taps on the line to the centre, the edges streak inward, the middle stays sharp
      vec3 sm = o; float ws = 1.0; vec2 dir = (vec2(0.5) - U) * (0.04 + 0.26 * r0) * sk;
      for (int i = 1; i <= 8; i++) { float t = float(i) / 8.0, w = 1.0 - t * 0.6; sm += D(U + dir * t) * w; ws += w; }
      o = mix(o, sm / ws, smoothstep(0.05, 0.45, r0));
    }
    if (k > 0.0) {
      // ghost trails: the last frames linger (half-res history)
      if (uTG > 0.0) { vec3 h = texture2D(tHist, U).rgb; o = mix(o, max(o, h), 0.55 * uTG); }
      o = mix(o, twSep(o), 0.62 * k) * (1.0 + 0.12 * k);
      o *= 1.0 - 0.5 * k * smoothstep(0.3, 0.85, r0);
    }
    if (uTR.z > 0.0) o += vec3(1.0, 0.8, 0.5) * exp(-pow((r0 - uTR.y) / 0.015, 2.0)) * 0.12 * uTR.z;
    if (uTR.w > 0.0) o = mix(o, vec3(1.0, 0.95, 0.85), 0.35 * uTR.w * uTR.w);
    // dying: colour drains, the edges close in time with a quickening heartbeat, and only the Rewind button keeps its warmth
    float dk = uTD.x;
    if (dk > 0.0) {
      float l = dot(o, vec3(0.2126, 0.7152, 0.0722)); float bR = length((U - uTD.zw) * A); float nr = exp(-bR * bR / 0.035);
      o = mix(o, vec3(l * 0.9, l * 0.9, l * 0.97), 0.88 * dk * (1.0 - nr * 0.7));
      float v = smoothstep(0.42 - 0.2 * dk - 0.12 * uTD.y, 0.85 - 0.2 * dk, r0); o *= (1.0 - v * (0.6 + 0.38 * dk)) * (1.0 - 0.22 * dk * (1.0 - nr));
      o += vec3(0.32, 0.03, 0.0) * v * uTD.y * dk * 0.7;
      o += vec3(1.0, 0.7, 0.26) * nr * dk * (0.12 + 0.30 * uTD.y);
    }
    // time loop
    if (uTL.x >= 0.0) {
      float t = uTL.x; vec2 C = uTL.yz; float r = length((U - C) * A); float q = 1.0 - smoothstep(0.3, 1.0, t);
      if (uTG > 0.0) o = mix(o, texture2D(tHist, U).rgb, 0.5 * uTG);
      o = mix(o, twSep(o), 0.85 * q);
      // the fallen moment (a snapshot of the last frame) winds back into the fallen body and is gone by 0.5 s
      float e = smoothstep(0.0, 0.5, t), s = 1.0 - e * 0.97;
      vec2 su = C + twRot((U - C) * A / s, -(e * e * 3.0 + e * 1.5 * exp(-r * 3.0))) / A;
      float bd = min(min(su.x, 1.0 - su.x), min(su.y, 1.0 - su.y)); float inb = step(0.0, bd);
      vec3 S = texture2D(tSnap, su).rgb; S = mix(S, twSep(S), 0.35 + 0.65 * e) * (1.0 + 0.5 * e);
      float a = inb * (1.0 - smoothstep(0.34, 0.5, t));
      S = mix(S, vec3(dot(S, vec3(0.3, 0.5, 0.2))) * vec3(1.0, 0.85, 0.62), 0.25) * mix(1.0, 0.8, smoothstep(0.6, 1.0, dot(S, vec3(0.33))));   // the snapshot's blown sky is held down
      o = mix(o, S, a) + vec3(1.0, 0.85, 0.6) * inb * (1.0 - smoothstep(0.0, 0.004 / s, bd)) * (1.0 - smoothstep(0.3, 0.5, t)) * 0.7;
      o += vec3(1.0, 0.86, 0.62) * uTL.w * (0.12 + 0.45 * exp(-r * r / 0.012));
    }
    return o;
  }`;
export class TimeGrade {
  on = 0;                                    // gate: 0 = the time block is skipped entirely
  rw = new THREE.Vector4();                  // rewind: x amount 0..1, y reversed-ripple radius (0 off), z ripple strength, w end snap 0..1
  die = new THREE.Vector4();                 // dying: x amount 0..1, y heartbeat pulse 0..1, zw the Rewind button (uv)
  loop = new THREE.Vector4(-1, 0.5, 0.5, 0); // time loop: x progress 0..1 (<0 off), yz the fallen life's screen point (uv), w flash
  frz = new THREE.Vector4();                 // freeze onset: xy target (uv), z strength, w shock radius
  ghost = 0;                                 // ghost trails: 0..1 (the half-res history pass runs only while > 0)
  ghostDecay = 0.8;                          // history kept per frame
  snap = false;                              // set: copy this frame into the loop snapshot (once)
  bypass = false;                            // gate/bench: render as if no time power were active
  pre: ((scene: THREE.Scene, camera: THREE.Camera) => void) | null = null;   // called first thing in every Look.render
}
export let currentLook: Look | null = null;

export class Look {
  // ao 0.5: SSAO darkens sun light too; half strength matched Cycles on tent, ladle, flute, quern
  exposureEv = 0; flash = 0; post = 1; ao = 0.5; aoRadius = 0.6; hold = 0; private rt: THREE.WebGLRenderTarget; private disp: THREE.WebGLRenderTarget; private q1: THREE.Mesh; private q2: THREE.Mesh;
  // SSAO: half resolution, 12 samples; desktop 4K tier full resolution, 20 samples (same strength and radius)
  private aoDiv = ultra() ? 1 : 2; private aoN = ultra() ? 20 : 12;
  private aoRT: THREE.WebGLRenderTarget; private qa: THREE.Mesh; private sa = new THREE.Scene();
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); private s1 = new THREE.Scene(); private s2 = new THREE.Scene(); private frame = 0;
  /** ?real: the phone-camera half (realframe.ts); null without the flag */ real: RealCam | null = REAL ? new RealCam() : null;
  time = new TimeGrade(); private tHist: THREE.WebGLRenderTarget[] = []; private tSnap: THREE.WebGLRenderTarget | null = null; private tq: THREE.Mesh | null = null; private ts = new THREE.Scene(); private tBlank = new THREE.DataTexture(new Uint8Array(4), 1, 1);
  constructor(private renderer: THREE.WebGLRenderer, lut: THREE.Data3DTexture) {
    currentLook = this; (window as any).__look = this; this.tBlank.needsUpdate = true;
    const ps = new URLSearchParams(location.search).get('post'); if (ps !== null) this.post = Number(ps);
    const pa = new URLSearchParams(location.search).get('ao'); if (pa !== null) this.ao = Number(pa);
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType) });
    this.aoRT = new THREE.WebGLRenderTarget(4, 4, { type: THREE.UnsignedByteType, depthBuffer: false });
    this.disp = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
    const vs = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
    // ambient occlusion (screen space, half resolution): Cycles' path tracing darkens what the sky cannot reach (finger
    // holes, a ladle's bowl, the ground under a tent, grass roots); without it every crevice reads flat and lit
    this.qa = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { tDepth: { value: this.rt.depthTexture }, uProj: { value: new THREE.Matrix4() }, uProjInv: { value: new THREE.Matrix4() }, uTexel: { value: new THREE.Vector2() }, uRadius: { value: 0.6 }, ...(this.real?.uAO ?? {}) },
      depthTest: false, depthWrite: false, vertexShader: vs,
      fragmentShader: /* glsl */ `uniform sampler2D tDepth; uniform mat4 uProj, uProjInv; uniform vec2 uTexel; uniform float uRadius; varying vec2 vUv;
        vec3 vpos(vec2 uv){ float d = texture2D(tDepth, uv).x; vec4 v = uProjInv * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return v.xyz / v.w; }
        float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }${part('c') ? REAL_CONTACT_PARS : ''}
        void main(){
          float d0 = texture2D(tDepth, vUv).x; if (d0 >= 0.99999) { gl_FragColor = vec4(1.0); return; }
          vec3 P = vpos(vUv);
          vec3 px = vpos(vUv + vec2(uTexel.x, 0.0)) - P, nx = P - vpos(vUv - vec2(uTexel.x, 0.0));
          vec3 py = vpos(vUv + vec2(0.0, uTexel.y)) - P, ny = P - vpos(vUv - vec2(0.0, uTexel.y));
          vec3 dx = abs(px.z) < abs(nx.z) ? px : nx, dy = abs(py.z) < abs(ny.z) ? py : ny;
          vec3 N = normalize(cross(dx, dy)); if (dot(N, -P) < 0.0) N = -N;
          float rs = uRadius * uProj[1][1] / max(-P.z, 1e-3) * 0.5;   // radius in uv
          if (rs < uTexel.y * 1.5) { gl_FragColor = vec4(1.0); return; }
          rs = min(rs, 0.25);
          float a0 = hash(gl_FragCoord.xy) * 6.2831853, occ = 0.0;
          for (int i = 0; i < ${this.aoN}; i++) {
            float t = (float(i) + 0.5) / ${this.aoN}.0; float a = a0 + float(i) * 2.399963;
            vec2 o = vec2(cos(a), sin(a)) * rs * t * t * vec2(uProj[0][0] / uProj[1][1], 1.0);
            vec3 v = vpos(vUv + o) - P; float L = length(v);
            float f = clamp(1.0 - L * L / (uRadius * uRadius), 0.0, 1.0);
            occ += max(dot(N, v) / max(L, 1e-4) - 0.12, 0.0) * f;
          }
          gl_FragColor = vec4(vec3(clamp(1.0 - occ / ${this.aoN}.0 * 1.6, 0.0, 1.0)), 1.0);${part('c') ? REAL_CONTACT : ''} }` }));
    this.sa.add(this.qa);
    this.q1 = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { tScene: { value: this.rt.texture }, tLut: { value: lut }, uExp: { value: 1 }, tAO: { value: this.aoRT.texture }, uAOk: { value: 0 }, uAOTexel: { value: new THREE.Vector2() }, uHold: { value: 0 }, ...(this.real?.uTone ?? {}) }, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: vs,
      fragmentShader: /* glsl */ `precision highp sampler3D; uniform sampler2D tScene; uniform sampler3D tLut; uniform float uExp; uniform sampler2D tAO; uniform float uAOk; uniform vec2 uAOTexel; uniform float uHold; varying vec2 vUv;${REAL ? REAL_TONE_PARS : ''}
        vec3 enc(vec3 c){ return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
        void main(){ vec3 c = texture2D(tScene, vUv).rgb;
          ${REAL ? REAL_TONE : ''}if (uAOk > 0.0) { float a = 0.0; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) a += texture2D(tAO, vUv + vec2(x, y) * uAOTexel * 1.5).r; c *= mix(1.0, a / 9.0, uAOk); }
          // Hold (time stopped): a held breath, not a filter. ~20% desaturation, a slight cool shift (blue up, red down,
          // green kept: no mint) at constant luma, and a gentle extra edge falloff; foliage, skin and fire keep their hue
          if (uHold > 0.0) { float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(c, vec3(l), 0.2 * uHold);
            c *= mix(vec3(1.0), vec3(0.95, 1.0, 1.1) / 0.9965, uHold);
            vec2 v = (vUv - 0.5) * 1.4142; c *= 1.0 - 0.14 * uHold * smoothstep(0.45, 1.0, dot(v, v)); }
          c = max(c * uExp, vec3(${(2 ** LOG_MIN).toExponential()}));
          vec3 t = clamp((log2(c) - ${LOG_MIN.toFixed(1)}) / ${(LOG_MAX - LOG_MIN).toFixed(1)}, 0.0, 1.0) * ${((LUT_N - 1) / LUT_N).toFixed(6)} + ${(0.5 / LUT_N).toFixed(6)};
          gl_FragColor = vec4(enc(clamp(texture(tLut, t.bgr).rgb, 0.0, 1.0)), 1.0); }` }));
    this.q2 = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { tDisp: { value: this.disp.texture }, uTexel: { value: new THREE.Vector2() }, uRes: { value: new THREE.Vector2() }, uMaxLod: { value: 0 }, uK: { value: 1 }, uTone: { value: 1.7 }, uSeed: { value: 0 }, uM: { value: Number(new URLSearchParams(location.search).get('postm') ?? -1) },
        uTOn: { value: 0 }, uTR: { value: this.time.rw }, uTD: { value: this.time.die }, uTL: { value: this.time.loop }, uTF: { value: this.time.frz }, uTG: { value: 0 }, tHist: { value: this.tBlank }, tSnap: { value: this.tBlank } },
      depthTest: false, depthWrite: false, toneMapped: false, vertexShader: vs,
      fragmentShader: /* glsl */ `uniform sampler2D tDisp; uniform vec2 uTexel, uRes; uniform float uMaxLod, uK, uTone, uSeed, uM; varying vec2 vUv;
        vec3 D(vec2 uv){ return textureLod(tDisp, uv, 0.0).rgb; }
        ${TIME_GLSL}
        float hash(vec2 p){ p = fract(p * vec2(443.897, 441.423) + uSeed); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
        float gauss(vec2 p){ float u = max(hash(p), 1e-6), v = hash(p + 17.3); return sqrt(-2.0 * log(u)) * cos(6.2831853 * v); }
        void main(){
          vec2 c = vec2(0.5); float k = uK; vec2 U = vUv; float ca = 0.0012 * k;
          if (uTOn > 0.0) { U = twWarp(vUv); ca += twCA(); }
          // lateral CA: red magnified, blue shrunk about the centre
          vec3 o = vec3(D(c + (U - c) / (1.0 + ca)).r, D(U).g, D(c + (U - c) / (1.0 - ca)).b);
          vec3 bl = vec3(0.0); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) bl += D(U + vec2(x, y) * uTexel); bl /= 9.0;
          o = o * (1.0 - 0.35 * k) + bl * 0.35 * k;
          vec2 r = (vUv - c) * uRes / (0.5 * length(uRes)); o *= 1.0 - 0.25 * k * dot(r, r);
          float g = 1.0 + (uTone - 1.0) * k;
          if (g > 1.0) {
            // frame mean luma after the vignette: top mip of the display image x mean vignette (1 - 0.25k/3)
            vec3 mm = vec3(0.0); for (int j = 0; j < 8; j++) for (int i = 0; i < 8; i++) mm += textureLod(tDisp, (vec2(i, j) + 0.5) / 8.0, max(uMaxLod - 4.0, 0.0)).rgb;
            float m = dot(mm / 64.0, vec3(0.2126, 0.7152, 0.0722)) * (1.0 - 0.25 * k / 3.0); if (uM >= 0.0) m = uM;
            vec3 A = mix(vec3(m), vec3(1.0 - m), step(vec3(m), o));
            vec3 z = clamp((o - m) / max(A, vec3(1e-3)) * g, -15.0, 15.0); vec3 e2 = exp(2.0 * z);
            o = m + A * (e2 - 1.0) / (e2 + 1.0);
          }
          if (uTOn > 0.0) o = twGrade(o, U);
          float sig = (0.012 * sqrt(clamp((o.r + o.g + o.b) / 3.0, 0.0, 1.0)) + 0.004) * k;
          vec2 px = floor(vUv * uRes);
          o += gauss(px) * sig + vec3(gauss(px + 3.1), gauss(px + 5.7), gauss(px + 9.3)) * sig * 0.35;
          gl_FragColor = vec4(clamp(o, 0.0, 1.0), 1.0); }` }));
    this.s1.add(this.q1); this.s2.add(this.q2);
    if (REAL) { const m = this.q2.material as THREE.ShaderMaterial; m.uniforms.uTone.value = 1;   // the fitted LUT holds the curve: no second S-curve on top of AgX (and no 64-tap frame mean)
      m.fragmentShader = m.fragmentShader.replace('0.0012 * k', '0.0004 * k').replace(/0\.35 \* k(?=\) \+ bl|;)/g, '0.15 * k').replace('1.0 - 0.25 * k * dot(r, r)', '1.0 - 0.08 * k * dot(r, r)')
        .replace('(0.012 * sqrt(', '(0.0045 * sqrt(').replace('+ 0.004) * k', '+ 0.0012) * k'); }
  }
  render(scene: THREE.Scene, camera: THREE.Camera) {
    const r = this.renderer, s = r.getDrawingBufferSize(new THREE.Vector2());
    if (this.rt.width !== s.x || this.rt.height !== s.y) { this.rt.setSize(s.x, s.y); this.disp.setSize(s.x, s.y); this.aoRT.setSize(Math.ceil(s.x / this.aoDiv), Math.ceil(s.y / this.aoDiv)); }
    const T = this.time; T.pre?.(scene, camera); const tOn = T.on > 0 && !T.bypass;
    if (T.snap) { T.snap = false; this.timeSnap(s); }   // the time loop's snapshot: the last frame, before this one replaces it
    r.setRenderTarget(this.rt); r.render(scene, camera);
    const u1 = (this.q1.material as THREE.ShaderMaterial).uniforms; u1.uAOk.value = this.ao; u1.uHold.value = this.hold;
    this.real?.sun(scene, camera);
    if (this.ao > 0 && (camera as THREE.PerspectiveCamera).isPerspectiveCamera) {
      const ua = (this.qa.material as THREE.ShaderMaterial).uniforms; const pc = camera as THREE.PerspectiveCamera;
      ua.uProj.value.copy(pc.projectionMatrix); ua.uProjInv.value.copy(pc.projectionMatrixInverse); ua.uTexel.value.set(this.aoDiv / s.x, this.aoDiv / s.y); ua.uRadius.value = this.aoRadius;
      u1.uAOTexel.value.set(this.aoDiv / s.x, this.aoDiv / s.y);
      r.setRenderTarget(this.aoRT); r.render(this.sa, this.cam);
    } else u1.uAOk.value = 0;
    this.real?.before(r, this.rt.texture, s, scene, camera, Math.pow(2, this.exposureEv + this.flash), this.cam);
    (this.q1.material as THREE.ShaderMaterial).uniforms.uExp.value = Math.pow(2, this.exposureEv + this.flash);   // flash: a lightning return stroke lights the whole scene, sky included (EV)
    if (this.post <= 0 && !tOn) { r.setRenderTarget(null); r.render(this.s1, this.cam); return; }
    r.setRenderTarget(this.disp); r.render(this.s1, this.cam);
    const u = (this.q2.material as THREE.ShaderMaterial).uniforms;
    u.uTOn.value = tOn ? 1 : 0; u.uTG.value = 0;
    if (tOn) this.timePass(s, u);
    r.setRenderTarget(null);
    u.uTexel.value.set(1 / s.x, 1 / s.y); u.uRes.value.set(s.x, s.y); u.uMaxLod.value = Math.floor(Math.log2(Math.max(s.x, s.y)));
    u.uK.value = Math.max(0, this.post); u.uSeed.value = (this.frame++ % 64) * 0.137;
    r.render(this.s2, this.cam);
  }
  /** the time powers' half-res pass: the ghost-trail history (feedback), or a one-off snapshot for the time loop */
  private timePass(s: THREE.Vector2, u: Record<string, THREE.IUniform>) {
    const r = this.renderer, T = this.time, w = Math.max(1, Math.ceil(s.x / 2)), h = Math.max(1, Math.ceil(s.y / 2)), mk = () => this.timeRT(w, h);
    const tq = this.timeQuad();
    const qu = (tq.material as THREE.ShaderMaterial).uniforms;
    if (T.ghost > 0) {
      if (!this.tHist.length || this.tHist[0].width !== w || this.tHist[0].height !== h) { for (const t of this.tHist) t.dispose(); this.tHist = [mk(), mk()]; T.ghostDecay = 0; }
      qu.tA.value = this.disp.texture; qu.tB.value = this.tHist[0].texture; qu.uK.value = T.ghostDecay; r.setRenderTarget(this.tHist[1]); r.render(this.ts, this.cam);
      this.tHist.reverse(); u.tHist.value = this.tHist[0].texture; u.uTG.value = T.ghost; }
    u.tSnap.value = this.tSnap ? this.tSnap.texture : this.tBlank;
  }
  private timeRT(w: number, h: number) { return new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); }
  private timeQuad() {
    if (!this.tq) { this.tq = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: { tA: { value: null }, tB: { value: null }, uK: { value: 0 } }, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: 'uniform sampler2D tA, tB; uniform float uK; varying vec2 vUv; void main(){ vec3 a = textureLod(tA, vUv, 0.0).rgb; vec3 b = texture2D(tB, vUv).rgb; gl_FragColor = vec4(mix(a, b, uK), 1.0); }' })); this.ts.add(this.tq); }
    return this.tq;
  }
  private timeSnap(s: THREE.Vector2) {
    const r = this.renderer, w = Math.max(1, Math.ceil(s.x / 2)), h = Math.max(1, Math.ceil(s.y / 2)), tq = this.timeQuad(), qu = (tq.material as THREE.ShaderMaterial).uniforms;
    if (!this.tSnap || this.tSnap.width !== w || this.tSnap.height !== h) { this.tSnap?.dispose(); this.tSnap = this.timeRT(w, h); }
    qu.tA.value = this.disp.texture; qu.tB.value = this.disp.texture; qu.uK.value = 0; r.setRenderTarget(this.tSnap); r.render(this.ts, this.cam);
  }
  /** let go of the time powers' buffers (after the fight) */
  releaseTime() { for (const t of this.tHist) t.dispose(); this.tHist = []; this.tSnap?.dispose(); this.tSnap = null; }
}

export function makeRenderer(canvas?: HTMLCanvasElement) {
  installRealChunks();   // ?real only; before any material compiles
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: new URLSearchParams(location.search).has('shot') });
  r.setPixelRatio(ultra() ? ultraDpr() : Math.min(devicePixelRatio, 2));   // desktop 4K tier: native up to a 3840x2160 frame
  if (ultra()) THREE.Texture.DEFAULT_ANISOTROPY = r.capabilities.getMaxAnisotropy();
  r.outputColorSpace = THREE.SRGBColorSpace;
  r.toneMapping = THREE.NoToneMapping; // the view transform is applied by Look (Blender's own, baked)
  r.shadowMap.enabled = true;
  r.shadowMap.type = THREE.PCFSoftShadowMap;
  return r;
}

export interface SkyTime {
  source: string; sun_azimuth_deg: number; sun_elevation_deg: number; sun_irradiance_rgb: number[]; sky_irradiance_rgb: number[];
  backdrop_exposure?: number; horizon_fog?: number[];
}
export interface Sky { time: string; data: SkyTime; env: THREE.Texture; backdrop: THREE.Texture; sun: THREE.DirectionalLight; sunDir: THREE.Vector3; ev: number; horizon: THREE.Color }

let skyJson: Promise<{ times: Record<string, SkyTime> }> | null = null;

// ground: linear albedo of the ground the subject stands on. The lower half of the sky HDR is the photographer's
// ground (bluish, ~0.6 W/m2 here); in the pipeline's Cycles shot the subject only ever sees its own lit ground plane
// below, so the light probe's lower hemisphere is replaced by that ground: radiance = albedo * (E_sun sin el + E_sky) / pi.
export async function loadSky(renderer: THREE.WebGLRenderer, base: string, time = 'late_afternoon', ground?: THREE.Color): Promise<Sky> {
  skyJson ??= fetch(base + 'sky/sky.json').then((r) => r.json());
  const data = (await skyJson).times[time];
  const hdr = await new HDRLoader().setDataType(THREE.HalfFloatType).loadAsync(base + `sky/env_${time}.hdr`);
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  const rgb0 = data.sun_irradiance_rgb, sinEl = Math.sin(Math.max(0, THREE.MathUtils.degToRad(data.sun_elevation_deg)));
  let probe: THREE.DataTexture = hdr;
  if (ground) {
    const im0 = hdr.image as { data: Uint16Array; width: number; height: number }; const d = im0.data.slice();
    const L = [0, 1, 2].map((c) => [ground.r, ground.g, ground.b][c] * (rgb0[c] * sinEl + data.sky_irradiance_rgb[c]) / Math.PI);
    const h = [0, 1, 2].map((c) => THREE.DataUtils.toHalfFloat(L[c]));
    for (let y = Math.ceil(im0.height / 2); y < im0.height; y++) for (let x = 0; x < im0.width; x++) { const i = (y * im0.width + x) * 4; d[i] = h[0]; d[i + 1] = h[1]; d[i + 2] = h[2]; }
    probe = new THREE.DataTexture(d, im0.width, im0.height, THREE.RGBAFormat, THREE.HalfFloatType); probe.mapping = THREE.EquirectangularReflectionMapping;
    probe.colorSpace = hdr.colorSpace; probe.minFilter = probe.magFilter = THREE.LinearFilter; probe.flipY = hdr.flipY; probe.needsUpdate = true;
  }
  const pm = new THREE.PMREMGenerator(renderer); const env = pm.fromEquirectangular(probe).texture; pm.dispose();
  // the camera sees the same world HDR the pipeline's camera sees (Blender world at strength 1), not a graded photo
  const backdrop = hdr;
  // mean sky radiance just above the horizon (0-6 deg), all round: the colour distant land fades into
  const im = hdr.image as { data: Uint16Array; width: number; height: number }; const hz = [0, 0, 0]; let hn = 0;
  for (let y = Math.floor(im.height * (0.5 - 6 / 180)); y < Math.floor(im.height / 2); y++) for (let x = 0; x < im.width; x++) {
    const i = (y * im.width + x) * 4; for (let c = 0; c < 3; c++) hz[c] += THREE.DataUtils.fromHalfFloat(im.data[i + c]); hn++; }
  const horizon = new THREE.Color(hz[0] / hn, hz[1] / hn, hz[2] / hn);
  const rgb = data.sun_irradiance_rgb, E = (rgb[0] + rgb[1] + rgb[2]) / 3, mx = Math.max(...rgb, 1e-6);
  const az = THREE.MathUtils.degToRad(data.sun_azimuth_deg), el = THREE.MathUtils.degToRad(Math.max(4, data.sun_elevation_deg));
  const sunDir = new THREE.Vector3(-Math.cos(az) * Math.cos(el), Math.sin(el), -Math.sin(az) * Math.cos(el)); // = Blender's own sun formula with yaw 0, mapped to y-up
  const sun = new THREE.DirectionalLight(new THREE.Color(rgb[0] / mx, rgb[1] / mx, rgb[2] / mx), E);
  sun.castShadow = E > 0; sun.shadow.mapSize.setScalar(ultra() ? 4096 : 2048); sun.shadow.bias = -0.0002; sun.shadow.normalBias = 0.02;
  const skyE = data.sky_irradiance_rgb.reduce((a, b) => a + b, 0) / 3;
  const ev = Math.log2(Math.PI / Math.max(E * Math.sin(Math.max(0, THREE.MathUtils.degToRad(data.sun_elevation_deg))) + skyE, 1e-4));
  return { time, data, env, backdrop, sun, sunDir, ev, horizon };
}

export function applySky(scene: THREE.Scene, s: Sky) {
  scene.environment = s.env; scene.background = s.backdrop;
  scene.backgroundIntensity = 1;
  scene.add(s.sun, s.sun.target);
}

// Fit the sun's shadow camera around the part of the world in view so the shadow is sharp there.
export function aimSun(s: Sky, centre: THREE.Vector3, radius: number) {
  const L = s.sun; L.position.copy(centre).addScaledVector(s.sunDir, radius * 4); L.target.position.copy(centre); L.target.updateMatrixWorld();
  L.shadow.normalBias = 0.02 * Math.min(1, radius / 6); L.shadow.bias = -0.0002 * Math.min(1, radius / 6); // a 2 cm push hid every shadow inside a 10 cm ladle bowl
  const c = L.shadow.camera; c.left = c.bottom = -radius * 1.5; c.right = c.top = radius * 1.5; c.near = radius * 0.1; c.far = radius * 10; c.updateProjectionMatrix();
}

// Camera metering, as prop_shot.py METER: exposure moves so the frame's mean output luma sits at the target (0.44 for
// field shots, 0 = off for studio). Renders a 32x32 linear copy every few frames, tone maps it on the CPU with the same
// curve, and eases toward the target (an eye adapts in about a second). Limits +-2 EV like the pipeline.
export class Meter {
  // cap: per-pixel luma ceiling for the average (field views 0.7: a white sky no longer pushes the ground to black)
  target = 0.44; offset = 0; cap = 1; /** most stops the meter may lift (a night or dusk camera is held, not auto-exposed up) */ up = 2; private rt = new THREE.WebGLRenderTarget(32, 32, { type: THREE.HalfFloatType }); private buf = new Uint16Array(32 * 32 * 4); private n = 0;
  update(renderer: THREE.WebGLRenderer, look: Look, scene: THREE.Scene, camera: THREE.Camera, baseEv: number, dt: number, instant = false) {
    if (this.target > 0 && (instant || this.n++ % 6 === 0)) {
      const prev = renderer.getRenderTarget(); renderer.setRenderTarget(this.rt); renderer.render(scene, camera);
      renderer.readRenderTargetPixels(this.rt, 0, 0, 32, 32, this.buf); renderer.setRenderTarget(prev);
      const k = Math.pow(2, baseEv + this.offset); let s = 0;
      for (let i = 0; i < 1024; i++) {
        const c = viewTransform([THREE.DataUtils.fromHalfFloat(this.buf[i * 4]) * k, THREE.DataUtils.fromHalfFloat(this.buf[i * 4 + 1]) * k, THREE.DataUtils.fromHalfFloat(this.buf[i * 4 + 2]) * k]);
        s += Math.min(this.cap, 0.2126 * toSrgb(c[0]) + 0.7152 * toSrgb(c[1]) + 0.0722 * toSrgb(c[2]));
      }
      const step = 1.6 * Math.log2(this.target / Math.max(s / 1024, 1e-3));
      this.offset = Math.max(-2, Math.min(this.up, this.offset + Math.max(-2, Math.min(2, step)) * (instant ? 1 : Math.min(1, dt * 6))));
    }
    look.exposureEv = baseEv + this.offset;
  }
}

/** field lens on any screen: 35 mm (54.4 deg vertical) in landscape; in portrait the view widens so it keeps at least
 *  ~46 deg across (a phone held upright no longer looks through a keyhole), capped at 85 deg vertical */
export function fitFieldCamera(camera: THREE.PerspectiveCamera) {
  const a = innerWidth / innerHeight, d = THREE.MathUtils.radToDeg;
  camera.aspect = a; camera.fov = Math.min(85, Math.max(54.4, 2 * d(Math.atan(Math.tan(THREE.MathUtils.degToRad(25)) / a)))); camera.updateProjectionMatrix();
}
