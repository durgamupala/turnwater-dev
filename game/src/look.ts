import * as THREE from 'three';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';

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
  const rgba = new Float32Array(LUT_N ** 3 * 4); for (let i = 0; i < LUT_N ** 3; i++) { rgba[i * 4] = lutData[i * 3]; rgba[i * 4 + 1] = lutData[i * 3 + 1]; rgba[i * 4 + 2] = lutData[i * 3 + 2]; rgba[i * 4 + 3] = 1; }
  const t = new THREE.Data3DTexture(rgba, LUT_N, LUT_N, LUT_N); t.type = THREE.FloatType; t.format = THREE.RGBAFormat;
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
export class Look {
  exposureEv = 0; private rt: THREE.WebGLRenderTarget; private quad: THREE.Mesh; private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); private qs = new THREE.Scene();
  constructor(private renderer: THREE.WebGLRenderer, lut: THREE.Data3DTexture) {
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { tScene: { value: this.rt.texture }, tLut: { value: lut }, uExp: { value: 1 } }, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: /* glsl */ `precision highp sampler3D; uniform sampler2D tScene; uniform sampler3D tLut; uniform float uExp; varying vec2 vUv;
        vec3 enc(vec3 c){ return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
        void main(){ vec3 c = max(texture2D(tScene, vUv).rgb * uExp, vec3(${(2 ** LOG_MIN).toExponential()}));
          vec3 t = clamp((log2(c) - ${LOG_MIN.toFixed(1)}) / ${(LOG_MAX - LOG_MIN).toFixed(1)}, 0.0, 1.0) * ${((LUT_N - 1) / LUT_N).toFixed(6)} + ${(0.5 / LUT_N).toFixed(6)};
          gl_FragColor = vec4(enc(clamp(texture(tLut, t.bgr).rgb, 0.0, 1.0)), 1.0); }` }));
    this.qs.add(this.quad);
  }
  render(scene: THREE.Scene, camera: THREE.Camera) {
    const r = this.renderer, s = r.getDrawingBufferSize(new THREE.Vector2());
    if (this.rt.width !== s.x || this.rt.height !== s.y) this.rt.setSize(s.x, s.y);
    r.setRenderTarget(this.rt); r.render(scene, camera); r.setRenderTarget(null);
    (this.quad.material as THREE.ShaderMaterial).uniforms.uExp.value = Math.pow(2, this.exposureEv);
    r.render(this.qs, this.cam);
  }
}

export function makeRenderer(canvas?: HTMLCanvasElement) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: new URLSearchParams(location.search).has('shot') });
  r.setPixelRatio(Math.min(devicePixelRatio, 2));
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

export async function loadSky(renderer: THREE.WebGLRenderer, base: string, time = 'late_afternoon'): Promise<Sky> {
  skyJson ??= fetch(base + 'sky/sky.json').then((r) => r.json());
  const data = (await skyJson).times[time];
  const hdr = await new HDRLoader().setDataType(THREE.HalfFloatType).loadAsync(base + `sky/env_${time}.hdr`);
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  const pm = new THREE.PMREMGenerator(renderer); const env = pm.fromEquirectangular(hdr).texture; pm.dispose();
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
  sun.castShadow = E > 0; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0002; sun.shadow.normalBias = 0.02;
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
  const c = L.shadow.camera; c.left = c.bottom = -radius * 1.5; c.right = c.top = radius * 1.5; c.near = radius * 0.1; c.far = radius * 10; c.updateProjectionMatrix();
}

// Camera metering, as prop_shot.py METER: exposure moves so the frame's mean output luma sits at the target (0.44 for
// field shots, 0 = off for studio). Renders a 32x32 linear copy every few frames, tone maps it on the CPU with the same
// curve, and eases toward the target (an eye adapts in about a second). Limits +-2 EV like the pipeline.
export class Meter {
  target = 0.44; offset = 0; private rt = new THREE.WebGLRenderTarget(32, 32, { type: THREE.HalfFloatType }); private buf = new Uint16Array(32 * 32 * 4); private n = 0;
  update(renderer: THREE.WebGLRenderer, look: Look, scene: THREE.Scene, camera: THREE.Camera, baseEv: number, dt: number, instant = false) {
    if (this.target > 0 && (instant || this.n++ % 6 === 0)) {
      const prev = renderer.getRenderTarget(); renderer.setRenderTarget(this.rt); renderer.render(scene, camera);
      renderer.readRenderTargetPixels(this.rt, 0, 0, 32, 32, this.buf); renderer.setRenderTarget(prev);
      const k = Math.pow(2, baseEv + this.offset); let s = 0;
      for (let i = 0; i < 1024; i++) {
        const c = viewTransform([THREE.DataUtils.fromHalfFloat(this.buf[i * 4]) * k, THREE.DataUtils.fromHalfFloat(this.buf[i * 4 + 1]) * k, THREE.DataUtils.fromHalfFloat(this.buf[i * 4 + 2]) * k]);
        s += 0.2126 * toSrgb(c[0]) + 0.7152 * toSrgb(c[1]) + 0.0722 * toSrgb(c[2]);
      }
      const step = 1.6 * Math.log2(this.target / Math.max(s / 1024, 1e-3));
      this.offset = Math.max(-2, Math.min(2, this.offset + Math.max(-2, Math.min(2, step)) * (instant ? 1 : Math.min(1, dt * 6))));
    }
    look.exposureEv = baseEv + this.offset;
  }
}
