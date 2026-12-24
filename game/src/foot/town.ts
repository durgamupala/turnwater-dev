import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn, hookAir } from '../next/cine';
import { DOOR, OUT } from '../next/house';
import { FLOOR } from '../next/home';
import { HOME } from '../next/town';
import { scan } from '../next/place';
import type { Solid, Solids } from './solids';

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
export const PLACE = { bakery: [8, 18], home: [8, 20], path: [20.2, 22.6], shop: [1, 11], plot: [23, 35.5], yard: [-9, -28] } as const;
type Kind = 'a' | 'b' | 'c' | 'd' | 'e' | 'f';
interface Plot { k: Kind; s: number; /** where its front wall stands */ front: number; /** +1: its back is toward greater w */ face: 1 | -1; /** squeeze along the street */ kx?: number }
export class Town {
  root = new THREE.Group(); lamps: THREE.Vector3[] = []; size: Record<string, THREE.Box3> = {};
  constructor(public solids: Solids) { }
  private box(s: number, w: number, ds: number, dw: number, y0: number, y1: number, more: Partial<Solid> = {}) { return this.solids.add({ x: wx(s), z: wz(w), turn: 0, hx: ds / 2, hz: dw / 2, y0: Y + y0, y1: Y + y1, ...more }); }
  async load(tl: THREE.TextureLoader, step: (k: number) => void) {
    const kinds: Kind[] = ['a', 'b', 'c', 'd', 'e', 'f'], files = [...kinds.map((k) => 'town_house_' + k), 'town_clock_tower', 'town_stone_wall_straight', 'town_fence_gate']; let n = 0; const G: Record<string, THREE.Group> = {};
    await Promise.all(files.map(async (f) => { const g = (await L.loadAsync('foot/' + f + '.glb')).scene; g.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.castShadow = m.receiveShadow = true; }); G[f] = g; this.size[f] = new THREE.Box3().setFromObject(g); step(++n / files.length); }));
    // the row on your side leaves room for your own house, then the lane; the far row runs unbroken to the church
    const wide = (k: Kind) => this.size['town_house_' + k].max.x - this.size['town_house_' + k].min.x, plots: Plot[] = [], row = (ks: Kind[], s: number, end: number, front: number, face: 1 | -1) => { const sum = ks.reduce((a, k) => a + wide(k), 0), f = (end - s) / sum; for (const k of ks) { const q = wide(k) * f; plots.push({ k, s: s + q / 2, front, face, kx: f }); s += q; } };
    row(['c'], -7, 8, HALF, 1); row(['e'], ...PLACE.bakery, HALF, 1); row(['a'], 18, LANES.cut[0][0], HALF, 1); row(['b', 'd', 'c'], LANES.cut[0][1], LANES.cut[1][0], HALF, 1); row(['f'], LANES.cut[1][1], LEN - 2, HALF, 1);
    row(['b'], -7, 7.6, -HALF, -1); row(['d', 'f', 'a', 'c', 'e'], PLACE.path[1], LEN - 2, -HALF, -1);
    row(['f'], ...PLACE.shop, LANES.back[1] + 0.3, 1); row(['a'], 11, PLACE.plot[0], LANES.back[1] + 0.3, 1); row(['d', 'b', 'a'], PLACE.plot[1], 66, LANES.back[1] + 0.3, 1);
    for (const p of plots) this.house(G['town_house_' + p.k], p); void 0;
    this.ground(tl); this.church(G.town_clock_tower, tl); this.walls(tl);
    airOn(this.root);
  }
  private house(src: THREE.Group, p: Plot) { const o = src.clone(), b = this.size['town_house_' + p.k], fz = b.max.z, g = new THREE.Group(), d = b.max.z - b.min.z; /* the models face +z */ g.add(o); g.scale.set(p.kx ?? 1, 1, 1); g.rotation.y = p.face > 0 ? 0 : Math.PI; g.position.set(wx(p.s), Y + PAVE - 0.02 - Math.min(0, b.min.y), wz(p.front + p.face * fz)); this.root.add(g); this.box(p.s, p.front + p.face * (0.45 + (d - 0.9) / 2), (b.max.x - b.min.x) * (p.kx ?? 1), d - 0.9, -1, b.max.y); }
  private ground(tl: THREE.TextureLoader) {
    const mat = (f: string, rep: number, col: number, rough = 0.9) => { const m = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/' + f + '_d', true, rep), normalMap: scan(tl, 'next/home/' + f + '_n', false, rep), roughness: rough, color: col }); hookAir(m); return m; };
    const slab = (s0: number, s1: number, w0: number, w1: number, y: number, h = 0.5) => { const g = new THREE.BoxGeometry(s1 - s0, h, Math.abs(w1 - w0)); g.translate(wx((s0 + s1) / 2), Y + y - h / 2, wz((w0 + w1) / 2)); const p = g.getAttribute('position'), n = g.getAttribute('normal'), u = g.getAttribute('uv'); for (let i = 0; i < p.count; i++) u.setXY(i, Math.abs(n.getX(i)) > 0.5 ? p.getZ(i) : p.getX(i), Math.abs(n.getY(i)) > 0.5 ? p.getZ(i) : p.getY(i)); return g; };
    const put = (gs: THREE.BufferGeometry[], m: THREE.Material) => { const o = new THREE.Mesh(mergeGeometries(gs)!, m); o.receiveShadow = true; this.root.add(o); return o; };
    put([slab(-60, LEN + 40, -HALF - 40, HALF + 40, -0.03)], mat('path', 0.32, 0x9a8f7c)); put([slab(-9, LEN + 6, -HALF + 1.5, HALF - 1.5, 0), ...LANES.cut.map(([a, b]) => slab(a, b, HALF - 1.5, LANES.back[0], 0)), slab(LANES.s0, LANES.s1, ...LANES.back, 0)], mat('cobble', 0.42, 0xb3aa9a, 0.82));
    const [A, B] = LANES.cut, pv = [slab(-9, LEN - 3, -HALF - 0.9, -HALF + 1.5, PAVE), slab(-9, A[0], HALF - 1.5, HALF + 0.6, PAVE), slab(A[1], B[0], HALF - 1.5, HALF + 0.6, PAVE), slab(B[1], LEN - 3, HALF - 1.5, HALF + 0.6, PAVE)]; put(pv, mat('plaster', 0.5, 0x8e877b, 0.88));
    this.solids.ground = (x, z) => { const s = x - S0, w = WC - z, a = Math.abs(w); if (Math.abs(x - HOME.x) < OUT.x && z > HOME.z - OUT.z && z < HOME.z + OUT.z) return FLOOR; { const u = x - HOME.x, v = z - HOME.z; if (Math.abs(u - DOOR.x) < 0.95 && v < 0 && v > -OUT.z - 0.75) return FLOOR - 0.03; if (Math.abs(u - DOOR.x) < 1.1 && v < 0 && v > -OUT.z - 1.15) return FLOOR - 0.17; } return Y + (s > -9 && s < LEN - 3 && a > HALF - 1.5 && a < HALF + 0.9 && !(w > 0 && LANES.cut.some(([p, r]) => s > p && s < r)) ? PAVE : 0); };
  }
  private church(tower: THREE.Group, tl: THREE.TextureLoader) { const b = this.size.town_clock_tower, t = tower.clone(); t.rotation.y = -Math.PI / 2; const d = b.max.z - b.min.z; t.position.set(wx(LEN + d / 2 + 1), Y, wz(-3.6)); this.root.add(t); this.box(LEN + d / 2 + 1, -3.6, d, b.max.x - b.min.x, 0, 20);
    const m = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/brick_d', true, 0.4), normalMap: scan(tl, 'next/home/brick_n', false, 0.4), color: 0x9d978c, roughness: 0.95 }); const sh = new THREE.Shape([[-6, 0], [6, 0], [6, 9], [0, 14.5], [-6, 9]].map(([x, y]) => new THREE.Vector2(x, y))), g = new THREE.ExtrudeGeometry(sh, { depth: 18, bevelEnabled: false }); g.rotateY(Math.PI / 2); const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; o.position.set(wx(LEN + 2.5), Y, wz(5.6)); this.root.add(o); this.box(LEN + 11.5, 5.6, 18, 12, 0, 14); }
  /** what closes the place: yards, garden walls, a gate. Nothing you cannot see ever stops you */
  private walls(tl: THREE.TextureLoader) {
    const m = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/brick_d', true, 0.66), normalMap: scan(tl, 'next/home/brick_n', false, 0.66), color: 0xa79c90, roughness: 0.93 }), gs: THREE.BufferGeometry[] = []; const w = (s0: number, s1: number, w0: number, w1: number, h: number) => { const g = new THREE.BoxGeometry(s1 - s0, h, Math.abs(w1 - w0)); g.translate(wx((s0 + s1) / 2), Y + h / 2, wz((w0 + w1) / 2)); const p = g.getAttribute('position'), n = g.getAttribute('normal'), u = g.getAttribute('uv'); for (let i = 0; i < p.count; i++) u.setXY(i, Math.abs(n.getX(i)) > 0.5 ? p.getZ(i) : p.getX(i), Math.abs(n.getY(i)) > 0.5 ? p.getZ(i) : p.getY(i)); gs.push(g); this.box((s0 + s1) / 2, (w0 + w1) / 2, s1 - s0, Math.abs(w1 - w0), 0, h); };
    const T = 0.34, [b0, b1] = LANES.back; w(-9.4, -9, -HALF - 6, HALF + 6, 2.7); w(LEN - 2.2, LEN + 1, -HALF - 5, -HALF + 0.4, 2.6); w(LEN - 2.2, LEN + 2.6, HALF - 0.4, HALF + 5, 2.6);
    // the lane's two ends, the garden walls behind the far houses, the back of the empty plot
    w(LANES.s0 - T, LANES.s0, HALF + 8, b1 + 8, 2.4); w(LANES.s1, LANES.s1 + T, HALF + 8, b1 + 8, 2.4); w(LANES.s0, PLACE.shop[0], b1, b1 + T, 2.1); w(PLACE.plot[0], PLACE.plot[1], b1 + 12, b1 + 12 + T, 2.1);
    for (const [a, c] of [[LANES.s0, 12.2], [13.6, LANES.cut[0][0]], [LANES.cut[0][1], 40], [41.5, LANES.cut[1][0]]]) w(a, c, b0 - T, b0, 1.9);
    // your own yard behind the house, in by the path beside it
    w(PLACE.path[1], PLACE.path[1] + T, -30, -HALF - 6, 2.0); w(2, PLACE.path[1] + T, -30 - T, -30, 2.0); w(2 - T, 2, -30, -HALF - 6, 2.0);
    const o = new THREE.Mesh(mergeGeometries(gs)!, m); o.castShadow = o.receiveShadow = true; this.root.add(o);
  }
}
void V;
