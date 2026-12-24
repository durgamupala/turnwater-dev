import * as THREE from 'three';
import { along, type Tuft } from './grass';

/* The animated-film look, all that is not in the walls themselves (those are in baked.ts): the light of both hours, the last colour step, how to calm a thing that comes from a photo or a scan, and where grass grows.
   Target: the speaking scenes, project files turnwater/speaking_scenes/tove_full.jpg. Recipe: turnwater/film_look/RECIPE.md. */
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** what changes in MOOD of walk.ts; the rest of a mood stays */
export const FILM = {
  morning: { sunC: C(1, 0.76, 0.52), sunK: 4.4, cool: C(0.66, 0.62, 0.57), warm: C(1.1, 0.78, 0.5), haze: 0.0065, out: 1.05, sky: { zenith: C(0.34, 0.40, 0.48), mid: C(0.72, 0.69, 0.64), low: C(1.05, 0.90, 0.74), glow: C(1.2, 0.85, 0.5), cloudLit: C(1.25, 1.08, 0.88), cloudDark: C(0.55, 0.54, 0.55), cover: 0.36 } },
  evening: { sunC: C(1, 0.6, 0.34), sunK: 2, cool: C(0.25, 0.235, 0.225), warm: C(0.6, 0.36, 0.2), haze: 0.0045, out: 2, sky: { zenith: C(0.10, 0.12, 0.17), mid: C(0.33, 0.31, 0.30), low: C(0.74, 0.56, 0.42), glow: C(1.1, 0.6, 0.28), cloudLit: C(0.8, 0.52, 0.36), cloudDark: C(0.17, 0.16, 0.18), cover: 0.36 } },
};
/** baked walls: hour.sky, hour.lamps; grass: Grass.sky; hills(near, far, at) */
export const HOUR = {
  morning: { walls: C(1.12, 1.09, 1.0), lamps: 0, grass: C(0.8, 0.78, 0.72), hills: [C(0.24, 0.26, 0.26), C(1.0, 0.88, 0.74)] },
  evening: { walls: C(0.33, 0.315, 0.295), lamps: 0.85, grass: C(0.30, 0.28, 0.26), hills: [C(0.10, 0.105, 0.115), C(0.62, 0.49, 0.39)] },
};
/** for GRADE() of cine.ts, outdoors */
export const FINISH = { exposure: 1, bloom: 0.55, threshold: 1.25, shafts: 0.28, shadow: C(0.98, 1.0, 1.02), light: C(1.03, 1.0, 0.95), sat: 1, contrast: 1.3, vignette: 0.22, grain: 0.008 };
/** things with their own photo (crates, sandbags, barrels, the car): less colour, a little darker. Safe to call twice, and with a material that already has a shader of its own */
export function calm(root: THREE.Object3D, colour = 0.68, bright = 0.86) {
  root.traverse((o) => { const l = (o as THREE.Mesh).material; for (const m of Array.isArray(l) ? l : l ? [l] : []) { const s = m as THREE.MeshStandardMaterial; if (!s.isMeshStandardMaterial || s.userData.u || s.userData.calm) continue; s.userData.calm = true; const was = s.onBeforeCompile.bind(s), key = s.customProgramCacheKey.bind(s);
    s.onBeforeCompile = (p, r) => { was(p, r); p.fragmentShader = p.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>\n{ float l = dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1)); diffuseColor.rgb = mix(vec3(l), diffuseColor.rgb, ${colour.toFixed(3)}) * ${bright.toFixed(3)}; }`); }; s.customProgramCacheKey = () => `${key()}|calm${colour},${bright}`; s.needsUpdate = true; } });
}
/** where grass grows in the first street: from (s, w) to (s, w), tufts a metre, how wide */
const EDGES: [number, number, number, number, number, number][] = [[-8, 5.42, 27, 5.42, 22, 0.05], [31, 5.42, 60, 5.42, 22, 0.05], [-8, -5.42, 60, -5.42, 16, 0.06], [-8, 7.6, 8.6, 7.6, 60, 0.07], [16, 7.6, 27, 7.6, 60, 0.07], [31, 7.6, 60, 7.6, 60, 0.07], [-8, -7.6, 60, -7.6, 60, 0.07], [-4, 18.55, 66, 18.55, 14, 0.12], [-4, 22.2, 66, 22.2, 14, 0.12]];
export function streetGrass(wx: (s: number) => number, wz: (w: number) => number, ground: (x: number, z: number) => number): Tuft[] {
  const out: Tuft[] = []; let seed = 11; for (const [s0, w0, s1, w1, thick, wide] of EDGES) { const n = Math.max(1, Math.round(Math.hypot(s1 - s0, w1 - w0) / 6)); for (let i = 0; i < n; i++) { const P = (k: number, y: number) => new THREE.Vector3(wx(s0 + (s1 - s0) * k), y, wz(w0 + (w1 - w0) * k)), m = P((i + 0.5) / n, 0), y = ground(m.x, m.z); along(P(i / n, y), P((i + 1) / n, y), ++seed * 131, thick, wide, out); } } return out;
}
