import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { AIR, airGLSL, hookAir } from './cine';

/* A place painted once by a slow, exact light (lab/gunfights/place/) and seen from the one spot the camera stands on. The picture carries its depth, so men walk behind
   the barrels in it, and how much of its light is sun, so their shadows fall on it. Everything that moves is still drawn live, lit by the same sun and sky. */
interface Info { sun: [number, number, number]; ey: number; ez: number; ly: number; lz: number; fov: number; asp: number; sunE: number; sky: number[]; /** x, z, width, depth, height, height of the roof */ shade: number[][]; cov: number[][] }
export class Plate {
  group = new THREE.Group(); sun: THREE.Vector3; eye: THREE.Vector3; look: THREE.Vector3; env: THREE.Texture; mat: THREE.ShaderMaterial;
  static async load(name: string, r: THREE.WebGLRenderer, dir = 'next/plate/') {
    const tl = new THREE.TextureLoader(), one = async (n: string, f: THREE.MagnificationTextureFilter) => { const t = await tl.loadAsync(dir + name + n + '.webp'); t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = f; return t; };
    const [info, c, z, s] = await Promise.all([fetch(dir + name + '.json').then((q) => q.json() as Promise<Info>), one('', THREE.LinearFilter), one('_z', THREE.NearestFilter), one('_s', THREE.LinearFilter)]); return new Plate(info, c, z, s, r);
  }
  constructor(public info: Info, c: THREE.Texture, z: THREE.Texture, k: THREE.Texture, r: THREE.WebGLRenderer) {
    this.sun = new THREE.Vector3(...info.sun).normalize(); this.eye = new THREE.Vector3(0, info.ey, info.ez); this.look = new THREE.Vector3(0, info.ly, info.lz); const p = new THREE.PerspectiveCamera(info.fov, info.asp, 1, 1000); p.position.copy(this.eye); p.lookAt(this.look); p.updateMatrixWorld();
    const X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(); p.matrixWorld.extractBasis(X, Y, Z); const h = Math.tan(info.fov * Math.PI / 360);
    this.mat = new THREE.ShaderMaterial({ lights: true, depthTest: true, depthWrite: true, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...AIR, tC: { value: c }, tZ: { value: z }, tS: { value: k }, uX: { value: X.divideScalar(h * info.asp) }, uY: { value: Y.divideScalar(h) }, uF: { value: Z.negate() }, uE: { value: this.eye }, uInv: { value: new THREE.Matrix4() }, uPV: { value: new THREE.Matrix4() }, uGlow: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) }, uGlowC: { value: [0, 1, 2, 3].map(() => new THREE.Color()) } },
      vertexShader: 'varying vec2 vN; void main(){ vN = position.xy; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: /* glsl */ `#include <common>
        #include <packing>
        #include <lights_pars_begin>
        #include <shadowmap_pars_fragment>
        uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
        varying vec2 vN; uniform sampler2D tC, tS; uniform highp sampler2D tZ; uniform vec3 uX, uY, uF, uE; uniform mat4 uInv, uPV; uniform vec4 uGlow[4]; uniform vec3 uGlowC[4];
        ${airGLSL}
        void main(){ vec4 q = uInv * vec4(vN, 1.0, 1.0); vec3 d = normalize(q.xyz / q.w - cameraPosition); float f = dot(d, uF); vec2 u = vec2(dot(d, uX), dot(d, uY)) / f * .5 + .5; vec2 uc = clamp(u, .001, .999); float off = smoothstep(0.0, .12, length(u - uc));
          vec3 s = texture2D(tC, uc).rgb, c = 4.0 * s * s; vec2 z = texture2D(tZ, uc).rg; float v = (z.r * 65280.0 + z.g * 255.0) / 65535.0; bool sky = v > .999; float far = 10.0 * pow(100.0, v); vec3 w = uE + d / f * (sky ? 900.0 : far);
          #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
          if (!sky && far < 70.0) { vec4 sc = directionalShadowMatrix[0] * vec4(w + directionalLights[0].direction * 0.0 + vec3(0.0, .05, 0.0), 1.0); DirectionalLightShadow L = directionalLightShadows[0]; float lit = getShadow(directionalShadowMap[0], L.shadowMapSize, 1.0, L.shadowBias, L.shadowRadius, sc); c *= mix(texture2D(tS, uc).r, 1.0, lit); }
          #endif
          for (int i = 0; i < 4; i++) { vec3 g = uGlow[i].xyz - w; c += min(s * .9, vec3(.7)) * uGlowC[i] * uGlow[i].w / (dot(g, g) + 2.0); }
          c = air(c, w) * (1.0 - .8 * off); gl_FragColor = vec4(c, 1.0); vec4 cp = uPV * vec4(w, 1.0); gl_FragDepth = sky ? 1.0 : clamp(cp.z / cp.w * .5 + .5, 0.0, 1.0); }` });
    const o = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat); o.frustumCulled = false; o.receiveShadow = true; o.renderOrder = -5; o.onBeforeRender = (_r, _s, cam) => { const u = this.mat.uniforms, C = cam as THREE.PerspectiveCamera; u.uPV.value.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse); u.uInv.value.copy(u.uPV.value).invert(); }; this.group.add(o);
    // the houses and covers of the picture still throw their shade on living men
    const none = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }), box = (x: number, y: number, zz: number, a: number, b: number, d: number) => { const m = new THREE.Mesh(new THREE.BoxGeometry(a, b, d), none); m.position.set(x, y, zz); m.castShadow = true; m.renderOrder = -6; this.group.add(m); };
    for (const [x, zz, a, d, b, roof] of info.shade) { box(x, b / 2, zz, a, b, d); box(x, b + roof / 4, zz, a * .75, roof / 2, d); box(x, b + roof * .7, zz, a * .35, roof * .4, d); }
    const eq = new THREE.DataTexture(new Float32Array(64 * 32 * 4), 64, 32, THREE.RGBAFormat, THREE.FloatType), px = eq.image.data as Float32Array; for (let j = 0; j < 32; j++) for (let i = 0; i < 64; i++) { const a = ((31 - j) * 64 + i) * 4, b = (j * 64 + i) * 3; for (let n = 0; n < 3; n++) px[a + n] = info.sky[b + n]; px[a + 3] = 1; } eq.mapping = THREE.EquirectangularReflectionMapping; eq.minFilter = eq.magFilter = THREE.LinearFilter; eq.needsUpdate = true; const pm = new THREE.PMREMGenerator(r); this.env = pm.fromEquirectangular(eq).texture; pm.dispose(); eq.dispose();
  }
  /** the air between you and things, as the place was meant to have it */ air() { AIR.uAirSun.value.copy(this.sun); AIR.uAirD.value.set(.0035, .045, 0, 7); AIR.uAirCool.value.setRGB(.34, .42, .54); AIR.uAirWarm.value.setRGB(2.0, 1.1, .52); }
  /** a flash lights the stones round it */ glow(i: number, p: THREE.Vector3, k: number, c: THREE.Color) { (this.mat.uniforms.uGlow.value as THREE.Vector4[])[i].set(p.x, p.y, p.z, k); (this.mat.uniforms.uGlowC.value as THREE.Color[])[i].copy(c); }
}
/** a weapon with its painted wear (lab/gunfights/place/bake.py), muzzle along +z like the drawn ones */
export async function arm(k: 'mg' | 'gun' | 'cart', dir = 'next/plate/'): Promise<THREE.Group> {
  const [g, map] = await Promise.all([new GLTFLoader().loadAsync(dir + 'w_' + k + '.glb'), new THREE.TextureLoader().loadAsync(dir + 'w_' + k + '.webp')]); map.colorSpace = THREE.SRGBColorSpace; map.flipY = false; map.anisotropy = 4; const o = new THREE.Group(); o.add(g.scene); g.scene.rotation.y = Math.PI;
  g.scene.traverse((n) => { const m = n as THREE.Mesh; if (!m.isMesh) return; const metal = (m.material as THREE.Material).name === 'metal'; m.material = new THREE.MeshStandardMaterial({ map, color: k === 'cart' ? new THREE.Color(1.5, 1.4, 1.3) : new THREE.Color(2.1, 2.0, 1.6), metalness: metal ? .85 : 0, roughness: metal ? .38 : .62 }); hookAir(m.material); m.castShadow = m.receiveShadow = true; }); return o;
}
