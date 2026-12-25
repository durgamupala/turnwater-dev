import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { NOISE, seeded } from './cine';
import { indoor } from './indoor';
import { scan } from './place';

/* The fireside of about 1905: a hearth laid brick by brick under a limewashed chimney breast, filmed flames that rise from burning logs,
   a rug woven from rags, and what a child left lying there. The furniture itself (settle.glb, rocker.glb, stool.glb, wicker.glb,
   mantel_clock.glb, painting.glb) is CC0 from Poly Haven. Everything here is in the house frame unless it says otherwise. */
type G = THREE.BufferGeometry; type N = Record<string, THREE.Object3D>; type RGB = [number, number, number];
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
/** a shape in one colour, set down: position, normal, colour */
function lay(g: G, col: RGB, M: THREE.Matrix4): G { const q = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(q.attributes)) if (k !== 'position' && k !== 'normal') q.deleteAttribute(k); q.applyMatrix4(M); const n = q.getAttribute('position').count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) a.set(col, i * 3); q.setAttribute('color', new THREE.BufferAttribute(a, 3)); return q; }
const put = (x: number, y: number, z: number, rx = 0, ry = 0, rz = 0) => new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, ry, rz)).setPosition(x, y, z);
const box = (w: number, h: number, d: number, r = 0.004, n = 1) => new RoundedBoxGeometry(w, h, d, n, Math.min(r, w / 2.1, h / 2.1, d / 2.1));
/** the face of one brick that shows, with worn edges, looking along +z; nothing behind it */
function face(w: number, h: number, r: () => number): G {
  const b = 0.007, P: number[] = [], c = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, y]) => { const k = 0.6 + r() * 1.5; return [[x * w / 2, y * h / 2, -0.008], [x * (w / 2 - b * k), y * (h / 2 - b * k), r() * 0.0025]]; });
  const q = (...v: number[][]) => P.push(...v[0], ...v[1], ...v[2], ...v[0], ...v[2], ...v[3]); q(c[0][1], c[1][1], c[2][1], c[3][1]); for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; q(c[i][0], c[j][0], c[j][1], c[i][1]); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.computeVertexNormals(); return g;
}
/** height from a formula of the place `p` (metres): bends the light on a flat face */
const bump = (h: string, k: number) => `{ vec3 p = vL, e = vec3(0.0015, 0.0, 0.0); float near = smoothstep(4.5, 1.2, length(vViewPosition)); if (near > 0.0) { float h0 = ${h}; p = vL + e.xyy; float hx = ${h}; p = vL + e.yxy; float hy = ${h}; p = vL + e.yyx; float hz = ${h}; normal = normalize(normal - near * ${k.toFixed(3)} * normalMatrix * (vec3(hx, hy, hz) - h0) / 0.0015); } }`;
function made(o: THREE.MeshStandardMaterialParameters, key: string, colour: string, height = '', k = 1, uniforms: Record<string, THREE.IUniform> = {}, head = '') {
  const m = new THREE.MeshStandardMaterial(o); m.onBeforeCompile = (s) => { Object.assign(s.uniforms, uniforms); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vL;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvL = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vL; uniform mat3 normalMatrix; ${NOISE}\n${head}`).replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n{ vec3 p = vL; ${colour} }`); if (height) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + bump(height, k)); };
  m.customProgramCacheKey = () => 'hearth' + key; return m;
}

/** old wood under old paint: the paint has gone where hands and floors rubbed it */
const TOY = () => made({ vertexColors: true, roughness: 0.62 }, 'toy', `float a = n3(p * 55.0), b = n3(p * vec3(400.0, 60.0, 400.0)); vec3 bare = vec3(0.34, 0.21, 0.115) * (0.72 + 0.5 * b); diffuseColor.rgb = mix(diffuseColor.rgb * (0.8 + 0.3 * a), bare, smoothstep(0.72, 0.80, a + 0.12 * b)); roughnessFactor = 0.55 + 0.3 * a;`, 'n3(p * vec3(300.0, 60.0, 300.0)) * 0.0006', 1);

/** old oak whose grain runs along x */
export const timber = (o: THREE.MeshStandardMaterialParameters) => made({ roughness: 0.72, ...o }, 'beam' + !!o.vertexColors, `float g = n3(vec3(p.x * 5.0, p.y * 120.0, p.z * 120.0)), a = n3(p * vec3(3.0, 30.0, 30.0)), k = smoothstep(0.035, 0.0, abs(n3(vec3(p.x * 2.2, p.y * 34.0, p.z * 34.0)) - 0.5)); diffuseColor.rgb *= 0.55 + 0.55 * g + 0.35 * a; diffuseColor.rgb *= 1.0 - 0.6 * k * step(0.5, a); roughnessFactor = 0.55 + 0.3 * g;`, 'n3(vec3(p.x * 6.0, p.y * 130.0, p.z * 130.0)) * 0.0016 + n3(p * vec3(12.0, 5.0, 5.0)) * 0.004', 1.0);

/** a rug woven from strips of worn-out clothes, w across and d long, lying at (x, z) */
export function rug(tl: THREE.TextureLoader, x: number, z: number, w: number, d: number, turn: number, seed: number): THREE.Mesh {
  const r = seeded(seed), P: number[] = [], U: number[] = [], K: number[] = [], nx = 34, nz = 46, I: number[] = [], lift = (a: number, b: number) => 0.009 + 0.0035 * Math.sin(a * 5.1 + b * 2.2 + seed) * Math.sin(b * 3.7 + 1) + 0.0016 * Math.sin(a * 13 + b * 9);
  for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { let a = (i / nx - 0.5) * w, b = (j / nz - 0.5) * d; U.push(a, b); const side = Math.abs(a) > w / 2 - 0.01; a += side ? Math.sign(a) * (0.006 * Math.sin(b * 31 + seed) + 0.004 * Math.sin(b * 83)) : 0; b += 0.012 * Math.sin(a * 2.3 + seed); P.push(a, side || j === 0 || j === nz ? 0.001 : lift(a, b), b); K.push(0); }
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const o = j * (nx + 1) + i; I.push(o, o + nx + 1, o + 1, o + 1, o + nx + 1, o + nx + 2); }
  // the warp is knotted off in a fringe at both ends
  for (const s of [-1, 1]) for (let i = 0; i < Math.round(w / 0.021); i++) { const a = -w / 2 + 0.012 + i * 0.021 + (r() - 0.5) * 0.006, L = 0.045 + r() * 0.03, q = (r() - 0.5) * 0.035, o = P.length / 3, b = s * d / 2 + 0.012 * Math.sin(a * 2.3 + seed); P.push(a - 0.0035, 0.007, b, a + 0.0035, 0.007, b, a + q * 0.6 - 0.003, 0.0045, b + s * L * 0.6, a + q * 0.6 + 0.003, 0.0045, b + s * L * 0.6, a + q, 0.002, b + s * L); U.push(a, b, a, b, a, b, a, b, a, b); K.push(1, 1, 1, 1, 1); I.push(...(s > 0 ? [o, o + 2, o + 1, o + 1, o + 2, o + 3, o + 2, o + 4, o + 3] : [o, o + 1, o + 2, o + 1, o + 3, o + 2, o + 2, o + 3, o + 4])); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('knot', new THREE.Float32BufferAttribute(K, 1)); g.setIndex(I); g.computeVertexNormals();
  const m = new THREE.MeshStandardMaterial({ roughness: 1, map: scan(tl, 'next/home/linen_d') });
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float knot; varying float vK; varying vec2 vR;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvK = knot; vR = uv;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying float vK; varying vec2 vR; uniform mat3 normalMatrix; ${NOISE}
      const float PICK = 0.0125, WARP = 0.021; float h1(float n) { return fract(sin(n * 127.1 + ${seed.toFixed(1)}) * 43758.5453); }
      vec3 rag(float n) { vec3 c = vec3(0.47, 0.42, 0.33); c = mix(c, vec3(0.135, 0.175, 0.225), step(0.24, n)); c = mix(c, vec3(0.30, 0.285, 0.25), step(0.42, n)); c = mix(c, vec3(0.185, 0.19, 0.115), step(0.55, n)); c = mix(c, vec3(0.20, 0.135, 0.09), step(0.68, n)); c = mix(c, vec3(0.37, 0.26, 0.12), step(0.81, n)); return mix(c, vec3(0.085, 0.10, 0.135), step(0.90, n)); }
      float weave(vec2 p) { float row = floor(p.y / PICK), f = fract(p.y / PICK) - 0.5, w = p.x / WARP + 0.5 * mod(row, 2.0); return sqrt(max(0.0, 1.0 - 3.6 * f * f)) * (0.62 + 0.38 * abs(sin(3.14159 * w))) + 0.22 * n3(vec3(p * vec2(230.0, 420.0), row)); }`)
      .replace('#include <map_fragment>', `{ vec2 p = vR; p.y += 0.0035 * sin(p.x * 9.0 + p.y * 3.0); float row = floor(p.y / PICK), far = smoothstep(0.35, 1.1, fwidth(p.y) / PICK);
        float band = floor(row / 7.0 + 0.35 * h1(floor(row / 7.0))), one = step(0.72, h1(row + 5.0)), at = floor(p.x / (0.45 + 0.5 * h1(row + 9.0)) + 7.0 * h1(row)); vec3 c = rag(h1(band + 31.0)), d = rag(h1(row * 3.1 + at)); c = mix(c, d, max(one * 0.85, 0.16)); c = mix(c, vec3(0.255, 0.225, 0.175), far * 0.25);
        c *= 0.78 + 0.44 * h1(row + at * 17.0); float w = mix(weave(p), 0.72, far); c *= (0.30 + 0.92 * w) * 0.74; c *= 0.86 + 0.28 * n3(vec3(p * 60.0, 3.0));
        float worn = smoothstep(0.42, 0.75, n3(vec3(p * 2.1, 5.0))); c = mix(c, vec3(dot(c, vec3(0.33))) * vec3(1.18, 1.06, 0.88), 0.18 + 0.34 * worn) * (1.0 - 0.18 * worn);
        if (vK > 0.5) c = vec3(0.44, 0.39, 0.30) * (0.7 + 0.5 * n3(vec3(p * 300.0, 1.0))); diffuseColor.rgb = c; }`)
      .replace('#include <normal_fragment_maps>', `if (vK < 0.5) { vec2 p = vR, e = vec2(0.0011, 0.0); float k = smoothstep(1.0, 0.3, fwidth(vR.y) / PICK); if (k > 0.0) { float h = weave(p); vec2 g = vec2(weave(p + e.xy) - h, weave(p + e.yx) - h) / e.x * 0.0036; normal = normalize(normal - k * normalMatrix * vec3(g.x, 0.0, g.y)); } }`); };
  m.customProgramCacheKey = () => 'ragrug' + seed; const o = new THREE.Mesh(g, indoor(m)); o.position.set(x, 0.001, z); o.rotation.y = turn; o.receiveShadow = true; o.name = 'rug'; return o;
}

/** the fireplace: takes the brickwork off the old model and lays a new one round its grate, logs and irons. In the fireplace's own frame, z into the room */
export function hearth(tl: THREE.TextureLoader, I: N, NN: N, fire: { value: number }): void {
  const F = I.fireplace, r = seeded(77), W = 0.62, OW = 0.305, OH = 0.665, TOP = 0.965, FZ = 0.165, BZ = -0.205, gs: G[] = [], C = 0.0765, L = 0.224;
  for (const k of ['fireplace_jamb-1', 'fireplace_jamb1', 'fireplace_lintel', 'fireplace_mantel', 'fireplace_c_firewood_basket']) if (NN[k]) NN[k].visible = false;
  const clay = (): RGB => { const k = r(), l = 0.75 + r() * 0.5; const c: RGB = k < 0.5 ? [0.150, 0.088, 0.064] : k < 0.72 ? [0.175, 0.118, 0.082] : k < 0.88 ? [0.115, 0.072, 0.058] : [0.085, 0.070, 0.063]; return c.map((v) => v * l) as RGB; };
  const one = (x: number, y: number, z: number, w: number, h: number, turn: number, tilt = 0) => gs.push(lay(face(w, h, r), clay(), put(x, y, z, 0, turn, tilt + (r() - 0.5) * 0.012)));
  const row = (a: number, b: number, y: number, off: number, set: (u: number, w: number) => void) => { let u = a - off; while (u < b - 0.02) { const p = Math.max(a, u), q = Math.min(b, u + L - 0.010); if (q - p > 0.03) set((p + q) / 2, q - p); u += L; } void y; };
  // a flat arch of bricks on end over the opening
  const n = 9, arch = 0.205; for (let i = 0; i < n; i++) { const t = (i - (n - 1) / 2) / ((n - 1) / 2); one(t * (OW + 0.018), OH + arch / 2 + 0.004, FZ, (OW * 2 + 0.1) / n - 0.010, arch, 0, -t * 0.13); }
  for (let j = 0, y = 0.052; y < TOP - 0.02; j++, y += C) { const h = Math.min(C, TOP - y) - 0.011, cy = y + h / 2, off = j % 2 ? L / 2 : 0, set = (u: number, w: number) => one(u, cy, FZ + (r() - 0.5) * 0.004, w, h, 0), edge = OW + 0.062;
    if (cy > OH + arch) row(-W, W, y, off, set); else if (cy > OH) { row(-W, -edge, y, off, set); row(edge, W, y, off, set); } else { row(-W, -OW, y, off, set); row(OW, W, y, off, set); }
    for (const s of [-1, 1]) row(BZ, FZ, y, off, (u, w) => one(s * W, cy, u, w, h, s * Math.PI / 2)); if (cy < OH) for (const s of [-1, 1]) one(s * OW, cy, 0.085, 0.15, h, -s * Math.PI / 2); }
  const lime: RGB = [0.33, 0.29, 0.225], m = 0.0055, slab = (x0: number, x1: number, y0: number, y1: number, z0: number, z1: number) => gs.push(lay(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), lime, put((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)));
  slab(-W + m, -OW - m, 0.05, TOP, BZ, FZ - m); slab(OW + m, W - m, 0.05, TOP, BZ, FZ - m); slab(-OW - m, OW + m, OH + 0.004, TOP, BZ, FZ - m);
  const brick = made({ vertexColors: true, roughness: 0.93 }, 'brick', `float a = n3(p * 34.0), b = n3(p * 120.0), c = n3(p * 9.0); bool joint = vColor.r > 0.32; diffuseColor.rgb *= joint ? 0.72 + 0.4 * a : 0.62 + 0.5 * a + 0.32 * b; if (!joint) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.34, 0.30, 0.235), smoothstep(0.72, 0.95, b * 0.55 + a * 0.35 + c * 0.22) * 0.45); /* old limewash left in the pores */
      float up = p.y - ${OH.toFixed(3)}, soot = exp(-max(up, 0.0) * 7.0) * step(0.0, up) * smoothstep(0.42, 0.10, abs(p.x) + 0.05 * a) + smoothstep(0.06, 0.0, abs(p.x) - ${OW.toFixed(3)}) * step(up, 0.0) * smoothstep(0.0, 0.5, p.y); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.022, 0.018, 0.015), clamp(soot, 0.0, 1.0) * (0.55 + 0.35 * c));`, 'n3(p * 95.0) * 0.0016 + n3(p * 260.0) * 0.0007 + n3(p * 30.0) * 0.002', 1.1);
  const wall = new THREE.Mesh(mergeGeometries(gs)!, brick); wall.name = 'fireplace_brick'; wall.castShadow = wall.receiveShadow = true; F.add(wall);
  // the chimney breast: limewash on rough plaster, smoked above the beam
  const breast = made({ vertexColors: true, roughness: 0.96 }, 'lime', `float a = n3(p * 2.6), b = n3(p * 11.0), c = n3(p * 70.0); diffuseColor.rgb *= 0.80 + 0.22 * a + 0.10 * b + 0.05 * c; float s = exp(-(p.y - 1.02) * 2.3) * smoothstep(0.62, 0.05, abs(p.x) + 0.16 * (b - 0.5)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.075, 0.058, 0.044), clamp(s, 0.0, 1.0) * (0.34 + 0.30 * a));`, 'n3(p * 14.0) * 0.004 + n3(p * 48.0) * 0.0014 + n3(p * 5.0) * 0.006', 1.0);
  const B = new THREE.Mesh(mergeGeometries([lay(box(1.36, 1.75, 0.24, 0.018, 3), [0.47, 0.425, 0.34], put(0, 1.02 + 0.875, -0.115))])!, breast); B.name = 'fireplace_breast'; B.castShadow = B.receiveShadow = true; F.add(B);
  // an oak beam cut with an axe, its grain along x
  const bg = new RoundedBoxGeometry(1.42, 0.085, 0.46, 6, 0.012), bp = bg.getAttribute('position'); for (let i = 0; i < bp.count; i++) { const x = bp.getX(i); bp.setY(i, bp.getY(i) + (bp.getY(i) < 0 ? 0.006 * Math.sin(x * 9) + 0.003 * Math.sin(x * 23) : 0)); bp.setZ(i, bp.getZ(i) + (bp.getZ(i) > 0 ? 0.006 * Math.sin(x * 7 + 2) : 0)); }
  const oak = timber({ vertexColors: true });
  const beam = new THREE.Mesh(lay(bg, [0.155, 0.092, 0.052], put(0, 1.02 - 0.0425, 0.045)), oak); beam.name = 'fireplace_beam'; beam.castShadow = beam.receiveShadow = true; F.add(beam);
  // inside: soot on everything, logs burnt black with fire in their cracks, a bed of embers under them
  const soot = made({ roughness: 1, color: 0x120e0b }, 'soot', 'float a = n3(p * 21.0); diffuseColor.rgb *= 0.6 + 1.1 * a;'); for (const k of ['fireplace_back', 'fireplace_cheek-1', 'fireplace_cheek1']) if (NN[k]) (NN[k] as THREE.Mesh).material = soot;
  const roof = new THREE.Mesh(new THREE.PlaneGeometry(0.66, 0.40).rotateX(Math.PI / 2).translate(0, OH + 0.03, -0.03), soot); roof.name = 'fireplace_throat'; F.add(roof);
  const burn = (key: string, share: number, s: number) => { const q = new THREE.MeshStandardMaterial({ roughness: 1, color: 0x0d0a08, emissive: 0xffffff }); q.onBeforeCompile = (S) => { S.uniforms.uFire = fire; S.vertexShader = S.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vL;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvL = (modelMatrix * vec4(position, 1.0)).xyz;'); S.fragmentShader = S.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vL; uniform float uFire; ${NOISE}`).replace('#include <emissivemap_fragment>', `{ vec3 p = vL * ${s.toFixed(1)}; float a = n3(p * 9.0), b = n3(p * 31.0 + 4.0), crack = smoothstep(0.075, 0.0, abs(a - 0.5)), hot = clamp(crack * 0.9 + smoothstep(${(1 - share).toFixed(2)}, 1.0, a * 0.55 + b * 0.55), 0.0, 1.0); diffuseColor.rgb = mix(diffuseColor.rgb * (0.7 + b), vec3(0.23, 0.215, 0.20), smoothstep(0.62, 0.82, b) * 0.6); /* ash */ totalEmissiveRadiance = (vec3(0.75, 0.125, 0.014) * hot * hot + vec3(0.45, 0.20, 0.04) * pow(hot, 8.0)) * uFire * (0.75 + 0.5 * b); }`); }; q.customProgramCacheKey = () => 'burn' + key; return q; };
  const logs = burn('log', 0.40, 1); for (const k of ['fireplace_log0', 'fireplace_log1', 'fireplace_log2']) if (NN[k]) { (NN[k] as THREE.Mesh).material = logs; NN[k].rotation.y += (r() - 0.5) * 0.3; }
  const lumps: G[] = []; for (let i = 0; i < 90; i++) { const g = new THREE.IcosahedronGeometry(0.011 + r() * 0.018, 0); lumps.push(lay(g, [1, 1, 1], put((r() + r() - 1) * 0.24, 0.054 + r() * r() * 0.05, (r() + r() - 1) * 0.12 - 0.015, r() * 6, r() * 6, r() * 6).scale(V(1, 0.7, 1)))); } const em = new THREE.Mesh(mergeGeometries(lumps)!, burn('coal', 0.62, 1.6)); em.name = 'fireplace_embers'; F.add(em);
}

/** filmed flames, five small ones at different depths instead of one flat picture: [material, seconds ahead] */
export function flames(tl: THREE.TextureLoader, F: THREE.Object3D, fire: { value: number }): [THREE.ShaderMaterial, number][] {
  const t = tl.load('next/home/fire.webp'); t.colorSpace = THREE.SRGBColorSpace; const out: [THREE.ShaderMaterial, number][] = [];
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { t: { value: t }, f: { value: 0 }, k: fire, a: { value: 1 } }, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform sampler2D t; uniform float f, k, a; varying vec2 vUv; vec3 fr(float n){ n = mod(floor(n), 48.0); vec2 c = vec2(mod(n, 8.0), 5.0 - floor(n / 8.0)); return texture2D(t, (c + clamp(vUv, 0.012, 0.988)) / vec2(8.0, 6.0)).rgb; }
      void main(){ vec3 c = mix(fr(f), fr(f + 1.0), fract(f)); float e = smoothstep(0.0, 0.16, vUv.x) * smoothstep(1.0, 0.84, vUv.x) * smoothstep(1.0, 0.72, vUv.y) * smoothstep(0.0, 0.16, vUv.y); float h = dot(c, vec3(0.42, 0.50, 0.08)); /* how hot: dark red is only the edge, the heart is nearly white */ vec3 q = vec3(1.9, 0.56, 0.075) * smoothstep(0.02, 0.35, h) * h * 1.35 + vec3(2.6, 1.75, 0.62) * pow(h, 2.6) * 1.5; gl_FragColor = vec4(q * k * a * e, 1.0); }` });
  for (const [x, y, z, w, h, o, turn, a] of [[-0.09, 0.15, 0.035, 0.30, 0.27, 0, 0.12, 0.85], [0.10, 0.16, 0.015, 0.27, 0.33, 17, -0.2, 0.8], [0.0, 0.17, -0.045, 0.36, 0.40, 31, 0, 0.75], [-0.17, 0.11, -0.02, 0.20, 0.19, 9, 0.35, 0.7], [0.19, 0.10, 0.05, 0.18, 0.17, 40, -0.3, 0.7]] as const) { const q = m.clone(); q.uniforms.t.value = t; q.uniforms.k = fire; q.uniforms.a.value = a; const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), q); p.position.set(x, y + h / 2 - 0.03, z); p.rotation.y = turn; if (o % 2) p.scale.x = -1; p.renderOrder = 5; F.add(p); out.push([q, o]); } return out;
}

/** a carved horse on a board with wheels and a few building blocks, by the fire */
export function toys(horse: G): THREE.Mesh {
  const r = seeded(5), gs: G[] = [], H = new THREE.Matrix4().makeRotationY(2.5).setPosition(-4.25, 0.016, -1.72), wood: RGB = [0.36, 0.235, 0.135], dark: RGB = [0.10, 0.066, 0.043], add = (g: G, c: RGB, x: number, y: number, z: number, rx = 0, ry = 0, rz = 0) => gs.push(lay(g, c, H.clone().multiply(put(x, y, z, rx, ry, rz))));
  { const g = horse.clone(), b = new THREE.Box3().setFromBufferAttribute(g.getAttribute('position') as THREE.BufferAttribute), s = 0.168 / (b.max.y - b.min.y); g.translate(-(b.min.x + b.max.x) / 2, -b.min.y, -(b.min.z + b.max.z) / 2); g.scale(s * 1.12, s, s); const q = lay(g, wood, H.clone().multiply(put(0, 0.046, 0))); const p = q.getAttribute('position'), c = q.getAttribute('color') as THREE.BufferAttribute, inv = H.clone().invert(), v = V(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(inv); if (v.y < 0.072) c.setXYZ(i, ...dark); /* painted hooves */ } gs.push(q); }
  add(box(0.092, 0.015, 0.215, 0.003), [0.16, 0.20, 0.17], 0, 0.040, 0); for (const z of [-0.075, 0.075]) add(new THREE.CylinderGeometry(0.0035, 0.0035, 0.118, 8), dark, 0, 0.024, z, 0, 0, Math.PI / 2);
  for (const a of [-1, 1]) for (const z of [-0.075, 0.075]) { add(new THREE.CylinderGeometry(0.0235, 0.0235, 0.011, 20), [0.29, 0.20, 0.12], a * 0.054, 0.0235, z, 0, 0, Math.PI / 2); add(new THREE.TorusGeometry(0.0215, 0.0032, 6, 20), dark, a * 0.054, 0.0235, z, 0, Math.PI / 2, 0); }
  add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(0, 0.040, 0.107), V(0.02, 0.012, 0.15), V(0.055, 0.004, 0.21), V(-0.02, 0.004, 0.30), V(0.035, 0.004, 0.385), V(0.02, 0.004, 0.42)]), 30, 0.0022, 5), [0.42, 0.36, 0.26], 0, 0, 0);
  const paint: RGB[] = [[0.17, 0.225, 0.27], [0.36, 0.235, 0.135], [0.42, 0.31, 0.13], [0.20, 0.235, 0.15], [0.46, 0.42, 0.33], [0.36, 0.235, 0.135]];
  for (const [i, [x, y, z, a]] of ([[-4.58, 0, -2.02, 0.4], [-4.52, 0, -1.95, 1.0], [-4.55, 1, -1.985, 0.7], [-4.40, 0, -2.08, 0.2], [-4.67, 0, -1.90, 1.3], [-4.30, 0, -2.16, 0.9]] as const).entries()) gs.push(lay(box(0.043, 0.043, 0.043, 0.0045, 2), paint[i], put(x, 0.033 + y * 0.0432, z, 0, a + r() * 0.1)));
  const o = new THREE.Mesh(mergeGeometries(gs)!, indoor(TOY())); o.name = 'toys'; o.castShadow = o.receiveShadow = true; return o;
}

/** an iron bedstead with brass knobs and a patchwork quilt, in place of the upholstered bed; sheets, pillows and the way you lie down stay. In the bed's own frame, its head at -z */
export function bedstead(I: N): void {
  const bed = I.bed, r = seeded(19), iron: G[] = [], brass: G[] = [], K: RGB = [0.030, 0.031, 0.033], B: RGB = [0.42, 0.29, 0.115];
  bed.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const n = (m.material as THREE.Material).name; if (/headboard|bed oak/.test(n) || /pillowback/.test(o.parent?.name ?? '')) m.visible = false; });
  const rod = (a: THREE.Vector3, b: THREE.Vector3, R: number, out = iron, c = K, n = 10) => out.push(lay(new THREE.TubeGeometry(new THREE.LineCurve3(a, b), 1, R, n), c, new THREE.Matrix4())), knob = (x: number, y: number, z: number, R: number) => brass.push(lay(new THREE.SphereGeometry(R, 14, 10), B, put(x, y, z)), lay(new THREE.CylinderGeometry(R * 0.72, R * 0.9, R * 0.7, 14), B, put(x, y - R * 1.05, z)));
  for (const [z, H, rail] of [[-1.045, 1.30, 0.42], [1.075, 0.92, 0.36]] as const) {
    for (const e of [-1, 1]) { rod(V(e * 0.80, 0, z), V(e * 0.80, H - 0.05, z), 0.019); knob(e * 0.80, H + 0.01, z, 0.034); brass.push(lay(new THREE.TorusGeometry(0.021, 0.006, 6, 16).rotateX(Math.PI / 2), B, put(e * 0.80, rail, z))); }
    const top = (x: number) => H - 0.12 + 0.16 * Math.cos(x / 0.80 * Math.PI / 2); iron.push(lay(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(Array.from({ length: 13 }, (_, i) => { const x = -0.80 + i * 1.6 / 12; return V(x, top(x), z); })), 30, 0.014, 8), K, new THREE.Matrix4())); rod(V(-0.80, H - 0.26, z), V(0.80, H - 0.26, z), 0.010); rod(V(-0.80, rail, z), V(0.80, rail, z), 0.012);
    for (let i = 1; i < 10; i++) { const x = -0.80 + i * 0.16; rod(V(x, rail, z), V(x, top(x), z), 0.0065, iron, K, 7); if (i % 2 === 0) knob(x, H - 0.245, z, 0.014); } }
  for (const e of [-1, 1]) iron.push(lay(new THREE.BoxGeometry(0.012, 0.05, 2.1), K, put(e * 0.79, 0.27, 0.015))); iron.push(lay(new THREE.BoxGeometry(1.5, 0.01, 2.06), [0.02, 0.018, 0.016], put(0, 0.255, 0.015)));
  const add = (g: G[], m: THREE.Material, n: string) => { const o = new THREE.Mesh(mergeGeometries(g)!, m); o.name = n; o.castShadow = o.receiveShadow = true; bed.add(o); }; add(iron, made({ vertexColors: true, roughness: 0.5, metalness: 0.35 }, 'iron', 'float a = n3(p * 40.0); roughnessFactor = 0.38 + 0.4 * a; diffuseColor.rgb = mix(diffuseColor.rgb * (0.7 + 0.6 * a), vec3(0.085, 0.045, 0.027), smoothstep(0.68, 0.80, a) * 0.6);'), 'bedstead'); add(brass, made({ vertexColors: true, roughness: 0.3, metalness: 0.85 }, 'knob', 'float a = n3(p * 60.0); roughnessFactor = 0.22 + 0.3 * a; diffuseColor.rgb *= 0.7 + 0.5 * a;'), 'bedknobs'); void r;
  // the quilt: squares cut from old dresses and shirts, sewn together and stitched through
  const quilt = (own: boolean) => { const m = new THREE.MeshStandardMaterial({ roughness: 0.95, side: THREE.DoubleSide }), o = bed.getWorldPosition(V()); m.onBeforeCompile = (s) => { s.uniforms.uBed = { value: o }; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vL;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvL = (modelMatrix * vec4(position, 1.0)).xyz;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vL; uniform vec3 uBed; ${NOISE}
      float qh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      vec2 spread(vec3 w) { vec3 d = w - uBed; float down = max(0.0, 0.555 - d.y); return vec2(d.z + sign(d.z) * down * smoothstep(0.70, 0.80, abs(d.z)), d.x - down * smoothstep(0.75, 0.70, abs(d.z)) * step(d.x, -0.8)); }
      vec3 cloth(vec2 c, vec2 f) { float n = qh(c), k = qh(c + 7.0), s = 0.5; vec3 a = n < 0.2 ? vec3(0.40, 0.36, 0.29) : n < 0.38 ? vec3(0.125, 0.165, 0.215) : n < 0.52 ? vec3(0.21, 0.215, 0.145) : n < 0.66 ? vec3(0.29, 0.20, 0.135) : n < 0.80 ? vec3(0.30, 0.29, 0.27) : n < 0.92 ? vec3(0.36, 0.265, 0.135) : vec3(0.20, 0.145, 0.165); vec3 b = mix(a * 1.7, vec3(0.45, 0.41, 0.33), 0.35); vec2 g = fract(f * 14.0) - 0.5;
        if (k < 0.25) s = smoothstep(0.30, 0.22, length(g)); else if (k < 0.45) s = smoothstep(0.08, 0.14, abs(g.x)); else if (k < 0.62) s = 0.5 * step(0.0, g.x) + 0.5 * step(0.0, g.y); else s = 0.12; float far = smoothstep(0.3, 1.0, fwidth(f.x) * 14.0); return mix(a, b, mix(s, 0.4, far) * 0.55); }`)
      .replace('#include <map_fragment>', `{ ${own ? `vec2 q = spread(vL) / 0.17 + 40.0, c = floor(q), f = fract(q); float seam = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y)); diffuseColor.rgb = cloth(c, f) * (1.0 - 0.45 * smoothstep(0.05, 0.0, seam)) * (0.80 + 0.3 * n3(vL * 90.0)) * 0.92;` : 'float t = n3(vL * 240.0); vec2 q = spread(vL); float line = smoothstep(0.012, 0.008, abs(abs(q.y + 0.70) - 0.05)); diffuseColor.rgb = mix(vec3(0.20, 0.165, 0.12), vec3(0.36, 0.31, 0.23), line) * (0.7 + 0.55 * t);'} }`); if (own) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_maps>', `{ vec2 f = fract(spread(vL) / 0.17 + 40.0) - 0.5; vec2 k = pow(abs(f) * 2.0, vec2(5.0)) * sign(f); vec3 wn = vec3(k.y, 0.0, k.x); normal = normalize(normal + 0.55 * (viewMatrix * vec4(wn, 0.0)).xyz + 0.16 * (n3(vL * 46.0) - 0.5)); }`); };
    m.customProgramCacheKey = () => 'quilt' + own; return m; };
  bed.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const n = (m.material as THREE.Material).name; if (/duvet/.test(n)) m.material = quilt(true); else if (/throw/.test(n)) m.material = quilt(false); });
}
