import * as THREE from 'three';
import { NOISE } from '../next/cine';

/** short grass and dug earth, close enough to stand on: foot/lawn.webp holds the light and dark of photographed grass (red), of dry clods (green) and how yellow a blade is (blue) */
export function lawn() {
  const t = new THREE.TextureLoader().load('foot/lawn.webp', () => { on.value = 1; }), on = { value: 0 }, m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, envMapIntensity: 0.6 }); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4;
  m.onBeforeCompile = (s) => { s.uniforms.tLawn = { value: t }; s.uniforms.uOn = on; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float earth; varying vec3 vYd; varying float vEarth;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvYd = position; vEarth = earth;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform sampler2D tLawn; uniform float uOn; varying vec3 vYd; varying float vEarth; ${NOISE}`).replace('#include <color_fragment>', `#include <color_fragment>
{ vec2 p = vYd.xz, q = vec2(p.x * 0.80 - p.y * 0.60, p.x * 0.60 + p.y * 0.80); vec3 a = texture2D(tLawn, p * 0.86).rgb, b = texture2D(tLawn, q * 0.53 + 0.37).rgb; float k = smoothstep(0.35, 0.65, n3(vYd * 0.9)), e = smoothstep(0.25, 0.75, vEarth + (a.r - 0.5) * 0.7);
  vec3 g = mix(a, b, k); float c = texture2D(tLawn, p * 0.95).g; vec3 grass = mix(vec3(1.02, 0.98, 0.70), vec3(0.72, 1.00, 0.62), smoothstep(0.15, 0.6, g.b)) * (0.25 + 2.1 * g.r * g.r + 0.25 * g.r) * (0.75 + 0.5 * n3(vYd * 0.55));
  vec3 soil = vec3(0.30 + 2.4 * c * c) * (0.8 + 0.4 * n3(vYd * 1.7)); diffuseColor.rgb *= mix(vec3(1.0), mix(grass, soil, e), uOn); /* measured on photos of meadows: grass is more straw than emerald */ diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1))) * vec3(1.08, 1.0, 0.60), diffuseColor.rgb, 0.4) * 1.08, 1.0 - e); }`); }; m.customProgramCacheKey = () => 'lawn2'; return m;
}
