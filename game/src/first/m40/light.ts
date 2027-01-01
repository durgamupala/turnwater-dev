import * as THREE from 'three';
import { airOn } from '../../next/cine';
import { H, HU, HZ, LAMPS, N, TOP, WU, WZ, X } from './plan';
/* The light in the library: eight green-shaded lamps on every floor and up to twelve fires, worked out at every corner of everything that's drawn, without a single real lamp or shadow. Outside the walls the sky does it as always. */
export const FIRES = 12, U = { lamp: { value: new Array(N).fill(1) as number[] }, fire: { value: Array.from({ length: FIRES }, () => new THREE.Vector4(0, -99, 0, 0)) }, amb: { value: 1 }, t: { value: 0 }, wet: { value: 0 }, dawn: { value: 0 }, soot: { value: 0 } };
const f = (v: number) => v.toFixed(3);
const HEAD = `uniform float uLamp[${N}]; uniform vec4 uFire[${FIRES}]; uniform float uAmb, uDawn; varying vec3 vGlow, vAt; varying float vIn;
vec3 glowAt(vec3 p, vec3 n){ vec3 q = p + n * 0.12; float in40 = step(abs(q.x), ${f(HU + 0.04)}) * step(abs(q.z), ${f(HZ + 0.04)}) * step(q.y, ${f(TOP + 3.1)}); vIn = in40; if (in40 < 0.5) return vec3(0.0); int k = int(clamp(floor((q.y + 0.06) / ${f(H)}), 0.0, ${f(N - 1)})); float y0 = float(k) * ${f(H)}, on = 0.0; for (int i = 0; i < ${N}; i++) if (i == k) on = uLamp[i];
  vec3 s = vec3(0.060, 0.056, 0.055) * uAmb; float well = smoothstep(${f(WU + 3.5)}, ${f(WU - 0.5)}, abs(q.x)) * smoothstep(${f(WZ + 3)}, ${f(WZ - 0.5)}, abs(q.z)); s += vec3(0.052, 0.055, 0.060) * well * (0.5 + 0.5 * n.y + 0.5) + vec3(0.30, 0.27, 0.22) * uDawn * (0.4 + well);
  float a = 0.0; vec3 d; float l; ${LAMPS.map(([u, h, z]) => `d = vec3(${f(u)}, y0 + ${f(h)}, ${f(z)}) - q; l = length(d); a += max(0.10, 0.18 + 0.82 * dot(n, d) / l) * 2.35 / (1.0 + 0.42 * l * l);`).join(' ')}
  s += vec3(1.0, 0.77, 0.47) * a * on;
  for (int i = 0; i < ${FIRES}; i++) { vec4 w = uFire[i]; if (w.w <= 0.0) continue; d = w.xyz - q; l = length(d); float far = abs(d.y) > 3.3 ? 0.16 + 0.5 * well : 1.0; s += vec3(1.0, 0.43, 0.13) * w.w * far * max(0.14, 0.25 + 0.75 * dot(n, d) / l) * 2.9 / (1.0 + 0.30 * l * l); }
  return s / (1.0 + 0.30 * max(s.r, s.g)); }`;
/** hooks the light into a material */
export function lit<T extends THREE.MeshStandardMaterial>(m: T, name: string, vert = '', frag = '', decl = ''): T { airOn(new THREE.Mesh(new THREE.BufferGeometry(), m)); const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey.bind(m); m.onBeforeCompile = (s, r) => { was(s, r); Object.assign(s.uniforms, { uLamp: U.lamp, uFire: U.fire, uAmb: U.amb, uDawn: U.dawn, uT40: U.t, uSoot: U.soot });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${HEAD}\n${decl}`).replace('#include <project_vertex>', `${vert}
{ vec4 w40 = vec4(transformed, 1.0); vec3 n40 = objectNormal;
#ifdef USE_INSTANCING
w40 = instanceMatrix * w40; n40 = mat3(instanceMatrix) * n40;
#endif
vec3 p40 = (modelMatrix * w40).xyz - vec3(${f(X)}, 0.0, 0.0); vAt = p40; vGlow = glowAt(p40, normalize(mat3(modelMatrix) * n40)); }
#include <project_vertex>`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vGlow, vAt; varying float vIn; uniform float uT40;\n${decl.replace(/attribute[^;]*;/g, '')}`).replace('#include <color_fragment>', `#include <color_fragment>\n${frag}`).replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
if (vIn > 0.02) { vec3 gn = abs(normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition)) * mat3(viewMatrix))); float h40 = vAt.y - ${f(H)} * floor((vAt.y + 0.05) / ${f(H)}); float od = 1.0 - 0.42 * exp(-max(min(h40, ${f(H - 0.34)} - h40), 0.0) / 0.22) * (1.0 - smoothstep(0.4, 0.8, gn.y)); od *= 1.0 - 0.40 * (exp(-max(${f(HU)} - abs(vAt.x), 0.0) / 0.3) * (1.0 - smoothstep(0.4, 0.8, gn.x)) + exp(-max(${f(HZ)} - abs(vAt.z), 0.0) / 0.3) * (1.0 - smoothstep(0.4, 0.8, gn.z)));
  vec3 g40 = vGlow * od; { /* firelight runs over walls and ceiling */ float fire40 = smoothstep(2.3, 4.5, vGlow.r / max(vGlow.b, 0.01)); if (fire40 > 0.01) { vec3 w = vAt * 1.1 + vec3(0.0, -uT40 * 2.1, uT40 * 0.7); float q = sin(w.x * 1.7 + 1.3 * sin(w.y * 1.3 + uT40 * 3.1)) * sin(w.z * 1.9 + 1.1 * sin(w.x * 1.1 - uT40 * 2.3)) * 0.5 + sin(w.y * 2.3 + w.x + uT40 * 5.0) * 0.25; g40 *= 1.0 + fire40 * 0.34 * q; } } float lum = dot(g40, vec3(0.33)); reflectedLight.directDiffuse *= 1.0 - vIn; reflectedLight.directSpecular *= 1.0 - vIn; reflectedLight.indirectDiffuse = mix(reflectedLight.indirectDiffuse, diffuseColor.rgb * g40, vIn); reflectedLight.indirectSpecular = mix(reflectedLight.indirectSpecular, vec3(0.045, 0.040, 0.032) * lum * (1.0 - 0.7 * material.roughness), vIn); }`); }; m.customProgramCacheKey = () => key() + '|lib40' + name; return m; }
