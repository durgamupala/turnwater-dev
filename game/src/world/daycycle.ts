import * as THREE from 'three';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import type { Sky, SkyTime } from '../look';
import { part } from '../realframe';
import { loadDomeSky, releaseDomeSky, type DomeSky, type SkyDome } from './skydome';

// How a camera holds each sky (a photographer's exposure, not an auto-exposure that turns every hour into mid grey).
// EV = log2(pi / E) exposes an 18% card to mid grey whatever the light: right for day, but at dawn, dusk and night the
// sky is the light, so the sky itself lands ~2.5 stops over mid grey (flat white), and the meter then lifted the dark
// ground further. Per sky: bias = stops added to EV; gain = backdrop as seen relative to the light probe (a graduated ND,
// like holding the sky in a landscape photo); up = most the meter may lift (it may always darken 2 stops); deck =
// darkening toward the zenith (storm cell overhead); yaw = turn of a fixed sky's backdrop (the storm faces its darkest
// cloud over the camp); moon = cool moonlight lamp irradiance (night has no sun lamp).
export interface SkyLook { bias: number; gain: number; up: number; deck: number; moon: number; /** fixed skies only: backdrop turn (fraction of a circle) */ yaw?: number }
const DAY: SkyLook = { bias: 0, gain: 1, up: 2, deck: 0, moon: 0 };
export const SKY_LOOK: Record<string, SkyLook> = {
  dawn: { bias: -0.6, gain: 0.22, up: 0.4, deck: 0, moon: 0 },
  sunrise: { bias: -0.3, gain: 0.3, up: 0.8, deck: 0, moon: 0 },
  sunset: { bias: -0.3, gain: 0.45, up: 0.8, deck: 0, moon: 0 },
  dusk: { bias: -0.6, gain: 0.14, up: 0.4, deck: 0, moon: 0 },
  night: { bias: -1.6, gain: 0.12, up: 0.5, deck: 0, moon: 0.5 },
  storm_green: { bias: -1.0, gain: 0.22, up: 0.3, deck: 0.5, moon: 0, yaw: 0.25 },
  storm: { bias: -1.0, gain: 0.3, up: 0.3, deck: 0.55, moon: 0 },
};
export const skyLook = (name: string): SkyLook => SKY_LOOK[name] ?? DAY;
const lerpLook = (a: SkyLook, b: SkyLook, t: number): SkyLook => ({ bias: a.bias + (b.bias - a.bias) * t, gain: a.gain + (b.gain - a.gain) * t, up: a.up + (b.up - a.up) * t, deck: a.deck + (b.deck - a.deck) * t, moon: a.moon + (b.moon - a.moon) * t });

// The day goes round: the pipeline's captured skies (public/sky, the same light every judged sheet used) are keyframes
// on a 24 h clock. Between two keys the world light is their blend: sky probe (sun cut out) and backdrop cross-fade in
// a small equirect target that is re-filtered for image lighting whenever the blend moves; the sun lamp's direction,
// colour and irradiance and the sky irradiance interpolate, so exposure (EV = log2(pi / E)) and the meter follow.
// Each key's sky turns by its sky.json yaw_deg so the sun rises in the east and crosses the sky (sun azimuth + yaw).
//   ?clock=14:00 start time, ?day=48 real minutes per game day (0 = frozen)
const KEYS: [string, number][] = [
  // midday is the partly cloudy capture: the clear 'puresky' noon/afternoon read as a flat white wall on a phone
  ['night', 1.0], ['dawn', 5.4], ['sunrise', 6.1], ['morning', 8.5], ['partly_cloudy', 11.5], ['partly_cloudy', 16.0],
  ['late_afternoon', 17.8], ['sunset', 19.0], ['dusk', 19.6], ['night', 21.2],
];

interface Key { name: string; hour: number; tex: THREE.DataTexture; data: SkyTime; az: number; el: number; ground: THREE.Color }

export class DayCycle {
  hour: number; speed: number; /** sky probe re-filters per key transition (fewer when time races) */ quant = 48; meterTarget = 0.44; look: SkyLook = DAY; dome: SkyDome | null = null; private domeSky = new Map<string, DomeSky>(); private keys: Key[] = []; private rt: THREE.WebGLRenderTarget; private q: THREE.Mesh; private qs = new THREE.Scene();
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); private pm: THREE.PMREMGenerator; private lastBlend = '';
  private envRT: THREE.WebGLRenderTarget | null = null;
  constructor(private renderer: THREE.WebGLRenderer, private sky: Sky, private groundAlbedo: THREE.Color) {
    const q = new URLSearchParams(location.search); const c = (q.get('clock') ?? '14:00').split(':').map(Number);
    this.hour = c[0] + (c[1] || 0) / 60; this.speed = 24 / Math.max(1e-6, Number(q.get('day') ?? 48) * 60); if (q.get('day') === '0') this.speed = 0;
    this.rt = new THREE.WebGLRenderTarget(512, 256, { type: THREE.HalfFloatType, depthBuffer: false });
    this.rt.texture.mapping = THREE.EquirectangularReflectionMapping;
    this.q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { tA: { value: null }, tB: { value: null }, uT: { value: 0 }, uYawA: { value: 0 }, uYawB: { value: 0 }, uGround: { value: new THREE.Color() } },
      depthTest: false, depthWrite: false,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: `uniform sampler2D tA, tB; uniform float uT, uYawA, uYawB; uniform vec3 uGround; varying vec2 vUv;
        void main(){
          vec3 a = texture2D(tA, vec2(vUv.x - uYawA, vUv.y)).rgb, b = texture2D(tB, vec2(vUv.x - uYawB, vUv.y)).rgb;
          vec3 c = mix(a, b, uT);
          // below the horizon the probe is the lit ground the world stands on (see look.ts loadSky)
          gl_FragColor = vec4(vUv.y < 0.5 ? uGround : c, 1.0); }` }));
    this.qs.add(this.q); this.pm = new THREE.PMREMGenerator(renderer);
  }
  static async load(renderer: THREE.WebGLRenderer, base: string, sky: Sky, groundAlbedo: THREE.Color) {
    const d = new DayCycle(renderer, sky, groundAlbedo);
    const json = await (await fetch(base + 'sky/sky.json')).json(); const cache = new Map<string, THREE.DataTexture>();
    for (const [name, hour] of KEYS) {
      let tex = cache.get(name);
      if (!tex) { tex = await new HDRLoader().setDataType(THREE.HalfFloatType).loadAsync(base + `sky/env_${name}.hdr`); tex.wrapS = THREE.RepeatWrapping; tex.minFilter = tex.magFilter = THREE.LinearFilter; tex.needsUpdate = true; cache.set(name, tex); }
      const data: SkyTime = json.times[name]; const yaw = (data as any).yaw_deg ?? 0;
      const sinEl = Math.sin(THREE.MathUtils.degToRad(Math.max(0, data.sun_elevation_deg)));
      const ground = new THREE.Color(...([0, 1, 2].map((c) => [groundAlbedo.r, groundAlbedo.g, groundAlbedo.b][c] * (data.sun_irradiance_rgb[c] * sinEl + data.sky_irradiance_rgb[c]) / Math.PI) as [number, number, number]));
      d.keys.push({ name, hour, tex, data, az: data.sun_azimuth_deg + yaw, el: data.sun_elevation_deg, ground });
    }
    d.update(0, true); return d;
  }
  /** draw the sky with the high-resolution dome (loads the current pair now, the rest in the background) */
  async useDome(dome: SkyDome, base: string) {
    this.dome = dome; this.domeBase = base; const i = this.pair(); await Promise.all([this.wantDome(i.a), this.wantDome(i.b)]); this.lastBlend = ''; this.update(0, true);
  }
  private domeBase = ''; private domeShown: string[] = []; private lastKeep = '';
  private wantDome(k: Key) { return loadDomeSky(this.domeBase, k.name, k.tex).then((s) => { this.domeSky.set(k.name, s); return s; }); }
  /** only the pair in view, the key after it and what the dome still shows stay loaded */
  private keepDome(a: Key, b: Key) {
    const K = this.keys, next = K[(K.indexOf(b) + 1) % K.length]; const keep = new Set([a.name, b.name, next.name, ...this.domeShown]);
    for (const k of [a, b, next]) if (!this.domeSky.has(k.name)) this.wantDome(k).catch(() => {});
    for (const n of [...this.domeSky.keys()]) if (!keep.has(n)) { this.domeSky.delete(n); releaseDomeSky(n); }
  }
  get clock() { const h = Math.floor(this.hour), m = Math.floor((this.hour - h) * 60); return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`; }
  private pair() {
    const K = this.keys; let i = K.findIndex((k, n) => n < K.length - 1 && this.hour >= k.hour && this.hour < K[n + 1].hour);
    let a: Key, b: Key, t: number;
    if (i < 0) { a = K[K.length - 1]; b = K[0]; const span = 24 - a.hour + b.hour; t = ((this.hour - a.hour + 24) % 24) / span; }
    else { a = K[i]; b = K[i + 1]; t = (this.hour - a.hour) / (b.hour - a.hour); }
    return { a, b, t: t * t * (3 - 2 * t) };
  }
  update(dt: number, force = false) {
    this.hour = (this.hour + dt * this.speed) % 24;
    const { a, b, t } = this.pair();
    const s = this.sky, da = a.data, db = b.data;
    // sun: azimuth along the short arc, elevation and irradiance blended; a key with no sun (dawn, dusk, night) fades it
    let dAz = ((b.az - a.az + 540) % 360) - 180; const az = THREE.MathUtils.degToRad(a.az + dAz * t);
    const elDeg = THREE.MathUtils.lerp(da.sun_elevation_deg, db.sun_elevation_deg, t), el = THREE.MathUtils.degToRad(Math.max(4, elDeg));
    s.sunDir.set(-Math.cos(az) * Math.cos(el), Math.sin(el), -Math.sin(az) * Math.cos(el));
    const rgb = [0, 1, 2].map((c) => THREE.MathUtils.lerp(da.sun_irradiance_rgb[c], db.sun_irradiance_rgb[c], t));
    const skyRgb = [0, 1, 2].map((c) => THREE.MathUtils.lerp(da.sky_irradiance_rgb[c], db.sky_irradiance_rgb[c], t));
    const E = (rgb[0] + rgb[1] + rgb[2]) / 3, mx = Math.max(...rgb, 1e-6); s.sun.intensity = E; s.sun.color.setRGB(rgb[0] / mx, rgb[1] / mx, rgb[2] / mx); s.sun.castShadow = E > 0.05;
    const skyE = (skyRgb[0] + skyRgb[1] + skyRgb[2]) / 3;
    // a camera meters a night scene dark on purpose (night photos sit at mean luma ~0.1, golden hour ~0.35): without
    // this the meter lifts night to an overcast day. Target follows the sun's light on the ground
    const sunGround = E * Math.sin(Math.max(0, THREE.MathUtils.degToRad(elDeg)));
    const nightK = (a.name === 'night' ? 1 - t : 0) + (b.name === 'night' ? t : 0);
    this.meterTarget = THREE.MathUtils.lerp(THREE.MathUtils.lerp(0.3, 0.44, THREE.MathUtils.clamp(sunGround / 2.5, 0, 1)), 0.07, nightK);
    this.look = lerpLook(skyLook(a.name), skyLook(b.name), t);
    s.ev = Math.log2(Math.PI / Math.max(E * Math.sin(Math.max(0, THREE.MathUtils.degToRad(elDeg))) + skyE, 1e-4)) + this.look.bias;
    // night: the lamp becomes the moon (cool, low irradiance, soft shadows) so the ground reads by moonlight, not black
    if (this.look.moon > E) { const m = this.look.moon * (part('n') ? 3 : 1); s.sun.intensity = m; s.sun.color.setRGB(0.72, 0.84, 1.0); s.sun.castShadow = true; }
    s.data = { ...da, sun_azimuth_deg: THREE.MathUtils.radToDeg(az), sun_elevation_deg: elDeg, sun_irradiance_rgb: rgb, sky_irradiance_rgb: skyRgb };
    // probe + backdrop: re-filter when the blend moved by 1/48 (a few times per transition)
    if (this.dome) {
      const da2 = this.domeSky.get(a.name), db2 = this.domeSky.get(b.name);
      if (da2 && db2) { this.dome.set(da2, db2, t, ((a.data as any).yaw_deg ?? 0) / 360, ((b.data as any).yaw_deg ?? 0) / 360); this.domeShown = [a.name, b.name]; }
      this.dome.u.uGain.value = this.look.gain; this.dome.u.uDeck.value = this.look.deck;
      const pk = a.name + '>' + b.name + (this.domeShown.join()); if (force || pk !== this.lastKeep) { this.lastKeep = pk; this.keepDome(a, b); }
    }
    const key = `${a.name}${b.name}${Math.round(t * this.quant)}`; if (key === this.lastBlend && !force) return; this.lastBlend = key;
    const u = (this.q.material as THREE.ShaderMaterial).uniforms; u.tA.value = a.tex; u.tB.value = b.tex; u.uT.value = Math.round(t * this.quant) / this.quant;
    u.uYawA.value = ((a.data as any).yaw_deg ?? 0) / 360; u.uYawB.value = ((b.data as any).yaw_deg ?? 0) / 360; u.uGround.value.copy(a.ground).lerp(b.ground, t);
    const r = this.renderer, prev = r.getRenderTarget(); r.setRenderTarget(this.rt); r.render(this.qs, this.cam); r.setRenderTarget(prev);
    const old = this.envRT; this.envRT = this.pm.fromEquirectangular(this.rt.texture); s.env = this.envRT.texture; s.backdrop = this.rt.texture;
    old?.dispose();
    // horizon (fog) colour: blend of the two keys' own horizon radiance
    s.horizon.copy(horizonOf(a.tex)).lerp(horizonOf(b.tex), t);
  }
}

const hz = new WeakMap<THREE.DataTexture, THREE.Color>();
function horizonOf(tex: THREE.DataTexture) {
  let c = hz.get(tex); if (c) return c;
  const im = tex.image as { data: Uint16Array; width: number; height: number }; const s = [0, 0, 0]; let n = 0;
  for (let y = Math.floor(im.height * (0.5 - 6 / 180)); y < Math.floor(im.height / 2); y++) for (let x = 0; x < im.width; x++) {
    const i = (y * im.width + x) * 4; for (let k = 0; k < 3; k++) s[k] += THREE.DataUtils.fromHalfFloat(im.data[i + k]); n++; }
  c = new THREE.Color(s[0] / n, s[1] / n, s[2] / n); hz.set(tex, c); return c;
}
