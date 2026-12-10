import * as THREE from 'three';
import { gltf, asset } from './loader';

// Year 0: the river mouth where Veyra's first people live. A heightfield valley: hills inland, a river winding down to
// the sea, a low gravel bank at the bend where the camp sits, a beach and the open sea to the south (+z).
export const RIVER = (z: number) => Math.sin(z * 0.018) * 26 - 8;          // river centre x for a given z
export function groundHeight(x: number, z: number) {
  const n = (a: number, b: number) => Math.sin(a) * Math.cos(b);
  const dx = x - RIVER(z);
  const valley = Math.min(1, Math.abs(dx) / 70);
  let h = -2.2 + 2.6 * Math.min(1, Math.abs(dx) / 18) + 14 * valley * valley;           // bed, banks, valley sides
  h += 3.2 * n(x * 0.031, z * 0.027) + 1.4 * n(x * 0.083 + 1.7, z * 0.071) + 0.5 * n(x * 0.21, z * 0.19 + 2.1);
  const sea = THREE.MathUtils.smoothstep(z, 40, 110);                                        // land falls into the sea
  h = h * (1 - sea) + (-4 - (z - 110) * 0.05) * sea;
  const camp = Math.exp(-((x - CAMP.x) ** 2 + (z - CAMP.z) ** 2) / 900);                      // the camp's flat terrace
  h = h * (1 - camp) + 1.6 * camp;
  return h + ridge(x, z);
}
export const CAMP = new THREE.Vector3(18, 1.6, -6);
/** The scarp above the camp: a steep rocky ridge east of the camp that sheds boulders (the rockslide). */
export function ridge(x: number, z: number) {
  const along = 1 - THREE.MathUtils.smoothstep(Math.abs(z + 8), 28, 62);
  const rise = THREE.MathUtils.smoothstep(x + Math.sin(z * 0.11) * 3, 44, 62);
  const r = 17 * rise * along + 2.5 * rise * along * Math.sin(x * 0.4 + z * 0.3) * Math.cos(z * 0.23);
  // behind the ridge, the mountain the Avalanche Run comes down: a long broken shoulder climbing east
  const up = THREE.MathUtils.smoothstep(x, 70, 130), wide = 1 - THREE.MathUtils.smoothstep(Math.abs(z + 24), 70, 125);
  const m = (46 * up + 4 * up * Math.sin(x * 0.21 + z * 0.17) * Math.cos(z * 0.13 - x * 0.05)) * wide;
  return r + m;
}

const texLoader = new THREE.TextureLoader();
function tex(name: string, srgb: boolean) {
  const t = texLoader.load(asset(`tex/${name}.webp`)); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t;
}

/** Ground: photo-scanned CC0 materials (Poly Haven) blended by height, slope, wetness and the camp's trampled earth,
 * with normal maps and anti-tiling, on three's standard lighting (so the sun, fires and shadows all reach it). */
export function makeGround(_sun: THREE.Vector3, fog: THREE.Color, _cam: THREE.Vector3) {
  const S = 420, R = 300;
  const g = new THREE.PlaneGeometry(S, S, R, R).rotateX(-Math.PI / 2);
  const p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) p.setY(i, groundHeight(p.getX(i), p.getZ(i)));
  g.computeVertexNormals();
  const T = {
    gA: tex('leafy_grass_d', true), gB: tex('sparse_grass_d', true), mud: tex('brown_mud_02_d', true), sand: tex('coast_sand_01_d', true),
    rock: tex('rock_face_d', true), earth: tex('forest_ground_04_d', true),
    nG: tex('leafy_grass_n', false), nMud: tex('brown_mud_02_n', false), nRock: tex('rock_face_n', false), nEarth: tex('forest_ground_04_n', false),
  };
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.92, metalness: 0 });
  m.onBeforeCompile = (sh) => {
    for (const [k, v] of Object.entries(T)) sh.uniforms['t_' + k] = { value: v };
    sh.uniforms.uCampP = { value: new THREE.Vector3(CAMP.x, 0, CAMP.z) };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; varying vec3 vNw;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvW = (modelMatrix * vec4(transformed, 1.0)).xyz; vNw = normalize(mat3(modelMatrix) * objectNormal);');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vW; varying vec3 vNw; uniform vec3 uCampP;
uniform sampler2D t_gA, t_gB, t_mud, t_sand, t_rock, t_earth, t_nG, t_nMud, t_nRock, t_nEarth;
float gh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float gn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(gh(i), gh(i + vec2(1, 0)), f.x), mix(gh(i + vec2(0, 1)), gh(i + vec2(1, 1)), f.x), f.y); }
float gfbm(vec2 p) { return gn(p) * 0.5 + gn(p * 2.1) * 0.25 + gn(p * 4.3) * 0.125 + gn(p * 8.9) * 0.0625; }
// two scales, rotated, mixed by noise: no visible tiling
vec3 smp(sampler2D t, vec2 uv, float k) { vec3 a = texture2D(t, uv).rgb; vec3 b = texture2D(t, mat2(0.8, -0.6, 0.6, 0.8) * uv * 0.37 + 0.31).rgb; return mix(a, b, k); }
vec3 groundW; float groundRough; vec3 groundN;
void groundEval() {
  vec3 n = normalize(vNw); float slope = 1.0 - n.y, h = vW.y;
  vec2 uv = vW.xz * 0.28; float k = smoothstep(0.35, 0.65, gfbm(vW.xz * 0.06));
  float det = gfbm(vW.xz * 0.35);
  vec3 grass = mix(smp(t_gA, uv, k), smp(t_gB, uv * 0.9, 1.0 - k), smoothstep(0.4, 0.7, gfbm(vW.xz * 0.045 + 7.0)));
  vec3 mud = smp(t_mud, uv * 1.2, k), sand = smp(t_sand, uv * 1.1, k) * vec3(0.78, 0.76, 0.72), earth = smp(t_earth, uv * 1.3, k);
  vec3 ar = abs(n); ar /= (ar.x + ar.y + ar.z);
  vec3 rock = (texture2D(t_rock, vW.zy * 0.2).rgb * ar.x + texture2D(t_rock, vW.xz * 0.2).rgb * ar.y + texture2D(t_rock, vW.xy * 0.2).rgb * ar.z) * vec3(0.72, 0.72, 0.74) * (0.7 + 0.6 * gfbm(vW.xz * 0.15 + vW.y * 0.2));
  float wGrass = smoothstep(0.8, 1.9, h + det * 0.9), wSand = smoothstep(-0.6, 0.5, h) * (1.0 - wGrass), wRock = smoothstep(0.3, 0.5, slope + det * 0.15);
  float dc = length(vW.xz - uCampP.xz) + (gfbm(vW.xz * 0.5) - 0.5) * 6.0; float wEarth = (1.0 - smoothstep(9.0, 17.0, dc));
  vec3 c = mud; c = mix(c, sand, wSand); c = mix(c, grass, wGrass); c = mix(c, earth, wEarth * 0.9); c = mix(c, rock, wRock);
  float wet = (1.0 - smoothstep(0.0, 1.3, h));
  c *= 1.0 - wet * 0.4;
  groundW = c; groundRough = mix(0.95, 0.35, wet) * mix(1.0, 0.8, wRock);
  // normals: planar, tangent x / bitangent z
  vec3 tn = texture2D(t_nG, uv).xyz * wGrass * (1.0 - wEarth) + texture2D(t_nEarth, uv * 1.3).xyz * wEarth + texture2D(t_nMud, uv * 1.2).xyz * (1.0 - wGrass) * (1.0 - wEarth);
  tn = mix(tn, texture2D(t_nRock, vW.xz * 0.2).xyz, wRock); tn = tn * 2.0 - 1.0;
  groundN = normalize(n + vec3(tn.x, 0.0, -tn.y) * 0.9);
}`)
      .replace('#include <map_fragment>', '#include <map_fragment>\ngroundEval(); diffuseColor.rgb = groundW;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = groundRough;')
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize((viewMatrix * vec4(groundN, 0.0)).xyz);');
  };
  void fog;
  const mesh = new THREE.Mesh(g, m); mesh.receiveShadow = true;
  return mesh;
}

// Trees on the valley sides: a trunk and layered crowns, instanced; placed away from the river and the camp.
export function makeTrees(count = 420, keepOut?: (x: number, z: number) => boolean) {
  const g = new THREE.Group();
  const spots: { m: THREE.Matrix4; v: number; c: THREE.Color }[] = [];
  const q = new THREE.Quaternion(), s = new THREE.Vector3(), pos = new THREE.Vector3();
  let tries = 0;
  const rnd = mulberry(7);
  while (spots.length < count && tries++ < count * 20) {
    const x = (rnd() - 0.5) * 380, z = -200 + rnd() * 250;
    const h = groundHeight(x, z);
    if (h < 2.5 || Math.abs(x - RIVER(z)) < 22 || Math.hypot(x - CAMP.x, z - CAMP.z) < 30 || keepOut?.(x, z)) continue;
    const k = 0.75 + rnd() * 0.7;
    q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rnd() * 6.28); s.set(k, k * (0.85 + rnd() * 0.4), k);
    const m = new THREE.Matrix4().compose(pos.set(x, h - 0.3, z), q, s);
    spots.push({ m, v: Math.floor(rnd() * 3), c: new THREE.Color().setHSL(0.26 + rnd() * 0.07, 0.3 + rnd() * 0.15, 0.32 + rnd() * 0.2) });
  }
  gltf().load(asset('models/trees.glb'), (gl) => {
    ['fir_a', 'fir_b', 'fir_c'].forEach((name, v) => {
      const node = gl.scene.getObjectByName(name); if (!node) return;
      gl.scene.updateMatrixWorld(true); const ctr = new THREE.Box3().setFromObject(node).getCenter(new THREE.Vector3());
      const mine = spots.filter((p) => p.v === v);
      const parts: THREE.Mesh[] = [];
      node.traverse((o) => { if ((o as THREE.Mesh).isMesh) parts.push(o as THREE.Mesh); });
      for (const part of parts) {
        const mat = part.material as THREE.MeshStandardMaterial;
        const needles = mat.name === 'needles';
        if (needles) { mat.side = THREE.DoubleSide; mat.roughness = 0.85; }
        // compressed models keep a dequantising transform on the mesh node: bake it, relative to the variant's root
        const geo = floatGeo(part.geometry).applyMatrix4(part.matrixWorld);
        geo.translate(-ctr.x, 0, -ctr.z);
        const im = new THREE.InstancedMesh(geo, mat, mine.length);
        mine.forEach((p, i) => { im.setMatrixAt(i, p.m); if (needles) im.setColorAt(i, p.c); });
        im.frustumCulled = false;
        g.add(im);
      }
    });
  });
  return g;
}

/** Compressed (quantised) attributes cannot hold baked transforms: copy position/normal out as plain floats. */
function floatGeo(src: THREE.BufferGeometry) {
  const g = src.clone();
  for (const name of ['position', 'normal']) {
    const a = g.getAttribute(name) as THREE.BufferAttribute; if (!a) continue;
    const f = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { f[i * 3] = a.getX(i); f[i * 3 + 1] = a.getY(i); f[i * 3 + 2] = a.getZ(i); }
    g.setAttribute(name, new THREE.BufferAttribute(f, 3));
  }
  return g;
}

export function mulberry(a: number) {
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
