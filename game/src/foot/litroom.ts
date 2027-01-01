import * as THREE from 'three';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
/* A building whose sky light, bounced light and lamps are baked, and whose sun is the page's own. Walls and floors share one stack of
   tiled pictures (the layer number rides in the vertex colour's alpha), all loose things share one picture. So a whole floor is two draws.
   The baked light replaces what the sky picture (scene.environment) would add; its mirror light stays, dimmed where the room is dark. */
export interface Room { root: THREE.Group; /** how bright the baked light is indoors and out, and its colour (evening) */ inside: { value: number }; outside: { value: number }; tint: { value: THREE.Color }; tintOut: { value: THREE.Color }; /** a surface with pictures of its own that keeps the baked light of one of the groups */ own: (group: string, col: THREE.Texture, nr: THREE.Texture, metal?: number) => THREE.MeshStandardMaterial }
/** years of use in some groups of a room (their names in one line): `code` changes `c` (the surface's colour) at `p` (metres in the world) with the layer `lay` (-1 for loose things); `calm` = how much colour the baked light keeps */
export interface Wear { group: string; code: string; u: Record<string, THREE.IUniform>; calm: { value: number }; lift: number }
const GL = /* glsl */ `
  uniform sampler2D uLight; uniform float uTop, uGain, uLift, uCurve; uniform vec3 uTint; varying vec2 vLight;
  vec3 baked() { vec3 l = texture2D(uLight, vLight).rgb; l = pow(l, vec3(uCurve)) * uTop + vec3(0.006, 0.0063, 0.007) * step(uLift, 0.99); float k = max(max(l.r, l.g), l.b) + 1e-5; return l * (pow(k, uLift) / k) * uGain * uTint; }`;
const BUMP = /* glsl */ `
  vec3 dp1 = dFdx(-vViewPosition), dp2 = dFdy(-vViewPosition); vec2 du1 = dFdx(vPic), du2 = dFdy(vPic); vec3 q2 = cross(dp2, normal), q1 = cross(normal, dp1);
  vec3 T = q2 * du1.x + q1 * du2.x, B = q2 * du1.y + q1 * du2.y; float im = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-12)); vec2 nm = nr.xy * 2.0 - 1.0; nm.y *= FLIP;
  normal = normalize(T * im * nm.x + B * im * nm.y + normal * sqrt(max(0.05, 1.0 - dot(nm, nm))));`;
function lit(kind: 'shell' | 'thing', col: THREE.Texture, nr: THREE.Texture, light: THREE.Texture, u: Record<string, THREE.IUniform>, metal = 0, wear?: Wear): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ vertexColors: kind === 'shell', roughness: 1, side: kind === 'thing' ? THREE.DoubleSide : THREE.FrontSide, shadowSide: THREE.DoubleSide }), a = kind === 'shell';
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uCol: { value: col }, uNr: { value: nr }, uLight: { value: light } }, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec2 uv1; varying vec2 vPic, vLight; varying vec3 vStand; ${a ? 'flat varying float vLay, vMet;' : ''}`).replace('#include <uv_vertex>', `#include <uv_vertex>\nvStand = position; vPic = uv; vLight = uv1; ${a ? 'vLay = floor(color.a * 255.0 + 0.5); vMet = step(63.5, vLay); vLay -= 64.0 * vMet;' : ''}`);
    const S = (n: string) => a ? `(jumps ? mix(textureGrad(${n}, vec3(vPic + jA, vLay), gX, gY), textureGrad(${n}, vec3(vPic + jB, vLay), gX, gY), jW) : texture(${n}, vec3(vPic, vLay)))` : `texture2D(${n}, vPic)`;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec2 vPic; varying vec3 vStand; uniform float uRelief, uFoot, uJump; float dice(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); } float soft2(vec2 p) { vec2 i = floor(p), f = fract(p); f *= f * (3.0 - 2.0 * f); return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + 1.0), f.x), f.y); }\n${a ? 'flat varying float vLay, vMet; precision highp sampler2DArray; uniform sampler2DArray uCol, uNr;' : 'uniform sampler2D uCol, uNr;'}\n${GL}`)
      .replace('#include <map_fragment>', `${a ? `bool jumps = abs(vLay - uJump) < 0.5; vec2 gX = dFdx(vPic), gY = dFdy(vPic), jA = vec2(0.0), jB = vec2(0.0); float jW = 0.0; if (jumps) { float k = soft2(vPic * 1.3) * 6.0, i = floor(k); jA = fract(sin(i * vec2(12.9898, 78.233)) * 437.585); jB = fract(sin((i + 1.0) * vec2(12.9898, 78.233)) * 437.585); jW = smoothstep(0.35, 0.65, k - i); } // broken plaster: slow noise picks another place of the photo, or the same scars come back every three metres
        ` : ''}diffuseColor.rgb *= ${S('uCol')}.rgb; vec3 nr = ${S('uNr')}.rgb; vec3 bk = baked();`)
      .replace('#include <color_fragment>', a ? `vec3 vc = vColor.rgb; diffuseColor.rgb *= pow(max(vc, vec3(0.0)), vec3(2.2));
        if (uFoot > 0.0) { vec2 at = vec2(vStand.x + vStand.z, vStand.y); float n = soft2(at * 2.1) * 0.6 + soft2(at * 7.0) * 0.4, k = smoothstep(0.75, 0.05, vStand.y + (n - 0.5) * 0.7) * uFoot; diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.62, 0.65, 0.52), k); } // the foot of an old wall is damp and a little green` : '')
      .replace('#include <roughnessmap_fragment>', a ? 'float roughnessFactor = clamp(nr.b * (1.0 - 0.4 * vMet), 0.2, 1.0);' : 'float roughnessFactor = clamp(nr.b, 0.2, 1.0);')
      .replace('#include <metalnessmap_fragment>', a ? 'float metalnessFactor = 0.75 * vMet;' : `float metalnessFactor = ${metal.toFixed(2)};`)
      .replace('#include <normal_fragment_maps>', BUMP.replace('FLIP', '-1.0'))
      .replace('#include <lights_fragment_maps>', `{ vec3 up = normalize((viewMatrix * vec4(-0.45, 0.8, 0.4, 0.0)).xyz); bk *= clamp(1.0 + uRelief * (dot(normal, up) - dot(nonPerturbedNormal, up)), 0.4, 1.8); } // baked light knows no relief: joints and grain turn toward the sky or away from it
        irradiance += bk * PI;
        #if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)
          radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness) * min(1.0, dot(bk, vec3(0.5)) ${a ? '* (1.0 + 2.0 * vMet)' : metal ? '* 3.0' : ''});
        #endif`);
  };
  if (metal) { /* polished metal shows the shop round it: the bright window to the street with its bars, pale walls, dark wood and floor below */ const was = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { was.call(m, s, r); s.fragmentShader = s.fragmentShader.replace('radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness)', `vec3 mr = inverseTransformDirection(reflect(-geometryViewDir, normalize(mix(normal, geometryNormal, 0.5))), viewMatrix); float soft = 0.04 + 0.35 * material.roughness, wz = max(mr.z, 0.02); vec2 mp = mr.xy / wz; float win = smoothstep(-soft, soft, 1.25 - abs(mp.x)) * smoothstep(-soft, soft, mp.y + 0.12) * smoothstep(-soft, soft, 0.85 - mp.y) * step(0.02, mr.z) * (1.0 - 0.6 * smoothstep(0.10, 0.02, abs(fract(mp.x * 1.2) - 0.5))); vec3 shop = mix(vec3(0.07, 0.045, 0.03), vec3(0.50, 0.44, 0.35), smoothstep(-0.25, 0.20, mr.y)) * (0.75 + 0.25 * mr.z); radiance += (shop + vec3(2.6, 2.7, 2.8) * win)`); }; }
  if (wear) { const was = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { was.call(m, s, r); Object.assign(s.uniforms, wear.u, { uCalm: wear.calm }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWorn;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWorn = (modelMatrix * vec4(position, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vWorn; uniform float uCalm;\n${Object.entries(wear.u).map(([k, v]) => `uniform ${(v.value as THREE.Texture).isTexture ? 'sampler2D' : 'vec4'} ${k};`).join(' ')}`).replace('vec3 bk = baked();', 'vec3 bk = baked(); bk = mix(vec3(dot(bk, vec3(0.3, 0.6, 0.1))), bk, uCalm);').replace('float roughnessFactor =', `{ vec3 c = diffuseColor.rgb, p = vWorn; float lay = ${a ? 'vLay' : '-1.0'}; ${wear.code} diffuseColor.rgb = c; } float roughnessFactor =`); }; }
  m.customProgramCacheKey = () => 'litroom_' + kind + metal + (wear ? 'worn' + wear.group : ''); return m;
}
/** window glass: clear when you look straight at it, a mirror of sky and street at a slant, a little dust toward the corners */
/** how much of the street every pane shows, even looked at straight */ export const VEIL = { value: 0.13 };
function pane(tint: { value: THREE.Color }): THREE.Material {
  const m = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  m.onBeforeCompile = (s) => {
    s.uniforms.uTint = tint; s.uniforms.uVeil = VEIL;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt, vN;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = (modelMatrix * vec4(position, 1.0)).xyz; vN = mat3(modelMatrix) * normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vAt, vN; uniform vec3 uTint; uniform float uVeil;
      float sm(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(12.99, 78.23)), dot(i + vec2(1, 0), vec2(12.99, 78.23)), dot(i + vec2(0, 1), vec2(12.99, 78.23)), dot(i + 1.0, vec2(12.99, 78.23)))) * 43758.5); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }`)
      .replace('#include <color_fragment>', `vec3 dv = normalize(vAt - cameraPosition), wn = normalize(vN); vec2 q = vec2(dot(vAt.xz, vec2(0.8, 0.6)), vAt.y); wn = normalize(wn + 0.05 * (vec3(sm(q * 2.3), sm(q * 2.3 + 7.0), sm(q * 2.3 + 13.0)) - 0.5));   // old glass is never quite flat
      vec3 rf = reflect(dv, wn); float fr = 0.05 + 0.95 * pow(max(1.0 - abs(dot(dv, wn)), 0.0), 5.0), roofs = 0.10 + 0.22 * floor(3.0 * sm(rf.xz * 5.0 / (abs(rf.x) + abs(rf.z)))) / 3.0;
      vec3 far = mix(vec3(0.16, 0.14, 0.12), mix(vec3(0.74, 0.76, 0.78), vec3(0.38, 0.52, 0.72), clamp(rf.y * 1.4, 0.0, 1.0)), smoothstep(roofs - 0.03, roofs + 0.05, rf.y));
      float dirt = 0.05 * sm(q * 6.0) * sm(q * 1.7) + 0.03; float mir = gl_FrontFacing ? fr * 1.5 + uVeil : fr * 0.4; if (!gl_FrontFacing) far = vec3(0.30, 0.27, 0.23); diffuseColor = vec4(mix(vec3(0.42, 0.41, 0.38), far, mir / (mir + dirt)) * uTint, clamp(mir + dirt, 0.0, 0.9));`);
  };
  m.customProgramCacheKey = () => 'litroom_pane'; return m;
}
/** the glass chimney of an oil lamp: hardly there in the middle, a pale line down each side, one long window light. `mid` = its middle line in the world */
export function chimney(mid: THREE.Vector3, tall: number): THREE.Material {
  const m = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, depthWrite: false, side: THREE.FrontSide });
  m.onBeforeCompile = (s) => {
    s.uniforms.uMid = { value: new THREE.Vector4(mid.x, mid.y, mid.z, tall) };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = (modelMatrix * vec4(position, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt; uniform vec4 uMid;')
      .replace('#include <color_fragment>', `vec2 gn = normalize(vAt.xz - uMid.xz), gv = normalize(cameraPosition.xz - vAt.xz); float face = abs(dot(gn, gv)), turn = gn.x * gv.y - gn.y * gv.x, h = (vAt.y - uMid.y) / uMid.w + 0.5;
      float rim = pow(max(1.0 - face, 0.0), 2.6) * 0.5, light = smoothstep(0.07, 0.0, abs(turn - 0.5)) * smoothstep(0.08, 0.2, h) * smoothstep(0.92, 0.8, h) * 0.34, lip = smoothstep(0.975, 1.0, h) * 0.3, soot = smoothstep(0.55, 1.0, h) * 0.05;
      diffuseColor = vec4(mix(vec3(0.10, 0.08, 0.06), vec3(0.95, 0.92, 0.84), (rim * 0.8 + light + lip) / (rim + light + lip + soot + 0.02)), clamp(rim + light + lip + soot + 0.02, 0.0, 0.7));`);
  };
  m.customProgramCacheKey = () => 'litroom_chimney'; return m;
}
/** a fire that moves: sheets of filmed flames one behind the other (the same film as in the fireplace at home), and between dark coals (uv.x over 2) the glowing bed */
export function fire(/** s */ now = () => performance.now() / 1000, film_ = 'next/home/fire.webp'): THREE.Material {
  const film = new THREE.TextureLoader().load(film_); film.colorSpace = THREE.SRGBColorSpace;
  const u = { uTime: { value: 0 }, t: { value: film } }, m = new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    vertexShader: 'varying vec2 vUv; varying float vOwn; void main() { vUv = uv; vOwn = fract(position.z * 7.31) * 48.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec2 vUv; varying float vOwn; uniform float uTime; uniform sampler2D t;
      vec2 h2(vec2 p) { return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
      vec3 fr(float n, vec2 v) { n = mod(floor(n), 48.0); vec2 c = vec2(mod(n, 8.0), 5.0 - floor(n / 8.0)); return texture2D(t, (c + clamp(v, 0.012, 0.988)) / vec2(8.0, 6.0)).rgb; }
      void main() {
        if (vUv.x > 1.5) { /* coals: lumps with grey ash on their backs, and the glow between them, breathing slowly */ vec2 p = (vUv - vec2(2.0, 0.0)) * vec2(23.0, 26.0), g = floor(p), f = fract(p); float a = 9.0, b = 9.0; vec2 own = vec2(0.0); for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) { vec2 o = vec2(i, j), r = o + 0.15 + 0.7 * h2(g + o) - f; float d = dot(r, r); if (d < a) { b = a; a = d; own = h2(g + o + 7.0); } else if (d < b) b = d; }
          float gap = (sqrt(b) - sqrt(a)) * (0.7 + 1.5 * own.y), breathe = 0.72 + 0.28 * sin(uTime * (0.7 + own.x) + own.y * 6.3), glow = exp(-gap * 7.5) * breathe + 0.30 * smoothstep(0.55, 1.0, own.x) * breathe; vec2 e = min(vUv - vec2(2.0, 0.0), vec2(3.0, 0.55) - vUv); float in_ = smoothstep(0.0, 0.07, min(e.x, e.y)); vec3 c = vec3(0.022, 0.018, 0.016) * (0.6 + own.y) + vec3(1.55, 0.27, 0.022) * glow * glow * 1.5 + vec3(0.9, 0.62, 0.16) * pow(glow, 5.0); gl_FragColor = vec4(c * in_, in_); }
        else { vec2 v = vUv; vec3 c = mix(fr(uTime * 24.0 + vOwn, v), fr(uTime * 24.0 + vOwn + 1.0, v), fract(uTime * 24.0 + vOwn)); float e = smoothstep(0.0, 0.14, v.x) * smoothstep(1.0, 0.86, v.x) * smoothstep(1.0, 0.72, v.y) * smoothstep(0.0, 0.08, v.y), h = dot(c, vec3(0.42, 0.50, 0.08)); vec3 q = vec3(1.9, 0.56, 0.075) * smoothstep(0.02, 0.35, h) * h * 1.35 + vec3(2.6, 1.75, 0.62) * pow(max(h, 0.0), 2.6) * 1.5; gl_FragColor = vec4(q * e * 0.9, 0.0); }
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
  m.onBeforeRender = () => { u.uTime.value = now() % 600; }; return m;
}
/** the river seen from high above: dark green water, long streaks that drift with the stream (glb z), pale foam where it runs round the piers (each 22 m along x) */
function water(tint: { value: THREE.Color }): THREE.Material {
  const u = { value: 0 }, m = new THREE.MeshBasicMaterial({ color: 0xffffff });
  m.onBeforeCompile = (s) => {
    s.uniforms.uTint = tint; s.uniforms.uTime = u;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt; varying vec2 vRun;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = (modelMatrix * vec4(position, 1.0)).xyz; vRun = uv;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vAt; varying vec2 vRun; uniform vec3 uTint; uniform float uTime;
      float wh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); } float wn(vec2 p) { vec2 i = floor(p), f = fract(p); f *= f * (3.0 - 2.0 * f); return mix(mix(wh(i), wh(i + vec2(1, 0)), f.x), mix(wh(i + vec2(0, 1)), wh(i + 1.0), f.x), f.y); }
      float w3(vec2 p) { return wn(p) * 0.55 + wn(p * 2.1 + 5.0) * 0.3 + wn(p * 4.3 + 9.0) * 0.15; }`)
      .replace('#include <color_fragment>', `vec2 q = vRun; float mid = 1.0 - pow(abs(q.x / 55.0 - 1.0), 3.0), t = uTime; q.x += 5.0 * (w3(q * 0.03) - 0.5);
      float a = w3(vec2(q.x * 0.30, q.y * 0.055 - t * 0.16 * (0.4 + mid))), b = w3(vec2(q.x * 0.9 + 7.0, q.y * 0.16 - t * 0.42 * (0.4 + mid)));
      vec3 dv = normalize(vAt - cameraPosition); vec3 up = normalize(vec3((b - 0.5) * 0.7, 1.0, (a - 0.5) * 0.5)); float fr = 0.03 + 0.97 * pow(max(1.0 - clamp(dot(-dv, up), 0.0, 1.0), 0.0), 5.0); vec3 rf = reflect(dv, up);
      vec3 deep = mix(vec3(0.045, 0.058, 0.040), vec3(0.085, 0.095, 0.060), a), sky = mix(vec3(0.62, 0.55, 0.44), vec3(0.42, 0.45, 0.46), clamp(rf.y * 1.3, 0.0, 1.0));
      vec2 pr = vec2(vRun.x - 22.0 * floor(vRun.x / 22.0 + 0.5), vRun.y); float wake = smoothstep(7.0, 2.0, abs(abs(pr.x) - 2.6 - 0.05 * max(0.0, pr.y)) + 1.5 * step(pr.y, -9.0) * (-9.0 - pr.y)) * smoothstep(60.0, 0.0, max(0.0, pr.y)); float bank = smoothstep(9.0, 0.0, min(vRun.x, 110.0 - vRun.x) - 6.0);
      float foam = smoothstep(0.60, 0.80, b * 0.65 + a * 0.35 + 0.20 * wake + 0.13 * bank);
      diffuseColor.rgb = mix(deep + sky * (fr + 0.10 * smoothstep(0.55, 0.75, a)), vec3(0.50, 0.48, 0.42), foam * 0.75) * uTint;`);
  };
  m.customProgramCacheKey = () => 'litroom_water'; m.onBeforeRender = () => { u.value = (performance.now() / 1000) % 3600; }; return m;
}
export async function loadRoom(dir: string, name: string, gl: GLTFLoader, kt: KTX2Loader, wear?: Wear): Promise<Room> {
  const J = await (await fetch(dir + 'room.json')).json() as { light: Record<string, number>; groups: string[]; curve?: number; layers?: string[]; lift?: number; foot?: number }, tl = new THREE.TextureLoader();
  const K = async (f: string, srgb: boolean) => { const t = await kt.loadAsync(dir + f); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = f.startsWith('tiles') ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.anisotropy = 4; t.needsUpdate = true; return t; };
  /* in the sample the baked light comes a moment after the first picture: he wakes up across the street */ const SOON = !!(window as unknown as { __small?: string[] }).__small?.length, late = (f: string) => { const t = tl.load(dir + f); t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; return Promise.resolve(t); };
  const L = async (f: string) => { const t = await tl.loadAsync(dir + f); t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; return t; };
  const [g, tc, tn, oc, on, dust, ...ls] = await Promise.all([gl.loadAsync(dir + name + '.glb'), K('tiles_col.ktx2', true), K('tiles_nr.ktx2', false), K('thing_col.ktx2', true), K('thing_nr.ktx2', false), L('dust.webp'), ...J.groups.map((x) => SOON ? late(`light_${x}.webp`) : L(`light_${x}.webp`))]);
  const inside = { value: 1 }, outside = { value: 1 }, tint = { value: new THREE.Color(1, 1, 1) }, /** the walls outside, apart from the rooms */ tintOut = { value: new THREE.Color(1, 1, 1) }, mats: Record<string, THREE.Material> = {}, us: Record<string, Record<string, THREE.IUniform>> = {};
  J.groups.forEach((x, i) => { const out = x === 'outside', u = { uTop: { value: J.light[x] }, uCurve: { value: J.curve ?? 2 }, uGain: out ? outside : inside, uLift: { value: out ? 1 : wear?.group.includes(x) ? wear.lift : J.lift ?? 0.64 }, uTint: out ? tintOut : tint, uRelief: { value: out ? 1.5 : 1.0 }, uFoot: { value: out ? J.foot ?? 1 : 0 }, uJump: { value: J.layers?.indexOf('render') ?? -1 } }; us[x] = u; const w = wear?.group.includes(x) ? wear : undefined; mats['shell_' + x] = lit('shell', tc, tn, ls[i], u, 0, w); mats['thing_' + x] = lit('thing', oc, on, ls[i], u, 0, w); });
  mats.glass = pane(tint); mats.flame = fire(); mats.water = water(tintOut);
  dust.colorSpace = THREE.SRGBColorSpace; mats.dust = new THREE.MeshLambertMaterial({ map: dust, transparent: true, depthWrite: false, opacity: 0.8, polygonOffset: true, polygonOffsetFactor: -2 });
  g.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const n = (m.material as THREE.Material).name; if (mats[n]) m.material = mats[n]; const see = n === 'glass' || n === 'dust' || n === 'flame' || n === 'water'; m.castShadow = !see; m.receiveShadow = !see; if (n === 'col') m.visible = false; });
  // a door that belongs to a wagon moves with it; what the story shows later starts hidden
  g.scene.updateMatrixWorld(true); const own: [THREE.Object3D, THREE.Object3D][] = [];
  g.scene.traverse((o) => { const t = o.userData.tw, w = (typeof t === 'string' ? JSON.parse(t) : t) as { parent?: string; hidden?: number } | undefined; if (!w) return; const p = w.parent && g.scene.getObjectByName(w.parent); if (p) own.push([p, o]); if (w.hidden) o.visible = false; });
  for (const [p, o] of own) p.attach(o);
  return { root: g.scene, inside, outside, tint, tintOut, own: (x, c, n, metal) => lit('thing', c, n, ls[J.groups.indexOf(x)], us[x], metal, wear?.group.includes(x) ? wear : undefined) };
}
