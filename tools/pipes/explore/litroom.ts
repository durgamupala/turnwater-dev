import * as THREE from 'three';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
/* A building whose sky light, bounced light and lamps are baked, and whose sun is the page's own. Walls and floors share one stack of
   tiled pictures (the layer number rides in the vertex colour's alpha), all loose things share one picture. So a whole floor is two draws.
   The baked light replaces what the sky picture (scene.environment) would add; its mirror light stays, dimmed where the room is dark. */
export interface Room { root: THREE.Group; /** how bright the baked light is indoors and out, and its colour (evening) */ inside: { value: number }; outside: { value: number }; tint: { value: THREE.Color } }
const GL = /* glsl */ `
  uniform sampler2D uLight; uniform float uTop, uGain, uLift; uniform vec3 uTint; varying vec2 vLight;
  vec3 baked() { vec3 l = texture2D(uLight, vLight).rgb; l = l * l * uTop + vec3(0.006, 0.0063, 0.007) * step(uLift, 0.99); float k = max(max(l.r, l.g), l.b) + 1e-5; return l * (pow(k, uLift) / k) * uGain * uTint; }`;
const BUMP = /* glsl */ `
  vec3 dp1 = dFdx(-vViewPosition), dp2 = dFdy(-vViewPosition); vec2 du1 = dFdx(vPic), du2 = dFdy(vPic); vec3 q2 = cross(dp2, normal), q1 = cross(normal, dp1);
  vec3 T = q2 * du1.x + q1 * du2.x, B = q2 * du1.y + q1 * du2.y; float im = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-12)); vec2 nm = nr.xy * 2.0 - 1.0; nm.y *= FLIP;
  normal = normalize(T * im * nm.x + B * im * nm.y + normal * sqrt(max(0.05, 1.0 - dot(nm, nm))));`;
function lit(kind: 'shell' | 'thing', col: THREE.Texture, nr: THREE.Texture, light: THREE.Texture, u: Record<string, THREE.IUniform>): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ vertexColors: kind === 'shell', roughness: 1, side: kind === 'thing' ? THREE.DoubleSide : THREE.FrontSide, shadowSide: THREE.DoubleSide }), a = kind === 'shell';
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uCol: { value: col }, uNr: { value: nr }, uLight: { value: light } }, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec2 uv1; varying vec2 vPic, vLight; ${a ? 'flat varying float vLay;' : ''}`).replace('#include <uv_vertex>', `#include <uv_vertex>\nvPic = uv; vLight = uv1; ${a ? 'vLay = floor(color.a * 255.0 + 0.5);' : ''}`);
    const S = (n: string) => a ? `texture(${n}, vec3(vPic, vLay))` : `texture2D(${n}, vPic)`;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec2 vPic; ${a ? 'flat varying float vLay; precision highp sampler2DArray; uniform sampler2DArray uCol, uNr;' : 'uniform sampler2D uCol, uNr;'}\n${GL}`)
      .replace('#include <map_fragment>', `diffuseColor.rgb *= ${S('uCol')}.rgb; vec3 nr = ${S('uNr')}.rgb; vec3 bk = baked();`)
      .replace('#include <color_fragment>', a ? 'vec3 vc = vColor.rgb; diffuseColor.rgb *= pow(vc, vec3(2.2));' : '')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(nr.b, 0.2, 1.0);')
      .replace('#include <normal_fragment_maps>', BUMP.replace('FLIP', '-1.0'))
      .replace('#include <lights_fragment_maps>', `irradiance += bk * PI;
        #if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)
          radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness) * min(1.0, dot(bk, vec3(0.5)));
        #endif`);
  };
  m.customProgramCacheKey = () => 'litroom_' + kind; return m;
}
export async function loadRoom(dir: string, name: string, gl: GLTFLoader, kt: KTX2Loader): Promise<Room> {
  const J = await (await fetch(dir + 'room.json')).json() as { light: Record<string, number>; groups: string[] }, tl = new THREE.TextureLoader();
  const K = async (f: string, srgb: boolean) => { const t = await kt.loadAsync(dir + f); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = f.startsWith('tiles') ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.anisotropy = 4; t.needsUpdate = true; return t; };
  const L = async (f: string) => { const t = await tl.loadAsync(dir + f); t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; return t; };
  const [g, tc, tn, oc, on, dust, ...ls] = await Promise.all([gl.loadAsync(dir + name + '.glb'), K('tiles_col.ktx2', true), K('tiles_nr.ktx2', false), K('thing_col.ktx2', true), K('thing_nr.ktx2', false), L('dust.webp'), ...J.groups.map((x) => L(`light_${x}.webp`))]);
  const inside = { value: 1 }, outside = { value: 1 }, tint = { value: new THREE.Color(1, 1, 1) }, mats: Record<string, THREE.Material> = {};
  J.groups.forEach((x, i) => { const out = x === 'outside', u = { uTop: { value: J.light[x] }, uGain: out ? outside : inside, uLift: { value: out ? 1 : 0.64 }, uTint: tint }; mats['shell_' + x] = lit('shell', tc, tn, ls[i], u); mats['thing_' + x] = lit('thing', oc, on, ls[i], u); });
  mats.glass = new THREE.MeshStandardMaterial({ color: 0x9fb0b0, roughness: 0.06, transparent: true, opacity: 0.12, depthWrite: false, side: THREE.DoubleSide });
  dust.colorSpace = THREE.SRGBColorSpace; mats.dust = new THREE.MeshLambertMaterial({ map: dust, transparent: true, depthWrite: false, opacity: 0.8, polygonOffset: true, polygonOffsetFactor: -2 });
  g.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const n = (m.material as THREE.Material).name; if (mats[n]) m.material = mats[n]; const see = n === 'glass' || n === 'dust'; m.castShadow = !see; m.receiveShadow = !see; if (n === 'col') m.visible = false; });
  return { root: g.scene, inside, outside, tint };
}
