import * as THREE from 'three';
import { AIR, NOISE, Cine, GRADE, airGLSL, airOn, hookAir, installAir, paintSky, seeded } from './cine';
import { beam, box, bridgeRig, bridgeSteel, cratesGeo, cyl, fortressGeo, join, part, sandbagGeo, solid, towerGeo, treeGeo } from './geo';

// The Deadstill gorge: a glass bridge over the drop, the valley floor behind it narrowing to a fortress, a low sun in the dust.
export const L_BR = 90, W_BR = 9, PANES = 12;
export const railX = (z: number) => { const t = Math.min(1, Math.max(0, (-6 - z) / 414)); return 6 * t * t * (3 - 2 * t) + 9 * Math.sin(t * Math.PI) * Math.sin(t * 5.2); };
const R0 = seeded(11), craters = Array.from({ length: 46 }, () => ({ x: (R0() - 0.5) * 120, z: -34 - R0() * 330, r: 2.2 + R0() * 4.6 })).filter((c) => Math.abs(c.x - railX(c.z)) > c.r + 4);
const hash = (x: number, y: number) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
const vn = (x: number, y: number) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g); return (hash(i, j) * (1 - u) + hash(i + 1, j) * u) * (1 - v) + (hash(i, j + 1) * (1 - u) + hash(i + 1, j + 1) * u) * v; };
const fb = (x: number, y: number, n = 4) => { let a = 0.5, s = 0; for (let i = 0; i < n; i++) { s += a * vn(x, y); x = x * 2.03 + 17; y = y * 2.03 + 5; a *= 0.5; } return s; };
const ss = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** ground height; the same function the sim can call */
export function groundY(x: number, z: number) {
  const n = fb(x * 0.045 + 3, z * 0.045), rail = Math.abs(x - railX(z)); let h = -0.6 + (n - 0.45) * 3.2 * ss(4, 16, rail) * ss(-16, -40, z); h += (0.15 - h) * (1 - ss(2.2, 6, rail)) * (z < -5 ? 1 : 0);
  for (const c of craters) { const d = Math.hypot(x - c.x, z - c.z) / c.r; if (d < 1.7) h += (d < 1 ? -(1 - d * d) * c.r * 0.32 : 0) + Math.exp(-Math.pow((d - 1.05) / 0.25, 2)) * c.r * 0.12; }
  // cliffs: stepped buttresses either side, taller further back
  const wob = (fb(z * 0.022 + (x > 0 ? 40 : 0), x > 0 ? 9 : 2, 4) - 0.5) * 34, w = 25 + Math.min(420, Math.max(0, -z)) * 0.165 + wob * ss(-20, -90, z) * 0.9, d = Math.abs(x) - w;
  if (d > -8) { const top = 34 + 66 * fb(z * 0.011 + 8, x > 0 ? 3 : 14, 3) + ss(0, -400, z) * 34, k = ss(-8, 30, d), st = k * 5, s2 = (Math.floor(st) + ss(0.55, 0.95, st - Math.floor(st))) / 5; h += top * (k * 0.35 + s2 * 0.65) + (fb(x * 0.08, z * 0.08) - 0.5) * 9 * k + ss(20, 120, d) * 26 * fb(x * 0.02, z * 0.02); }
  // the gorge the bridge spans
  const e1 = -7.5 + (fb(x * 0.09, 1.5) - 0.5) * 4.5, e2 = 23 + (fb(x * 0.07, 7) - 0.5) * 8, g = ss(e1, e1 + 5, z) * (1 - ss(e2 - 7, e2, z)) * (1 - ss(36, 46, Math.abs(x)) * 0.985); h -= g * (62 + 12 * fb(x * 0.05, z * 0.1) + Math.max(0, h));
  return h;
}

function terrainMat(tl: THREE.TextureLoader) {
  const tx = (f: string, srgb = true) => { const t = tl.load('tex/pbr/' + f + '.webp'); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
  const m = new THREE.MeshStandardMaterial({ roughness: 0.95 }); m.userData.air = true; const u = { tG: { value: tx('dry_riverbed_rock_d') }, tM: { value: tx('burned_ground_01_d') }, tR: { value: tx('rock_face_03_d') }, tRn: { value: tx('rock_face_03_n', false) }, tGn: { value: tx('dry_riverbed_rock_n', false) }, uScar: { value: 0 } };
  m.onBeforeCompile = (s) => { Object.assign(s.uniforms, AIR, u); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp, vWn;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWp = position; vWn = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vWp, vWn; uniform sampler2D tG, tM, tR, tRn, tGn; ${NOISE} vec3 gW, gS;`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        { vec3 N = normalize(vWn); gS = abs(N); float k = n3(vWp * vec3(0.05, 0.1, 0.05)), k2 = n3(vWp * 0.21 + 9.0); float steep = smoothstep(0.82, 0.62, N.y + (k2 - 0.5) * 0.2);
          vec2 q = gS.x > gS.z ? vWp.zy : vWp.xy; vec3 rock = texture2D(tR, q / 13.0).rgb * 0.6 + texture2D(tR, q / 47.0 + 0.3).rgb * 0.5; float band = n3(vec3(q.x * 0.03, vWp.y * 0.42, 2.0)); rock = mix(vec3(dot(rock, vec3(0.33))), rock, 0.55) * (0.65 + 0.7 * band);
          vec3 g1 = texture2D(tG, vWp.xz / 7.0).rgb, g2 = texture2D(tM, vWp.xz / 9.0).rgb; vec3 gr = mix(g1, g2, smoothstep(0.42, 0.66, k * 0.6 + k2 * 0.4)); gr = mix(vec3(dot(gr, vec3(0.33))), gr, 0.6) * (0.7 + 0.55 * k);
          diffuseColor.rgb = mix(gr, rock, steep) * vec3(0.96, 0.98, 1.04); gW = vec3(steep, q); }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        { vec3 wn = normalize(vWn); vec3 a = texture2D(tGn, vWp.xz / 7.0).xyz * 2.0 - 1.0, b = texture2D(tRn, gW.yz / 13.0).xyz * 2.0 - 1.0; vec3 d1 = vec3(a.x, 0.0, -a.y) * 0.9, d2 = gS.x > gS.z ? vec3(0.0, b.y, b.x) : vec3(b.x, b.y, 0.0); wn = normalize(wn + mix(d1, d2 * 1.1, gW.x)); normal = normalize((viewMatrix * vec4(wn, 0.0)).xyz); }`); };
  m.customProgramCacheKey = () => 'terrain'; return m;
}
function terrain(tl: THREE.TextureLoader) {
  // rows bunch up near the camera; columns bunch up near the middle
  const nz = 250, nx = 210, P = new Float32Array((nz + 1) * (nx + 1) * 3), I: number[] = []; let o = 0; for (let j = 0; j <= nz; j++) { const t = j / nz, z = 40 - 74 * t - 556 * Math.pow(t, 2.4); for (let i = 0; i <= nx; i++) { const s = (i / nx) * 2 - 1, x = Math.sign(s) * (Math.abs(s) * 70 + Math.pow(Math.abs(s), 3) * (110 + 120 * t)); P[o++] = x; P[o++] = groundY(x, z); P[o++] = z; } }
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1; I.push(a, b, c, b, d, c); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); const m = new THREE.Mesh(g, terrainMat(tl)); m.receiveShadow = true; m.castShadow = true; return m;
}

/** glass deck pane: thick tinted glass, bright reflections, cracks that grow with damage */
function paneMat(uSun: THREE.Vector3) {
  return new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...AIR, uDmg: { value: 0 }, uFlash: { value: 0 }, uSeed: { value: 0 }, uS: { value: uSun }, tEnv: { value: null } }, vertexShader: 'varying vec3 vP, vN; varying vec2 vU; void main(){ vU = uv; vec4 p = modelMatrix * vec4(position, 1.0); vP = p.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * p; }',
    fragmentShader: `varying vec3 vP, vN; varying vec2 vU; uniform float uDmg, uFlash, uSeed; uniform vec3 uS; uniform sampler2D tEnv; ${airGLSL} ${NOISE}
      vec2 h2(vec2 p){ return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
      vec3 sky(vec3 d){ return textureLod(tEnv, vec2(atan(d.z, d.x) / 6.2831853 + 0.5, asin(clamp(d.y, -1.0, 1.0)) / 3.14159265 + 0.5), 0.0).rgb; }
      float edge(vec2 x){ vec2 n = floor(x), f = fract(x); float a = 8.0, b = 8.0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 g = vec2(i, j), r = g + h2(n + g + uSeed) - f; float d = dot(r, r); if (d < a) { b = a; a = d; } else if (d < b) b = d; } return sqrt(b) - sqrt(a); }
      void main(){ vec3 V = normalize(vP - cameraPosition), N = normalize(vN); if (dot(N, V) > 0.0) N = -N; float rip = n3(vP * 0.9) - 0.5; N = normalize(N + vec3(rip, 0.0, n3(vP * 0.9 + 5.0) - 0.5) * 0.035); float F = 0.05 + 0.95 * pow(1.0 - max(dot(-V, N), 0.0), 5.0); vec3 R = reflect(V, N); R.y = abs(R.y);
        vec3 c = vec3(0.028, 0.062, 0.066); float al = 0.42; vec2 q = vU * vec2(7.5, 9.0); vec2 fr = abs(fract(vU * vec2(3.0, 3.0)) - 0.5); float seam = smoothstep(0.492, 0.498, max(fr.x, fr.y)); c += seam * 0.09; al += seam * 0.25;
        float d = length((vU - 0.5) * vec2(7.5, 9.0)); float k = smoothstep(uDmg * 8.0, uDmg * 8.0 - 2.0, d) * step(0.01, uDmg); float e = 1.0 - smoothstep(0.0, 0.06, edge(q * 1.1)); float e2 = 1.0 - smoothstep(0.0, 0.05, edge(q * 2.7 + 4.0)); float cr = max(e, e2 * step(0.4, uDmg)) * k; c += cr * vec3(0.75, 0.85, 0.9); al = min(1.0, al + cr * 0.7 + uDmg * 0.16);
        c += sky(R) * F * 1.6 + pow(max(dot(R, uS), 0.0), 220.0) * vec3(9.0, 5.5, 2.6); al = min(1.0, al + F * 0.8); c += uFlash * vec3(3.0, 2.2, 1.4); gl_FragColor = vec4(air(c, vP), al); }` });
}

export class Stage {
  scene = new THREE.Scene(); camera = new THREE.PerspectiveCamera(52, 1, 0.5, 2400); sunDir = new THREE.Vector3(-0.2, 0.155, -0.97).normalize(); lightDir = new THREE.Vector3(-0.5, 0.42, -0.76).normalize();
  panes: THREE.Mesh[] = []; sun = new THREE.DirectionalLight(0xffd6ac, 6.4); tower = new THREE.Group(); gate = new THREE.Group(); home = new THREE.Vector3(0, 31, 50); at = new THREE.Vector3(0, 11, -50); fovBase = 57; fovNow = 57; private mist: THREE.Mesh[] = []; private t = 0;
  constructor(public cine: Cine, public q = 1) {
    installAir(); const s = this.scene, tl = new THREE.TextureLoader(), R = seeded(21); s.fog = new THREE.FogExp2(0xffffff, 0.001);
    AIR.uAirSun.value.copy(this.sunDir); AIR.uAirCool.value.setRGB(0.125, 0.172, 0.225); AIR.uAirWarm.value.setRGB(0.40, 0.275, 0.185); AIR.uAirD.value.set(0.0026, 0.024, 0, 16);
    const sky = paintSky(cine.renderer, { sun: this.sunDir, zenith: new THREE.Color(0.03, 0.055, 0.10), mid: new THREE.Color(0.085, 0.13, 0.185), low: new THREE.Color(0.19, 0.215, 0.25), glow: new THREE.Color(0.50, 0.31, 0.18), disc: new THREE.Color(42, 27, 14), cloudLit: new THREE.Color(0.85, 0.60, 0.42), cloudDark: new THREE.Color(0.05, 0.068, 0.095), cover: 0.72, seed: 4.2, scale: 0.75, ground: new THREE.Color(0.10, 0.09, 0.085) });
    s.background = sky.back; s.environment = sky.env; s.environmentIntensity = 0.85; cine.sun.copy(this.sunDir);
    cine.grade = GRADE({ exposure: 1.15, bloom: 0.6, threshold: 1.25, shafts: 0.55, shadow: new THREE.Color(0.80, 0.98, 1.18), light: new THREE.Color(1.05, 1.0, 0.93), sat: 1.2, contrast: 1.17, vignette: 0.34, grain: 0.03 });
    const L = this.sun; L.position.copy(this.lightDir).multiplyScalar(160).add(new THREE.Vector3(0, 0, -40)); L.target.position.set(0, 0, -40); L.castShadow = true; L.shadow.mapSize.setScalar(q > 0.7 ? 2048 : 1024); const sc = L.shadow.camera; sc.left = -62; sc.right = 62; sc.top = 78; sc.bottom = -78; sc.near = 10; sc.far = 330; L.shadow.bias = -0.0006; L.shadow.normalBias = 0.06; s.add(L, L.target);
    s.add(terrain(tl));
    // railway: ballast, sleepers, polished rails
    { const g: THREE.BufferGeometry[] = [], n = 300; const pt = (z: number, o: number, y: number) => { const d = (railX(z - 0.5) - railX(z + 0.5)), a = Math.atan2(-d, 1); return new THREE.Vector3(railX(z) + Math.cos(a) * o, y, z + Math.sin(a) * o); }; const zs = Array.from({ length: n + 1 }, (_, i) => -5 - 415 * Math.pow(i / n, 1.5)); for (let i = 0; i < n; i++) for (const o of [-1.45, 1.45]) g.push(beam(pt(zs[i], o, 0.5), pt(zs[i + 1], o, 0.5), 0.17, 0xb4b8bb)); const rail = new THREE.Mesh(join(g), solid({ rough: 0.22, metal: 0.9, wear: 0.15 })); s.add(rail);
      const sl = new THREE.InstancedMesh(box(3.9, 0.22, 0.42), new THREE.MeshStandardMaterial({ color: 0x2b221b, roughness: 0.95 }), 260); const m4 = new THREE.Matrix4(); for (let i = 0; i < 260; i++) { const z = -6 - i * 0.95; m4.makeRotationY((railX(z + 0.5) - railX(z - 0.5)) ); m4.setPosition(railX(z), 0.3, z); sl.setMatrixAt(i, m4); } sl.receiveShadow = true; s.add(sl); }
    // rocks, burnt trees, trenches, wire, wreckage
    { const mat = new THREE.MeshStandardMaterial({ color: 0x6d6863, roughness: 0.95, map: tl.load('tex/pbr/rock_face_03_d.webp', (t) => { t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; }) }); const g = new THREE.IcosahedronGeometry(1, 2), p = g.getAttribute('position'); for (let i = 0; i < p.count; i++) { const v = new THREE.Vector3().fromBufferAttribute(p, i), k = 0.72 + 0.55 * vn(v.x * 1.7 + 9, v.y * 1.7 + v.z * 2.3); p.setXYZ(i, v.x * k, v.y * k * 0.8, v.z * k); } g.computeVertexNormals(); const N = 420, im = new THREE.InstancedMesh(g, mat, N), m4 = new THREE.Matrix4(), e = new THREE.Euler(), qn = new THREE.Quaternion(); for (let i = 0; i < N; i++) { const z = -9 - Math.pow(R(), 1.6) * 330, side = R() < 0.5 ? -1 : 1, w = 16 + -z * 0.17, x = R() < 0.62 ? side * (w + R() * 12) : (R() - 0.5) * 2 * w, near = Math.abs(x - railX(z)) < 4.5, sz = near ? 0.12 : 0.18 + Math.pow(R(), 4) * (Math.abs(x) > w ? 4.6 : 1.2); e.set(R() * 6, R() * 6, R() * 6); m4.compose(new THREE.Vector3(x, groundY(x, z) + sz * 0.15, z), qn.setFromEuler(e), new THREE.Vector3(sz, sz * 0.8, sz)); im.setMatrixAt(i, m4); } im.castShadow = im.receiveShadow = true; s.add(im);
      const dark = solid({ rough: 0.95, metal: 0, wear: 0.3 }); for (let k = 0; k < 3; k++) { const T = new THREE.InstancedMesh(treeGeo(k + 2), dark, 14); for (let i = 0; i < 14; i++) { const z = -26 - R() * 250, w = 17 + -z * 0.16, x = (R() < 0.5 ? -1 : 1) * (w + R() * 9 - 2), sz = 0.9 + R() * 1.0; e.set((R() - 0.5) * 0.2, R() * 6, (R() - 0.5) * 0.2); m4.compose(new THREE.Vector3(x, groundY(x, z) - 0.2, z), qn.setFromEuler(e), new THREE.Vector3(sz, sz, sz)); T.setMatrixAt(i, m4); } T.castShadow = true; s.add(T); }
      const bag = new THREE.InstancedMesh(sandbagGeo(), solid({ rough: 0.95, metal: 0, wear: 0.5 }), 26); for (let i = 0; i < 26; i++) { const row = i < 11 ? 0 : 1, x = row ? -72 + (i - 11) * 10 : -20 + i * 4.2 + (i > 5 ? 4 : 0) - 2, z = row ? -198 : -25.5 - Math.sin(i * 1.3) * 1.4; m4.makeRotationY(Math.sin(i * 1.3) * 0.25); const sc2 = row ? 1.5 : 0.62; m4.scale(new THREE.Vector3(sc2, sc2, sc2)); m4.setPosition(x, groundY(x, z) + 0.02, z); bag.setMatrixAt(i, m4); } bag.castShadow = bag.receiveShadow = true; s.add(bag);
      const st: THREE.BufferGeometry[] = []; for (const [r, c] of [[0, 1], [1, 0], [1, 1]]) st.push(part(box(0.16, 2.6, 0.16), 0x39352f, { p: [0, 0.75, 0], r: [r * 0.9, 0, c * 0.9] })); const hog = new THREE.InstancedMesh(join(st), solid({ rough: 0.7, metal: 0.6, wear: 0.9 }), 60); for (let i = 0; i < 60; i++) { const z = -44 - (i % 3) * 46 - R() * 8, x = (R() - 0.5) * 2 * (18 - z * 0.15); m4.makeRotationY(R() * 6); m4.setPosition(x, groundY(x, z) - (Math.abs(x - railX(z)) < 4 ? 9 : 0), z); hog.setMatrixAt(i, m4); } hog.castShadow = true; s.add(hog); }
    // the bridge
    { const st = new THREE.Mesh(bridgeSteel(L_BR, W_BR), solid({ rough: 0.34, metal: 0.75, wear: 0.25 })); st.castShadow = st.receiveShadow = true; const rig = new THREE.Mesh(bridgeRig(L_BR, W_BR, 15.2, 19), solid({ rough: 0.38, metal: 0.7, wear: 0.3 })); rig.castShadow = true; s.add(st, rig); const w = L_BR / PANES, g = new THREE.BoxGeometry(w - 0.3, 0.16, W_BR - 0.5); for (let i = 0; i < PANES; i++) { const m = paneMat(this.sunDir); m.uniforms.uSeed.value = i * 3.1; m.uniforms.tEnv.value = sky.back; const p = new THREE.Mesh(g, m); p.position.set(-L_BR / 2 + (i + 0.5) * w, -0.08, 0); p.renderOrder = 2; this.panes.push(p); s.add(p); } }
    // fortress, tower, the city's shapes behind
    { const f = new THREE.Mesh(fortressGeo(), solid({ rough: 0.9, metal: 0, panel: 2.6, wear: 0.8, emit: new THREE.Color(1.5, 0.85, 0.42) })); f.position.set(0, groundY(0, -400) - 1, -404); this.gate.add(f); s.add(this.gate); const t = new THREE.Mesh(towerGeo(150, 24, 1), solid({ rough: 0.55, metal: 0.3, wear: 0.5, emit: new THREE.Color(0.85, 0.72, 0.55) })); this.tower.add(t); this.tower.position.set(46, 0, -412); s.add(this.tower);
      const far = solid({ rough: 0.8, metal: 0.1, wear: 0.4, emit: new THREE.Color(0.7, 0.62, 0.5) }); for (const [x, z, h, w, k] of [[-70, -520, 190, 30, 2], [-20, -600, 120, 26, 3], [96, -560, 210, 32, 4], [140, -500, 120, 28, 5], [-130, -560, 130, 30, 6]] as const) { const m = new THREE.Mesh(towerGeo(h, w, k), far); m.position.set(x, 0, z); s.add(m); } }
    // low dust: soft lit sheets lying in the valley and rising from the gorge
    { const g = new THREE.PlaneGeometry(1, 1); for (const [x, y, z, w, h, a] of [[0, 3, -86, 130, 13, 0.22], [-10, 5, -150, 190, 20, 0.3], [20, 7, -240, 260, 28, 0.4], [0, 10, -340, 320, 40, 0.5], [0, -24, 8, 120, 34, 0.5], [0, -36, 14, 120, 40, 0.75]] as const) { const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...AIR, uT: { value: 0 }, uA: { value: a }, uZ: { value: z } }, vertexShader: 'varying vec2 vU; varying vec3 vP; void main(){ vU = uv; vec4 p = modelMatrix * vec4(position, 1.0); vP = p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }', fragmentShader: `varying vec2 vU; varying vec3 vP; uniform float uT, uA, uZ; ${airGLSL} ${NOISE} void main(){ vec2 p = vP.xy; float n = fbm(vec3(p.x * 0.028 + uT * 0.035, p.y * 0.07 - uT * 0.012, uZ + uT * 0.03)); float e = smoothstep(0.0, 0.3, vU.x) * smoothstep(1.0, 0.7, vU.x) * smoothstep(0.0, 0.35, vU.y) * smoothstep(1.0, 0.35, vU.y); vec3 V = normalize(vP - cameraPosition); gl_FragColor = vec4(airCol(V) * (0.8 + n * 0.7), uA * e * smoothstep(0.28, 0.72, n)); }` }); const p = new THREE.Mesh(g, m); p.position.set(x, y, z); p.scale.set(w, h, 1); p.renderOrder = 5; this.mist.push(p); s.add(p); } }
    airOn(s); s.updateMatrixWorld(true); this.fit(); addEventListener('resize', () => this.fit()); void cyl; void hookAir; void cratesGeo;
  }
  fit() { const c = this.camera, a = innerWidth / innerHeight; c.aspect = a; c.fov = this.fovNow = a < 0.62 ? this.fovBase : Math.max(30, this.fovBase - (a - 0.62) * 16); c.updateProjectionMatrix(); }
  update(dt: number) { this.t += dt; for (const m of this.mist) (m.material as THREE.ShaderMaterial).uniforms.uT.value = this.t; }
}
