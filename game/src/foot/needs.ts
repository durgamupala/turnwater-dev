import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { Take } from './take';
import { Under, type Thing } from './under';
/* What a recorded movement needs to stand there: the chair she sits down on, the box she lifts, the steps she climbs. Each thing stands where take.ts says her body meets it. */
const V = () => new THREE.Vector3();
/** one plank or stone, with the picture laid on it in its real size, m a picture, along its longest side */
function slabOf(w: number, h: number, d: number, x: number, y: number, z: number, real: number, r = 0.004): THREE.BufferGeometry {
  const g = new RoundedBoxGeometry(w, h, d, 2, Math.min(r, w / 2.2, h / 2.2, d / 2.2)).toNonIndexed(), p = g.getAttribute('position'), n = g.getAttribute('normal'), u = new Float32Array(p.count * 2), long = w >= h && w >= d ? 0 : h >= d ? 1 : 2, o = Math.sin(x * 91 + y * 37 + z * 53) * 7;
  for (let i = 0; i < p.count; i++) { const N = [Math.abs(n.getX(i)), Math.abs(n.getY(i)), Math.abs(n.getZ(i))], P = [p.getX(i), p.getY(i), p.getZ(i)], f = N.indexOf(Math.max(...N)), ax = [0, 1, 2].filter((k) => k !== f), a = ax.includes(long) ? long : ax[0], b = ax.find((k) => k !== a)!; u[i * 2] = P[b] / real + o; u[i * 2 + 1] = P[a] / real + o * 0.37; }
  g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); g.deleteAttribute('uv1'); return g.translate(x, y, z);
}
export class Needs {
  readonly o = new THREE.Group(); /** the shade close under her and her things */ readonly under = new Under(); private chair: THREE.Object3D | null = null; private box: THREE.Mesh | null = null; private steps: THREE.Mesh | null = null; private wood!: THREE.MeshStandardMaterial; private stone!: THREE.MeshStandardMaterial; private take: Take | null = null; private seat = 0.45;
  async load(gl: THREE.WebGLRenderer) {
    const tl = new THREE.TextureLoader(), pic = async (f: string, col: boolean) => { const t = await tl.loadAsync('next/home/' + f); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; if (col) t.colorSpace = THREE.SRGBColorSpace; return t; }, kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(gl);
    const [wood, woodN, stone, stoneN, g] = await Promise.all([pic('pine_d.webp', true), pic('wood_n.webp', false), pic('slate_d.webp', true), pic('slate_n.webp', false), new GLTFLoader().setKTX2Loader(kt).setMeshoptDecoder(MeshoptDecoder).loadAsync('next/home/dining_chair.glb')]); kt.dispose();
    this.wood = new THREE.MeshStandardMaterial({ map: wood, normalMap: woodN, roughness: 0.85, color: 0xd9b48a }); this.stone = new THREE.MeshStandardMaterial({ map: stone, normalMap: stoneN, roughness: 0.9, color: 0xcdbfa8 }); this.chair = g.scene; this.chair.traverse((x) => { x.castShadow = x.receiveShadow = true; const m = (x as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (m?.color) m.color.multiplyScalar(0.7); }); this.chair.updateMatrixWorld(true); { const q = V(), far = new Map<string, [number, number]>(); this.chair.traverse((x) => { const m = x as THREE.Mesh; if (!m.isMesh) return; const p = m.geometry.getAttribute('position'); for (let i = 0; i < p.count; i++) { q.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); if (q.y > 0.03) continue; const k = `${q.x > 0}${q.z > 0}`, b = far.get(k); if (!b || Math.hypot(q.x, q.z) > Math.hypot(...b)) far.set(k, [q.x, q.z]); } }); this.legs = [...far.values()].map(([x, z]) => [x * 0.95, z * 0.95]); } const hit = new THREE.Raycaster(new THREE.Vector3(0, 0.7, 0), new THREE.Vector3(0, -1, 0)).intersectObject(this.chair, true)[0]; if (hit) this.seat = hit.point.y;
  }
  /** what this movement needs, where the figure starts it */
  show(t: Take | null, at: { x: number; y: number; z: number; yaw: number }) {
    this.take = t; this.o.clear(); this.o.add(this.under.o); this.under.tops((t?.slabs ?? []).map((b) => ({ x: (b.x0 + b.x1) / 2, y: b.y, z: (b.z0 + b.z1) / 2, w: b.x1 - b.x0 + 0.27, d: b.z1 - b.z0 - 0.02 }))); this.box = this.steps = null; if (!t) return; this.o.position.set(at.x, at.y, at.z); this.o.rotation.y = at.yaw;
    if (t.chair && this.chair) { const c = t.chair; this.chair.position.set(c.x, 0, c.z); this.chair.rotation.y = c.yaw; this.chair.scale.setScalar(c.y / this.seat); this.o.add(this.chair); }
    if (t.box) { const [w, h, d] = t.box.size, P: THREE.BufferGeometry[] = [], k = 0.012, n = 3, s = h / n, R = 0.5; for (let i = 0; i < n; i++) { const y = -h / 2 + s * (i + 0.5); P.push(slabOf(w, s - 0.003, k, 0, y, d / 2 - k / 2, R, 0.002), slabOf(w, s - 0.003, k, 0, y, -d / 2 + k / 2, R, 0.002), slabOf(k, s - 0.003, d - 2 * k, w / 2 - k / 2, y, 0, R, 0.002), slabOf(k, s - 0.003, d - 2 * k, -w / 2 + k / 2, y, 0, R, 0.002)); }
      for (const x of [-1, 1]) for (const z of [-1, 1]) P.push(slabOf(0.024, h - 0.004, 0.024, x * (w / 2 - k - 0.012), 0, z * (d / 2 - k - 0.012), R, 0.002)); for (let i = 0; i < 3; i++) P.push(slabOf(w - 2 * k, k, d / 3 - 0.006, 0, -h / 2 + k / 2 + 0.002, (i - 1) * d / 3, R, 0.002)); this.box = new THREE.Mesh(mergeGeometries(P), this.wood); this.box.castShadow = this.box.receiveShadow = true; this.o.add(this.box); }
    if (t.slabs.length) { const P = t.slabs.map((b) => slabOf(b.x1 - b.x0 + 0.3, b.y, b.z1 - b.z0, (b.x0 + b.x1) / 2, b.y / 2, (b.z0 + b.z1) / 2, 1.2, 0.012)); this.steps = new THREE.Mesh(mergeGeometries(P), this.stone); this.steps.castShadow = this.steps.receiveShadow = true; this.o.add(this.steps); }
    this.o.traverse((x) => { if ((x as THREE.Mesh).isMesh && x.castShadow) x.layers.enable(6); /* thrift.ts */ }); this.step(0);
  }
  step(t: number) { const b = this.take?.box; if (!b || !this.box) return; const f = Math.min(this.take!.n - 1.001, Math.max(0, t * this.take!.fps)), i = Math.floor(f), u = f - i, m = (k: number) => b.way[i * 5 + k] + (b.way[i * 5 + 5 + k] - b.way[i * 5 + k]) * u; this.box.position.copy(V().set(m(0), m(1), m(2))); this.box.rotation.y = m(3); }
  /** what stands on the ground beside her, in the world */
  things(): Thing[] {
    const t = this.take, out: Thing[] = []; if (!t) return out; this.o.updateMatrixWorld(true); const yaw = this.o.rotation.y, put = (p: THREE.Vector3, w: number, d: number, h: number, turn: number) => { p.applyMatrix4(this.o.matrixWorld); out.push({ x: p.x, y: p.y, z: p.z, w, d, h, yaw: yaw + turn }); };
    if (t.box && this.box) { const [w, h, d] = t.box.size; put(this.box.position.clone().add(new THREE.Vector3(0, -h / 2, 0)), w / 2, d / 2, h, this.box.rotation.y); }
    if (t.chair) { const c = t.chair, k = Math.cos(c.yaw), s = Math.sin(c.yaw), at = (x: number, z: number, y: number) => new THREE.Vector3(c.x + x * k + z * s, y, c.z + z * k - x * s); put(at(0, 0, c.y - 0.04), 0.2, 0.2, 0.04, c.yaw); for (const [x, z] of this.legs) put(at(x, z, 0), 0.018, 0.018, c.y, c.yaw); }
    for (const b of t.slabs) put(new THREE.Vector3((b.x0 + b.x1) / 2, 0, (b.z0 + b.z1) / 2), (b.x1 - b.x0) / 2 + 0.15, (b.z1 - b.z0) / 2, b.y, 0);
    return out;
  }
  /** where the chair's four legs meet the floor */ private legs: [number, number][] = [];
}
