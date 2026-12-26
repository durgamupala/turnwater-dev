import { basket } from './basket';
import { DEEP } from './deeper';
import { SIDE_GATE, sideGate } from './sidegate';
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn, seeded, seeThrough } from '../next/cine';
import { scan } from '../next/place';
import { slices } from './slices';
import { far as thin } from './weigh';
import { churchwork, PIERS } from './church';
import { litter, PIPES, STAND } from './litter';
import { signs } from './signs';
import { washing } from './wash';
import { earthy } from './yard';
import type { Solid, Solids } from './solids';
import { HALF, LANES, PLACE, shadeOnly, wx, wz, Y } from './town';

/* What people leave standing about: barrels, crates, a parked car, washing, plants along the walls. Each kind is drawn once for all its
   places. Nothing here is story: story things come from the script. Models: Poly Haven (CC0) and our own car, cart and wagon. */
type At = [s: number, w: number, turn?: number, size?: number, up?: number];
interface Kind { file: string; at: At[]; /** half sizes and height of what stops you, before scaling (none: you walk through) */ box?: [number, number, number]; shade?: boolean; /** half sway in the wind */ soft?: boolean }
const [A, B] = LANES.cut, [b0, b1] = LANES.back, near = -HALF + 0.35, far = HALF - 0.35, D = Math.PI / 180;
/** crates stand along x: 0.82 m long, 0.4 deep, 0.35 high */
const stack = (s: number, w: number, t: number, k: number): At[] => [[s, w, t, k], [s + 0.05, w + 0.02, t + 7, k, 0.35 * k], [s - 0.03, w, t - 5, k * 0.8, 0.7 * k]];
const KINDS: Kind[] = [
  { file: 'barrel', box: [0.36, 0.36, 0.87], shade: true, at: [[-6.3, 5.9, 30], [-7.1, 6.0, 0], [-0.4, 5.9, 0], [4.2, near, 10], [5.0, near + 0.05, 70], [26.2, far, 0], [31.9, far + 0.1, 40, 1.05], [31.7, far - 0.75, 200], [52.2, near, 0], [53.0, near, 90], [66, far, 0], [24.2, b0 + 0.55, 0], [25.1, b0 + 0.5, 80], [44, b0 + 0.5, 20], [44.85, b0 + 0.55, 120], [59.4, b1 - 0.5, 0], [6.4, b1 - 0.55, 0], [A[1] - 0.6, 11.6, 0], [B[0] + 0.55, 13.4, 0], [B[0] + 0.6, 14.2, 50], [4.0, -24.5, 0]].map((a) => [a[0], a[1], (a[2] ?? 0) * D, a[3] ?? 1]) as At[] },
  { file: 'crate', box: [0.41, 0.2, 0.34], shade: true, at: [...stack(-7.6, -5.7, 8, 1.3), [-6.5, -5.85, -6, 1.3], ...stack(8.1, far + 0.05, 0, 1.25), ...stack(17.2, far, 90, 1.2), ...stack(39.6, near + 0.1, 0, 1.3), [40.9, near, 12, 1.3], ...stack(27.6, 15.2, 90, 1.3), ...stack(51.5, b0 + 0.4, 0, 1.3), [52.8, b0 + 0.4, -8, 1.3], ...stack(35.8, b1 - 0.5, 4, 1.3), [2.6, b0 + 0.4, 0, 1.3], [70.5, near, 5, 1.3], ...stack(64, 9.6, 90, 1.25), [50.6, -1.28, 0, 1.0], [50.6, -1.7, 0, 1.0], [50.6, -1.28, 0, 1.0, 0.34], [50.6, -1.7, 0, 1.0, 0.34]].map((a) => [a[0], a[1], (a[2] ?? 0) * D, a[3] ?? 1, a[4] ?? 0]) as At[] },
  { file: 'bench', box: [0.58, 0.25, 0.45], shade: true, at: [[36.5, near + 0.05, 0, 1.15], [58, near + 0.05, 0, 1.15], [20.6, far + 0.05, 180 * D, 1.15], [48.5, far + 0.05, 180 * D, 1.15], [12.5, -24.72, 0, 1.15]] },
  { file: 'planter', box: [0.46, 0.21, 0.42], at: [[33.6, near + 0.05, 0], [34.7, near + 0.05, Math.PI], [46.2, near, 0], [35.2, far + 0.1, 0], [36.2, far + 0.1, Math.PI], [56.5, far + 0.1, 0], [69, far + 0.1, 0], [23.6, near, 0], [16.4, -28.7, 0], [15.3, -28.7, Math.PI], [14.2, -28.7, 0]] },
  { file: 'lamp', box: [0.13, 0.13, 3.8], shade: true, at: [[-3, -5.35], [24.6, -5.35], [42, -5.35], [60, -5.35], [7, 5.35, Math.PI], [25.2, 5.35, Math.PI], [51, 5.35, Math.PI], [68, 5.35, Math.PI], [17.2, b1 - 0.35, Math.PI], [57.5, b0 + 0.35]] },
  { file: 'ladder', box: [0.4, 0.22, 1.3], at: [[43.4, near + 0.2, 0.2, 1.3], [38.2, b0 + 0.5, 0, 1.3]] },
  { file: 'bucket', box: [0.175, 0.175, 0.38], at: [[-1.1, 4.5], [-3.0, 4.2], [6.0, near], [32.6, far], [45.7, b0 + 0.5], [5.2, b1 - 0.5], [3.4, -23.9], [44.6, near + 0.1]] },
  { file: 'basket', box: [0.22, 0.158, 0.42], at: [[9.0, far + 0.05, 0.3, 1.4], [52.4, near + 0.02, 0.2, 1.2, 0.87], [13.4, -20.4, 0.5, 1.25, 0.03], [21.6, b1 - 0.6, 1, 1.5]] },
  { file: 'board', box: [0.45, 0.3, 1.4], shade: true, at: [[17.9, 5.2, -1.9, 0.86], [54.5, -5.3, 1.9, 0.86]] },
  { file: 'car', box: [1.95, 0.78, 1.5], shade: true, at: [[47.5, 3.9, 0, 1]] },
  { file: 'cart', box: [1.4, 0.85, 1.1], shade: true, at: [[56, -3.7, 0.06, 1], [-4.3, -3.5, 0.35, 1], [12, b1 - 1.1, Math.PI, 0.95]] },
];
/* The houses in real depth (?deep = your row, ?deepfar = the far one) have their doors and shop windows elsewhere, and a foot of stones that stands out a hand: what stood before a door or a shop window moves along the same wall.
   A shop's window starts 0.72 m up, a home's 1.2 m: what is lower may stay. [kind, s it had, s, w, turn in degrees] */

const MOVED: [row: 'near' | 'far', file: string, from: number, s: number, w: number, turn?: number][] = [
  ['near', 'barrel', 4.2, -3.8, near + 0.12], ['near', 'barrel', 5.0, -3.05, near + 0.17], /* between the first house's window and its door */
  ['near', 'barrel', 52.2, 52.2, near + 0.12], ['near', 'barrel', 53.0, 53.0, near + 0.12], ['near', 'basket', 52.4, 52.4, near + 0.14],
  ['near', 'crate', 39.6, 39.0, near + 0.34, 90], ['near', 'crate', 40.9, 40.9, near + 0.16], ['near', 'crate', 70.5, 70.5, near + 0.14], ['near', 'bench', 58, 58, near + 0.13], ['near', 'bench', 36.5, 35.85, near + 0.07], ['near', 'planter', 46.2, 47.0, near + 0.05], ['near', 'ladder', 43.4, 60.95, 8.4, -90] /* against the side wall in the upper passage */, ['near', 'bucket', 44.6, 43.9, near + 0.1],
  ['far', 'crate', 8.1, -4.45, far - 0.05], ['far', 'crate', 17.2, 16.57, far - 0.27, 90], ['far', 'barrel', 26.2, 27.5, 8.2], ['far', 'barrel', 31.9, 31.95, far - 0.12], ['far', 'barrel', 31.7, 32.75, far - 0.13] /* along the wall: standing out from it, the pair caught whoever came round the corner */, ['far', 'bucket', 32.6, 33.45, far],
  ['far', 'bench', 20.6, 20.6, far - 0.09], ['far', 'planter', 69, 69, far + 0.02], ['far', 'basket', 9.0, 8.6, far - 0.12], ['far', 'bench', 48.5, 47.0, far - 0.02], ['far', 'planter', 35.2, 34.8, far], ['far', 'planter', 36.2, 35.75, far], ['far', 'planter', 56.5, 54.8, far], ['far', 'barrel', 66, 65.6, far - 0.12], ['far', 'bucket', -1.1, -1.4, 4.5],
];
for (const [row, file, from, s, w, turn] of MOVED) if (DEEP[row]) for (const a of KINDS.find((k) => k.file === file)!.at) if (Math.abs(a[0] - from) < 0.07 && (a[1] > 0) === (row === 'far') && Math.abs(a[1]) < 7) { const ds = a[0] - from; a[0] = s + ds; a[1] = w; if (turn !== undefined) a[2] = turn * D + (file === 'crate' ? ds * 1.5 : 0); }
/** plants at the foot of the walls: tufts where nobody treads, bushes in the yard and on the empty plot */
function green(): Kind[] {
  const R = seeded(71), weed: At[] = [], nettle: At[] = [], fern: At[] = [], bush: At[] = [], tall: At[] = [], ends: [number, number, number][] = [[LANES.s0, 12, b0 + 0.12], [14, A[0], b0 + 0.12], [A[1], 40, b0 + 0.12], [42, B[0], b0 + 0.12], [LANES.s0, 1, b1 - 0.12]];
  for (const [p, q, w] of ends) for (let s = p + R() * 1.2; s < q; s += 0.7 + R() * 2.2) { const k = R(); (k < 0.62 ? weed : k < 0.86 ? nettle : fern).push([s, w + (w > 20 ? -1 : 1) * R() * 0.16, R() * 6.3, k < 0.62 ? 1.3 + R() * 1.6 : k < 0.86 ? 1.7 + R() * 1.8 : 0.6 + R() * 0.5]); }
  for (const c of [A, B]) for (let w = HALF + 1.4; w < b0 - 0.6; w += 0.9 + R() * 1.7) { weed.push([c[0] + 0.14, w, R() * 6, 1.4 + R()]); if (R() < 0.5) nettle.push([c[1] - 0.16, w + 0.4, R() * 6, 1.6 + R()]); }
  const [p0, p1] = PLACE.plot; for (let i = 0; i < 44; i++) { const s = p0 + 0.8 + R() * (p1 - p0 - 1.6), w = b1 + 1.2 + R() * 10; if (Math.abs(s - (p0 + p1) / 2) < 1.6) continue; (i % 3 ? nettle : weed).push([s, w, R() * 6, 2 + R() * 2.4]); } bush.push([p0 + 1.4, b1 + 10.4, 0, 1.3], [p1 - 1.5, b1 + 9.8, 2, 1.5], [p1 - 1.2, b1 + 5, 4, 1.1]);
  for (let i = 0; i < 26; i++) { const s = 2.8 + R() * 19, e = R() < 0.5; nettle.push([e ? s : 2.4 + R() * 0.5, e ? -29.5 + R() * 0.5 : -16 - R() * 13, R() * 6, 1.6 + R() * 1.5]); } bush.push([3.4, -28.6, 1, 1.4], [21.3, -28.4, 3, 1.5], [21.6, -24.5, 5, 1.1], [18.7, -29, 2, 1.0]); tall.push([5.4, -29.2, 0, 2.6], [7.0, -29.3, 1, 2.9], [9.2, -29.2, 2, 2.4], [11.4, -29.3, 3, 2.8]);
  return [{ file: 'weed', at: weed }, { file: 'nettle', at: nettle }, { file: 'fern', at: fern }, { file: 'shrub', at: bush, box: [0.35, 0.35, 1.2], shade: true }, { file: 'shrub3', at: tall }];
}
const onPlot = (x: number, z: number) => x > wx(PLACE.plot[0]) && x < wx(PLACE.plot[1]) && z < wz(b1 + 0.2) && z > wz(b1 + 12);
/** the soft dark where a box stands on the ground */
export function under(size: [number, number][], place: (i: number, g: THREE.BufferGeometry) => void, /** metres a step, where it follows the stones */ step = 9): THREE.Mesh {
  const n = 48, c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d')!, im = x.createImageData(n, n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = Math.abs(i + 0.5 - n / 2) / (n / 2), b = Math.abs(j + 0.5 - n / 2) / (n / 2), f = (v: number) => { const k = Math.max(0, Math.min(1, (1 - v) / 0.42)); return k * k * (3 - 2 * k); }; im.data[(j * n + i) * 4 + 3] = 255 * f(a) * f(b); } x.putImageData(im, 0, 0);
  const gs = size.map(([w, d], i) => { const q = new THREE.PlaneGeometry(w, d, Math.max(1, Math.round(w / step)), Math.max(1, Math.round(d / step))); q.rotateX(-Math.PI / 2); place(i, q); return q; }), m = new THREE.Mesh(mergeGeometries(gs)!, new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), color: 0x0a0908, transparent: true, opacity: 0.78, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 })); m.renderOrder = 1; airOn(m); return m;
}
export class Dress {
  root = new THREE.Group(); private t = { value: 0 }; /** plain shapes that throw the shadows */ private plain: THREE.BufferGeometry[] = []; /** how much of it is wanted: less from indoors */ reach = 1; /** what grows on the empty plot is there only while it is empty */ private wild: Solid[] = []; private open = true; set plot(on: boolean) { this.open = on; for (const s of this.wild) s.off = !on; } private sets: { I: THREE.InstancedMesh; at: { x: number; y: number; z: number; m: THREE.Matrix4 }[]; far: number; r: number; /** throws its own shadow */ car: boolean }[] = []; private glow: THREE.Group | null = null; /** where the street lamps burn */ lamps: THREE.Vector3[] = [];
  /** Town.top */ top: ((x: number, z: number) => number | null) | null = null;
  constructor(public solids: Solids, public ground: (x: number, z: number) => number) { }
  async load(tl: THREE.TextureLoader, step: (k: number) => void) {
    const L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), all = [...KINDS, ...green()], M = new THREE.Matrix4(), Q = new THREE.Quaternion(), P = new THREE.Vector3(), S = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), poles: THREE.Object3D[] = []; let n = 0;
    await Promise.all(all.map(async (k) => {
      const g = k.file === 'basket' ? new THREE.Group().add(basket()) : (await L.loadAsync('foot/p_' + k.file + '.glb')).scene; g.updateMatrixWorld(true); const box = new THREE.Box3().setFromObject(g, true), mid = box.getCenter(new THREE.Vector3()), at = k.at.map(([s, w, turn = 0, size = 1, h = 0]) => { const x = wx(s), z = wz(w), y = this.ground(x, z) + h; return { m: new THREE.Matrix4().compose(P.set(x, y, z).clone(), Q.setFromAxisAngle(up, turn).clone(), S.setScalar(size).clone()), x, y, z, turn, size }; });
      g.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const mat = m.material as THREE.MeshStandardMaterial, I = new THREE.InstancedMesh(m.geometry, mat, at.length), to = new THREE.Matrix4().makeTranslation(-mid.x, -box.min.y, -mid.z).multiply(m.matrixWorld); if (/lamp.*glass/.test(mat.name)) this.panes.push(mat); if (k.file === 'crate') mat.color.setRGB(0.62, 0.66, 0.68); if (k.file === 'barrel') mat.color.multiply(new THREE.Color(0.80, 0.88, 0.96)); if (k.file === 'board') mat.color.multiply(new THREE.Color(0.62, 0.72, 0.80)); /* old wood, not orange */ if (mat.transparent) { mat.transparent = false; mat.alphaTest = 0.45; mat.depthWrite = true; } if (/weed|nettle|fern|shrub/.test(k.file)) { mat.alphaTest = 0.45; mat.side = THREE.DoubleSide; mat.color.setRGB(0.92, 0.95, 0.86); } at.forEach((a, i) => I.setMatrixAt(i, M.copy(a.m).multiply(to))); I.name = 'p_' + k.file; I.castShadow = /car/.test(k.file); I.receiveShadow = true; I.frustumCulled = false; this.root.add(I); if (k.file === 'lamp') poles.push(I); /* too thin to hide you: never cut in two */ this.sets.push({ I, at: at.map((a) => ({ x: a.x, y: a.y, z: a.z, m: a.m.clone().multiply(to) })), far: k.shade ? 80 : /bucket|basket|ladder|planter/.test(k.file) ? 45 : k.file === 'shrub3' ? 40 : 26, r: k.file === 'car' || k.file === 'cart' ? 3 : 1.2, car: /car/.test(k.file) }); });
      if (k.box) for (const a of at) { const [hx, hz, h] = k.box, one = this.solids.add({ x: a.x, z: a.z, turn: a.turn, hx: hx * a.size, hz: hz * a.size, y0: a.y, y1: a.y + h * a.size, thin: k.file === 'lamp', round: k.file === 'barrel' ? 0.44 * a.size : k.file === 'bucket' ? k.box[0] * a.size : undefined, /* what reaches your chest keeps the camera on your side of it */ small: !/^(car|cart)$/.test(k.file) && a.y + h * a.size - Y < 0.95 }); if (onPlot(a.x, a.z)) this.wild.push(one); }
      if (k.shade && k.box && !/car/.test(k.file)) for (const a of at) { const [hx, hz, h] = k.box, pole = k.file === 'lamp', q = k.file === 'barrel' ? new THREE.CylinderGeometry(hx * 0.92, hx * 0.92, h, 10) : pole ? new THREE.CylinderGeometry(0.05, 0.08, h, 6) : new THREE.BoxGeometry(hx * 2, h, hz * (k.file === 'bench' ? 1 : 2)); if (pole) this.plain.push(new THREE.BoxGeometry(0.3, 0.55, 0.3).translate(a.x, a.y + 3.45, a.z)); q.translate(0, h / 2, 0); q.applyMatrix4(a.m); this.plain.push(q); }
      if (k.file === 'lamp') this.lamps = at.map((a) => new THREE.Vector3(a.x, a.y + 3.45, a.z)); step(++n / all.length);
    }));
    this.root.add(shadeOnly(new THREE.Mesh(mergeGeometries(this.plain)!, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })))); this.plain = []; this.root.add(mortar(wx, wz)); { this.root.add(sideGate(wx, wz, Y)); const g = SIDE_GATE; /* its open leaves */ for (const s of [g.s0 + 0.2, g.s1 - 0.2]) this.solids.add({ x: wx(s), z: wz(g.w - 0.5), turn: 0, hx: 0.07, hz: 0.6, y0: Y, y1: Y + g.h, thin: true }); } await this.washing(tl); this.root.add(signs(wx, wz, Y), litter(wx, wz, Y, DEEP.near ? (x, z) => (Math.abs(z - wz(0)) < 5.2 ? this.top?.(x, z) ?? this.solids.ground(x, z) - Y : 0) : undefined), churchwork(wx, wz, Y)); for (const [s, w, hx, hz, h] of [...STAND, ...PIERS]) this.solids.add({ x: wx(s), z: wz(w), turn: 0, hx, hz, y0: Y, y1: Y + h, small: true }); for (const [s, w, hx, hz, h] of PIPES) this.solids.add({ x: wx(s), z: wz(w), turn: 0, hx, hz, y0: Y, y1: Y + h, thin: true }); for (const o of [...this.root.children]) if (!poles.includes(o)) seeThrough(o); airOn(this.root); this.contact(); 
  }
  /** washing across the back lane and in your yard: it hangs from its line and moves in the wind */
  private async washing(tl: THREE.TextureLoader) {
    const X = (s: number, w: number, h: number) => new THREE.Vector3(wx(s), Y + h, wz(w)), white = 0xefeee9, cream = 0xe0dacb, blue = 0xa3b2c0;
    const { root, hang } = await washing(tl, [
      { a: X(18.9, b0 - 0.1, 4.1), b: X(18.0, b1 + 0.4, 4.2), wear: [['sheet', white], ['shirt_b', white, 1], ['towel', cream]] },
      { a: X(36.6, b0 - 0.1, 3.45), b: X(37.4, b1 + 0.4, 3.45), wear: [['shirt_a', cream], ['trousers', 0x5a5650], ['sheet_b', white]] },
      { a: X(48.8, b0 - 0.1, 3.5), b: X(47.9, b1 + 0.4, 3.5), wear: [['towel', white, 2], ['shirt_b', blue], ['sock', 0x6b655c], ['sock', 0x6b655c], ['sheet_b', cream]] }, /* none across the side passages: a sheet there hangs right in front of your eyes */
      { a: X(15.9, -21.4, 2.14), b: X(21.0, -22.0, 2.14), wear: [['shirt_a', white, 1], ['trousers', 0x625e57], ['towel', white, 2], ['sock', 0x8b867f], ['sock', 0x8b867f], ['sheet_b', white]], sag: 0.24 },
    ], this.t);
    this.root.add(root); /* nobody walks through wet linen: he goes round it */ const y = hang[3]; this.solids.add({ x: y.x, z: y.z, turn: y.turn, hx: y.hx, hz: 0.20, y0: Y + 0.4, y1: y.top, thin: true, fill: true });
    // two poles carry the line in your yard
    const pole = [[15.9, -21.4], [21.0, -22.0]].map(([s, w]) => { const g = new THREE.CylinderGeometry(0.035, 0.045, 2.24, 7); g.translate(wx(s), Y + 1.12, wz(w)); this.solids.add({ x: wx(s), z: wz(w), turn: 0, hx: 0.05, hz: 0.05, y0: Y, y1: Y + 2.2, thin: true }); const c = new Float32Array(g.getAttribute('position').count * 3); for (let i = 0; i < c.length; i += 3) c.set([0.20, 0.175, 0.145], i); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); return g; }); const pm = new THREE.Mesh(mergeGeometries(pole)!, earthy()); /* weathered wood */ pm.castShadow = pm.receiveShadow = true; this.root.add(pm);
  }
  /** the soft dark under whatever stands on the ground: without it things float */
  private contact() {
    const all = KINDS.filter((k) => k.box && k.file !== 'ladder').flatMap((k) => k.at.filter((a) => !a[4]).map(([s, w, turn = 0, size = 1]) => { const e = /^car/.test(k.file) ? 0.47 : 0.3; return { x: wx(s), z: wz(w), turn, w: (k.box![0] * 2 + e) * size, d: (k.box![1] * 2 + e) * size }; }));
    this.root.add(under(all.map((a) => [a.w, a.d]), (i, g) => { const a = all[i]; g.rotateY(a.turn); g.translate(a.x, this.ground(a.x, a.z) + 0.022, a.z); }));
  }
  /** a flame in each lamp and the warm round of light on the stones below it */
  private burn() {
    const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d')!, r = x.createRadialGradient(32, 32, 0, 32, 32, 32); for (const [k, a] of [[0, 1], [0.05, 0.62], [0.13, 0.24], [0.3, 0.08], [0.6, 0.02], [1, 0]]) r.addColorStop(k, `rgba(255,255,255,${a})`); x.fillStyle = r; x.fillRect(0, 0, 64, 64); const map = new THREE.CanvasTexture(c), g = new THREE.Group();
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.Float32BufferAttribute(this.lamps.flatMap((p) => p.toArray()), 3)); const f = new THREE.Points(pg, new THREE.PointsMaterial({ map, color: new THREE.Color(2.7, 1.35, 0.48), size: 1.7, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, polygonOffset: true, polygonOffsetFactor: -20, polygonOffsetUnits: -200 })); f.frustumCulled = false; g.add(f);
    const pools = this.lamps.map((p) => { const q = new THREE.PlaneGeometry(11, 11); q.rotateX(-Math.PI / 2); q.translate(p.x, p.y - 3.45 + 0.03, p.z); return q; }), m = new THREE.Mesh(mergeGeometries(pools)!, new THREE.MeshBasicMaterial({ map, color: new THREE.Color(0.75, 0.36, 0.12), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); m.name = 'pool'; if (!DEEP.near) g.add(m); /* the new road carries the lamps' light itself; a flat sheet would be cut by its crown */ this.root.add(g); return g;
  }
  /** the lamps burn when it is dusk */
  private panes: THREE.MeshStandardMaterial[] = [];
  private stone?: THREE.Mesh;
  update(dt: number, dusk: number, cam: THREE.Camera) {
    for (const m of this.panes) { m.emissive.setRGB(1, 0.60, 0.25); m.emissiveIntensity = 1.7 * dusk; } this.stone ??= this.root.getObjectByName('churchstone') as THREE.Mesh | undefined; if (this.stone) (this.stone.material as THREE.MeshStandardMaterial).color.setRGB(1 - 0.50 * dusk, 1 - 0.47 * dusk, 1 - 0.38 * dusk); /* the buttress darkens with the wall behind it */
    // only what is near and in view is sent to be drawn; close behind you a thing may still throw its shadow into the picture
    const c = cam.position, f = cam.getWorldDirection(new THREE.Vector3()).setY(0).normalize(); for (const s of this.sets) { let n = 0, near = 1e9; for (const a of s.at) { if (!this.open && onPlot(a.x, a.z)) continue; const x = a.x - c.x, z = a.z - c.z, d = Math.hypot(x, z), on = x * f.x + z * f.z; if (d > s.far * this.reach || d > 7 && on < d * 0.55 - s.r) continue; s.I.setMatrixAt(n++, a.m); near = Math.min(near, d); } s.I.visible = n > 0; if (s.car) s.I.castShadow = near < 22; if (n !== s.I.count || n) { s.I.count = n; s.I.instanceMatrix.needsUpdate = true; } }
    this.t.value += dt; if (!this.glow && this.lamps.length && dusk > 0.02) this.glow = this.burn(); if (this.glow) { this.glow.visible = dusk > 0.02; for (const m of this.glow.children) ((m as THREE.Points).material as THREE.PointsMaterial).opacity = dusk * (m.name === 'pool' ? 0.5 : 1); }
  }
}

/** dark mortar behind the corner stones of every house: between them and the wall lay a gap of a centimetre, and the sky shone through it.
    Along the street, from the middle of the road to the front, length, depth, height (tools/game/walkstreet/plan.py) */
const HOUSES = [[-7, 6.7, 8, 8.6, 9.3], [1, 6.86, 8.3, 8.6, 6.4], [16.3, 6.7, 10.7, 8.6, 9.15], [31.2, 6.7, 7.4, 8.6, 9.45], [38.6, 6.86, 7, 8.6, 6.4], [45.6, 6.75, 7.6, 8.6, 9.15], [53.2, 6.92, 7.2, 8.6, 6.6], [64.4, 6.7, 9.2, 8.6, 9.3], [-7, -6.7, 7, 8.6, 9.6], [0, -6.54, 7.8, 8.6, 6.4], [22.6, -6.7, 8.6, 8.6, 9.3], [31.2, -6.54, 7.6, 8.6, 6.5], [38.8, -6.65, 9.2, 8.6, 9.15], [48, -6.48, 8.2, 8.6, 9.45], [56.2, -6.7, 8.8, 8.6, 6.6], [65, -6.54, 8.6, 8.6, 9.3], [11, 22.7, 12, 7.6, 6], [35.5, 22.7, 10, 7.6, 6.1], [45.5, 22.86, 10.3, 7.6, 6], [55.8, 22.75, 10.2, 7.6, 6.2]];
function mortar(wx: (s: number) => number, wz: (w: number) => number) {
  const parts: THREE.BufferGeometry[] = [], post = (s: number, w: number, h: number) => { const g = new THREE.BoxGeometry(0.2, h - 0.1, 0.2); g.translate(wx(s), Y + (h - 0.1) / 2, wz(w)); parts.push(g); };
  for (const [s, w, long, deep, h] of HOUSES) { if (w < 10 && (w > 0 ? DEEP.far : DEEP.near)) continue; /* the new houses are closed there */ const e = Math.sign(w), front = w - e * 0.014, back = w + e * (deep + 0.014); for (const u of [s + 0.106, s + long - 0.106]) { post(u, front + e * 0.1, h); if (e > 0 && w < 10) post(u, back - e * 0.1, h); } }
  /* the new shops: a dark board behind the joint of name board and moulding, where the sky showed as a white line */
  for (const [s, w, long] of HOUSES) if (Math.abs(w) < 10 && (w > 0 ? (DEEP.far ? [1, 16.3, 38.6, 53.2] : []) : DEEP.near ? [22.6, 38.8, 56.2, 65] : []).includes(s)) { const g = new THREE.BoxGeometry(long - 0.5, 0.30, 0.02); g.translate(wx(s + long / 2), Y + 3.32, wz(w - Math.sign(w) * 0.05)); parts.push(g); }
  /* and inside every new house, unseen, a dark sheet along each party wall and one behind the front: looking along the street through a hair's breadth between two of its pieces you meet them, not the sky */
  const sheet = (long: number, h: number, s: number, w: number, across: boolean) => { const g = new THREE.PlaneGeometry(long, h); if (across) g.rotateY(Math.PI / 2); g.translate(wx(s), Y + h / 2, wz(w)); parts.push(g); };
  for (const [s, w, long, deep, h] of HOUSES) if (Math.abs(w) < 10 && (w > 0 ? DEEP.far : DEEP.near)) { const e = Math.sign(w), d = deep - 0.5; for (const u of [s + 0.15, s + long - 0.15]) sheet(d, h - 0.1, u, w + e * (0.18 + d / 2), true); sheet(long - 0.3, h - 0.1, s + long / 2, w + e * 1.6, false); }
  const m = new THREE.MeshLambertMaterial({ color: 0x2a231c, side: THREE.DoubleSide }); const o = new THREE.Mesh(mergeGeometries(parts)!, m); airOn(o); return o;
}
