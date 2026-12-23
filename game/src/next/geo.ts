import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { AIR, NOISE, seeded } from './cine';

type G = THREE.BufferGeometry;
/** a part with one flat colour, ready to merge */
export function part(g: G, col: THREE.ColorRepresentation, o: { p?: [number, number, number]; r?: [number, number, number]; s?: [number, number, number]; emit?: number; id?: number } = {}): G {
  const n = g.index ? g.toNonIndexed() : g.clone(); n.applyMatrix4(new THREE.Matrix4().compose(new THREE.Vector3(...(o.p ?? [0, 0, 0])), new THREE.Quaternion().setFromEuler(new THREE.Euler(...(o.r ?? [0, 0, 0]))), new THREE.Vector3(...(o.s ?? [1, 1, 1]))));
  const c = new THREE.Color(col), N = n.getAttribute('position').count, a = new Float32Array(N * 3), e = new Float32Array(N), d = new Float32Array(N); for (let i = 0; i < N; i++) { a[i * 3] = c.r; a[i * 3 + 1] = c.g; a[i * 3 + 2] = c.b; e[i] = o.emit ?? 0; d[i] = o.id ?? 0; }
  n.setAttribute('color', new THREE.BufferAttribute(a, 3)); n.setAttribute('aEmit', new THREE.BufferAttribute(e, 1)); n.setAttribute('aId', new THREE.BufferAttribute(d, 1)); n.deleteAttribute('uv'); return n;
}
export const box = (w: number, h: number, d: number) => new THREE.BoxGeometry(w, h, d);
export const cyl = (a: number, b: number, h: number, n = 8, open = false) => new THREE.CylinderGeometry(a, b, h, n, 1, open);
export const join = (ps: G[]) => mergeGeometries(ps)!;
/** a beam between two points */
export function beam(a: THREE.Vector3, b: THREE.Vector3, w: number, col: THREE.ColorRepresentation, round = false, emit = 0): G {
  const d = b.clone().sub(a), g = round ? cyl(w / 2, w / 2, d.length(), 5, true) : box(w, d.length(), w), q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize()), e = new THREE.Euler().setFromQuaternion(q), m = a.clone().add(b).multiplyScalar(0.5);
  return part(g, col, { p: [m.x, m.y, m.z], r: [e.x, e.y, e.z], emit });
}
/** painted-metal / masonry material for merged parts: vertex colour, world-space wear, panel lines, lit windows, and the motion heat */
export interface Hot { uHeat: { value: number }; uDead: { value: number }; uDir: { value: THREE.Vector3 }; uT: { value: number }; uCut: { value: THREE.Vector3 } }
/** where the fortress was struck: x, y, radius (0 = none) */
export const BITES = { value: Array.from({ length: 6 }, () => new THREE.Vector3()) };
/** the season a rival brings: snow lying on everything flat, or ash */ export const LAND = { uSnow: { value: 0 }, uAsh: { value: 0 } };
export function solid(o: { /** driven hard: dust, scrapes and dents */ dirt?: number; rough?: number; metal?: number; tri?: THREE.Texture; triSize?: number; panel?: number; brick?: number; wear?: number; emit?: THREE.Color; map?: THREE.Texture | null; mr?: THREE.Texture | null; nm?: THREE.Texture | null; vertex?: boolean } = {}) {
  const m = new THREE.MeshStandardMaterial({ roughness: o.rough ?? 0.6, metalness: o.metal ?? 0.2, vertexColors: o.vertex ?? true, map: o.map ?? null, roughnessMap: o.mr ?? null, metalnessMap: o.mr ?? null, normalMap: o.nm ?? null }); const hot: Hot = { uHeat: { value: 0 }, uDead: { value: 0 }, uDir: { value: new THREE.Vector3(0, 0, 1) }, uT: { value: 0 }, uCut: { value: new THREE.Vector3() } }; m.userData.hot = hot; m.userData.air = true;
  const em = o.emit ?? new THREE.Color(3.2, 1.7, 0.7), v = o.vertex ?? true;
  m.onBeforeCompile = (s) => { Object.assign(s.uniforms, AIR, LAND, hot, { uEm: { value: em }, uPn: { value: o.panel ?? 0 }, uBr: { value: o.brick ?? 0 }, uBi: BITES, ...(o.tri ? { uTri: { value: o.tri }, uTs: { value: o.triSize ?? 1 } } : {}), uWr: { value: o.wear ?? 0.5 } });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vWp, vOp, vOn; ${v ? 'attribute float aEmit; varying float vEm;' : ''}`).replace('#include <begin_vertex>', `#include <begin_vertex>\nvOp = position; vOn = normal; ${v ? 'vEm = aEmit;' : ''}`).replace('#include <fog_vertex>', '#include <fog_vertex>\n{ vec4 q = vec4(transformed, 1.0);\n#ifdef USE_INSTANCING\nq = instanceMatrix * q;\n#endif\nvWp = (modelMatrix * q).xyz; }');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vWp, vOp, vOn; ${v ? 'varying float vEm;' : 'float vEm = 0.0;'} uniform vec3 uEm, uDir, uCut; ${o.tri ? 'uniform sampler2D uTri; uniform float uTs;' : ''} uniform vec3 uBi[6]; float biteK = 0.0, biteR = 0.0; vec2 biteN = vec2(0.0); uniform float uSnow, uAsh, uBr, uPn, uWr, uHeat, uDead, uT; ${NOISE}`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        float cutD = 9.0; if (uCut.y == 0.0 && vEm < -0.5) discard; if (uCut.y != 0.0) { cutD = (vEm < -0.5 ? 9.0 : 0.0) + (vOp.x - uCut.x) * uCut.y + (n3(vOp * 0.17 + uCut.y * 5.0) - 0.5) * 24.0 + (n3(vOp * 0.5) - 0.5) * 8.0 + (n3(vOp * 1.7) - 0.5) * 2.5; if (cutD < 0.0) discard; }`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = max(roughnessFactor, 0.27);')
      .replace('#include <map_fragment>', `#include <map_fragment>
        if (uCut.y != 0.0) diffuseColor.rgb *= smoothstep(-1.0, 20.0, cutD + (n3(vOp * vec3(0.5, 0.9, 0.9)) - 0.5) * 14.0) * 0.94 + 0.06; { vec3 an = abs(vOn); vec2 pu = an.y > 0.6 ? vOp.xz : an.x > an.z ? vOp.zy : vOp.xy; float w = n3(vOp * 0.35) * 0.6 + n3(vOp * 2.3) * 0.4;
          float streak = n3(vec3(pu.x * 1.7, pu.y * 0.12, 3.0)); diffuseColor.rgb *= 1.0 - uWr * 0.55 * smoothstep(0.35, 0.75, w * 0.6 + streak * 0.4); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.16, 0.085, 0.045), uWr * 0.35 * smoothstep(0.62, 0.8, w) * step(0.01, uPn));
          ${o.dirt ? 'float du = n3(vOp * 1.3) * 0.5 + n3(vOp * vec3(14.0, 14.0, 3.0)) * 0.3 + n3(vOp * 40.0) * 0.2; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.20, 0.15, 0.105), 0.5 * smoothstep(0.35, 0.95, du + 0.45 * smoothstep(0.25, -0.45, vOp.y)));' : ''}
          ${o.tri ? 'vec3 bw = pow(an, vec3(4.0)); bw /= bw.x + bw.y + bw.z; vec3 tx = texture2D(uTri, vOp.zy / uTs).rgb * bw.x + texture2D(uTri, vOp.xz / uTs).rgb * bw.y + texture2D(uTri, vOp.xy / uTs).rgb * bw.z; diffuseColor.rgb *= tx * 3.0;' : ''}
          if (uBr > 0.0) { vec2 bu = pu / vec2(uBr * 1.9, uBr); float ro = floor(bu.y); bu.x += fract(ro * 0.5) + h31(vec3(ro, 3.0, 1.0)) * 0.3; vec2 id = floor(bu), f = fract(bu), e2 = min(f, 1.0 - f) * vec2(uBr * 1.9, uBr); float fw2 = max(fwidth(pu.x), fwidth(pu.y)), nr2 = smoothstep(uBr * 0.45, uBr * 0.08, fw2), mor = 1.0 - smoothstep(0.03, 0.12 + fw2, min(e2.x, e2.y) + (n3(vOp * 3.0) - 0.5) * 0.09); float tn = h31(vec3(id, 2.0)); diffuseColor.rgb *= mix(1.0, (0.62 + 0.62 * tn) * (1.0 - 0.62 * mor) * (0.8 + 0.4 * n3(vOp * 4.0)), nr2); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1.14, 0.98, 0.8), h31(vec3(id, 7.0)) * nr2); diffuseColor.rgb *= 0.55 + 0.45 * smoothstep(-2.0, 11.0, vOp.y + (n3(vec3(pu.x * 0.4, 1.0, 1.0)) - 0.5) * 9.0); }
          if (uBr > 1.0 && vWp.z < -376.0) for (int i = 0; i < 6; i++) { vec3 b = uBi[i]; if (b.z <= 0.0) continue; vec2 o = vWp.xy - b.xy; float d = length(o) / b.z; if (d > 2.8) continue; vec2 cell = floor(vWp.xy / vec2(1.7, 1.1)); float an = atan(o.y, o.x), e = d + (n3(vec3(vWp.xy * 0.35, float(i))) - 0.5) * 0.7 + (n3(vec3(vWp.xy * 1.3, float(i) + 9.0)) - 0.5) * 0.3;
            if (e < 0.6) discard; /* right through: the sky shows */ float in1 = smoothstep(1.0, 0.94, e), raw = smoothstep(1.32, 1.24, e) - in1, crk = smoothstep(0.045, 0.0, abs(fract(an * 1.6 + n3(vec3(d * 3.0, float(i), 1.0)) * 1.1) - 0.5) * d) * smoothstep(2.4, 1.1, d), up = smoothstep(b.z * 2.6, 0.0, o.y) * smoothstep(-b.z, b.z * 0.4, o.y) * smoothstep(b.z * 1.15, b.z * 0.3, abs(o.x));
            diffuseColor.rgb *= 1.0 - 0.72 * max(up, smoothstep(2.3, 0.9, d) * 0.8); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.62, 0.52, 0.40) * (0.5 + 0.9 * h31(vec3(cell, 9.0))), raw * 0.95); biteR = max(biteR, raw); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.02, 0.017, 0.015) * (0.5 + 1.6 * n3(vec3(vWp.xy * 0.9, 5.0))), in1); diffuseColor.rgb *= 1.0 - crk * 0.9; biteK = max(biteK, in1); }
          if (uPn > 0.0) { vec2 g = abs(fract(pu / uPn + 0.5) - 0.5) * uPn, fw = max(fwidth(pu), vec2(1e-4)); float l = 1.0 - min(smoothstep(0.0, 1.5, (g.x - 0.02) / fw.x), smoothstep(0.0, 1.5, (g.y - 0.02) / fw.y)); float tone = h31(vec3(floor(pu / uPn + 0.5), 1.0)); vec2 rv = vec2(min(g.x, g.y), abs(fract((g.x < g.y ? pu.y : pu.x) * 2.2) - 0.5) / 2.2); float near = smoothstep(0.09, 0.02, max(fw.x, fw.y)); diffuseColor.rgb *= 1.0 + near * (0.55 * smoothstep(0.07, 0.04, length(rv - vec2(0.17, 0.0))) - 0.4 * smoothstep(0.30, 0.0, g.y) * step(0.3, n3(vec3(pu.x * 1.3, pu.y * 0.2, 7.0)))); diffuseColor.rgb *= (0.86 + 0.28 * tone) * (1.0 - 0.45 * l * smoothstep(uPn * 0.5, uPn * 0.1, max(fw.x, fw.y))); } }`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
        { float up = normalize(vOn).y + (n3(vOp * 1.1) - 0.5) * 0.5; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.62, 0.70, 0.80), uSnow * ${(o.metal ?? 0.2) < 0.35 ? '0.92' : '0.0'} * smoothstep(0.55, 0.8, up)); diffuseColor.rgb *= 1.0 - 0.45 * uAsh * ${(o.metal ?? 0.2) < 0.35 ? '1.0' : '0.0'} * (0.5 + 0.5 * smoothstep(0.2, 0.8, up)); }`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        ${o.dirt ? 'normal = normalize(normal + 0.16 * (vec3(n3(vOp * 2.6), n3(vOp * 2.6 + 9.0), n3(vOp * 2.6 + 17.0)) - 0.5));' : ''} totalEmissiveRadiance += uEm * max(vEm, 0.0) * (1.0 - biteK) + biteR * diffuseColor.rgb * 0.28 + biteK * vec3(1.5, 0.34, 0.04) * smoothstep(0.62, 0.9, n3(vec3(vWp.xy * 1.7, uT))); if (uCut.y != 0.0) totalEmissiveRadiance += vec3(8.0, 2.3, 0.35) * uCut.z * (1.0 - smoothstep(0.0, 0.25 + 1.5 * pow(n3(vOp * 0.9 + vec3(uT * 0.7)), 2.0), cutD)) * (0.15 + 1.5 * smoothstep(0.35, 0.7, n3(vOp * 0.55 + vec3(0.0, uT * 0.8, 0.0)))) + (gl_FrontFacing ? vec3(0.0) : vec3(2.6, 0.75, 0.12) * uCut.z * n3(vOp * 0.6 + vec3(0.0, uT * 2.0, 0.0)) * (1.0 - smoothstep(0.0, 22.0, cutD)));
        { float fr = pow(1.0 - clamp(abs(dot(normalize(vNormal), normalize(vViewPosition))), 0.0, 1.0), 2.0); vec3 wn = inverseTransformDirection(normalize(vNormal), viewMatrix); float lead = max(dot(wn, uDir), 0.0);
          float fl = n3(vOp * vec3(2.6, 2.6, 0.5) + vec3(0.0, 0.0, uT * 9.0)); totalEmissiveRadiance += uHeat * (vec3(4.6, 2.7, 1.1) * (lead * lead * 0.05 * smoothstep(0.55, 0.9, fl) + fr * fr * fr * 1.1));   // the faster, the hotter: leading faces and edges
          totalEmissiveRadiance += diffuseColor.rgb * uHeat * 0.75;   // it lights itself
          totalEmissiveRadiance += uDead * vec3(0.07, 0.11, 0.16) * (0.08 + fr * 1.7); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.33))) * vec3(0.8, 0.95, 1.15), uDead * 0.55); }`); };
  m.customProgramCacheKey = () => 'solid' + (v ? 1 : 0) + (o.tri ? 't' : '') + (o.dirt ? 'd' : ''); return m;
}
export const hotOf = (o: THREE.Object3D) => { const r: Hot[] = []; o.traverse((x) => { const m = (x as THREE.Mesh).material as THREE.Material; if (m?.userData?.hot && !r.includes(m.userData.hot)) r.push(m.userData.hot); }); return r; };

// ---------- the machines ----------
const STEEL = 0x3b4046, DARK = 0x15181b, RED = 0x5a1511, BRASS = 0x7a5a2a, LAMP = 0xffd9a0;
/** the ram: an armoured wedge and lamps for the engine's face. The engine itself is the frozen locomotive */
export function ramGeo() {
  const g: G[] = []; const wedge = new THREE.BufferGeometry(); const W = 2.5, H = 2.9, D = 2.6;   // points along +z
  const v = [[-W, 0, 0], [W, 0, 0], [0, 0.1, D], [-W * 0.72, H, 0], [W * 0.72, H, 0], [0, H * 0.55, D * 0.75]].map((a) => a as number[]); const f = [[0, 2, 5], [0, 5, 3], [2, 1, 5], [1, 4, 5], [3, 5, 4]]; const p: number[] = []; for (const t of f) for (const i of t) p.push(...v[i]);
  wedge.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); wedge.computeVertexNormals(); wedge.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(p.length / 3 * 2), 2)); g.push(part(wedge, 0x2a2d31));
  for (const s of [-1, 1]) for (let i = 0; i < 4; i++) { const t = i / 3; g.push(beam(new THREE.Vector3(s * W * (1 - t * 0.28) * 1.01, t * H * 0.96 + 0.1, 0.05), new THREE.Vector3(0, 0.15 + t * H * 0.53, D * (1 - t * 0.24) + 0.03), 0.13, RED)); }
  g.push(part(cyl(0.42, 0.42, 0.3, 14), 0x222222, { p: [0, H + 0.55, 0.25], r: [Math.PI / 2, 0, 0] }), part(cyl(0.36, 0.36, 0.08, 14), LAMP, { p: [0, H + 0.55, 0.42], r: [Math.PI / 2, 0, 0], emit: 9 }));
  for (const s of [-1, 1]) g.push(part(cyl(0.2, 0.2, 0.2, 10), 0x222222, { p: [s * 1.45, 1.75, 1.1], r: [Math.PI / 2, 0, 0] }), part(cyl(0.16, 0.16, 0.06, 10), LAMP, { p: [s * 1.45, 1.75, 1.22], r: [Math.PI / 2, 0, 0], emit: 6 }));
  return join(g);
}
/** the war airship: a ribbed hull 1 unit = 1 m, nose along +x, 96 m long */
/** an engine car: ribbed cowl, open intake, exhaust stubs, a four-bladed propeller pushing from behind */
function nacelle(x: number, y: number, z: number): G[] {
  const g: G[] = [], P = (dx: number, dy = 0, dz = 0): [number, number, number] => [x + dx, y + dy, z + dz], R: [number, number, number] = [0, 0, Math.PI / 2]; const prof = [[0.05, -3.3], [0.7, -2.9], [1.15, -1.6], [1.4, 0.2], [1.36, 1.9], [1.12, 2.7], [0.8, 2.75], [0.7, 1.9]].map(([r, h]) => new THREE.Vector2(r, -h)).reverse();
  g.push(part(new THREE.LatheGeometry(prof, 14), 0x2f3234, { p: P(0), r: R })); for (let i = 0; i < 7; i++) for (const s of [-1, 1]) g.push(part(box(0.09, 0.5, 0.05), 0x0c0d0e, { p: P(0.9 + i * 0.16, 0.35, s * 1.38), r: [s * -0.25, 0, 0] }), part(box(0.5, 0.05, 0.04), 0x6a6f73, { p: P(-1.1 + (i % 4) * 0.62, -0.5 + Math.floor(i / 4) * 0.95, s * 1.37) })); g.push(part(box(3.6, 0.16, 0.5), 0x5a1a14, { p: P(0.1, -1.36, 0) }), part(cyl(0.5, 0.62, 0.5, 10), 0x0b0b0c, { p: P(2.85), r: R })); for (const dx of [-1.5, -0.4, 0.7, 1.7]) g.push(part(new THREE.TorusGeometry(1.42 - Math.abs(dx - 0.4) * 0.09, 0.07, 4, 16), 0x17191b, { p: P(dx), r: [0, Math.PI / 2, 0] }));
  for (let i = 0; i < 6; i++) for (const s of [-1, 1]) g.push(part(cyl(0.11, 0.13, 0.7, 5), 0x54301c, { p: P(-1.2 + i * 0.5, 1.15, s * 0.75), r: [s * 0.6, 0, 0.5] })); g.push(part(new THREE.ConeGeometry(0.42, 1.1, 9), 0x6b1a13, { p: P(-3.7), r: R })); for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + 0.4; g.push(part(box(0.12, 2.9, 0.42), 0x2a1c12, { p: P(-3.5, Math.cos(a) * 1.75, Math.sin(a) * 1.75), r: [a, 0.45, 0] })); } return g;
}
export function airshipGeo() {
  const L = 96, R = 11.5, g: G[] = [], prof: THREE.Vector2[] = []; for (let i = 0; i <= 26; i++) { const t = i / 26; prof.push(new THREE.Vector2(Math.max(0.05, R * Math.pow(Math.sin(Math.PI * Math.pow(t, 0.82)), 0.62)), (t - 0.5) * L)); }
  const facet = new THREE.LatheGeometry(prof, 40); g.push(part(facet, 0x5a5f64, { r: [0, 0, -Math.PI / 2] }));
  for (let i = 3; i < 24; i += 3) { const t = i / 26, r = R * Math.pow(Math.sin(Math.PI * Math.pow(t, 0.82)), 0.62) + 0.12; g.push(part(new THREE.TorusGeometry(r, 0.22, 4, 24), 0x23262a, { p: [(t - 0.5) * L, 0, 0], r: [0, Math.PI / 2, 0] })); }
  for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + Math.PI / 4; const fin = new THREE.Shape(); fin.moveTo(0, 0); fin.lineTo(15, 0); fin.lineTo(4, 11); fin.lineTo(-3, 11); fin.closePath(); const e = new THREE.ExtrudeGeometry(fin, { depth: 0.5, bevelEnabled: false }); e.translate(-47, 4, -0.25); e.rotateX(a); g.push(part(e, k % 2 ? 0x4b1512 : 0x33373b)); }
  g.push(part(box(34, 4.2, 5.4), 0x2b2f33, { p: [2, -R - 1.4, 0] }), part(box(38, 0.7, 6.6), 0x1b1e21, { p: [2, -R - 3.6, 0] }), part(box(6, 3, 5), 0x3a3f44, { p: [21, -R - 1.2, 0], r: [0, 0, 0.18] }));
  for (const s of [-1, 1]) { for (let i = 0; i < 11; i++) g.push(part(box(1.5, 0.8, 0.1), LAMP, { p: [-12 + i * 2.7, -R - 0.9, s * 2.75], emit: i % 4 === 2 ? 0.2 : 2.2 }));
    for (const x of [-14, -3, 8, 18]) g.push(part(cyl(1.0, 1.2, 1.2, 10), 0x24272a, { p: [x, -R - 4.2, s * 2] }), part(cyl(0.18, 0.24, 6, 7), 0x101214, { p: [x + 1.2, -R - 4.8, s * 4.4], r: [Math.PI / 2 * s, 0, 0.35] }));
    for (const x of [-26, 16]) { g.push(beam(new THREE.Vector3(x, -5, s * 9), new THREE.Vector3(x, -7, s * 16), 0.5, DARK), ...nacelle(x, -7, s * 16.4), beam(new THREE.Vector3(x + 2, -4, s * 8.5), new THREE.Vector3(x + 1.6, -7, s * 15.4), 0.3, DARK), beam(new THREE.Vector3(x - 2, -4, s * 8.5), new THREE.Vector3(x - 1, -7, s * 15.4), 0.3, DARK)); } }
  // the frame inside, seen only once the skin is torn
  const rad = (x: number) => R * Math.pow(Math.max(0, Math.sin(Math.PI * Math.pow(x / L + 0.5, 0.82))), 0.62) - 0.7; for (let x = -26; x <= 34; x += 5) g.push(part(new THREE.TorusGeometry(rad(x), 0.28, 4, 16), 0x17191b, { p: [x, 0, 0], r: [0, Math.PI / 2, 0], emit: -1 })); for (let k = 0; k < 12; k++) { const a = k / 12 * Math.PI * 2; for (let x = -26; x < 34; x += 15) g.push(beam(new THREE.Vector3(x, Math.cos(a) * rad(x), Math.sin(a) * rad(x)), new THREE.Vector3(x + 15, Math.cos(a) * rad(x + 15), Math.sin(a) * rad(x + 15)), 0.3, 0x17191b, false, -1)); }
  // livery: a red band and a broken-wheel mark on each flank, turrets along the spine, a chin gun
  for (const [x0, x1] of [[-31, -24], [27, 29]]) { const n = 5, ps: THREE.Vector2[] = []; for (let i = 0; i <= n; i++) { const x = x0 + (x1 - x0) * i / n; ps.push(new THREE.Vector2(rad(x) + 0.78, x)); } const q = new THREE.LatheGeometry(ps, 36); g.push(part(q, 0x6b1a13, { r: [0, 0, -Math.PI / 2] })); }
  for (const s of [-1, 1]) { const z = s * (rad(4) + 0.55); g.push(part(new THREE.TorusGeometry(4.1, 0.62, 5, 26, 5.2), 0x9a9284, { p: [4, 1.4, z], r: [s * -0.12, 0, 0.55], s: [1, 1, 0.35] })); for (let i = 0; i < 3; i++) g.push(part(box(0.75, 7.4, 0.35), 0x9a9284, { p: [4, 1.4, z], r: [s * -0.12, 0, i * Math.PI / 3 + 0.55] })); }
  for (const x of [-12, 6, 22]) g.push(part(new THREE.SphereGeometry(1.7, 10, 6, 0, 6.3, 0, 1.6), 0x24272a, { p: [x, rad(x) + 0.4, 0] }), part(cyl(0.16, 0.22, 5, 6), 0x101214, { p: [x + 2.6, rad(x) + 1.3, 0.5], r: [0, 0, -1.35] }), part(cyl(0.16, 0.22, 5, 6), 0x101214, { p: [x + 2.6, rad(x) + 1.3, -0.5], r: [0, 0, -1.35] }));
  for (const x of [-46, -20, 10, 40]) g.push(part(new THREE.SphereGeometry(0.55, 8, 6), 0xff2a10, { p: [x, -R * (Math.abs(x) > 39 ? 0.62 : 1.0) - 0.2, 0], emit: 4 }));
  return join(g);
}
/** a field gun, barrel along +z */
export function gunGeo() {
  const g: G[] = [part(cyl(0.13, 0.2, 3.4, 9), 0x23262a, { p: [0, 1.25, 1.1], r: [Math.PI / 2 - 0.2, 0, 0] }), part(box(0.7, 0.45, 1.5), 0x2e3338, { p: [0, 1.05, -0.2], r: [-0.2, 0, 0] }), part(box(2.0, 1.25, 0.09), 0x3c4247, { p: [0, 1.25, 0.5], r: [-0.25, 0, 0] })];
  for (const s of [-1, 1]) g.push(part(new THREE.TorusGeometry(0.72, 0.1, 5, 16), 0x30241a, { p: [s * 0.95, 0.78, 0], r: [0, Math.PI / 2, 0] }), part(box(0.06, 1.3, 0.09), 0x30241a, { p: [s * 0.95, 0.78, 0] }), part(box(0.06, 0.09, 1.3), 0x30241a, { p: [s * 0.95, 0.78, 0] }), beam(new THREE.Vector3(s * 0.3, 0.9, -0.6), new THREE.Vector3(s * 0.95, 0.12, -3.0), 0.16, 0x2e3338)); void BRASS;
  return join(g);
}
export function sandbagGeo(n = 9) { const R = seeded(9), g: G[] = []; const bag = new THREE.SphereGeometry(0.5, 7, 5); for (let r = 0; r < 3; r++) for (let i = 0; i < n - r; i++) g.push(part(bag, new THREE.Color(0x6f6552).multiplyScalar(0.75 + R() * 0.4), { p: [(i - (n - r) / 2) * 0.86 + 0.43, 0.2 + r * 0.32, (R() - 0.5) * 0.12], s: [0.95, 0.42, 0.62], r: [0, (R() - 0.5) * 0.3, 0] })); return join(g); }
export function treeGeo(seed: number) { const R = seeded(seed), g: G[] = []; const grow = (a: THREE.Vector3, d: THREE.Vector3, l: number, w: number, n: number) => { const b = a.clone().addScaledVector(d, l); const e = new THREE.Euler().setFromQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d)), m = a.clone().add(b).multiplyScalar(0.5); g.push(part(cyl(w * 0.6, w, l * 1.05, 5), 0x1a1613, { p: [m.x, m.y, m.z], r: [e.x, e.y, e.z] })); if (n <= 0) return; for (let i = 0; i < (n > 2 ? 3 : 2); i++) grow(b, d.clone().add(new THREE.Vector3(R() - 0.5, R() * 0.35, R() - 0.5).multiplyScalar(1.5)).normalize(), l * (0.55 + R() * 0.25), w * 0.55, n - 1); }; grow(new THREE.Vector3(), new THREE.Vector3((R() - 0.5) * 0.3, 1, (R() - 0.5) * 0.3).normalize(), 3, 0.32, 3); return join(g); }

// ---------- buildings ----------
/** the wall, or (door) only the piece between the two gate towers that can be blown out */
export function fortressGeo(door = false) {
  const g: G[] = [], R = seeded(3), stone = 0x5a5650, dk = 0x3e3b38; const wall = (x: number, w: number, h: number, z = 0) => { g.push(part(box(w, h, 12), stone, { p: [x, h / 2, z] }), part(box(w, 1.4, 13.4), dk, { p: [x, h * 0.62, z] }), part(box(w, 1.8, 14), dk, { p: [x, h - 2.2, z] })); for (let i = 0; i < w / 4 - 0.5; i++) g.push(part(box(2.2, 2.4, 1.4), stone, { p: [x - w / 2 + 2 + i * 4, h + 1, z + 6] })); for (let i = 0; i < w / 7; i++) if (R() < 0.75) g.push(part(box(0.9, 2.2, 0.2), LAMP, { p: [x - w / 2 + 4 + i * 7, h * (0.36 + 0.36 * Math.round(R())), z + 6.1], emit: 1.6 })); };
  const tower = (x: number, r: number, h: number, z = 4) => { g.push(part(cyl(r * 0.92, r * 1.12, h, 8), stone, { p: [x, h / 2, z], r: [0, Math.PI / 8, 0] }), part(cyl(r * 1.22, r * 0.98, 5, 8), dk, { p: [x, h + 1.4, z], r: [0, Math.PI / 8, 0] }), part(cyl(r * 0.62, r * 0.86, 7, 8), 0x2b2e31, { p: [x, h + 7, z], r: [0, Math.PI / 8, 0] }), part(cyl(r * 0.4, r * 0.4, 5, 8), 0x3a332a, { p: [x, h + 12, z] }), ...[0, 1, 2, 3, 4, 5, 6, 7].map((k) => part(box(1.0, 3.0, 0.3), LAMP, { p: [x + Math.sin(k * 0.785) * r * 0.4, h + 12.4, z + Math.cos(k * 0.785) * r * 0.4], r: [0, k * 0.785, 0], emit: 0.8 })), part(cyl(0.3, r * 0.72, 5, 8), 0x23262a, { p: [x, h + 17, z], r: [0, Math.PI / 8, 0] }), part(cyl(0.1, 0.3, 9, 5), 0x23262a, { p: [x, h + 22, z] }));
    for (let i = 0; i < 4; i++) { const wx = x + (R() - 0.5) * r * 0.7, wy = h * (0.3 + i * 0.17), wz = z + r * (1.03 - (0.3 + i * 0.17) * 0.18); g.push(part(box(2.1, 3.9, 0.5), dk, { p: [wx, wy + 0.1, wz] }), part(box(1.1, 2.6, 0.6), LAMP, { p: [wx, wy, wz + 0.05], emit: 1.1 }), part(box(0.14, 2.7, 0.3), 0x15120f, { p: [wx, wy, wz + 0.3] }), part(box(1.2, 0.14, 0.3), 0x15120f, { p: [wx, wy + 0.3, wz + 0.3] }), part(box(2.6, 0.4, 1.1), stone, { p: [wx, wy - 1.9, wz + 0.2] })); }
    // string courses, a corbelled gallery with battlements, arrow slits, iron hoops
    for (const k of [0.2, 0.56, 0.84]) g.push(part(cyl(r * (1.17 - k * 0.2), r * (1.2 - k * 0.2), 1.1, 8), dk, { p: [x, h * k, z], r: [0, Math.PI / 8, 0] })); for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2, q = r * 1.1; g.push(part(box(1.8, 3.0, 1.7), stone, { p: [x + Math.sin(a) * q, h + 4.4, z + Math.cos(a) * q], r: [0, a, 0] }), part(box(0.9, 3.2, 1.6), dk, { p: [x + Math.sin(a) * r * 1.02, h - 2.2, z + Math.cos(a) * r * 1.02], r: [0, a, 0] })); } };
  wall(-52, 70, 34); wall(52, 70, 34); wall(-120, 80, 28, -8); wall(120, 80, 28, -8); tower(-88, 9, 48); tower(88, 9, 48); tower(-17, 8.5, 56, 6); tower(17, 8.5, 56, 6); const n0 = g.length; wall(0, 26, 40);
  // the gate: a pointed arch of light behind iron
  g.push(part(box(18, 26, 1), 0x0c0b0b, { p: [0, 13, 6.6] })); for (let i = -4; i <= 4; i++) g.push(part(box(0.7, 25 - Math.abs(i) * 1.6, 0.8), 0x2d2a28, { p: [i * 2, 12.5 - Math.abs(i) * 0.8, 7.6] })); for (let i = 0; i < 5; i++) g.push(part(box(17.4, 0.8, 0.9), 0x2d2a28, { p: [0, 2.5 + i * 5, 7.7] })); g.push(part(box(16, 23, 0.1), 0xff9a4a, { p: [0, 12, 7.15], emit: 0.55 }));
  const mid = g.splice(n0); if (door) return join(mid);
  for (const x of [-26, -42, -58, -74, 26, 42, 58, 74]) g.push(part(box(3.6, 30, 5), 0x4c4844, { p: [x, 15, 7], r: [0.07, 0, 0] }), part(box(4.4, 1.2, 6), 0x3e3b38, { p: [x, 30.4, 6] })); for (const x of [-34, 34, -66, 66]) g.push(part(box(7, 23, 0.2), 0x94211a, { p: [x, 19, 7.4] }), part(cyl(1.3, 1.3, 0.25, 6), 0xb09a6a, { p: [x, 21, 7.55], r: [Math.PI / 2, 0, 0] }));
  return join(g);
}
/** what is left standing once the gate is gone: ragged jambs, a hanging lintel, a ramp of broken stone */
export function breachGeo() {
  const g: G[] = [], R = seeded(8), st = [0x5a5650, 0x4a4642, 0x68625a]; const block = (x: number, y: number, z: number, s: number, t = 1) => g.push(part(box(s * (0.8 + R() * 0.7), s * (0.5 + R() * 0.5), s * (0.8 + R() * 0.6)), st[Math.floor(R() * 3)], { p: [x, y, z], r: [(R() - 0.5) * t, (R() - 0.5) * t * 2, (R() - 0.5) * t] }));
  for (const s of [-1, 1]) for (let y = 0; y < 38; y += 2) { const inn = 11.5 - Math.sin(y * 0.55 + s) * 1.1 - R() * 2.6 - (y > 26 ? (y - 26) * 0.34 : 0); for (let x = 13; x > inn; x -= 2.6) block(s * x, y + 1, (R() - 0.5) * 5, 2.9, 0.12); }
  for (let i = 0; i < 130; i++) { const a = R() * 2 - 1, d = Math.pow(R(), 1.4) * 26, x = a * (9 + d * 0.5), z = 2 + d; block(x, Math.max(0.1, (2.6 - d * 0.12) * (0.35 + Math.abs(a) * 0.9)) * R(), z, 0.5 + Math.pow(R(), 3) * 3.2, 3); }
  for (let i = 0; i < 9; i++) g.push(part(box(0.5, 6 + R() * 7, 0.5), 0x1d1b1a, { p: [(R() - 0.5) * 22, 1.5 + R() * 2.5, 5 + R() * 9], r: [R() * 2.4 - 1.2, R() * 3, R() * 2.4 - 1.2] }));
  return join(g);
}
/** one leaf of the iron gate */
export function leafGeo() { const g: G[] = []; for (let r = 0; r < 4; r++) for (let c = 0; c < 2; c++) if (r * 2 + c !== 5) g.push(part(box(3.9, 4.6, 0.25), (r + c) % 2 ? 0x4a3a2a : 0x3c3026, { p: [c * 4 - 2, -7.6 + r * 5, -0.25], r: [0, 0, r === 3 ? 0.12 : 0] })); for (let i = 0; i < 25; i++) g.push(part(box(0.5, 0.5, 0.5), 0x5d5853, { p: [(i % 5) * 1.9 - 3.8, -10 + Math.floor(i / 5) * 5, 0.55], r: [0, 0, 0.78] })); for (let i = 0; i < 5; i++) g.push(part(box(0.7, 24 - i, 0.8), 0x2d2a28, { p: [i * 1.9 - 3.8, 0, 0] })); for (let i = 0; i < 5; i++) g.push(part(box(8.6, 0.8, 0.9), 0x2d2a28, { p: [0, -10 + i * 5, 0] })); return join(g); }
/** a 40-storey tower: setbacks, piers, lit floors; centred on its foot */
export function towerGeo(h = 150, w = 22, seed = 1, torn = false) {
  const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  const g: G[] = [], R = seeded(seed * 77 + 5); if (torn) for (let i = 0; i < 80; i++) { const a = (R() - 0.5) * w, b = (R() - 0.5) * w, l = 4 + R() * R() * 30; g.push(part(box(0.8 + R() * 5, l, 0.8 + R() * 5), i % 3 ? 0x55585a : 0x2a2422, { p: [a, -l * 0.42, b], r: [(R() - 0.5) * 0.7, R() * 3, (R() - 0.5) * 0.7] })); } if (torn) for (let q = 0; q < 6; q++) { const k = 1 - q * 0.13, sx = (R() - 0.5) * w * (1 - k), sz = (R() - 0.5) * w * (1 - k); g.push(part(box(w * k, 0.9, w * k * (0.6 + R() * 0.4)), 0x6d665c, { p: [sx, -2.5 - q * 3.7, sz], r: [(R() - 0.5) * 0.12 * q, R() * 0.2, (R() - 0.5) * 0.12 * q] })); for (let i = 0; i < 9; i++) { const a = V(sx + (R() - 0.5) * w * k, -2 - q * 3.7, sz + (R() - 0.5) * w * k); g.push(beam(a, a.clone().add(V((R() - 0.5) * 7, -4 - R() * 7, (R() - 0.5) * 7)), 0.35 + R() * 0.4, i % 3 ? 0x2c2622 : 0x7a4a2c)); } } let y = 0, ww = w; for (const [f, k] of [[0.42, 1], [0.3, 0.8], [0.2, 0.6], [0.08, 0.36]]) { const hh = h * f; ww = w * k; g.push(part(box(ww, hh, ww), 0x44494e, { p: [0, y + hh / 2, 0] })); const n = Math.max(3, Math.round(ww / 3)); for (let s = 0; s < 4; s++) { const a = s * Math.PI / 2, c = Math.cos(a), t = Math.sin(a); for (let i = 0; i <= n; i++) { const u = (i / n - 0.5) * ww; g.push(part(box(0.7, hh + 1.2, 0.7), 0x5c6167, { p: [u * c + t * ww / 2, y + hh / 2, -u * t + c * ww / 2] })); }
      if (s !== 2) for (let q = 0; q < hh / 3.7 - 1; q++) for (let i = 0; i < n; i++) if (R() < (Math.sin(q * 2.1 + s * 1.7 + seed) > 0.35 ? 0.42 : 0.05)) { const u = ((i + 0.5) / n - 0.5) * ww; g.push(part(new THREE.PlaneGeometry((ww / n - 0.7) * (0.34 + R() * 0.36), 0.9 + R() * 1.6), R() < 0.22 ? 0x8fb0d0 : R() < 0.5 ? 0xffb765 : LAMP, { p: [u * c + t * (ww / 2 + 0.06), y + 2.2 + q * 3.7, -u * t + c * (ww / 2 + 0.06)], r: [0, a, 0], emit: 0.15 + R() * R() * 1.5 })); } } g.push(part(box(ww + 1.6, 1.2, ww + 1.6), 0x2c3034, { p: [0, y + hh, 0] })); for (let q = 1; q < hh / 11; q++) g.push(part(box(ww + 0.9, 0.55, ww + 0.9), 0x383d42, { p: [0, y + q * 11, 0] })); for (const [sx, sz] of [[-1, 1], [1, 1], [-1, -1], [1, -1]]) g.push(part(box(ww * 0.17, hh + 5, ww * 0.17), 0x3a3f44, { p: [sx * ww * 0.46, y + hh / 2 + 2.5, sz * ww * 0.46] }), part(cyl(0.05, ww * 0.1, 6, 4), 0x2c3034, { p: [sx * ww * 0.46, y + hh + 8, sz * ww * 0.46] })); if (f === 0.2) { g.push(part(cyl(ww * 0.62, ww * 0.62, 3, 12), 0x2c3034, { p: [0, y + hh * 0.5, 0] })); for (let i = 0; i < 4; i++) g.push(part(box(ww * 0.12, hh * 0.9, ww * 1.5), 0x33383d, { p: [0, y + hh * 0.35, 0], r: [0, i * Math.PI / 4, 0] })); } y += hh; }
  g.push(part(cyl(0.15, 0.9, h * 0.16, 6), 0x2c3034, { p: [0, y + h * 0.08, 0] })); return join(g);
}

// ---------- the glass bridge ----------
/** steelwork of a bridge along x (length L), deck top at y = 0, width W; the 12 glass panes are separate meshes */
export function bridgeSteel(L: number, W: number) {
  const g: G[] = [], V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), S = 0x9aa3a8, K = 0x3a4247; const n = 12, p = L / n;
  for (const s of [-1, 1]) { const z = s * W / 2; g.push(part(box(L, 0.55, 0.4), S, { p: [0, -0.3, z] }), part(box(L, 0.4, 0.34), K, { p: [0, -3.1, z * 0.7] }), part(box(L, 0.1, 0.16), S, { p: [0, 1.15, z] }));
    for (let i = 0; i < n * 2; i++) { const x0 = -L / 2 + i * p / 2, x1 = x0 + p / 2; g.push(i % 2 ? beam(V(x0, -3.1, z * 0.7), V(x1, -0.4, z), 0.2, K) : beam(V(x0, -0.4, z), V(x1, -3.1, z * 0.7), 0.2, K)); }
    for (let i = 0; i <= n * 3; i++) g.push(part(box(0.07, 1.15, 0.07), S, { p: [-L / 2 + i * p / 3, 0.57, z] })); }
  for (let i = 0; i <= n; i++) g.push(part(box(0.32, 0.4, W), S, { p: [-L / 2 + i * p, -0.25, 0] }), part(box(0.2, 0.2, W * 0.7), K, { p: [-L / 2 + i * p, -3.1, 0] }));
  return join(g);
}
/** pylons + main cables + hangers, pylons at x = +-px */
export function bridgeRig(L: number, W: number, px: number, h: number) {
  const g: G[] = [], S = 0xb0b7ba, K = 0x4a5257, V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  for (const sx of [-1, 1]) { for (const s of [-1, 1]) { g.push(beam(V(sx * px, -34, s * (W / 2 + 1.7)), V(sx * px, h + 1.5, s * (W / 2 + 0.55)), 1.15, S), part(box(1.7, 1.0, 1.7), K, { p: [sx * px, h + 1.6, s * (W / 2 + 0.55)] }), part(new THREE.SphereGeometry(0.24, 8, 6), 0xff5030, { p: [sx * px, h + 2.4, s * (W / 2 + 0.55)], emit: 3 })); } for (const yy of [h - 1.2, h * 0.62, -4.2]) g.push(part(box(0.9, 1.0, W + 2.2), S, { p: [sx * px, yy, 0] })); }
  return join(g);
}
/** the main cables and their hangers, apart from the towers: from the player's own side they would hang across the whole fight */
export function bridgeCables(L: number, W: number, px: number, h: number) {
  const g: G[] = [], V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z); const y = (x: number) => { const a = Math.abs(x); return a < px ? 1.5 + (h - 1.5) * Math.pow(a / px, 2) : h - (h - 1) * Math.pow((a - px) / (L / 2 - px), 0.8); };
  for (const s of [-1, 1]) { const z = s * (W / 2 + 0.4), N = 60; for (let i = 0; i < N; i++) { const a = -L / 2 + i * L / N, b = a + L / N; g.push(beam(V(a, y(a), z), V(b, y(b), z), 0.2, 0x8f979a, true)); } for (let x = -L / 2 + 2.5; x < L / 2; x += 2.5) if (y(x) > 1.8) g.push(beam(V(x, 0, z), V(x, y(x), z), 0.045, 0x7d8588, true)); }
  return join(g);
}

/** the powder wagon that runs along the wall: barrels under a red lamp, readable from half a kilometre */
export function cartGeo() { const g: G[] = [part(box(5, 0.8, 11), 0x2a1c12, { p: [0, 0.6, 0] })]; for (let i = 0; i < 4; i++) for (const x of [-1.2, 1.2]) g.push(part(cyl(1.15, 1.15, 2.6, 10), 0x7a2a16, { p: [x, 2.2, -3.9 + i * 2.6] }), part(cyl(1.2, 1.2, 0.3, 10), 0x15181b, { p: [x, 2.9, -3.9 + i * 2.6] })); g.push(part(cyl(0.2, 0.2, 5, 5), 0x15181b, { p: [0, 5, 0] }), part(new THREE.SphereGeometry(1.3, 10, 8), 0xff3a18, { p: [0, 8, 0], emit: 3.4 })); return join(g); }

/** a lump of broken wall: a few courses still mortared together, corners knocked off */
export function chunkGeo() { const g = new THREE.BoxGeometry(1.5, 1.3, 1.2, 4, 4, 4), p = g.getAttribute('position'), h = (x: number, y: number, z: number) => { const s = Math.sin(x * 41.3 + y * 17.7 + z * 29.1) * 9731.7; return s - Math.floor(s); }; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), e = Math.pow(Math.abs(x) / 0.75, 6) * 0.34 + Math.pow(Math.abs(y) / 0.65, 6) * 0.34 + Math.pow(Math.abs(z) / 0.6, 6) * 0.34, k = 1 - Math.max(0, e - 0.3) * 0.36 - h(x, y, z) * 0.22; p.setXYZ(i, x * k, y * k, z * k); } const q = part(g, 0x7a7167); q.computeVertexNormals(); return q; }
/** a long war banner hanging from its top edge, 1 wide and 1 tall */
export function bannerGeo() { const g = new THREE.PlaneGeometry(1, 1, 6, 24); g.translate(0, -0.5, 0); return g; }
