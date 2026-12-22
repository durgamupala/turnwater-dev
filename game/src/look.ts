import * as THREE from 'three';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import { ultra, ultraDpr } from './tier';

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
export class Look {
  // ao 0.5: SSAO darkens sun light too; half strength matched Cycles on tent, ladle, flute, quern
  exposureEv = 0; flash = 0; post = 1; ao = 0.5; aoRadius = 0.6; hold = 0; private rt: THREE.WebGLRenderTarget; private disp: THREE.WebGLRenderTarget; private q1: THREE.Mesh; private q2: THREE.Mesh;
  // SSAO: half resolution, 12 samples; desktop 4K tier full resolution, 20 samples (same strength and radius)
  private aoDiv = ultra() ? 1 : 2; private aoN = ultra() ? 20 : 12;
  private aoRT: THREE.WebGLRenderTarget; private qa: THREE.Mesh; private sa = new THREE.Scene();
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); private s1 = new THREE.Scene(); private s2 = new THREE.Scene(); private frame = 0;
  constructor(private renderer: THREE.WebGLRenderer, lut: THREE.Data3DTexture) {
    const ps = new URLSearchParams(location.search).get('post'); if (ps !== null) this.post = Number(ps);
    const pa = new URLSearchParams(location.search).get('ao'); if (pa !== null) this.ao = Number(pa);
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType) });
    this.aoRT = new THREE.WebGLRenderTarget(4, 4, { type: THREE.UnsignedByteType, depthBuffer: false });
    this.disp = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
    const vs = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
    // ambient occlusion (screen space, half resolution): Cycles' path tracing darkens what the sky cannot reach (finger
    // holes, a ladle's bowl, the ground under a tent, grass roots); without it every crevice reads flat and lit
    this.qa = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { tDepth: { value: this.rt.depthTexture }, uProj: { value: new THREE.Matrix4() }, uProjInv: { value: new THREE.Matrix4() }, uTexel: { value: new THREE.Vector2() }, uRadius: { value: 0.6 } },
      depthTest: false, depthWrite: false, vertexShader: vs,
      fragmentShader: /* glsl */ `uniform sampler2D tDepth; uniform mat4 uProj, uProjInv; uniform vec2 uTexel; uniform float uRadius; varying vec2 vUv;
        vec3 vpos(vec2 uv){ float d = texture2D(tDepth, uv).x; vec4 v = uProjInv * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return v.xyz / v.w; }
        float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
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
          gl_FragColor = vec4(vec3(clamp(1.0 - occ / ${this.aoN}.0 * 1.6, 0.0, 1.0)), 1.0); }` }));
    this.sa.add(this.qa);
    this.q1 = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { tScene: { value: this.rt.texture }, tLut: { value: lut }, uExp: { value: 1 }, tAO: { value: this.aoRT.texture }, uAOk: { value: 0 }, uAOTexel: { value: new THREE.Vector2() }, uHold: { value: 0 } }, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: vs,
      fragmentShader: /* glsl */ `precision highp sampler3D; uniform sampler2D tScene; uniform sampler3D tLut; uniform float uExp; uniform sampler2D tAO; uniform float uAOk; uniform vec2 uAOTexel; uniform float uHold; varying vec2 vUv;
        vec3 enc(vec3 c){ return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
        void main(){ vec3 c = texture2D(tScene, vUv).rgb;
          if (uAOk > 0.0) { float a = 0.0; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) a += texture2D(tAO, vUv + vec2(x, y) * uAOTexel * 1.5).r; c *= mix(1.0, a / 9.0, uAOk); }
          // Hold (time stopped): a held breath, not a filter. ~20% desaturation, a slight cool shift (blue up, red down,
          // green kept: no mint) at constant luma, and a gentle extra edge falloff; foliage, skin and fire keep their hue
          if (uHold > 0.0) { float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(c, vec3(l), 0.2 * uHold);
            c *= mix(vec3(1.0), vec3(0.95, 1.0, 1.1) / 0.9965, uHold);
            vec2 v = (vUv - 0.5) * 1.4142; c *= 1.0 - 0.14 * uHold * smoothstep(0.45, 1.0, dot(v, v)); }
          c = max(c * uExp, vec3(${(2 ** LOG_MIN).toExponential()}));
          vec3 t = clamp((log2(c) - ${LOG_MIN.toFixed(1)}) / ${(LOG_MAX - LOG_MIN).toFixed(1)}, 0.0, 1.0) * ${((LUT_N - 1) / LUT_N).toFixed(6)} + ${(0.5 / LUT_N).toFixed(6)};
          gl_FragColor = vec4(enc(clamp(texture(tLut, t.bgr).rgb, 0.0, 1.0)), 1.0); }` }));
    this.q2 = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { tDisp: { value: this.disp.texture }, uTexel: { value: new THREE.Vector2() }, uRes: { value: new THREE.Vector2() }, uMaxLod: { value: 0 }, uK: { value: 1 }, uTone: { value: 1.7 }, uSeed: { value: 0 }, uM: { value: Number(new URLSearchParams(location.search).get('postm') ?? -1) } },
      depthTest: false, depthWrite: false, toneMapped: false, vertexShader: vs,
      fragmentShader: /* glsl */ `uniform sampler2D tDisp; uniform vec2 uTexel, uRes; uniform float uMaxLod, uK, uTone, uSeed, uM; varying vec2 vUv;
        vec3 D(vec2 uv){ return textureLod(tDisp, uv, 0.0).rgb; }
        float hash(vec2 p){ p = fract(p * vec2(443.897, 441.423) + uSeed); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
        float gauss(vec2 p){ float u = max(hash(p), 1e-6), v = hash(p + 17.3); return sqrt(-2.0 * log(u)) * cos(6.2831853 * v); }
        void main(){
          vec2 c = vec2(0.5); float k = uK;
          // lateral CA: red magnified, blue shrunk about the centre
          vec3 o = vec3(D(c + (vUv - c) / (1.0 + 0.0012 * k)).r, D(vUv).g, D(c + (vUv - c) / (1.0 - 0.0012 * k)).b);
          vec3 bl = vec3(0.0); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) bl += D(vUv + vec2(x, y) * uTexel); bl /= 9.0;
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
          float sig = (0.012 * sqrt(clamp((o.r + o.g + o.b) / 3.0, 0.0, 1.0)) + 0.004) * k;
          vec2 px = floor(vUv * uRes);
          o += gauss(px) * sig + vec3(gauss(px + 3.1), gauss(px + 5.7), gauss(px + 9.3)) * sig * 0.35;
          gl_FragColor = vec4(clamp(o, 0.0, 1.0), 1.0); }` }));
    this.s1.add(this.q1); this.s2.add(this.q2);
  }
  render(scene: THREE.Scene, camera: THREE.Camera) {
    const r = this.renderer, s = r.getDrawingBufferSize(new THREE.Vector2());
    if (this.rt.width !== s.x || this.rt.height !== s.y) { this.rt.setSize(s.x, s.y); this.disp.setSize(s.x, s.y); this.aoRT.setSize(Math.ceil(s.x / this.aoDiv), Math.ceil(s.y / this.aoDiv)); }
    r.setRenderTarget(this.rt); r.render(scene, camera);
    const u1 = (this.q1.material as THREE.ShaderMaterial).uniforms; u1.uAOk.value = this.ao; u1.uHold.value = this.hold;
    if (this.ao > 0 && (camera as THREE.PerspectiveCamera).isPerspectiveCamera) {
      const ua = (this.qa.material as THREE.ShaderMaterial).uniforms; const pc = camera as THREE.PerspectiveCamera;
      ua.uProj.value.copy(pc.projectionMatrix); ua.uProjInv.value.copy(pc.projectionMatrixInverse); ua.uTexel.value.set(this.aoDiv / s.x, this.aoDiv / s.y); ua.uRadius.value = this.aoRadius;
      u1.uAOTexel.value.set(this.aoDiv / s.x, this.aoDiv / s.y);
      r.setRenderTarget(this.aoRT); r.render(this.sa, this.cam);
    } else u1.uAOk.value = 0;
    (this.q1.material as THREE.ShaderMaterial).uniforms.uExp.value = Math.pow(2, this.exposureEv + this.flash);   // flash: a lightning return stroke lights the whole scene, sky included (EV)
    if (this.post <= 0) { r.setRenderTarget(null); r.render(this.s1, this.cam); return; }
    r.setRenderTarget(this.disp); r.render(this.s1, this.cam); r.setRenderTarget(null);
    const u = (this.q2.material as THREE.ShaderMaterial).uniforms;
    u.uTexel.value.set(1 / s.x, 1 / s.y); u.uRes.value.set(s.x, s.y); u.uMaxLod.value = Math.floor(Math.log2(Math.max(s.x, s.y)));
    u.uK.value = this.post; u.uSeed.value = (this.frame++ % 64) * 0.137;
    r.render(this.s2, this.cam);
  }
}

export function makeRenderer(canvas?: HTMLCanvasElement) {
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
