import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn, hookAir, seeded } from '../next/cine';
import { DOOR, OUT } from '../next/house';
import { FLOOR } from '../next/home';
import { HOME } from '../next/town';
import { scan } from '../next/place';
import { breaks } from './marks';
import type { Solid, Solids } from './solids';
import SHADE from './shade.json';

/* Your street, in real metres. Street frame: s runs from your end to the church, w across it (your side is w < 0). In the world
   s is +x and w is -z. Until the painted street arrives as a baked place, it is made of the town's own houses. */
export const S0 = HOME.x - 14, WC = HOME.z - OUT.z - 7.4, Y = FLOOR - 0.3;   // where s = 0 lies, the middle of the road, its height
export const HALF = 6.7, LEN = 76, PAVE = 0.12;
export const wx = (s: number) => S0 + s, wz = (w: number) => WC - w;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

/** two lanes leave the street on the far side and join behind its houses, so you can walk round and come out behind anyone.
    `cut` = where they leave (s from, to), `back` = the lane behind (w from, to) */
export const LANES = { cut: [[27, 31.2], [60.4, 64.4]] as [number, number][], back: [18.4, 22.4] as [number, number], s0: -5, s1: 66 };
/** what stands where (s from, to). The bakery is across from your door with its back door on the lane; the plot stays empty until day 8 */
export const PLACE = { bakery: [9.3, 16.3], home: [8, 20], path: [20.2, 22.6], shop: [1, 11], plot: [23, 35.5], yard: [-9, -28] } as const;
type Kind = 'a' | 'b' | 'c' | 'd' | 'e' | 'f';
interface Plot { k: Kind; s: number; /** where its front wall stands */ front: number; /** +1: its back is toward greater w */ face: 1 | -1; /** squeeze along the street */ kx?: number }
/** this mesh throws its shadow and costs nothing in the picture itself */
export function shadeOnly<T extends THREE.Mesh>(o: T): T { const g = o.geometry; o.name = 'shade'; o.castShadow = true; o.raycast = () => { /* never touched */ }; g.setDrawRange(0, 0); o.onBeforeShadow = () => g.setDrawRange(0, Infinity); o.onAfterShadow = () => g.setDrawRange(0, 0); return o; }
export class Town {
  /** what stands on the back lane: not needed while you are in your own house */ back: THREE.Object3D[] = [];
  root = new THREE.Group(); lamps: THREE.Vector3[] = []; size: Record<string, THREE.Box3> = {};
  constructor(public solids: Solids, /** Bram's bakery stands by itself */ public bakery = false) { }
  private box(s: number, w: number, ds: number, dw: number, y0: number, y1: number, more: Partial<Solid> = {}) { return this.solids.add({ x: wx(s), z: wz(w), turn: 0, hx: ds / 2, hz: dw / 2, y0: Y + y0, y1: Y + y1, ...more }); }
  async load(tl: THREE.TextureLoader, step: (k: number) => void) {
    const kinds: Kind[] = ['a', 'b', 'c', 'd', 'e', 'f'], files = [...kinds.map((k) => 'town_house_' + k), 'town_clock_tower']; let n = 0; const G = this.G;
    await Promise.all(files.map(async (f) => { const g = (await L.loadAsync('foot/' + f + '.glb')).scene; g.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.receiveShadow = true; const q = m.material as THREE.MeshStandardMaterial; if (q.name === 'window_glass' && /_[aceb]$/.test(f)) this.panes.push(q); } }); G[f] = g; this.size[f] = new THREE.Box3().setFromObject(g); step(++n / files.length); }));
    // the row on your side leaves room for your own house, then the lane; the far row runs unbroken to the church
    const wide = (k: Kind) => this.size['town_house_' + k].max.x - this.size['town_house_' + k].min.x, plots: Plot[] = [], row = (ks: Kind[], s: number, end: number, front: number, face: 1 | -1) => { const sum = ks.reduce((a, k) => a + wide(k), 0), f = (end - s) / sum; for (const k of ks) { const q = wide(k) * f; plots.push({ k, s: s + q / 2, front, face, kx: f }); s += q; } };
    row(['c', 'b'], -7, PLACE.bakery[0], HALF, 1); if (!this.bakery) row(['e'], ...PLACE.bakery, HALF, 1); row(['a'], PLACE.bakery[1], LANES.cut[0][0], HALF, 1); row(['b', 'd', 'c'], LANES.cut[0][1], LANES.cut[1][0], HALF, 1); row(['f'], LANES.cut[1][1], LEN - 2, HALF, 1);
    row(['b'], -7, 7.6, -HALF, -1); row(['d', 'f', 'a', 'c', 'e'], PLACE.path[1], LEN - 2, -HALF, -1);
    row(['f'], ...PLACE.shop, LANES.back[1] + 0.3, 1); row(['a'], 11, PLACE.plot[0], LANES.back[1] + 0.3, 1); row(['d', 'b', 'a'], PLACE.plot[1], 66, LANES.back[1] + 0.3, 1);
    for (const p of plots) this.house(G['town_house_' + p.k], p); void 0;
    this.far(tl, new Float32Array(await (await fetch('foot/shade.bin')).arrayBuffer()));
    this.ground(tl); this.church(G.town_clock_tower, tl); this.walls(tl);
    airOn(this.root);
  }
  private panes: THREE.MeshStandardMaterial[] = []; private dark = -1;
  /** lamplight behind the windows of every other house */
  night(k: number) { if (k === this.dark) return; this.dark = k; for (const m of this.panes) { m.emissive.setRGB(1, 0.5, 0.17); m.emissiveIntensity = k * 1.6; } }
  private cast: [string, THREE.Matrix4][] = []; private shades!: Float32Array;
  /** throws a shadow and is never seen */
  private caster(g: THREE.BufferGeometry) { const o = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide })); this.root.add(shadeOnly(o)); return o; }
  /** light shapes of the houses: their shadows, and the rest of the town beyond the garden walls, under the hills */
  private far(tl: THREE.TextureLoader, D: Float32Array) {
    this.shades = D; const v = new THREE.Vector3(), join = (L: [string, THREE.Matrix4][], paint?: (i: number, n: THREE.Vector3) => THREE.Color) => { let N = 0; for (const [k] of L) N += SHADE[k as 'house_a'][1]; const P = new Float32Array(N), C = paint ? new Float32Array(N) : null, A = V(), B = V(), E = V(); let o = 0; L.forEach(([k, M], j) => { const [at, n] = SHADE[k as 'house_a']; for (let i = 0; i < n; i += 9) { for (let q = 0; q < 9; q += 3) v.set(D[at + i + q], D[at + i + q + 1], D[at + i + q + 2]).applyMatrix4(M).toArray(P, o + i + q); if (C) { A.fromArray(P, o + i); B.fromArray(P, o + i + 3).sub(A); E.fromArray(P, o + i + 6).sub(A); const c = paint!(j, B.cross(E).normalize()); for (let q = 0; q < 9; q += 3) c.toArray(C, o + i + q); } } o += n; }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); if (C) g.setAttribute('color', new THREE.BufferAttribute(C, 3)); return g; };
    this.caster(join(this.cast)); const R = seeded(23), L: [string, THREE.Matrix4][] = []; for (let i = 0; i < 46; i++) { const s = -70 + R() * 190, side = R() < 0.5 ? -1 : 1, w = side * (side < 0 ? 62 + R() * 46 : 60 + R() * 60), m = new THREE.Matrix4().makeRotationY((R() < 0.5 ? 0 : Math.PI / 2) + (R() - 0.5) * 0.4); m.scale(v.set(1 + R() * 0.3, 0.8 + R() * 0.3, 1)); m.setPosition(wx(s), Y - 0.2 + Math.max(0, Math.abs(w) - 45) * 0.03, wz(w)); L.push(['house_' + 'abcdef'[Math.floor(R() * 6)], m]); }
    const wall = [0x8f8371, 0x7d6656, 0x9b9484, 0x86705c, 0x77807a], roof = [0x5b3b30, 0x4b4e55, 0x634636], cw = L.map((_, i) => new THREE.Color(wall[i % 5])), cr = L.map((_, i) => new THREE.Color(roof[i % 3])), g = join(L, (j, n) => n.y > 0.35 ? cr[j] : cw[j]); g.computeVertexNormals(); const o = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, side: THREE.DoubleSide })); o.name = 'roofs'; this.root.add(o);
    // hills all round: the one behind your house carries the enemy's gun
    const NA = 120, NR = 16, P: number[] = [], U: number[] = [], C: number[] = [], I: number[] = [], cx = wx(34), cz = wz(0), hs = (x: number, y: number) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); }, vn = (x: number, y: number) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, k = y - j, a = f * f * (3 - 2 * f), b = k * k * (3 - 2 * k); return (hs(i, j) * (1 - a) + hs(i + 1, j) * a) * (1 - b) + (hs(i, j + 1) * (1 - a) + hs(i + 1, j + 1) * a) * b; }, fb = (x: number, y: number) => vn(x, y) * 0.55 + vn(x * 2.1 + 5, y * 2.1) * 0.28 + vn(x * 4.3, y * 4.3 + 9) * 0.17, green = new THREE.Color(0x55603a), dry = new THREE.Color(0x8a7d50), wood = new THREE.Color(0x2c3822), k = new THREE.Color();
    for (let j = 0; j <= NR; j++) { const r = 62 + 560 * Math.pow(j / NR, 1.5); for (let i = 0; i <= NA; i++) { const a = i / NA * Math.PI * 2, x = Math.cos(a) * r, z = Math.sin(a) * r, up = Math.max(0, Math.sin(a)), t = Math.min(1, Math.max(0, (r - 90) / 330)), h = t * t * (3 - 2 * t) * (26 + 46 * up + 44 * (fb(Math.cos(a) * 3 + 8, Math.sin(a) * 3 + r * 0.004) - 0.4)), f = fb(x * 0.02 + 40, z * 0.02); P.push(cx + x, Y - 0.35 + h, cz + z); U.push(x / 7, z / 7); k.copy(green).lerp(dry, Math.min(1, fb(x * 0.011, z * 0.011) * 1.2)); if (f > 0.56) k.lerp(wood, Math.min(1, (f - 0.56) * 9)); C.push(k.r, k.g, k.b); } }
    for (let j = 0; j < NR; j++) for (let i = 0; i < NA; i++) { const a = j * (NA + 1) + i, b = a + NA + 1; I.push(a, a + 1, b, a + 1, b + 1, b); } const hg = new THREE.BufferGeometry(); hg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); hg.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); hg.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); hg.setIndex(I); hg.computeVertexNormals(); { const o = new THREE.Mesh(hg, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, side: THREE.DoubleSide })); o.name = 'hill'; this.root.add(o); } void tl;
  }
  private G: Record<string, THREE.Group> = {};
  /** one more house on the back lane that can go away again: the caller shows and hides all three parts */
  raise(k: Kind, s: number, front: number, kx: number) { const name = 'town_house_' + k, b = this.size[name], d = b.max.z - b.min.z, o = new THREE.Group(); o.add(this.G[name].clone()); o.scale.set(kx, 1, 1); o.position.set(wx(s), Y + PAVE - 0.02 - Math.min(0, b.min.y), wz(front + b.max.z)); const [at, n] = SHADE[('house_' + k) as 'house_a'], g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(this.shades.slice(at, at + n), 3)); const shade = this.caster(g); this.root.remove(shade); return { o, shade, solid: this.box(s, front + 0.45 + (d - 0.9) / 2, (b.max.x - b.min.x) * kx, d - 0.9, -1, b.max.y) }; }
  private house(src: THREE.Group, p: Plot) { const o = src.clone(), b = this.size['town_house_' + p.k], fz = b.max.z, g = new THREE.Group(), d = b.max.z - b.min.z; /* the models face +z */ g.add(o); g.scale.set(p.kx ?? 1, 1, 1); g.rotation.y = p.face > 0 ? 0 : Math.PI; g.position.set(wx(p.s), Y + PAVE - 0.02 - Math.min(0, b.min.y), wz(p.front + p.face * fz)); this.root.add(g); if (p.front > 12) this.back.push(g); g.updateMatrixWorld(true); this.cast.push(['house_' + p.k, g.matrixWorld]); this.box(p.s, p.front + p.face * (0.45 + (d - 0.9) / 2), (b.max.x - b.min.x) * (p.kx ?? 1), d - 0.9, -1, b.max.y); }
  private ground(tl: THREE.TextureLoader) {
    const mat = (f: string, rep: number, col: number, rough = 0.9) => { const m = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/' + f + '_d', true, rep), normalMap: scan(tl, 'next/home/' + f + '_n', false, rep), roughness: rough, color: col }); hookAir(m); return breaks(m); };
    const slab = (s0: number, s1: number, w0: number, w1: number, y: number, h = 0.5) => { const g = new THREE.BoxGeometry(s1 - s0, h, Math.abs(w1 - w0)); g.translate(wx((s0 + s1) / 2), Y + y - h / 2, wz((w0 + w1) / 2)); const p = g.getAttribute('position'), n = g.getAttribute('normal'), u = g.getAttribute('uv'); for (let i = 0; i < p.count; i++) u.setXY(i, Math.abs(n.getX(i)) > 0.5 ? p.getZ(i) : p.getX(i), Math.abs(n.getY(i)) > 0.5 ? p.getZ(i) : p.getY(i)); return g; };
    const put = (gs: THREE.BufferGeometry[], m: THREE.Material) => { const o = new THREE.Mesh(mergeGeometries(gs)!, m); o.receiveShadow = true; this.root.add(o); return o; };
    put([slab(-60, LEN + 40, -HALF - 40, HALF + 40, -0.03)], mat('path', 0.32, 0x9a8f7c)); put([slab(-9, LEN + 6, -HALF + 1.5, HALF - 1.5, 0), ...LANES.cut.map(([a, b]) => slab(a, b, HALF - 1.5, LANES.back[0], 0)), slab(LANES.s0, LANES.s1, ...LANES.back, 0)], mat('cobble', 0.42, 0xb3aa9a, 0.82));
    const [A, B] = LANES.cut, pv = [slab(-9, LEN - 3, -HALF - 0.9, -HALF + 1.5, PAVE), slab(-9, A[0], HALF - 1.5, HALF + 0.6, PAVE), slab(A[1], B[0], HALF - 1.5, HALF + 0.6, PAVE), slab(B[1], LEN - 3, HALF - 1.5, HALF + 0.6, PAVE)]; put(pv, mat('plaster', 0.5, 0x8e877b, 0.88));
    this.solids.ground = (x, z) => { const s = x - S0, w = WC - z, a = Math.abs(w); if (Math.abs(x - HOME.x) < OUT.x && z > HOME.z - OUT.z && z < HOME.z + OUT.z) return FLOOR; { const u = x - HOME.x, v = z - HOME.z; if (Math.abs(u - DOOR.x) < 0.95 && v < 0 && v > -OUT.z - 0.75) return FLOOR - 0.03; if (Math.abs(u - DOOR.x) < 1.1 && v < 0 && v > -OUT.z - 1.15) return FLOOR - 0.17; } return Y + (s > -9 && s < LEN - 3 && a > HALF - 1.5 && a < HALF + 0.9 && !(w > 0 && LANES.cut.some(([p, r]) => s > p && s < r)) ? PAVE : 0); };
  }
  private church(tower: THREE.Group, tl: THREE.TextureLoader) { const b = this.size.town_clock_tower, t = tower.clone(); t.rotation.y = -Math.PI / 2; const d = b.max.z - b.min.z; t.position.set(wx(LEN + d / 2 + 1), Y, wz(-3.6)); this.root.add(t); { const q = new Float32Array(this.shades); const [at, n] = SHADE.clock_tower; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(q.slice(at, at + n), 3)); const o = this.caster(g); o.position.copy(t.position); o.rotation.copy(t.rotation); } this.box(LEN + d / 2 + 1, -3.6, d, b.max.x - b.min.x, 0, 20);
    // the church itself: stone front with three tall windows and a round one, slate roof. The painted one takes its place later
    const grey = tl.load('foot/masonry.webp'); grey.wrapS = grey.wrapT = THREE.RepeatWrapping; grey.repeat.setScalar(0.3); grey.anisotropy = 8; const m = new THREE.MeshStandardMaterial({ map: grey, color: 0xa59b88, roughness: 0.95 }), roof = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/slate_d', true, 0.5), normalMap: scan(tl, 'next/home/slate_n', false, 0.5), color: 0x7f848c, roughness: 0.8 }), pane = new THREE.MeshStandardMaterial({ color: 0x1b222b, roughness: 0.25, metalness: 0.2 });
    const at = (o: THREE.Object3D, x: number, y = 0) => { o.position.set(wx(LEN + 2.5) + x, Y + y, wz(5.6)); this.root.add(o); }, ext = (sh: THREE.Shape, d: number) => { const g = new THREE.ExtrudeGeometry(sh, { depth: d, bevelEnabled: false, curveSegments: 10 }); g.rotateY(Math.PI / 2); return g; }, arch = (x: number, y: number, w: number, h: number) => { const c = new THREE.Shape(); c.moveTo(x - w, y); c.lineTo(x - w, y + h); c.quadraticCurveTo(x - w, y + h + w * 1.1, x, y + h + w * 1.9); c.quadraticCurveTo(x + w, y + h + w * 1.1, x + w, y + h); c.lineTo(x + w, y); c.closePath(); return c; }, ring = (q: THREE.Shape, k: THREE.Path) => { q.holes.push(k); return q; };
    const front = new THREE.Shape([[-6, 0], [6, 0], [6, 9], [0, 14.5], [-6, 9]].map(([x, y]) => new THREE.Vector2(x, y))), body = new THREE.Mesh(ext(front, 18), m); at(body, 0); const W: [number, number, number, number][] = [[-3, 3.2, 0.62, 3.4], [0, 3.2, 0.72, 4.3], [3, 3.2, 0.62, 3.4]], stone: THREE.BufferGeometry[] = [], glass: THREE.BufferGeometry[] = [];
    for (const [x, y, w, h] of W) { glass.push(ext(arch(x, y, w, h), 0.1).translate(-0.06, 0, 0)); stone.push(ext(ring(arch(x, y - 0.22, w + 0.24, h + 0.22), arch(x, y, w, h)), 0.3).translate(-0.24, 0, 0)); for (let k = 1; k < 5; k++) stone.push(ext(new THREE.Shape([[x - w, y + k * h / 4.4], [x + w, y + k * h / 4.4], [x + w, y + k * h / 4.4 + 0.05], [x - w, y + k * h / 4.4 + 0.05]].map(([p, q]) => new THREE.Vector2(p, q))), 0.05).translate(-0.12, 0, 0)); stone.push(ext(new THREE.Shape([[x - 0.05, y], [x + 0.05, y], [x + 0.05, y + h + w * 1.6], [x - 0.05, y + h + w * 1.6]].map(([p, q]) => new THREE.Vector2(p, q))), 0.08).translate(-0.14, 0, 0)); }
    const disc = (r: number) => { const c = new THREE.Shape(); c.absarc(0, 11, r, 0, Math.PI * 2); return c; }; glass.push(ext(disc(0.95), 0.1).translate(-0.06, 0, 0)); stone.push(ext(ring(disc(1.2), disc(0.95)), 0.3).translate(-0.24, 0, 0)); for (const x of [-6, 6]) stone.push(ext(new THREE.Shape([[x - 0.45, 0], [x + 0.45, 0], [x + 0.45, 7.6], [x, 8.4], [x - 0.45, 7.6]].map(([p, q]) => new THREE.Vector2(p, q))), 0.9).translate(-0.6, 0, 0)); stone.push(ext(new THREE.Shape([[-6.1, 0], [6.1, 0], [6.1, 0.9], [-6.1, 0.9]].map(([p, q]) => new THREE.Vector2(p, q))), 0.2).translate(-0.2, 0, 0));
    at(new THREE.Mesh(mergeGeometries(stone)!, m), 0); at(new THREE.Mesh(mergeGeometries(glass)!, pane), 0); at(new THREE.Mesh(ext(new THREE.Shape([[-6.6, 8.35], [0, 14.4], [6.6, 8.35], [6.6, 8.7], [0, 14.8], [-6.6, 8.7]].map(([x, y]) => new THREE.Vector2(x, y))), 18.6), roof), -0.35); this.root.traverse((o) => { const q = o as THREE.Mesh; if (q.isMesh && (q.material === m || q.material === roof)) q.castShadow = q.receiveShadow = true; }); this.box(LEN + 11.5, 5.6, 18, 12, 0, 14); }
  /** what closes the place: yards, garden walls, a gate. Nothing you cannot see ever stops you */
  private walls(tl: THREE.TextureLoader) {
    const m = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/brick_d', true, 0.66), normalMap: scan(tl, 'next/home/brick_n', false, 0.66), color: 0xa79c90, roughness: 0.93 }), gs: THREE.BufferGeometry[] = []; const w = (s0: number, s1: number, w0: number, w1: number, h: number) => { const g = new THREE.BoxGeometry(s1 - s0, h, Math.abs(w1 - w0)); g.translate(wx((s0 + s1) / 2), Y + h / 2, wz((w0 + w1) / 2)); const p = g.getAttribute('position'), n = g.getAttribute('normal'), u = g.getAttribute('uv'); for (let i = 0; i < p.count; i++) u.setXY(i, Math.abs(n.getX(i)) > 0.5 ? p.getZ(i) : p.getX(i), Math.abs(n.getY(i)) > 0.5 ? p.getZ(i) : p.getY(i)); gs.push(g); this.box((s0 + s1) / 2, (w0 + w1) / 2, s1 - s0, Math.abs(w1 - w0), 0, h); };
    const T = 0.34, [b0, b1] = LANES.back; w(-9.4, -9, -HALF - 6, HALF + 6, 2.7); w(LEN - 2.2, LEN + 1, -HALF - 5, -HALF + 0.4, 2.6); w(LEN - 2.2, LEN + 2.6, HALF - 0.4, HALF + 5, 2.6);
    // the lane's two ends, the garden walls behind the far houses, the back of the empty plot
    w(LANES.s0 - T, LANES.s0, HALF + 8, b1 + 8, 2.4); w(LANES.s1, LANES.s1 + T, HALF + 8, b1 + 8, 2.4); w(LANES.s0, PLACE.shop[0], b1, b1 + T, 2.1); w(PLACE.plot[0], PLACE.plot[1], b1 + 12, b1 + 12 + T, 2.1);
    for (const [a, c] of [[LANES.s0, 14.3], [16.1, LANES.cut[0][0]], [LANES.cut[0][1], 40], [41.5, LANES.cut[1][0]]]) w(a, c, b0 - T, b0, 1.9);
    // your own yard behind the house, in by the path beside it
    w(PLACE.path[1], PLACE.path[1] + T, -30, -HALF - 6, 2.0); w(2, PLACE.path[1] + T, -30 - T, -30, 2.0); w(2 - T, 2, -30, -HALF - 6, 2.0);
    const o = new THREE.Mesh(mergeGeometries(gs)!, m); o.castShadow = o.receiveShadow = true; this.root.add(o);
  }
}
void V;
