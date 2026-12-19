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
// carry over 1:1. The env files have the sun at azimuth `sun_azimuth_deg` in three's own equirect longitude
// (checked: circumsolar glow at lon 36 in every time, az 36); yaw_deg was only the pipeline's camera framing.

export const LOOK_CONTRAST = 1.2;
const AGX_MIN = -12.47393, AGX_MAX = 4.026069, PIVOT = (Math.log2(0.18) - AGX_MIN) / (AGX_MAX - AGX_MIN);

THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(
  'vec3 CustomToneMapping( vec3 color ) { return color; }',
  /* glsl */ `
vec3 CustomToneMapping( vec3 color ) {
  const mat3 AgXInsetMatrix = mat3( vec3( 0.856627153315983, 0.137318972929847, 0.11189821299995 ), vec3( 0.0951212405381588, 0.761241990602591, 0.0767994186031903 ), vec3( 0.0482516061458583, 0.101439036467562, 0.811302368396859 ) );
  const mat3 AgXOutsetMatrix = mat3( vec3( 1.1271005818144368, - 0.1413297634984383, - 0.14132976349843826 ), vec3( - 0.11060664309660323, 1.157823702216272, - 0.11060664309660294 ), vec3( - 0.016493938717834573, - 0.016493938717834257, 1.2519364065950405 ) );
  color *= toneMappingExposure;
  color = LINEAR_SRGB_TO_LINEAR_REC2020 * color;
  color = AgXInsetMatrix * color;
  color = log2( max( color, 1e-10 ) );
  color = ( color - ${AGX_MIN.toFixed(6)} ) / ( ${(AGX_MAX - AGX_MIN).toFixed(6)} );
  color = ( color - ${PIVOT.toFixed(6)} ) * ${LOOK_CONTRAST.toFixed(3)} + ${PIVOT.toFixed(6)}; // the look
  color = clamp( color, 0.0, 1.0 );
  color = agxDefaultContrastApprox( color );
  color = AgXOutsetMatrix * color;
  color = pow( max( vec3( 0.0 ), color ), vec3( 2.2 ) );
  color = LINEAR_REC2020_TO_LINEAR_SRGB * color;
  return clamp( color, 0.0, 1.0 );
}`);

// The same curve on the CPU (metering): linear sRGB in -> linear sRGB out.
const M = (m: number[], v: number[]) => [m[0] * v[0] + m[3] * v[1] + m[6] * v[2], m[1] * v[0] + m[4] * v[1] + m[7] * v[2], m[2] * v[0] + m[5] * v[1] + m[8] * v[2]];
const S2R = [0.6274, 0.0691, 0.0164, 0.3293, 0.9195, 0.0880, 0.0433, 0.0113, 0.8956];
const R2S = [1.6605, -0.1246, -0.0182, -0.5876, 1.1329, -0.1006, -0.0728, -0.0083, 1.1187];
const INS = [0.856627153315983, 0.137318972929847, 0.11189821299995, 0.0951212405381588, 0.761241990602591, 0.0767994186031903, 0.0482516061458583, 0.101439036467562, 0.811302368396859];
const OUTS = [1.1271005818144368, -0.1413297634984383, -0.14132976349843826, -0.11060664309660323, 1.157823702216272, -0.11060664309660294, -0.016493938717834573, -0.016493938717834257, 1.2519364065950405];
export function agx(rgb: number[]): number[] {
  let c = M(INS, M(S2R, rgb)).map((x) => {
    let v = (Math.log2(Math.max(x, 1e-10)) - AGX_MIN) / (AGX_MAX - AGX_MIN); v = Math.min(1, Math.max(0, (v - PIVOT) * LOOK_CONTRAST + PIVOT));
    const x2 = v * v, x4 = x2 * x2; return 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + 0.4298 * x2 + 0.1191 * v - 0.00232;
  });
  c = M(OUTS, c).map((x) => Math.pow(Math.max(0, x), 2.2));
  return M(R2S, c).map((x) => Math.min(1, Math.max(0, x)));
}
const toSrgb = (x: number) => (x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055);

export function makeRenderer(canvas?: HTMLCanvasElement) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: new URLSearchParams(location.search).has('shot') });
  r.setPixelRatio(Math.min(devicePixelRatio, 2));
  r.outputColorSpace = THREE.SRGBColorSpace;
  r.toneMapping = THREE.CustomToneMapping;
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
  const sunDir = new THREE.Vector3(Math.cos(az) * Math.cos(el), Math.sin(el), Math.sin(az) * Math.cos(el));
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
  update(renderer: THREE.WebGLRenderer, scene: THREE.Scene, camera: THREE.Camera, baseEv: number, dt: number, instant = false) {
    if (this.target > 0 && (instant || this.n++ % 6 === 0)) {
      const prev = renderer.getRenderTarget(); renderer.setRenderTarget(this.rt); renderer.render(scene, camera);
      renderer.readRenderTargetPixels(this.rt, 0, 0, 32, 32, this.buf); renderer.setRenderTarget(prev);
      const k = Math.pow(2, baseEv + this.offset); let s = 0;
      for (let i = 0; i < 1024; i++) {
        const c = agx([THREE.DataUtils.fromHalfFloat(this.buf[i * 4]) * k, THREE.DataUtils.fromHalfFloat(this.buf[i * 4 + 1]) * k, THREE.DataUtils.fromHalfFloat(this.buf[i * 4 + 2]) * k]);
        s += 0.2126 * toSrgb(c[0]) + 0.7152 * toSrgb(c[1]) + 0.0722 * toSrgb(c[2]);
      }
      const step = 1.6 * Math.log2(this.target / Math.max(s / 1024, 1e-3));
      this.offset = Math.max(-2, Math.min(2, this.offset + Math.max(-2, Math.min(2, step)) * (instant ? 1 : Math.min(1, dt * 6))));
    }
    renderer.toneMappingExposure = Math.pow(2, baseEv + this.offset);
  }
}
