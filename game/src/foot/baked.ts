import * as THREE from 'three';
import type { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

/* The walkable street's baked pieces (tools/game/walkstreet). A piece is one mesh and one draw. Its colour is
     tint (own picture: colour, dirt, streaks) x photo (one stack of tiled photos for the whole street, each over its own average)
   and its light is baked in two parts: `light` = the sky and all that walls and ground throw back, and `sun` = how much of the sun
   arrives. The sun itself is the page's own DirectionalLight, so stones catch it as you walk, and its shadows of moving people still count. */
const ROUGH = [0.7, 0.88, 0.95, 0.93, 0.93, 0.9, 0.82, 0.8, 0.82, 0.6, 0.85, 0.85, 0.78, 0.16, 0.96, 0.62, 0.55, 0.88, 0.8];           // one a photo, as in LAYERS of kit.py
const DEPTH = [0, 0.016, 0.014, 0.012, 0.008, 0.02, 0.05, 0.05, 0.05, 0.03, 0.012, 0.01, 0.045, 0.008, 0.03, 0.03, 0.004, 0.022, 0.008];   // metres from its lowest to its highest point
const TILE = [1, 2.6, 3, 3.6, 3.6, 2.2, 2.4, 2.6, 2.2, 3, 1.4, 1.6, 2.7, 1.02, 2, 0.88, 1.2, 1.5, 1.5];                                  // metres a tile
const LAMPLIGHT = '0.5';   // how bright a wall gets under a street lamp
const GLASS = ROUGH.length;                                                                                        // panes come after the photos: no photo, a room behind them
const list = (a: number[]) => `float[${a.length}](${a.map((x) => x.toFixed(3)).join(',')})`;
const DARK = new THREE.DataTexture(new Uint8Array(4), 1, 1); DARK.needsUpdate = true;   // no lamps near
interface Info { light: number }

export class Baked {
  private detail: Promise<THREE.Texture> | null = null; pieces = new Map<string, THREE.Mesh>();
  constructor(private gltf: GLTFLoader, /** a fresh one is needed for pieces that come late */ public ktx: KTX2Loader, private dir = 'street/', /** how strongly the light from all round counts; 1 = as in nature, more = what an eye used to shade would see */ public gain = { value: 2.4 }) { }
  /** the hour: `sky` colours the light from all round, `noon` = 1 while the sun stands where it was baked, `lamps` = light behind some windows */ hour = { sky: { value: new THREE.Color(1, 1, 1) }, noon: { value: 1 }, lamps: { value: 0 } };
  /** the animated-film look: x = how far paint and dirt are evened out, y = how much colour stays, z = light that gets into dark corners, w = damp in the joints of the paving. (0, 1, 0, 0) = the photos as they are */ film = { value: new THREE.Vector4(0.2, 0.55, -0.08, 1) };
  /** one piece, standing where the page puts it: at (S0, Y, WC) of town.ts */
  async load(name: string): Promise<THREE.Mesh> {
    this.detail ??= this.ktx.loadAsync(this.dir + 'detail.ktx2').then((t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; });
    const [g, light, tint, info, detail] = await Promise.all([this.gltf.loadAsync(`${this.dir}${name}.glb`), this.ktx.loadAsync(`${this.dir}${name}_light.ktx2`), this.ktx.loadAsync(`${this.dir}${name}_tint.ktx2`), fetch(`${this.dir}${name}.json`).then((r) => r.json() as Promise<Info>), this.detail]);
    let o: THREE.Mesh | null = null; g.scene.traverse((q) => { if ((q as THREE.Mesh).isMesh) o = q as THREE.Mesh; }); const m = o! as THREE.Mesh; for (const t of [light, tint]) t.anisotropy = 4;
    m.material = this.material(detail, light, tint, info.light); void this.ktx.loadAsync(`${this.dir}${name}_lamp.ktx2`).then((t) => { (m.material as THREE.Material).userData.u.tLamp.value = t; }).catch(() => { /* a piece without lamps near it */ }); m.receiveShadow = m.castShadow = true; m.removeFromParent(); m.name = name; this.pieces.set(name, m); return m;
  }
  /** the same walls in another light, for example the street without the bakery */
  relight(name: string, light: THREE.Texture, scale: number, gone = true) { const m = this.pieces.get(name)!, u = (m.material as THREE.Material).userData.u as Record<string, THREE.IUniform>; u.tLight.value = light; u.uScale.value = scale; u.uGone.value = gone && m.geometry.hasAttribute('_litgone') ? 1 : 0; }
  /** the church clock's two hands, to be placed like a piece: at (S0, Y, WC). set(hours) turns them, 10.5 = half past ten */
  hands(): { group: THREE.Group; set: (hours: number) => void } {
    const group = new THREE.Group(), ink = new THREE.MeshStandardMaterial({ color: 0x0b0b0c, roughness: 0.6 }), hand = (long: number, wide: number, out: number) => { const g = new THREE.Shape([[-wide * 0.45, -long * 0.2], [wide * 0.45, -long * 0.2], [wide * 0.5, long * 0.7], [wide * 0.12, long], [-wide * 0.12, long], [-wide * 0.5, long * 0.7]].map(([x, y]) => new THREE.Vector2(x, y))), m = new THREE.Mesh(new THREE.ExtrudeGeometry(g, { depth: 0.03, bevelEnabled: false }).rotateY(-Math.PI / 2), ink); m.position.set(74.7 - out, 15.5, 3.7); m.castShadow = true; group.add(m); return m; };
    const h = hand(0.66, 0.13, 0), m = hand(0.98, 0.09, 0.035), set = (t: number) => { h.rotation.x = (t / 12) * 2 * Math.PI; m.rotation.x = t * 2 * Math.PI; }; set(10); return { group, set };
  }
  private material(detail: THREE.Texture, light: THREE.Texture, tint: THREE.Texture, scale: number) {
    const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }), u: Record<string, THREE.IUniform> = { tDetail: { value: detail }, tLight: { value: light }, tTint: { value: tint }, tLamp: { value: DARK }, uScale: { value: scale }, uGain: this.gain, uGone: { value: 0 }, uSky: this.hour.sky, uNoon: this.hour.noon, uLamps: this.hour.lamps, uFilm: this.film }; m.userData.u = u; m.customProgramCacheKey = () => 'baked';
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, u);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float _layer; attribute vec2 uv1; attribute vec4 _tint, _lit, _litgone; uniform float uGone; varying vec4 vB, vTint, vLit; varying vec3 vStand, vGo, vFace; flat varying float vLay;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvB = vec4(uv, uv1); vStand = position; vGo = (modelMatrix * vec4(position, 1.0)).xyz - cameraPosition; vFace = normal; vLay = _layer; vTint = _tint; vLit = uGone > 0.5 ? _litgone : _lit;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
precision highp sampler2DArray; uniform sampler2DArray tDetail; uniform sampler2D tLight, tTint, tLamp; uniform float uScale, uGain, uNoon, uLamps; uniform vec3 uSky; uniform vec4 uFilm; varying vec4 vB, vTint, vLit; varying vec3 vStand, vGo, vFace; flat varying float vLay; vec4 bL; float bSun; bool pane;
const float ROUGH[${ROUGH.length}] = ${list(ROUGH)}; const float DEEP[${DEPTH.length}] = ${list(DEPTH)}; const float TILE[${TILE.length}] = ${list(TILE)};
float wet;
float dice(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
/* the room behind a pane: a plain box with a papered back wall, a cupboard, a picture and curtains, found by following the look through the glass. p = place on the pane in metres (x from its middle, y from its lower edge),
   d = the look (right, up, in), size = the pane, id = its own number 0..1, day = light falling on the pane, lamp = the lamp inside */
vec3 room(vec2 p, vec3 d, vec2 size, float id, vec3 day, float lamp) {
  float id2 = fract(id * 57.31), id3 = fract(id * 311.7), half_ = max(size.x * 0.5 + 0.55, 1.35), low = size.x > 1.5 ? -0.62 : -0.95, top = low + 2.8, deep = 2.6 + id2; d = vec3(d.x > 0.0 ? max(d.x, 1e-4) : min(d.x, -1e-4), d.y > 0.0 ? max(d.y, 1e-4) : min(d.y, -1e-4), max(d.z, 1e-3));
  vec3 warm = vec3(1.0, 0.56, 0.24), fabric = id3 < 0.4 ? vec3(0.62, 0.56, 0.44) : id3 < 0.7 ? vec3(0.42, 0.20, 0.15) : vec3(0.30, 0.36, 0.30);
  vec2 c = p + d.xy / d.z * 0.09; float edge = size.x * 0.5 - (size.y > 0.6 ? size.x * mix(0.14, 0.27, id2) + 0.03 * sin(c.y * 2.6 + id * 9.0) : 0.0);
  if (abs(c.x) > edge) { float fold = sin((abs(c.x) - edge) * 62.0 + sin(c.y * 1.7 + id * 20.0) * 0.8); return fabric * (0.72 + 0.28 * fold) * (day * 0.8 + warm * lamp * 0.42); }
  float tx = ((d.x > 0.0 ? half_ : -half_) - p.x) / d.x, ty = ((d.y > 0.0 ? top : low) - p.y) / d.y, tz = deep / d.z, t = min(tz, min(tx, ty)); vec3 q = vec3(p, 0.0) + d * t, col, n;
  vec3 paper = id < 0.3 ? vec3(0.42, 0.33, 0.20) : id < 0.6 ? vec3(0.24, 0.31, 0.25) : id < 0.8 ? vec3(0.40, 0.25, 0.20) : vec3(0.40, 0.38, 0.32); float up = q.y - low;
  if (t == ty) { n = vec3(0.0, -sign(d.y), 0.0); col = d.y > 0.0 ? vec3(0.42, 0.38, 0.31) : vec3(0.17, 0.09, 0.045) * (0.75 + 0.35 * dice(vec2(floor(q.x * 7.0), id))); }
  else { float along = t == tz ? q.x : q.z; n = t == tz ? vec3(0.0, 0.0, -1.0) : vec3(-sign(d.x), 0.0, 0.0); col = up < 0.85 ? vec3(0.15, 0.085, 0.045) * (0.85 + 0.3 * smoothstep(0.02, 0.05, abs(fract(along * 4.0) - 0.5))) : paper * (0.88 + 0.16 * smoothstep(0.1, 0.2, abs(fract(along * 5.0) - 0.5))); col *= 0.7 + 0.3 * smoothstep(0.0, 0.03, abs(up - 0.86));
    if (t == tz) { float cx = (id3 - 0.5) * 1.3, x = q.x - cx, y = up; // the cupboard with plates, or the picture beside it
      if (abs(x) < 0.55 && y < 1.75) { col = vec3(0.13, 0.065, 0.03) * (abs(abs(x) - 0.27) > 0.25 || abs(y - 1.75) < 0.05 ? 1.5 : 1.0); if (y > 0.95 && y < 1.68) { float s = fract((y - 0.95) / 0.365); col *= 0.55; if (length(vec2(fract(x * 4.4) - 0.5, (s - 0.42) * 1.6)) < 0.38) col = vec3(0.55, 0.52, 0.46); if (s < 0.07) col = vec3(0.16, 0.08, 0.04); } }
      else { vec2 f = abs(vec2(q.x + sign(cx) * 0.75, y - 1.6)); if (f.x < 0.24 && f.y < 0.18) col = f.x > 0.2 || f.y > 0.14 ? vec3(0.32, 0.21, 0.08) : vec3(0.20, 0.23, 0.22); } } }
  vec3 at = vec3((id2 > 0.5 ? 1.0 : -1.0) * (0.2 + 0.12 * id3), low + 1.95, 1.35), to = at - q; float r2 = dot(to, to), fall = (0.35 + 0.65 * max(dot(n, to) / sqrt(r2), 0.0)) / (0.22 + r2 * 1.5); if (lamp > 0.0) col = mix(col, dot(col, vec3(0.33)) * vec3(1.25, 0.95, 0.72), 0.55); vec3 light = day * 0.55 * exp(-q.z * 0.62) + warm * lamp * 2.6 * fall;
  float near_ = clamp(dot(at - vec3(p, 0.0), d) / dot(d, d), 0.0, t), miss = length(vec3(p, 0.0) + d * near_ - at); vec3 shade = vec3(1.0, 0.70, 0.36) * lamp * (1.5 * smoothstep(0.13, 0.09, miss) + 0.25 * exp(-miss * 4.0)) + day * 0.07 * smoothstep(0.13, 0.11, miss);
  if (lamp > 0.0) light *= 0.45 + 0.75 * exp(-miss * miss * 1.1); /* dim corners, bright round the lamp */ return col * light + shade;
}
float soft2(vec2 p) { vec2 i = floor(p), f = fract(p); f *= f * (3.0 - 2.0 * f); return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + 1.0), f.x), f.y); }
// broken plaster would show its picture again and again on a big wall: slow noise picks another place of the photo every metre or two, and the two places melt together at the border
vec2 jump(float i) { return fract(sin(i * vec2(12.9898, 78.233)) * 437.585); }`)
        .replace('#include <map_fragment>', `int lay = int(vLay + 0.5); vec2 uvp = lay == 12 && uFilm.x > 0.0 ? vB.xy * 1.5 : vB.xy; vec2 at = uvp; float far_ = length(vGo), close_ = smoothstep(6.0, 2.5, far_) * step(0.001, uFilm.x);
if (uFilm.x > 0.0 && far_ < 9.0 && (lay == 12 || lay == 5 || lay == 1)) { // cobbles, bricks and blocks stand out for real: follow the look down into the joints
  vec3 sx = dFdx(vGo), sy = dFdy(vGo), n = normalize(cross(sx, sy)), v = normalize(vGo); float c = dot(v, n); if (c > 0.0) { n = -n; c = -c; } vec3 g = v - n * c, r1 = cross(sy, n), r2 = cross(n, sx); float det = dot(sx, r1); vec2 k = vec2(dot(g, r1), dot(g, r2)) / det;
  vec2 way = (dFdx(uvp) * k.x + dFdy(uvp) * k.y) / max(-c, 0.22) * (lay == 12 ? 0.045 : lay == 5 ? 0.022 : 0.02) * smoothstep(9.0, 5.0, far_); vec2 gx = dFdx(uvp), gy = dFdy(uvp); float d0 = 0.0, d1 = 0.0, h0 = 0.0, h1 = 0.0;
  for (int i = 1; i <= 4; i++) { d1 = float(i) / 4.0; h1 = 1.0 - textureGrad(tDetail, vec3(uvp + way * d1, vLay), gx, gy).a; if (h1 < d1) break; d0 = d1; h0 = h1; } float a = h0 - d0, b = d1 - h1; at += way * mix(d0, d1, a / max(a + b, 1e-4)); }
vec4 mic = close_ > 0.0 && lay < ${GLASS} && lay != 13 ? texture(tDetail, vec3(at * TILE[lay] * (lay == 14 ? 1.1 : 2.6), 18.0)) : vec4(0.5); vec2 off = vec2(0.0); vec4 dt; if (lay >= 2 && lay <= 4) { vec2 p = uvp * 0.8, c = floor(p), f = fract(p); f *= f * (3.0 - 2.0 * f); float k = mix(mix(dice(c), dice(c + vec2(1, 0)), f.x), mix(dice(c + vec2(0, 1)), dice(c + 1.0), f.x), f.y) * 6.0, i = floor(k); vec2 a = jump(i), b = jump(i + 1.0), gx = dFdx(uvp), gy = dFdy(uvp); vec4 A = textureGrad(tDetail, vec3(uvp + a, vLay), gx, gy), B = textureGrad(tDetail, vec3(uvp + b, vLay), gx, gy); float w = smoothstep(0.3, 0.7, k - i + 0.5 * (B.a - A.a)); dt = mix(A, B, w); off = w < 0.5 ? a : b; } else if (lay == ${GLASS}) dt = vec4(0.5); else dt = textureGrad(tDetail, vec3(at, vLay), dFdx(uvp), dFdy(uvp)); { float m = dot(mic.rgb, vec3(0.333)); dt.rgb *= mix(1.0, clamp(m * 2.0, 0.6, 1.4), 0.55 * close_); }
bool strip = vTint.a > 0.5; bL = strip ? vLit : texture2D(tLight, vB.zw); bL.rgb *= bL.rgb * uScale; { float l = dot(bL.rgb, vec3(0.3, 0.6, 0.1)), k = uScale * 0.16; bL.rgb = (bL.rgb + 0.02 * k) * (pow(l / k + 0.06, -uFilm.z)); } bSun = mix(1.0, bL.a, uNoon); bL.rgb *= uSky; if (uLamps > 0.0) { float g = texture2D(tLamp, vB.zw).r; bL.rgb += vec3(1.0, 0.58, 0.28) * (g * g * 1.2 * uLamps * ${LAMPLIGHT}); }
vec3 tn = vTint.rgb; if (!strip) tn = texture2D(tTint, vB.zw).rgb; diffuseColor.rgb = pow(tn, vec3(2.2)); { float l = dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1)); diffuseColor.rgb = mix(vec3(l) * (lay == 12 || lay == 17 || lay == 18 ? vec3(1.06, 1.0, 0.9) : vec3(1.0)), diffuseColor.rgb, lay == 12 || lay == 17 ? uFilm.y * uFilm.y * uFilm.y * 0.8 : uFilm.y) * pow(max(l, 0.004) / 0.16, -uFilm.x); } pane = lay == ${GLASS}; if (pane) diffuseColor.rgb = vec3(0.0); if (lay == 14 && uFilm.x > 0.0) dt.rgb = mix(vec3(dot(dt.rgb, vec3(0.3, 0.6, 0.1))) * vec3(1.06, 1.0, 0.86), dt.rgb, 0.3); /* the leaves in this photo of earth are pink */ if (lay == 5 && uFilm.x > 0.0) { dt.rgb = mix(vec3(dot(dt.rgb, vec3(0.3, 0.6, 0.1))) * vec3(1.04, 1.0, 0.94), dt.rgb, 0.45); diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1))), diffuseColor.rgb, 0.7); } /* old brick is dusty, not red */ diffuseColor.rgb *= dt.rgb * dt.rgb * 4.0;
wet = 0.0; if (uFilm.w > 0.0 && !pane && lay != 0) { // damp paving with moss in its joints, dark green feet of the walls: what makes a place old and lived in
  vec2 g = vStand.xz; float a = soft2(g * 0.55), b = soft2(g * 2.3 + 7.0), up = vFace.y;
  if (up > 0.7 && vStand.y < 0.6) { float joint = 1.0 - smoothstep(0.18, 0.55, dt.a), edge = lay == 12 ? smoothstep(3.6, 5.6, abs(g.y)) : 0.35; wet = smoothstep(0.38, 0.72, a * 0.7 + b * 0.3) * uFilm.w; float moss = lay == 14 ? 0.0 : clamp(joint * (0.25 + edge) * smoothstep(0.35, 0.62, b * 0.6 + a * 0.4) * 1.1, 0.0, 0.72) * (lay == 12 ? 1.0 : 0.55);
    diffuseColor.rgb = mix(diffuseColor.rgb * mix(0.8, 0.5, wet), vec3(0.040, 0.046, 0.020) * (0.45 + dt.a) * (close_ > 0.0 ? mix(1.0, pow(max(mic.a * 1.9, 0.05), 1.7), close_) : 1.0), moss); wet *= 1.0 - moss; }
  else if (vStand.y < 1.4 && abs(up) < 0.6) { float h = vStand.y + 0.35 * (soft2(vec2(g.x + g.y, vStand.y) * 2.6) - 0.5), k = 1.0 - smoothstep(0.05, 0.75, h); diffuseColor.rgb *= 1.0 - 0.5 * k; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.05, 0.062, 0.024) * (0.5 + dt.a), smoothstep(0.35, 0.0, h) * 0.6 * b); } }`)
        .replace('#include <roughnessmap_fragment>', `float roughnessFactor = clamp(ROUGH[min(lay, ${GLASS - 1})] + (0.5 - dt.a) * 0.12 + (lay == 13 ? smoothstep(0.55, 0.8, dt.a) * 0.5 : 0.0), 0.05, 1.0); if (lay == 12 || lay == 17) roughnessFactor = mix(roughnessFactor, mix(0.74, 0.24, wet) + 0.12 * smoothstep(0.3, 0.95, dt.a), uFilm.w); if (pane) roughnessFactor = 0.09;`)
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nif (uLamps > 0.0) { if (lay == 13) totalEmissiveRadiance += vec3(1.0, 0.45, 0.14) * uLamps * 0.1 * dt.rgb; }\nif (pane) { vec3 f = normalize(vFace), r = normalize(cross(vec3(0.0, 1.0, 0.0), f)), go = normalize(vGo); float on = step(uFilm.x > 0.0 ? 0.36 : 0.52, vTint.b); totalEmissiveRadiance += room(vB.xy, vec3(dot(go, r), go.y, -dot(go, f)), vTint.rg * 3.0, vTint.b, bL.rgb * uGain, uLamps * on * (0.6 + 0.4 * fract(vTint.b * 7.0))) * 0.9; }')
        // the photo's own relief, from its height: how it rises to the right and upward on the screen, turned into a leaning of the wall
        .replace('#include <normal_fragment_maps>', `{ vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition), n0 = normal; vec2 ax = dFdx(uvp), ay = dFdy(uvp); float px = max(length(ax), length(ay)), e = max(px, 1.0 / 1024.0) * 0.75; vec2 q = at + off; vec2 k = vec2(texture(tDetail, vec3(q + vec2(e, 0.0), vLay)).a - texture(tDetail, vec3(q - vec2(e, 0.0), vLay)).a, texture(tDetail, vec3(q + vec2(0.0, e), vLay)).a - texture(tDetail, vec3(q - vec2(0.0, e), vLay)).a) * ((pane ? 0.0 : DEEP[lay]) / (2.0 * e));
  if (uFilm.x > 0.0 && !pane) k *= 1.35; if (close_ > 0.0 && lay < ${GLASS} && lay != 13) { float s = TILE[lay] * (lay == 14 ? 1.1 : 2.6), g = max(px * s, 1.0 / 1024.0); vec2 w = at * s; k += close_ * 0.0035 * s * vec2(texture(tDetail, vec3(w + vec2(g, 0.0), 18.0)).a - mic.a, texture(tDetail, vec3(w + vec2(0.0, g), 18.0)).a - mic.a) / g; }
  vec2 dh = vec2(dot(k, ax), dot(k, ay)); vec3 r1 = cross(sy, n0), r2 = cross(n0, sx); float det = dot(sx, r1) * (gl_FrontFacing ? 1.0 : -1.0); vec3 gr = sign(det) * (dh.x * r1 + dh.y * r2); normal = normalize(abs(det) * n0 - gr); }`)
        .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replaceAll('RE_Direct( directLight', 'directLight.color *= bSun; RE_Direct( directLight'))
        // light from all round is the baked one; only its shine still comes from the sky, less of it in dark corners
        .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
irradiance = bL.rgb * uGain * PI; { vec3 up = normalize((viewMatrix * vec4(-0.45, 0.8, 0.4, 0.0)).xyz); irradiance *= clamp(1.0 + 1.5 * step(0.001, uFilm.x) * (dot(normal, up) - dot(normalize(vNormal), up)), 0.35, 1.9); } /* stones and joints are modelled by the sky in the shade too */ { float open = clamp(dot(bL.rgb, vec3(0.33)) / (uScale * 0.35), 0.0, 1.0); radiance *= pane ? 0.35 + 0.65 * open + 0.5 * step(0.001, uFilm.x) : open; } iblIrradiance = vec3(0.0);`);
    };
    return m;
  }
}
