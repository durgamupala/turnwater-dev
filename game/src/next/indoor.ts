import * as THREE from 'three';
import { AIR, hookAir } from './cine';
import { HOME } from './town';

/* Daylight indoors. A room is lit by its windows: every surface in the house adds up the sky it can see through each pane, darkens in
   the corners, and mirrors the bright pane if it is glossy. No baking and no download, so doors, food and a passing hand are lit the same way. */
export interface Pane { /** centre, house frame */ p: [number, number, number]; /** into the room */ n: [number, number, number]; w: number; h: number }
export const WALL_X = 1.67, IN = { x0: -5.7, x1: 5.7, z0: -4.2, z1: 4.2, h: 2.75 };   // the house's rooms, house frame; the wall at WALL_X divides day room and bedroom
const MAX = 7, LAMPS = 3;
export const INDOOR = {
  uPp: { value: Array.from({ length: MAX }, () => new THREE.Vector4()) }, /** xyz normal */ uPn: { value: Array.from({ length: MAX }, () => new THREE.Vector4()) }, uPc: { value: Array.from({ length: MAX }, () => new THREE.Color()) },
  uLp: { value: Array.from({ length: LAMPS }, () => new THREE.Vector4(0, -99, 0, 1)) }, uLc: { value: Array.from({ length: LAMPS }, () => new THREE.Color(0, 0, 0)) }, uHm: { value: new THREE.Vector3() }, uAmb: { value: new THREE.Color(0.1, 0.1, 0.1) }, uDay: { value: 1 }, /** where the sun lies on the floor, and the light it throws back into the room */ uSb: { value: Array.from({ length: 3 }, () => new THREE.Vector4(0, -99, 0, 0)) }, uSc: { value: new THREE.Color(0, 0, 0) }, /** the colour of the air in the rooms */ uHue: { value: new THREE.Color(1, 1, 1) },
};
export function setPanes(P: Pane[], floor: number, sky: (n: THREE.Vector3) => THREE.Color) {
  INDOOR.uHm.value.set(HOME.x, floor, HOME.z); P.forEach((q, i) => { INDOOR.uPp.value[i].set(HOME.x + q.p[0], floor + q.p[1], HOME.z + q.p[2], q.w / 2); INDOOR.uPn.value[i].set(q.n[0], q.n[1], q.n[2], q.h / 2); INDOOR.uPc.value[i].copy(sky(new THREE.Vector3(...q.n).negate())); });
}
const GL = /* glsl */ `uniform vec4 uPp[${MAX}], uPn[${MAX}], uLp[${LAMPS}]; uniform vec3 uPc[${MAX}], uLc[${LAMPS}], uHm, uAmb; uniform vec3 uHue, uSc; uniform vec4 uSb[3]; uniform float uDay; varying vec3 vIn;
  float inH(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  float inN(vec3 x){ vec3 i = floor(x), f = fract(x); f *= f * (3.0 - 2.0 * f); return mix(mix(mix(inH(i), inH(i + vec3(1,0,0)), f.x), mix(inH(i + vec3(0,1,0)), inH(i + vec3(1,1,0)), f.x), f.y), mix(mix(inH(i + vec3(0,0,1)), inH(i + vec3(1,0,1)), f.x), mix(inH(i + vec3(0,1,1)), inH(i + vec3(1,1,1)), f.x), f.y), f.z); }
  float inRoom(vec3 p, vec3 q){ return step(0.0, (p.x - uHm.x - ${WALL_X.toFixed(2)}) * (q.x - uHm.x - ${WALL_X.toFixed(2)})); }
  float corner(float d, float f){ return 1.0 - 0.58 * exp(-max(d, 0.0) * 2.6) * (1.0 - f); }
  float roomAO(vec3 p, vec3 n){ vec3 q = p - uHm; bool bed = q.x > ${WALL_X.toFixed(2)}; float xa = bed ? ${(WALL_X + 0.07).toFixed(2)} : ${IN.x0.toFixed(2)}, xb = bed ? ${IN.x1.toFixed(2)} : ${(WALL_X - 0.07).toFixed(2)};
    return corner(q.x - xa, max(n.x, 0.0)) * corner(xb - q.x, max(-n.x, 0.0)) * corner(q.z - ${IN.z0.toFixed(2)}, max(n.z, 0.0)) * corner(${IN.z1.toFixed(2)} - q.z, max(-n.z, 0.0)) * corner(q.y, max(n.y, 0.0)) * corner(${IN.h.toFixed(2)} - q.y, max(-n.y, 0.0)); }
  vec3 roomLight(vec3 p, vec3 n){ vec3 e = uAmb * uDay * (0.62 + 0.3 * n.y);
    for (int i = 0; i < ${MAX}; i++) { vec3 d = uPp[i].xyz - p; float w = uPn[i].w * uPp[i].w * 4.0, L2 = dot(d, d) + 0.02; vec3 u = d / sqrt(L2); float cs = max((dot(n, u) + 0.12) / 1.12, 0.0), cw = max(dot(-u, uPn[i].xyz), 0.0); float k = mix(0.10, 1.0, inRoom(p, uPp[i].xyz)); e += uPc[i] * uDay * (w * cs * cw / (3.1416 * L2 + w) * k * 3.7 + 0.03 * w * k); }
    for (int i = 0; i < ${LAMPS}; i++) { vec3 d = uLp[i].xyz - p; float L2 = dot(d, d); vec3 u = d / sqrt(L2 + 1e-4); e += uLc[i] * (max((dot(n, u) + 0.35) / 1.35, 0.0) / (L2 + 0.22) + 0.05) * mix(0.04, 1.0, inRoom(p, uLp[i].xyz)); }
    for (int i = 0; i < 3; i++) { vec3 d = uSb[i].xyz - p; float L2 = dot(d, d); vec3 u = d / sqrt(L2 + 1e-4); e += uSc * uSb[i].w * max((dot(n, u) + 0.25) / 1.25, 0.0) * (0.25 + 0.75 * max(-u.y, 0.0)) / (L2 + 0.7) * inRoom(p, uSb[i].xyz); }
    return e; }
  vec3 roomMirror(vec3 p, vec3 r, float rough){ vec3 c = uAmb * uDay * 0.45; float s = 0.03 + rough * 0.9; for (int i = 0; i < ${MAX}; i++) { vec3 N = uPn[i].xyz; float dn = dot(r, -N); if (dn < 0.02) continue; float t = dot(uPp[i].xyz - p, -N) / dn; if (t < 0.0) continue; vec3 h = p + r * t - uPp[i].xyz; float a = abs(N.x) > 0.5 ? h.z : h.x; float b = s * t * 0.5 + 0.01; float k = smoothstep(b, -b, abs(a) - uPp[i].w) * smoothstep(b, -b, abs(h.y) - uPn[i].w); float area = min(1.0, uPp[i].w * uPn[i].w / (b * b)); c += uPc[i] * uDay * k * mix(1.0, area, step(1.0, rough * 2.0)) * inRoom(p, uPp[i].xyz); } return c; }`;
/** light this material by the room it stands in. `open` things (window frames, the front door) take half their light from outside */
export function indoor<T extends THREE.Material>(m: T, ao = 1): T {
  if (m.userData.indoor) return m; m.userData.indoor = true; const prev = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey.bind(m);
  m.onBeforeCompile = (s, r) => { prev(s, r); Object.assign(s.uniforms, INDOOR);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vIn;').replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 iw = vec4(transformed, 1.0);\n#ifdef USE_INSTANCING\niw = instanceMatrix * iw;\n#endif\nvIn = (modelMatrix * iw).xyz; }');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + GL)
      .replace('#include <roughnessmap_fragment>', `{ /* nothing in a house that is lived in has one even colour: hands, smoke, scrubbing, and dirt low down and in the corners */
        vec3 q = vIn - uHm; float a = inN(q * 1.3) * 0.6 + inN(q * 4.7 + 3.0) * 0.4, b = inN(q * vec3(13.0, 7.0, 13.0) + 9.0); diffuseColor.rgb *= mix(vec3(0.86, 0.84, 0.80), vec3(1.10, 1.09, 1.07), a) * (0.93 + 0.13 * b);
        float low = smoothstep(0.42, 0.0, q.y + (a - 0.5) * 0.35) * smoothstep(0.35, 0.75, a * 0.55 + b * 0.45 + 0.12) * step(0.02, q.y); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.52, 0.45, 0.36), low * 0.75); }
      #include <roughnessmap_fragment>`)
      .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
      { vec3 wn = normalize((vec4(geometryNormal, 0.0) * viewMatrix).xyz), wv = normalize(vIn - cameraPosition); float occ = ${ao ? 'roomAO(vIn, wn)' : '1.0'}; vec3 wr = reflect(wv, wn);
        iblIrradiance = roomLight(vIn, wn) * uHue * occ; radiance = mix(roomMirror(vIn, wr, material.roughness), iblIrradiance / 3.1416, smoothstep(0.35, 0.95, material.roughness)) * occ;
        #ifdef USE_CLEARCOAT
        clearcoatRadiance = roomMirror(vIn, wr, material.clearcoatRoughness) * occ;
        #endif
      }`); };
  m.customProgramCacheKey = () => key() + '|in' + ao; hookAir(m); return m;
}
export const indoorAll = (o: THREE.Object3D) => o.traverse((x) => { const m = (x as THREE.Mesh).material; for (const q of Array.isArray(m) ? m : m ? [m] : []) indoor(q); });

/** soft contact shadows on the floor: one quad per standing thing, darkest at its feet */
export function contact(rects: { x: number; z: number; w: number; d: number; r?: number; k?: number; soft?: number }[], y: number) {
  const P: number[] = [], Q: number[] = [], S: number[] = [], K: number[] = [], I: number[] = []; for (const q of rects) { const s = q.soft ?? 0.16, a = q.w / 2 + s, b = q.d / 2 + s, c = Math.cos(q.r ?? 0), n = Math.sin(q.r ?? 0), o = P.length / 3; for (const [i, j] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { P.push(q.x + i * a * c + j * b * n, y, q.z - i * a * n + j * b * c); Q.push(i * a, j * b); S.push(q.w / 2, q.d / 2); K.push(q.k ?? 0.6, s); } I.push(o, o + 2, o + 1, o + 1, o + 2, o + 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('q', new THREE.Float32BufferAttribute(Q, 2)); g.setAttribute('s', new THREE.Float32BufferAttribute(S, 2)); g.setAttribute('k', new THREE.Float32BufferAttribute(K, 2)); g.setIndex(I);
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, vertexShader: 'attribute vec2 q, s, k; varying vec2 vq, vs, vk; void main(){ vq = q; vs = s; vk = k; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: 'varying vec2 vq, vs, vk; void main(){ vec2 d = abs(vq) - vs + vk.y * 0.6; float e = length(max(d, 0.0)) + min(max(d.x, d.y), 0.0); gl_FragColor = vec4(0.0, 0.0, 0.0, vk.x * smoothstep(vk.y * 1.6, -vk.y * 0.6, e)); }' });
  const me = new THREE.Mesh(g, m); me.renderOrder = 1; return me;
}
void AIR;
