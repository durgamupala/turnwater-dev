import type * as THREE from 'three';
import { NOISE } from '../next/cine';
/* Plain coloured things become real stuff: old wood with its grain and staves, painted iron that is chipped and rusty at the edges, linen in folds. No pictures: worked out from where a point lies on the thing, so nothing more has to be loaded. */
const BUMP = `vec3 bumped(vec3 n, vec3 vp, float h, float s){ vec3 a = dFdx(vp), b = dFdy(vp), r1 = cross(b, n), r2 = cross(n, a); float d = dot(a, r1); vec3 g = sign(d) * (dFdx(h) * r1 + dFdy(h) * r2); return normalize(abs(d) * n - s * g + 1e-9 * n); }`;
export function worn(m: THREE.MeshStandardMaterial, what: 'things' | 'iron' | 'linen') {
  const prev = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey.bind(m); m.customProgramCacheKey = () => key() + '|worn-' + what;
  m.onBeforeCompile = (s, r) => { prev(s, r); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOn, vOnN;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOn = position; vOnN = normal;');
    const head = `#include <common>\nvarying vec3 vOn, vOnN; float wornH, wornR; ${s.fragmentShader.includes('float n3(') ? '' : NOISE} ${BUMP}`;
    const body = what === 'linen' ? `{ vec3 p = vOn * vec3(26.0, 9.0, 9.0); float f = n3(p + 2.2 * n3(vOn * 14.0)), g = n3(vOn * vec3(60.0, 30.0, 30.0) + 7.0), fold = 1.0 - abs(2.0 * f - 1.0); wornH = fold * fold * 0.0042 + g * 0.0010; wornR = 0.0; diffuseColor.rgb *= (0.70 + 0.32 * smoothstep(0.1, 0.8, fold)) * (0.93 + 0.1 * g); float dirt = smoothstep(0.52, 0.8, n3(vOn * 11.0 + 3.0)); diffuseColor.rgb *= mix(vec3(1.0), vec3(0.72, 0.62, 0.50), dirt * 0.7); }`
      : `{ vec3 c = diffuseColor.rgb; float mx = max(c.r, max(c.g, c.b)), mn = min(c.r, min(c.g, c.b)), lum = dot(c, vec3(0.3, 0.6, 0.1)); vec3 n = abs(normalize(vOnN));
        ${what === 'iron' ? 'float wood = 0.0;' : '/* grey or brown and not dark: old wood. Dark: its iron bands. Green or blue: paint */ float wood = smoothstep(0.035, 0.07, lum) * step(c.b, c.g + 0.02) * step(c.g, c.r + 0.012);'}
        float big = n3(vOn * 2.6), mid = n3(vOn * 9.0 + 5.0), fine = n3(vOn * 47.0);
        float up = n.y > 0.7 ? 0.0 : 1.0; vec3 q = up > 0.5 ? vec3(vOn.x * 34.0, vOn.y * 2.4, vOn.z * 34.0) : vec3(vOn.x * 34.0, vOn.y * 6.0, vOn.z * 3.0); float grain = n3(q + 1.6 * n3(vOn * 4.0)), split = smoothstep(0.80, 0.93, n3(q * vec3(1.0, 0.6, 1.0) + 40.0));
        vec3 w = c * mix(vec3(0.72, 0.58, 0.43), vec3(1.24, 1.02, 0.78), grain) * (0.72 + 0.5 * big); w *= 1.0 - 0.65 * split; w = mix(w, w * vec3(0.55, 0.52, 0.46), smoothstep(0.55, 0.8, mid) * 0.6);
        float chip = smoothstep(0.60, 0.70, mid * 0.65 + fine * 0.35), rust = smoothstep(0.52, 0.78, big * 0.55 + mid * 0.45); vec3 k = c * (0.74 + 0.5 * mid) * (0.9 + 0.2 * fine); k = mix(k, vec3(0.115, 0.052, 0.024) * (0.6 + 0.8 * fine), rust * 0.62); k = mix(k, vec3(0.16, 0.15, 0.14), chip * 0.5 * (1.0 - rust));
        diffuseColor.rgb = mix(k, w, wood); wornH = mix(-chip * 0.0011 + fine * 0.0005 + rust * mid * 0.0012, grain * 0.0028 - split * 0.0045, wood); wornR = mix(rust * 0.35 - chip * 0.12, 0.02 + 0.08 * grain, wood); }`;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', head).replace('#include <color_fragment>', '#include <color_fragment>\n' + body).replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor + wornR, 0.25, 1.0);').replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = bumped(normal, -vViewPosition, wornH, 1.0);'); };
}
