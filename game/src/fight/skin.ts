// The Hollow's look: skin shader and rim colours. Owned by the art director thread ("Give the fights a blockbuster look");
// fight.ts only drives the uniforms (uCut dissolve, uRim telegraph, uIce frozen, uGlow night level, uGhost echo dither).
import * as THREE from 'three';
export type HollowU = { uCut: { value: number }; uRim: { value: THREE.Color }; uGlow: { value: number }; uIce: { value: number }; uT: { value: number }; uGhost: { value: number } };
export const COLD = new THREE.Color(0.35, 0.55, 1.0), HOT = new THREE.Color(1.7, 0.32, 0.04), GOLD = new THREE.Color(1.9, 1.25, 0.5);

/** the Hollow skin: the body's own normals and silhouette, albedo near black, a fresnel rim, noise dissolve, ice tint, ghost dither */
export function hollowSkin(root: THREE.Object3D, rim: THREE.Color, ghost = 0): HollowU {
  const u: HollowU = { uCut: { value: 1 }, uRim: { value: rim.clone() }, uGlow: { value: 1 }, uIce: { value: 0 }, uT: { value: 0 }, uGhost: { value: ghost } };
  root.traverse((o) => {
    const m = o as THREE.SkinnedMesh; if (!m.isMesh) return; m.castShadow = true; m.receiveShadow = false; m.frustumCulled = false;
    const src = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.MeshStandardMaterial;
    const c = new THREE.MeshStandardMaterial({ color: new THREE.Color(0.012, 0.013, 0.018), roughness: 1, metalness: 0, envMapIntensity: 0, normalMap: null });
    /* fully rough and no environment: a sheen on muscle under firelight read as bare skin (launch gate 22 Dec) */ void src;
    c.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, u);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vHw;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvHw = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
        varying vec3 vHw; uniform float uCut, uGlow, uIce, uT, uGhost; uniform vec3 uRim;
        float hwH(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
        float hwN(vec3 x){ vec3 i = floor(x), f = fract(x), s = f * f * (3.0 - 2.0 * f);
          return mix(mix(mix(hwH(i), hwH(i + vec3(1,0,0)), s.x), mix(hwH(i + vec3(0,1,0)), hwH(i + vec3(1,1,0)), s.x), s.y),
                     mix(mix(hwH(i + vec3(0,0,1)), hwH(i + vec3(1,0,1)), s.x), mix(hwH(i + vec3(0,1,1)), hwH(i + vec3(1,1,1)), s.x), s.y), s.z); }`)
        .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        float hwn = hwN(vHw * 7.0 + vec3(0.0, uT * 0.6, 0.0));
        if (hwn < uCut * 1.1 - 0.05) discard;
        if (uGhost > 0.0 && hwH(floor(gl_FragCoord.xyz * vec3(1.0, 1.0, 0.0)) + floor(uT * 30.0)) < uGhost) discard;
        float hwEdge = 1.0 - smoothstep(0.0, 0.06, hwn - (uCut * 1.1 - 0.05));`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        vec3 hwV = normalize(vViewPosition); float hwR = pow(1.0 - clamp(abs(dot(normalize(vNormal), hwV)), 0.0, 1.0), 4.5);   // a thin rim: a wide one filled the body and read as bare skin up close (launch gate 22 Dec)
        float hwF = 0.82 + 0.18 * sin(uT * 23.0 + vHw.y * 9.0);   // they flicker between moments
        /* hairline cold cracks over the body, so it reads as something unmade, never as a person */
        float hwK = 1.0 - smoothstep(0.0, 0.035, abs(hwN(vHw * 3.1) - 0.5));
        totalEmissiveRadiance += vec3(0.05, 0.09, 0.16) * hwK * uGlow;
        totalEmissiveRadiance += (uRim * hwR * 1.6 * hwF + uRim * hwEdge * step(0.01, uCut) * 3.0) * uGlow
          + vec3(0.55, 0.8, 1.0) * uIce * (0.12 + hwR * 0.8) * uGlow;`);   // dimmer: the frost shell (timefx) carries the frozen look
    };
    c.customProgramCacheKey = () => 'hollow';
    m.material = c;
  });
  return u;
}
