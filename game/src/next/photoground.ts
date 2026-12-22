import * as THREE from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { AIR, hookAir, seeded } from './cine';
import type { Stage } from './stage';

/* The battlefield ground from a real aerial survey (?photo). KyFromAbove, Commonwealth of Kentucky, public domain with
   attribution: a 470 m square of farmland photographed under cloud (no sun or shadow baked in), 7.6 cm a pixel, with its
   lidar. The game's sun, shadows and haze light it. Hedges, trees and tufts stand where the photo and the lidar have them.
   Heights are untouched: only shading takes the real slopes. Baked by tools/lab_drone/. */
/* DX slides the survey sideways: -52 (default) fights on dry pasture, 34 on green crop; 0 runs the hedge through the ranks. ?dx= to try others */
const DX = Number(new URLSearchParams(location.search).get('dx') ?? -52), S = 470, X0 = 12 + DX, Z0 = 440, NR = 156, NX = -4 + DX, NZ = 340, U = './lab/drone/';

const BILL = /* glsl */ `#include <begin_vertex>
  { vec3 R = normalize(vec3(viewMatrix[0][0], 0.0, viewMatrix[2][0])); mat4 iv = instanceMatrix; vec3 F = vec3(viewMatrix[0][2], 0.0, viewMatrix[2][2]); float dn = clamp(viewMatrix[1][2], 0.0, 0.9); vec3 upc = normalize(vec3(0.0, 1.0, 0.0) - normalize(F + 1e-4) * dn * 0.9); vec3 w = R * position.x * aCell.z + upc * position.y * aCell.w; transformed = w; }`;
function hookCard(m: THREE.Material, lit: boolean) {
  m.onBeforeCompile = (s) => {
    if (lit) Object.assign(s.uniforms, AIR);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aCell; varying float vUp;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvMapUv = (vMapUv + aCell.xy) * vec2(0.25, 0.5); vUp = position.y;').replace('#include <begin_vertex>', BILL);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vUp;').replace('#include <alphatest_fragment>', `{ vec2 d = fwidth(vMapUv) * vec2(1024.0, 512.0); float l = max(0.0, log2(max(d.x, d.y))); diffuseColor.a *= 1.0 + 0.05 * l; }\ndiffuseColor.rgb *= mix(0.42, 1.25, smoothstep(0.0, 0.85, vUp));\n#include <alphatest_fragment>`)
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz + vec3(0.0, 0.0, 0.7));');
  }; m.customProgramCacheKey = () => 'card' + lit; }

export async function photoGround(st: Stage, land: THREE.Object3D, y: (x: number, z: number) => number, walls: readonly (readonly [number, number, number])[] = [], film = false) {
  const ktx = new KTX2Loader().setTranscoderPath(U).detectSupport(st.cine.renderer), tl = new THREE.TextureLoader();
  const [wide, near, relief, det, bare, raw] = await Promise.all([ktx.loadAsync(U + 'wide.ktx2'), ktx.loadAsync(U + 'near.ktx2'), tl.loadAsync(U + 'relief.webp'), tl.loadAsync('tex/pbr/sparse_grass_d.webp'), tl.loadAsync(U + 'bare.webp'), fetch(U + 'plants.bin').then((r) => r.arrayBuffer())]); const P = new Float32Array(raw); for (let i = 1; i < P.length; i += 7) P[i] += DX;
  for (const t of [wide, relief]) t.wrapS = t.wrapT = THREE.MirroredRepeatWrapping; det.wrapS = det.wrapT = THREE.RepeatWrapping; relief.flipY = false; relief.needsUpdate = true;
  wide.anisotropy = near.anisotropy = 8; det.anisotropy = 4; det.colorSpace = bare.colorSpace = THREE.SRGBColorSpace;
  // ---- ground ----
  const m = new THREE.MeshStandardMaterial({ roughness: 0.96 }), u = { tW: { value: wide }, tP: { value: near }, tE: { value: relief }, tD: { value: det } }; m.userData.air = true;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, AIR, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp, vWn;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWp = position; vWn = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp, vWn; uniform sampler2D tW, tP, tE, tD; vec2 gB;')
      .replace('#include <map_fragment>', `{ vec2 p = vWp.xz, a = (p - vec2(${X0}.0, ${Z0}.0)) / ${S}.0 + 0.5, b = (p - vec2(${NX}.0, ${NZ}.0)) / ${NR}.0 + 0.5, e = min(b, 1.0 - b); float w = smoothstep(0.0, 0.04, min(e.x, e.y)), px = max(length(dFdx(p)), length(dFdy(p)));
        vec3 c = mix(texture2D(tW, a).rgb, texture2D(tP, b).rgb, w);
        // the photo's own light and dark is relief: stems, clods and drill rows catch the low sun
        const vec3 Y = vec3(0.3, 0.6, 0.1); float l = dot(c, Y), k = w * smoothstep(0.22, 0.07, px); vec2 o = vec2(0.11 / ${NR}.0, 0.0);
        gB = k * vec2(dot(texture2D(tP, b + o.xy).rgb, Y) - l, dot(texture2D(tP, b + o.yx).rgb, Y) - l) / (l + 0.05);
        // nearer than the photo's pixel: grass and litter from a scan, brightness only
        float d = texture2D(tD, p / 1.9).g / max(textureLod(tD, p / 1.9, 9.0).g, 0.02); c *= mix(1.0, clamp(d, 0.35, 1.9), 0.55 * smoothstep(0.10, 0.03, px));
        c = mix(vec3(dot(c, Y)), c, 0.86) * vec3(0.88, 1.04, 0.90); diffuseColor.rgb = c; }`)
      .replace('#include <normal_fragment_maps>', `{ vec2 r = (texture2D(tE, (vWp.xz - vec2(${X0}.0, ${Z0}.0)) / ${S}.0 + 0.5).rg - 0.5) * 0.5; vec3 n = normalize(normalize(vWn) - vec3(r.x, 0.0, r.y) - vec3(gB.x, 0.0, gB.y) * 0.55); normal = normalize((viewMatrix * vec4(n, 0.0)).xyz); }`);
  }; m.customProgramCacheKey = () => 'photo';
  st.scene.traverse((o) => { const g = o as THREE.Mesh, k = g.material as THREE.Material | undefined; if (g.isMesh && k && !Array.isArray(k) && k.customProgramCacheKey() === 'fields') g.material = m; });
  // ---- what stood on the painted fields goes ----
  const M = new THREE.Matrix4(), O = new THREE.Matrix4().makeScale(0, 0, 0);
  land.traverse((o) => { const im = o as THREE.InstancedMesh; if (!im.isInstancedMesh) return; const nv = im.geometry.getAttribute('position').count, tree = film && (nv === 256 || nv === 184); /* the painted country's trees stay, as film trees, outside the fight */ for (let i = 0; i < im.count; i++) { im.getMatrixAt(i, M); const x = M.elements[12], z = M.elements[14]; if (Math.abs(x - X0) < S / 2 && z > (film ? 200 : 232) && !(tree && (Math.abs(x) > 75 || z > 445))) im.setMatrixAt(i, O); } im.instanceMatrix.needsUpdate = true; });
  // ---- plants: one card each, turned to the camera ----
  const n = P.length / 7, R = seeded(9), card = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0), at: number[][] = [[], []];
  const inA = (x: number, z: number) => Math.abs(x - NX) < NR / 2 - 4 && Math.abs(z - NZ) < NR / 2 - 4, hedged = (i: number) => P[i * 7] === 1 && inA(P[i * 7 + 1], P[i * 7 + 2]), keep = [0.4, 0.3, 0]; for (let i = 0; i < n; i++) if (!(film && P[i * 7] < 2) && R() < keep[P[i * 7]] && !hedged(i)) at[P[i * 7] === 2 ? 1 : 0].push(i);
  // a tuft of dead grass, painted once in the same 4 x 2 layout
  const c = document.createElement('canvas'); c.width = 512; c.height = 256; const g = c.getContext('2d')!; for (let q = 0; q < 8; q++) for (let i = 0; i < 90; i++) { const x = (q % 4) * 128 + 64 + (R() - 0.5) * 50, y0 = (q >> 2) * 128 + 127, h = 40 + R() * 78, d = (R() - 0.5) * 62, l = 90 + R() * 165; g.strokeStyle = `rgb(${l},${l},${l})`; g.lineWidth = 0.8 + R() * 1.4; g.beginPath(); g.moveTo(x, y0); g.quadraticCurveTo(x + d * 0.2, y0 - h * 0.6, x + d * 0.75, y0 - h); g.stroke(); }
  const grass = new THREE.CanvasTexture(c); grass.colorSpace = THREE.SRGBColorSpace;
  at.forEach((ids, t) => {
    const tex = t ? grass : bare, mat = new THREE.MeshStandardMaterial({ map: tex, alphaTest: t ? 0.3 : 0.5, roughness: 1, side: THREE.DoubleSide, alphaToCoverage: true }); hookCard(mat, true); hookAir(mat);
    const dep = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: tex, alphaTest: 0.3, side: THREE.DoubleSide }); hookCard(dep, false);
    const geo = card.clone(), cell = new Float32Array(ids.length * 4), im = new THREE.InstancedMesh(geo, mat, ids.length), C = new THREE.Color();
    ids.forEach((i, j) => { const [k, x, z, h0, r, gg, b] = P.subarray(i * 7, i * 7 + 7), v = R(), h = h0 * (k === 1 ? 0.55 + 1.25 * v * v : 0.75 + 0.45 * v); M.makeTranslation(x, y(x, z) - 0.08 * h, z); im.setMatrixAt(j, M); const flip = R() < 0.5 ? -1 : 1, wd = k === 0 ? h * 1.0 : k === 1 ? h * 1.25 : h * 1.5; cell.set([Math.floor(R() * 4), k === 1 ? 0 : k === 2 && R() < 0.5 ? 0 : 1, wd * flip, h * 1.08], j * 4); const q = (k === 2 ? 3.4 : 5.0) * (0.8 + 0.4 * R()); im.setColorAt(j, C.setRGB(r * q * 1.2, gg * q, b * q * 0.72)); });
    geo.setAttribute('aCell', new THREE.InstancedBufferAttribute(cell, 4)); im.customDepthMaterial = dep; im.castShadow = !t; im.receiveShadow = false; im.frustumCulled = false; st.scene.add(im);
  });
  if (film) { ktx.dispose(); return standing(P); }   // hedges and trees come from littrees.ts, where the lidar has them
  // ---- the hedge in the battle: stacked layers of the photo itself on the lidar's shape, its bright twigs reaching the top ----
  const ic = relief.image as HTMLImageElement, k2 = document.createElement('canvas'); k2.width = k2.height = 512; const kx = k2.getContext('2d', { willReadFrequently: true })!; kx.drawImage(ic, 0, 0, 512, 512); const px = kx.getImageData(0, 0, 512, 512).data;
  // nothing grows over the battle's own walls
  const clear = (x: number, z: number) => { let c = 1; for (const [a, b, w] of walls) c = Math.min(c, Math.max(0, Math.hypot(Math.max(0, a - x, x - b), z - w) - 1.2) / 3); return Math.min(1, c); };
  const tall = (x: number, z: number) => { const i = Math.round(((x - X0) / S + 0.5) * 512 - 0.5), j = Math.round(((z - Z0) / S + 0.5) * 512 - 0.5); let a = 0; for (let v = -1; v < 2; v++) for (let w = -1; w < 2; w++) a += px[((j + v) * 512 + i + w) * 4 + 2]; const h = (a / 9 / 255) * 16 * 0.5, t = Math.min(1, Math.max(0, (h - 0.85) / 1.0)), n = Math.sin(x * 0.61 + z * 0.23) * Math.sin(z * 0.47 - x * 0.19) + 0.6 * Math.sin(x * 1.3 - z * 0.9 + 2) * Math.sin(z * 1.1 + 1); return Math.min(LOW, h) * t * t * (3 - 2 * t) * Math.max(0.12, 0.8 + 0.6 * n) * clear(x, z); };
  const LOW = 1.9, LAY = 16, D = 1.0, N = Math.floor((NR - 8) / D), pos: number[] = [], hh: number[] = [], idx: number[] = [], id = new Map<number, number>();
  const vert = (i: number, j: number) => { const key = j * 1000 + i; let q = id.get(key); if (q === undefined) { const x = NX - NR / 2 + 4 + i * D, z = NZ - NR / 2 + 4 + j * D; q = hh.length; pos.push(x, y(x, z), z); hh.push(tall(x, z)); id.set(key, q); } return q; };
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const x = NX - NR / 2 + 4 + i * D, z = NZ - NR / 2 + 4 + j * D; if (Math.max(tall(x, z), tall(x + D, z), tall(x, z + D), tall(x + D, z + D)) < 0.04) continue; const a = vert(i, j), b = vert(i + 1, j), c2 = vert(i, j + 1), d = vert(i + 1, j + 1); idx.push(a, c2, b, b, c2, d); }
  const hg = new THREE.InstancedBufferGeometry(); hg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); hg.setAttribute('aH', new THREE.Float32BufferAttribute(hh, 1)); hg.setIndex(idx); hg.computeVertexNormals(); hg.instanceCount = LAY; hg.setAttribute('aF', new THREE.InstancedBufferAttribute(new Float32Array(Array.from({ length: LAY }, (_, i) => 1 - i / LAY)), 1));
  const hm = new THREE.MeshStandardMaterial({ roughness: 1 }); hm.userData.air = true;
  hm.onBeforeCompile = (s) => { Object.assign(s.uniforms, AIR, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aH, aF; varying vec3 vP; varying float vF, vH;').replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed.y += aH * aF; vP = position; vF = aF; vH = aH;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP; varying float vF, vH; uniform sampler2D tP;')
      .replace('#include <map_fragment>', `{ const vec3 Y = vec3(0.3, 0.6, 0.1); vec2 b = (vP.xz - vec2(${NX}.0, ${NZ}.0)) / ${NR}.0 + 0.5; vec3 c = texture2D(tP, b).rgb, f1 = texture2D(tP, b * 2.7 + 0.13).rgb;
        float l = dot(c, Y) / (dot(textureLod(tP, b, 4.5).rgb, Y) + 0.01), big = dot(textureLod(tP, b * 1.7, 4.0).rgb, Y) / (dot(textureLod(tP, b * 1.7, 7.0).rgb, Y) + 0.01), g = dot(f1, Y) / (dot(textureLod(tP, b * 2.7 + 0.13, 4.5).rgb, Y) + 0.01);
        if (vH * vF < 0.05 || l * 0.5 + g * 0.3 + big * 0.35 < 0.70 + 1.0 * vF * vF) discard; diffuseColor.rgb = min(mix(vec3(dot(c, Y)), c, 0.6) * mix(1.0, g, 0.5), vec3(0.24)) * vec3(0.90, 1.04, 1.04) * mix(0.38, 1.75, vF * vF) ; }`)
      .replace('#include <normal_fragment_maps>', 'normal = normalize((viewMatrix * vec4(normalize(vec3(dFdx(vP.x) * 0.0, 1.0, 0.0)), 0.0)).xyz);'); }; hm.customProgramCacheKey = () => 'photohedge';
  const hedge = new THREE.Mesh(hg, hm); hedge.frustumCulled = false; st.scene.add(hedge);
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute(pos.map((v, i) => (i % 3 === 1 ? v + hh[(i / 3) | 0] * 0.55 - 0.05 : v)), 3)); sg.setIndex(idx); const cast = new THREE.Mesh(sg, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); cast.castShadow = true; st.scene.add(cast);
  console.log('LAB hedge cells', idx.length / 6, 'cards', at[0].length); ktx.dispose(); (window as unknown as { __photoReady: boolean }).__photoReady = true; console.log('LAB photo ground', n, 'plants');
  return null;
}
/** what the lidar saw standing, thinned: x, z, height, for the film trees */
function standing(P: Float32Array) { const R = seeded(23), out: number[] = []; for (let i = 0; i < P.length; i += 7) { const k = P[i], h = P[i + 3]; if (Math.abs(P[i + 1]) < 100 && P[i + 2] > 436 && P[i + 2] < 494) continue; /* their camp */ if (k === 0 ? h > 5 && R() < 0.2 : k === 1 && R() < 0.3) out.push(P[i + 1], P[i + 2], k === 1 ? 1.6 + h * (0.6 + R() * 0.8) : h); } return out; }
