import * as THREE from 'three';

// ?real : the battle lit and photographed the way a drone would see it. Off by default: without the flag nothing here runs and
// every shader string is the old one. No asset is touched; all of it hangs on the scene's own lights, so any
// MeshStandardMaterial (and any custom one built on three's light chunks) gets it.
//  LIGHT  k drifting cloud shadows  p shadow edges that widen with the height of what throws them  t light through leaves
//         s rough things stop mirroring the sky  l leaf and tuft shading  m smoke lit from the sun's side
//  AIR    h haze that takes blue first, and a truer dawn (dawn() only)
//  CAMERA e local exposure  c contact shade from depth  g the gentler film curve, lens and grain
// &realx=kp... switches single parts OFF for A/B.
const q = typeof location === 'undefined' ? new URLSearchParams() : new URLSearchParams(location.search), off = q.get('realx') ?? '';
export const REAL = q.has('real') && q.get('real') !== '0';
export const part = (k: string) => REAL && !off.includes(k);

/** shared by reference with every material that has the air (cine.ts AIR) */
export const RA = {
  /** drift x, drift z, how much sun a cloud takes (0..1), 1 / size in metres */ uRaCloud: { value: new THREE.Vector4(0, 0, 0.62, 1 / 150) },
  /** shadow map: metres per texel, metres of depth, sun's apparent half-width (rad, hazy sun), unused */ uRaSun: { value: new THREE.Vector4(0.12, 500, 0.012, 0) },
  /** the sun as smoke sees it: the scene's own sun colour and strength */ uRaSmoke: { value: new THREE.Color(1.8, 1.25, 0.75) } };

const PARS = /* glsl */ `
#ifndef RA_PARS
#define RA_PARS
uniform vec4 uRaCloud, uRaSun;
float raH(vec2 p){ p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float raN(vec2 p){ vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f); return mix(mix(raH(i), raH(i + vec2(1, 0)), u.x), mix(raH(i + vec2(0, 1)), raH(i + vec2(1, 1)), u.x), u.y); }
/** sunlight left under the clouds at a world position; the clouds are far up, so height only slides the pattern a little */
float raCloud(vec3 p){ if (uRaCloud.z <= 0.0) return 1.0; vec2 u = (p.xz - p.y * 1.4 + uRaCloud.xy) * uRaCloud.w; u += 0.35 * (raN(u * 1.7 + 4.1) - 0.5);
  float n = raN(u) * 0.62 + raN(u * 2.3 + 11.7) * 0.27 + raN(u * 5.1 + 3.3) * 0.11; return 1.0 - uRaCloud.z * smoothstep(0.46, 0.58, n); }
#endif
`;
export const realPars = REAL ? PARS : '';

let done = false;
/** patch three's chunks: call once, before the first material compiles (installAir does) */
export function installReal(AIR: Record<string, THREE.IUniform>) {
  if (!REAL || done) return; done = true; const C = THREE.ShaderChunk as Record<string, string>; Object.assign(AIR, RA);
  const sub = (chunk: string, from: string, to: string) => { if (!C[chunk].includes(from)) { console.warn('realair: three has changed, part skipped:', chunk); return; } C[chunk] = C[chunk].replace(from, to); };
  C.lights_pars_begin = PARS + C.lights_pars_begin;
  if (part('k')) sub('lights_fragment_begin', 'getDirectionalLightInfo( directionalLight, directLight );', `getDirectionalLightInfo( directionalLight, directLight );
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_DIR_LIGHT_SHADOWS )
		directLight.color *= raCloud( cameraPosition + ( vec4( - vViewPosition, 0.0 ) * viewMatrix ).xyz );
		#endif`);
  if (part('p')) {
    // The map only answers "is something nearer the sun than z?". Asked again a few metres nearer the sun, it tells low
    // things (crisp edge) from high ones (wide edge): the sun is a disc, so an edge blurs with the drop behind it.
    const pcf = C.shadowmap_pars_fragment, a = pcf.indexOf('shadow = (\n'), b = pcf.indexOf(') * 0.2;', a);
    if (a < 0 || b < 0) console.warn('realair: three has changed, part skipped: shadow'); else C.shadowmap_pars_fragment = pcf.slice(0, a) + `
				float raZ = 5.0 / uRaSun.y, raFar = 45.0 / uRaSun.y, raOne = uRaSun.z / uRaSun.x, near0 = 0.0, high0 = 0.0, wide = 0.0, far0 = 0.0;
				for ( int i = 0; i < 4; i ++ ) { vec2 o = shadowCoord.xy + vogelDiskSample( i, 4, phi ) * radius; near0 += texture( shadowMap, vec3( o, shadowCoord.z ) ); high0 += texture( shadowMap, vec3( o, shadowCoord.z - raZ ) ); }
				for ( int i = 0; i < 3; i ++ ) far0 += texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( i, 3, phi + 1.0 ) * texelSize * max( 2.0, 70.0 * raOne ), shadowCoord.z - raFar ) );
				vec2 raR = texelSize * max( 1.2, mix( 110.0, 22.0, far0 / 3.0 ) * raOne );
				for ( int i = 0; i < 6; i ++ ) wide += texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( i, 6, phi ) * raR, shadowCoord.z - raZ ) );
				shadow = 1.0 - max( ( high0 - near0 ) * 0.25, 1.0 - wide / 6.0 );
` + pcf.slice(b + 8);
  }
  const LEAF = '#if defined( DOUBLE_SIDED ) && ( defined( USE_ALPHATEST ) || defined( USE_ALPHAMAP ) || defined( REAL_LEAF ) )';
  if (part('t')) sub('lights_physical_pars_fragment', 'reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );', `reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );
	${LEAF}
	{ // about as much sun leaves the far side of a leaf as the near one, more coloured: it went through the pigment
		vec3 rlA = material.diffuseContribution; float rlM = max( max( rlA.r, rlA.g ), max( rlA.b, 1e-4 ) ), rlB = saturate( - dot( geometryViewDir, directLight.direction ) );
		reflectedLight.directDiffuse += directLight.color * RECIPROCAL_PI * rlA * sqrt( rlA / rlM ) * ( 0.16 + 0.5 * rlB * rlB ) * smoothstep( -0.75, 0.55, dot( geometryNormal, directLight.direction ) );
	}
	#endif`);
  if (part('s')) {
    sub('lights_physical_pars_fragment', 'vec3 indirectSpecular = radiance * singleScattering;', `${LEAF}
	float rlS = 0.2;
	#else
	float rlS = mix( 1.0, 0.25, smoothstep( 0.55, 0.9, material.roughness ) * ( 1.0 - material.metalness ) );
	#endif
	vec3 indirectSpecular = radiance * singleScattering * rlS;`);
    sub('lights_physical_pars_fragment', 'reflectedLight.directSpecular += irradiance * specularBRDF * material.multiScatteringCompensation;', 'reflectedLight.directSpecular += irradiance * specularBRDF * material.multiScatteringCompensation * mix( 1.0, 0.3, smoothstep( 0.6, 0.9, material.roughness ) * ( 1.0 - material.metalness ) );');
  }
}
/** haze: blue is scattered out of a view sooner than red. Goes over airGLSL's last line */
export const realAirMix = (s: string) => part('h') ? s.replace('vec3 air(vec3 c, vec3 p){ return mix(c, airCol(normalize(p - cameraPosition)), airAmt(p)); }', 'vec3 air(vec3 c, vec3 p){ vec3 k = 1.0 - pow(vec3(max(1.0 - airAmt(p), 1e-3)), vec3(0.72, 0.95, 1.32)); return mix(c, airCol(normalize(p - cameraPosition)), k); }') : s;

/** leaves (0) and grass tufts (1): the sun does the glowing now, so the painted-on glow goes; every plant is its own green */
export function realLeaf(m: THREE.MeshStandardMaterial, kind: number) {
  if (!part('l')) return; const prev = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey.bind(m);
  m.onBeforeCompile = (s, r) => { prev(s, r); Object.assign(s.uniforms, RA);
    s.fragmentShader = s.fragmentShader.replace(/totalEmissiveRadiance \+= diffuseColor\.rgb \* vec3\(1\.9, 1\.15, 0\.5\)[^;]*;/, '').replace('#include <common>', '#include <common>\nvarying vec3 vRl;').replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= vRl;');
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRl;\n' + PARS).replace('#include <begin_vertex>', `#include <begin_vertex>
      vRl = vec3(1.0);
      #ifdef USE_INSTANCING
      { vec2 rp = instanceMatrix[3].xz; float a = raH(floor(rp * 3.0)), b = raN(rp * 0.06 + 2.0), d = raH(floor(rp * 3.0) + 17.0);
      ${kind ? `float gather = raN(rp * 0.16 + 31.0) * 0.65 + raN(rp * 0.5) * 0.35; transformed *= smoothstep(0.36, 0.62, gather) * (0.55 + 0.6 * d); transformed.y *= 0.8;   // tussocks gather; between them the sward is bare
        vRl = mix(vec3(0.42, 0.50, 0.30), vec3(0.62, 0.54, 0.36), b * 0.6 + a * 0.4) * (0.7 + 0.4 * d);`
        : `vRl = mix(vec3(0.74, 0.94, 0.62), vec3(1.12, 0.98, 0.66), a * 0.65 + b * 0.35) * (0.72 + 0.5 * d); vRl *= mix(0.62, 1.0, smoothstep(0.0, 9.0, transformed.y));`} }
      #endif`); };
  m.customProgramCacheKey = () => key() + '|real' + kind;
}

/** smoke and dust: a ball of particles that the sun has to cross. The far side is dark, the rim toward the sun burns */
export function realPuff(m: THREE.ShaderMaterial) {
  if (!part('m')) return; Object.assign(m.uniforms, RA);
  m.vertexShader = m.vertexShader.replace('varying float vX;', 'varying float vX; varying vec2 vRr;').replace('mv.xy += mat2(cs, sn, -sn, cs) * c * size;', 'mv.xy += mat2(cs, sn, -sn, cs) * c * size; vRr = vec2(cs, sn);').replace('void main(){', 'void main(){ vRr = vec2(1.0, 0.0);');
  const f = m.fragmentShader, a = f.indexOf('vec3 V = normalize(vW - cameraPosition); float m = max'), z = 'c = mix(c, air(c, vW), 1.0 - 0.55 * so);', b = f.indexOf(z, a); if (a < 0 || b < 0) { console.warn('realair: smoke has changed, part skipped'); return; }
  m.fragmentShader = f.slice(0, a).replace('void main(){', `varying vec2 vRr; uniform vec3 uRaSmoke; ${PARS} void main(){`) + `vec3 V = normalize(vW - cameraPosition), Ls = (viewMatrix * vec4(uAirSun, 0.0)).xyz; float m = max(dot(V, uAirSun), 0.0), so = smoothstep(0.06, 0.03, dot(vC.rgb, vec3(0.33)));
              vec2 s2 = mat2(vRr.x, vRr.y, -vRr.y, vRr.x) * q, lq = vec2(dot(Ls.xy, vRr), dot(Ls.xy, vec2(-vRr.y, vRr.x)));
              float r2 = min(dot(s2, s2), 0.98), hz = sqrt(1.0 - r2), n9 = n3(vec3((q + lq * 0.42) * 1.6 + vK.z * 40.0, vX * 1.8)) * 0.72 + n3(vec3((q + lq * 0.2) * 4.2 + vK.z * 90.0, vX * 2.6)) * 0.28;
              vec3 P3 = vec3(s2, hz * 0.55 + (n - 0.5) * 0.9); float pl = dot(P3, Ls), way = max(0.0, -pl + sqrt(max(pl * pl + 1.0 - dot(P3, P3), 0.0)));   // how much smoke the sun crosses to reach here
              float lit = exp(-way * (0.55 + 1.5 * n9) * 1.25) + 0.10 * exp(-way * 0.5), fw = 0.55 + 0.35 * m + 2.0 * pow(m, 10.0);
              vec3 alb = mix(c / max(max(c.r, max(c.g, c.b)), 0.02), vec3(1.0), 0.45) * mix(0.82, 0.05, so) * mix(0.75, 1.0, smoothstep(0.08, 0.5, dot(c, vec3(0.33))));
              c = alb * (uRaSmoke * lit * fw * raCloud(vW) + (uAirCool * 0.95 + vec3(0.02)) * (0.62 + 0.38 * clamp(s2.y * 0.8 + n - 0.2, 0.0, 1.0)));
              a = 1.0 - pow(max(1.0 - a * mix(b, 1.0, 0.25), 0.0), 1.15); c = mix(c, air(c, vW), 1.0 - 0.55 * so);` + f.slice(b + z.length);
}

// ---------- camera ----------
/** after the scene, before cine's own composite: one half-size depth pass and one 1/8-size light meter */
export class RealCam {
  private ao = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false }); private met = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  private mAo: THREE.ShaderMaterial; private mMet: THREE.ShaderMaterial; private out: THREE.ShaderMaterial; private suns: THREE.DirectionalLight[] = []; private n = 0; private last = performance.now(); private v = new THREE.Vector3();
  constructor(rt: THREE.WebGLRenderTarget, out: THREE.ShaderMaterial, pass: (fs: string, u: Record<string, THREE.IUniform>) => THREE.ShaderMaterial) {
    this.out = out; if (part('c')) { rt.depthTexture = new THREE.DepthTexture(4, 4); rt.depthTexture.type = THREE.UnsignedIntType; }
    this.mAo = pass(`uniform highp sampler2D z; uniform vec2 px; uniform mat4 P, Pi; uniform vec3 S; uniform float nf; varying vec2 vUv;
      vec3 at(vec2 u){ u = (floor(u / px) + 0.5) * px; /* the exact point that texel holds, or a slope shades itself in bands */ vec4 p = Pi * vec4(vec3(u, textureLod(z, u, 0.0).r) * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
      void main(){ vec3 p = at(vUv); float D = -p.z; if (D > 420.0) { gl_FragColor = vec4(1.0); return; }
        vec3 dx = at(vUv + vec2(px.x, 0.0)) - p, dy = at(vUv + vec2(0.0, px.y)) - p, ex = p - at(vUv - vec2(px.x, 0.0)), ey = p - at(vUv - vec2(0.0, px.y)); vec3 N = normalize(cross(abs(dx.z) < abs(ex.z) ? dx : ex, abs(dy.z) < abs(ey.z) ? dy : ey));
        float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))), foot = 2.0 * D / (P[1][1] / px.y), R = clamp(foot * 7.0, 0.9, 3.2), o = 0.0;   // reach: a man's width, never under a few pixels
        for (int i = 0; i < 8; i++) { float k = (float(i) + 0.5) / 8.0, t = (float(i) + j) * 2.399963; vec2 e = vec2(cos(t), sin(t)) * sqrt(k) * R * 0.5 * vec2(P[0][0], P[1][1]) / D; vec3 d = at(vUv + e) - p; float l = length(d) + 1e-4; o += max(dot(d, N) / l - 0.12, 0.0) * smoothstep(R * 1.6, R * 0.5, l); }
        float c = 0.0, nl = dot(N, S), L = R * 0.8; if (nl > 0.03) for (int i = 0; i < 6; i++) { vec3 s = p + N * foot * 0.7 + S * L * (float(i) + 0.4 + 0.6 * j) / 6.0; vec4 q = P * vec4(s, 1.0); float d = at(q.xy / q.w * 0.5 + 0.5).z - s.z; if (d > foot * 0.9 && d < L) { c = 1.0 - float(i) / 8.0; break; } }
        float fade = smoothstep(420.0, 220.0, D); gl_FragColor = vec4(1.0 - clamp(o / 8.0 * 2.2, 0.0, 0.85) * fade, 1.0 - c * fade, 0.0, 1.0); }`, { z: { value: rt.depthTexture }, px: { value: new THREE.Vector2() }, P: { value: new THREE.Matrix4() }, Pi: { value: new THREE.Matrix4() }, S: { value: new THREE.Vector3(0, 1, 0) }, nf: { value: 0 } });
    this.mMet = pass(`uniform sampler2D t; uniform vec2 px; uniform float ex; varying vec2 vUv; void main(){ vec3 c = vec3(0.0); float l = 0.0; for (int i = 0; i < 4; i++) { vec3 s = min(texture2D(t, vUv + (vec2(i & 1, i >> 1) * 4.0 - 2.0) * px).rgb * ex, vec3(16.0)); c += s; l += log2(max(dot(s, vec3(0.2126, 0.7152, 0.0722)), 1e-3)); } gl_FragColor = vec4(c, l) * 0.25; }`, { t: { value: null }, px: { value: new THREE.Vector2() }, ex: { value: 1 } });
    Object.assign(out.uniforms, { rAo: { value: this.ao.texture }, rAp: { value: new THREE.Vector2() }, rM: { value: this.met.texture }, rMp: { value: new THREE.Vector3() } });
    const rep = (a: string, b: string) => { if (!out.fragmentShader.includes(a)) console.warn('realair: composite has changed:', a.slice(0, 40)); out.fragmentShader = out.fragmentShader.replace(a, b); };
    rep('varying vec2 vUv;', 'uniform sampler2D rAo, rM; uniform vec2 rAp; uniform vec3 rMp; varying vec2 vUv;');
    rep('c = c * ex + texture2D(b, vUv).rgb * bl', `c *= ex;
        ${part('c') ? 'if (hit.y < 0.3) { vec2 k = vec2(0.0); for (int i = 0; i < 4; i++) k += texture2D(rAo, vUv + (vec2(i & 1, i >> 1) - 0.5) * rAp).rg; k *= 0.25; float hi = smoothstep(1.2, 3.0, max(c.r, c.g)); c *= mix(mix(vec3(0.38, 0.41, 0.46), vec3(1.0), k.x) * mix(vec3(0.52, 0.57, 0.66), vec3(1.0), k.y), vec3(1.0), hi); }' : ''}
        ${part('g') ? 'c = mix(c, textureLod(rM, vUv, 2.0).rgb * 0.55 + textureLod(rM, vUv, 3.6).rgb * 0.45, 0.045);   // every lens spreads a little of all light' : ''}
        ${part('e') ? `{ float l0 = log2(max(dot(c, vec3(0.2126, 0.7152, 0.0722)), 1e-3)), w = 0.0, a = 0.0; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float l = textureLod(rM, vUv + vec2(x, y) * rMp.xy, rMp.z).a, d = (l - l0) * 0.5, k = exp(-d * d) + 1e-3; w += k; a += l * k; }
          float d = a / w - log2(0.18); c *= exp2(-(d < 0.0 ? 0.22 : 0.30) * clamp(d, -4.0, 4.0)); }` : ''}
        c += texture2D(b, vUv).rgb * bl`);
    if (part('g')) {
      rep('c = pow(max(c, 0.0), vec3(1.0 / 2.2)); c = mix(vec3(0.5), c, con) ;', 'c = pow(max(c, 0.0), vec3(1.0 / 2.2)); c = mix(vec3(0.42), c, con); c = mix(c, c * c * (3.0 - 2.0 * c), 0.18);');
      rep('c *= 1.0 - vig * smoothstep(0.15, 0.85, dot(v, v) * 2.4);', 'c *= 1.0 - vig * dot(v, v);');
      rep('c += (h(floor(vUv * res) + tm) - 0.5) * gr;', '{ float y = dot(c, vec3(0.3, 0.6, 0.1)); c += (h(floor(vUv * res) + tm) + h(floor(vUv * res) + tm + 3.7) - 1.0) * gr * (0.35 + 1.2 * sqrt(y) * (1.0 - y)); }');   // noise of a small sensor: in the mid-tones, none in white
    }
  }
  size(w: number, h: number) { this.ao.setSize(w >> 1, h >> 1); const a = Math.max(2, w >> 3), b = Math.max(2, h >> 3); this.met.setSize(a, b); }
  /** the picture settings the art director chose, at the strength a camera would have */
  grade(u: Record<string, THREE.IUniform>) { if (!part('g')) return; const c = (x: { value: THREE.Color }, k: number) => { const s = x.value; this.tint[k].setRGB(1, 1, 1).lerp(s, 0.45); x.value = this.tint[k]; };
    u.sat.value = 1 + (u.sat.value - 1) * 0.5; u.con.value = 1 + (u.con.value - 1) * 0.5; u.vig.value *= 0.55; u.gr.value *= 0.8; u.bl.value *= 0.7; c(u.cS as { value: THREE.Color }, 0); c(u.cL as { value: THREE.Color }, 1); }
  private tint = [new THREE.Color(), new THREE.Color()];
  before(rt: THREE.WebGLRenderTarget, scene: THREE.Scene, cam: THREE.PerspectiveCamera, ex: number, run: (m: THREE.ShaderMaterial, to: THREE.WebGLRenderTarget) => void) {
    if (this.ao.width !== rt.width >> 1 || this.ao.height !== rt.height >> 1) this.size(rt.width, rt.height);
    if (this.suns[0]) this.v.copy(this.suns[0].position).sub(this.suns[0].target.position).transformDirection(cam.matrixWorldInverse);
    if (part('c')) { const a = this.mAo.uniforms; a.z.value = rt.depthTexture; a.px.value.set(1 / rt.width, 1 / rt.height); a.P.value.copy(cam.projectionMatrix); a.Pi.value.copy(cam.projectionMatrixInverse); a.S.value.copy(this.v); run(this.mAo, this.ao); }
    const m = this.mMet.uniforms; m.t.value = rt.texture; m.px.value.set(1 / rt.width, 1 / rt.height); m.ex.value = ex; run(this.mMet, this.met);
    const o = this.out.uniforms, w = this.met.width, h = this.met.height, mip = Math.max(0, Math.log2(Math.max(w, h) / 26)); o.rAp.value.set(1 / this.ao.width, 1 / this.ao.height); o.rMp.value.set(2 ** mip / w, 2 ** mip / h, mip);
  }
  /** before the scene is drawn: the clouds move, and the shadow filter learns the size of the sun's map */
  tick(scene: THREE.Scene) {
    const t = performance.now(), dt = Math.min(0.1, (t - this.last) / 1000); this.last = t; RA.uRaCloud.value.x -= dt * 4.5; RA.uRaCloud.value.y -= dt * 2.5; if (this.n++ % 120) return;
    this.suns = []; scene.traverse((o) => { const l = o as THREE.DirectionalLight; if (l.isDirectionalLight && l.castShadow && l.visible) this.suns.push(l); }); this.suns.sort((a, b) => b.intensity - a.intensity);
    const s = this.suns[0]; if (s) { const c = s.shadow.camera; RA.uRaSun.value.x = (c.right - c.left) / s.shadow.mapSize.x; RA.uRaSun.value.y = c.far - c.near; RA.uRaSmoke.value.copy(s.color).multiplyScalar(s.intensity * 0.19); }
  }
}

/** the farm at first light, seen from the air: clean air near the camera and the veil only in the distance, a strong low
 *  sun, blue-grey (not violet) shade, and a sky that is brightest where that light comes from. Runs at the end of dawn() */
export function realDawn(st: { sun: THREE.DirectionalLight; fill: THREE.Light; scene: THREE.Scene; cine: { renderer: THREE.WebGLRenderer; grade: { exposure: number } }; sunDir: THREE.Vector3 }, AIR: Record<string, THREE.IUniform>, paintSky: typeof import('./cine').paintSky) {
  if (!part('d')) return; const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
  AIR.uAirCool.value.setRGB(0.27, 0.32, 0.37); AIR.uAirWarm.value.setRGB(0.80, 0.50, 0.25); AIR.uAirD.value.set(0.00095, 0.022, 0, 7);
  st.sun.color.setRGB(1.0, 0.70, 0.42); st.sun.intensity = 11.5; st.fill.color.setRGB(0.70, 0.77, 0.86); st.fill.intensity = 1.0; st.fill.position.set(-30, 20, -66); st.scene.environmentIntensity = 0.5; st.cine.grade.exposure = 0.92;
  RA.uRaCloud.value.set(380, -180, 0.78, 1 / 130);
  const old = st.scene.background as THREE.Texture | null, oldEnv = st.scene.environment;
  const sky = paintSky(st.cine.renderer, { sun: st.sunDir, zenith: C(0.09, 0.17, 0.33), mid: C(0.30, 0.38, 0.47), low: C(0.74, 0.60, 0.44), glow: C(1.25, 0.70, 0.30), disc: C(48, 30, 15), cloudLit: C(1.5, 0.95, 0.62), cloudDark: C(0.22, 0.24, 0.29), cover: 0.55, seed: 8.6, scale: 1.5, ground: C(0.12, 0.115, 0.08) });
  st.scene.background = sky.back; st.scene.environment = sky.env; old?.dispose(); oldEnv?.dispose();
}
