import * as THREE from 'three';
import { AIR, hookAir, NOISE } from './cine';
import { FIELD, FIELDS_Z, ROCK } from './fields';
import { hC, HOME, ss } from './town';

/* The ground you live on: the same basin as town.ts (hC), but fine enough to stand on. One grid holds the height and what is
   underfoot (road, trodden earth, garden), and everything reads that one grid: the mesh, your feet, wheels, hooves and the grass. */
export const STEP = 2, X0 = -236, Z0 = 44, NX = 237, NZ = 232;   // 2 m cells: x -236..236, z 44..506
export const PAD = { x0: HOME.x - 13, x1: HOME.x + 13, z0: HOME.z - 13, z1: HOME.z + 12 };
const smooth = (P: [number, number][], n = 10) => { const c = new THREE.CatmullRomCurve3(P.map(([x, z]) => new THREE.Vector3(x, 0, z)), false, 'centripetal'); return c.getSpacedPoints(P.length * n).map((p) => [p.x, p.z] as [number, number]); };
/** the roads: past your door and down to the clock tower; round the north fields to the station and the airfield; and back along the hills */
export const LANE_Z = HOME.z - 15;
/** from your gate through the houses to the square under the clock */
export const STREET = smooth([[-50.2, 254.6], [-49.6, 249.6], [-52.5, 244.4], [-59, 242.2], [-64, 236], [-65.3, 226], [-65.5, 212], [-61, 197], [-51, 191.8], [-44, 190.6], [-37, 192.6], [-31, 196], [-25.4, 191.5], [-24, 183]]);
/** from your gate along the lane to the railway, where a train of yours can stand */
export const TO_TRAIN = smooth([[-50.2, 254.6], [-49.4, 250], [-44, 246.4], [-34, 244.8], [-24, 248], [-14, 252], [-4, 255]]);
export const ROADS: [number, number][][] = [
  smooth([[-140, 300], [-112, 262], [-92, LANE_Z], [HOME.x, LANE_Z], [-34, 244], [-14, 252], [0, 256], [22, 268], [46, 300], [92, 316], [116, 330]]),
  smooth([[-140, 300], [-150, 345], [-128, 392], [-70, 412], [0, 404], [60, 398], [104, 372], [116, 330]]),
  STREET,
];
const seg = (x: number, z: number, a: [number, number], b: [number, number]) => { const dx = b[0] - a[0], dz = b[1] - a[1], t = Math.min(1, Math.max(0, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1))); return Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t); };
export const roadDist = (x: number, z: number) => { let d = 1e9; for (const r of ROADS) for (let i = 1; i < r.length; i++) { const a = r[i - 1], b = r[i]; if (Math.min(a[0], b[0]) - 14 > x || Math.max(a[0], b[0]) + 14 < x || Math.min(a[1], b[1]) - 14 > z || Math.max(a[1], b[1]) + 14 < z) continue; const e = seg(x, z, a, b); if (e < d) d = e; } return d; };

/** the railway: one loop, up the town's rail corridor, round the north fields, down the west side and back through the pass */
const LOOP = new THREE.CatmullRomCurve3(([[2, 190], [2, 245], [2, 300], [0, 362], [-14, 420], [-55, 455], [-108, 446], [-150, 405], [-172, 340], [-178, 260], [-170, 175], [-146, 105], [-104, 68], [-56, 59], [-20, 74], [-1, 118]] as [number, number][]).map(([x, z]) => new THREE.Vector3(x, 0, z)), true, 'centripetal');
export const TRACK_L = LOOP.getLength(); const TN = Math.round(TRACK_L), TP = LOOP.getSpacedPoints(TN).slice(0, TN), TY = new Float32Array(TN);
{ const raw = TP.map((p) => hC(p.x, p.z)); let a = raw; for (let r = 0; r < 3; r++) a = a.map((_, i) => { let s = 0; for (let k = -22; k <= 22; k++) s += a[(i + k + TN) % TN]; return s / 45; }); a.forEach((v, i) => { TY[i] = v + 0.15; }); }
/** a point on the rails, s metres along: y is the top of the rail */
export function track(s: number, out = new THREE.Vector3()) { const u = ((s / TRACK_L * TN) % TN + TN) % TN, i = Math.floor(u), f = u - i, a = TP[i], b = TP[(i + 1) % TN]; return out.set(a.x + (b.x - a.x) * f, TY[i] + (TY[(i + 1) % TN] - TY[i]) * f + 0.52, a.z + (b.z - a.z) * f); }
const railNear = (x: number, z: number): [number, number] => { let d = 1e9, k = 0; for (let i = 0; i < TN; i += 2) { const e = (TP[i].x - x) ** 2 + (TP[i].z - z) ** 2; if (e < d) { d = e; k = i; } } return [Math.sqrt(d), TY[k]]; };

export const railDist = (x: number, z: number) => railNear(x, z)[0];
export const H = new Float32Array(NX * NZ), MASK = new Uint8Array(NX * NZ * 4);
export let padY = 0;
(() => {
  const B = new Float32Array(NX * NZ), tmp = new Float32Array(NX * NZ); for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) H[j * NX + i] = hC(X0 + i * STEP, Z0 + j * STEP);
  // a rolled version of the land for roads, the home's plot and the railway
  const R = 4; for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) { let s = 0, n = 0; for (let k = -R; k <= R; k++) { const q = Math.min(NX - 1, Math.max(0, i + k)); s += H[j * NX + q]; n++; } tmp[j * NX + i] = s / n; }
  for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) { let s = 0, n = 0; for (let k = -R; k <= R; k++) { const q = Math.min(NZ - 1, Math.max(0, j + k)); s += tmp[q * NX + i]; n++; } B[j * NX + i] = s / n; }
  padY = B[Math.round((HOME.z - Z0) / STEP) * NX + Math.round((HOME.x - X0) / STEP)];
  for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) {
    const x = X0 + i * STEP, z = Z0 + j * STEP, o = j * NX + i, d = roadDist(x, z), [rl, ry] = railNear(x, z);
    H[o] += (B[o] - H[o]) * (1 - ss(4, 11, d)); H[o] += (ry - H[o]) * (1 - ss(3.2, 11, rl));
    const px = Math.max(PAD.x0 - x, x - PAD.x1, 0), pz = Math.max(PAD.z0 - z, z - PAD.z1, 0); H[o] += (padY - H[o]) * (1 - ss(0, 14, Math.hypot(px, pz)));
    const town = 1 - ss(80, 104, Math.hypot(x / 1.25, z - 168)), field = Math.hypot(px, pz) < 5 ? 0 : 1;
    MASK[o * 4] = 255 * Math.min(1, d / 16); MASK[o * 4 + 1] = 255 * Math.max(town * field, 1 - ss(2, 4, rl)); MASK[o * 4 + 2] = 255 * (1 - ss(0, 6, Math.hypot(px, pz))); MASK[o * 4 + 3] = 255;
  }
})();
/** height on the very triangles that are drawn */
export function groundAt(x: number, z: number) {
  const u = Math.min(NX - 1.001, Math.max(0, (x - X0) / STEP)), v = Math.min(NZ - 1.001, Math.max(0, (z - Z0) / STEP)), i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, o = j * NX + i, a = H[o], b = H[o + 1], c = H[o + NX], d = H[o + NX + 1];
  return f + g < 1 ? a + (b - a) * f + (c - a) * g : d + (c - d) * (1 - f) + (b - d) * (1 - g);
}
export const slopeAt = (x: number, z: number, out = new THREE.Vector3()) => out.set(groundAt(x - 1, z) - groundAt(x + 1, z), 2, groundAt(x, z - 1) - groundAt(x, z + 1)).normalize();

const dataTex = (() => { let t: THREE.DataTexture[] | null = null; return () => { if (t) return t; const h = new THREE.DataTexture(H as unknown as Float32Array<ArrayBuffer>, NX, NZ, THREE.RedFormat, THREE.FloatType), m = new THREE.DataTexture(MASK as unknown as Uint8Array<ArrayBuffer>, NX, NZ); h.minFilter = h.magFilter = THREE.NearestFilter; m.minFilter = m.magFilter = THREE.LinearFilter; h.needsUpdate = m.needsUpdate = true; return t = [h, m]; }; })();
export const scan = (tl: THREE.TextureLoader, f: string, srgb = true, rep = 1) => { const t = tl.load(f + '.webp'); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.setScalar(rep); t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };

/** the land: scanned grass and earth, a gravel road with two worn wheel lines, trodden ground in the town */
export function land(tl: THREE.TextureLoader) {
  const P = new Float32Array(NX * NZ * 3), I = new Uint32Array((NX - 1) * (NZ - 1) * 6); for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) { const o = j * NX + i; P[o * 3] = X0 + i * STEP; P[o * 3 + 1] = H[o]; P[o * 3 + 2] = Z0 + j * STEP; }
  let k = 0; for (let j = 0; j < NZ - 1; j++) for (let i = 0; i < NX - 1; i++) { const a = j * NX + i, b = a + 1, c = a + NX, d = c + 1; I[k++] = a; I[k++] = c; I[k++] = b; I[k++] = b; I[k++] = c; I[k++] = d; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.computeVertexNormals();
  const m = new THREE.MeshStandardMaterial({ roughness: 0.96 }); m.userData.air = true;
  const u = { tG: { value: scan(tl, 'tex/pbr/leafy_grass_d') }, tS: { value: scan(tl, 'tex/pbr/sparse_grass_d') }, tP: { value: scan(tl, 'next/home/path_d') }, tPn: { value: scan(tl, 'next/home/path_n', false) }, tGn: { value: scan(tl, 'tex/pbr/leafy_grass_n', false) }, tRk: { value: scan(tl, 'tex/pbr/rock_face_03_d') }, tM: { value: dataTex()[1] }, uGr: { value: new THREE.Vector4(X0 - STEP / 2, Z0 - STEP / 2, 1 / (NX * STEP), 1 / (NZ * STEP)) } };
  m.onBeforeCompile = (s) => { Object.assign(s.uniforms, AIR, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp, vWn;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWp = position; vWn = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vWp, vWn; uniform sampler2D tG, tS, tP, tPn, tGn, tM, tRk; uniform vec4 uGr; ${NOISE} float gRoad, gFur; vec2 gDir;`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        { vec2 q = vWp.xz; vec4 M = texture2D(tM, (q - uGr.xy) * uGr.zw); float k = n3(vec3(q * 0.035, 1.0)), k2 = n3(vec3(q * 0.23, 4.0)), k3 = n3(vec3(q * 1.3, 7.0)); mat2 ro = mat2(0.8, 0.6, -0.6, 0.8);
          vec3 a = mix(texture2D(tG, q / 2.6).rgb, texture2D(tG, ro * q / 7.3).rgb, 0.45), b = mix(texture2D(tS, q / 3.1).rgb, texture2D(tS, ro * q / 8.7).rgb, 0.4), p = mix(texture2D(tP, q / 2.4).rgb, texture2D(tP, ro * q / 6.1).rgb, 0.35);
          vec3 gr = mix(a, b, smoothstep(0.35, 0.65, k * 0.6 + k2 * 0.4)); gr = mix(gr, vec3(dot(gr, vec3(0.3, 0.6, 0.1))), 0.42) * vec3(1.02, 0.98, 0.72) * (0.75 + 0.5 * k); gr = mix(gr, gr * vec3(1.35, 1.12, 0.7), smoothstep(0.5, 0.8, k));
          float d = M.r * 16.0 + (k2 - 0.5) * 1.5 + (k3 - 0.5) * 0.7; gRoad = 1.0 - smoothstep(2.6, 3.7, d); gFur = 0.0;
          { /* the same fields the battle is fought over, up to the verge of the lane */ float n1 = n3(vec3(q * 0.045, 1.0)), n2 = n3(vec3(q * 0.19, 4.0)), n4 = n3(vec3(q * 0.9, 7.0)), px = max(fwidth(q.x), fwidth(q.y)), gl = dot(a, vec3(0.33)); vec3 past = gr, earth = p * vec3(0.52, 0.43, 0.36);
            vec2 p = q; ${FIELD}
            float on = smoothstep(${(FIELDS_Z - 16).toFixed(1)}, ${(FIELDS_Z + 6).toFixed(1)}, q.y + (n2 - 0.5) * 14.0) * smoothstep(4.6, 7.0, d) * (1.0 - smoothstep(0.0, 0.3, M.b)) * (1.0 - smoothstep(150.0, 185.0, abs(q.x) + (n1 - 0.5) * 30.0)) * step(q.y, 640.0); gFur *= on; f = mix(gr, f, on); float ml = 0.2;
${ROCK}
            gr = f; }
          float worn = smoothstep(0.35, 0.75, M.g + (k2 - 0.5) * 0.7) * 0.85;
          float rut = smoothstep(0.55, 0.15, abs(d - 0.95)); vec3 rd = p * mix(vec3(0.80, 0.76, 0.70), vec3(0.62, 0.57, 0.50), rut); float mid = smoothstep(0.55, 0.1, d) * smoothstep(0.35, 0.7, k3); rd = mix(rd, gr, mid * 0.6);
          vec3 c = mix(gr, p * vec3(0.66, 0.62, 0.55), worn); c = mix(c, rd, gRoad); gRoad = max(gRoad, worn); diffuseColor.rgb = c; }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        { vec3 a = mix(texture2D(tGn, vWp.xz / 2.6).xyz, texture2D(tPn, vWp.xz / 2.4).xyz, gRoad) * 2.0 - 1.0; vec3 wn = normalize(normalize(vWn) + vec3(a.x, 0.0, -a.y) * 0.8 + vec3(gDir.x, 0.0, gDir.y) * gFur * 0.26 * (1.0 - gRoad)); normal = normalize((viewMatrix * vec4(wn, 0.0)).xyz); }`); };
  m.customProgramCacheKey = () => 'land'; const mesh = new THREE.Mesh(g, m); mesh.receiveShadow = true;
  // the country beyond, coarse, for the train and the plane to look at
  { const S = 26, n = 120, p2: number[] = [], i2: number[] = [], cx = -n * S / 2, cz = 260 - n * S / 2, far = (x: number, z: number) => { const e = Math.max(X0 - x, x + X0, Z0 - z, z - (Z0 + (NZ - 1) * STEP)); return e < 0 ? groundAt(x, z) - 1.2 : hC(Math.max(-900, Math.min(900, x)), z) - (e < S ? 0.8 : 0); }; for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) { const x = cx + i * S, z = cz + j * S; p2.push(x, far(x, z), z); } for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = cx + i * S, z = cz + j * S; if (x > X0 + S && x + S < -X0 - S && z > Z0 + S && z + S < Z0 + (NZ - 1) * STEP - S) continue; const a = j * (n + 1) + i, b = a + 1, c = a + n + 1; i2.push(a, c, b, b, c, c + 1); } const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(p2, 3)); q.setIndex(i2); q.computeVertexNormals(); const o = new THREE.Mesh(q, m); mesh.add(o); }
  return mesh;
}

/** grass that stands up around you: one patch of tufts that wraps with the camera, rooted in the height grid and thinned by roads, floors and trodden ground */
export class Tufts {
  mesh: THREE.Mesh; private u = { tH: { value: dataTex()[0] }, tM: { value: dataTex()[1] }, uC: { value: new THREE.Vector3() }, uT: { value: 0 }, uS: { value: 26 }, uGr: { value: new THREE.Vector4(X0, Z0, STEP, 0) }, uN: { value: new THREE.Vector2(NX, NZ) }, uHouse: { value: new THREE.Vector4(HOME.x - 7.0, HOME.z - 5.4, HOME.x + 7.0, HOME.z + 5.4) } };
  constructor(n: number) {
    const V: number[] = [], U: number[] = [], I: number[] = []; const B = 7; for (let b = 0; b < B; b++) { const a = b * 2.399, r = 0.05 + 0.09 * ((b * 0.618) % 1), cx = Math.cos(a) * r, cz = Math.sin(a) * r, w = 0.011, h = 0.75 + 0.5 * ((b * 0.37) % 1), lx = Math.cos(a) * 0.10, lz = Math.sin(a) * 0.10, px = -Math.sin(a) * w, pz = Math.cos(a) * w, o = V.length / 3; for (const [t, k] of [[0, 1], [0.55, 0.8]] as const) for (const s of [-1, 1]) { V.push(cx + px * s * k + lx * t * t, h * t, cz + pz * s * k + lz * t * t); U.push(t, b / B); } V.push(cx + lx, h, cz + lz); U.push(1, b / B); I.push(o, o + 1, o + 2, o + 1, o + 3, o + 2, o + 2, o + 3, o + 4); }
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(V, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(V.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); const S = new Float32Array(n * 4); let s = 7; const R = () => ((s = (s * 16807) % 2147483647) / 2147483647); for (let i = 0; i < n; i++) { S[i * 4] = R(); S[i * 4 + 1] = R(); S[i * 4 + 2] = R(); S[i * 4 + 3] = R(); } g.setAttribute('aS', new THREE.InstancedBufferAttribute(S, 4)); g.instanceCount = n;
    const m = new THREE.MeshStandardMaterial({ roughness: 0.8, side: THREE.DoubleSide }); m.userData.air = true; const u = this.u;
    m.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, AIR, u);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>\nattribute vec4 aS; varying vec3 vTc; uniform sampler2D tH, tM; uniform vec3 uC; uniform float uT, uS; uniform vec4 uGr, uHouse; uniform vec2 uN; ${NOISE}
        float hh(vec2 i){ return texelFetch(tH, ivec2(clamp(i, vec2(0.0), uN - 1.0)), 0).r; }`)
        .replace('#include <begin_vertex>', `vec2 c = aS.xy * uS * 2.0; vec2 w = uC.xz + mod(c - uC.xz + uS, uS * 2.0) - uS; vec2 gp = (w - uGr.xy) / uGr.z, gi = floor(gp), gf = gp - gi; float h0 = hh(gi), h1 = hh(gi + vec2(1, 0)), h2 = hh(gi + vec2(0, 1)), h3 = hh(gi + 1.0);
          float hy = gf.x + gf.y < 1.0 ? h0 + (h1 - h0) * gf.x + (h2 - h0) * gf.y : h3 + (h2 - h3) * (1.0 - gf.x) + (h1 - h3) * (1.0 - gf.y); vec4 M = texture2D(tM, (gp + 0.5) / uN);
          float k = n3(vec3(w * 0.035, 1.0)), k2 = n3(vec3(w * 0.23, 4.0)), far = length(w - uC.xz) / uS; float keep = smoothstep(3.6, 5.4, M.r * 16.0 + (k2 - 0.5) * 1.5) * (1.0 - smoothstep(0.25, 0.6, M.g)); keep *= mix(1.0, 0.5, M.b); if (w.x > uHouse.x && w.x < uHouse.z && w.y > uHouse.y && w.y < uHouse.w) keep = 0.0; if (abs(w.x - ${(HOME.x - 1.2).toFixed(1)}) < 1.0 && w.y < uHouse.y + 1.0 && w.y > uHouse.y - 9.0) keep = 0.0;
          float sz = step(aS.z, keep) * (0.16 + 0.30 * aS.w) * mix(0.7, 1.5, k2) * mix(1.0, 0.55, M.b) * smoothstep(1.0, 0.72, far); float a = aS.z * 40.0; mat2 r = mat2(cos(a), sin(a), -sin(a), cos(a)); vec3 transformed = position * vec3(1.3, 1.0, 1.3) ; transformed.xz = r * transformed.xz; transformed *= vec3(sz * 2.2, sz, sz * 2.2); 
          float g2 = sin(uT * 1.7 + w.x * 0.35 + w.y * 0.2) * 0.5 + sin(uT * 3.1 + w.x * 1.1) * 0.2 + 0.35; transformed.xz += vec2(0.8, 0.45) * g2 * position.y * position.y * sz * 0.42; transformed += vec3(w.x, hy - 0.01, w.y);
          vec3 lo = vec3(0.030, 0.045, 0.014), hi = mix(vec3(0.105, 0.150, 0.040), vec3(0.23, 0.19, 0.075), smoothstep(0.45, 0.8, k + (aS.w - 0.5) * 0.4)); vTc = mix(lo, hi, uv.x) * (0.75 + 0.5 * aS.z);`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vTc;').replace('#include <map_fragment>', 'diffuseColor.rgb = vTc;').replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);').replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directSpecular *= 0.0;'); };
    m.customProgramCacheKey = () => 'tufts'; this.mesh = new THREE.Mesh(g, m); this.mesh.frustumCulled = false; this.mesh.receiveShadow = true;
  }
  private n = 0;
  /** fewer when you only see them through a window or from the air */
  thin(k: number) { const g = this.mesh.geometry as THREE.InstancedBufferGeometry; this.n ||= g.instanceCount; g.instanceCount = Math.round(this.n * k); }
  update(cam: THREE.Vector3, t: number) { this.u.uC.value.copy(cam); this.u.uT.value = t; }
}
export { hookAir };
