import * as THREE from 'three';
import type { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

/* The walkable street's baked pieces (tools/game/walkstreet). A piece is one mesh and one draw. Its colour is
     tint (own picture: colour, dirt, streaks) x photo (one stack of tiled photos for the whole street, each over its own average)
   and its light is baked in two parts: `light` = the sky and all that walls and ground throw back, and `sun` = how much of the sun
   arrives. The sun itself is the page's own DirectionalLight, so stones catch it as you walk, and its shadows of moving people still count. */
const ROUGH = [0.7, 0.88, 0.95, 0.93, 0.93, 0.9, 0.82, 0.8, 0.82, 0.6, 0.85, 0.85, 0.78, 0.16, 0.96, 0.62, 0.55];           // one a photo, as in LAYERS of kit.py
const DEPTH = [0, 0.016, 0.014, 0.012, 0.008, 0.02, 0.05, 0.05, 0.05, 0.03, 0.012, 0.01, 0.045, 0.008, 0.03, 0.03, 0.004];   // metres from its lowest to its highest point
const TILE = [1, 2.6, 3, 3.6, 3.6, 2.2, 2.4, 2.6, 2.2, 3, 1.4, 1.6, 2.7, 1.02, 2, 0.88, 1.2];                                  // metres a tile
const list = (a: number[]) => `float[${a.length}](${a.map((x) => x.toFixed(3)).join(',')})`;
interface Info { light: number }

export class Baked {
  private detail: Promise<THREE.Texture> | null = null; pieces = new Map<string, THREE.Mesh>();
  constructor(private gltf: GLTFLoader, private ktx: KTX2Loader, private dir = 'street/', /** how strongly the light from all round counts; 1 = as in nature, more = what an eye used to shade would see */ public gain = { value: 2.4 }) { }
  /** the hour: `sky` colours the light from all round, `noon` = 1 while the sun stands where it was baked, `lamps` = light behind some windows */ hour = { sky: { value: new THREE.Color(1, 1, 1) }, noon: { value: 1 }, lamps: { value: 0 } };
  /** one piece, standing where the page puts it: at (S0, Y, WC) of town.ts */
  async load(name: string): Promise<THREE.Mesh> {
    this.detail ??= this.ktx.loadAsync(this.dir + 'detail.ktx2').then((t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; });
    const [g, light, tint, info, detail] = await Promise.all([this.gltf.loadAsync(`${this.dir}${name}.glb`), this.ktx.loadAsync(`${this.dir}${name}_light.ktx2`), this.ktx.loadAsync(`${this.dir}${name}_tint.ktx2`), fetch(`${this.dir}${name}.json`).then((r) => r.json() as Promise<Info>), this.detail]);
    let o: THREE.Mesh | null = null; g.scene.traverse((q) => { if ((q as THREE.Mesh).isMesh) o = q as THREE.Mesh; }); const m = o! as THREE.Mesh; for (const t of [light, tint]) t.anisotropy = 4;
    m.material = this.material(detail, light, tint, info.light); m.receiveShadow = m.castShadow = true; m.removeFromParent(); m.name = name; this.pieces.set(name, m); return m;
  }
  /** the same walls in another light, for example the street without the bakery */
  relight(name: string, light: THREE.Texture, scale: number, gone = true) { const m = this.pieces.get(name)!, u = (m.material as THREE.Material).userData.u as Record<string, THREE.IUniform>; u.tLight.value = light; u.uScale.value = scale; u.uGone.value = gone && m.geometry.hasAttribute('_litgone') ? 1 : 0; }
  /** the church clock's two hands, to be placed like a piece: at (S0, Y, WC). set(hours) turns them, 10.5 = half past ten */
  hands(): { group: THREE.Group; set: (hours: number) => void } {
    const group = new THREE.Group(), ink = new THREE.MeshStandardMaterial({ color: 0x0b0b0c, roughness: 0.6 }), hand = (long: number, wide: number, out: number) => { const g = new THREE.Shape([[-wide * 0.45, -long * 0.2], [wide * 0.45, -long * 0.2], [wide * 0.5, long * 0.7], [wide * 0.12, long], [-wide * 0.12, long], [-wide * 0.5, long * 0.7]].map(([x, y]) => new THREE.Vector2(x, y))), m = new THREE.Mesh(new THREE.ExtrudeGeometry(g, { depth: 0.03, bevelEnabled: false }).rotateY(-Math.PI / 2), ink); m.position.set(74.7 - out, 15.5, 3.7); m.castShadow = true; group.add(m); return m; };
    const h = hand(0.66, 0.13, 0), m = hand(0.98, 0.09, 0.035), set = (t: number) => { h.rotation.x = (t / 12) * 2 * Math.PI; m.rotation.x = t * 2 * Math.PI; }; set(10); return { group, set };
  }
  private material(detail: THREE.Texture, light: THREE.Texture, tint: THREE.Texture, scale: number) {
    const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }), u: Record<string, THREE.IUniform> = { tDetail: { value: detail }, tLight: { value: light }, tTint: { value: tint }, uScale: { value: scale }, uGain: this.gain, uGone: { value: 0 }, uSky: this.hour.sky, uNoon: this.hour.noon, uLamps: this.hour.lamps }; m.userData.u = u; m.customProgramCacheKey = () => 'baked';
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, u);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float _layer; attribute vec2 uv1; attribute vec4 _tint, _lit, _litgone; uniform float uGone; varying vec4 vB, vTint, vLit; varying vec3 vStand; flat varying float vLay;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvB = vec4(uv, uv1); vStand = position; vLay = _layer; vTint = _tint; vLit = uGone > 0.5 ? _litgone : _lit;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
precision highp sampler2DArray; uniform sampler2DArray tDetail; uniform sampler2D tLight, tTint; uniform float uScale, uGain, uNoon, uLamps; uniform vec3 uSky; varying vec4 vB, vTint, vLit; varying vec3 vStand; flat varying float vLay; vec4 bL; float bSun; bool pane;
const float ROUGH[${ROUGH.length}] = ${list(ROUGH)}; const float DEEP[${DEPTH.length}] = ${list(DEPTH)}; const float TILE[${TILE.length}] = ${list(TILE)};
float dice(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
// broken plaster would show its picture again and again on a big wall: slow noise picks another place of the photo every metre or two, and the two places melt together at the border
vec2 jump(float i) { return fract(sin(i * vec2(12.9898, 78.233)) * 437.585); }`)
        .replace('#include <map_fragment>', `int lay = int(vLay + 0.5); vec2 off = vec2(0.0); vec4 dt; if (lay >= 2 && lay <= 4) { vec2 p = vB.xy * 0.8, c = floor(p), f = fract(p); f *= f * (3.0 - 2.0 * f); float k = mix(mix(dice(c), dice(c + vec2(1, 0)), f.x), mix(dice(c + vec2(0, 1)), dice(c + 1.0), f.x), f.y) * 6.0, i = floor(k); vec2 a = jump(i), b = jump(i + 1.0), gx = dFdx(vB.xy), gy = dFdy(vB.xy); vec4 A = textureGrad(tDetail, vec3(vB.xy + a, vLay), gx, gy), B = textureGrad(tDetail, vec3(vB.xy + b, vLay), gx, gy); float w = smoothstep(0.3, 0.7, k - i + 0.5 * (B.a - A.a)); dt = mix(A, B, w); off = w < 0.5 ? a : b; } else dt = texture(tDetail, vec3(vB.xy, vLay));
bool strip = vTint.a > 0.5; bL = strip ? vLit : texture2D(tLight, vB.zw); bL.rgb *= bL.rgb * uScale; bSun = mix(1.0, bL.a, uNoon); bL.rgb *= uSky;
diffuseColor.rgb = pow(strip ? vTint.rgb : texture2D(tTint, vB.zw).rgb, vec3(2.2)); pane = lay == 0 && diffuseColor.b < 0.05 && diffuseColor.b > 1.3 * diffuseColor.r; /* smooth, nearly black and a little blue: a window */ diffuseColor.rgb *= dt.rgb * dt.rgb * 4.0;`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(ROUGH[lay] + (0.5 - dt.a) * 0.12 + (lay == 13 ? smoothstep(0.55, 0.8, dt.a) * 0.5 : 0.0), 0.05, 1.0); if (pane) roughnessFactor = 0.09;')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nif (uLamps > 0.0) { if (lay == 13) totalEmissiveRadiance += vec3(1.0, 0.45, 0.14) * uLamps * 0.1 * dt.rgb; if (pane) { vec3 c = floor((vStand + vec3(0.0, 0.4, 0.0)) / vec3(2.05, 3.0, 9.0)); float r = fract(sin(dot(c, vec3(12.9898, 78.233, 37.7))) * 43758.5453); totalEmissiveRadiance += vec3(1.0, 0.5, 0.17) * uLamps * step(0.55, r) * (0.45 + 0.55 * fract(r * 7.0)) * (0.75 + 0.25 * smoothstep(2.6, 0.4, mod(vStand.y + 0.4, 3.0))); } }')
        // the photo's own relief, from its height: how it rises to the right and upward on the screen, turned into a leaning of the wall
        .replace('#include <normal_fragment_maps>', `{ vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition), n0 = normal; vec2 ax = dFdx(vB.xy), ay = dFdy(vB.xy); float px = max(length(ax), length(ay)), e = max(px, 1.0 / 1024.0) * 0.75; vec2 q = vB.xy + off; vec2 k = vec2(texture(tDetail, vec3(q + vec2(e, 0.0), vLay)).a - texture(tDetail, vec3(q - vec2(e, 0.0), vLay)).a, texture(tDetail, vec3(q + vec2(0.0, e), vLay)).a - texture(tDetail, vec3(q - vec2(0.0, e), vLay)).a) * (DEEP[lay] / (2.0 * e));
  vec2 dh = vec2(dot(k, ax), dot(k, ay)); vec3 r1 = cross(sy, n0), r2 = cross(n0, sx); float det = dot(sx, r1) * (gl_FrontFacing ? 1.0 : -1.0); vec3 gr = sign(det) * (dh.x * r1 + dh.y * r2); normal = normalize(abs(det) * n0 - gr); }`)
        .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replaceAll('RE_Direct( directLight', 'directLight.color *= bSun; RE_Direct( directLight'))
        // light from all round is the baked one; only its shine still comes from the sky, less of it in dark corners
        .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
irradiance = bL.rgb * uGain * PI; { float open = clamp(dot(bL.rgb, vec3(0.33)) / (uScale * 0.35), 0.0, 1.0); radiance *= pane ? 0.35 + 0.65 * open : open; } iblIrradiance = vec3(0.0);`);
    };
    return m;
  }
}
