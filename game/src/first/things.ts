import * as THREE from 'three';
import { worn } from './worn';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { airOn } from '../next/cine';
/* What this mission adds to the town, built as it is made: boards, beams, stones and iron, each a solid body with its true size in metres. */
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
type G = THREE.BufferGeometry;
export const rand = (s: number) => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) ^ Math.imul(s ^ (s >>> 13), 3266489917)), ((s ^= s >>> 16) >>> 0) / 4294967296);
/** a colour for the whole shape, kept in its corners */
export function tone(g: G, c: THREE.ColorRepresentation, k = 1): G { const q = g.index ? g.toNonIndexed() : g, C = new THREE.Color(c).multiplyScalar(k), n = q.getAttribute('position').count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) a.set([C.r, C.g, C.b], i * 3); q.setAttribute('color', new THREE.BufferAttribute(a, 3)); for (const name of Object.keys(q.attributes)) if (!['position', 'normal', 'uv', 'color'].includes(name)) q.deleteAttribute(name); return q; }
/** a box whose picture has the same size on every side: `m` metres a tile; the grain runs along its longest side */
export function block(w: number, h: number, d: number, m = 1, seed = 0, /** stone: its courses lie flat */ level = false): G {
  const g = new THREE.BoxGeometry(w, h, d).toNonIndexed(), p = g.getAttribute('position'), n = g.getAttribute('normal'), u = g.getAttribute('uv') as THREE.BufferAttribute, o = seed * 0.37, long = level ? 1 : w >= h && w >= d ? 0 : h >= d ? 1 : 2;
  for (let i = 0; i < p.count; i++) { const q = [p.getX(i), p.getY(i), p.getZ(i)], ax = Math.abs(n.getX(i)) > 0.5 ? 0 : Math.abs(n.getY(i)) > 0.5 ? 1 : 2, rest = [0, 1, 2].filter((k) => k !== ax), l = rest.includes(long) ? long : rest[1], s = rest.find((k) => k !== l)!; u.setXY(i, q[s] / m + o, q[l] / m + o * 1.7); }
  return g;
}
export const put = (g: G, x: number, y: number, z: number, rx = 0, ry = 0, rz = 0): G => g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, ry, rz)).setPosition(x, y, z));
export const rod = (a: THREE.Vector3, b: THREE.Vector3, r0: number, r1 = r0, n = 10): G => { const d = b.clone().sub(a), g = new THREE.CylinderGeometry(r1, r0, d.length(), n).toNonIndexed(); g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.normalize())); const m = a.clone().add(b).multiplyScalar(0.5); return g.translate(m.x, m.y, m.z); };
export const one = (l: G[]) => mergeGeometries(l.map((g) => (g.index ? g.toNonIndexed() : g)))!;

/** the four stuffs, from real photographs */
export class Stuff {
  cut!: THREE.MeshStandardMaterial; wood!: THREE.MeshStandardMaterial; stone!: THREE.MeshStandardMaterial; iron = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.55 }); flat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9 });
  mud!: THREE.Texture; grass!: THREE.Texture;
  async load(tl: THREE.TextureLoader) {
    const get = async (f: string, srgb = true) => { const t = await tl.loadAsync(f); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
    const [w, wn, s, m, g, c, cn] = await Promise.all([get('tex/pbr/rough_wood_d.webp'), get('tex/pbr/rough_wood_n.webp', false), get('foot/masonry.webp'), get('tex/pbr/brown_mud_02_d_scan.webp'), get('tex/pbr/leafy_grass_d_scan.webp'), get('foot/ashlar.webp'), get('foot/ashlar_n.webp', false)]); this.cut = new THREE.MeshStandardMaterial({ map: c, normalMap: cn, normalScale: new THREE.Vector2(0.9, 0.9), vertexColors: true, roughness: 0.93 });
    this.wood = new THREE.MeshStandardMaterial({ map: w, normalMap: wn, vertexColors: true, roughness: 0.92 }); this.stone = new THREE.MeshStandardMaterial({ map: s, vertexColors: true, roughness: 0.95 }); this.mud = m; this.grass = g;
    worn(this.flat, 'things'); worn(this.iron, 'iron');
    for (const x of [this.wood, this.stone, this.cut, this.iron, this.flat]) { const o = new THREE.Mesh(new THREE.BufferGeometry(), x); airOn(o); }
  }
}
const WOOD = 0xe0d2bb, DARK = 0xb3a48f, STONE = new THREE.Color(0xb9b6ae).multiplyScalar(1.45).lerp(new THREE.Color(0.72, 0.66, 0.55), 0.25), IRON = 0x2b2f33;
export interface Made { wood: G[]; stone: G[]; iron: G[]; flat: G[]; /** dressed stones, each with a picture of its own */ cut?: G[] }
export const nothing = (): Made => ({ wood: [], stone: [], iron: [], flat: [] });
export function mesh(m: Made, S: Stuff, name: string): THREE.Group { const g = new THREE.Group(); g.name = name; for (const k of ['wood', 'stone', 'iron', 'flat', 'cut'] as const) if (m[k]?.length) { const o = new THREE.Mesh(one(m[k]!), S[k]); o.castShadow = o.receiveShadow = true; o.name = `${name}_${k}`; g.add(o); } return g; }

/** the timber walk behind the town wall: x0..x1, z0..z1, its boards at height y; steps lead down along the south side */
export function walk(m: Made, x0: number, x1: number, z0: number, z1: number, y: number, small = false, /** where its posts stand */ posts?: [number, number][]) {
  const r = rand(77), n = Math.round((z1 - z0) / 0.24); for (let i = 0; i < n; i++) m.wood.push(tone(put(block(x1 - x0 - r() * 0.05, 0.05, 0.225, 1.1, i), (x0 + x1) / 2 + (r() - 0.5) * 0.03, y - 0.025, z0 + (i + 0.5) * (z1 - z0) / n), WOOD, 0.75 + r() * 0.45));
  for (const x of [x0 + 0.12, x1 - 0.12]) { m.wood.push(tone(put(block(0.16, 0.2, z1 - z0, 1.1, x), x, y - 0.15, (z0 + z1) / 2), DARK)); for (let z = z0 + 0.15; z <= z1; z += Math.max(1.4, (z1 - z0 - 0.3) / 5)) if ((Math.abs(z) > 2.3 || x < x0 + 0.5 && Math.abs(z) > 2.05) && !(x < x0 + 0.5 && z > -3.75 && z < -2.25)) { m.wood.push(tone(put(block(0.17, y - 0.24, 0.17, 1.1, z), x, (y - 0.24) / 2, z), DARK)); posts?.push([x, z]); } }
  if (!small && x1 - x0 > 2) { for (const s of [-1, 1]) m.wood.push(tone(rod(V(x1 - 0.12, 0.5, s * 2.6), V(x1 - 0.12, y - 0.3, s * 4.3), 0.06), DARK)); /* beams from the wall to the posts */ for (let z = z0 + 0.4; z < z1; z += 1.05) m.wood.push(tone(put(block(x1 - x0, 0.16, 0.12, 1.1, z), (x0 + x1) / 2, y - 0.33, z), DARK, 0.9)); }
}
export const STEPS = (y: number) => Math.round(y / 0.3);
export function steps(m: Made, x: number, z0: number, z1: number, y: number, run = 0.36) { const n = STEPS(y), r = rand(5); for (let i = 0; i < n; i++) { const h = y * (1 - (i + 0.5) / n) + y / n / 2 - y / n * 0.0; m.wood.push(tone(put(block(run + 0.04, 0.05, z1 - z0, 1.1, i), x + (i + 0.5) * run, h - 0.025, (z0 + z1) / 2), WOOD, 0.8 + r() * 0.4)); } for (const z of [z0 + 0.05, z1 - 0.05]) { const a = V(x, y - 0.2, z), b = V(x + n * run, 0.02, z), d = b.clone().sub(a); m.wood.push(tone(put(block(d.length(), 0.24, 0.07, 1.1), (a.x + b.x) / 2, (a.y + b.y) / 2, z, 0, 0, Math.atan2(d.y, d.x)), DARK)); for (const k of [0.25, 0.6]) { const h = y * (1 - k) - 0.3; m.wood.push(tone(put(block(0.12, h, 0.12, 1.1), x + n * run * k, h / 2, z), DARK)); } } }

/** one dressed stone, its edges worn round, no two alike; every side shows one whole stone of the picture (lab/first/ashlar.py) */
export function dressed(w: number, h: number, d: number, seed: number, b = 0.022): G {
  const g = new THREE.BoxGeometry(w, h, d, 3, 3, 3).toNonIndexed(), P = g.getAttribute('position'), N = g.getAttribute('normal'), U = g.getAttribute('uv') as THREE.BufferAttribute, H = [w / 2, h / 2, d / 2], R = rand(Math.floor(seed * 977) + 5), tilt = [0, 1, 2, 3, 4, 5, 6, 7].map(() => [R() - 0.5, R() - 0.5, R() - 0.5].map((v) => v * b * 0.9)), pick = [0, 1, 2, 3, 4, 5].map(() => Math.floor(R() * 5.999));
  for (let i = 0; i < P.count; i++) { const q = [P.getX(i), P.getY(i), P.getZ(i)], ax = Math.abs(N.getX(i)) > 0.5 ? 0 : Math.abs(N.getY(i)) > 0.5 ? 1 : 2, side = ax * 2 + (q[ax] > 0 ? 1 : 0), at = q.map((v, k) => (Math.abs(v) > H[k] * 0.9 ? Math.sign(v) * H[k] : Math.sign(v) * (H[k] - b))), inn = at.map((v, k) => Math.max(-H[k] + b, Math.min(H[k] - b, v))), v = at.map((x, k) => x - inn[k]), l = Math.hypot(v[0], v[1], v[2]) || 1, n = v.map((x) => x / l), c = tilt[(q[0] > 0 ? 1 : 0) + (q[1] > 0 ? 2 : 0) + (q[2] > 0 ? 4 : 0)];
    P.setXYZ(i, inn[0] + n[0] * b + c[0], inn[1] + n[1] * b + c[1], inn[2] + n[2] * b + c[2]); N.setXYZ(i, n[0], n[1], n[2]); const [a, e] = ax === 0 ? [2, 1] : ax === 1 ? [0, 2] : [0, 1], [a1, e1] = ax === 1 && w < d ? [2, 0] : [a, e], k = pick[side], u = 0.5 + at[a1] / H[a1] * 0.47, t = 0.5 + at[e1] / H[e1] * 0.46; U.setXY(i, (k % 2 + u) / 2, 1 - (Math.floor(k / 2) + 1 - t) / 3); }
  return g;
}
export const LIME = 0xece5d6;
/** the head of the town wall: a course of stones, a sill slab in every gap, teeth with a sloping cap. `gaps` = where one looks out (z) */
export function wallHead(m: Made, z0: number, z1: number, gaps: (z: number) => boolean, pitch: number, from: number, open = 0.92, sill = 5.45, top = 6.12) {
  const r = rand(91), c = (m.cut ??= []), add = (g: G, x: number, y: number, z: number, k = 1) => c.push(tone(put(g, x, y, z), LIME, k * (0.78 + 0.3 * r()))); let n = 0; const X = -9.5, D = 1.06;
  for (let z = z0; z < z1 - 0.3; ) { const L = Math.min(z1 - z, 0.62 + r() * 0.5); for (const s of [-1, 1]) add(dressed(D / 2 - 0.004, 0.36, L - 0.008, ++n), X + s * D / 4, sill - 0.29, z + L / 2, s > 0 ? 1 : 0.92); z += L; }
  for (let z = from; z < z1 + pitch; z += pitch) { const a = Math.max(z0, z - open / 2), b = Math.min(z1, z + open / 2); if (b - a > 0.15 && gaps(z)) add(dressed(D + 0.05, 0.11, b - a - 0.006, ++n, 0.018), X, sill - 0.055, (a + b) / 2, 1.08); const t0 = Math.max(z0, z + open / 2), t1 = Math.min(z1, z + pitch - open / 2), L = t1 - t0, zc = (t0 + t1) / 2; if (L < 0.25) continue; const h = top - 0.1 - sill + 0.11;
    for (let j = 0; j < 2; j++) { const y = sill - 0.11 + h * (j + 0.5) / 2, cut = 0.5 + (j ? 0.1 : -0.1) * (r() < 0.5 ? 1 : -1); for (const [u0, u1] of [[0, cut], [cut, 1]]) add(dressed(D * (u1 - u0) - 0.006, h / 2 - 0.006, L - 0.004, ++n), X - D / 2 + D * (u0 + u1) / 2, y, zc); } add(dressed(D + 0.09, 0.1, L + 0.07, ++n, 0.03), X, top - 0.05, zc, 1.1); }
}
/** a stone wall along z with teeth on top, as the town's own */
export function rampart(m: Made, x: number, z0: number, z1: number, h: number, seed = 1) {
  const r = rand(seed), L = z1 - z0; m.stone.push(tone(put(block(1.05, h - 0.5, L, 3.2, 0, true), x, (h - 0.5) / 2 - 0.4, (z0 + z1) / 2), STONE, 0.9), tone(put(block(1.2, 0.12, L, 3.2, 0, true), x, h - 0.84, (z0 + z1) / 2), STONE, 1.1));
  for (let z = z0 + 0.6; z < z1 - 0.4; z += 1.55) m.stone.push(tone(put(block(1.05, 0.62, 0.85, 3.2, z, true), x, h - 0.5, z), STONE, 0.85 + r() * 0.2)); void nothing;
}
/** a round tower of the wall */
export function tower(m: Made, x: number, z: number, rad: number, h: number) {
  const g = new THREE.CylinderGeometry(rad, rad * 1.08, h, 28, 1, true).toNonIndexed(), u = g.getAttribute('uv') as THREE.BufferAttribute; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * Math.round(rad * 6.28 / 3.2), u.getY(i) * h / 3.2); m.stone.push(tone(put(g, x, h / 2, z), STONE, 0.95)); m.stone.push(tone(put(new THREE.CylinderGeometry(rad * 1.12, rad * 1.02, 0.35, 28).toNonIndexed(), x, h, z), STONE, 1.05));
  const n = Math.round(rad * 6.28 / 1.25); for (let i = 0; i < n; i++) { const a = i / n * 6.283; m.stone.push(tone(put(block(0.75, 0.75, 0.4, 3.2, i, true), x + Math.cos(a) * rad * 1.02, h + 0.5, z + Math.sin(a) * rad * 1.02, 0, Math.PI / 2 - a, 0), STONE, 0.9)); }
}
const ring = (R0: number, R1: number, w: number) => new THREE.LatheGeometry([[R0, -w], [R1, -w], [R1, w], [R0, w], [R0, -w]].map(([a, b]) => new THREE.Vector2(a, b)), 26).rotateX(Math.PI / 2).toNonIndexed();
/** a wheel whose axle runs along z */
export function wheel(m: Made, x: number, y: number, z: number, R: number) { m.wood.push(tone(ring(R * 0.84, R * 0.96, 0.035).translate(x, y, z), 0x6d6256), tone(new THREE.CylinderGeometry(0.08, 0.1, 0.22, 12).rotateX(Math.PI / 2).toNonIndexed().translate(x, y, z), 0x5c5247)); m.iron.push(tone(ring(R * 0.955, R, 0.038).translate(x, y, z), IRON)); for (let i = 0; i < 10; i++) { const a = i / 10 * 6.283; m.wood.push(tone(put(block(R * 0.8, 0.05, 0.035, 1), x + Math.cos(a) * R * 0.47, y + Math.sin(a) * R * 0.47, z, 0, 0, a), 0x74695c)); } }
/** a field gun of 1905. Its barrel looks along +x; it stands on the ground at 0 */
export function cannon(m: Made) {
  const L = (p: [number, number][]) => new THREE.LatheGeometry(p.map(([a, b]) => new THREE.Vector2(a, b)), 20).rotateZ(-Math.PI / 2).toNonIndexed(), up = 0.13, turn = new THREE.Matrix4().makeRotationZ(up).setPosition(0, 1.02, 0);
  m.iron.push(tone(L([[0.001, -0.62], [0.1, -0.62], [0.105, -0.3], [0.095, 0.1], [0.075, 0.15], [0.062, 1.5], [0.075, 1.52], [0.075, 1.6], [0.045, 1.6], [0.045, 1.45], [0.001, 1.45]]).applyMatrix4(turn), 0x3c423c), tone(put(block(1.1, 0.09, 0.15, 1), 0.2, -0.13, 0).applyMatrix4(turn), 0x33382f), tone(put(block(0.2, 0.24, 0.24, 1), -0.56, 0, 0).applyMatrix4(turn), 0x2a2e2a));
  /* the shield, with room for the barrel */ for (const [y, z, h, d] of [[1.38, 0, 0.42, 1.5], [0.86, 0.48, 0.64, 0.54], [0.86, -0.48, 0.64, 0.54]]) m.iron.push(tone(put(block(0.02, h, d, 1), 0.34, y, z, 0, 0, 0.12), 0x4a5148));
  m.iron.push(tone(rod(V(0.02, 0.62, -0.75), V(0.02, 0.62, 0.75), 0.045), IRON)); for (const s of [-1, 1]) { wheel(m, 0.02, 0.62, s * 0.78, 0.62); m.iron.push(tone(rod(V(0.05, 0.66, s * 0.18), V(-2.1, 0.1, s * 0.07), 0.06, 0.05), 0x3c423c)); } m.iron.push(tone(put(block(0.12, 0.34, 0.5, 1), -2.12, 0.1, 0, 0, 0, -0.4), 0x33382f), tone(rod(V(0.1, 0.7, 0), V(0.25, 1.05, 0), 0.05), IRON));
}
/** a ladder: it stands at 0 and reaches `h`; leaning is the caller's */
export function ladder(m: Made, h: number, /** its two poles go on so far over the last rung */ horn = 0) { /* they stand wide apart up there: between two poles half a metre apart nobody gets his shoulders through */ if (horn) for (const s of [-1, 1]) { m.wood.push(tone(rod(V(0, h - 0.95, s * 0.275), V(0, h - 0.1, s * 0.425), 0.029, 0.028, 12), 0xb59a6c)); m.wood.push(tone(rod(V(0, h - 0.12, s * 0.425), V(0, h + horn, s * 0.435), 0.028, 0.026, 12), 0xb59a6c)); } for (const s of [-1, 1]) m.wood.push(tone(put(block(0.07, h, 0.05, 1), 0, h / 2, s * 0.24), 0xf0dcb8)); for (let y = 0.3; y < h - 0.1; y += 0.32) m.wood.push(tone(rod(V(0, y, -0.24), V(0, y, 0.24), 0.018, 0.018, 7), 0xe8d2a8)); }
/** a stand of timber with a roof, for a machine gun: 2.6 m square, its floor at `h` */
export function gunTower(m: Made, h: number) {
  const a = 1.3, r = rand(9); for (const x of [-a, a]) for (const z of [-a, a]) m.wood.push(tone(put(block(0.24, h + 2.5, 0.24, 1.2, x + z), x, (h + 2.5) / 2, z), DARK, 1.1));
  for (let l = 0; l < 2; l++) for (const s of [-1, 1]) { const y0 = 0.3 + l * (h - 0.6) / 2, y1 = y0 + (h - 0.8) / 2; m.wood.push(tone(rod(V(-a, y0, s * a), V(a, y1, s * a), 0.07, 0.07, 6), WOOD, 0.9), tone(rod(V(a, y0, s * a), V(-a, y1, s * a), 0.07, 0.07, 6), WOOD, 0.8), tone(rod(V(s * a, y0, -a), V(s * a, y1, a), 0.07, 0.07, 6), WOOD, 0.85), tone(rod(V(s * a, y0, a), V(s * a, y1, -a), 0.07, 0.07, 6), WOOD, 0.95)); }
  for (let i = 0; i < 13; i++) m.wood.push(tone(put(block(3.0, 0.06, 0.225, 1.1, i), 0, h, -1.42 + i * 0.237), WOOD, 0.75 + r() * 0.4)); for (let k = 0; k < 4; k++) for (const s of [-1, 1]) { m.wood.push(tone(put(block(3.0, 0.22, 0.06, 1.1, k), 0, h + 0.16 + k * 0.245, s * 1.44), WOOD, 0.7 + r() * 0.4)); if (s < 0 || k < 4) m.wood.push(tone(put(block(0.06, 0.22, 2.9, 1.1, k + 9), s * 1.44, h + 0.16 + k * 0.245, 0), WOOD, 0.7 + r() * 0.4)); }
  for (const s of [-1, 1]) for (let i = 0; i < 6; i++) m.wood.push(tone(put(block(3.6, 0.05, 0.36, 1.1, i), 0, h + 3.05 - i * 0.16, s * (0.16 + i * 0.32), s * 0.46, 0, 0), 0xc4b299, 0.8 + r() * 0.35));
}
/** a two-leaf gate of thick oak with iron on it, `w` wide and `h` high, in the plane x = 0 */
export function gate(m: Made, w: number, h: number) { const r = rand(31), n = Math.round(w / 0.26); for (let i = 0; i < n; i++) m.wood.push(tone(put(block(0.14, h - 0.05, w / n - 0.015, 1.1, i), 0, h / 2, -w / 2 + (i + 0.5) * w / n), 0xc9b08e, 0.75 + r() * 0.4)); for (const y of [0.5, h / 2, h - 0.5]) m.iron.push(tone(put(block(0.05, 0.16, w - 0.1, 1), 0.09, y, 0), IRON), tone(put(block(0.05, 0.16, w - 0.1, 1), -0.09, y, 0), IRON)); for (const y of [0.5, h / 2, h - 0.5]) for (let z = -w / 2 + 0.2; z < w / 2; z += 0.4) for (const s of [-1, 1]) m.iron.push(tone(new THREE.SphereGeometry(0.035, 6, 5).toNonIndexed().translate(s * 0.12, y, z), 0x3d4247)); }

/** a broken piece of stone about `s` across */
export function chunkOf(s: number, r: () => number, seed: number, at: THREE.Vector3): G { const g = new THREE.IcosahedronGeometry(s * 0.6, 1).toNonIndexed(), p = g.getAttribute('position'); const h = (a: number, b: number, c: number) => { const v = Math.sin(a * 41.3 + b * 17.7 + c * 29.1 + s * 9) * 9731.7; return v - Math.floor(v); }; for (let i = 0; i < p.count; i++) { const a = Math.round(p.getX(i) * 50) / 50, b = Math.round(p.getY(i) * 50) / 50, c = Math.round(p.getZ(i) * 50) / 50, k = 0.75 + 0.45 * h(a, b, c); p.setXYZ(i, p.getX(i) * k * 1.2, p.getY(i) * k * 0.75, p.getZ(i) * k); } g.computeVertexNormals(); const u = g.getAttribute('uv') as THREE.BufferAttribute; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * s * 0.5 + seed, u.getY(i) * s * 0.4 + seed * 0.7); return tone(put(g, at.x, at.y, at.z, r() * 0.6, r() * 6, r() * 0.6), 0xb9b6ae, 0.7 + r() * 0.35); }
/** a wheel by itself, its axle along z */ export const wheelOf = (r: number): Made => { const m = nothing(); wheel(m, 0, 0, 0, r); return m; };
