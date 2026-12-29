import { thingSet } from '../../foot/cloths';
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { airOn } from '../../next/cine';
import { under } from '../../foot/dress';
import type { Thing } from '../things';
import type { Walls } from './walls';
/* The loose things of street, yard, lane and bridge: each fills its box of the list, is called by its id and stands with its middle at the middle of the box's foot, so that a hand can take it. */
export class Props {
  root = new THREE.Group(); private wicker?: ReturnType<typeof thingSet>; private pics: Record<string, Promise<THREE.Texture>> = {}; private mats: Record<string, THREE.Material> = {}; private shade: [Thing, number][] = [];
  constructor(private W: Walls, private list: Thing[]) { this.root.name = 'props'; }
  thing(id: string): Thing { const t = this.list.find((q) => q.id === id); if (!t) throw new Error(`${id} is not on the list`); return t; }
  private put(id: string, o: THREE.Object3D, floor = 0) { const t = this.thing(id); o.name = id; o.position.set(t.x, t.y ?? floor, t.z); o.rotation.y = t.turn ?? 0; o.traverse((q) => { const m = q as THREE.Mesh; if (m.isMesh) { m.castShadow = m.receiveShadow = true; airOn(m); } }); this.root.add(o); if ((t.y ?? 0) <= 0.35 && !t.soft) this.shade.push([t, t.y ?? floor]); return o; }
  private pic(n: string) { return (this.pics[n] ??= this.W.ktx.loadAsync(`inch/${n}.ktx2`).then((t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; if (!/nrm/.test(n)) t.colorSpace = THREE.SRGBColorSpace; return this.W.keep(t); })); }
  async mat(n: 'board' | 'leather', color: THREE.ColorRepresentation = 0xffffff, rough = 0.85) { const [map, normalMap] = await Promise.all([this.pic(n), this.pic(n + '_nrm')]); return (this.mats[n + color] ??= new THREE.MeshStandardMaterial({ map, normalMap, color, roughness: rough, envMapIntensity: 0.9 })); }
  plain(color: number, rough = 0.8, metal = 0) { return (this.mats[`p${color},${rough},${metal}`] ??= new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, envMapIntensity: 0.9 })); }
  /** a scanned thing of the old street, turned and stretched a little until it fills its box to the millimetre */
  async scan(id: string, file: string, turn = 0, tint?: THREE.Color) {
    const g = (await this.W.gltf.loadAsync(`foot/p_${file}.glb`)).scene, t = this.thing(id), o = new THREE.Group(), q = new THREE.Group(); g.rotation.y = turn; q.add(g); q.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(q, true), s = b.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3()); q.scale.set(t.size[0] / s.x, t.size[1] / s.y, t.size[2] / s.z); q.position.set(-c.x * q.scale.x, -b.min.y * q.scale.y, -c.z * q.scale.z); o.add(q); if (tint) g.traverse((m) => { if ((m as THREE.Mesh).isMesh) ((m as THREE.Mesh).material as THREE.MeshStandardMaterial).color.multiply(tint); }); return this.put(id, o);
  }
  /** the scanned wicker basket of the bakery, woven all round. (The street's own p_basket.glb was thinned out until only its two rims were left) */
  async basket(id: string) {
    const S = await (this.wicker ??= thingSet('wicker', this.W.ktx)), t = this.thing(id), g = S.geo.get('basket_mid')!.clone(); this.W.keep(S.col); this.W.keep(S.nor); g.computeBoundingBox(); const b = g.boundingBox!, s = b.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3());
    if (s.x < s.z !== t.size[0] < t.size[2]) { g.rotateY(Math.PI / 2); g.computeBoundingBox(); g.boundingBox!.getSize(s); g.boundingBox!.getCenter(c); } g.translate(-c.x, -g.boundingBox!.min.y, -c.z).scale(t.size[0] / s.x, t.size[1] / s.y, t.size[2] / s.z); g.computeVertexNormals(); { /* a point where the thinned twigs fold flat has no direction: that is a black dot on an iPhone */ const n = g.getAttribute('normal'); for (let i = 0; i < n.count; i++) if (!(Math.hypot(n.getX(i), n.getY(i), n.getZ(i)) > 0.5)) n.setXYZ(i, 0, 1, 0); }
    this.mats.wicker ??= new THREE.MeshStandardMaterial({ map: S.col, normalMap: S.nor, normalScale: new THREE.Vector2(1, -1), roughness: 0.85, side: THREE.DoubleSide, envMapIntensity: 0.9 }); return this.put(id, new THREE.Mesh(this.W.keep(g), this.mats.wicker));
  }
  /** one plank: sawn ends, edges a hair round, the grain along it */
  async plank(id: string) {
    const t = this.thing(id), [w, h, d] = t.size, g = new THREE.BoxGeometry(w, h, d, 12, 1, 1), P = g.getAttribute('position'), U = g.getAttribute('uv'), N = g.getAttribute('normal'), r = [...id].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 997, 7) / 997;
    for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i), end = Math.abs(N.getX(i)) > 0.5, side = Math.abs(N.getZ(i)) > 0.5; U.setXY(i, end ? r + z * 0.1 : r + x / 2.4, end ? 0.4 + y * 2 : side ? 0.1 + (y / h + 0.5) * 0.15 : 0.03 + (z / d + 0.5) * 0.94); P.setY(i, y + h / 2); }
    return this.put(id, new THREE.Mesh(g, await this.mat('board', new THREE.Color(0.92, 0.86, 0.76))));
  }
  /** a sewn leather ball: eight strips, their seams lie a millimetre deep */
  async ball(id: string) {
    const t = this.thing(id), r = t.size[1] / 2, g = new THREE.SphereGeometry(r, 40, 24), P = g.getAttribute('position'), U = g.getAttribute('uv'), v = new THREE.Vector3(), c = new Float32Array(P.count * 3);
    for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); const a = Math.atan2(v.z, v.x) / (Math.PI / 4), s = Math.abs(a - Math.round(a)) * Math.hypot(v.x, v.z) / r, k = Math.min(1, s / 0.05); v.multiplyScalar(1 - 0.012 * (1 - k)); P.setXYZ(i, v.x, v.y + r, v.z); c.fill(0.45 + 0.55 * k, i * 3, i * 3 + 3); U.setXY(i, U.getX(i) * 3, U.getY(i) * 1.5); }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeVertexNormals(); const m = (await this.mat('leather', new THREE.Color(0.62, 0.72, 0.74), 0.72)); (m as THREE.MeshStandardMaterial).vertexColors = true; return this.put(id, new THREE.Mesh(g, m));
  }
  /** iron pot with soup in it: rim, two ears, a wooden spoon */
  pot(id: string) {
    const [w, h] = this.thing(id).size, R = w / 2 - 0.02, L = (p: [number, number][]) => new THREE.LatheGeometry(p.map(([x, y]) => new THREE.Vector2(x, y)), 36), iron = L([[0.001, 0], [R * 0.82, 0.004], [R * 0.95, h * 0.12], [R, h * 0.4], [R * 0.97, h * 0.92], [R + 0.012, h * 0.94], [R + 0.014, h], [R - 0.004, h], [R - 0.012, h * 0.9], [R - 0.008, h * 0.4], [0.001, h * 0.05]]), ears = [-1, 1].map((e) => new THREE.TorusGeometry(0.035, 0.007, 8, 16, Math.PI).rotateY(Math.PI / 2).rotateX(Math.PI / 2 * 0).rotateZ(e * -Math.PI / 2).translate(e * (R - 0.018), h * 0.78, 0));
    const o = new THREE.Group(); o.add(new THREE.Mesh(iron, this.plain(0x1b1a19, 0.6, 0.35)), new THREE.Mesh(mergeGeometries(ears.map((g) => g.scale(0.55, 1, 1).translate(Math.sign(g.boundingSphere?.center.x ?? 0) * 0, 0, 0)))!, this.plain(0x1b1a19, 0.6, 0.35)));
    const soup = new THREE.Mesh(new THREE.CircleGeometry(R - 0.012, 36).rotateX(-Math.PI / 2).translate(0, h * 0.68, 0), this.plain(0x8a5a26, 0.22)); soup.name = 'soup'; o.add(soup); return this.put(id, o);
  }
  /** a ladder carried on its edge: two poles, rungs let into them */
  async ladder(id: string) {
    const [w, h, d] = this.thing(id).size, gs: THREE.BufferGeometry[] = [], grain = (g: THREE.BufferGeometry, k: number) => { const U = g.getAttribute('uv'); for (let i = 0; i < U.count; i++) U.setXY(i, U.getX(i) * k, 0.1 + U.getY(i) * 0.3); return g; }; for (const e of [0, 1]) gs.push(grain(new THREE.BoxGeometry(w, 0.045, d, 8).translate(0, e ? h - 0.0225 : 0.0225, 0), 1.4));
    for (let i = 0; i < 10; i++) gs.push(grain(new THREE.CylinderGeometry(0.014, 0.014, h - 0.05, 10).translate((i - 4.5) * 0.31, h / 2, 0), 0.2)); return this.put(id, new THREE.Mesh(mergeGeometries(gs)!, await this.mat('board', new THREE.Color(0.70, 0.62, 0.52))));
  }
  /** a sheet or an envelope; many small faces, so that whoever owns the scene can bend it */
  paper(id: string, color = 0xe9e2d2, fold = false) {
    const [w, h] = this.thing(id).size, g = new THREE.PlaneGeometry(w, h, 12, 16).translate(0, h / 2, 0), m = new THREE.MeshStandardMaterial({ color, roughness: 0.95, side: THREE.DoubleSide }), o = new THREE.Group(); o.add(new THREE.Mesh(g, m));
    if (fold) { const s = new THREE.Shape([new THREE.Vector2(-w / 2 + 0.002, h - 0.002), new THREE.Vector2(w / 2 - 0.002, h - 0.002), new THREE.Vector2(0, h * 0.42)]), f = new THREE.Mesh(new THREE.ShapeGeometry(s), new THREE.MeshStandardMaterial({ color: 0xded6c4, roughness: 0.95, side: THREE.DoubleSide })); f.position.z = -0.0012; o.add(f); } return this.put(id, o);
  }
  /** the dark where loose things touch the ground, once all are there */
  done() { if (this.shade.length) this.root.add(Object.assign(under(this.shade.map(([t]) => [t.size[0] * 1.35 + 0.08, t.size[2] * 1.35 + 0.08]), (i, g) => { const [t, y] = this.shade[i]; g.rotateY(t.turn ?? 0); g.translate(t.x, y + 0.006, t.z); }), { name: 'touch' })); return this.root; }
}
