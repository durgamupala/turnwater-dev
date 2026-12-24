import * as THREE from 'three';
import { AIR, airGLSL } from '../next/cine';
import { Plate } from '../next/gunplate';
/* The street painted from several stands, and the way between them. At a stand you see its picture (Plate). On the way the two pictures you are between are stood up in space by their own depth
   and seen from where you are; where one cannot know what lies behind a corner, the other does. So you go up a painted street without a cut and without a film. */
const NX = 150, NY = 218;
export class Street {
  group = new THREE.Group(); private grid = new THREE.PlaneGeometry(2, 2, NX, NY); private mesh: THREE.Mesh[] = []; private was = -1;
  static async load(names: string[], r: THREE.WebGLRenderer, dir: string, stands: number[]) { return new Street(await Promise.all(names.map((n) => Plate.load(n, r, dir))), stands); }
  constructor(public plates: Plate[], private stands: number[]) {
    plates.forEach((p, i) => { this.group.add(p.group); /* the houses throw their shade once, on the way too */ p.group.children.forEach((o, k) => { if (k && i) o.visible = false; }); });
    this.mesh = plates.map((p, i) => { const f = p.info, eye = p.eye, q = new THREE.PerspectiveCamera(f.fov, f.asp, 1, 1000), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), h = Math.tan(f.fov * Math.PI / 360); q.position.copy(eye); q.lookAt(p.look); q.updateMatrixWorld(); q.matrixWorld.extractBasis(X, Y, Z); const u = p.mat.uniforms;
      const m = new THREE.Mesh(this.grid, new THREE.ShaderMaterial({ lights: true, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...AIR, tC: u.tC, tZ: u.tZ, tS: u.tS, uX: { value: X.multiplyScalar(h * f.asp) }, uY: { value: Y.multiplyScalar(h) }, uF: { value: Z.negate() }, uE: { value: eye }, uGo: { value: 0 }, uBack: { value: 0 } },
        vertexShader: /* glsl */ `varying vec2 vU; varying vec3 vW; uniform highp sampler2D tZ; uniform vec3 uX, uY, uF, uE; uniform float uGo;
          void main(){ vU = position.xy * .5 + .5; vec2 z = texture2D(tZ, clamp(vU, .0005, .9995)).rg; float v = (z.r * 65280.0 + z.g * 255.0) / 65535.0, far = v > .999 ? 880.0 : 10.0 * pow(100.0, v); vW = uE + (uF + uX * position.x + uY * position.y) * far; if (v <= .999) vW.z += uGo; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }`,
        fragmentShader: /* glsl */ `#include <common>
          #include <packing>
          #include <lights_pars_begin>
          #include <shadowmap_pars_fragment>
          uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ]; varying vec2 vU; varying vec3 vW; uniform sampler2D tC, tS; uniform highp sampler2D tZ; uniform float uBack; ${airGLSL}
          float dep(vec2 u){ vec2 z = texture2D(tZ, u).rg; return (z.r * 65280.0 + z.g * 255.0) / 65535.0; }
          void main(){ vec3 s = texture2D(tC, vU).rgb, c = 4.0 * s * s; vec2 e = vec2(${(1 / NX).toFixed(5)}, ${(1 / NY).toFixed(5)}); float v = dep(vU), a = dep(vU + vec2(e.x, 0.0)), b = dep(vU - vec2(e.x, 0.0)), f = dep(vU + vec2(0.0, e.y)), g = dep(vU - vec2(0.0, e.y)), hi = max(v, max(max(a, b), max(f, g))), lo = min(v, min(min(a, b), min(f, g)));
            bool sky = v > .999;
            #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
            if (!sky && -vW.z < 70.0) { vec4 sc = directionalShadowMatrix[0] * vec4(vW + vec3(0.0, .05, 0.0), 1.0); DirectionalLightShadow L = directionalLightShadows[0]; c *= mix(texture2D(tS, vU).r, 1.0, getShadow(directionalShadowMap[0], L.shadowMapSize, 1.0, L.shadowBias, L.shadowRadius, sc)); }
            #endif
            gl_FragColor = vec4(air(c, vW), 1.0);
            /* a stretched corner lies behind everything that is really there */ float edge = step(.05, hi - lo); gl_FragDepth = sky ? 1.0 : min(.99998, mix(gl_FragCoord.z + uBack, .9999 + uBack * .01, edge)); }` })); m.frustumCulled = false; m.receiveShadow = true; m.renderOrder = -5; m.visible = false; m.material.depthFunc = THREE.LessEqualDepth; void i; this.group.add(m); return m; });
  }
  get first() { return this.plates[0]; }
  /** you stand `pos` metres up the street */ at(pos: number) { const s = this.stands; let i = 0; while (i < s.length - 1 && s[i + 1] <= pos + 1e-4) i++; const rest = Math.abs(pos - s[i]) < 1e-4;
    this.plates.forEach((p, k) => { p.group.children[0].visible = rest && k === i; }); this.mesh.forEach((m, k) => { m.visible = !rest && (k === i || k === i + 1); if (m.visible) { const u = (m.material as THREE.ShaderMaterial).uniforms; u.uGo.value = pos - s[k]; u.uBack.value = k === i ? .0024 : 0; } });
    // the phone keeps the pictures it needs now and next
    if (rest && i !== this.was) { this.was = i; this.plates.forEach((p, k) => { if (k !== i && k !== i + 1) for (const t of ['tC', 'tZ', 'tS']) (p.mat.uniforms[t].value as THREE.Texture).dispose(); }); } }
}
