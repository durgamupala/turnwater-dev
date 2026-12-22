import * as THREE from 'three';
import { hookAir, type Puffs, rnd, seeded } from './cine';
import { flagCloth, gable, wave } from './fields';
import { box, gunGeo, join, part, solid } from './geo';
import { groundAt } from './place';

/* The burnt farm north of the house, where the other side gathers: guns, horses, red banners and fires, in sight of the kitchen
   window. What stands there tonight is what comes at dawn: 1 riders, 2 a second cannon, 3 both (the kinds of worldsave.ts). */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const COMING: Record<number, { news: string; short: string }> = {
  1: { news: 'Riders have camped by the burnt farm. They will charge at dawn.', short: 'Riders at dawn' },
  2: { news: 'They dragged a second cannon up to the burnt farm. Two guns will fire at dawn.', short: 'Two cannons at dawn' },
  3: { news: 'Riders and two cannons stand by the burnt farm. All of it comes at dawn.', short: 'Riders and two cannons at dawn' },
};
export class North {
  root = new THREE.Group(); private fires: THREE.Vector3[] = []; private glow!: THREE.Points; private t = 0; private n = 0; private second!: THREE.Object3D; private riders!: THREE.Object3D; private rows: THREE.Object3D[] = [];
  constructor(private puffs: Puffs) {
    const g: THREE.BufferGeometry[] = [], put = (gs: THREE.BufferGeometry[], m: THREE.Material) => { const q = new THREE.Mesh(join(gs), m); q.castShadow = q.receiveShadow = true; this.root.add(q); return q; }, y = groundAt;
    // the tents and the watch towers are the battle's own (fields.ts): added here are what comes next, and a row of tents for every night they have been gathering
    { const R = seeded(41), cloth = solid({ rough: 0.95, metal: 0, wear: 0.6 }); let row: THREE.BufferGeometry[] = []; for (let i = 0; i < 60; i++) { const x = -128 + (i % 12) * 9.5 + R() * 3, z = 372 + Math.floor(i / 12) * 14 + R() * 4; row.push(part(gable(4.6, 3.3, 5, 0), i % 5 ? 0xc4b698 : 0x8a2a20, { p: [x, y(x, z) - 0.1, z], r: [0, 1.57 + (R() - 0.5) * 0.4, 0] })); if (i % 12 === 11) { this.rows.push(put(row, cloth)); row = []; } } }
    for (const [x, z] of [[-51, 333], [-40, 330], [-29, 334], [-33, 348], [-46, 349], [-64, 447], [-38, 448], [-14, 447]]) this.fires.push(V(x, y(x, z) + 0.6, z));
    for (const [x, z] of [[-52, 344], [-41, 346], [-28, 345]]) { const h = y(x, z); g.push(part(box(0.22, 10, 0.22), 0x2c2119, { p: [x, h + 5, z] })); const f = flagCloth(5.2, 3.2, 1); f.position.set(x, h + 8.3, z); hookAir(f.material as THREE.Material); this.root.add(f); }
    put(g, solid({ rough: 0.95, metal: 0, wear: 0.6 })); const gun = (x: number, z: number) => { const q = gunGeo(); q.rotateY(Math.PI); q.scale(2, 2, 2); q.translate(x, y(x, z), z); return q; }, steel = solid({ rough: 0.45, metal: 0.7, wear: 0.4 });
    put([gun(-46, 333)], steel); this.second = put([gun(-36, 332)], steel);
    { const h: THREE.BufferGeometry[] = []; for (let i = 0; i < 16; i++) { const x = -51 + i * 1.7 + (i % 2) * 0.5, z = 340 + (i % 3) * 1.6, b = y(x, z), c = i % 3 ? 0x3b2a1e : 0x59442f; h.push(part(box(0.55, 0.75, 1.7), c, { p: [x, b + 1.35, z] }), part(box(0.28, 0.85, 0.4), c, { p: [x, b + 1.95, z - 0.95], r: [-0.6, 0, 0] }), part(box(0.24, 0.28, 0.62), c, { p: [x, b + 2.25, z - 1.3], r: [0.5, 0, 0] })); for (const [a, d] of [[-0.2, -0.7], [0.2, -0.7], [-0.2, 0.7], [0.2, 0.7]]) h.push(part(box(0.13, 1.05, 0.15), c, { p: [x + a, b + 0.52, z + d] })); } h.push(part(box(28, 0.08, 0.08), 0x4a3a2a, { p: [-38, y(-38, 338) + 1.2, 337.6] })); this.riders = put(h, solid({ rough: 0.9, metal: 0, wear: 0.3 })); }
    const pg = new THREE.BufferGeometry().setFromPoints(this.fires); this.glow = new THREE.Points(pg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: { value: 0 }, uK: { value: 0 }, uS: { value: 1 } }, vertexShader: 'uniform float uT, uS; varying float f; void main(){ f = 0.75 + 0.25 * sin(uT * 9.0 + position.x) * sin(uT * 5.3 + position.z); vec4 c = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * c; gl_PointSize = uS * 3.6 / -c.z; }', fragmentShader: 'uniform float uK; varying float f; void main(){ float r = length(gl_PointCoord * 2.0 - 1.0); gl_FragColor = vec4(vec3(9.0, 3.4, 0.8) * uK * f * (exp(-r * r * 22.0) * 1.6 + exp(-r * r * 4.0) * 0.18) * smoothstep(1.0, 0.7, r), 1.0); }' })); this.glow.frustumCulled = false; this.root.add(this.glow);
  }
  /** what they bring next, and how long they have been gathering: every night adds a row of tents */
  bring(kind: number, day = 1) { this.rows.forEach((r, i) => { r.visible = i < 1 + day; }); this.riders.visible = kind !== 2; this.second.visible = kind !== 1; }
  update(dt: number, dusk: number, px: number) { this.t += dt; wave(this.t); const u = (this.glow.material as THREE.ShaderMaterial).uniforms; u.uT.value = this.t; u.uK.value += ((dusk ? 1 : 0.12) - u.uK.value) * Math.min(1, dt * 2); u.uS.value = px; if ((this.n -= dt) < 0) { this.n = 0.5; const p = this.fires[Math.floor(Math.random() * this.fires.length)]; this.puffs.add({ p: p.clone(), v: V(rnd(0.3, 1), rnd(1.2, 2), 0), life: 9, size: 1, grow: 1.1, up: 0.25, col: new THREE.Color(0.4, 0.4, 0.42).multiplyScalar(dusk ? 0.45 : 1), a: 0.16 }); } }
}
