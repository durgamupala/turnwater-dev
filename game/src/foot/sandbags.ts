import * as THREE from 'three';
import { AIR, airOn } from '../next/cine';
import { far } from './weigh';
/* Walls of filled burlap sacks. The sacks were filled, laid and pressed by calculation (tools/game/sandbags/sacks.py), so each is another; pack.py made them light.
   The cloth is a photograph of jute (Poly Haven "Hessian 230", CC0), as large as it is: 27 cm a tile. */
const DIR = 'foot/bags/';
/** the walls there are: half their length. Each is 0.8 m through and 1.05 m high, and runs along the world's z. The short story only fights at the first three */
const SAMPLE = document.documentElement.hasAttribute('data-sample') || new URLSearchParams(location.search).has('sample');
const HAVE: [string, number][] = [['w1', 1.4], ['w3', 1.5], ['w4', 1.4], ...(SAMPLE ? [] : [['more/w2', 1.1], ['more/w5', 1.2]] as [string, number][])];
interface Wall { half: number; lod: THREE.BufferGeometry[] }
function read(b: ArrayBuffer, half: number): Wall {
  const v = new DataView(b), n = v.getUint32(4, true), size = Array.from({ length: n }, (_, i) => [v.getUint32(8 + i * 8, true), v.getUint32(12 + i * 8, true)]); let at = 8 + n * 8;
  const take = <T>(make: (b: ArrayBuffer, o: number, l: number) => T, l: number, bytes: number): T => { const t = make(b, at, l); at += Math.ceil((l * bytes) / 4) * 4; return t; };
  return { half, lod: size.map(([p, t]) => {
    const g = new THREE.BufferGeometry(), q = take((x, o, l) => new Int16Array(x, o, l), p * 4, 2), P = new Float32Array(p * 3); for (let i = 0; i < p; i++) for (let k = 0; k < 3; k++) P[i * 3 + k] = (q[i * 4 + k] / 32767) * 2;
    const N = take((x, o, l) => new Int8Array(x, o, l), p * 4, 1), nn = new Int8Array(p * 4), id = new Float32Array(p); for (let i = 0; i < p; i++) { nn[i * 4] = N[i * 4]; nn[i * 4 + 1] = N[i * 4 + 1]; nn[i * 4 + 2] = N[i * 4 + 2]; id[i] = N[i * 4 + 3]; }
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); const I = new THREE.InterleavedBuffer(nn, 4); g.setAttribute('normal', new THREE.InterleavedBufferAttribute(I, 3, 0, true)); g.setAttribute('sack', new THREE.BufferAttribute(id, 1));
    g.setAttribute('cloth', new THREE.BufferAttribute(take((x, o, l) => new Int16Array(x, o, l), p * 2, 2), 2, true)); g.setAttribute('flat2', new THREE.BufferAttribute(take((x, o, l) => new Uint8Array(x, o, l), p * 4, 1), 4, true)); g.setAttribute('lit', new THREE.BufferAttribute(take((x, o, l) => new Uint8Array(x, o, l), p * 4, 1), 4, true)); g.setIndex(new THREE.BufferAttribute(take((x, o, l) => new Uint16Array(x, o, l), t * 3, 2), 1)); g.computeBoundingSphere(); return g;
  }) };
}
let walls: Promise<Wall[]> | null = null, cloth: THREE.MeshStandardMaterial | null = null;
/** call before the walls are built */
export function loadBags(tl: THREE.TextureLoader): Promise<unknown> {
  const tex = (n: string, colour: boolean) => tl.loadAsync(DIR + n).then((t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (colour) t.colorSpace = THREE.SRGBColorSpace; return t; });
  walls ??= Promise.all(HAVE.map(([n, h]) => fetch(`${DIR}${n}.bin`).then((r) => r.arrayBuffer()).then((b) => read(b, h)))).then((w) => (ready = w));
  return Promise.all([walls, cloth ?? Promise.all([tex('burlap.webp', true), tex('burlap_n.webp', false), tex('folds.webp', false)]).then(([a, b, c]) => { c.wrapS = c.wrapT = THREE.ClampToEdgeWrapping; cloth = burlap(a, b, c); })]);
}
let ready: Wall[] = [];
/** the lowest courses follow the road, which is higher in the middle and stony: nothing hangs over a gap, nothing sinks in */
function settle(g: THREE.BufferGeometry, m: THREE.Matrix4, y: number): THREE.BufferGeometry {
  const q = g.clone(), top = footing.top, P = q.getAttribute('position') as THREE.BufferAttribute, v = new THREE.Vector3(), seen = new Map<number, number>(); if (!top) return q; const at = (x: number, z: number) => { const k = Math.round(x * 25) * 1e5 + Math.round(z * 25); let h = seen.get(k); if (h === undefined) seen.set(k, h = Math.max(-0.12, Math.min(0.12, (top(x, z) ?? y) - y))); return h; };
  for (let i = 0; i < P.count; i++) { const h = P.getY(i); if (h > 0.5) continue; v.fromBufferAttribute(P, i).applyMatrix4(m); let r = 0; for (const [a, b] of [[0, 0], [0.09, 0], [-0.09, 0], [0, 0.09], [0, -0.09]]) r += at(v.x + a, v.z + b) / 5; /* cloth full of earth rests on the stones, it does not run down between them */ const k = 1 - h / 0.5; P.setY(i, h + (r - 0.006) * k); }
  q.computeBoundingSphere(); return q;
}
function burlap(map: THREE.Texture, nm: THREE.Texture, folds: THREE.Texture): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }); m.name = 'burlap';
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uJute: { value: map }, uJuteN: { value: nm }, uFolds: { value: folds }, uBagSun: AIR.uAirSun });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float sack; attribute vec2 cloth; attribute vec4 flat2, lit; varying vec2 vCloth; varying vec3 vBagAt; varying float vBagHigh; varying vec4 vBagLit; flat varying vec4 vBag;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvCloth = cloth; vBagAt = (modelMatrix * vec4(position, 1.0)).xyz; vBagHigh = position.y; vBagLit = lit; vBag = vec4(sack, flat2.xy * 0.6, flat2.z);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec2 vCloth; varying vec3 vBagAt; varying vec4 vBagLit; flat varying vec4 vBag; uniform sampler2D uJute, uJuteN, uFolds; vec2 bagFold; uniform vec3 uBagSun; vec2 bagUv; float bagSun, bagSeam, bagWet;
bool bagTurn; vec2 r90(vec2 v) { return bagTurn ? v : vec2(-v.y, v.x); }
float lump(vec3 q);
float bagH(vec3 q) { q = fract(q * 0.1031); q += dot(q, q.zyx + 31.32); return fract((q.x + q.y) * q.z); }
float bagN(vec3 q) { vec3 i = floor(q), f = fract(q); f = f * f * (3.0 - 2.0 * f); vec2 e = vec2(0.0, 1.0); return mix(mix(mix(bagH(i), bagH(i + e.yxx), f.x), mix(bagH(i + e.xyx), bagH(i + e.yyx), f.x), f.y), mix(mix(bagH(i + e.xxy), bagH(i + e.yxy), f.x), mix(bagH(i + e.xyy), bagH(i + e.yyy), f.x), f.y), f.z); }
float lump(vec3 q) { return 0.62 * bagN(q) + 0.38 * bagN(q * 2.3 + 11.0); }`)
      .replace('#include <map_fragment>', `{ vec3 r = vec3(bagH(vec3(vBag.x, 1.0, 7.0)), bagH(vec3(vBag.x, 5.0, 3.0)), bagH(vec3(vBag.x, 9.0, 1.0))); bagTurn = r.z > 0.5; bagUv = (bagTurn ? vCloth : vec2(-vCloth.y, vCloth.x)) * (1.0 + 0.45 * fract(r.x * 9.0)) / 0.2687 + 0.004 * vec2(bagN(vec3(vCloth * 14.0, vBag.x)), bagN(vec3(vCloth * 14.0, vBag.x + 40.0))) + r.xy; vec3 jute = texture2D(uJute, bagUv).rgb;
  float l = dot(jute, vec3(0.3, 0.6, 0.1)), a = bagN(vBagAt * 3.0), b = bagN(vBagAt * 11.0), c = bagN(vBagAt * 37.0); /* no two of one batch: some new and yellow, most bleached by rain, a few grey */
  vec3 tint = r.x < 0.16 ? vec3(1.02, 0.90, 0.72) : r.x < 0.5 ? vec3(0.93, 0.89, 0.80) : r.x < 0.8 ? vec3(0.84, 0.83, 0.77) : vec3(0.70, 0.72, 0.68); jute = mix(vec3(0.42, 0.33, 0.21) * 0.78, jute, 0.72); l = dot(jute, vec3(0.3, 0.6, 0.1)); /* creases, stains and hems of the sculpted sacks: each wears one of eight panels, turned one way or another; the two from the tied sack go to those with a neck */
  vec2 fp = vCloth / vBag.yz, fs = vec2(vBag.w < 0.5 && r.y > 0.5 ? -1.0 : 1.0, fract(r.y * 7.0) > 0.5 ? -1.0 : 1.0), fk = vec2(abs(fp.x) > 1.0 ? -1.0 : 1.0, abs(fp.y) > 1.0 ? -1.0 : 1.0); float cell = vBag.w > 0.5 ? floor(r.z * 1.99) : 2.0 + floor(fract(r.z * 5.0) * 5.99);
  vec2 dx = dFdx(fp), dy = dFdy(fp), at = clamp((mix(sign(fp) * 2.0 - fp, fp, step(0.0, fk)) * fs) * 0.5 + 0.5, 0.012, 0.988), sc = vec2(0.25, 0.125); vec3 fold = textureGrad(uFolds, (vec2(mod(cell, 2.0), floor(cell * 0.5)) + at) * vec2(0.5, 0.25), dx * sc, dy * sc).xyz - 0.5; bagFold = fold.xy * fs * fk * 1.35; float worn = exp(max(fold.z, -0.16) * 1.667 * 0.95);
  diffuseColor.rgb = worn * mix(vec3(l), jute, 0.22) * tint * (0.42 + 0.40 * r.y) * (0.66 + 0.60 * a);
  /* earth pressed against the cloth from inside: lumps a few cm wide, longer along the sack, shown by slope below; dirt sits in the hollows, in every crease and where sacks meet */ { vec3 q = vec3(vCloth * vec2(15.0, 21.0), vBag.x * 7.3); float h0 = lump(q), ex = lump(q + vec3(0.12, 0.0, 0.0)) - h0, ey = lump(q + vec3(0.0, 0.12, 0.0)) - h0; bagFold -= vec2(ex * 15.0, ey * 21.0) / 0.12 * 0.021; diffuseColor.rgb *= 0.76 + 0.44 * h0; }
  { float hollow = smoothstep(0.02, -0.22, fold.z), near = 1.0 - smoothstep(0.12, 0.62, vBagLit.x); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.50, 0.455, 0.40) + vec3(0.016, 0.013, 0.009), clamp((0.6 * hollow + 0.7 * near) * (0.35 + 0.8 * c + 0.4 * b), 0.0, 1.0)); }
  /* sewn along the rim: a double edge, and the thread going in and out */ vec2 e = vBag.yz - abs(vCloth); float rim = min(e.x, e.y), run = e.x < e.y ? vCloth.y : vCloth.x, w = fwidth(rim) + 1e-5; bagSeam = smoothstep(0.007 + w, 0.007 - w, abs(rim)); float st = smoothstep(0.0011 + w, 0.0011, abs(rim - 0.0085)) * smoothstep(0.16, 0.24, abs(fract(run / 0.0095) - 0.5)) * smoothstep(0.0022, 0.0009, w); { /* the hem is folded double and stands up: lit on one side, dark along its foot, puckered by the thread */ float k = smoothstep(0.0, 0.003, rim) * smoothstep(0.012, 0.007, rim), foot = smoothstep(0.006, 0.010, rim) * smoothstep(0.026, 0.012, rim), puck = sin(run * 6.2832 / 0.019) * smoothstep(0.045, 0.014, rim) * smoothstep(0.004, 0.0015, w); vec2 nrm = e.x < e.y ? vec2(sign(vCloth.x), 0.0) : vec2(0.0, sign(vCloth.y)); bagFold += nrm * (0.45 * smoothstep(0.005, 0.008, rim) * smoothstep(0.016, 0.010, rim)) + nrm.yx * 0.22 * puck; diffuseColor.rgb *= (1.0 - 0.36 * foot) * (1.0 - 0.14 * k); } diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.30, 0.265, 0.20), st * 0.35);
  float up = normalize(vBagUp).y, h = vBagHigh; /* earth: dust on what faces up, stains where rain ran and earth came through, mud splashed from the road, damp drawn up out of the ground */ diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.155, 0.130, 0.098) * (0.8 + 0.4 * c), smoothstep(0.35, 0.95, up) * (0.15 + 0.45 * b)); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.50, 0.455, 0.40) + vec3(0.016, 0.013, 0.009), 0.8 * smoothstep(0.50, 0.72, 0.5 * a + 0.35 * b + 0.15 * c)); 
  bagWet = smoothstep(0.58, 0.08, h + 0.34 * (a - 0.5) + 0.10 * (b - 0.5)); diffuseColor.rgb *= mix(1.0, 0.36, bagWet); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.075, 0.060, 0.043), 0.85 * smoothstep(0.44, 0.60, c * 0.5 + b * 0.5) * smoothstep(0.42, 0.02, h));
  float eve = smoothstep(0.42, 0.2, uBagSun.y); bagSun = mix(vBagLit.y, vBagLit.z, eve); if (vBagLit.w < 0.5) { diffuseColor.rgb = vec3(0.30, 0.25, 0.17) * (0.7 + 0.5 * c); } }`)
      .replace('varying vec4 vBagLit;', 'varying vec4 vBagLit; varying vec3 vBagUp; varying float vBagHigh;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(1.0, 0.72, bagWet);')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ vec3 q0 = dFdx(-vViewPosition), q1 = dFdy(-vViewPosition); vec2 s0 = dFdx(bagUv), s1 = dFdy(bagUv); vec3 q1p = cross(q1, normal), q0p = cross(normal, q0), T = q1p * s0.x + q0p * s1.x, B = q1p * s0.y + q0p * s1.y; float d = max(dot(T, T), dot(B, B)), k = d > 0.0 ? inversesqrt(d) : 0.0; vec3 n = texture2D(uJuteN, bagUv).xyz * 2.0 - 1.0; n.xy *= 0.8 * step(0.5, vBagLit.w); n.xy += r90(bagFold) * step(0.5, vBagLit.w); normal = normalize(T * (n.x * k) + B * (n.y * k) + normal * n.z); }`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
{ float fuzz = pow(1.0 - clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0), 3.0) * step(0.5, vBagLit.w); reflectedLight.indirectDiffuse *= 1.0 + 0.9 * fuzz; reflectedLight.directDiffuse += diffuseColor.rgb * fuzz * 0.35 * reflectedLight.directDiffuse / (diffuseColor.rgb + 0.02); }
{ float ao = pow(clamp(vBagLit.x * 1.55, 0.0, 1.0), 1.15); reflectedLight.indirectDiffuse *= mix(0.07, 1.0, ao); reflectedLight.indirectSpecular *= ao; reflectedLight.directDiffuse *= mix(0.03, 1.0, bagSun); reflectedLight.directSpecular *= bagSun; }`);
    s.vertexShader = s.vertexShader.replace('flat varying vec4 vBag;', 'flat varying vec4 vBag; varying vec3 vBagUp;').replace('vCloth = cloth;', 'vCloth = cloth; vBagUp = mat3(modelMatrix) * normal;');
  }; m.customProgramCacheKey = () => 'burlap8'; return m;
}
const earth = new THREE.MeshStandardMaterial({ color: 0x120e09, roughness: 1 });
/** how high the drawn stones lie at a place: the lowest sacks settle on them */ export const footing: { top: ((x: number, z: number) => number | null) | null } = { top: null };
export const bagsReady = () => ready.length > 0 && !!cloth;
/** one wall in the place of a solid: its middle, half sizes, height. `nth` picks among walls that fit equally well */
export function bagWall(s: { x: number; z: number; hx: number; hz: number; y1: number; turn?: number }, y: number, nth: number, /** only ever seen from this far: one version, not laid on the road's stones */ away = 0): THREE.Group {
  const g = new THREE.Group(), along = Math.max(s.hx, s.hz), fit = [...ready].sort((a, b) => Math.abs(a.half - along) - Math.abs(b.half - along)), best = fit.filter((w) => Math.abs(w.half - along) < Math.abs(fit[0].half - along) + 0.01), w = best[nth % best.length];
  g.position.set(s.x, y, s.z); g.rotation.y = (s.turn ?? 0) + (s.hx > s.hz ? Math.PI / 2 : 0); g.scale.set(Math.min(s.hx, s.hz) / 0.4, s.y1 / 1.05, along / w.half); g.name = 'bags'; g.updateMatrixWorld(true);
  const at = [4.5, 13]; if (away) { const o = new THREE.Mesh(w.lod[away > 13 ? w.lod.length - 1 : 1], cloth!); o.name = 'bags further off'; o.receiveShadow = true; g.add(o); } else w.lod.map((q) => settle(q, g.matrixWorld, y)).forEach((q, i) => { const o = new THREE.Mesh(q, cloth!); o.name = i ? 'bags further off' : 'bags'; o.receiveShadow = true; g.add(o); far(o, { from: i ? at[i - 1] : -1, to: at[i] ?? 1e9 }); }); /* the earth behind: two rows never close quite tight, and nobody shall look through */ for (const [a, b, c, d] of [[0.30, 0.82, 0.43, 0.36], [0.5, 0.26, -0.03, 0.44]]) { const o = new THREE.Mesh(new THREE.BoxGeometry(a, b, w.half * 2 - d), earth); o.position.y = c; o.name = 'bags further off'; g.add(o); } airOn(g); return g;
}
