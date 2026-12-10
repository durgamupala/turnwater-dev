import { nearPath, HALF } from './avalanche';
import * as THREE from 'three';
import { Sky } from 'three/examples/jsm/objects/Sky.js';
import { gltf, asset } from './loader';
import { makeGround, makeTrees, groundHeight, CAMP, RIVER, mulberry } from './terrain';
import { loadWorld, World } from './inventions';
import { makePeople } from './people';
import { craftedForm } from './forms';

// Era I in daylight: the river valley where Veyra's first people live. A physical sky lights everything (image-based
// light from the same sky), the sun casts real shadows that follow the player, grass grows from the ground's own
// height and slope rules, and the river runs to the sea. Built once; missions add their own actors on top.
export type Tier = 'high' | 'mid';

// The same height function as terrain.ts, in GLSL, so grass sits exactly on the ground.
const GROUND_GLSL = /* glsl */ `
uniform vec3 uCamp;
float riverX(float z) { return sin(z * 0.018) * 26.0 - 8.0; }
float gHeight(float x, float z) {
  float dx = x - riverX(z);
  float valley = min(1.0, abs(dx) / 70.0);
  float h = -2.2 + 2.6 * min(1.0, abs(dx) / 18.0) + 14.0 * valley * valley;
  h += 3.2 * sin(x * 0.031) * cos(z * 0.027) + 1.4 * sin(x * 0.083 + 1.7) * cos(z * 0.071) + 0.5 * sin(x * 0.21) * cos(z * 0.19 + 2.1);
  float sea = smoothstep(40.0, 110.0, z);
  h = h * (1.0 - sea) + (-4.0 - (z - 110.0) * 0.05) * sea;
  float camp = exp(-((x - uCamp.x) * (x - uCamp.x) + (z - uCamp.z) * (z - uCamp.z)) / 900.0);
  h = h * (1.0 - camp) + 1.6 * camp;
  float along = 1.0 - smoothstep(28.0, 62.0, abs(z + 8.0));
  float rise = smoothstep(44.0, 62.0, x + sin(z * 0.11) * 3.0);
  return h + 17.0 * rise * along + 2.5 * rise * along * sin(x * 0.4 + z * 0.3) * cos(z * 0.23);
}
float gh1(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float gn1(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(gh1(i), gh1(i + vec2(1, 0)), f.x), mix(gh1(i + vec2(0, 1)), gh1(i + vec2(1, 1)), f.x), f.y); }
`;

function makeGrass(tier: Tier, camPos: THREE.Vector3, time: { value: number }, pushers: THREE.Vector4[]) {
  // one clump = five curved blades, two segments each; instanced on a wrapping grid that travels with the camera
  const BL = 7, SEG = 3;
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const r = mulberry(3);
  for (let b = 0; b < BL; b++) {
    const a = r() * Math.PI * 2, ox = (r() - 0.5) * 0.4, oz = (r() - 0.5) * 0.4, h = 0.22 + r() * 0.3, w = 0.022 + r() * 0.014, lean = 0.06 + r() * 0.14;
    const base = pos.length / 3;
    for (let s = 0; s <= SEG; s++) {
      const t = s / SEG, ww = w * (1 - t * 0.92), bend = lean * t * t;
      const cx = ox + Math.cos(a + 1.57) * bend, cz = oz + Math.sin(a + 1.57) * bend;
      pos.push(cx + Math.cos(a) * ww, t * h, cz + Math.sin(a) * ww, cx - Math.cos(a) * ww, t * h, cz - Math.sin(a) * ww);
      uv.push(0, t, 1, t);
      if (s < SEG) { const k = base + s * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
    }
  }
  const COUNT = tier === 'high' ? 34000 : 14000, R = tier === 'high' ? 56 : 46;
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  const off = new Float32Array(COUNT * 4);
  for (let i = 0; i < COUNT; i++) off.set([r() * R, r() * R, r(), r()], i * 4);
  g.setAttribute('aOff', new THREE.InstancedBufferAttribute(off, 4));
  g.instanceCount = COUNT;
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.75, side: THREE.DoubleSide });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = time; sh.uniforms.uCamG = { value: camPos }; sh.uniforms.uR = { value: R }; sh.uniforms.uCamp = { value: CAMP };
    sh.uniforms.uPush = { value: pushers };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>
attribute vec4 aOff; uniform float uTime; uniform vec3 uCamG; uniform float uR; uniform vec4 uPush[4];
varying float vT; varying vec3 vTint;
${GROUND_GLSL}`)
      .replace('#include <beginnormal_vertex>', `vec3 objectNormal = vec3(0.0, 1.0, 0.0);
#ifdef USE_TANGENT
vec3 objectTangent = vec3(1.0, 0.0, 0.0);
#endif`)
      .replace('#include <begin_vertex>', `
vec2 cell = uCamG.xz - uR * 0.5 + mod(aOff.xy - uCamG.xz + uR * 0.5, uR);
float gy = gHeight(cell.x, cell.y);
float dx = abs(cell.x - riverX(cell.y));
float dc = length(cell - uCamp.xz);
float patchy = gn1(cell * 0.09) * 0.7 + gn1(cell * 0.31) * 0.3;
float gsl = length(vec2(gHeight(cell.x + 0.7, cell.y) - gHeight(cell.x - 0.7, cell.y), gHeight(cell.x, cell.y + 0.7) - gHeight(cell.x, cell.y - 0.7))) / 1.4;
// no grass on the rock face: blades fade out as the slope steepens
float dens = smoothstep(0.8, 1.9, gy + patchy * 0.9) * smoothstep(9.0, 15.0, dc + patchy * 4.0) * smoothstep(5.0, 9.0, dx) * smoothstep(0.75, 0.4, gsl + patchy * 0.15);
float edge = length(cell - uCamG.xz) / (uR * 0.5);
// fewer, shorter blades with distance, and no hard edge: the ground's own grass texture carries on beyond
float thin = step(aOff.z, 1.0 - smoothstep(0.35, 0.95, edge) * 0.8);
float s = dens * thin * smoothstep(1.0, 0.6, edge) * (0.55 + patchy * 0.9) * (0.7 + aOff.w * 0.6);
float ca = aOff.z * 6.2831, cs = cos(ca), sn = sin(ca);
vec3 transformed = vec3(position.x * cs - position.z * sn, position.y, position.x * sn + position.z * cs) * vec3(1.0, s, 1.0);
float t = uv.y; vT = t;
float wind = sin(uTime * 1.7 + cell.x * 0.21 + cell.y * 0.13) * 0.6 + sin(uTime * 3.9 + cell.x * 0.7) * 0.25 + gn1(cell * 0.05 + uTime * 0.3) * 0.8;
transformed.x += wind * 0.16 * t * t * s; transformed.z += wind * 0.08 * t * t * s;
for (int i = 0; i < 4; i++) { vec2 d = cell - uPush[i].xy; float l = length(d); float k = uPush[i].w * smoothstep(uPush[i].z, 0.0, l);
  transformed.xz += normalize(d + 1e-4) * k * 0.45 * t; transformed.y *= 1.0 - k * 0.5 * t; }
transformed += vec3(cell.x, gy - 0.03, cell.y);
vTint = mix(vec3(0.10, 0.17, 0.035), vec3(0.24, 0.22, 0.07), gn1(cell * 0.13)) * (0.75 + aOff.w * 0.5);`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vT; varying vec3 vTint;')
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = vTint * mix(0.3, 0.95, vT);')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vTint * vec3(0.08, 0.1, 0.02) * vT * vT;');
  };
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.receiveShadow = true;
  return mesh;
}

// River and sea: one sheet; the land rises through it. A calm, clear water material lit by the sky probe.
function makeWater(time: { value: number }) {
  const g = new THREE.PlaneGeometry(900, 900, 1, 1).rotateX(-Math.PI / 2);
  const m = new THREE.MeshStandardMaterial({ color: 0x0c2a33, roughness: 0.04, metalness: 0.0, transparent: true, opacity: 0.9 });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = time;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWp = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vWp; uniform float uTime;
float wh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float wn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(wh(i), wh(i + vec2(1, 0)), f.x), mix(wh(i + vec2(0, 1)), wh(i + vec2(1, 1)), f.x), f.y); }
float wf(vec2 p) { return wn(p) * 0.5 + wn(p * 2.3) * 0.25 + wn(p * 5.1) * 0.125; }
float riverX2(float z) { return sin(z * 0.018) * 26.0 - 8.0; }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ // the river flows downhill (+z) along its bed; the sea swells from the south
  float inRiver = 1.0 - smoothstep(14.0, 30.0, abs(vWp.x - riverX2(vWp.z))) * (1.0 - smoothstep(40.0, 70.0, vWp.z));
  vec2 flow = mix(vec2(0.0, -0.4), vec2(0.0, 1.6), inRiver);
  vec2 p = vWp.xz * 0.35; float e = 0.08;
  vec2 q1 = p - flow * uTime * 0.35, q2 = p * 1.9 + vec2(3.1, 1.7) - flow * uTime * 0.55;
  float h0 = wf(q1) + wf(q2) * 0.5;
  float hx = wf(q1 + vec2(e, 0.0)) + wf(q2 + vec2(e, 0.0)) * 0.5, hz = wf(q1 + vec2(0.0, e)) + wf(q2 + vec2(0.0, e)) * 0.5;
  vec3 nw = normalize(vec3(-(hx - h0) / e * 0.18, 1.0, -(hz - h0) / e * 0.18));
  normal = normalize((viewMatrix * vec4(nw, 0.0)).xyz);
}`)
      .replace('#include <opaque_fragment>', `
{ // Fresnel: water is dark looking down and a mirror at grazing angles
  float f = pow(1.0 - clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0), 5.0);
  diffuseColor.a = mix(0.82, 1.0, f);
}
#include <opaque_fragment>`);
  };
  const mesh = new THREE.Mesh(g, m); mesh.position.y = 0.1; mesh.receiveShadow = true;
  return mesh;
}

// High cloud layer: lit from the sun side, drifting.
function makeClouds(sun: THREE.Vector3, time: { value: number }) {
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.BackSide, uniforms: { uTime: time, uSun: { value: sun } },
    vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); vec4 p = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * p; }',
    fragmentShader: `varying vec3 vD; uniform float uTime; uniform vec3 uSun;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
      float fbm(vec2 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 6; i++) { s += a * n(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; } return s; }
      void main(){ if (vD.y < 0.0) discard;
        vec2 p = vD.xz / (vD.y + 0.18) * 1.3 + vec2(uTime * 0.004, uTime * 0.0015);
        float d = smoothstep(0.48, 0.78, fbm(p) * 0.8 + fbm(p * 3.0 + 4.0) * 0.3);
        float lit = clamp(fbm(p + uSun.xz * 0.25) - fbm(p) + 0.6, 0.0, 1.0);
        float sd = max(dot(vD, uSun), 0.0);
        vec3 c = mix(vec3(0.55, 0.58, 0.64), vec3(1.0, 0.93, 0.82), lit) + vec3(1.0, 0.7, 0.4) * pow(sd, 8.0) * 0.6;
        gl_FragColor = vec4(c, d * smoothstep(0.0, 0.25, vD.y) * 0.9); }` });
  return new THREE.Mesh(new THREE.SphereGeometry(1300, 48, 24), m);
}

export function makeValley(renderer: THREE.WebGLRenderer, camera: THREE.PerspectiveCamera, tier: Tier) {
  const scene = new THREE.Scene();
  const time = { value: 0 };
  // late-afternoon sun, low enough for long shadows and warm light, high enough for a bright day
  const SUN = new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - 21), THREE.MathUtils.degToRad(-38));
  const sky = new Sky(); sky.scale.setScalar(4500);
  const su = sky.material.uniforms;
  su.turbidity.value = 2.6; su.rayleigh.value = 1.3; su.mieCoefficient.value = 0.0024; su.mieDirectionalG.value = 0.76; su.sunPosition.value.copy(SUN);
  // image-based light from the same sky (clouds excluded: they are thin and bright)
  const envScene = new THREE.Scene(); const sky2 = new Sky(); sky2.scale.setScalar(4500); envScene.add(sky2);
  Object.assign(sky2.material.uniforms, THREE.UniformsUtils.clone(sky.material.uniforms)); sky2.material.uniforms.sunPosition.value.copy(SUN);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(envScene as unknown as THREE.Scene, 0, 0.1, 5000).texture; pm.dispose();
  scene.environmentIntensity = 0.55;
  scene.add(sky);
  const clouds = makeClouds(SUN, time); scene.add(clouds);
  const FOG = new THREE.Color(0.56, 0.64, 0.72);
  scene.fog = new THREE.FogExp2(FOG, 0.0017);

  const sunL = new THREE.DirectionalLight(0xfff0dc, 2.7);
  sunL.castShadow = true;
  const sm = tier === 'high' ? 2048 : 1024;
  sunL.shadow.mapSize.set(sm, sm);
  const sc = sunL.shadow.camera; sc.left = -34; sc.right = 34; sc.top = 34; sc.bottom = -34; sc.near = 1; sc.far = 260;
  sunL.shadow.bias = -0.0004; sunL.shadow.normalBias = 0.04; sunL.shadow.radius = 3;
  scene.add(sunL, sunL.target);
  scene.add(new THREE.HemisphereLight(0xbcd2ea, 0x4a4030, 0.35));

  const ground = makeGround(SUN, FOG, camera.position); scene.add(ground);
  const trees = makeTrees(420, (x, z) => nearPath(x, z, HALF + 2)); scene.add(trees); // keep the Avalanche Run clear
  trees.traverse((o) => { o.castShadow = true; o.receiveShadow = true; });
  // the tree meshes arrive later: flag them when they do
  const treeTimer = setInterval(() => { let n = 0; trees.traverse((o) => { if ((o as THREE.Mesh).isMesh) { o.castShadow = true; n++; } }); if (n) clearInterval(treeTimer); }, 300);
  const water = makeWater(time); scene.add(water);
  const pushers = [0, 1, 2, 3].map(() => new THREE.Vector4(0, 0, 1, 0));
  const grass = makeGrass(tier, camera.position, time, pushers); scene.add(grass);

  // The camp: hide huts, hearths, racks (tools/art/camp.py)
  const camp = new THREE.Group(); scene.add(camp);
  const rnd = mulberry(11);
  const huts: THREE.Vector3[] = [];
  const hutSpots: [number, number, number, number][] = [];
  for (let i = 0; i < 7; i++) {
    const a = i / 7 * Math.PI * 2 + rnd() * 0.4, r = 9 + rnd() * 6;
    const x = CAMP.x + Math.cos(a) * r, z = CAMP.z + Math.sin(a) * r;
    hutSpots.push([x, z, a + Math.PI + (rnd() - 0.5) * 0.6, 0.85 + rnd() * 0.3]); huts.push(new THREE.Vector3(x, groundHeight(x, z), z));
  }
  const fireSpots: THREE.Vector3[] = [];
  for (let i = 0; i < 3; i++) { const a = i * 2.1 + 0.5, x = CAMP.x + Math.cos(a) * 4, z = CAMP.z + Math.sin(a) * 4; fireSpots.push(new THREE.Vector3(x, groundHeight(x, z), z)); }
  const racks: THREE.Vector3[] = [new THREE.Vector3(CAMP.x + 6, 0, CAMP.z - 3), new THREE.Vector3(CAMP.x - 7, 0, CAMP.z + 1.5)];
  racks.forEach((r) => (r.y = groundHeight(r.x, r.z)));
  const kit: Record<string, THREE.Object3D> = {};
  const kitReady = gltf().loadAsync(asset('models/camp.glb')).then((gl) => {
    for (const n of ['hut_a', 'hut_b', 'hearth', 'rack']) kit[n] = gl.scene.getObjectByName(n)!;
    // smoked, sun-darkened hides (the export came out canvas-pale)
    gl.scene.traverse((m) => { const mm = (m as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (mm && mm.name === 'hide') { mm.color.set(0x7a5a3e); mm.roughness = 0.95; } });
    const put = (src: THREE.Object3D, x: number, z: number, rot: number, s: number) => {
      const o = new THREE.Group(); const inner = src.clone(); inner.position.x -= Math.round(inner.position.x); o.add(inner);
      o.position.set(x, groundHeight(x, z) - 0.04, z); o.rotation.y = rot; o.scale.setScalar(s);
      o.traverse((m) => { if ((m as THREE.Mesh).isMesh) { const mm = m as THREE.Mesh; mm.castShadow = mm.receiveShadow = true; (mm.material as THREE.MeshStandardMaterial).side = THREE.DoubleSide; } });
      camp.add(o); return o;
    };
    hutSpots.forEach(([x, z, r, s], i) => put(kit[i % 2 ? 'hut_b' : 'hut_a'], x, z, r - Math.PI / 2, s));
    fireSpots.forEach((f) => { put(kit.hearth, f.x, f.z, 0, 1).userData.keep = true; });
    put(kit.rack, racks[0].x, racks[0].z, 0.7, 1); put(kit.rack, racks[1].x, racks[1].z, 2.2, 1);
  });
  // camp life: generated era I props (tools/pipes/props on the asset branch), three LODs each, scattered where people
  // actually work: pots, baskets and water skins by each fire, firewood, a quern and a sledge by the racks
  const PROPS = ['clay_pot', 'reed_basket', 'water_skin', 'firewood', 'quern', 'sledge', 'hand_axe', 'drying_rack'] as const;
  Promise.all(PROPS.map((n) => gltf().loadAsync(asset(`models/gen/${n}.glb`)).then((gl) => [n, gl.scene] as const).catch(() => [n, null] as const))).then((all) => {
    const src = Object.fromEntries(all) as Record<string, THREE.Object3D | null>;
    const lodOf = (n: string) => { const s0 = src[n]; if (!s0) return null; const lod = new THREE.LOD();
      [[0, 0], [1, 15], [2, 45]].forEach(([k, d]) => { const node = s0.getObjectByName(`${n}_LOD${k}`); if (node) { const c = node.clone(); c.position.set(0, 0, 0); lod.addLevel(c, d); } });
      lod.traverse((m) => { if ((m as THREE.Mesh).isMesh) (m as THREE.Mesh).castShadow = (m as THREE.Mesh).receiveShadow = true; }); return lod; };
    const place = (n: string, x: number, z: number, yaw: number, s = 1, tilt = 0) => { const o = lodOf(n); if (!o) return; o.position.set(x, groundHeight(x, z) - 0.02, z); o.rotation.set(tilt, yaw, 0); o.scale.setScalar(s); o.userData.keep = true; camp.add(o); };
    const rnd = (() => { let a = 1209; return () => { a = (a * 1664525 + 1013904223) >>> 0; return a / 4294967296; }; })();
    fireSpots.forEach((f, i) => {
      const a = rnd() * 6.28;
      place('clay_pot', f.x + Math.cos(a) * 1.5, f.z + Math.sin(a) * 1.5, rnd() * 6.28);
      place('reed_basket', f.x + Math.cos(a + 1.1) * 1.8, f.z + Math.sin(a + 1.1) * 1.8, rnd() * 6.28);
      if (i !== 1) place('water_skin', f.x + Math.cos(a - 0.9) * 1.6, f.z + Math.sin(a - 0.9) * 1.6, rnd() * 6.28);
      place('firewood', f.x + Math.cos(a + 2.6) * 2.4, f.z + Math.sin(a + 2.6) * 2.4, a + 2.6);
    });
    place('quern', racks[0].x + 1.6, racks[0].z + 1.1, 0.4); place('sledge', racks[1].x - 2.2, racks[1].z + 0.8, 1.9);
    place('hand_axe', racks[0].x + 1.9, racks[0].z + 1.5, 0.8, 1, Math.PI / 2); // it was generated standing on its edge
  });

  // daytime fires: small flames and smoke, a faint warm light
  const flameMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: time },
    vertexShader: `varying vec2 vUv; attribute float aSeed; varying float vSeed; void main(){ vUv = uv; vSeed = aSeed;
      vec4 mv = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); mv.xy += position.xy; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec2 vUv; varying float vSeed; uniform float uTime;
      float h(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
      float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
      void main(){ vec2 p = vUv - vec2(0.5, 0.0); float t = uTime * 2.6 + vSeed * 10.0;
        float turb = n(vec2(p.x * 6.0, vUv.y * 4.0 - t)) * 0.6 + n(vec2(p.x * 12.0, vUv.y * 9.0 - t * 1.7)) * 0.4;
        float w = (0.34 - vUv.y * 0.3) * (0.7 + turb * 0.6); float body = smoothstep(w, w * 0.3, abs(p.x + (turb - 0.5) * 0.18 * vUv.y));
        body *= smoothstep(1.0, 0.25, vUv.y + turb * 0.35) * smoothstep(0.0, 0.08, vUv.y);
        vec3 col = mix(vec3(1.0, 0.32, 0.05), vec3(1.0, 0.82, 0.45), smoothstep(0.2, 0.9, body)); gl_FragColor = vec4(col * body * 2.2, body); }` });
  const smokeMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uTime: time },
    vertexShader: `varying vec2 vUv; attribute float aSeed; varying float vSeed; void main(){ vUv = uv; vSeed = aSeed;
      vec4 mv = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); mv.xy += position.xy; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec2 vUv; varying float vSeed; uniform float uTime;
      float h(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
      float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
      void main(){ vec2 p = vUv - vec2(0.5, 0.0); float t = uTime * 0.5 + vSeed * 7.0;
        float drift = (n(vec2(vUv.y * 2.0 - t, vSeed)) - 0.5) * 0.5 * vUv.y;
        float w = 0.08 + vUv.y * 0.38; float d = smoothstep(w, 0.0, abs(p.x - drift));
        d *= n(vec2(p.x * 5.0, vUv.y * 5.0 - t * 2.0)) * smoothstep(0.0, 0.15, vUv.y) * smoothstep(1.0, 0.4, vUv.y);
        gl_FragColor = vec4(vec3(0.78, 0.78, 0.76), d * 0.35); }` });
  const fires: THREE.PointLight[] = [];
  for (const [i, fp] of fireSpots.entries()) {
    const f = new THREE.PointLight(0xff8a3a, 3, 9, 1.6); f.position.set(fp.x, fp.y + 0.8, fp.z); scene.add(f); fires.push(f);
    for (let k = 0; k < 3; k++) {
      const g = new THREE.PlaneGeometry(0.8 - k * 0.18, 1.2 - k * 0.25).translate(0, (1.2 - k * 0.25) / 2, 0);
      g.setAttribute('aSeed', new THREE.Float32BufferAttribute(new Array(4).fill(i * 3 + k * 0.37), 1));
      const fl = new THREE.Mesh(g, flameMat); fl.position.set(fp.x + (k - 1) * 0.12, fp.y + 0.02, fp.z); fl.frustumCulled = false; scene.add(fl);
    }
    const sg = new THREE.PlaneGeometry(2.4, 9).translate(0, 5.2, 0);
    sg.setAttribute('aSeed', new THREE.Float32BufferAttribute(new Array(4).fill(i * 1.7), 1));
    const sm2 = new THREE.Mesh(sg, smokeMat); sm2.position.copy(fp); sm2.frustumCulled = false; sm2.renderOrder = 2; scene.add(sm2);
  }

  const band = makePeople(scene, fireSpots, 11, 9);

  // what Veyra's people invented on their own (World Clock), standing in the camp
  let world: World | null = null;
  loadWorld().then((w) => {
    world = w; if (!w) return;
    const place = w.places.find((p) => p.id === 'forest_flats') || w.places[0];
    // between the fires (which sit on a 4 m ring at 0.5, 2.6 and 4.7 rad), never on one
    const at = (a: number, r: number, k: number): [number, number, number] => [CAMP.x + Math.cos(a) * r, CAMP.z + Math.sin(a) * r, k];
    const spots: Record<string, [number, number, number]> = { tower: at(5.75, 9, 0.22), roller: at(1.55, 6.5, 2.5), vessel: at(3.65, 6.5, 2.5) };
    for (const p of place.peoples) {
      const best = p.works[0]; if (!best) continue;
      const [x, z, s] = spots[p.need] || [CAMP.x, CAMP.z, 1];
      const o = craftedForm(p.need, best.design, s); o.position.set(x, groundHeight(x, z) - 0.05, z); camp.add(o);
    }
  });

  const focus = new THREE.Vector3().copy(CAMP);
  function update(dt: number, worldDt: number) {
    time.value += worldDt; // wind, water, flames and smoke stop when time stops
    void dt;
    fires.forEach((f, i) => { f.intensity = 3 + Math.sin(time.value * 9 + i * 3) * 0.6; });
    // shadows follow what matters (the player), snapped to texels so they do not shimmer
    const step = 68 / sm; const fx = Math.round(focus.x / step) * step, fz = Math.round(focus.z / step) * step;
    sunL.target.position.set(fx, groundHeight(fx, fz), fz); sunL.position.copy(sunL.target.position).addScaledVector(SUN, 120);
    sky.position.copy(camera.position); clouds.position.copy(camera.position);
  }
  return { scene, update, time, focus, band, camp, huts, fireSpots, racks, kit, kitReady, pushers, SUN, sunL, get world() { return world; }, RIVER };
}
export type Valley = ReturnType<typeof makeValley>;
