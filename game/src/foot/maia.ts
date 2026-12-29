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
/** what lies under the skirt counts for the eye as this much further away (m), so that a thigh does not show through the drawn folds of the cloth lying on it */ const UNDER = 0.028;
const under = (m: THREE.Material) => { const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey(); m.onBeforeCompile = (s, r) => { was(s, r); s.vertexShader = s.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
vec4 undr = projectionMatrix * vec4(mvPosition.xyz * (1. + ${UNDER} / max(.05, length(mvPosition.xyz))), 1.); gl_Position.z = undr.z / undr.w * gl_Position.w;`); }; m.customProgramCacheKey = () => key + 'under'; m.needsUpdate = true; };
export class Maia extends Woman {
  skirt: Skirt | null = null; plaits: Tail[] = [];
  override async load(file: string, gl: THREE.WebGLRenderer) {
    await super.load(file, gl); this.o.updateMatrixWorld(true); const worn = this.bones.maia_skirt as THREE.SkinnedMesh | undefined; if (worn) this.skirt = new Skirt(this.bones, worn, NET as number[][], LIMBS); for (const n of ['maia_breeches', 'maia_knees']) { const m = this.bones[n] as THREE.SkinnedMesh | undefined; if (m?.isMesh) { m.material = (m.material as THREE.Material).clone(); under(m.material); } }
    const solid = solidParts(this.bones, this.skins); for (const s of ['l', 'r']) { const c = [1, 2, 3].map((k) => this.bones[`plait_${s}_${k}`]); if (c.every(Boolean)) this.plaits.push(new Tail(c, c[2].position.clone(), this.bones, solid)); }
    this.wool(); (this as unknown as { body: { skirt?: { knees: number; elbows: number } } }).body.skirt = { knees: 0.13, elbows: 0.2 };
    const P = this.plaits; if (P.length) this.tail = { reset: () => { this.lies(); P.forEach((t) => t.reset()); this.skirt?.reset(); }, step: (dt: number) => { this.lies(); P.forEach((t) => t.step(dt)); }, set floor(y: number) { P.forEach((t) => (t.floor = y)); } } as unknown as Tail;
  }
  /** points of the jumper round the plaits, about a finger's breadth apart: the plaits lie on them */ private on: { m: THREE.SkinnedMesh; i: number }[] = []; private surf = { p: [] as THREE.Vector3[], n: [] as THREE.Vector3[] };
  private wool() { const seen = new Set<string>(), at = [1, 2, 3].flatMap((k) => ['l', 'r'].map((s) => this.bones[`plait_${s}_${k}`])).filter(Boolean).map((b) => b.getWorldPosition(V())), v = V(); if (!at.length) return; for (const n of ['maia_knit', 'maia_knit_neck']) { const m = this.bones[n] as THREE.SkinnedMesh | undefined; if (!m?.isSkinnedMesh) continue; const P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); m.applyBoneTransform(i, v); v.applyMatrix4(m.matrixWorld); if (at.every((a) => a.distanceTo(v) > 0.17)) continue; const k = [v.x, v.y, v.z].map((x) => Math.round(x / 0.011)).join(); if (seen.has(k)) continue; seen.add(k); this.on.push({ m, i }); this.surf.p.push(V()); this.surf.n.push(V()); } } this.plaits.forEach((t) => (t.cloth = this.surf)); }
  private lies() { this.on.forEach(({ m, i }, k) => { const p = this.surf.p[k], n = this.surf.n[k], g = m.geometry.attributes; p.fromBufferAttribute(g.position, i); n.fromBufferAttribute(g.normal, i).multiplyScalar(0.01).add(p); m.applyBoneTransform(i, p); m.applyBoneTransform(i, n); p.applyMatrix4(m.matrixWorld); n.applyMatrix4(m.matrixWorld).sub(p).normalize(); }); }
  /** what she sits on is there for the cloth too */
  override play(name: string) { const t = super.play(name); this.chairs(); return t; }
  override put(x: number, y: number, z: number, yaw: number) { super.put(x, y, z, yaw); this.chairs(); }
  private chairs() { const S = this.skirt, t = this.now?.take, B = (x0: number, y0: number, z0: number, x1: number, y1: number, z1: number) => new THREE.Box3(V().set(x0, y0, z0), V().set(x1, y1, z1)); if (!S) return; S.boxes.length = 0; const at = new THREE.Matrix4().makeRotationY(this.from.yaw).setPosition(this.from.x, this.from.y, this.from.z); if (t?.chair) { const c = t.chair; S.thing(B(-0.21, c.y - 0.05, -0.2, 0.21, c.y, 0.21), at.clone().multiply(new THREE.Matrix4().makeRotationY(c.yaw).setPosition(c.x, 0, c.z))); } for (const b of t?.slabs ?? []) S.thing(B(b.x0 - 0.15, 0, b.z0, b.x1 + 0.15, b.y, b.z1), at); S.reset(); }
  override step(dt: number, sees: Partial<Sees> = {}) { super.step(dt, sees); if (this.skirt) { this.o.updateMatrixWorld(true); this.skirt.floor = this.from.y; this.skirt.step(dt); } }
}
