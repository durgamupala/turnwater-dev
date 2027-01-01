import * as THREE from 'three';
import { Pile, type Stock } from '../m30/look_make';
import { DECK } from '../world';
import type { War } from './war';
/* The tree they bring for the gate, and the sacks that are pushed down on it. */
export class RamLook { group = new THREE.Group(); private tree = new THREE.Group(); private sack = new THREE.Group();
  constructor(private M: War, private st: Stock) {}
  load() { { const p = new Pile(); p.bar('wood', [0, 0, 0], [-6.2, 0, 0], 0.2, 0x6b5138, 14, 0.24); for (const x of [-1, -2.5, -4, -5.5]) { p.bar('wood', [x, 0.06, -0.62], [x, 0.06, 0.62], 0.035, 0x9a7c52, 8); } p.bar('iron', [0.05, 0, 0], [-0.35, 0, 0], 0.222, 0x4b4c4e, 14, 0.216); for (const [x, y, z] of [[-1.7, 0.19, 0.06], [-3.2, -0.05, 0.2], [-4.7, 0.16, -0.14]] as const) p.bar('wood', [x, y * 0.6, z * 0.6], [x - 0.08, y * 1.7, z * 1.7], 0.05, 0x5b452f, 8, 0.042); this.tree.add(p.group(this.st, 'ram48', true)); }
    { const p = new Pile(); p.box('jute', 0, 0, 0, 0.56, 0.2, 0.32, 0xa08a62); this.sack.add(p.group(this.st, 'sack48', true)); } this.group.add(this.tree, this.sack); }
  update() { const r = this.M.on && this.M.place === 'town' ? this.M.ram : null; this.group.visible = !!r; if (!r) return; this.tree.position.set(r.x + r.swing, r.y + 0.98 - 0.74 * r.down, r.z); this.tree.rotation.set(0, 0, 0.05 * r.down); this.sack.visible = r.sack > 0; const u = r.sack; this.sack.position.set(-9.4 - 3.2 * Math.min(1, u * 1.6), DECK.y + 1.25 + Math.sin(Math.min(1, u * 2) * Math.PI) * 0.25 - Math.max(0, u - 0.3) ** 2 * 11, r.z + 0.2); this.sack.rotation.set(0, 0.2, u * 2.4); } }
