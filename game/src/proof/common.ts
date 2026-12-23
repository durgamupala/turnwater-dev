import * as THREE from 'three';
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const rng = (s: number) => () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
/** the air of picture B; uSun and uFlash are shared by every material */
export const HAZE = /* glsl */ `uniform vec3 uSun; uniform vec4 uBlast, uHit;
  vec3 haze(vec3 col, vec3 w){ vec3 d = w - cameraPosition; float L = length(d), t = 1.0 - exp(-max(L - 35.0, 0.0) / 400.0); t *= .38 + .62 * exp(-max(w.y, 0.0) / 70.0); t = min(t, .93); float k = pow(max(dot(d / L, uSun), 0.0), 20.0); return mix(col, mix(vec3(.10,.14,.17), vec3(1.0,.47,.18), k), t); }`;
export const ss = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
