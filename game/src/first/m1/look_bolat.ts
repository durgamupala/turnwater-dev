import * as THREE from 'three';
import type { Sim } from '../sim';
import { block, chunkOf, mesh, nothing, put, rand, rod, tone, V, type Made } from '../things';
import type { View } from '../view';
import type { World } from '../world';
import { LOOSE, type Duel } from './bolat';
/* Bolat's axe, the beam he pulls out of the stones, the stones one can throw, and the dust they fight in. */
const lay = (m: Made, turn: THREE.Matrix4) => { for (const k of ['wood', 'iron', 'stone', 'flat'] as const) for (const g of m[k]) g.applyMatrix4(turn); return m; };
export class BolatLook {
  private root = new THREE.Group(); private axe!: THREE.Group; private beam!: THREE.Group; private stones: THREE.Object3D[] = []; private flying: THREE.Object3D[] = []; private M = new THREE.Matrix4(); private dustT = 0;
  constructor(private S: Sim, private D: Duel, private view: View, private world: World) {}
  load() {
    const K = this.world.stuff, R = rand(41), q = nothing(); /* an axe for felling: along z like the rifle it's held as, its head at the far end */
    { const L: [number, number, number][] = [[-0.42, -0.012, 0.019], [-0.36, 0, 0.016], [-0.1, 0.004, 0.0165], [0.2, 0.002, 0.016], [0.48, 0, 0.0175]]; for (let i = 1; i < L.length; i++) q.wood.push(tone(rod(V(0, L[i - 1][1], L[i - 1][0]), V(0, L[i][1], L[i][0]), L[i - 1][2], L[i][2], 14), 0xb08c5c)); }
    { /* the head: a wedge that widens to its edge, seen from the side */ const s = new THREE.Shape(); s.moveTo(-0.035, 0.05); s.lineTo(0.035, 0.05); s.quadraticCurveTo(0.03, -0.06, 0.085, -0.15); s.quadraticCurveTo(0, -0.175, -0.085, -0.15); s.quadraticCurveTo(-0.03, -0.06, -0.035, 0.05); const g = new THREE.ExtrudeGeometry(s, { depth: 0.044, bevelEnabled: false, curveSegments: 8 }).translate(0, 0, -0.022).toNonIndexed(), P = g.getAttribute('position'); for (let i = 0; i < P.count; i++) { const y = P.getY(i), k = y > -0.02 ? 1 : Math.max(0.05, 1 + (y + 0.02) / 0.15); P.setZ(i, P.getZ(i) * k); } g.computeVertexNormals(); /* shape x is along the handle */ g.rotateY(-Math.PI / 2); g.translate(0, -0.01, 0.42); q.iron.push(tone(g, 0x5a5a5c)); }
    this.axe = mesh(q, K, 'axe'); const b = nothing(); b.wood.push(tone(put(block(0.11, 0.1, 1.9, 1, 5), 0, 0, 0.35), 0x7a6246)); for (const z of [-0.45, 1.15]) b.iron.push(tone(put(block(0.118, 0.108, 0.05), 0, 0, z), 0x3a3733)); this.beam = mesh(b, K, 'beam'); this.root.add(this.axe, this.beam);
    for (let i = 0; i < LOOSE.length; i++) { const o = mesh({ ...nothing(), stone: [chunkOf(0.3, R, i, V(0, 0, 0))] }, K, 'loose'); o.position.set(LOOSE[i][0], 0.13, LOOSE[i][1]); o.rotation.y = i * 1.7; this.stones.push(o); this.root.add(o); } for (let i = 0; i < 3; i++) { const o = mesh({ ...nothing(), stone: [chunkOf(0.3, R, i + 9, V(0, 0, 0))] }, K, 'thrown'); this.flying.push(o); this.root.add(o); } void lay; this.root.visible = false; this.world.root.add(this.root);
  }
  update(dt: number) {
    const S = this.S, D = this.D, on = S.phase === 'p_bolat'; this.root.visible = on; if (!on) return; const f = D.f, id = f ? this.view.id(f) : undefined; this.axe.visible = this.beam.visible = false;
    if (f && id !== undefined && (D.hold === 'axe' || D.hold === 'beam')) { const o = D.hold === 'axe' ? this.axe : this.beam; o.visible = true; o.matrixAutoUpdate = false; this.view.crowd.frame(id, 23, this.M); o.matrix.copy(this.M); o.matrixWorldNeedsUpdate = true; } else if (D.axeAt) { this.axe.visible = true; this.axe.matrixAutoUpdate = false; this.axe.matrix.makeRotationFromEuler(new THREE.Euler(0, 0.7, Math.PI / 2)).setPosition(D.axeAt.x, 0.05, D.axeAt.z); this.axe.matrixWorldNeedsUpdate = true; }
    this.stones.forEach((o, i) => { o.visible = D.loose[i]; }); let n = 0; for (const s of S.shots) if ((s.kind as string) === 'stone' && n < this.flying.length) { const o = this.flying[n++]; o.visible = true; o.position.set(s.p.x, s.p.y, s.p.z); o.rotation.set(s.t * 9, s.t * 5, 0); } for (; n < this.flying.length; n++) this.flying[n].visible = false;
    /* the dust of the tower hangs between them and thins out as they fight */ this.dustT -= dt; if (this.dustT <= 0) { this.dustT = 0.09; const y = S.you, a = Math.random() * 6.28, r = 2.5 + Math.random() * 7, x = Math.max(30, Math.min(48, y.x + Math.cos(a) * r)), z = Math.max(-6, Math.min(6, y.z + Math.sin(a) * r)); this.view.puffs.add({ p: V(x, 0.4 + Math.random() * 2.2, z), v: V((Math.random() - 0.5) * 0.35, 0.05, (Math.random() - 0.5) * 0.35), life: 4.5, size: 1.6, grow: 0.7, drag: 0.1, col: new THREE.Color(0.62, 0.57, 0.5), a: 0.30 * D.dust }); }
  }
}
