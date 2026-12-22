// BANNERFALL look: sky, ground, trees, fort, camps, cloth banners, particles, weather and sound.
import * as THREE from 'three';
import { GLTFLoader, HDRLoader, MeshoptDecoder } from './addons.js';

export const rand = (a, b) => a + Math.random() * (b - a);
// x-ray fade: anything standing between the camera and your banner dithers away so the low camera never loses the army
export const fadeU = { uCam: { value: new THREE.Vector3() }, uFoc: { value: new THREE.Vector3() }, uR: { value: 6 } };
export function fadeable(m) {
  if (m.userData.fade) return m; m.userData.fade = true;
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => {
    if (prev) prev(sh, r); Object.assign(sh.uniforms, fadeU);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vFadeW;').replace('#include <project_vertex>', `#include <project_vertex>
      { vec4 fw = vec4(transformed, 1.0);
        #ifdef USE_INSTANCING
          fw = instanceMatrix * fw;
        #endif
        vFadeW = (modelMatrix * fw).xyz; }`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vFadeW; uniform vec3 uCam, uFoc; uniform float uR;').replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
      { vec3 ab = uFoc - uCam; float tt = clamp(dot(vFadeW - uCam, ab) / dot(ab, ab), 0.0, 1.0); float dd = length(vFadeW - (uCam + ab * tt));
        if (tt < 0.94 && dd < uR) { float k = 1.0 - dd / uR; float th = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))); if (th < 0.2 + k * 0.75) discard; } }`);
  };
  m.customProgramCacheKey = () => 'fade' + m.uuid; m.needsUpdate = true; return m;
}
const A = 'assets/';

// ---------- terrain height: gentle rolling field, the fort hill in the middle, wooded rises at the rim ----------
export function hgt(x, z) {
  const r = Math.sqrt(x * x + z * z);
  let h = 1.5 * Math.sin(x * 0.043 + 0.7) * Math.cos(z * 0.037 - 0.4) + 0.8 * Math.sin(x * 0.087 + z * 0.069 + 1.1) + 0.25 * Math.sin(x * 0.21 - z * 0.17);
  h += r < 28 ? 4.6 * (0.5 + 0.5 * Math.cos(Math.PI * r / 28)) : 0;
  if (r > 76) h += Math.min(16, (r - 76) * 0.32) * (0.75 + 0.35 * Math.sin(Math.atan2(z, x) * 5 + 1));
  return h;
}

// ---------- renderer, sky, light ----------
export async function makeWorld(canvasParent) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.92;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  canvasParent.prepend(renderer.domElement);
  const scene = new THREE.Scene();
  const hdr = await new HDRLoader().loadAsync(A + 'env_late_afternoon.hdr');
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  const im = hdr.image, hz = [0, 0, 0]; let hn = 0; // mean sky just above the horizon = the colour distance fades into
  for (let y = Math.floor(im.height * (0.5 - 6 / 180)); y < Math.floor(im.height / 2); y++) for (let x = 0; x < im.width; x += 2) {
    const i = (y * im.width + x) * 4; for (let c = 0; c < 3; c++) hz[c] += THREE.DataUtils.fromHalfFloat(im.data[i + c]); hn++;
  }
  const horizon = new THREE.Color(hz[0] / hn, hz[1] / hn, hz[2] / hn);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromEquirectangular(hdr).texture; scene.background = hdr; scene.backgroundIntensity = 0.85;
  scene.environmentIntensity = 0.9;
  scene.fog = new THREE.Fog(horizon.clone().multiplyScalar(0.9), 120, 330);
  // sun from the sky's own data (late afternoon, 19 degrees up: long shadows), mapped like the game's look.ts
  const az = THREE.MathUtils.degToRad(36.12), el = THREE.MathUtils.degToRad(19.12);
  const sunDir = new THREE.Vector3(-Math.cos(az) * Math.cos(el), Math.sin(el), -Math.sin(az) * Math.cos(el));
  const sun = new THREE.DirectionalLight(new THREE.Color(1, 0.8059, 0.5714), 6.4);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.05;
  scene.add(sun, sun.target, new THREE.HemisphereLight(0xbcd0e8, 0x5a4a30, 0.35));
  const aimSun = (cx, cz, R) => {
    sun.position.set(cx + sunDir.x * 200, sunDir.y * 200, cz + sunDir.z * 200); sun.target.position.set(cx, 0, cz); sun.target.updateMatrixWorld();
    const c = sun.shadow.camera; c.left = c.bottom = -R; c.right = c.top = R; c.near = 20; c.far = 420; c.updateProjectionMatrix();
  };
  return { renderer, scene, sun, aimSun, horizon };
}

// ---------- textures ----------
const tl = new THREE.TextureLoader();
function tex(name, srgb = true, rep = 1) {
  const t = tl.load(A + name); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; t.repeat.set(rep, rep);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t;
}

// ---------- ground: real grass and trampled earth, blended by a mask, two scales to hide tiling ----------
export function makeGround(scene, camps) {
  const S = 420, N = 210, g = new THREE.PlaneGeometry(S, S, N, N).rotateX(-Math.PI / 2);
  const p = g.attributes.position.array, n = p.length / 3, mud = new Float32Array(n), col = new Float32Array(n * 3), uv = g.attributes.uv.array;
  const segD = (x, z, ax, az, bx, bz) => { const dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz))); return Math.hypot(x - ax - dx * t, z - az - dz * t); };
  for (let i = 0; i < n; i++) {
    const x = p[i * 3], z = p[i * 3 + 2]; p[i * 3 + 1] = hgt(x, z); uv[i * 2] = x / 5; uv[i * 2 + 1] = z / 5;
    const r = Math.hypot(x, z), wob = Math.sin(x * 0.31 + z * 0.17) * 0.8 + Math.sin(x * 0.11 - z * 0.23) * 1.2;
    let m = 0;
    for (const c of camps) { m = Math.max(m, 1 - Math.max(0, Math.hypot(x - c[0], z - c[1]) - 4 + wob) / 6); m = Math.max(m, 1 - Math.max(0, segD(x, z, c[0], c[1], c[0] * 0.15, c[1] * 0.15) - 1.4 + wob * 0.5) / 2.2); }
    m = Math.max(m, 1 - Math.abs(r - 15 + wob) / 3.5, r < 11 ? 0.85 : 0);
    m = Math.max(m, Math.max(0, Math.sin(x * 0.05 + 2) * Math.cos(z * 0.06 + 1) - 0.55) * 2.2);
    mud[i] = Math.max(0, Math.min(1, m));
    const v = 0.82 + 0.18 * Math.sin(x * 0.03 + 1.7) * Math.cos(z * 0.027) + 0.08 * Math.sin(x * 0.13 + z * 0.11), warm = Math.max(0, Math.sin(x * 0.021 - z * 0.033));
    col[i * 3] = v * (1 + warm * 0.12); col[i * 3 + 1] = v * (1 - warm * 0.04); col[i * 3 + 2] = v * (0.92 - warm * 0.1);
  }
  g.setAttribute('aMud', new THREE.BufferAttribute(mud, 1)); g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ map: tex('leafy_grass_d.webp'), normalMap: tex('leafy_grass_n.webp', false), normalScale: new THREE.Vector2(0.8, 0.8), roughness: 1, vertexColors: true });
  const U = { uMud: { value: tex('brown_mud_02_d.webp') }, uEarth: { value: tex('forest_ground_04_d.webp') }, uFogR: { value: 999 } };
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aMud; varying float vMud; varying vec3 vWP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMud = aMud; vWP = (modelMatrix * vec4(position, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uMud, uEarth; uniform float uFogR; varying float vMud; varying vec3 vWP;')
      .replace('#include <map_fragment>', `
        vec2 q = vMapUv; vec2 q2 = mat2(0.8, -0.6, 0.6, 0.8) * q * 0.29 + vec2(0.37, 0.11);
        vec3 gr = mix(texture2D(map, q).rgb, texture2D(map, q2).rgb, 0.45) * vec3(1.02, 1.0, 0.86);
        vec3 ea = mix(texture2D(uEarth, q * 0.8).rgb, texture2D(uMud, q2 * 1.7).rgb, 0.5);
        float edge = smoothstep(0.25, 0.75, vMud + (texture2D(uEarth, q * 0.37).r - 0.4) * 0.6);
        vec3 c = mix(gr, ea, edge);
        float fr = length(vWP.xz); float out_ = smoothstep(uFogR - 2.0, uFogR + 6.0, fr);
        c = mix(c, vec3(dot(c, vec3(0.3, 0.5, 0.2))) * vec3(0.55, 0.52, 0.62), out_ * 0.75);
        diffuseColor.rgb *= c;`);
  };
  const mesh = new THREE.Mesh(g, mat); mesh.receiveShadow = true; scene.add(mesh);
  return U;
}

// ---------- glTF scatter (trees, rocks, shrubs, tents) as instanced meshes ----------
const gl = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
async function parts(file, lodTag) { // [{geo, mat, local}] per variant, node offsets removed
  const g = await gl.loadAsync(A + file); g.scene.updateMatrixWorld(true);
  const vars = [];
  g.scene.traverse((o) => {
    if (!o.name.includes(lodTag)) return;
    if (vars.some((v) => v.root === o) || (o.parent && o.parent.name.includes(lodTag))) return;
    const inv = new THREE.Matrix4().makeTranslation(-o.matrixWorld.elements[12], -o.matrixWorld.elements[13], -o.matrixWorld.elements[14]);
    const list = []; o.traverse((m) => { if (m.isMesh) list.push({ geo: m.geometry, mat: m.material, local: inv.clone().multiply(m.matrixWorld) }); });
    if (list.length) { const box = new THREE.Box3(); for (const l of list) { l.geo.computeBoundingBox(); box.union(l.geo.boundingBox.clone().applyMatrix4(l.local)); } vars.push({ root: o, list, h: box.max.y - box.min.y }); }
  });
  return vars;
}
function instance(scene, vars, placements, height, shadow = true) { // placements: [x, z, s, yaw]
  const per = vars.map(() => []), m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), v = new THREE.Vector3(), sc = new THREE.Vector3();
  placements.forEach((pl, i) => per[i % vars.length].push(pl));
  vars.forEach((V, k) => {
    for (const part of V.list) {
      const im = new THREE.InstancedMesh(part.geo, fadeable(part.mat), per[k].length);
      per[k].forEach(([x, z, s, yaw], j) => { const f = (height / V.h) * s; m.compose(v.set(x, hgt(x, z) - 0.15, z), q.setFromAxisAngle(up, yaw), sc.set(f, f, f)).multiply(part.local); im.setMatrixAt(j, m); });
      im.castShadow = shadow; im.receiveShadow = true; scene.add(im);
    }
  });
}
export async function makeScenery(scene, camps, okSpot) {
  const pick = (n, rmin, rmax, ok) => { const out = []; let guard = 0; while (out.length < n && guard++ < n * 60) { const a = rand(0, 6.283), r = rand(rmin, rmax), x = Math.cos(a) * r, z = Math.sin(a) * r; if (ok(x, z) && out.every((o) => Math.hypot(o[0] - x, o[1] - z) > 4.5)) out.push([x, z, rand(0.8, 1.25), rand(0, 6.28)]); } return out; };
  const [oak, birch, rock, shrub, tent] = await Promise.all([parts('oak_tree.glb', 'LOD1'), parts('birch_tree.glb', 'LOD1'), parts('rock_moss_set_01.glb', 'LOD1'), parts('shrub_01.glb', 'LOD1'), parts('hide_tent.glb', 'LOD1')]);
  const rim = pick(80, 79, 125, () => true), inner = pick(20, 30, 70, okSpot);
  instance(scene, oak, rim.filter((_, i) => i % 3 !== 0).concat(inner.filter((_, i) => i % 2 === 0)), 13);
  instance(scene, birch, rim.filter((_, i) => i % 3 === 0).concat(inner.filter((_, i) => i % 2 === 1)), 12);
  instance(scene, rock, pick(26, 26, 76, okSpot).map((r) => [r[0], r[1], rand(0.6, 2.4), r[3]]), 1.2);
  instance(scene, shrub, pick(55, 24, 90, okSpot), 1.5);
  const tents = []; for (const [x, z] of camps) { tents.push([x - 2.2, z - 2.6, 1, 0.5], [x + 2.6, z + 1.2, 0.85, 2.4]); }
  instance(scene, tent, tents, 2.6);
}

// ---------- hill fort: stone curtain wall, towers, keep, gold crown over it ----------
function boxUV(g, s) { // world-ish box projection so stone texture is one scale everywhere
  g = g.index ? g.toNonIndexed() : g; g.computeVertexNormals();
  const p = g.attributes.position.array, n = g.attributes.normal.array, uv = new Float32Array((p.length / 3) * 2);
  for (let i = 0; i < p.length / 3; i++) { const ax = Math.abs(n[i * 3]), ay = Math.abs(n[i * 3 + 1]), az = Math.abs(n[i * 3 + 2]); const [u, v] = ay > ax && ay > az ? [p[i * 3], p[i * 3 + 2]] : ax > az ? [p[i * 3 + 2], p[i * 3 + 1]] : [p[i * 3], p[i * 3 + 1]]; uv[i * 2] = u / s; uv[i * 2 + 1] = v / s; }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return g;
}
function mergeAll(list) { // [geometry already placed]
  let len = 0; for (const g of list) len += g.attributes.position.array.length;
  const P = new Float32Array(len), N = new Float32Array(len), U = new Float32Array((len / 3) * 2); let o = 0;
  for (const g of list) { P.set(g.attributes.position.array, o); N.set(g.attributes.normal.array, o); U.set(g.attributes.uv.array, (o / 3) * 2); o += g.attributes.position.array.length; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); return g;
}
export function makeFort(scene) {
  const stone = [], roof = [], place = (g, x, y, z, ry = 0) => { g.rotateY(ry); g.translate(x, y, z); return g; };
  const base = hgt(0, 0);
  for (let i = 0; i < 18; i++) {
    if (i === 4 || i === 13) continue; // gates north and south
    const a = (i + 0.5) / 18 * Math.PI * 2, R = 11, x = Math.cos(a) * R, z = Math.sin(a) * R, y = hgt(x, z);
    stone.push(place(new THREE.BoxGeometry(1.3, 3.2, 3.9), x, y + 1.2, z, -a));
    for (let k = -1; k <= 1; k += 2) stone.push(place(new THREE.BoxGeometry(1.35, 0.7, 0.8).translate(0, 0, k * 1.2), x, y + 3.15, z, -a));
  }
  for (let i = 0; i < 4; i++) {
    const a = i / 4 * Math.PI * 2 + Math.PI / 4, x = Math.cos(a) * 11, z = Math.sin(a) * 11, y = hgt(x, z);
    stone.push(place(new THREE.CylinderGeometry(1.8, 2.1, 5.6, 12), x, y + 2.5, z));
    roof.push(place(new THREE.ConeGeometry(2.3, 3, 12), x, y + 6.8, z));
  }
  stone.push(place(new THREE.BoxGeometry(5.5, 9, 5.5), 0, base + 4, 0));
  for (let i = 0; i < 4; i++) for (let k = -2; k <= 2; k += 2) { const a = i * Math.PI / 2; stone.push(place(new THREE.BoxGeometry(0.9, 0.9, 0.7).translate(k, 0, 2.6), 0, base + 8.9, 0, a)); }
  const sm = new THREE.MeshStandardMaterial({ map: tex('lichen_rock_d.webp'), normalMap: tex('lichen_rock_n.webp', false), roughness: 0.95, color: 0xd8cdb8 });
  const walls = new THREE.Mesh(mergeAll(stone.map((g) => boxUV(g, 3))), fadeable(sm)); walls.castShadow = walls.receiveShadow = true;
  const roofs = new THREE.Mesh(mergeAll(roof.map((g) => boxUV(g, 2))), fadeable(new THREE.MeshStandardMaterial({ color: 0x6a2f22, roughness: 0.8 }))); roofs.castShadow = true;
  scene.add(walls, roofs);
  // gold crown sprite + soft glow above the keep: the place to win
  const cv = document.createElement('canvas'); cv.width = 128; cv.height = 96; const x = cv.getContext('2d');
  const gr = x.createLinearGradient(0, 20, 0, 90); gr.addColorStop(0, '#fff2a8'); gr.addColorStop(0.5, '#f2b523'); gr.addColorStop(1, '#a8650c');
  x.fillStyle = gr; x.strokeStyle = '#5a3604'; x.lineWidth = 4; x.beginPath();
  x.moveTo(14, 82); x.lineTo(8, 26); x.lineTo(38, 52); x.lineTo(64, 12); x.lineTo(90, 52); x.lineTo(120, 26); x.lineTo(114, 82); x.closePath(); x.fill(); x.stroke();
  x.fillStyle = '#c0242c'; for (const [cx, cy] of [[64, 66], [36, 70], [92, 70]]) { x.beginPath(); x.arc(cx, cy, 6, 0, 7); x.fill(); }
  x.fillStyle = '#fff6c8'; for (const [cx, cy] of [[8, 26], [64, 12], [120, 26]]) { x.beginPath(); x.arc(cx, cy, 6, 0, 7); x.fill(); }
  const crownTex = new THREE.CanvasTexture(cv); crownTex.colorSpace = THREE.SRGBColorSpace;
  const crown = new THREE.Sprite(new THREE.SpriteMaterial({ map: crownTex, depthWrite: false, fog: false }));
  crown.scale.set(4.2, 3.15, 1); crown.position.set(0, base + 13, 0);
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex(), color: 0xffc040, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0.6, fog: false }));
  glow.scale.set(11, 11, 1); glow.position.copy(crown.position);
  scene.add(glow, crown);
  return { crown, glow, y: base + 13 };
}

// ---------- soft sprite textures ----------
let _soft = null, _smoke = null;
export function softTex() {
  if (_soft) return _soft; const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.4, 'rgba(255,255,255,0.35)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  return (_soft = new THREE.CanvasTexture(c));
}
function smokeTex() { // lumpy puff: several soft blobs
  if (_smoke) return _smoke; const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d');
  for (let i = 0; i < 22; i++) { const a = Math.random() * 6.28, r = Math.random() * 30, cx = 64 + Math.cos(a) * r, cy = 64 + Math.sin(a) * r, s = 18 + Math.random() * 26, g = x.createRadialGradient(cx, cy, 0, cx, cy, s);
    g.addColorStop(0, 'rgba(255,255,255,0.32)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); }
  return (_smoke = new THREE.CanvasTexture(c));
}

// ---------- billboard particles: dust, smoke, clash shock, weather (one draw each pool) ----------
export class Particles {
  constructor(scene, max, { additive = false, fog = true } = {}) {
    this.max = max; this.n = 0;
    const f = (k) => new Float32Array(max * k);
    this.p = f(3); this.v = f(3); this.life = f(1); this.age = f(1); this.size = f(1); this.grow = f(1); this.c = f(4); this.rot = f(1); this.vr = f(1); this.drag = f(1);
    const g = new THREE.InstancedBufferGeometry(); const q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv);
    this.iA = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); this.iB = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); this.iC = new THREE.InstancedBufferAttribute(new Float32Array(max), 1);
    for (const a of [this.iA, this.iB, this.iC]) a.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('iA', this.iA); g.setAttribute('iB', this.iB); g.setAttribute('iC', this.iC); g.instanceCount = 0; this.g = g;
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending, fog,
      uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { map: { value: smokeTex() } }]),
      vertexShader: `attribute vec4 iA, iB; attribute float iC; varying vec2 vUv; varying vec4 vC;
        #include <fog_pars_vertex>
        void main(){ vec4 mvPosition = modelViewMatrix * vec4(iA.xyz, 1.0); float c = cos(iC), s = sin(iC); mvPosition.xy += mat2(c, -s, s, c) * position.xy * iA.w;
          gl_Position = projectionMatrix * mvPosition; vUv = uv; vC = iB;
          #include <fog_vertex>
        }`,
      fragmentShader: `uniform sampler2D map; varying vec2 vUv; varying vec4 vC;
        #include <fog_pars_fragment>
        void main(){ vec4 t = texture2D(map, vUv); gl_FragColor = vec4(vC.rgb, t.a * vC.a * 2.4);
          #include <fog_fragment>
        }`,
    });
    this.mesh = new THREE.Mesh(g, mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 5; scene.add(this.mesh);
  }
  emit(x, y, z, vx, vy, vz, size, grow, life, r, g, b, a, drag = 1.2) {
    if (this.n >= this.max) return; const i = this.n++;
    this.p[i * 3] = x; this.p[i * 3 + 1] = y; this.p[i * 3 + 2] = z; this.v[i * 3] = vx; this.v[i * 3 + 1] = vy; this.v[i * 3 + 2] = vz;
    this.size[i] = size; this.grow[i] = grow; this.life[i] = life; this.age[i] = 0; this.c[i * 4] = r; this.c[i * 4 + 1] = g; this.c[i * 4 + 2] = b; this.c[i * 4 + 3] = a;
    this.rot[i] = Math.random() * 6.28; this.vr[i] = (Math.random() - 0.5) * 0.8; this.drag[i] = drag;
  }
  update(dt) {
    const { p, v } = this; let k = 0;
    for (let i = 0; i < this.n; i++) {
      this.age[i] += dt; if (this.age[i] >= this.life[i]) { this.copy(--this.n, i); i--; continue; }
      const d = Math.max(0, 1 - this.drag[i] * dt); v[i * 3] *= d; v[i * 3 + 1] *= d; v[i * 3 + 2] *= d;
      p[i * 3] += v[i * 3] * dt; p[i * 3 + 1] += v[i * 3 + 1] * dt; p[i * 3 + 2] += v[i * 3 + 2] * dt; this.size[i] += this.grow[i] * dt; this.rot[i] += this.vr[i] * dt;
      const t = this.age[i] / this.life[i], fade = Math.min(1, t * 6) * (1 - t) * (1 - t);
      const A = this.iA.array, B = this.iB.array; A[k * 4] = p[i * 3]; A[k * 4 + 1] = p[i * 3 + 1]; A[k * 4 + 2] = p[i * 3 + 2]; A[k * 4 + 3] = this.size[i];
      B[k * 4] = this.c[i * 4]; B[k * 4 + 1] = this.c[i * 4 + 1]; B[k * 4 + 2] = this.c[i * 4 + 2]; B[k * 4 + 3] = this.c[i * 4 + 3] * fade; this.iC.array[k] = this.rot[i]; k++;
    }
    this.g.instanceCount = k; this.iA.needsUpdate = this.iB.needsUpdate = this.iC.needsUpdate = true;
    this.iA.clearUpdateRanges(); this.iA.addUpdateRange(0, k * 4); this.iB.clearUpdateRanges(); this.iB.addUpdateRange(0, k * 4); this.iC.clearUpdateRanges(); this.iC.addUpdateRange(0, k);
  }
  copy(a, b) {
    if (a === b) return;
    for (let j = 0; j < 3; j++) { this.p[b * 3 + j] = this.p[a * 3 + j]; this.v[b * 3 + j] = this.v[a * 3 + j]; }
    for (let j = 0; j < 4; j++) this.c[b * 4 + j] = this.c[a * 4 + j];
    this.life[b] = this.life[a]; this.age[b] = this.age[a]; this.size[b] = this.size[a]; this.grow[b] = this.grow[a]; this.rot[b] = this.rot[a]; this.vr[b] = this.vr[a]; this.drag[b] = this.drag[a];
  }
  clear() { this.n = 0; this.g.instanceCount = 0; }
}

// ---------- the closing storm: layered drifting cloud banks on the fog line ----------
export class Storm {
  constructor(scene) {
    this.parts = new Particles(scene, 260, { fog: false }); this.k = 220; this.a = new Float32Array(this.k); this.r = new Float32Array(this.k); this.h = new Float32Array(this.k); this.s = new Float32Array(this.k); this.w = new Float32Array(this.k);
    for (let i = 0; i < this.k; i++) { this.a[i] = Math.random() * 6.283; this.r[i] = Math.random(); this.h[i] = Math.random(); this.s[i] = 12 + Math.random() * 18; this.w[i] = (0.02 + Math.random() * 0.05) * (Math.random() < 0.5 ? -1 : 1); }
    this.t = 0;
  }
  update(dt, R) {
    const P = this.parts; this.t += dt;
    if (R > 200) { P.g.instanceCount = 0; return; }
    const A = P.iA.array, B = P.iB.array, C = P.iC.array, fade = Math.min(1, (112 - R) / 14);
    for (let i = 0; i < this.k; i++) {
      this.a[i] += this.w[i] * dt; const rr = R + 3 + this.r[i] * this.r[i] * 48, x = Math.cos(this.a[i]) * rr, z = Math.sin(this.a[i]) * rr;
      const dk = 0.3 + this.h[i] * 0.28;
      A[i * 4] = x; A[i * 4 + 1] = hgt(x, z) + 1.5 + this.h[i] * 10 + Math.sin(this.t * 0.4 + i) * 0.7; A[i * 4 + 2] = z; A[i * 4 + 3] = this.s[i] * (0.7 + this.r[i] * 0.7);
      B[i * 4] = dk * 0.92; B[i * 4 + 1] = dk * 0.86; B[i * 4 + 2] = dk * 1.08; B[i * 4 + 3] = (0.16 + 0.2 * (1 - this.r[i])) * fade; C[i] = this.a[i] * 2 + this.t * this.w[i] * 4;
    }
    P.g.instanceCount = this.k;
    P.iA.clearUpdateRanges(); P.iB.clearUpdateRanges(); P.iC.clearUpdateRanges(); P.iA.needsUpdate = P.iB.needsUpdate = P.iC.needsUpdate = true;
  }
}

// ---------- cloth: verlet sheet pinned to a pole, simulated in world space ----------
export class Cloth {
  constructor(scene, w, h, cols, rows, texture) {
    this.c = cols; this.r = rows; this.w = w; this.h = h; this.s = 1; const n = cols * rows;
    this.p = new Float32Array(n * 3); this.o = new Float32Array(n * 3);
    this.geo = new THREE.PlaneGeometry(1, 1, cols - 1, rows - 1);
    this.mesh = new THREE.Mesh(this.geo, new THREE.MeshStandardMaterial({ map: texture, side: THREE.DoubleSide, roughness: 0.85 }));
    this.mesh.frustumCulled = false; this.mesh.castShadow = true; scene.add(this.mesh); this.t = Math.random() * 10;
  }
  place(bx, by, bz, ux, uy, uz) { for (let j = 0; j < this.r; j++) for (let i = 0; i < this.c; i++) { const k = (j * this.c + i) * 3, d = j / (this.r - 1) * this.h * this.s; this.p[k] = this.o[k] = bx + (i / (this.c - 1)) * this.w * this.s; this.p[k + 1] = this.o[k + 1] = by - d; this.p[k + 2] = this.o[k + 2] = bz; } }
  // pole top at (bx,by,bz), pole axis u (unit, pointing up the pole)
  step(dt, bx, by, bz, ux, uy, uz, wind) {
    const { p, o, c, r } = this, dx = (this.w * this.s) / (c - 1), dy = (this.h * this.s) / (r - 1); this.t += dt;
    const gust = 0.6 + 0.4 * Math.sin(this.t * 1.3) * Math.sin(this.t * 0.47 + 1), dt2 = dt * dt;
    for (let k = 0; k < c * r; k++) {
      const i = k % c, x = p[k * 3], y = p[k * 3 + 1], z = p[k * 3 + 2], fl = Math.sin(this.t * 7 + i * 0.9 + (k / c) * 0.6) * 1.6;
      const ax = wind[0] * gust * 3.2 + fl * 0.3, ay = -4.2, az = wind[2] * gust * 3.2 + fl;
      p[k * 3] += (x - o[k * 3]) * 0.97 + ax * dt2; p[k * 3 + 1] += (y - o[k * 3 + 1]) * 0.97 + ay * dt2; p[k * 3 + 2] += (z - o[k * 3 + 2]) * 0.97 + az * dt2;
      o[k * 3] = x; o[k * 3 + 1] = y; o[k * 3 + 2] = z;
    }
    for (let it = 0; it < 4; it++) {
      for (let j = 0; j < r; j++) { const k = j * c * 3, d = j * dy; p[k] = bx - ux * d; p[k + 1] = by - uy * d; p[k + 2] = bz - uz * d; }
      for (let j = 0; j < r; j++) for (let i = 0; i < c; i++) { const k = j * c + i; if (i < c - 1) this.link(k, k + 1, dx, i === 0); if (j < r - 1) this.link(k, k + c, dy, i === 0); if (i < c - 1 && j < r - 1) this.link(k, k + c + 1, Math.hypot(dx, dy), i === 0); }
    }
    const a = this.geo.attributes.position.array; a.set(p); this.geo.attributes.position.needsUpdate = true; this.geo.computeVertexNormals();
  }
  link(a, b, rest, pinA) {
    const p = this.p, x = p[b * 3] - p[a * 3], y = p[b * 3 + 1] - p[a * 3 + 1], z = p[b * 3 + 2] - p[a * 3 + 2], l = Math.sqrt(x * x + y * y + z * z) || 1e-6, d = (l - rest) / l;
    const wa = pinA ? 0 : 0.5, wb = pinA ? 1 : 0.5;
    p[a * 3] += x * d * wa; p[a * 3 + 1] += y * d * wa; p[a * 3 + 2] += z * d * wa; p[b * 3] -= x * d * wb; p[b * 3 + 1] -= y * d * wb; p[b * 3 + 2] -= z * d * wb;
  }
}
const EMBLEMS = ['star', 'chevron', 'cross', 'saltire', 'sun', 'tower', 'wave', 'fess'];
export function bannerTexture(hex, k) {
  const cv = document.createElement('canvas'); cv.width = 256; cv.height = 170; const x = cv.getContext('2d'), c = new THREE.Color(hex), css = '#' + c.getHexString(), dark = '#' + c.clone().multiplyScalar(0.55).getHexString();
  const g = x.createLinearGradient(0, 0, 256, 170); g.addColorStop(0, css); g.addColorStop(1, dark); x.fillStyle = g; x.fillRect(0, 0, 256, 170);
  for (let i = 0; i < 1400; i++) { x.fillStyle = `rgba(${Math.random() < 0.5 ? '0,0,0' : '255,255,255'},0.05)`; x.fillRect(Math.random() * 256, Math.random() * 170, 2, 1); } // weave
  x.strokeStyle = '#e8c35a'; x.lineWidth = 9; x.strokeRect(6, 6, 244, 158);
  x.fillStyle = '#f4ead2'; x.strokeStyle = '#f4ead2'; x.lineWidth = 16; const e = EMBLEMS[k % EMBLEMS.length]; x.beginPath();
  if (e === 'star') { for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 22 : 52; x.lineTo(128 + Math.cos(a) * r, 85 + Math.sin(a) * r); } x.fill(); }
  else if (e === 'chevron') { x.moveTo(40, 120); x.lineTo(128, 45); x.lineTo(216, 120); x.stroke(); }
  else if (e === 'cross') { x.moveTo(128, 20); x.lineTo(128, 150); x.moveTo(30, 85); x.lineTo(226, 85); x.stroke(); }
  else if (e === 'saltire') { x.moveTo(30, 20); x.lineTo(226, 150); x.moveTo(226, 20); x.lineTo(30, 150); x.stroke(); }
  else if (e === 'sun') { x.arc(128, 85, 30, 0, 7); x.fill(); for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; x.moveTo(128 + Math.cos(a) * 40, 85 + Math.sin(a) * 40); x.lineTo(128 + Math.cos(a) * 60, 85 + Math.sin(a) * 60); } x.lineWidth = 6; x.stroke(); }
  else if (e === 'tower') { x.fillRect(100, 50, 56, 90); for (let i = 0; i < 3; i++) x.fillRect(96 + i * 24, 34, 16, 18); x.fill(); }
  else if (e === 'wave') { for (let r = 0; r < 2; r++) { x.moveTo(30, 65 + r * 40); for (let i = 0; i <= 8; i++) x.quadraticCurveTo(30 + i * 24.5 - 12, 50 + r * 40 + (i % 2) * 30, 30 + i * 24.5, 65 + r * 40); } x.lineWidth = 10; x.stroke(); }
  else { x.fillRect(20, 68, 216, 34); }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}

// ---------- sound: synthesised drums, impacts, volleys; the low hit sample from the game ----------
export class Sound {
  constructor() { this.ctx = null; this.n = 0; this.on = false; this.nextBeat = 0; this.beat = 0; this.boom = null; this.lastPop = 0; }
  start() {
    if (this.ctx) { this.ctx.resume(); return; }
    const C = window.AudioContext || window.webkitAudioContext; if (!C) return;
    const ctx = this.ctx = new C(), comp = ctx.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 4; comp.connect(ctx.destination);
    this.out = ctx.createGain(); this.out.gain.value = 0.8; this.out.connect(comp);
    const nb = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate), d = nb.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; this.noise = nb;
    fetch(A + 'boom.mp3').then((r) => r.arrayBuffer()).then((b) => ctx.decodeAudioData(b)).then((b) => { this.boom = b; }).catch(() => {});
    setInterval(() => this.schedule(), 90);
  }
  env(node, t, a, peak, dec) { const g = this.ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + dec); node.connect(g); g.connect(this.out); return g; }
  tone(type, f0, f1, t, peak, dec) { const o = this.ctx.createOscillator(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dec); this.env(o, t, 0.004, peak, dec); o.start(t); o.stop(t + dec + 0.05); }
  hiss(t, f, q, peak, dec, type = 'bandpass') { const s = this.ctx.createBufferSource(); s.buffer = this.noise; const fl = this.ctx.createBiquadFilter(); fl.type = type; fl.frequency.value = f; fl.Q.value = q; s.connect(fl); this.env(fl, t, 0.002, peak, dec); s.start(t, Math.random() * 0.5); s.stop(t + dec + 0.05); }
  impact(k = 1) {
    if (!this.ctx) return; const t = this.ctx.currentTime + 0.01, v = Math.min(1, 0.35 + k * 0.65);
    this.tone('sine', 130, 38, t, 0.9 * v, 0.55); this.hiss(t, 300, 0.8, 0.5 * v, 0.35, 'lowpass');
    if (this.boom) { const s = this.ctx.createBufferSource(); s.buffer = this.boom; s.playbackRate.value = 0.85 + Math.random() * 0.2; const g = this.ctx.createGain(); g.gain.value = 0.9 * v; s.connect(g); g.connect(this.out); s.start(t); }
    for (let i = 0; i < 7; i++) { const tt = t + 0.02 + Math.random() * 0.4, f = 900 + Math.random() * 2600; this.tone('triangle', f, f * 0.97, tt, 0.07 * v, 0.18 + Math.random() * 0.2); this.hiss(tt, 3500 + Math.random() * 3000, 6, 0.12 * v, 0.06); } // steel on steel
  }
  clatter(k) { if (!this.ctx) return; const t = this.ctx.currentTime; for (let i = 0; i < 2; i++) { const tt = t + Math.random() * 0.3, f = 1200 + Math.random() * 2400; this.tone('triangle', f, f * 0.96, tt, 0.035 * k, 0.12); this.hiss(tt, 4200, 5, 0.05 * k, 0.04); } }
  volley(n) { if (!this.ctx) return; const t = this.ctx.currentTime; for (let i = 0; i < Math.min(9, 3 + n / 6); i++) { const tt = t + Math.random() * 0.35; this.hiss(tt, 2400, 0.7, 0.55, 0.07, 'highpass'); this.tone('sine', 160, 50, tt, 0.35, 0.16); } }
  pop() { if (!this.ctx) return; const t = this.ctx.currentTime; if (t - this.lastPop < 0.08) return; this.lastPop = t; this.tone('sine', 660 + Math.random() * 200, 990, t, 0.06, 0.09); }
  horn() { if (!this.ctx) return; const t = this.ctx.currentTime; for (const f of [146.8, 220, 293.6]) { const o = this.ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f; const fl = this.ctx.createBiquadFilter(); fl.type = 'lowpass'; fl.frequency.value = 900; o.connect(fl); const g = this.ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.12, t + 0.25); g.gain.setValueAtTime(0.12, t + 1.4); g.gain.exponentialRampToValueAtTime(0.0001, t + 2.2); fl.connect(g); g.connect(this.out); o.start(t); o.stop(t + 2.3); } }
  schedule() { // marching drums: tempo and weight rise with your army
    if (!this.ctx || !this.on) return; const ctx = this.ctx, n = this.n;
    if (this.nextBeat < ctx.currentTime) this.nextBeat = ctx.currentTime + 0.05;
    const bpm = 92 + Math.min(44, n / 6), spb = 60 / bpm / 2, vol = 0.12 + Math.min(0.45, n / 350);
    while (this.nextBeat < ctx.currentTime + 0.25) {
      const t = this.nextBeat, b = this.beat++ % 8;
      if (b % 2 === 0) { this.tone('sine', 95, 48, t, vol * (b === 0 ? 1.2 : 0.8), 0.3); this.hiss(t, 180, 1, vol * 0.35, 0.12, 'lowpass'); }
      if (n > 25 && (b === 2 || b === 6)) this.hiss(t, 1800, 1.2, vol * 0.4, 0.12);
      if (n > 90 && b % 2 === 1) this.hiss(t, 2600, 2, vol * 0.18, 0.05);
      if (n > 200 && b === 7) { this.hiss(t + spb * 0.33, 2000, 1.5, vol * 0.25, 0.05); this.hiss(t + spb * 0.66, 2000, 1.5, vol * 0.3, 0.05); }
      this.nextBeat += spb;
    }
  }
}
