import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn, seeded } from '../next/cine';
import { scan } from '../next/place';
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
  { file: 'barrel', box: [0.36, 0.36, 0.87], shade: true, at: [[4.2, near, 10], [5.0, near + 0.05, 70], [26.2, far, 0], [31.9, far + 0.1, 40, 1.05], [31.7, far - 0.75, 200], [52.2, near, 0], [53.0, near, 90], [66, far, 0], [24.2, b0 + 0.55, 0], [25.1, b0 + 0.5, 80], [44, b0 + 0.5, 20], [44.85, b0 + 0.55, 120], [59.4, b1 - 0.5, 0], [6.4, b1 - 0.55, 0], [A[1] - 0.6, 11.6, 0], [B[0] + 0.55, 13.4, 0], [B[0] + 0.6, 14.2, 50], [4.0, -24.5, 0]].map((a) => [a[0], a[1], (a[2] ?? 0) * D, a[3] ?? 1]) as At[] },
  { file: 'crate', box: [0.41, 0.2, 0.34], shade: true, at: [...stack(8.1, far + 0.05, 0, 1.25), ...stack(17.2, far, 90, 1.2), ...stack(39.6, near + 0.1, 0, 1.3), [40.9, near, 12, 1.3], ...stack(27.6, 15.2, 90, 1.3), ...stack(51.5, b0 + 0.4, 0, 1.3), [52.8, b0 + 0.4, -8, 1.3], ...stack(35.8, b1 - 0.5, 4, 1.3), [2.6, b0 + 0.4, 0, 1.3], [70.5, near, 5, 1.3], ...stack(64, 9.6, 90, 1.25), [50.6, -1.28, 0, 1.0], [50.6, -1.7, 0, 1.0], [50.6, -1.28, 0, 1.0, 0.34], [50.6, -1.7, 0, 1.0, 0.34]].map((a) => [a[0], a[1], (a[2] ?? 0) * D, a[3] ?? 1, a[4] ?? 0]) as At[] },
  { file: 'bench', box: [0.58, 0.25, 0.45], shade: true, at: [[36.5, near + 0.05, 0, 1.15], [58, near + 0.05, 0, 1.15], [22.9, far + 0.05, 180 * D, 1.15], [48.5, far + 0.05, 180 * D, 1.15], [12.5, -25.8, 0, 1.15]] },
  { file: 'planter', box: [0.46, 0.21, 0.42], at: [[33.6, near + 0.05, 0], [34.7, near + 0.05, Math.PI], [46.2, near, 0], [35.2, far + 0.1, 0], [36.2, far + 0.1, Math.PI], [56.5, far + 0.1, 0], [69, far + 0.1, 0], [23.6, near, 0], [16.4, -28.7, 0], [15.3, -28.7, Math.PI], [14.2, -28.7, 0]] },
  { file: 'lamp', box: [0.13, 0.13, 3.8], shade: true, at: [[-3, -5.35], [24.6, -5.35], [42, -5.35], [60, -5.35], [7, 5.35, Math.PI], [25.2, 5.35, Math.PI], [51, 5.35, Math.PI], [68, 5.35, Math.PI], [17.2, b1 - 0.35, Math.PI], [57.5, b0 + 0.35]] },
  { file: 'ladder', box: [0.4, 0.22, 1.3], at: [[43.4, near + 0.2, 0.2, 1.3], [38.2, b0 + 0.5, 0, 1.3]] },
  { file: 'bucket', at: [[6.0, near], [32.6, far], [45.7, b0 + 0.5], [5.2, b1 - 0.5], [3.4, -23.9], [44.6, near + 0.1]] },
  { file: 'basket', at: [[9.0, far + 0.05, 0.3, 1.4], [52.4, near + 0.02, 0.2, 1.2, 0.87], [13.4, -20.4, 0.5, 1.7], [21.6, b1 - 0.6, 1, 1.5]] },
  { file: 'board', box: [0.45, 0.3, 1.4], shade: true, at: [[17.9, 5.2, -1.9, 0.86], [54.5, -5.3, 1.9, 0.86]] },
  { file: 'car', box: [1.95, 0.78, 1.5], shade: true, at: [[47.5, 3.9, 0, 1]] },
  { file: 'cart', box: [1.4, 0.85, 1.1], shade: true, at: [[56, -3.7, 0.06, 1], [12, b1 - 1.1, Math.PI, 0.95]] },
];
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
export class Dress {
  root = new THREE.Group(); private t = { value: 0 }; /** plain shapes that throw the shadows */ private plain: THREE.BufferGeometry[] = []; /** how much of it is wanted: less from indoors */ reach = 1; /** what grows on the empty plot is there only while it is empty */ private wild: Solid[] = []; private open = true; set plot(on: boolean) { this.open = on; for (const s of this.wild) s.off = !on; } private sets: { I: THREE.InstancedMesh; at: { x: number; y: number; z: number; m: THREE.Matrix4 }[]; far: number; r: number }[] = []; private glow: THREE.Group | null = null; /** where the street lamps burn */ lamps: THREE.Vector3[] = [];
  constructor(public solids: Solids, public ground: (x: number, z: number) => number) { }
  async load(tl: THREE.TextureLoader, step: (k: number) => void) {
    const L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), all = [...KINDS, ...green()], M = new THREE.Matrix4(), Q = new THREE.Quaternion(), P = new THREE.Vector3(), S = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0); let n = 0;
    await Promise.all(all.map(async (k) => {
      const g = (await L.loadAsync('foot/p_' + k.file + '.glb')).scene; g.updateMatrixWorld(true); const box = new THREE.Box3().setFromObject(g), mid = box.getCenter(new THREE.Vector3()), at = k.at.map(([s, w, turn = 0, size = 1, h = 0]) => { const x = wx(s), z = wz(w), y = this.ground(x, z) + h; return { m: new THREE.Matrix4().compose(P.set(x, y, z).clone(), Q.setFromAxisAngle(up, turn).clone(), S.setScalar(size).clone()), x, y, z, turn, size }; });
      g.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const mat = m.material as THREE.MeshStandardMaterial, I = new THREE.InstancedMesh(m.geometry, mat, at.length), to = new THREE.Matrix4().makeTranslation(-mid.x, -box.min.y, -mid.z).multiply(m.matrixWorld); if (k.file === 'crate') mat.color.setRGB(0.62, 0.66, 0.68); if (mat.transparent) { mat.transparent = false; mat.alphaTest = 0.45; mat.depthWrite = true; } if (/weed|nettle|fern|shrub/.test(k.file)) { mat.alphaTest = 0.45; mat.side = THREE.DoubleSide; mat.color.setRGB(0.92, 0.95, 0.86); } at.forEach((a, i) => I.setMatrixAt(i, M.copy(a.m).multiply(to))); I.castShadow = /car/.test(k.file); I.receiveShadow = true; I.frustumCulled = false; this.root.add(I); this.sets.push({ I, at: at.map((a) => ({ x: a.x, y: a.y, z: a.z, m: a.m.clone().multiply(to) })), far: k.shade ? 80 : /bucket|basket|ladder|planter/.test(k.file) ? 45 : k.file === 'shrub3' ? 40 : 26, r: k.file === 'car' || k.file === 'cart' ? 3 : 1.2 }); });
      if (k.box) for (const a of at) { const [hx, hz, h] = k.box, one = this.solids.add({ x: a.x, z: a.z, turn: a.turn, hx: hx * a.size, hz: hz * a.size, y0: a.y, y1: a.y + h * a.size, thin: k.file === 'lamp' }); if (onPlot(a.x, a.z)) this.wild.push(one); }
      if (k.shade && k.box && !/car/.test(k.file)) for (const a of at) { const [hx, hz, h] = k.box, pole = k.file === 'lamp', q = k.file === 'barrel' ? new THREE.CylinderGeometry(hx * 0.92, hx * 0.92, h, 10) : pole ? new THREE.CylinderGeometry(0.05, 0.08, h, 6) : new THREE.BoxGeometry(hx * 2, h, hz * (k.file === 'bench' ? 1 : 2)); if (pole) this.plain.push(new THREE.BoxGeometry(0.3, 0.55, 0.3).translate(a.x, a.y + 3.45, a.z)); q.translate(0, h / 2, 0); q.applyMatrix4(a.m); this.plain.push(q); }
      if (k.file === 'lamp') this.lamps = at.map((a) => new THREE.Vector3(a.x, a.y + 3.45, a.z)); step(++n / all.length);
    }));
    this.root.add(shadeOnly(new THREE.Mesh(mergeGeometries(this.plain)!, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })))); this.plain = []; this.washing(tl); airOn(this.root);
  }
  /** washing across the back lane and in your yard: it hangs from its line and moves in the wind */
  private washing(tl: THREE.TextureLoader) {
    const R = seeded(9), cols = [0xe9e3d4, 0xd8cdb6, 0xb9bdbd, 0xc9b79a, 0xa98a78, 0xeae6dc], gs: THREE.BufferGeometry[] = [], ropes: number[] = [], c = new THREE.Color();
    const line = (a: THREE.Vector3, b: THREE.Vector3) => { const sag = (k: number) => new THREE.Vector3().lerpVectors(a, b, k).add(new THREE.Vector3(0, -0.22 * 4 * k * (1 - k), 0)), len = a.distanceTo(b), dir = b.clone().sub(a).setY(0).normalize(); for (let i = 0; i < 10; i++) ropes.push(...sag(i / 10).toArray(), ...sag((i + 1) / 10).toArray()); let d = 0.35 + R() * 0.3; while (d < len - 0.9) { const w = 0.45 + R() * 0.75, h = 0.6 + R() * 0.75; if (d + w > len - 0.3) break; const g = new THREE.PlaneGeometry(w, h, 6, 6), p = g.getAttribute('position'), u = g.getAttribute('uv'), col = new Float32Array(p.count * 3), hang = new Float32Array(p.count); c.set(cols[Math.floor(R() * cols.length)]); const f = R() * 6; for (let i = 0; i < p.count; i++) { const x = p.getX(i) + w / 2, y = h / 2 - p.getY(i), q = sag((d + x) / len), fold = Math.sin(x * 17 + f) * 0.022 * Math.min(1, y * 3), nx = -dir.z; p.setXYZ(i, q.x + nx * fold, q.y - y, q.z + dir.x * fold); u.setXY(i, x * 2, y * 2); c.toArray(col, i * 3); hang[i] = y; } g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setAttribute('hang', new THREE.BufferAttribute(hang, 1)); g.computeVertexNormals(); gs.push(g); d += w + 0.12 + R() * 0.35; } };
    const X = (s: number, w: number, h: number) => new THREE.Vector3(wx(s), Y + h, wz(w)); line(X(9.5, b0 - 0.1, 2.95), X(8.6, b1 + 0.4, 3.1)); line(X(36.6, b0 - 0.1, 3.0), X(37.4, b1 + 0.4, 3.0)); line(X(48.8, b0 - 0.1, 3.1), X(47.9, b1 + 0.4, 3.0)); line(X(A[0] - 0.1, 12.4, 3.6), X(A[1] + 0.1, 12.9, 3.5)); line(X(7.2, -18.2, 2.05), X(12.6, -18.8, 2.05));
    const m = new THREE.MeshStandardMaterial({ normalMap: scan(tl, 'next/home/linen_n', false, 1), vertexColors: true, roughness: 0.95, side: THREE.DoubleSide }), T = this.t; m.onBeforeCompile = (s) => { s.uniforms.uT = T; s.vertexShader = 'uniform float uT;attribute float hang;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nfloat hh=hang*hang;transformed+=normal*hh*(.10*sin(uT*1.7+position.x*1.3+position.z)+.05*sin(uT*3.9+position.x*4.+hang*3.));'); }; m.customProgramCacheKey = () => 'washing';
    const o = new THREE.Mesh(mergeGeometries(gs)!, m); o.castShadow = true; this.root.add(o); const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.Float32BufferAttribute(ropes, 3)); this.root.add(new THREE.LineSegments(rg, new THREE.LineBasicMaterial({ color: 0x2b2620 })));
    // two poles carry the line in your yard
    const pole = [[7.2, -18.2], [12.6, -18.8]].map(([s, w]) => { const g = new THREE.CylinderGeometry(0.035, 0.045, 2.15, 7); g.translate(wx(s), Y + 1.07, wz(w)); this.solids.add({ x: wx(s), z: wz(w), turn: 0, hx: 0.05, hz: 0.05, y0: Y, y1: Y + 2.1, thin: true }); return g; }); const pm = new THREE.Mesh(mergeGeometries(pole)!, new THREE.MeshStandardMaterial({ color: 0x5a4a38, roughness: 0.9 })); pm.castShadow = true; this.root.add(pm);
  }
  /** a flame in each lamp and the warm round of light on the stones below it */
  private burn() {
    const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d')!, r = x.createRadialGradient(32, 32, 0, 32, 32, 32); for (const [k, a] of [[0, 1], [0.12, 0.62], [0.35, 0.2], [0.7, 0.045], [1, 0]]) r.addColorStop(k, `rgba(255,255,255,${a})`); x.fillStyle = r; x.fillRect(0, 0, 64, 64); const map = new THREE.CanvasTexture(c), g = new THREE.Group();
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.Float32BufferAttribute(this.lamps.flatMap((p) => p.toArray()), 3)); const f = new THREE.Points(pg, new THREE.PointsMaterial({ map, color: new THREE.Color(5, 2.5, 0.85), size: 1.5, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, polygonOffset: true, polygonOffsetFactor: -20, polygonOffsetUnits: -200 })); f.frustumCulled = false; g.add(f);
    const pools = this.lamps.map((p) => { const q = new THREE.PlaneGeometry(11, 11); q.rotateX(-Math.PI / 2); q.translate(p.x, p.y - 3.45 + 0.03, p.z); return q; }), m = new THREE.Mesh(mergeGeometries(pools)!, new THREE.MeshBasicMaterial({ map, color: new THREE.Color(0.75, 0.36, 0.12), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); m.name = 'pool'; g.add(m); this.root.add(g); return g;
  }
  /** the lamps burn when it is dusk */
  update(dt: number, dusk: number, cam: THREE.Camera) {
    // only what is near and in view is sent to be drawn; close behind you a thing may still throw its shadow into the picture
    const c = cam.position, f = cam.getWorldDirection(new THREE.Vector3()).setY(0).normalize(); for (const s of this.sets) { let n = 0; for (const a of s.at) { if (!this.open && onPlot(a.x, a.z)) continue; const x = a.x - c.x, z = a.z - c.z, d = Math.hypot(x, z), on = x * f.x + z * f.z; if (d > s.far * this.reach || d > 7 && on < d * 0.55 - s.r) continue; s.I.setMatrixAt(n++, a.m); } s.I.visible = n > 0; if (n !== s.I.count || n) { s.I.count = n; s.I.instanceMatrix.needsUpdate = true; } }
    this.t.value += dt; if (!this.glow && this.lamps.length && dusk > 0.02) this.glow = this.burn(); if (this.glow) { this.glow.visible = dusk > 0.02; for (const m of this.glow.children) ((m as THREE.Points).material as THREE.PointsMaterial).opacity = dusk * (m.name === 'pool' ? 0.5 : 1); }
  }
}
