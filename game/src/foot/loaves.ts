import * as THREE from 'three';
import type { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { thingSet } from './cloths';
import { also } from './weigh';
/* The bakery's bread: five real-looking loaves (tools/game/things: a picture made 3D, then made light), each lying where a plain one was baked into
   the room. Every loaf keeps the light its place had: a colour, how it changes to each side, and from its foot to its top. */
export interface Lie { kind: string; at: number[]; /** long, high, wide */ size: number[]; along: string; light: number[]; /** turned by hand, radians */ yaw?: number; /** leaning: a turn after the yaw */ lean?: number[] }
const LOD = ['near', 'mid', 'far'], AT = [1.9, 5.5];
const dice = (i: number, k: number) => { const q = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return q - Math.floor(q); };
/** the old loaves, and what they lay in, are left out of the room's one big piece */
export function without(m: THREE.Mesh, boxes: { lo: number[]; hi: number[] }[], s: (x: number) => number, w: (z: number) => number) {
  const p = m.geometry.getAttribute('position'), I = m.geometry.index!, of = new Int16Array(p.count).fill(-1), v = new THREE.Vector3(), keep: number[] = []; m.updateWorldMatrix(true, false);
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); const a = [s(v.x), v.y, w(v.z)]; of[i] = boxes.findIndex((b) => a[0] > b.lo[0] && a[0] < b.hi[0] && a[1] > b.lo[1] && a[1] < b.hi[1] && a[2] > b.lo[2] && a[2] < b.hi[2]); }
  for (let i = 0; i < I.count; i += 3) { const a = I.getX(i), b = I.getX(i + 1), c = I.getX(i + 2); if (of[a] < 0 || of[b] < 0 || of[c] < 0) keep.push(a, b, c); } m.geometry.setIndex(keep); return I.count / 3 - keep.length / 3;
}
export const boxOf = (l: Lie) => { const e = 0.003, x = (l.along === 's' ? l.size[0] : l.size[2]) / 2 + e, z = (l.along === 's' ? l.size[2] : l.size[0]) / 2 + e; return { lo: [l.at[0] - x, l.at[1] - 0.001, l.at[2] - z], hi: [l.at[0] + x, l.at[1] + l.size[1] + e, l.at[2] + z] }; };
function crust(col: THREE.Texture, nor: THREE.Texture, gain: { value: number }, tint: { value: THREE.Color }, baked: boolean): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ map: col, normalMap: nor, roughness: 0.78 }); m.name = 'bread';
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uGain: gain, uTint: tint });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 la, lb, lc, ld; varying vec3 vL0, vLx, vLy, vLz; varying float vOwn;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvec3 lh = vec3(lc.w, ld.xy); vL0 = la.xyz + lh * clamp(position.y / 0.13, 0.0, 1.0); vLx = vec3(la.w, lb.xy); vLy = vec3(lb.zw, lc.x); vLz = vec3(lc.yz, ld.z); vOwn = ld.w; vL0 *= 0.45 + 0.55 * smoothstep(0.0, 0.03, position.y); // the last bit above the board hardly sees the room');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vL0, vLx, vLy, vLz; varying float vOwn; uniform float uGain; uniform vec3 uTint;')
      .replace('#include <map_fragment>', '#include <map_fragment>\n' + (baked ? 'diffuseColor.rgb *= mix(vec3(0.80, 0.74, 0.68), vec3(1.10, 1.08, 1.05), vOwn); // some baked darker' : ''))
      .replace('#include <lights_fragment_maps>', `{ vec3 wn = inverseTransformDirection(normal, viewMatrix), bk = max(vL0 + vLx * wn.x + vLy * wn.y + vLz * wn.z, 0.12 * vL0) * uGain * uTint; irradiance += bk * PI;
        #if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)
          radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness) * min(1.0, dot(bk, vec3(0.5)));
        #endif
      }`);
  };
  m.customProgramCacheKey = () => 'loaves' + baked; return m;
}
function mirrored(g: THREE.BufferGeometry): THREE.BufferGeometry {
  const q = new THREE.BufferGeometry(), I = Array.from(g.index!.array); for (let i = 0; i < I.length; i += 3) [I[i + 1], I[i + 2]] = [I[i + 2], I[i + 1]]; q.setIndex(I); q.setAttribute('uv', g.getAttribute('uv'));
  for (const k of ['position', 'normal']) { const a = g.getAttribute(k), n = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { n[i * 3] = -a.getX(i); n[i * 3 + 1] = a.getY(i); n[i * 3 + 2] = a.getZ(i); } q.setAttribute(k, new THREE.BufferAttribute(n, 3)); } return q;
}
/** things of one packed set, each lying in its place with that place's light */
export async function loaves(name: string, list: Lie[], kt: KTX2Loader, gain: { value: number }, tint: { value: THREE.Color }, place: (l: number[]) => THREE.Vector3): Promise<THREE.Group> {
  const { geo, col, nor } = await thingSet(name, kt), mat = crust(col, nor, gain, tint, name === 'breads'), root = new THREE.Group(); root.name = 'loaves';
  const all = list.map((l, i) => { const G = geo.get(l.kind + '_near')!; G.computeBoundingBox(); const b = G.boundingBox!.getSize(new THREE.Vector3()), /* as long as its place, and its other two not pulled out of shape */ k = l.size[0] / b.x, lim = (q: number) => Math.min(1.1, Math.max(0.9, q)), sc = new THREE.Vector3(k, k * lim(l.size[1] / (b.y * k)), k * lim(l.size[2] / (b.z * k))), /* on the shelves no two alike: some mirrored, some a little smaller or flatter */ own = l.yaw === undefined && l.at[2] > 10, half = dice(i, 1) < 0.5 ? Math.PI : 0, yaw = l.yaw ?? (l.along === 's' ? 0 : Math.PI / 2) + half + (l.kind === 'round' ? dice(i, 2) * 6.28 : (dice(i, 2) - 0.5) * 0.10), q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw); if (own) { const g = 0.93 + 0.07 * dice(i, 4); sc.multiply(new THREE.Vector3(g, g * (0.92 + 0.14 * dice(i, 5)), 0.93 + 0.06 * dice(i, 6))); } if (l.lean) q.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...l.lean as [number, number, number])));
    return { kind: l.kind + (own && dice(i, 7) < 0.5 ? '!' : ''), p: place(l.at), m: new THREE.Matrix4().compose(place(l.at), q, sc), l: [...l.light, dice(i, 3)] }; });
  const sets = [...new Set(all.map((a) => a.kind))].flatMap((kind) => LOD.map((lod, n) => { const turned = kind.endsWith('!'), src = turned ? mirrored(geo.get(`${kind.slice(0, -1)}_${lod}`)!) : geo.get(`${kind}_${lod}`)!, mine = all.filter((a) => a.kind === kind), q = new THREE.BufferGeometry(); q.setIndex(src.index); for (const k of ['position', 'normal', 'uv']) q.setAttribute(k, src.getAttribute(k)); const at = ['la', 'lb', 'lc', 'ld'].map((k) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(mine.length * 4), 4); q.setAttribute(k, a); return a; }); const o = new THREE.InstancedMesh(q, mat, mine.length); o.name = `${kind}_${lod}`; o.count = 0; o.receiveShadow = true; /* their shadows lie in the baked light */ o.frustumCulled = false; root.add(o); return { o, at, mine, n }; }));
  const was = new THREE.Vector3(1e9, 0, 0); also.push((eye) => {
    if (was.distanceToSquared(eye) < 0.01) return; was.copy(eye);
    for (const s of sets) { let c = 0; for (const a of s.mine) { const d = a.p.distanceTo(eye), n = d < AT[0] ? 0 : d < AT[1] ? 1 : d < 16 ? 2 : 3; if (n !== s.n) continue; s.o.setMatrixAt(c, a.m); /* la xyz constant, w and lb xy along x, lb zw and lc x along y, lc yz and ld z along z, lc w and ld xy by height */ const L = a.l; s.at[0].setXYZW(c, L[0], L[1], L[2], L[3]); s.at[1].setXYZW(c, L[4], L[5], L[6], L[7]); s.at[2].setXYZW(c, L[8], L[9], L[10], L[12]); s.at[3].setXYZW(c, L[13], L[14], L[11], L[15]); c++; } s.o.count = c; s.o.visible = c > 0; s.o.instanceMatrix.needsUpdate = true; for (const a of s.at) a.needsUpdate = true; }
  }); return root;
}
/** the loaf he gives you: the same real one, as large as the plain one his hands were fitted to (25 cm by 23.6 cm, 12.6 cm high), lit by whatever place it is carried to */
export async function realLoaf(kt: KTX2Loader): Promise<THREE.Mesh> {
  const s = await thingSet('breads', kt), g = s.geo.get('round_near')!.clone(); g.computeBoundingBox(); const b = g.boundingBox!.getSize(new THREE.Vector3()); g.scale(0.25 / b.x, 0.126 / b.y, 0.236 / b.z); { /* its foot is drawn in as far as the paper round it is */ const p = g.getAttribute('position') as THREE.BufferAttribute; for (let i = 0; i < p.count; i++) { const y = p.getY(i); if (y > 0.034) continue; const a = p.getX(i) / 0.125, c = p.getZ(i) / 0.118, k = Math.hypot(a, c), lim = 0.985 * Math.sqrt(Math.max(0.02, 1 - ((0.034 - y) / 0.036) ** 2)); if (k > lim) p.setXYZ(i, p.getX(i) * lim / k, y, p.getZ(i) * lim / k); } } g.computeBoundingSphere(); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: s.col, normalMap: s.nor, roughness: 0.78 })); m.material.name = 'bread'; return m;
}
