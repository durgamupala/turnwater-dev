import * as THREE from 'three';

// ?real : one switch that changes how the whole screen is lit and photographed, with no asset touched. Off by default:
// without the flag nothing here runs and every shader is byte-for-byte the old one.
//  - SCENE side (this file, patched into three's shader chunks BEFORE any material compiles, so every material in every
//    era gets it for free): leaves, blades, hair and hide pass sunlight through; rough surfaces no longer mirror the sky
//    at grazing angles (soil, cloth and sward shade their own micro-relief); air with real extinction per wavelength.
//  - MEADOW: one shared world-space field (dry / lush / tussock) that the ground, blades and grass scans all read, so
//    near and far grass change colour together instead of one flat green.
//  - CAMERA side (look.ts, RealPost below): local exposure like a phone camera, contact shadows, a photo-fitted view LUT.
// &realx=abc... switches single parts OFF for A/B: t transmission, s sky sheen, h haze, m meadow, i far trees, n night,
// d deck bounce, l local exposure, c contact shadow, g fitted grade, b bloom.
const q = typeof location === 'undefined' ? new URLSearchParams() : new URLSearchParams(location.search);
export const REAL = q.has('real') && q.get('real') !== '0';
const offParts = q.get('realx') ?? '';
export const part = (k: string) => REAL && !offParts.includes(k);

/** GLSL: realMeadow(world xz) -> x dry 0..1, y lush 0..1, z tussock light 0..1 */
export const MEADOW_GLSL = /* glsl */ `
float rmH(vec2 p){ p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float rmN(vec2 p){ vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f); return mix(mix(rmH(i), rmH(i + vec2(1, 0)), u.x), mix(rmH(i + vec2(0, 1)), rmH(i + vec2(1, 1)), u.x), u.y); }
vec3 realMeadow(vec2 p){
  vec2 w = p + 5.0 * vec2(rmN(p * 0.06), rmN(p * 0.06 + 7.7));
  float a = rmN(w * 0.021) * 0.45 + rmN(w * 0.083 + 3.1) * 0.35 + rmN(w * 0.31 + 9.2) * 0.2;
  float b = rmN(w * 0.05 + 21.3) * 0.6 + rmN(w * 0.24 + 4.4) * 0.4;
  return vec3(smoothstep(0.42, 0.66, a), smoothstep(0.5, 0.75, b), rmN(w * 0.9 + 1.7));
}
vec3 realTint(vec3 m){   // multiplies a mid-green sward: straw patches, lush patches
  vec3 t = mix(vec3(1.0), vec3(1.75, 1.28, 0.95), m.x * 0.8); return mix(t, vec3(0.72, 0.92, 0.6), m.y * 0.6 * (1.0 - m.x)); }
`;

let done = false;
/** patch the shader chunks. Must run before the first material compiles (look.ts makeRenderer) */
export function installRealChunks() {
  if (!REAL || done) return; done = true; const C = THREE.ShaderChunk as Record<string, string>;
  const sub = (chunk: string, from: string, to: string) => { if (!C[chunk].includes(from)) { console.warn('realframe: chunk changed, part skipped:', chunk); return; } C[chunk] = C[chunk].replace(from, to); };
  if (part('t')) {
    // Leaf, blade, hair, thin hide: about as much sunlight comes out of the far side as is reflected, more saturated
    // (it crossed the pigment). Forward peaked: strongest when looking toward the sun. Shadow is in directLight.color.
    sub('lights_physical_pars_fragment', 'reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );', `reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );
	#if defined( DOUBLE_SIDED ) && ( defined( USE_ALPHATEST ) || defined( USE_ALPHAMAP ) || defined( REAL_LEAF ) )
	{
		vec3 rlA = material.diffuseContribution; float rlM = max( max( rlA.r, rlA.g ), max( rlA.b, 1e-4 ) );
		float rlB = saturate( - dot( geometryViewDir, directLight.direction ) );
		reflectedLight.directDiffuse += directLight.color * RECIPROCAL_PI * rlA * sqrt( rlA / rlM ) * ( 0.2 + 0.55 * rlB * rlB );
	}
	#endif`);
  }
  if (part('s')) {
    // Rough, non-metal, no coat: the sky seen in it at grazing angles is mostly blocked by its own fibres and grains
    sub('lights_physical_pars_fragment', 'vec3 indirectSpecular = radiance * singleScattering;', `#if defined( DOUBLE_SIDED ) && ( defined( USE_ALPHATEST ) || defined( USE_ALPHAMAP ) || defined( REAL_LEAF ) )
	float rlS = 0.2;   // small curved leaves, half of them hidden: a crown is not a grey mirror of the sky
	#else
	float rlS = mix( 1.0, 0.25, smoothstep( 0.55, 0.9, material.roughness ) * ( 1.0 - material.metalness ) );
	#endif
	vec3 indirectSpecular = radiance * singleScattering * rlS;`);
    // same for the sun: a rough floor seen against the light glares white in the plain GGX model, a sward does not
    sub('lights_physical_pars_fragment', 'reflectedLight.directSpecular += irradiance * specularBRDF * material.multiScatteringCompensation;', 'reflectedLight.directSpecular += irradiance * specularBRDF * material.multiScatteringCompensation * mix( 1.0, 0.3, smoothstep( 0.6, 0.9, material.roughness ) * ( 1.0 - material.metalness ) );');
  }
  if (part('h')) {
    // Beer-Lambert air with more blue scattered than red, instead of exp^2 (which leaves the first 2 km perfectly clear)
    sub('fog_fragment', 'float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );', 'vec3 fogFactor = 1.0 - exp( - fogDensity * 2.6 * vec3( 0.75, 1.0, 1.5 ) * vFogDepth );');
    sub('fog_fragment', 'fogColor, fogFactor );', 'fogColor * vec3( 0.86, 0.97, 1.12 ), fogFactor );');
  }
}

// ---- camera side ----
/** contact shadow, in the free green channel of the SSAO pass: 8 depth steps toward the sun. The shadow maps hold about
 *  5-20 cm a texel, so grass roots, feet and props float; this finds the last hand's width */
export const REAL_CONTACT_PARS = /* glsl */ `
        uniform vec3 uSunV; uniform float uSunK;
        float contact(vec3 P, vec3 N, float j){
          float ndl = dot(N, uSunV); if (uSunK <= 0.0 || ndl < 0.02) return 1.0;
          float len = 0.12 + 0.022 * -P.z; vec3 q = P + N * (0.004 + 0.0025 * -P.z); float o = 0.0;
          for (int i = 0; i < 8; i++) {
            vec3 s = q + uSunV * len * (float(i) + 0.3 + 0.7 * j) / 8.0; vec4 c = uProj * vec4(s, 1.0); vec2 u = c.xy / c.w * 0.5 + 0.5;
            if (u.x < 0.0 || u.y < 0.0 || u.x > 1.0 || u.y > 1.0) break;
            float d = vpos(u).z - s.z;   // > 0: something nearer the camera than the ray
            if (d > 0.004 * -P.z * 0.5 && d < len * 0.9) { o = 1.0 - float(i) / 10.0; break; } }
          return 1.0 - o * smoothstep(0.02, 0.15, ndl) * (1.0 - smoothstep(60.0, 120.0, -P.z)) * uSunK;
        }`;
export const REAL_CONTACT = ' gl_FragColor.g = contact(P, N, hash(gl_FragCoord.xy + 7.0));';

export const REAL_TONE_PARS = /* glsl */ `
        uniform sampler2D tSmall; uniform vec4 uLocal; uniform float uNight, uBloom; uniform vec2 uSmallTexel;
        float rLum(vec3 c){ return dot(c, vec3(0.2126, 0.7152, 0.0722)); }`;
/** runs on scene-linear light before the view LUT. Replaces the plain AO multiply (sets nothing else) */
export const REAL_TONE = /* glsl */ `
          ${part('b') ? `{ // lens: a little of the light of every bright area is spread over its surroundings (veiling glare), energy kept
            vec3 bl = textureLod(tSmall, vUv, 1.5).rgb * 0.45 + textureLod(tSmall, vUv, 3.0).rgb * 0.33 + textureLod(tSmall, vUv, 4.6).rgb * 0.22; c = mix(c, bl / uExp, uBloom); }` : ''}
          ${part('c') ? `if (uAOk > 0.0) { float s = 0.0; for (int y = 0; y <= 1; y++) for (int x = 0; x <= 1; x++) s += texture2D(tAO, vUv + (vec2(x, y) - 0.5) * uAOTexel).g; c *= mix(vec3(0.42, 0.47, 0.56), vec3(1.0), s * 0.25); }` : ''}
          ${part('l') ? `{ // local exposure, the way a phone camera does it: an edge-aware (bilateral) average of log light, then the big
            // steps between regions are compressed and everything inside a region keeps its own contrast
            float l0 = log2(max(rLum(c) * uExp, 1e-4)), w = 0.0, b = 0.0;
            for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float l = textureLod(tSmall, vUv + vec2(x, y) * uSmallTexel, uLocal.w).a; float d = (l - l0) * 0.55; float k = exp(-d * d) * (x == 0 && y == 0 ? 2.0 : 1.0) + 1e-3; w += k; b += l * k; }
            float dl = b / w - uLocal.z; c *= exp2(-(dl < 0.0 ? uLocal.x : uLocal.y) * clamp(dl, -5.0, 5.0)); }` : ''}
          if (uNight > 0.0) { // dim moonlight: rods see no colour and lean blue; firelight stays above the threshold and keeps its own
            float l = rLum(c) * uExp; float warm = clamp((c.r - c.b) / max(max(c.r, c.g), 1e-6) * 1.6 - 0.75, 0.0, 1.0) * smoothstep(0.02, 0.07, l); float k = uNight * (1.0 - smoothstep(0.05, 0.3, l)) * (1.0 - warm); c = mix(c, vec3(0.66, 0.9, 1.3) * rLum(c), 0.6 * k); c *= 1.0 + 0.45 * uNight; }
          `;

export class RealCam {
  night = 0; uAO = { uSunV: { value: new THREE.Vector3(0, 1, 0) }, uSunK: { value: 0 } };
  /** uLocal: shadow lift, highlight pull, pivot (log2 of mid grey), mip */
  uTone = { tSmall: { value: null as THREE.Texture | null }, uLocal: { value: new THREE.Vector4(0.42, 0.3, Math.log2(0.18), 4) }, uNight: { value: 0 }, uBloom: { value: 0.07 }, uSmallTexel: { value: new THREE.Vector2() } };
  private rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
  private s = new THREE.Scene(); private m: THREE.ShaderMaterial; private lights: THREE.DirectionalLight[] = []; private n = 0;
  constructor() {
    this.m = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, uE: { value: 1 }, uT: { value: new THREE.Vector2() } }, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: `uniform sampler2D t; uniform float uE; uniform vec2 uT; varying vec2 vUv; void main(){ vec3 c = vec3(0.0); float l = 0.0;
        for (int y = 0; y < 2; y++) for (int x = 0; x < 2; x++) { vec3 s = min(texture2D(t, vUv + (vec2(x, y) * 2.0 - 1.0) * uT).rgb * uE, vec3(24.0)); c += s; l += log2(max(dot(s, vec3(0.2126, 0.7152, 0.0722)), 1e-4)); }
        gl_FragColor = vec4(c, l) * 0.25; }` });
    const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.m); q.frustumCulled = false; this.s.add(q);
  }
  /** the strongest shadow-casting directional light of any scene (the cascades share one direction) */
  sun(scene: THREE.Scene, camera: THREE.Camera) {
    if (this.n++ % 120 === 0) { this.lights = []; scene.traverse((o) => { if ((o as THREE.DirectionalLight).isDirectionalLight) this.lights.push(o as THREE.DirectionalLight); }); }
    let b: THREE.DirectionalLight | null = null; for (const l of this.lights) if (l.castShadow && l.visible && l.intensity > (b?.intensity ?? 0)) b = l;
    this.uAO.uSunK.value = b ? 0.85 : 0; if (b) this.uAO.uSunV.value.copy(b.position).sub(b.target.position).transformDirection(camera.matrixWorldInverse);
  }
  /** one 1/4-size pass (4 taps) + its mips: feeds both the glare and the local exposure */
  before(r: THREE.WebGLRenderer, hdr: THREE.Texture, s: THREE.Vector2, _scene: THREE.Scene, _camera: THREE.Camera, exp: number, cam: THREE.Camera) {
    const w = Math.max(1, Math.ceil(s.x / 4)), h = Math.max(1, Math.ceil(s.y / 4)); if (this.rt.width !== w || this.rt.height !== h) this.rt.setSize(w, h);
    const u = this.m.uniforms; u.t.value = hdr; u.uE.value = exp; u.uT.value.set(1 / s.x, 1 / s.y); r.setRenderTarget(this.rt); r.render(this.s, cam);
    const mip = Math.max(0, Math.log2(Math.max(w, h) / 28)), px = 2 ** mip; this.uTone.tSmall.value = this.rt.texture; this.uTone.uLocal.value.w = mip; this.uTone.uSmallTexel.value.set(px / w, px / h); this.uTone.uNight.value = this.night;
    const k = this.night; this.uTone.uLocal.value.x = 0.42 - 0.27 * k; this.uTone.uLocal.value.y = 0.3 - 0.1 * k; this.uTone.uLocal.value.z = Math.log2(0.18 - 0.14 * k);
  }
}
