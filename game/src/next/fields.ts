import * as THREE from 'three';
import { AIR, airGLSL, GRADE, NOISE, paintSky, seeded } from './cine';
import { realDawn, realLeaf } from './realair';
import { beam, box, cyl, join, part, solid } from './geo';
import { rock, type Stage } from './stage';

/* The farmland north of town, and the dawn over it. The ground shader and the hedges share one layout (cellAt), so a hedge
   always stands on the edge of a field. Heights come from the caller (town.ts hC): nothing here moves the ground. */
type G = THREE.BufferGeometry; type Y = (x: number, z: number) => number;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), fr = (x: number) => x - Math.floor(x);
export const FIELDS_Z = 236, CW = 58, CD = 42;
/** the cart track out of town */
export const trackX = (z: number) => 13 + 6 * Math.sin(z * 0.023) + 2.5 * Math.sin(z * 0.061);
/** bare rock on steep ground, shared the same way (needs p, n1, n2, ml, vWp, vWn and the rock scan tRk; changes f, gFur) */
export const ROCK = `        // bare rock where the ground is too steep to hold grass: level beds, cracks down the face, grass on the ledges
        { float bed = vWp.y * 0.55 + (n1 - 0.5) * 5.0 + (n2 - 0.5) * 1.6, ly = n3(vec3(p * 0.02, bed)), crack = n3(vec3(p * 0.55, vWp.y * 0.07)), st = 1.0 - normalize(vWn).y; vec3 an = abs(normalize(vWn)); vec2 fc = vec2(an.x > an.z ? vWp.z : vWp.x, vWp.y); vec3 big = texture2D(tRk, fc / 47.0).rgb, small = texture2D(tRk, fc / 9.0 + 0.3).rgb;
          big = mix(vec3(dot(big, vec3(0.33))), big, 0.35); small = vec3(dot(small, vec3(0.33))); vec3 rock = big * (0.45 + 1.5 * small) * mix(vec3(0.62, 0.56, 0.54), vec3(1.05, 0.95, 0.86), ly) * (0.5 + 0.5 * smoothstep(0.25, 0.6, crack)); rock *= 0.7 + 0.3 * smoothstep(0.0, 0.18, abs(fract(bed) - 0.5));
          float hard = smoothstep(0.07, 0.17, st + (n2 - 0.5) * 0.10 + (ly - 0.5) * 0.08); f = mix(f, rock, hard); gFur *= 1.0 - hard; }`;
/** which field a point lies in: kind 0..1 (pasture, plough, stubble, young wheat), and metres to its nearest edge */
export function cellAt(x: number, z: number) {
  const px = x + 5 * Math.sin(z * 0.021), pz = z + 4 * Math.sin(x * 0.027), row = Math.floor(pz / CD), u = px / CW + fr(row * 0.618034), col = Math.floor(u), fx = u - col, fz = pz / CD - row;
  return { row, col, kind: fr(col * 0.7548777 + row * 0.5698403), edge: Math.min(Math.min(fx, 1 - fx) * CW, Math.min(fz, 1 - fz) * CD) };
}

/** which field a point lies in and how it was worked: one text for the battle's ground and the home's (needs p, n1, n2, n4, gl, px, past, earth; sets f, gFur, gDir) */
export const FIELD = `        // which field
        float qx = p.x + 5.0 * sin(p.y * 0.021), qz = p.y + 4.0 * sin(p.x * 0.027), row = floor(qz / ${CD.toFixed(1)}), uu = qx / ${CW.toFixed(1)} + fract(row * 0.618034), col = floor(uu), fx = uu - col, fz = qz / ${CD.toFixed(1)} - row;
        float kind = fract(col * 0.7548777 + row * 0.5698403), edge = min(min(fx, 1.0 - fx) * ${CW.toFixed(1)}, min(fz, 1.0 - fz) * ${CD.toFixed(1)}) + (n4 - 0.5) * 1.6;
        float sw = step(0.5, fract(col * 0.5 + row * 0.25 + 0.1)), a = sw > 0.5 ? qx : qz, s1 = sin(a * 5.2 + (n2 - 0.5) * 1.5), fade = smoothstep(0.55, 0.16, px); gDir = sw > 0.5 ? vec2(1.0, 0.0) : vec2(0.0, 1.0); gFur = 0.0;
        // broad bands where the cart and the plough turned stay readable from the tower
        float band = sin(a * 0.87 + n1 * 2.0) * 0.5 + 0.5, patchy = smoothstep(0.25, 0.75, n1 * 0.5 + n2 * 0.5);
        vec3 f = past;
        if (kind > 0.30 && kind <= 0.52) { f = earth * (0.70 + 0.13 * s1 * fade * (0.4 + n4) + 0.26 * band + 0.3 * (n4 - 0.5)); gFur = cos(a * 5.2) * fade; }
        else if (kind > 0.52 && kind <= 0.80) { vec3 st = mix(vec3(0.40, 0.285, 0.125), vec3(0.53, 0.40, 0.19), patchy) * (0.6 + 1.1 * gl + 0.25 * n4); f = mix(st, earth * 0.9, (0.30 + 0.17 * s1 * fade * (0.4 + n4)) * (1.0 - 0.5 * band)); f *= 0.86 + 0.2 * band; gFur = cos(a * 5.2) * fade * 0.5; }
        else if (kind > 0.80) { vec3 yg = mix(vec3(0.085, 0.145, 0.045), vec3(0.15, 0.21, 0.07), patchy) * (0.5 + 2.6 * gl); f = mix(earth * 0.75, yg, 0.68 + 0.17 * s1 * fade * (0.4 + n4)); gFur = cos(a * 5.2) * fade * 0.4; }
        float field = smoothstep(0.8, 2.6, edge); vec3 verge = past * vec3(0.85, 0.95, 0.8); f = mix(verge, f, field); gFur *= field;`;
export function groundMat(tl: THREE.TextureLoader) {
  const tx = (f: string, srgb = true) => { const t = tl.load('tex/pbr/' + f + '.webp'); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
  const m = new THREE.MeshStandardMaterial({ roughness: 0.95 }); m.userData.air = true;
  const u = { tGr: { value: tx('leafy_grass_d') }, tSp: { value: tx('sparse_grass_d') }, tMu: { value: tx('brown_mud_02_d') }, tN: { value: tx('brown_mud_02_n', false) }, tRk: { value: tx('rock_face_03_d') } };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, AIR, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp, vWn;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWp = position; vWn = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vWp, vWn; uniform sampler2D tGr, tSp, tMu, tN, tRk; ${NOISE} float gWet, gFur; vec2 gDir;
      vec3 two(sampler2D t, vec2 p, float w){ return mix(texture2D(t, p / 5.3).rgb, texture2D(t, mat2(0.8, 0.6, -0.6, 0.8) * p / 13.7 + 0.37).rgb, w); }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
      { vec2 p = vWp.xz; float n1 = n3(vec3(p * 0.045, 1.0)), n2 = n3(vec3(p * 0.19, 4.0)), n4 = n3(vec3(p * 0.9, 7.0)), w = smoothstep(0.3, 0.7, n2), px = max(fwidth(p.x), fwidth(p.y));
        vec3 grass = two(tGr, p, w), thin = two(tSp, p, 1.0 - w), mud = two(tMu, p, w);
        float gl = dot(grass, vec3(0.33)), ml = dot(mud, vec3(0.33));
        vec3 past = mix(vec3(0.115, 0.150, 0.045), vec3(0.225, 0.205, 0.085), smoothstep(0.35, 0.7, n1 * 0.6 + n2 * 0.4)) * (0.45 + 3.4 * gl); past = mix(past, thin * vec3(0.9, 0.95, 0.7), 0.35 * smoothstep(0.5, 0.75, n2));
        vec3 earth = mix(vec3(ml), mud, 0.7) * vec3(0.85, 0.72, 0.60);
${FIELD}
        // town: trodden earth between the houses, grass where nobody walks
        float land = smoothstep(${(FIELDS_Z - 16).toFixed(1)}, ${(FIELDS_Z + 6).toFixed(1)}, p.y + (n2 - 0.5) * 14.0), wide = smoothstep(150.0, 185.0, abs(p.x) + (n1 - 0.5) * 30.0);
        float trod = smoothstep(120.0, 60.0, length(vec2(p.x * 0.8, p.y - 170.0)) + (n2 - 0.5) * 50.0); vec3 town = mix(past, earth * (0.95 + 0.4 * n2), trod); f = mix(town, f, land); gFur *= land; f = mix(f, past * 0.8, wide * land); gFur *= 1.0 - wide;
${ROCK}
        // the track: two wet ruts and a grassy crown
        float tr = p.x - (13.0 + 6.0 * sin(p.y * 0.023) + 2.5 * sin(p.y * 0.061)) + (n2 - 0.5) * 0.8, on = smoothstep(3.0, 1.9, abs(tr) + (n4 - 0.5) * 0.9) * smoothstep(200.0, 215.0, p.y), rut = smoothstep(0.55, 0.2, abs(abs(tr) - 0.95));
        f = mix(f, earth * mix(1.15, 0.45, rut), on); f = mix(f, past * 0.9, on * smoothstep(0.45, 0.15, abs(tr)) * smoothstep(0.35, 0.6, n2)); gFur *= 1.0 - on;
        gWet = on * rut * 0.75 * smoothstep(0.55, 0.85, n3(vec3(p * vec2(0.8, 0.22), 9.0))); f = mix(f, earth * 0.35, gWet);
        // dew and thin frost lie where the sun has not reached
        f = mix(f, vec3(0.42, 0.47, 0.52), 0.16 * smoothstep(0.45, 0.8, n1) * (1.0 - gWet));
        diffuseColor.rgb = f * (0.78 + 0.44 * n1); }`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(0.94, 0.42, gWet);')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 a = texture2D(tN, vWp.xz / 4.1).xyz * 2.0 - 1.0; vec3 wn = normalize(normalize(vWn) + vec3(a.x, 0.0, -a.y) * 0.8 * (1.0 - gWet) + vec3(gDir.x, 0.0, gDir.y) * gFur * 0.26); normal = normalize((viewMatrix * vec4(wn, 0.0)).xyz); }`);
  };
  m.customProgramCacheKey = () => 'fields'; return m;
}

/** one spray of leaves, painted once; every tree, hedge and tuft is cut from it */
function leafTex(kind: 0 | 1) {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d')!, R = seeded(kind + 5);
  if (kind === 0) for (let i = 0; i < 150; i++) { const a = R() * 6.283, r = Math.pow(R(), 0.6) * 52, x = 64 + Math.cos(a) * r, y = 64 + Math.sin(a) * r, l = 90 + R() * 150; g.fillStyle = `rgb(${l},${l},${l})`; g.beginPath(); g.ellipse(x, y, 4 + R() * 5, 2 + R() * 2.6, R() * 6.283, 0, 6.283); g.fill(); }
  else for (let i = 0; i < 46; i++) { const x = 64 + (R() - 0.5) * 70, l = 110 + R() * 140, h = 50 + R() * 70, d = (R() - 0.5) * 50; g.strokeStyle = `rgb(${l},${l},${l})`; g.lineWidth = 2 + R() * 2; g.beginPath(); g.moveTo(x, 128); g.quadraticCurveTo(x + d * 0.2, 128 - h * 0.6, x + d, 128 - h); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
const leafMat = (kind: 0 | 1) => { const m = new THREE.MeshStandardMaterial({ map: leafTex(kind), alphaTest: 0.42, side: THREE.DoubleSide, roughness: 0.9, vertexColors: true });
  // light comes through leaves: against the sun their edges burn gold
  m.onBeforeCompile = (s) => { s.uniforms.uSunD = AIR.uAirSun; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uSunD;').replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n{ vec3 sd = normalize((viewMatrix * vec4(uSunD, 0.0)).xyz); float b = max(dot(normalize(vNormal), sd), 0.0); totalEmissiveRadiance += diffuseColor.rgb * vec3(1.9, 1.15, 0.5) * b * b * 0.55; }'); }; m.customProgramCacheKey = () => 'leaf'; realLeaf(m, kind); return m; };
/** a crown of leaf cards inside an ellipsoid; the shading runs round the crown, not the card */
function crown(R: () => number, n: number, rx: number, ry: number, rz: number, cy: number, size: number, col: number) {
  const gs: G[] = [], base = new THREE.Color(col), q = new THREE.Quaternion(), e = new THREE.Euler();
  for (let i = 0; i < n; i++) { const a = R() * 6.283, h = R() * 2 - 1, k = Math.sqrt(1 - h * h), r = 0.55 + 0.45 * R(), d = V(Math.cos(a) * k * rx * r, h * ry * r, Math.sin(a) * k * rz * r), s = size * (0.7 + 0.6 * R()), g = new THREE.PlaneGeometry(s, s); q.setFromEuler(e.set(R() * 6, R() * 6, R() * 6)); g.applyQuaternion(q); g.translate(d.x, cy + d.y, d.z);
    const N = V(d.x / rx, d.y / ry + 0.25, d.z / rz).normalize(), nn = g.getAttribute('normal'), c = base.clone().multiplyScalar((0.42 + 0.7 * (h * 0.5 + 0.5)) * (0.55 + 0.45 * r) * (0.85 + 0.3 * R())), C = new Float32Array(12); for (let v = 0; v < 4; v++) { nn.setXYZ(v, N.x, N.y, N.z); C.set([c.r, c.g, c.b], v * 3); } g.setAttribute('color', new THREE.BufferAttribute(C, 3)); gs.push(g); }
  return join(gs);
}
/** gable roof: ridge along x, eaves over the walls */
export function gable(w: number, h: number, d: number, over = 0.45): G {
  const x = w / 2 + over, z = d / 2 + over, y0 = -over * h / (d / 2), P = [[-x, y0, z], [x, y0, z], [x, h, 0], [-x, h, 0], [x, y0, -z], [-x, y0, -z], [-x, h, 0], [x, h, 0]], g = new THREE.BufferGeometry(), p: number[] = [], uv: number[] = [];
  const tri = (...i: number[][]) => i.forEach((v) => { p.push(...v); uv.push(v[0], v[1]); }); const quad = (a: number[], b: number[], c: number[], e: number[]) => tri(a, b, c, a, c, e);
  quad(P[0], P[1], P[2], P[3]); quad(P[4], P[5], P[6], P[7]); const lo = (v: number[]) => [v[0], v[1] - 0.22, v[2]]; quad(lo(P[1]), lo(P[0]), lo(P[3]), lo(P[2])); quad(lo(P[5]), lo(P[4]), lo(P[7]), lo(P[6])); quad(lo(P[0]), lo(P[1]), P[1], P[0]); quad(lo(P[4]), lo(P[5]), P[5], P[4]);
  for (const s of [-1, 1]) { const X = s * x, a = [X, y0, z], b = [X, y0, -z], c = [X, h, 0]; for (const e of [a, b]) { if ((s > 0) === (e === a)) quad(lo(e), lo(c), c, e); else quad(lo(c), lo(e), e, c); } const gx = s * w / 2, l = [gx, 0, d / 2], r = [gx, 0, -d / 2], t = [gx, h * 0.97, 0]; if (s > 0) tri(l, r, t); else tri(r, l, t); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.computeVertexNormals(); return g;
}
const stone = (() => { const g = rock(0); g.computeVertexNormals(); return g; })();
/** a dry stone wall from x0 to x1 */
export function stoneWall(x0: number, x1: number, z: number, y: Y): G {
  const R = seeded(Math.round(x0 * 7 + z)), g: G[] = [], r = stone, n = Math.round((x1 - x0) / 0.62);
  for (let c = 0; c < 3; c++) for (let i = 0; i < n; i++) { if (c === 2 && R() < 0.18) continue; const x = x0 + (i + 0.5 * (c % 2) + 0.3 * R()) * (x1 - x0) / n, w = z + Math.sin(x * 0.7) * 0.3; g.push(part(r, new THREE.Color(0x8b8378).multiplyScalar(0.6 + R() * 0.55), { p: [x, y(x, w) + 0.16 + c * 0.37, w], r: [R() * 0.4, R() * 6, R() * 0.4], s: [0.44, 0.27, 0.42 - c * 0.05] })); }
  return join(g);
}

/** hedges, trees, fences, stooks, a burnt farm, their camp on the far side. keep = where nothing tall may stand */
/** keep: ground the caller needs clear (the home's own roads and rails) */
export function country(y: Y, keep: (x: number, z: number) => boolean = () => false, tufts = true) {
  const grass: THREE.InstancedMesh[] = []; const o = new THREE.Group(), R = seeded(77), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), wood = solid({ rough: 0.95, metal: 0, wear: 0.5 }), leaf = leafMat(0), blade = leafMat(1), col = new THREE.Color();
  const put = (g: G, m: THREE.Material, at: { x: number; z: number; s: number; h?: number; yaw?: number; c?: THREE.Color; dy?: number }[], shadow = true) => { if (!at.length) return; const im = new THREE.InstancedMesh(g, m, at.length); at.forEach((a, i) => { m4.compose(V(a.x, y(a.x, a.z) + (a.dy ?? 0), a.z), q.setFromEuler(e.set(0, a.yaw ?? R() * 6.283, 0)), V(a.s, a.s * (a.h ?? 1), a.s)); im.setMatrixAt(i, m4); if (a.c) im.setColorAt(i, a.c); }); im.castShadow = shadow; im.receiveShadow = true; im.frustumCulled = false; o.add(im); return im; };
  const arena = (x: number, z: number, pad = 0) => Math.abs(x) < 62 + pad && z > 262 - pad && z < 436 + pad, home = (x: number, z: number) => x > -94 && x < -28 && z > 228 && z < 312, road = (x: number, z: number) => Math.abs(x - trackX(z)) < 4.5, rail = (x: number) => Math.abs(x) < 5, strip = (x: number, z: number) => x > 84 && x < 180 && z > 140 && z < 410;
  /* ground kept for what gets built later: barracks, train shed, mast */ const plots = (x: number, z: number) => (x > 36 && x < 112 && z > 226 && z < 310) || (x > -28 && x < -4 && z > 272 && z < 328) || (x > 0 && x < 28 && z > 186 && z < 274) || Math.hypot(x + 84, z - 330) < 7;
  const clear = (x: number, z: number) => keep(x, z) || plots(x, z) || home(x, z) || road(x, z) || rail(x) || strip(x, z);
  // hedges walk every field edge
  type At = { x: number; z: number; s: number; h?: number; yaw?: number; c?: THREE.Color; dy?: number }; const hedge: At[] = [], oak: At[][] = [[], []], poplar: At[] = [], posts: At[] = [], tuft: At[] = [], stook: At[] = [];
  for (let x = -230; x < 230; x += 2.1) for (let z = 240; z < 560; z += 2.1) { const c = cellAt(x, z); if (c.edge > 1.05 || clear(x, z)) continue; const gap = fr(c.col * 0.37 + c.row * 0.71 + Math.floor((x + z) / 19) * 0.618); if (arena(x, z)) { if (gap < 0.3 && R() < 0.55) posts.push({ x, z, s: 1, yaw: R() * 0.4 }); continue; }
    if (gap < 0.72 && R() < 0.8) hedge.push({ x: x + R() - 0.5, z: z + R() - 0.5, s: 0.9 + R() * 0.6, h: 0.8 + R() * 0.5, c: col.setHSL(0.17 + R() * 0.08, 0.35, 0.42 + R() * 0.2).clone() }); if (R() < 0.035 && !arena(x, z, 8)) oak[R() < 0.5 ? 0 : 1].push({ x, z, s: 0.75 + R() * 0.6, c: col.setHSL(0.07 + R() * 0.13, 0.4, 0.45 + R() * 0.18).clone() }); }
  // woods on the slopes, poplars along the track beyond the fight
  for (let i = 0; i < 260; i++) { const a = R(), side = R() < 0.5 ? -1 : 1, x = side * (150 + Math.pow(a, 1.3) * 150), z = 215 + R() * 380; if (!strip(x, z) && !keep(x, z)) oak[i % 2].push({ x, z, s: 0.8 + R() * 0.7, c: col.setHSL(0.08 + R() * 0.12, 0.35, 0.36 + R() * 0.16).clone() }); }
  for (let i = 0; i < 120; i++) { const x = (R() - 0.5) * 420, z = 520 + R() * 80; oak[i % 2].push({ x, z, s: 0.9 + R() * 0.6, c: col.setHSL(0.1 + R() * 0.1, 0.3, 0.34 + R() * 0.12).clone() }); }
  for (let z = 446; z < 560; z += 9.5) for (const s of [-6, 6]) poplar.push({ x: trackX(z) + s + R(), z: z + R() * 2, s: 0.85 + R() * 0.35, c: col.setHSL(0.13 + R() * 0.05, 0.45, 0.5).clone() });
  for (const [x, z] of [[-72, 322], [-78, 344], [70, 318], [76, 352], [-68, 372]] as const) oak[0].push({ x, z, s: 1.0 + R() * 0.4, c: col.setHSL(0.09 + R() * 0.05, 0.5, 0.52).clone() });
  // grass, thickest on the verges
  if (tufts) for (let i = 0; i < 26000 && tuft.length < 5200; i++) { const x = (R() - 0.5) * 170, z = 252 + Math.pow(R(), 1.3) * 160, c = cellAt(x, z); if (rail(x) || keep(x, z) || Math.abs(x - trackX(z)) < 2.2) continue; const want = c.edge < 2.4 ? 0.9 : c.kind <= 0.3 ? 0.22 : c.kind <= 0.52 ? 0.01 : 0.10; if (R() > want) continue; const gold = c.kind > 0.52 && c.kind <= 0.8 && c.edge > 2; tuft.push({ x, z, s: 0.5 + R() * 0.55, h: 0.7 + R() * 0.7, c: col.setHSL(gold ? 0.11 : 0.15 + R() * 0.08, gold ? 0.45 : 0.36, gold ? 0.6 : 0.42 + R() * 0.18).clone() }); }
  // stooks in rows on the stubble
  for (let x = -110; x < 110; x += 8.5) for (let z = 262; z < 470; z += 8.5) { const c = cellAt(x, z); if (c.kind > 0.52 && c.kind <= 0.8 && c.edge > 4 && !clear(x, z) && R() < 0.62) stook.push({ x: x + R() * 1.6, z: z + R() * 1.6, s: 0.8 + R() * 0.25 }); }
  const trunk = (h: number, w: number) => { const g: G[] = [beam(V(0, -0.5, 0), V(0.2, h, 0.1), w, 0x4a3b2e, true)]; for (let i = 0; i < 4; i++) { const a = i * 1.7; g.push(beam(V(0.15, h * (0.6 + i * 0.08), 0.05), V(Math.cos(a) * h * 0.45, h * (1.05 + i * 0.07), Math.sin(a) * h * 0.45), w * 0.45, 0x43352a, true)); } return join(g); };
  oak.forEach((at, k) => { put(crown(seeded(31 + k), 64, 3.6 - k * 0.7, 3.0 + k * 0.6, 3.4 - k * 0.5, 6.4, 2.7, 0x8a8a4a), leaf, at); });
  { const all = [...oak[0], ...oak[1]].filter((a) => Math.abs(a.x) < 170 && a.z < 480); put(trunk(5, 0.5), wood, all.map((a) => ({ ...a, c: undefined }))); }
  put(crown(seeded(40), 46, 1.25, 6.2, 1.25, 8.2, 1.9, 0x8c8f4c), leaf, poplar); put(crown(seeded(41), 15, 1.3, 0.85, 1.1, 0.85, 1.35, 0x74793c), leaf, hedge);
  { const g: G[] = []; for (let i = 0; i < 2; i++) { const p = new THREE.PlaneGeometry(1.3, 1); p.translate(0, 0.46, 0); p.rotateY(i * 1.57 + 0.3); const n = p.getAttribute('normal'), C = new Float32Array(12); for (let v = 0; v < 4; v++) { n.setXYZ(v, 0, 1, 0); const k = v < 2 ? 1 : 0.35; C.set([k, k, k * 0.9], v * 3); } p.setAttribute('color', new THREE.BufferAttribute(C, 3)); g.push(p); } put(join(g), blade, tuft, false); if (tuft.length) grass.push(o.children[o.children.length - 1] as THREE.InstancedMesh); }
  { const g: G[] = []; for (let i = 0; i < 7; i++) { const a = i * 0.9; g.push(part(new THREE.ConeGeometry(0.42, 1.7, 5), i % 2 ? 0xb8934e : 0xa07c3e, { p: [Math.cos(a) * 0.42, 0.8, Math.sin(a) * 0.42], r: [Math.sin(a) * -0.28, 0, Math.cos(a) * 0.28] })); } put(join(g), wood, stook); }
  put(join([part(box(0.13, 1.5, 0.13), 0x5a4a3a, { p: [0, 0.6, 0] }), part(box(2.3, 0.1, 0.06), 0x6b5a48, { p: [1.0, 1.05, 0], r: [0, 0, 0.05] }), part(box(2.3, 0.1, 0.06), 0x62523f, { p: [1.0, 0.62, 0], r: [0, 0, -0.06] })]), wood, posts);
  // the burnt farm on the left, a barn on the right
  { const g: G[] = [], hx = -60, hz = 338, hy = y(hx, hz) - 0.3; g.push(part(box(12, 5, 0.5), 0x9a8d78, { p: [hx, hy + 2.5, hz - 4] }), part(box(7, 3.4, 0.5), 0x8d806c, { p: [hx + 2.5, hy + 1.7, hz + 4] }), part(box(0.5, 6.4, 8), 0x94866f, { p: [hx - 6, hy + 3.2, hz] }), part(box(0.5, 4, 5), 0x7a6c5a, { p: [hx + 6, hy + 2, hz - 1.5] }), part(box(1.5, 9.5, 1.5), 0x6a5648, { p: [hx - 4.8, hy + 4.7, hz + 0.6] }));
    for (const [a, w] of [[-3.4, 1.3], [0.2, 1.1], [3.2, 1.3]]) g.push(part(box(w, 1.6, 0.1), 0x0c0a09, { p: [hx + a, hy + 2.3, hz - 4.28] })); for (let i = 0; i < 6; i++) { const x = hx - 5 + i * 2; g.push(beam(V(x, hy + 5, hz - 4), V(x + 0.3, hy + 8 - i * 0.35, hz + (i % 2) * 0.6), 0.22, 0x17120f)); if (i < 4) g.push(beam(V(x, hy + 4.4, hz + 4), V(x + 0.3, hy + 8 - i * 0.4, hz), 0.22, 0x17120f)); }
    for (let i = 0; i < 26; i++) g.push(part(stone, new THREE.Color(0x6d6152).multiplyScalar(0.5 + R() * 0.6), { p: [hx + (R() - 0.2) * 11, hy + 0.3, hz + (R() - 0.3) * 10], s: [0.3 + R() * 0.7, 0.25 + R() * 0.4, 0.3 + R() * 0.6] }));
    const bx = 78, bz = 334, by = y(bx, bz) - 0.3; g.push(part(box(15, 5, 9), 0x5b4636, { p: [bx, by + 2.5, bz] }), part(gable(15, 4.2, 9, 0.7), 0x7a6038, { p: [bx, by + 5, bz] }), part(box(3.4, 3.8, 0.2), 0x1a1410, { p: [bx - 1, by + 1.9, bz - 4.55] }));
    const m = new THREE.Mesh(join(g), solid({ rough: 0.95, metal: 0, brick: 0.7, wear: 0.9 })); m.castShadow = m.receiveShadow = true; o.add(m); }
  // their camp: rows of tents, a wood tower, long banners against the light
  { const g: G[] = [], b: G[] = []; for (let i = 0; i < 44; i++) { const x = -96 + (i % 15) * 13.5 + R() * 3, z = 452 + Math.floor(i / 15) * 13 + R() * 3; if (Math.abs(x - trackX(z)) < 7 || rail(x) || keep(x, z)) continue; g.push(part(gable(4.6, 3.2, 5, 0), i % 6 ? 0xb3a588 : 0x8a2a20, { p: [x, y(x, z), z], r: [0, 1.57 + (R() - 0.5) * 0.3, 0] })); }
    for (const x of [-52, 54]) { const z = 446, h = y(x, z); for (const [a, c] of [[-2, -2], [2, -2], [-2, 2], [2, 2]]) b.push(beam(V(x + a, h, z + c), V(x + a * 0.6, h + 13, z + c * 0.6), 0.35, 0x3a2c20)); b.push(part(box(4.2, 0.3, 4.2), 0x4a3a2a, { p: [x, h + 12, z] }), part(new THREE.ConeGeometry(3.4, 2.6, 4), 0x33261c, { p: [x, h + 16, z], r: [0, 0.785, 0] })); }
    const m = new THREE.Mesh(join([...g, ...b]), solid({ rough: 0.95, metal: 0, wear: 0.6 })); m.castShadow = true; o.add(m); }
  // night's mist still lying in the low ground
  const mist: THREE.ShaderMaterial[] = []; for (const [x, dy, z, w, h, a] of [[-20, 3, 392, 230, 9, 0.16], [30, 4, 436, 300, 13, 0.28], [0, 7, 496, 420, 24, 0.42], [0, 14, 570, 620, 46, 0.6], [-100, 3, 330, 80, 9, 0.35], [112, 4, 344, 90, 11, 0.4]] as const) {
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...AIR, uT: { value: 0 }, uA: { value: a } }, vertexShader: 'varying vec2 vU; varying vec3 vP; void main(){ vU = uv; vec4 p = modelMatrix * vec4(position, 1.0); vP = p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }', fragmentShader: `varying vec2 vU; varying vec3 vP; uniform float uT, uA; ${airGLSL} ${NOISE} void main(){ float n = n3(vec3(vP.x * 0.03 + uT * 0.05, vP.y * 0.12, vP.z + uT * 0.04)) * 0.65 + n3(vec3(vP.x * 0.09 - uT * 0.03, vP.y * 0.3, vP.z)) * 0.35; float e = smoothstep(0.0, 0.25, vU.x) * smoothstep(1.0, 0.75, vU.x) * smoothstep(0.0, 0.3, vU.y) * smoothstep(1.0, 0.3, vU.y); vec3 V = normalize(vP - cameraPosition); gl_FragColor = vec4(airCol(V) * (0.95 + n * 0.5), uA * e * smoothstep(0.2, 0.7, n)); }` });
    const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m); p.position.set(x, y(x, z) + dy, z); p.rotation.y = Math.PI; p.renderOrder = 5; mist.push(m); o.add(p); }
  return { group: o, /** the tufts, planted in no order, so fewer of them still cover the field */ grass, /** the farm and their camp still smoke */ smoke: [V(-61, y(-61, 338) + 5, 338), V(-30, y(-30, 456) + 2, 456), V(48, y(48, 462) + 2, 462)], update(dt: number) { for (const m of mist) m.uniforms.uT.value += dt; } };
}

/** the one sunrise: the battle, the town and the kitchen all wake under this sky */
export const DAWN = { cool: new THREE.Color(0.20, 0.27, 0.38), warm: new THREE.Color(0.66, 0.31, 0.17), sky: { zenith: new THREE.Color(0.10, 0.20, 0.38), mid: new THREE.Color(0.30, 0.38, 0.52), low: new THREE.Color(0.66, 0.50, 0.42), glow: new THREE.Color(1.15, 0.55, 0.20), disc: new THREE.Color(48, 30, 15), cloudLit: new THREE.Color(1.35, 0.72, 0.46), cloudDark: new THREE.Color(0.17, 0.19, 0.28), cover: 0.6, seed: 8.6, scale: 0.8, ground: new THREE.Color(0.13, 0.115, 0.09) } };
/** sunrise ahead of you as you look north from the town; call it before anything reads st.sunDir */
/** gas lamps through the streets: a post, a bright glass and the warm pool it throws on the ground. Three draws */
export function streetLamps(y: Y) {
  const R = seeded(23), at: [number, number][] = []; for (let i = 0; i < 900 && at.length < 84; i++) { const x = (R() - 0.5) * 170, z = 78 + R() * 190; if (Math.abs(x) < 5 || at.some((p) => Math.hypot(p[0] - x, p[1] - z) < 13)) continue; at.push([x, z]); }
  const o = new THREE.Group(), n = at.length, post = new THREE.InstancedMesh(cyl(0.07, 0.12, 4.6, 6), new THREE.MeshStandardMaterial({ color: 0x15171a, roughness: 0.6 }), n), glass = new THREE.InstancedMesh(new THREE.SphereGeometry(0.3, 8, 6), new THREE.MeshBasicMaterial({ color: new THREE.Color(9, 5, 1.9), toneMapped: false }), n);
  const pool = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -60, vertexShader: 'varying vec2 v; void main(){ v = position.xy * 2.0; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }', fragmentShader: 'varying vec2 v; void main(){ float d = dot(v, v); gl_FragColor = vec4(vec3(0.26, 0.125, 0.042) * pow(max(0.0, 1.0 - d), 2.2), 1.0); }' }), n);
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = V(0, 0, 1), one = V(1, 1, 1); at.forEach(([x, z], i) => { const h = y(x, z), e = 2; post.setMatrixAt(i, M.makeTranslation(x, h + 2.3, z)); glass.setMatrixAt(i, M.makeTranslation(x, h + 4.7, z)); q.setFromUnitVectors(up, V(y(x - e, z) - y(x + e, z), 2 * e, y(x, z - e) - y(x, z + e)).normalize()); pool.setMatrixAt(i, M.compose(V(x, h + 0.12, z), q, one.clone().multiplyScalar(19))); });
  for (const m of [post, glass, pool]) { m.frustumCulled = false; o.add(m); } pool.renderOrder = 3; return o;
}
/** the same valley by night: moonlight, and every window lit */
export function night(st: Stage) {
  const c = st.cine; st.sunDir.set(-0.42, 0.5, 0.75).normalize(); st.lightDir.set(-0.62, 0.62, -0.25).normalize();
  AIR.uAirSun.value.copy(st.sunDir); AIR.uAirCool.value.setRGB(0.020, 0.034, 0.066); AIR.uAirWarm.value.setRGB(0.045, 0.062, 0.10);
  const sky = paintSky(c.renderer, { sun: st.sunDir, zenith: new THREE.Color(0.006, 0.012, 0.032), mid: new THREE.Color(0.016, 0.030, 0.066), low: new THREE.Color(0.040, 0.058, 0.10), glow: new THREE.Color(0.05, 0.07, 0.11), disc: new THREE.Color(5, 5.6, 6.6), cloudLit: new THREE.Color(0.085, 0.11, 0.17), cloudDark: new THREE.Color(0.012, 0.018, 0.034), cover: 0.5, seed: 8.6, scale: 0.8, ground: new THREE.Color(0.012, 0.015, 0.024) });
  st.scene.background = sky.back; st.scene.environment = sky.env; st.scene.environmentIntensity = 2.4; c.sun.copy(st.sunDir);
  const L = st.sun; L.color.set(0x9db8e8); L.intensity = 3.4; L.position.copy(L.target.position).addScaledVector(st.lightDir, 300); st.fill.color.set(0x5f7fb8); st.fill.intensity = 0.5;
  Object.assign(c.grade, { bloom: 0.7, threshold: 1.0, shafts: 0, sat: 1.05 });
}
export function dawn(st: Stage, at = V(0, 0, 330)) {
  const c = st.cine; st.sunDir.set(0.30, 0.135, 0.94).normalize(); st.lightDir.set(0.46, 0.36, 0.81).normalize(); st.far.visible = false;
  AIR.uAirSun.value.copy(st.sunDir); AIR.uAirCool.value.copy(DAWN.cool); AIR.uAirWarm.value.copy(DAWN.warm); AIR.uAirD.value.set(0.0015, 0.016, 0, 9);
  const sky = paintSky(c.renderer, { sun: st.sunDir, ...DAWN.sky });
  st.scene.background = sky.back; st.scene.environment = sky.env; st.scene.environmentIntensity = 0.8; c.sun.copy(st.sunDir);
  c.grade = GRADE({ exposure: 0.95, bloom: 0.5, threshold: 1.35, shafts: 0.5, shadow: new THREE.Color(0.86, 0.98, 1.14), light: new THREE.Color(1.08, 1.0, 0.88), sat: 1.12, contrast: 1.2, vignette: 0.3, grain: 0.025 });
  const L = st.sun, sc = L.shadow.camera; L.color.set(0xffc38a); L.intensity = 6.2; L.target.position.copy(at); L.position.copy(at).addScaledVector(st.lightDir, 300); sc.left = -120; sc.right = 120; sc.top = 75; sc.bottom = -75; sc.near = 60; sc.far = 560; sc.updateProjectionMatrix();
  st.fill.color.set(0x9fbce0); st.fill.intensity = 1.15; st.fill.position.set(-30, 60, -60); realDawn(st, AIR, paintSky);
}

/** a flag that moves like cloth: seams, a device, a torn or cut edge. side 0 = ours, the bridge in its ring; 1 = theirs, the wheel */
const flagT = { value: 0 }; export const wave = (t: number) => { flagT.value = t; };
/** the cloth's picture, for flagCloth and for the bridge's ranks (view.ts) */
export function flagArt(side: 0 | 1) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 170; const g = c.getContext('2d')!, R = seeded(3 + side), ink = side ? '#1a0d0b' : '#e9d9a8';
  g.fillStyle = side ? '#96201a' : '#2a5ea8'; g.fillRect(0, 0, 256, 170); for (let i = 0; i < 2600; i++) { g.fillStyle = `rgba(${R() < 0.5 ? '0,0,0' : '255,255,255'},${R() * 0.07})`; g.fillRect(R() * 256, R() * 170, 1 + R() * 7, 1); }
  g.strokeStyle = ink; g.lineWidth = 7; g.strokeRect(10, 10, 236, 150); g.lineWidth = 8; g.beginPath(); g.arc(116, 85, 46, 0, 6.283); g.stroke();
  if (side) { g.lineWidth = 7; for (let i = 0; i < 4; i++) { const a = i * 0.785; g.beginPath(); g.moveTo(116 - Math.cos(a) * 44, 85 - Math.sin(a) * 44); g.lineTo(116 + Math.cos(a) * 44, 85 + Math.sin(a) * 44); g.stroke(); } } else { g.lineWidth = 7; g.beginPath(); g.moveTo(74, 100); g.lineTo(158, 100); g.moveTo(96, 62); g.lineTo(96, 116); g.moveTo(136, 62); g.lineTo(136, 116); g.stroke(); g.lineWidth = 4; g.beginPath(); g.moveTo(76, 86); g.quadraticCurveTo(86, 84, 96, 64); g.quadraticCurveTo(116, 108, 136, 64); g.quadraticCurveTo(146, 84, 156, 86); g.stroke(); }
  // swallow tail, and a few holes where shots went through
  g.globalCompositeOperation = 'destination-out'; g.beginPath(); g.moveTo(257, 28); g.lineTo(206, 85); g.lineTo(257, 142); g.fill(); for (let i = 0; i < 5; i++) { g.beginPath(); g.arc(40 + R() * 160, 20 + R() * 130, 1.5 + R() * 3, 0, 6.283); g.fill(); }
  return c;
}
export function flagCloth(w: number, h: number, side: 0 | 1): THREE.Mesh {
  const t = new THREE.CanvasTexture(flagArt(side)); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  const m = new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.85, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0.32 });
  m.onBeforeCompile = (s) => { s.uniforms.uFt = flagT; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uFt;').replace('#include <begin_vertex>', `#include <begin_vertex>\n{ float k = uv.x, p = k * 7.5 - uFt * 5.2 + modelMatrix[3].x; transformed.z += sin(p) * 0.34 * k + sin(p * 1.9 + uv.y * 2.0) * 0.10 * k; transformed.y -= k * k * ${(h * 0.14).toFixed(2)}; }`).replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n{ float k = uv.x, p = k * 7.5 - uFt * 5.2 + modelMatrix[3].x; objectNormal = normalize(vec3(-cos(p) * 0.85 * k, 0.12, 1.0)); }'); }; m.customProgramCacheKey = () => 'flag' + h;
  const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h, 14, 3).translate(w / 2, 0, 0), m); o.castShadow = true;
  if (new URLSearchParams(location.search).has('real')) {   // lab: the shadow waves with the cloth and hangs from a pole; the dye does not glow
    m.emissiveIntensity = 0.12; m.color.setRGB(0.86, 0.82, 0.78); const d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: t, alphaTest: 0.5, side: THREE.DoubleSide });
    d.onBeforeCompile = (s) => { s.uniforms.uFt = flagT; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uFt;').replace('#include <begin_vertex>', `#include <begin_vertex>\n{ float k = uv.x, p = k * 7.5 - uFt * 5.2 + modelMatrix[3].x; transformed.x *= 0.72; transformed.z += sin(p) * 0.5 * k + sin(p * 1.9 + uv.y * 2.0) * 0.2 * k; transformed.y += sin(p * 0.8 + 1.0) * 0.22 * k - k * k * ${(h * 0.3).toFixed(2)}; }`); }; d.customProgramCacheKey = () => 'flagshadow' + h; o.customDepthMaterial = d;
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 6.6, 5).translate(0, -2.9, 0), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); pole.castShadow = true; o.add(pole); }
  return o;
}
/** what a held shot shows: a cold ring turned to you, tight and bright */
export function haloMat() {
  return new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: { value: 0 } }, vertexShader: 'varying vec2 vU; varying float vI; void main(){ vU = position.xy * 2.0; vI = instanceMatrix[3].x; vec4 c = viewMatrix * vec4(instanceMatrix[3].xyz, 1.0); float s = 0.42 + 0.006 * -c.z; c.xy += position.xy * s * 1.5; gl_Position = projectionMatrix * c; }', fragmentShader: 'varying vec2 vU; varying float vI; uniform float uT; void main(){ float r = length(vU); float q = fract(uT * 0.7 + vI * 0.37); float ring = smoothstep(0.10, 0.0, abs(r - 0.25 - 0.65 * q)) * (1.0 - q); float a = exp(-r * r * 9.0) * 0.45 + ring * 0.22; gl_FragColor = vec4(vec3(0.55, 1.5, 3.0) * a * smoothstep(1.0, 0.8, r), 1.0); }' });
}

/** cavalry horses, about 700 triangles each: neck, barrel, tail and four jointed legs that gallop in the shader. Facing +z, feet at y 0 */
export function horses(n: number) {
  const g: G[] = [], tag = (p: G, amp: number, phase: number, pivot: number, knee: number) => { const c = p.getAttribute('position').count, a = new Float32Array(c * 4); for (let i = 0; i < c; i++) a.set([amp, phase, pivot, knee], i * 4); p.setAttribute('aSw', new THREE.BufferAttribute(a, 4)); g.push(p); };
  const ball = (x: number, y: number, z: number, sx: number, sy: number, sz: number, rx = 0, col = 0xffffff) => part(new THREE.SphereGeometry(1, 9, 7), col, { p: [x, y, z], s: [sx, sy, sz], r: [rx, 0, 0] });
  const limb = (a: THREE.Vector3, b: THREE.Vector3, r0: number, r1: number, col = 0xffffff) => { const d = b.clone().sub(a), q = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.clone().normalize()), e = new THREE.Euler().setFromQuaternion(q), m = a.clone().add(b).multiplyScalar(0.5); return part(cyl(r1, r0, d.length(), 7), col, { p: [m.x, m.y, m.z], r: [e.x, e.y, e.z] }); };
  for (const p of [ball(0, 1.22, 0, 0.31, 0.36, 0.80), ball(0, 1.26, -0.62, 0.32, 0.36, 0.40), ball(0, 1.22, 0.58, 0.27, 0.38, 0.36), limb(V(0, 1.32, 0.66), V(0, 1.98, 1.20), 0.25, 0.13), ball(0, 1.99, 1.33, 0.115, 0.15, 0.24, 0.5), limb(V(0, 1.95, 1.40), V(0, 1.72, 1.66), 0.105, 0.075), part(new THREE.ConeGeometry(0.05, 0.17, 4), 0xffffff, { p: [0.07, 2.17, 1.22] }), part(new THREE.ConeGeometry(0.05, 0.17, 4), 0xffffff, { p: [-0.07, 2.17, 1.22] }), limb(V(0, 1.60, 0.72), V(0, 2.12, 1.12), 0.10, 0.05, 0x15100d), ball(0, 1.27, -0.12, 0.335, 0.36, 0.42, 0, 0xb02a20), ball(0, 1.60, -0.10, 0.17, 0.07, 0.30, 0, 0x2a1810),
    /* haunch and shoulder, bridle, reins, breast strap, girth, bedroll, a blaze */ ball(0.17, 1.16, -0.66, 0.17, 0.32, 0.27), ball(-0.17, 1.16, -0.66, 0.17, 0.32, 0.27), ball(0.15, 1.14, 0.52, 0.14, 0.30, 0.22), ball(-0.15, 1.14, 0.52, 0.14, 0.30, 0.22), limb(V(0, 1.93, 1.44), V(0, 1.90, 1.49), 0.115, 0.112, 0x120c09), limb(V(0.10, 1.86, 1.50), V(0.12, 1.66, 0.12), 0.014, 0.014, 0x120c09), limb(V(-0.10, 1.86, 1.50), V(-0.12, 1.66, 0.12), 0.014, 0.014, 0x120c09), part(new THREE.TorusGeometry(0.30, 0.028, 4, 14), 0x1a100b, { p: [0, 1.30, 0.80], r: [0.5, 0, 0], s: [1, 1.1, 1] }), part(new THREE.TorusGeometry(0.335, 0.03, 4, 14), 0x1a100b, { p: [0, 1.24, 0.16], s: [1, 1.08, 1] }), part(cyl(0.10, 0.10, 0.62, 8), 0x8c8168, { p: [0, 1.66, -0.44], r: [0, 0, Math.PI / 2] }), part(box(0.05, 0.03, 0.30), 0xffffff, { p: [0, 2.06, 1.47], r: [0.72, 0, 0] })]) tag(p, 0, 0, 0, 0);
  tag(limb(V(0, 1.42, -0.96), V(0, 0.95, -1.52), 0.10, 0.05, 0x15100d), 0.35, 1.2, 1.42, 0);
  for (const [x, z, ph] of [[0.16, 0.56, 0], [-0.16, 0.56, 0.7], [0.17, -0.62, 2.9], [-0.17, -0.62, 3.6]] as const) { const b = z < 0 ? -0.1 : 0; tag(limb(V(x, 1.12, z), V(x, 0.60, z + b), 0.145, 0.075), 0.75, ph, 1.12, 0.60); tag(limb(V(x, 0.62, z + b), V(x, 0.10, z), 0.065, 0.045, 0xb0a8a0), 0.75, ph, 1.12, 0.60); tag(part(cyl(0.07, 0.085, 0.11, 7), 0x1a1614, { p: [x, 0.055, z + 0.02] }), 0.75, ph, 1.12, 0.60); }
  const uT = { value: 0 }, m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55 }), GALLOP = `{ float c = uGt + instanceMatrix[3].x * 1.7 + instanceMatrix[3].z * 0.9 * 0.0 + float(gl_InstanceID) * 2.39, w = sin(c + aSw.y), a = aSw.x * w; if (aSw.w > 0.0) { float kn = 1.25 * max(0.0, cos(c + aSw.y)); vec2 k = vec2(transformed.y - aSw.w, transformed.z - 0.0); if (transformed.y < aSw.w) { float zz = transformed.z, z0 = zz; float dy = transformed.y - aSw.w; transformed.z = z0 + sin(kn) * dy; transformed.y = aSw.w + cos(kn) * dy; } }
      if (aSw.x > 0.0) { float z0 = aSw.w > 0.0 ? (position.z > 0.0 ? 0.56 : -0.62) : -0.96; vec2 d = vec2(transformed.y - aSw.z, transformed.z - z0); transformed.y = aSw.z + cos(a) * d.x + sin(a) * d.y; transformed.z = z0 - sin(a) * d.x + cos(a) * d.y; }
      float pitch = 0.09 * sin(c + 1.5); float py = transformed.y - 1.2; transformed.y = 1.2 + py + sin(pitch) * transformed.z + 0.11 * (0.5 + 0.5 * sin(c)); }`;
  const bend = (x: THREE.Material) => { x.onBeforeCompile = (s) => { s.uniforms.uGt = uT; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aSw; uniform float uGt;').replace('#include <begin_vertex>', '#include <begin_vertex>\n' + GALLOP); }; x.customProgramCacheKey = () => 'horse' + x.type; };
  bend(m); const geo = join(g), im = new THREE.InstancedMesh(geo, m, n), depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); bend(depth); im.customDepthMaterial = depth; im.castShadow = im.receiveShadow = true; im.frustumCulled = false; im.count = 0;
  const R = seeded(12), col = new THREE.Color(); for (let i = 0; i < n; i++) im.setColorAt(i, col.set([0x3a2418, 0x55331f, 0x1d1713, 0x7a5030, 0x8a847c][Math.floor(R() * 5)])); const q = new THREE.Quaternion(), e3 = new THREE.Euler(0, 0, 0, 'YXZ'), m4 = new THREE.Matrix4();
  return { mesh: im, /** turn = leg time: stop adding to it and they hang in mid-stride */ gait: uT, set(i: number, x: number, y: number, z: number, yaw: number, pitch = 0, roll = 0, s = 1.35) { /* turns about its own middle, not its hooves */ q.setFromEuler(e3.set(pitch, yaw, roll)); const c = V(0, 1.2 * s, 0).applyQuaternion(q); m4.compose(V(x - c.x, y + 1.2 * s - c.y, z - c.z), q, V(s, s, s)); im.setMatrixAt(i, m4); if (i >= im.count) im.count = i + 1; im.instanceMatrix.needsUpdate = true; } };
}
/** the dark where a foot meets the ground: one soft disc per person */
export function footing(n: number) {
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, vertexShader: 'varying vec2 vU; void main(){ vU = position.xz * 2.0; gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(position, 1.0); }', fragmentShader: 'varying vec2 vU; void main(){ float r = length(vU); gl_FragColor = vec4(0.012, 0.012, 0.018, 0.62 * smoothstep(1.0, 0.1, r)); }' });
  const im = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), m, n), m4 = new THREE.Matrix4(); im.frustumCulled = false; im.count = 0; im.renderOrder = 1;
  return { mesh: im, clear() { im.count = 0; }, add(x: number, y: number, z: number, s = 1.15) { if (im.count >= n) return; m4.makeScale(s, 1, s); m4.setPosition(x, y + 0.05, z); im.setMatrixAt(im.count++, m4); im.instanceMatrix.needsUpdate = true; } };
}
