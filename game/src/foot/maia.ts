import * as THREE from 'three';
import { Skirt, type Legs } from './skirt';
import { Tail } from './tail';
import { solidParts } from './take';
import { Woman } from './woman';
import type { Sees } from './eyes';
import NET from './maia_net.json';
/* Maia, ten years old. She moves by the same recordings, fitted to her own short legs; besides that she wears a pinafore whose skirt is real cloth (skirt.ts) and two plaits (tail.ts). */
const V = () => new THREE.Vector3();
/** her limbs in stocking and breeches, half as thick as they are, m */ const LIMBS: Legs = { hip: 0.078, thigh: 0.071, knee: 0.056, calf: 0.046, ankle: 0.044, foot: 0.036, arm: 0.032, hand: 0.018, middle: [[-0.011, 0.015], [-0.004, 0.009], [0.006, -0.014], [0.006, -0.012]] };
export class Maia extends Woman {
  skirt: Skirt | null = null; plaits: Tail[] = [];
  override async load(file: string, gl: THREE.WebGLRenderer) {
    await super.load(file, gl); this.o.updateMatrixWorld(true); const worn = this.bones.maia_skirt as THREE.SkinnedMesh | undefined; if (worn) this.skirt = new Skirt(this.bones, worn, NET as number[][], LIMBS);
    const solid = solidParts(this.bones, this.skins); for (const s of ['l', 'r']) { const c = [1, 2, 3].map((k) => this.bones[`plait_${s}_${k}`]); if (c.every(Boolean)) this.plaits.push(new Tail(c, c[2].position.clone(), this.bones, solid)); }
    const P = this.plaits; if (P.length) this.tail = { reset: () => { P.forEach((t) => t.reset()); this.skirt?.reset(); }, step: (dt: number) => P.forEach((t) => t.step(dt)), set floor(y: number) { P.forEach((t) => (t.floor = y)); } } as unknown as Tail;
  }
  /** what she sits on is there for the cloth too */
  override play(name: string) { const t = super.play(name); this.chairs(); return t; }
  override put(x: number, y: number, z: number, yaw: number) { super.put(x, y, z, yaw); this.chairs(); }
  private chairs() { const S = this.skirt, t = this.now?.take, B = (x0: number, y0: number, z0: number, x1: number, y1: number, z1: number) => new THREE.Box3(V().set(x0, y0, z0), V().set(x1, y1, z1)); if (!S) return; S.boxes.length = 0; const at = new THREE.Matrix4().makeRotationY(this.from.yaw).setPosition(this.from.x, this.from.y, this.from.z); if (t?.chair) { const c = t.chair; S.thing(B(-0.21, c.y - 0.05, -0.2, 0.21, c.y, 0.21), at.clone().multiply(new THREE.Matrix4().makeRotationY(c.yaw).setPosition(c.x, 0, c.z))); } for (const b of t?.slabs ?? []) S.thing(B(b.x0 - 0.15, 0, b.z0, b.x1 + 0.15, b.y, b.z1), at); S.reset(); }
  override step(dt: number, sees: Partial<Sees> = {}) { super.step(dt, sees); if (this.skirt) { this.o.updateMatrixWorld(true); this.skirt.floor = this.from.y; this.skirt.step(dt); } }
}
