import * as THREE from 'three';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
/* A building whose sky light, bounced light and lamps are baked, and whose sun is the page's own. Walls and floors share one stack of
   tiled pictures (the layer number rides in the vertex colour's alpha), all loose things share one picture. So a whole floor is two draws.
   The baked light replaces what the sky picture (scene.environment) would add; its mirror light stays, dimmed where the room is dark. */
export interface Room { root: THREE.Group; /** how bright the baked light is indoors and out, and its colour (evening) */ inside: { value: number }; outside: { value: number }; tint: { value: THREE.Color } }
const GL = /* glsl */ `
  uniform sampler2D uLight; uniform float uTop, uGain, uLift, uCurve; uniform vec3 uTint; varying vec2 vLight;
  vec3 baked() { vec3 l = texture2D(uLight, vLight).rgb; l = pow(l, vec3(uCurve)) * uTop + vec3(0.006, 0.0063, 0.007) * step(uLift, 0.99); float k = max(max(l.r, l.g), l.b) + 1e-5; return l * (pow(k, uLift) / k) * uGain * uTint; }`;
const BUMP = /* glsl */ `
  vec3 dp1 = dFdx(-vViewPosition), dp2 = dFdy(-vViewPosition); vec2 du1 = dFdx(vPic), du2 = dFdy(vPic); vec3 q2 = cross(dp2, normal), q1 = cross(normal, dp1);
  vec3 T = q2 * du1.x + q1 * du2.x, B = q2 * du1.y + q1 * du2.y; float im = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-12)); vec2 nm = nr.xy * 2.0 - 1.0; nm.y *= FLIP;
  normal = normalize(T * im * nm.x + B * im * nm.y + normal * sqrt(max(0.05, 1.0 - dot(nm, nm))));`;
function lit(kind: 'shell' | 'thing', col: THREE.Texture, nr: THREE.Texture, light: THREE.Texture, u: Record<string, THREE.IUniform>): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ vertexColors: kind === 'shell', roughness: 1, side: kind === 'thing' ? THREE.DoubleSide : THREE.FrontSide, shadowSide: THREE.DoubleSide }), a = kind === 'shell';
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uCol: { value: col }, uNr: { value: nr }, uLight: { value: light } }, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec2 uv1; varying vec2 vPic, vLight; ${a ? 'flat varying float vLay, vMet;' : ''}`).replace('#include <uv_vertex>', `#include <uv_vertex>\nvPic = uv; vLight = uv1; ${a ? 'vLay = floor(color.a * 255.0 + 0.5); vMet = step(63.5, vLay); vLay -= 64.0 * vMet;' : ''}`);
    const S = (n: string) => a ? `texture(${n}, vec3(vPic, vLay))` : `texture2D(${n}, vPic)`;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec2 vPic; ${a ? 'flat varying float vLay, vMet; precision highp sampler2DArray; uniform sampler2DArray uCol, uNr;' : 'uniform sampler2D uCol, uNr;'}\n${GL}`)
      .replace('#include <map_fragment>', `diffuseColor.rgb *= ${S('uCol')}.rgb; vec3 nr = ${S('uNr')}.rgb; vec3 bk = baked();`)
      .replace('#include <color_fragment>', a ? 'vec3 vc = vColor.rgb; diffuseColor.rgb *= pow(vc, vec3(2.2));' : '')
      .replace('#include <roughnessmap_fragment>', a ? 'float roughnessFactor = clamp(nr.b * (1.0 - 0.4 * vMet), 0.2, 1.0);' : 'float roughnessFactor = clamp(nr.b, 0.2, 1.0);')
      .replace('#include <metalnessmap_fragment>', a ? 'float metalnessFactor = vMet;' : 'float metalnessFactor = 0.0;')
      .replace('#include <normal_fragment_maps>', BUMP.replace('FLIP', '-1.0'))
      .replace('#include <lights_fragment_maps>', `irradiance += bk * PI;
        #if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)
          radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness) * min(1.0, dot(bk, vec3(0.5)));
        #endif`);
  };
  m.customProgramCacheKey = () => 'litroom_' + kind; return m;
}
/** window glass: clear when you look straight at it, a mirror of sky and street at a slant, a little dust toward the corners */
function pane(tint: { value: THREE.Color }): THREE.Material {
  const m = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  m.onBeforeCompile = (s) => {
    s.uniforms.uTint = tint;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt, vN;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = (modelMatrix * vec4(position, 1.0)).xyz; vN = mat3(modelMatrix) * normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vAt, vN; uniform vec3 uTint;
      float sm(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(12.99, 78.23)), dot(i + vec2(1, 0), vec2(12.99, 78.23)), dot(i + vec2(0, 1), vec2(12.99, 78.23)), dot(i + 1.0, vec2(12.99, 78.23)))) * 43758.5); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }`)
      .replace('#include <color_fragment>', `vec3 dv = normalize(vAt - cameraPosition), wn = normalize(vN); vec2 q = vec2(dot(vAt.xz, vec2(0.8, 0.6)), vAt.y); wn = normalize(wn + 0.05 * (vec3(sm(q * 2.3), sm(q * 2.3 + 7.0), sm(q * 2.3 + 13.0)) - 0.5));   // old glass is never quite flat
      vec3 rf = reflect(dv, wn); float fr = 0.05 + 0.95 * pow(1.0 - abs(dot(dv, wn)), 5.0), roofs = 0.10 + 0.22 * floor(3.0 * sm(rf.xz * 5.0 / (abs(rf.x) + abs(rf.z)))) / 3.0;
      vec3 far = mix(vec3(0.16, 0.14, 0.12), mix(vec3(0.74, 0.76, 0.78), vec3(0.38, 0.52, 0.72), clamp(rf.y * 1.4, 0.0, 1.0)), smoothstep(roofs - 0.03, roofs + 0.05, rf.y));
      float dirt = 0.05 * sm(q * 6.0) * sm(q * 1.7) + 0.03; float mir = gl_FrontFacing ? fr * 1.5 + 0.13 : fr * 0.4; if (!gl_FrontFacing) far = vec3(0.30, 0.27, 0.23); diffuseColor = vec4(mix(vec3(0.42, 0.41, 0.38), far, mir / (mir + dirt)) * uTint, clamp(mir + dirt, 0.0, 0.9));`);
  };
  m.customProgramCacheKey = () => 'litroom_pane'; return m;
}
export async function loadRoom(dir: string, name: string, gl: GLTFLoader, kt: KTX2Loader): Promise<Room> {
  const J = await (await fetch(dir + 'room.json')).json() as { light: Record<string, number>; groups: string[]; curve?: number }, tl = new THREE.TextureLoader();
  const K = async (f: string, srgb: boolean) => { const t = await kt.loadAsync(dir + f); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = f.startsWith('tiles') ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.anisotropy = 4; t.needsUpdate = true; return t; };
  const L = async (f: string) => { const t = await tl.loadAsync(dir + f); t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; return t; };
  const [g, tc, tn, oc, on, dust, ...ls] = await Promise.all([gl.loadAsync(dir + name + '.glb'), K('tiles_col.ktx2', true), K('tiles_nr.ktx2', false), K('thing_col.ktx2', true), K('thing_nr.ktx2', false), L('dust.webp'), ...J.groups.map((x) => L(`light_${x}.webp`))]);
  const inside = { value: 1 }, outside = { value: 1 }, tint = { value: new THREE.Color(1, 1, 1) }, mats: Record<string, THREE.Material> = {};
  J.groups.forEach((x, i) => { const out = x === 'outside', u = { uTop: { value: J.light[x] }, uCurve: { value: J.curve ?? 2 }, uGain: out ? outside : inside, uLift: { value: out ? 1 : 0.64 }, uTint: tint }; mats['shell_' + x] = lit('shell', tc, tn, ls[i], u); mats['thing_' + x] = lit('thing', oc, on, ls[i], u); });
  mats.glass = pane(tint);
  dust.colorSpace = THREE.SRGBColorSpace; mats.dust = new THREE.MeshLambertMaterial({ map: dust, transparent: true, depthWrite: false, opacity: 0.8, polygonOffset: true, polygonOffsetFactor: -2 });
  g.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const n = (m.material as THREE.Material).name; if (mats[n]) m.material = mats[n]; const see = n === 'glass' || n === 'dust'; m.castShadow = !see; m.receiveShadow = !see; if (n === 'col') m.visible = false; });
  // a door that belongs to a wagon moves with it; what the story shows later starts hidden
  g.scene.updateMatrixWorld(true); const own: [THREE.Object3D, THREE.Object3D][] = [];
  g.scene.traverse((o) => { const t = o.userData.tw, w = (typeof t === 'string' ? JSON.parse(t) : t) as { parent?: string; hidden?: number } | undefined; if (!w) return; const p = w.parent && g.scene.getObjectByName(w.parent); if (p) own.push([p, o]); if (w.hidden) o.visible = false; });
  for (const [p, o] of own) p.attach(o);
  return { root: g.scene, inside, outside, tint };
}
