import * as THREE from 'three';
import type { Sim } from '../sim';
import { block, mesh, nothing, put, rand, rod, tone, V, wheelOf } from '../things';
import { blanket } from '../worn';
import type { View } from '../view';
import type { World } from '../world';
import { Hospital } from './look_hospital';
import { BAR, type Cart } from './cart';
/* The cart for the wounded: two wheels, a bed of boards with straw and a blanket, two shafts and the bar your hands lie on. And the doctor's place in the street: blankets on straw. */
export class CartLook {
  private g = new THREE.Group(); private root = new THREE.Group(); private wheels: THREE.Object3D[] = []; private grips: THREE.Object3D[] = []; private place = new THREE.Group(); private mine = false; private home!: Hospital;
  constructor(private sim: Sim, private C: Cart, private view: View, private world: World, private scene: THREE.Scene) { }
  load() {
    const K = this.world.stuff, q = nothing(), R = rand(41), W = 0x9c8a72; for (let i = 0; i < 6; i++) q.wood.push(tone(put(block(2.0, 0.035, 0.165, 1.1, i), 0.12, 0.63, -0.43 + i * 0.172), 0xb3a48f, 0.7 + 0.1 * (i % 3))); for (const x of [-0.72, 0.12, 0.96]) q.wood.push(tone(put(block(0.08, 0.07, 1.04, 1.1, x), x, 0.578, 0), W));
    for (const s of [-1, 1]) { q.wood.push(tone(put(block(2.55, 0.08, 0.065, 1.1, s), -0.30, 0.565, s * 0.36), W)); q.wood.push(tone(rod(V(-1.5, 0.565, s * 0.36), V(-BAR, 0.98, s * 0.36), 0.027), W)); q.iron.push(tone(put(block(0.05, 0.16, 0.085, 1), -1.5, 0.6, s * 0.36), 0x35332f)); } q.wood.push(tone(rod(V(-BAR, 0.98, -0.46), V(-BAR, 0.98, 0.46), 0.0285, 0.0285, 14), 0xa8926f)); q.iron.push(tone(rod(V(0, 0.46, -0.66), V(0, 0.46, 0.66), 0.028), 0x35332f)); for (const s of [-1, 1]) q.iron.push(tone(put(block(0.09, 0.16, 0.06, 1), 0, 0.51, s * 0.4), 0x35332f));
    this.g.add(mesh(q, K, 'hurt_cart')); /* straw under a grey blanket: a soft slab, its edges hanging a little */ this.g.add(this.pad(1.92, 0.96, 0.095, 0x4a4740, 3)); this.g.children[1].position.set(0.12, 0.647, 0); { /* the straw looks out all round */ const st = nothing(), r = rand(77); for (let i = 0; i < 150; i++) { const e = i % 3, a = r() * 6.28, x = e ? 0.12 + (r() - 0.5) * 1.9 : 0.12 + (r() < 0.5 ? -1 : 1) * 0.95, z = e ? (r() < 0.5 ? -1 : 1) * 0.47 : (r() - 0.5) * 0.9, l = 0.05 + r() * 0.07; st.wood.push(tone(rod(V(x, 0.652 + r() * 0.03, z), V(x + Math.cos(a) * l, 0.648 + r() * 0.05, z + Math.sin(a) * l * 0.5), 0.0016, 0.0012, 4), 0xd9bd7c, 0.7 + r() * 0.5)); } this.g.add(mesh(st, K, 'straw')); }
    for (const s of [-1, 1]) { const m = wheelOf(0.46), w = mesh(m, K, 'hurt_wheel'); w.position.set(0, 0.46, s * 0.61); this.g.add(w); this.wheels.push(w); }
    /* each hand has its place on the bar: palm down, fingers ahead and round it. In a hand's own frame the rod runs along y, the fingers go along z, and the palm looks to the rod: +x for the right, -x for the left */ for (const s of [-1, 1]) { const o = new THREE.Object3D(); o.applyMatrix4(new THREE.Matrix4().makeBasis(V(0, -s, 0), V(0, 0, -s), V(1, 0, 0))); o.position.set(-BAR, 0.98, s * 0.27); this.g.add(o); this.grips.push(o); }
    this.home = new Hospital(this.world); this.root.add(this.g, this.place); this.root.visible = false; this.scene.add(this.root);
  }
  private pad(w: number, d: number, h: number, col: number, seed: number) { const g = new THREE.BoxGeometry(w, h, d, 22, 2, 22), P = g.getAttribute('position'), R = rand(seed), ph = [R() * 6, R() * 6, R() * 6]; for (let i = 0; i < P.count; i++) { const x = P.getX(i), z = P.getZ(i), y = P.getY(i), e = Math.min(1, Math.min(w / 2 - Math.abs(x), d / 2 - Math.abs(z)) / 0.09); P.setY(i, y > 0 ? h * (0.35 + 0.65 * Math.sqrt(Math.max(0, e))) + 0.006 * Math.sin(x * 17 + ph[0]) + 0.007 * Math.sin(z * 13 + x * 5 + ph[1]) : 0); } g.computeVertexNormals(); const m = new THREE.Mesh(g, blanket(col, w > d ? 'x' : 'z')); m.castShadow = m.receiveShadow = true; m.name = 'blanket'; return m; }
  update(dt = 0.016) {
    this.home.update(dt, this.C.on || this.sim.phase === 'p_houses');
    const C = this.C; this.root.visible = C.on; if (!C.on) { if (this.mine) { this.view.poles = null; this.mine = false; } return; } this.g.position.set(C.x, C.bump, C.z); this.g.rotation.y = C.yaw - Math.PI / 2; for (const w of this.wheels) w.rotation.z = -C.roll; this.g.updateWorldMatrix(true, true); this.view.poles = this.grips; this.view.pushed = 0; this.mine = true;
  }
}
