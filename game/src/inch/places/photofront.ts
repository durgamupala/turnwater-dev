import * as THREE from 'three';
import { carve, type Block } from './knife';
import { DOORS } from '../things/doors';
const EDGE = 0.31;
import { Walls } from './walls';
/* The front of house s4, made from photographs of real old houses (CC0): its stone, its shutters and its plaster are what the camera saw, on a solid shape with real depth.
   It lies in the shade all morning, so its light is one picture of shade worked out beforehand (tools/game/inch_places/photofront). */
const X0 = 45.6, X1 = 53.2, FACE = -6.74, TOP = 9.6;
/** the other houses out of the same sheet: where they stand, and which blocks of the old front go (x from, to, y from, to) */
const MORE: Record<string, { x: [number, number]; top: number; out: [number, number, number, number][] }> = {
  s2: { x: [16.3, 27], top: 9.45, out: [[16.42, 26.77, 3.72, 9.45]] },
  s3: { x: [31.2, 38.6], top: 9.72, out: [[31.32, 36.53, 0.14, 3.42], [38.33, 38.37, 0.14, 3.42], [31.32, 38.37, 3.42, 9.72]] },
  s5: { x: [53.2, 60.4], top: 6.74, out: [[53.32, 60.17, 3.8, 6.74]] },
  s6: { x: [64.4, 73.6], top: 9.6, out: [[64.52, 71.46, 0.14, 3.48], [64.52, 73.37, 3.48, 9.6]] },
};
/** the houses with a front made from photos. ?plain = none of them, ?plain=s2,s6 = these two as they were */
const old = new URLSearchParams(location.search).get('plain'), ON = ['s4', ...Object.keys(MORE)].filter((h) => old === null || old !== '' && !old.split(',').includes(h));
export function clearFront(m: THREE.Mesh) {
  if (ON.includes('s4')) clearS4(m);
  const cut: Block[] = [], ends: Block[] = []; for (const h of ON) if (MORE[h]) { const q = MORE[h], [a, b] = q.x, lo = Math.min(...q.out.map((o) => o[2])); for (const [x0, x1, y0, y1] of q.out) cut.push({ lo: [x0, y0, -7.35], hi: [x1, y1, -6.2] }); /* beside the pipes only the wall goes */ cut.push({ lo: [a + 0.01, lo, -6.98], hi: [a + 0.12, q.top, -6.62] }, { lo: [b - 0.23, lo, -6.98], hi: [b - 0.01, q.top, -6.62] }); ends.push({ lo: [a - 0.005, lo - 0.1, -7.35], hi: [a + 0.13, q.top - 0.05, -6.3] }, { lo: [b - 0.24, lo - 0.1, -7.35], hi: [b - 0.005, q.top - 0.05, -6.3] }); }
  if (cut.length) { carve(m, cut); drop(m, 18, ends); }
  carve(m, DOORS.filter((d) => d.shop).map((d) => ({ lo: [d.span[0] + EDGE, 0.3, d.side > 0 ? 6.2 : -7.35], hi: [d.span[1] - EDGE, 3.4, d.side > 0 ? 7.35 : -6.2] })), 18); /* corner stones of the wall behind a shop front stood through its painted pillars */
  compact(m.geometry);
}
/** takes the old front out, before the piece is parted into houses. Its doorway, roof, cornice and pipes stay */
function clearS4(m: THREE.Mesh) { const B = (x0: number, x1: number, y0: number, y1 = TOP, z1 = -6.2): Block => ({ lo: [x0, y0, -7.35], hi: [x1, y1, z1] }); carve(m, [B(X0 + 0.12, 48.68, 0.14, 3.2), B(50.128, X1 - 0.23, 0.14, 3.2), B(X0 + 0.12, 48.3, 3.2, 3.72), B(50.5, X1 - 0.23, 3.2, 3.72), B(X0 + 0.12, X1 - 0.23, 3.72), /* the old band beside the hood of the door */ B(48.3, 48.56, 3.2, 3.72), B(50.24, 50.5, 3.2, 3.72), B(48.56, 48.72, 0.14, 3.72, -6.7), B(50.08, 50.24, 0.14, 3.72, -6.7), /* beside the pipes only the wall goes */ B(X0 + 0.01, X0 + 0.12, 0.14, TOP, -6.65), B(X1 - 0.23, X1 - 0.01, 0.14, TOP, -6.65)]); 
  drop(m, 18, [B(X0 - 0.005, X0 + 0.13, 3.15, 3.82, -6.3), B(X0 - 0.005, X0 + 0.13, 6.4, 6.9, -6.3), B(X1 - 0.24, X1 - 0.005, 3.15, 3.82, -6.3), B(X1 - 0.24, X1 - 0.005, 6.4, 6.9, -6.3)]); /* the ends of the stone bands behind the pipes */
  /* the band under the hood and the sides of the posts wore the old plaster: they are the same stone as the posts */ m.updateMatrixWorld(true); const P = m.geometry.getAttribute('position'), L = m.geometry.getAttribute('_layer'), v = new THREE.Vector3(); for (let i = 0; i < P.count; i++) { const l = L.getX(i); if (l !== 2 && l !== 3 && l !== 5) continue; v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld); if (v.x > 48.5 && v.x < 50.3 && v.y > 0.1 && v.y < 3.75 && v.z > -6.76 && v.z < -6.4) L.setX(i, 17); } L.needsUpdate = true; }
/** leaves out the faces of one picture whose middle lies in a block; the pipes in front of them stay */
function drop(m: THREE.Mesh, layer: number, blocks: Block[]) { const g = m.geometry, I = g.index!, P = g.getAttribute('position'), L = g.getAttribute('_layer'), v = new THREE.Vector3(), c = new THREE.Vector3(); m.updateMatrixWorld(true); for (let i = 0; i < I.count; i += 3) { if (L.getX(I.getX(i)) !== layer) continue; c.set(0, 0, 0); for (let j = 0; j < 3; j++) c.add(v.fromBufferAttribute(P, I.getX(i + j)).applyMatrix4(m.matrixWorld)); c.divideScalar(3); if (blocks.some((b) => c.x > b.lo[0] && c.x < b.hi[0] && c.y > b.lo[1] && c.y < b.hi[1] && c.z > b.lo[2] && c.z < b.hi[2])) { I.setX(i + 1, I.getX(i)); I.setX(i + 2, I.getX(i)); } } I.needsUpdate = true; }
export async function photoFronts(W: Walls): Promise<THREE.Object3D> {
  const all = new THREE.Group(); all.name = 'photo_fronts'; if (!ON.length) return all; const pic = (n: string) => W.ktx.loadAsync(`inch/photofront/${n}.ktx2`);
  const [map, grain, pane, ...own] = await Promise.all([pic('sheet'), pic('grain'), W.pane(0, 1, 0, 1, FACE, 1), ...ON.map(async (h) => { const [g, shade] = await Promise.all([W.gltf.loadAsync(`inch/photofront/${h === 's4' ? 'front' : h}.glb`), pic(h === 's4' ? 'shade' : `${h}_shade`)]); return { h, o: g.scene as THREE.Object3D, shade }; })]);
  map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8; grain.wrapS = grain.wrapT = THREE.RepeatWrapping; grain.anisotropy = 4; W.keep(map); W.keep(grain); const day = { value: new THREE.Color(0.56, 0.555, 0.545).multiplyScalar(1.25) /* the tints in the points go up to 1.25 */ };
  for (const { h, o, shade } of own) {
    shade.anisotropy = 2; W.keep(shade); const m = W.keep(new THREE.MeshBasicMaterial({ map, vertexColors: true })); o.position.set(h === 's4' ? X0 : MORE[h].x[0], 0, h === 's4' ? FACE : -6.69); o.name = `photo_front_${h}`; m.customProgramCacheKey = () => 'photo_front';
    m.onBeforeCompile = (s) => { s.uniforms.tShade = { value: shade }; s.uniforms.tGrain = { value: grain }; s.uniforms.uDay = day;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv1; varying vec2 vS; varying vec3 vAt, vN;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvS = uv1; vAt = position; vN = normal;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tShade, tGrain; uniform vec3 uDay; varying vec2 vS; varying vec3 vAt, vN;').replace('#include <map_fragment>', `#include <map_fragment>
{ float s = texture2D(tShade, vS).r; vec2 q = abs(vN.x) > 0.7 ? vAt.zy : abs(vN.y) > 0.7 ? vAt.xz : vAt.xy; float a = texture2D(tGrain, q * 2.0).r - 0.5, b = texture2D(tGrain, q * 0.61 + 0.3).r - 0.5; diffuseColor.rgb *= (1.0 + 0.34 * a + 0.22 * b) * s * s * uDay; }`); };
    o.traverse((q) => { const k = q as THREE.Mesh; if (!k.isMesh) return; small(k.geometry); W.keep(k.geometry); k.castShadow = k.receiveShadow = false; k.material = k.name.includes('glass') ? pane.material : m; }); all.add(o);
  } return all;
}
/** the same corners in less memory: directions in bytes, places in the pictures in 16 bits */
function small(g: THREE.BufferGeometry) {
  const n = g.getAttribute('normal'); if (n) { const a = new Int8Array(n.count * 4); for (let i = 0; i < n.count; i++) a.set([n.getX(i) * 127, n.getY(i) * 127, n.getZ(i) * 127, 0].map(Math.round), i * 4); g.setAttribute('normal', new THREE.BufferAttribute(a, 4, true)); }
  for (const k of ['uv', 'uv1']) { const t = g.getAttribute(k); if (!t) continue; const a = new Uint16Array(t.count * 2); for (let i = 0; i < t.count; i++) a.set([Math.round(Math.min(Math.max(t.getX(i), 0), 1) * 65535), Math.round(Math.min(Math.max(t.getY(i), 0), 1) * 65535)], i * 2); g.setAttribute(k, new THREE.BufferAttribute(a, 2, true)); }
  const c = g.getAttribute('color'); if (c && !(c.array instanceof Uint8Array)) { const a = new Uint8Array(c.count * 4); for (let i = 0; i < c.count; i++) a.set([c.getX(i), c.getY(i), c.getZ(i), 1].map((q) => Math.round(q * 255)), i * 4); g.setAttribute('color', new THREE.BufferAttribute(a, 4, true)); }
}
/** throws out the corners that no triangle asks for any more */
function compact(g: THREE.BufferGeometry) {
  const I = g.index!, n = g.getAttribute('position').count, at = new Int32Array(n).fill(-1), from: number[] = []; for (let i = 0; i < I.count; i++) { const k = I.getX(i); if (at[k] < 0) { at[k] = from.length; from.push(k); } I.setX(i, at[k]); }
  if (from.length <= 65535 && I.array instanceof Uint32Array) g.setIndex(new THREE.BufferAttribute(new Uint16Array(I.array), 1));
  for (const [name, a] of Object.entries(g.attributes)) { const s = a as THREE.BufferAttribute | THREE.InterleavedBufferAttribute, d = (s as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute ? (s as THREE.InterleavedBufferAttribute).data : null, arr = d ? d.array : s.array, step = d ? d.stride : s.itemSize, off = d ? (s as THREE.InterleavedBufferAttribute).offset : 0, w = d ? step : s.itemSize; const out = new (arr.constructor as Float32ArrayConstructor)(from.length * w); from.forEach((k, i) => { for (let c = 0; c < s.itemSize; c++) out[i * w + c] = arr[k * step + off + c]; }); g.setAttribute(name, w === s.itemSize ? new THREE.BufferAttribute(out, w, s.normalized) : new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(out, w), s.itemSize, 0, s.normalized)); }
}
