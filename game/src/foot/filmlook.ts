import { DEEP } from './deeper';
import * as THREE from 'three';
import { along, field, flowers, Grass, soil, type Tuft } from './grass';

/* The look, all that is not in the walls themselves (those are in baked.ts): the light of both hours, the last colour step, how to calm a thing that comes from a photo or a scan, and where grass grows.
   Target (26 Dec): a real photograph. Order of work: every single thing real and neutral by itself, then ONE film grade over the whole picture (FINISH). */
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** what changes in MOOD of walk.ts; the rest of a mood stays */
export const FILM = {
  /** Baked.film by default, see baked.ts. Every thing keeps the colour it was photographed in: the look of a film is one last step, FINISH below */ film: [0.08, 0.8, 0, 1] as [number, number, number, number],
  morning: { sunC: C(1, 0.91, 0.76), sunK: 5.4, cool: C(0.42, 0.48, 0.56), warm: C(0.46, 0.42, 0.36), haze: 0.0016, out: 1.02, sky: { zenith: C(0.13, 0.27, 0.56), mid: C(0.34, 0.50, 0.74), low: C(0.72, 0.79, 0.86), glow: C(1.05, 0.95, 0.80), cloudLit: C(1.45, 1.38, 1.30), cloudDark: C(0.52, 0.55, 0.60), ground: C(0.15, 0.145, 0.135), cover: 0.56 } },
  evening: { sunC: C(1, 0.66, 0.42), sunK: 2, cool: C(0.20, 0.23, 0.30), warm: C(0.42, 0.33, 0.27), haze: 0.0026, out: 2, sky: { zenith: C(0.075, 0.115, 0.21), mid: C(0.24, 0.29, 0.40), low: C(0.66, 0.55, 0.48), glow: C(1.05, 0.64, 0.36), cloudLit: C(0.90, 0.62, 0.46), cloudDark: C(0.14, 0.15, 0.19), cover: 0.55 } },
  /** the grass morning: no sun, white air, the far houses are only shapes */
  mist: { sunC: C(1, 0.98, 0.95), sunK: 0.35, cool: C(0.47, 0.49, 0.51), warm: C(0.53, 0.53, 0.52), haze: 0.04, from: 5, film: [0.08, 0.75, 0, 0.9] as [number, number, number, number], out: 1.0, sky: { zenith: C(0.54, 0.57, 0.61), mid: C(0.64, 0.66, 0.68), low: C(0.66, 0.67, 0.68), glow: C(0.70, 0.695, 0.68), cloudLit: C(0.70, 0.705, 0.71), cloudDark: C(0.59, 0.60, 0.62), cover: 0.3 } },
};
/** baked walls: hour.sky, hour.lamps; grass: Grass.sky; hills(near, far, at). In the shade the light is the sky's, and that is blue: measured on 48 photos of real streets */
export const HOUR = {
  morning: { walls: C(0.79, 0.79, 0.815), lamps: 0.22, grass: C(0.51, 0.55, 0.59), hills: [C(0.15, 0.17, 0.18), C(0.50, 0.55, 0.61)] },
  evening: { walls: C(0.305, 0.325, 0.37), lamps: 0.85, grass: C(0.255, 0.28, 0.33), hills: [C(0.080, 0.090, 0.105), C(0.30, 0.31, 0.35)] },
  mist: { walls: C(0.78, 0.81, 0.84), lamps: 0.12, grass: C(0.49, 0.52, 0.54), hills: null },
};
/** THE LAST STEP, for GRADE() of cine.ts: the look of the whole game as a film is graded after it is shot. All of it is here, so that it can be tuned or switched off (?plain): the materials and the light above stay neutral. Shade a breath cooler, light a breath warmer, the contrast of film, light that spills a little */
const PLAIN = typeof location !== 'undefined' && new URLSearchParams(location.search).has('plain');
export const FINISH = PLAIN ? { exposure: 1, bloom: 0, threshold: 9, shafts: 0, shadow: C(1, 1, 1), light: C(1, 1, 1), sat: 1, contrast: 1, vignette: 0, grain: 0 }
  : { exposure: 1, bloom: 0.42, threshold: 1.25, shafts: 0.22, shadow: C(0.985, 1.0, 1.025), light: C(1.02, 1.0, 0.97), sat: 1.08, contrast: 1.32, vignette: 0.12, grain: 0.008 };
/** the lens: from how many metres things go soft, where it is full, how much; out of doors and in a room */ export const LENS: Record<'out' | 'in' | 'aim', [number, number, number]> = { out: [60, 400, 0.10], in: [5.5, 26, 0.85], aim: [40, 120, 0.4] };
/** things with their own photo (crates, sandbags, barrels, the car): less colour, a little darker. `age` = how weathered: dust that lies on top, dirt climbing from the ground, sun-bleached and damp patches, no two alike, no varnish. Safe to call twice, and with a material that already has a shader of its own */
export function calm(root: THREE.Object3D, colour = 0.85, bright = 0.92, age = 0) {
  root.traverse((o) => { const l = (o as THREE.Mesh).material; for (const m of Array.isArray(l) ? l : l ? [l] : []) { const s = m as THREE.MeshStandardMaterial; if (!s.isMeshStandardMaterial || s.userData.u || s.userData.calm) continue; s.userData.calm = true; const was = s.onBeforeCompile.bind(s), key = s.customProgramCacheKey.bind(s);
    s.onBeforeCompile = (p, r) => { was(p, r); p.fragmentShader = p.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>\n{ float l = dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1)); diffuseColor.rgb = mix(vec3(l), diffuseColor.rgb, ${colour.toFixed(3)}) * ${bright.toFixed(3)}; { vec3 q = diffuseColor.rgb; float red = smoothstep(0.35, 0.6, (q.r - q.g) / max(q.r, 1e-3)) * smoothstep(0.5, 0.25, (q.g - q.b) / max(q.r - q.b, 1e-3)); diffuseColor.rgb = mix(q, l * ${bright.toFixed(3)} * vec3(0.95, 1.02, 0.80), red * 0.85); } /* red belongs to the kite */ }`); if (age && !s.alphaTest) weather(p, age); }; s.customProgramCacheKey = () => `${key()}|calm${colour},${bright},${age}`; s.needsUpdate = true; } });
}
function weather(p: THREE.WebGLProgramParametersWithUniforms, age: number) {
  p.vertexShader = p.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOldAt, vOldUp, vOldId;').replace('#include <project_vertex>', `#include <project_vertex>
{ mat4 M = modelMatrix;
#ifdef USE_INSTANCING
  M = modelMatrix * instanceMatrix;
#endif
  vOldAt = (M * vec4(transformed, 1.0)).xyz; vOldUp = mat3(M) * objectNormal; vOldId = M[3].xyz; }`);
  p.fragmentShader = p.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vOldAt, vOldUp, vOldId; float oldH(vec3 q) { q = fract(q * 0.1031); q += dot(q, q.zyx + 31.32); return fract((q.x + q.y) * q.z); }
float oldN(vec3 q) { vec3 i = floor(q), f = fract(q); f = f * f * (3.0 - 2.0 * f); vec2 e = vec2(0.0, 1.0); return mix(mix(mix(oldH(i), oldH(i + e.yxx), f.x), mix(oldH(i + e.xyx), oldH(i + e.yyx), f.x), f.y), mix(mix(oldH(i + e.xxy), oldH(i + e.yxy), f.x), mix(oldH(i + e.xyy), oldH(i + e.yyy), f.x), f.y), f.z); }`)
    .replace('#include <color_fragment>', `#include <color_fragment>
float oldK; { float up = normalize(vOldUp).y, a = oldN(vOldAt * 3.1), b = oldN(vOldAt * 13.0), l = dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1)), own = oldH(floor(vOldId * 20.0)), foot = 1.0 - smoothstep(0.0, 0.32, vOldAt.y - 0.12 + (b - 0.5) * 0.18); oldK = ${age.toFixed(2)};
  vec3 grey = vec3(l) * vec3(1.03, 1.0, 0.94); diffuseColor.rgb = mix(diffuseColor.rgb, grey, oldK * (0.25 + 0.45 * smoothstep(0.35, 0.75, a) + 0.2 * own)) * mix(1.0, 0.68 + 0.5 * a + 0.22 * b, oldK) * (0.86 + 0.24 * own);
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.17, 0.145, 0.11), oldK * smoothstep(0.55, 0.95, up) * (0.22 + 0.34 * b)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.060, 0.050, 0.034), oldK * foot * 0.62); }`)
    .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, max(roughnessFactor, 0.86), oldK);');
}
/** where grass grows in the first street: from (s, w) to (s, w), tufts a metre, how wide */
const EDGES: [number, number, number, number, number, number][] = [[-8, 5.42, 27, 5.42, 22, 0.05], [31, 5.42, 60, 5.42, 22, 0.05], [-8, -5.42, 60, -5.42, 16, 0.06], [-8, 7.6, 8.6, 7.6, 60, 0.07], [16, 7.6, 27, 7.6, 60, 0.07], [31, 7.6, 60, 7.6, 60, 0.07], [-8, -7.6, 8, -7.6, 60, 0.07], [8, -7.18, 11.6, -7.18, 45, 0.05], [14, -7.18, 20, -7.18, 45, 0.05], [22.6, -7.6, 60, -7.6, 60, 0.07], [-4, 18.55, 66, 18.55, 14, 0.12], [-4, 22.2, 66, 22.2, 14, 0.12]];
export function streetGrass(wx: (s: number) => number, wz: (w: number) => number, ground: (x: number, z: number) => number): Tuft[] {
  const out: Tuft[] = []; let seed = 11; for (const [s0, w0, s1, w1, thick, wide] of EDGES) { const n = Math.max(1, Math.round(Math.hypot(s1 - s0, w1 - w0) / 6)); for (let i = 0; i < n; i++) { const P = (k: number, y: number) => new THREE.Vector3(wx(s0 + (s1 - s0) * k), y, wz(w0 + (w1 - w0) * k)), m = P((i + 0.5) / n, 0), y = ground(m.x, m.z); along(P(i / n, y), P((i + 1) / n, y), ++seed * 131, thick, wide, out); } } return out;
}
type Map1 = (k: number) => number; type Ground = (x: number, z: number) => number;
/** the empty plot with its long grass: earth, grass, and small tufts that creep out over the pavement. s0..s1 along the street, w0 = the edge you see it from, w1 = its back. Give `grass.sky` the hour's light, call grass.update each frame */
export function plot(wx: Map1, wz: Map1, ground: Ground, [s0, s1]: readonly [number, number], w0: number, w1: number): { root: THREE.Group; grass: Grass } {
  const at = (s: number, w: number) => new THREE.Vector3(wx(s), ground(wx(s), wz(w)), wz(w)), a = at(s0 + 0.05, w0), b = at(s1 - 0.05, w1), front = Math.sign(a.z - b.z) as 1 | -1, tufts = field(a.clone().setZ(a.z - front * 0.3), b, ground);
  for (const [w, thick, wide] of [[w0 + 0.1, 70, 0.32], [w0 - 0.35, 26, 0.3]] as const) for (let i = 0; i < 4; i++) along(at(s0 + (s1 - s0) * i / 4, w), at(s0 + (s1 - s0) * (i + 1) / 4, w), 500 + i * 77 + Math.round(w * 10), thick, wide, tufts);
  const grass = new Grass(tufts), root = new THREE.Group(); root.name = 'plot'; root.add(soil(a, b, ground, front), grass.mesh); return { root, grass };
}
/** window boxes on the other houses, as town.py writes them to boxes.json: s, w, height of the earth, length */
const SILLS: [number, number, number, number][] = [[-0.33, 6.46, 1.1, 0.76], [7.23, 15.72, 4.25, 0.76], [17.64, 6.46, 7.15, 0.92], [25.67, 6.46, 7.15, 0.92], [18.08, 15.56, 1.1, 0.92], [21.65, 15.56, 4.1, 0.92], [25.22, 15.56, 4.1, 0.92], [18.08, 15.56, 7.15, 0.92], [21.65, 15.56, 7.15, 0.92], [25.22, 15.56, 7.15, 0.92], [42.25, -6.41, 7.15, 0.75], [49.37, -6.24, 4.2, 0.84], [46.79, 22.62, 1.1, 0.92], [54.52, 22.62, 1.1, 0.92], [54.52, 22.62, 4.05, 0.92]];
/** the same on your own row as deep.py builds it (?deep) */
const DEEPSILLS: [number, number, number, number][] = [[3.93, -6.3, 4.39, 0.78], [32.46, -6.3, 4.39, 0.77], [37.53, -6.3, 4.39, 0.77]];
/** what grows in the two window boxes of your own house (piece `home`), and in the neighbours' */
export function boxes(wx: Map1, wz: Map1, y: number): { tufts: Tuft[]; blooms: THREE.InstancedMesh } {
  const tufts: Tuft[] = [], at: { x: number; y: number; z: number }[] = []; let seed = 17; const r = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (const s of [10.25, 17.7]) { for (let i = 0; i < 26; i++) tufts.push({ x: wx(s + (r() - 0.5) * 1.24), y: y + 1.08, z: wz(-7.07 + (r() - 0.5) * 0.14), size: 0.07 + r() * 0.05 }); for (let i = 0; i < 34; i++) at.push({ x: wx(s + (r() - 0.5) * 1.3), y: y + 1.13 + r() * 0.12, z: wz(-7.05 + (r() - 0.35) * 0.2) }); }
  const { near, far } = DEEP /* no boxes on the far row in real depth: the old ones would hang in the air */, sills = [...SILLS.filter(([, w]) => !(near && w < 0) && !(far && w > 0 && w < 7)), ...(near ? DEEPSILLS : [])];
  for (const [s, w, h, L] of sills) { const n = Math.round(L * 18); for (let i = 0; i < n; i++) tufts.push({ x: wx(s + (r() - 0.5) * L), y: y + h - 0.02, z: wz(w + (r() - 0.5) * 0.12), size: 0.06 + r() * 0.07 }); for (let i = 0; i < n; i++) at.push({ x: wx(s + (r() - 0.5) * L), y: y + h + 0.02 + r() * 0.13, z: wz(w + (r() - 0.5) * 0.2) }); }
  return { tufts, blooms: flowers(at, [C(0.55, 0.30, 0.34), C(0.66, 0.46, 0.44), C(0.74, 0.67, 0.56), C(0.34, 0.30, 0.46)]) };
}
