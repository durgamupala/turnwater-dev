import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { thingSet } from './cloths';
import { also } from './weigh';
/* The bakery's bread: five real-looking loaves (tools/game/things: a picture made 3D, then made light), each lying where a plain one was baked into
   the room. Every loaf keeps the light its place had: a colour, how it changes to each side, and from its foot to its top. */
export interface Lie { kind: string; at: number[]; /** long, high, wide */ size: number[]; along: string; light: number[]; /** turned by hand, radians */ yaw?: number; /** leaning: a turn after the yaw */ lean?: number[]; /** lies exactly so (a quaternion), instead of yaw and lean */ turn?: number[]; /** never finer than this: 1 = mid */ least?: number; /** where it lies now (tools/game/real_street/shelf.py); its old place still says what is cut out of the room */ now?: { at: number[]; size: number[]; yaw: number; side?: number }; sold?: number; /** a tin loaf laid on its side */ side?: number }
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
  const m = new THREE.MeshStandardMaterial({ map: col, normalMap: nor, normalScale: new THREE.Vector2(1, -1), /* pictures count from the top */ roughness: 0.78 }); m.name = 'bread';
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uGain: gain, uTint: tint });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 la, lb, lc, ld; varying vec3 vL0, vLx, vLy, vLz; varying float vOwn;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvec3 lh = vec3(lc.w, ld.xy); vL0 = la.xyz + lh * clamp(position.y / 0.13, 0.0, 1.0); vLx = vec3(la.w, lb.xy); vLy = vec3(lb.zw, lc.x); vLz = vec3(lc.yz, ld.z); vOwn = ld.w; vL0 *= 0.45 + 0.55 * smoothstep(0.0, 0.03, position.y); // the last bit above the board hardly sees the room');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vL0, vLx, vLy, vLz; varying float vOwn; uniform float uGain; uniform vec3 uTint;')
      .replace('#include <map_fragment>', '#include <map_fragment>\n' + (baked ? 'diffuseColor.rgb *= mix(vec3(0.62, 0.55, 0.48), vec3(1.16, 1.15, 1.12), vOwn); // some baked darker\ndiffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1))), diffuseColor.rgb, 0.80) * 0.88; // crust is brown, not orange' : ''))
      .replace('#include <lights_fragment_maps>', `{ vec3 wn = inverseTransformDirection(normal, viewMatrix), bk = max(vL0 + vLx * wn.x + vLy * wn.y + vLz * wn.z, 0.12 * vL0) * uGain * uTint; irradiance += bk * PI;
        #if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)
          radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness) * min(1.0, dot(bk, vec3(0.5)));
        #endif
      }`);
  };
  m.customProgramCacheKey = () => 'loaves3' + baked; return m;
}
function mirrored(g: THREE.BufferGeometry): THREE.BufferGeometry {
  const q = new THREE.BufferGeometry(), I = Array.from(g.index!.array); for (let i = 0; i < I.length; i += 3) [I[i + 1], I[i + 2]] = [I[i + 2], I[i + 1]]; q.setIndex(I); q.setAttribute('uv', g.getAttribute('uv'));
  for (const k of ['position', 'normal']) { const a = g.getAttribute(k), n = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { n[i * 3] = -a.getX(i); n[i * 3 + 1] = a.getY(i); n[i * 3 + 2] = a.getZ(i); } q.setAttribute(k, new THREE.BufferAttribute(n, 3)); } return q;
}
/** things of one packed set, each lying in its place with that place's light */
export async function loaves(name: string, list: Lie[], kt: KTX2Loader, gain: { value: number }, tint: { value: THREE.Color }, place: (l: number[]) => THREE.Vector3): Promise<THREE.Group> {
  const { geo, col, nor } = await thingSet(name, kt), mat = crust(col, nor, gain, tint, name === 'breads' || name === 'given'), root = new THREE.Group(); root.name = 'loaves';
  const all = list.map((l, i) => { const G = geo.get(l.kind + '_near')!; G.computeBoundingBox(); const b = G.boundingBox!.getSize(new THREE.Vector3()), /* as long as its place, and its other two not pulled out of shape */ k = l.size[0] / b.x, lim = (q: number) => Math.min(1.1, Math.max(0.9, q)), sc = new THREE.Vector3(k, k * lim(l.size[1] / (b.y * k)), k * lim(l.size[2] / (b.z * k))), /* on the shelves no two alike: some mirrored, some a little smaller or flatter */ own = l.at[2] > 10.3 && l.at[2] < 10.6 && l.turn === undefined && l.kind !== 'basket', half = dice(i, 1) < 0.5 ? Math.PI : 0, yaw = l.yaw ?? (l.along === 's' ? 0 : Math.PI / 2) + half + (l.kind === 'round' ? dice(i, 2) * 6.28 : (dice(i, 2) - 0.5) * 0.10), q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw); if (own && l.yaw === undefined) { const g = 0.93 + 0.07 * dice(i, 4); sc.multiply(new THREE.Vector3(g, g * (0.92 + 0.14 * dice(i, 5)), 0.93 + 0.06 * dice(i, 6))); } if (l.turn) q.fromArray(l.turn); const lie = place(l.at); if (l.side) { /* on its side: its height lies across, its flank on the board */ q.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2)); lie.add(new THREE.Vector3(0, b.z * sc.z / 2, -b.y * sc.y / 2).applyAxisAngle(new THREE.Vector3(0, 1, 0), yaw)); } if (l.lean) q.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...l.lean as [number, number, number])));
    return { least: l.least ?? 0, kind: l.kind + (own && dice(i, 7) < 0.5 ? '!' : ''), p: place(l.at), m: new THREE.Matrix4().compose(lie, q, sc), l: [...l.light, dice(i, 3)] }; });
  const sets = [...new Set(all.map((a) => a.kind))].flatMap((kind) => LOD.map((lod, n) => { const turned = kind.endsWith('!'), src = turned ? mirrored(geo.get(`${kind.slice(0, -1)}_${lod}`)!) : geo.get(`${kind}_${lod}`)!, mine = all.filter((a) => a.kind === kind), q = new THREE.BufferGeometry(); q.setIndex(src.index); for (const k of ['position', 'normal', 'uv']) q.setAttribute(k, src.getAttribute(k)); const at = ['la', 'lb', 'lc', 'ld'].map((k) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(mine.length * 4), 4); q.setAttribute(k, a); return a; }); const o = new THREE.InstancedMesh(q, mat, mine.length); o.name = `${kind}_${lod}`; o.count = 0; o.receiveShadow = true; /* their shadows lie in the baked light */ o.frustumCulled = false; root.add(o); return { o, at, mine, n }; }));
  const was = new THREE.Vector3(1e9, 0, 0); also.push((eye) => {
    if (was.distanceToSquared(eye) < 0.01) return; was.copy(eye);
    for (const s of sets) { let c = 0; for (const a of s.mine) { const d = a.p.distanceTo(eye), n = Math.max(a.least, d < AT[0] ? 0 : d < AT[1] ? 1 : d < 16 ? 2 : 3); if (n !== s.n) continue; s.o.setMatrixAt(c, a.m); /* la xyz constant, w and lb xy along x, lb zw and lc x along y, lc yz and ld z along z, lc w and ld xy by height */ const L = a.l; s.at[0].setXYZW(c, L[0], L[1], L[2], L[3]); s.at[1].setXYZW(c, L[4], L[5], L[6], L[7]); s.at[2].setXYZW(c, L[8], L[9], L[10], L[12]); s.at[3].setXYZW(c, L[13], L[14], L[11], L[15]); c++; } s.o.count = c; s.o.visible = c > 0; s.o.instanceMatrix.needsUpdate = true; for (const a of s.at) a.needsUpdate = true; }
  }); return root;
}
/** the loaf he gives you (tools/game/things/overhead.py: a photograph from straight above, its depth, a measured outline), as large as the plain one his hands were fitted to
   (25 cm by 23.6 cm, 12.6 cm high), lit by whatever place it is carried to. Its paper (wrap.py) is a stiff sheet that fell over the turned loaf and folded itself, with the creases of a crumpled one */
export async function realLoaf(kt: KTX2Loader): Promise<THREE.Mesh> {
  const [s, wrap] = await Promise.all([thingSet('given', kt), wrapping()]), g = s.geo.get('given_near')!, look = { map: s.col, normalMap: s.nor, normalScale: new THREE.Vector2(1, -1) }; g.computeBoundingSphere();
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ ...look, color: new THREE.Color(0.80, 0.78, 0.74), roughness: 0.82 })), p = new THREE.MeshStandardMaterial({ ...look, roughness: 0.90, vertexColors: true, side: THREE.DoubleSide }); m.material.userData.calm = true; /* no taming of colours on a crust: it takes brown for the kite's red and made it blue-grey */ for (const q of [m.material, p]) { q.onBeforeCompile = (f) => { f.fragmentShader = f.fragmentShader.replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n#if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)\nradiance *= 0.12; // bread and paper are dull: they do not mirror a blue sky\n#endif'); }; q.customProgramCacheKey = () => 'dull'; } m.material.name = 'bread'; p.name = 'kraft'; m.userData.wrap = wrap; { /* the baker's folded towel, darker towards the wood */ const t = s.geo.get('towel_near')!.clone().translate(0.008, 0, 0.035), P = t.getAttribute('position'), c = new Float32Array(P.count * 3); for (let i = 0; i < P.count; i++) c.fill(0.5 + 0.5 * Math.min(1, P.getY(i) / 0.007), i * 3, i * 3 + 3); t.setAttribute('color', new THREE.BufferAttribute(c, 3)); m.userData.towel = t; } m.userData.kraft = p; return m;
}
/** the sheet's shape; darker where it is close to the counter */
async function wrapping(): Promise<THREE.BufferGeometry> {
  const f = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('foot/things/wrap.glb'); let m!: THREE.Mesh; f.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh) m = o as THREE.Mesh; }); m.updateWorldMatrix(true, false); const P = m.geometry.getAttribute('position'), N = m.geometry.getAttribute('normal'), a = new Float32Array(P.count * 3), n = new Float32Array(P.count * 3), c = new Float32Array(P.count * 3), v = new THREE.Vector3(), g = new THREE.BufferGeometry();
  for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld).toArray(a, i * 3); { const k = Math.min(1, v.y / 0.06); c.fill(0.16 + 0.84 * Math.pow(k, 0.7), i * 3, i * 3 + 3); }; v.fromBufferAttribute(N, i).transformDirection(m.matrixWorld).toArray(n, i * 3); }
  g.setIndex(m.geometry.index); g.setAttribute('uv', m.geometry.getAttribute('uv')); g.setAttribute('position', new THREE.BufferAttribute(a, 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 3)); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeBoundingSphere(); return g;
}
