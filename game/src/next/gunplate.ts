import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { AIR, airGLSL, hookAir } from './cine';

/* A place painted once by a slow, exact light (lab/gunfights/place/) and seen from the one spot the camera stands on. The picture carries its depth, so men walk behind
   the barrels in it, and how much of its light is sun, so their shadows fall on it. Everything that moves is still drawn live, lit by the same sun and sky. */
interface Info { sun: [number, number, number]; ey: number; ez: number; /** the town held sideways looks a little to the side, to leave room for the cards */ lx?: number; ly: number; lz: number; fov: number; asp: number; sunE: number; sunC: number[]; /** the air: thickness, its own colour, its colour toward the sun */ airD: number; airC: number[]; airW: number[]; ex: number; sky: number[]; /** x, z, width, depth, height, height of the roof */ shade: number[][]; /** the town only: where each prize sits in the picture */ sets?: Record<string, number[]>; cov: number[][] }
export class Plate {
  group = new THREE.Group(); sun: THREE.Vector3; eye: THREE.Vector3; look: THREE.Vector3; env: THREE.Texture; mat: THREE.ShaderMaterial;
  static async load(name: string, r: THREE.WebGLRenderer, dir = 'next/plate/') {
    const tl = new THREE.TextureLoader(), one = async (n: string, f: THREE.MagnificationTextureFilter) => { const t = await tl.loadAsync(dir + name + n + '.webp'); t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = f; return t; };
    const [info, c, z, s] = await Promise.all([fetch(dir + name + '.json').then((q) => q.json() as Promise<Info>), one('', THREE.LinearFilter), one('_z', THREE.NearestFilter), one('_s', THREE.LinearFilter)]); return new Plate(info, c, z, s, r, name);
  }
  constructor(public info: Info, c: THREE.Texture, z: THREE.Texture, k: THREE.Texture, r: THREE.WebGLRenderer, public name = '') {
    this.sun = new THREE.Vector3(...info.sun).normalize(); this.eye = new THREE.Vector3(0, info.ey, info.ez); this.look = new THREE.Vector3(info.lx ?? 0, info.ly, info.lz); const p = new THREE.PerspectiveCamera(info.fov, info.asp, 1, 1000); p.position.copy(this.eye); p.lookAt(this.look); p.updateMatrixWorld();
    const X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(); p.matrixWorld.extractBasis(X, Y, Z); const h = Math.tan(info.fov * Math.PI / 360);
    this.mat = new THREE.ShaderMaterial({ lights: true, depthTest: true, depthWrite: true, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...AIR, tC: { value: c }, tZ: { value: z }, tS: { value: k }, tFilm: { value: null }, uFilm: { value: 0 }, uX: { value: X.divideScalar(h * info.asp) }, uY: { value: Y.divideScalar(h) }, uF: { value: Z.negate() }, uE: { value: this.eye }, uStar: { value: new THREE.Color(1, 1, 1) }, uInv: { value: new THREE.Matrix4() }, uPV: { value: new THREE.Matrix4() }, uGlow: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) }, uGlowC: { value: [0, 1, 2, 3].map(() => new THREE.Color()) } },
      vertexShader: 'varying vec2 vN; void main(){ vN = position.xy; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: /* glsl */ `#include <common>
        #include <packing>
        #include <lights_pars_begin>
        #include <shadowmap_pars_fragment>
        uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
        varying vec2 vN; uniform sampler2D tC, tS, tFilm; uniform float uFilm; uniform highp sampler2D tZ; uniform vec3 uX, uY, uF, uE; uniform mat4 uInv, uPV; uniform vec3 uStar; uniform vec4 uGlow[4]; uniform vec3 uGlowC[4];
        ${airGLSL}
        void main(){ vec4 q = uInv * vec4(vN, 1.0, 1.0); vec3 d = normalize(q.xyz / q.w - cameraPosition); float f = dot(d, uF); vec2 u = vec2(dot(d, uX), dot(d, uY)) / f * .5 + .5; vec2 uc = clamp(u, .001, .999); float off = smoothstep(0.0, .12, length(u - uc));
          vec3 s = texture2D(tC, uc).rgb; if (uFilm > 0.0) s = mix(s, texture2D(tFilm, uc).rgb, uFilm); vec3 c = 4.0 * s * s; vec2 z = texture2D(tZ, uc).rg; float v = (z.r * 65280.0 + z.g * 255.0) / 65535.0; bool sky = v > .999; float far = 10.0 * pow(100.0, v); vec3 w = uE + d / f * (sky ? 900.0 : far);
          #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
          if (!sky && far < 70.0) { vec4 sc = directionalShadowMatrix[0] * vec4(w + directionalLights[0].direction * 0.0 + vec3(0.0, .05, 0.0), 1.0); DirectionalLightShadow L = directionalLightShadows[0]; float lit = getShadow(directionalShadowMap[0], L.shadowMapSize, 1.0, L.shadowBias, L.shadowRadius, sc); c *= mix(texture2D(tS, uc).r, 1.0, lit); }
          #endif
          for (int i = 0; i < 4; i++) { vec3 g = uGlow[i].xyz - w; c += min(s * .9, vec3(.7)) * uGlowC[i] * uGlow[i].w / (dot(g, g) + 2.0); }
          if (!sky) c *= uStar; c = air(c, w) * (1.0 - .8 * off); gl_FragColor = vec4(c, 1.0); vec4 cp = uPV * vec4(w, 1.0); gl_FragDepth = sky ? 1.0 : clamp(cp.z / cp.w * .5 + .5, 0.0, 1.0); }` });
    const o = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat); o.frustumCulled = false; o.receiveShadow = true; o.renderOrder = -5; o.onBeforeRender = (_r, _s, cam) => { const u = this.mat.uniforms, C = cam as THREE.PerspectiveCamera; u.uPV.value.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse); u.uInv.value.copy(u.uPV.value).invert(); }; this.group.add(o);
    // the houses and covers of the picture still throw their shade on living men
    const none = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }), box = (x: number, y: number, zz: number, a: number, b: number, d: number) => { const m = new THREE.Mesh(new THREE.BoxGeometry(a, b, d), none); m.position.set(x, y, zz); m.castShadow = true; m.renderOrder = -6; this.group.add(m); };
    for (const [x, zz, a, d, b, roof] of info.shade) { box(x, b / 2, zz, a, b, d); box(x, b + roof / 4, zz, a * .75, roof / 2, d); box(x, b + roof * .7, zz, a * .35, roof * .4, d); }
    const eq = new THREE.DataTexture(new Float32Array(64 * 32 * 4), 64, 32, THREE.RGBAFormat, THREE.FloatType), px = eq.image.data as Float32Array; for (let j = 0; j < 32; j++) for (let i = 0; i < 64; i++) { const a = ((31 - j) * 64 + i) * 4, b = (j * 64 + i) * 3; for (let n = 0; n < 3; n++) px[a + n] = info.sky[b + n]; px[a + 3] = 1; } eq.mapping = THREE.EquirectangularReflectionMapping; eq.minFilter = eq.magFilter = THREE.LinearFilter; eq.needsUpdate = true; const pm = new THREE.PMREMGenerator(r); this.env = pm.fromEquirectangular(eq).texture; pm.dispose(); eq.dispose();
  }
  /** seen again from its own spot, after a film has looked at it from elsewhere (walkout.ts) */ aim() { const i = this.info, p = new THREE.PerspectiveCamera(i.fov, i.asp, 1, 1000), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), h = Math.tan(i.fov * Math.PI / 360), u = this.mat.uniforms; p.position.copy(this.eye); p.lookAt(this.look); p.updateMatrixWorld(); p.matrixWorld.extractBasis(X, Y, Z); u.uX.value = X.divideScalar(h * i.asp); u.uY.value = Y.divideScalar(h); u.uF.value = Z.negate(); u.uE.value = this.eye; }
  /** the air between you and things, as the place was meant to have it */ air() { AIR.uAirSun.value.copy(this.sun); const i = this.info; AIR.uAirD.value.set(i.airD ?? .0035, .045, 0, 7); AIR.uAirCool.value.setRGB(...(i.airC ?? [.34, .42, .54]) as [number, number, number]); AIR.uAirWarm.value.setRGB(...(i.airW ?? [2.0, 1.1, .52]) as [number, number, number]); }
  /** a star shell over a night place: 0 dark, 1 burning */ star(k: number) { if (this.info.sunE > 2) k *= .22; this.mat.uniforms.uStar.value.setRGB(1 + 6 * k, 1 + 5.2 * k, 1 + 3.6 * k); }
  /** the same place at the end of the day */ dusk() { this.mat.uniforms.uStar.value.setRGB(.92, .66, .52); }
  /** gives the pictures back to the phone */ drop() { for (const k of ['tC', 'tZ', 'tS']) (this.mat.uniforms[k].value as THREE.Texture).dispose(); this.mat.dispose(); this.env.dispose(); this.group.removeFromParent(); }
  /** a place that grows (the town): lays each prize over the empty square by its depth, and its shade on the ground beside it. Returns the finished pictures; put() shows them */
  async lay(keys: string[], dir = 'next/plate/'): Promise<THREE.Texture[]> {
    const sets = this.info.sets ?? {}, pic = (src: string) => new Promise<HTMLImageElement>((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; }), open = (i: HTMLImageElement) => { const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d', { willReadFrequently: true })!; g.drawImage(i, 0, 0); return { c, g, d: g.getImageData(0, 0, i.width, i.height) }; };
    const [C, Z, S] = (await Promise.all(['', '_z', '_s'].map((n) => pic(dir + this.name + n + '.webp')))).map(open), w = C.c.width, sw = S.c.width, sh = S.c.height, base = C.d.data.slice();
    for (const k of keys) { const b = sets[k]; if (!b) continue; const [A, Q] = (await Promise.all(['', '_z'].map((n) => pic(dir + (this.name === 'town' ? 't_' : 'tw_') + k + n + '.webp')))).map(open), a = A.d.data, q = Q.d.data, c = C.d.data, z = Z.d.data; for (let y = 0; y < b[3]; y++) for (let x = 0; x < b[2]; x++) { const i = (y * b[2] + x) * 4, kind = q[i + 2]; if (kind < 64) continue; const j = ((y + b[1]) * w + x + b[0]) * 4;
      if (kind < 192) { for (let n = 0; n < 3; n++) c[j + n] = Math.min(255, c[j + n] * Math.min(1.15, a[i + n] / Math.max(1, base[j + n]))); } else if (q[i] * 256 + q[i + 1] < z[j] * 256 + z[j + 1]) { for (let n = 0; n < 3; n++) c[j + n] = a[i + n]; z[j] = q[i]; z[j + 1] = q[i + 1]; const e = (Math.min(sh - 1, (y + b[1]) * sh / C.c.height | 0) * sw + Math.min(sw - 1, (x + b[0]) * sw / w | 0)) * 4; S.d.data[e] = 255; } } }
    return [C, Z, S].map((o, i) => { o.g.putImageData(o.d, 0, 0); const t = new THREE.CanvasTexture(o.c); t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = i === 1 ? THREE.NearestFilter : THREE.LinearFilter; return t; });
  }
  put(t: THREE.Texture[]) { ['tC', 'tZ', 'tS'].forEach((k, i) => { const u = this.mat.uniforms[k]; (u.value as THREE.Texture).dispose(); u.value = t[i]; }); }
  /** a flash lights the stones round it */ glow(i: number, p: THREE.Vector3, k: number, c: THREE.Color) { (this.mat.uniforms.uGlow.value as THREE.Vector4[])[i].set(p.x, p.y, p.z, k); (this.mat.uniforms.uGlowC.value as THREE.Color[])[i].copy(c); }
}
/** a weapon with its painted wear (lab/gunfights/place/bake.py), muzzle along +z like the drawn ones */
export async function arm(k: 'mg' | 'gun' | 'cart', dir = 'next/plate/'): Promise<THREE.Group> {
  const [g, map] = await Promise.all([new GLTFLoader().loadAsync(dir + 'w_' + k + '.glb'), new THREE.TextureLoader().loadAsync(dir + 'w_' + k + '.webp')]); map.colorSpace = THREE.SRGBColorSpace; map.flipY = false; map.anisotropy = 4; const o = new THREE.Group(); o.add(g.scene); g.scene.rotation.y = Math.PI;
  g.scene.traverse((n) => { const m = n as THREE.Mesh; if (!m.isMesh) return; const metal = (m.material as THREE.Material).name === 'metal'; m.material = new THREE.MeshStandardMaterial({ map, color: k === 'cart' ? new THREE.Color(1.5, 1.4, 1.3) : new THREE.Color(2.1, 2.0, 1.6), metalness: metal ? .85 : 0, roughness: metal ? .38 : .62 }); hookAir(m.material); m.castShadow = m.receiveShadow = true; }); return o;
}

/** the things your people build: vertex colours say what a part is (brown wood, pale cloth and sacks, grey iron), the pictures give it grain and weave */
export function clad(dir = 'next/plate/'): THREE.MeshStandardMaterial {
  const tex = (n: string) => { const t = new THREE.TextureLoader().load(dir + n + '.webp'); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.NoColorSpace; t.anisotropy = 4; return t; }, m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .9, metalness: 0 }), u = { tW: { value: tex('k_wood') }, tK: { value: tex('k_cloth') } };
  hookAir(m); const air = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { air.call(m, s, r); Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOb, vOc;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOb = position; vOc = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vOb, vOc; uniform sampler2D tW, tK; float kIron, kCloth;').replace('#include <color_fragment>', `#include <color_fragment>
      vec3 kc = diffuseColor.rgb; float hi = max(kc.r, max(kc.g, kc.b)), lo = min(kc.r, min(kc.g, kc.b)); kCloth = smoothstep(.22, .34, lo); kIron = (1.0 - kCloth) * (1.0 - smoothstep(.22, .4, (hi - lo) / max(hi, .001))); vec3 an = pow(abs(normalize(vOc)), vec3(6.0)); an /= an.x + an.y + an.z;
      vec3 td = mix(texture2D(tW, vOb.zy / 1.1).rgb * an.x + texture2D(tW, vOb.xz / 1.1).rgb * an.y + texture2D(tW, vOb.xy / 1.1).rgb * an.z, texture2D(tK, vOb.zy / .55).rgb * an.x + texture2D(tK, vOb.xz / .55).rgb * an.y + texture2D(tK, vOb.xy / .55).rgb * an.z, max(kCloth, kIron));
      float low = smoothstep(.75, .0, vOb.y) * .4; diffuseColor.rgb *= mix(1.0, td.r * 2.0, .9 - .5 * kIron) * mix(vec3(1.0), vec3(.62, .52, .40), low); diffuseColor.rgb *= mix(.8, .95, kCloth);`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, .42 + .3 * td.r, kIron);').replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor = .75 * kIron;')
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n{ vec2 nd = td.gb - .5; vec3 a = normalize(cross(vec3(0.0, 1.0, .01), normal)), b = cross(normal, a); normal = normalize(normal + (a * nd.x + b * nd.y) * mix(1.1, .25, kIron)); }'); }; const key = m.customProgramCacheKey?.() ?? ''; m.customProgramCacheKey = () => key + 'clad'; return m;
}
