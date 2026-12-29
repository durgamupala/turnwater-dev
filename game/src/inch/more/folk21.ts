import * as THREE from 'three';
import type { Game } from '../game';
import type { Who } from '../map';
import { Acts } from '../town/acts';
import { body, Figure, freeBody, type Body } from '../town/figure';
import { pictures } from './real21';
import { Folk, type Cast } from './folk';
import { nora } from '../people/nora';
/* THE PEOPLE OF S21 TO S28 get bodies and clothes: the light figures of the living town, led by the scene (folk.ts, from the thread that builds S15 to S20; the General is the same man as there). Nora lies in her bed. */
const BASE: Record<string, [string, string, string]> = { senior: ['armbands', 'armbands', 'base'], nurse: ['armbands', 'band1', 'base'], young: ['armbands', 'band2', 'base'], bram3: ['dogman', 'dogman', 'base'], tove: ['lina', 'lina', 'base'], pia: ['smoke', 'child', 'base'], soldier8: ['armbands', 'band2', 'base'] };
const CAST: Record<string, Cast> = {
  x_general: { body: 'soldier8', tall: 1.84, look: { wool: [0.05, 0.055, 0.046], top: [0.05, 0.055, 0.046], low: [0.034, 0.036, 0.031], hair: [0.5, 0.49, 0.47, 0.95], skin: [1.02, 1.06, 1.08] } },
  x_nora: { body: 'pia', tall: 1.3, look: { top: [0.3, 0.3, 0.28], low: [0.22, 0.22, 0.21], hair: [0.16, 0.1, 0.05, 0.85], skin: [1.08, 1.1, 1.12] } },
  x_guard1: { body: 'young', tall: 1.81, look: { top: [0.055, 0.05, 0.036], low: [0.05, 0.045, 0.033], hair: [0.2, 0.13, 0.07, 0.8] } }, x_guard2: { body: 'bram3', tall: 1.76, look: { top: [0.06, 0.055, 0.04], low: [0.045, 0.042, 0.032], hair: [0.05, 0.04, 0.035, 0.85], skin: [0.82, 0.78, 0.76] } }, x_guard3: { body: 'young', tall: 1.74, look: { top: [0.045, 0.05, 0.038], low: [0.04, 0.045, 0.034], hair: [0.03, 0.03, 0.03, 0.8], skin: [0.72, 0.68, 0.66] } },
  x_bearer: { body: 'bram3', tall: 1.79, look: { top: [0.13, 0.115, 0.085], low: [0.05, 0.045, 0.036], hair: [0.14, 0.09, 0.05, 0.8] } }, x_woman: { body: 'nurse', tall: 1.65, look: { top: [0.14, 0.085, 0.042], low: [0.07, 0.052, 0.036], hair: [0.2, 0.11, 0.05, 0.8] } }, x_man: { body: 'young', tall: 1.8, look: { top: [0.09, 0.083, 0.07], low: [0.05, 0.05, 0.055], hair: [0.28, 0.18, 0.09, 0.8] } },
  x_halden: { body: 'young', tall: 1.82, look: { top: [0.06, 0.075, 0.1], low: [0.045, 0.042, 0.04], wool: [0.07, 0.085, 0.11], hair: [0.32, 0.22, 0.11, 0.8] } }, x_belmar: { body: 'bram3', tall: 1.73, look: { top: [0.15, 0.1, 0.06], low: [0.055, 0.05, 0.045], hair: [0.07, 0.05, 0.035, 0.85] } }, x_washer: { body: 'senior', tall: 1.7, look: { top: [0.105, 0.088, 0.06], low: [0.03, 0.032, 0.04], hair: [0.4, 0.39, 0.37, 0.7] } },
  /** the captain of an airship, and the girl from the burning house */ x_captain: { body: 'soldier8', tall: 1.8, look: { wool: [0.05, 0.06, 0.085], top: [0.05, 0.06, 0.085], low: [0.035, 0.038, 0.05], hair: [0.24, 0.15, 0.08, 0.85], skin: [0.95, 0.92, 0.9] } }, x_lina: { body: 'pia', tall: 1.22, look: { top: [0.12, 0.16, 0.2], low: [0.1, 0.09, 0.08], hair: [0.3, 0.2, 0.1, 0.8] } },
  x_gate: { body: 'tove', tall: 1.62, look: { top: [0.05, 0.085, 0.07], low: [0.03, 0.03, 0.03], hair: [0.3, 0.29, 0.28, 0.7] } }, x_flour: { body: 'nurse', tall: 1.67, look: { top: [0.3, 0.27, 0.22], low: [0.1, 0.085, 0.07], hair: [0.12, 0.08, 0.05, 0.8], skin: [0.9, 0.86, 0.84] } },
};
const M = new THREE.Matrix4(), T = new THREE.Matrix4(), N = new THREE.Matrix4(), v = new THREE.Vector3();
/** she lies on her back: she is reckoned standing, and then the whole of her is laid down. `flat` stays the scene's word for it */
export class Lying extends Folk {
  /** where her heels are and which way her head points (yaw), how high the sheet is */ readonly bed = { x: 0, y: 0, z: 0, yaw: 0 }; lies = false; private far: THREE.Vector3 | null = null; private top: THREE.Object3D[] | null = null; private above() { const o: THREE.Object3D[] = []; this.fig.bone.neck_01.traverse((b) => o.push(b)); return o; }
  override look(a: THREE.Vector3 | null) { this.far = a ? a.clone() : null; if (!this.lies) super.look(a); }
  override step(dt: number) {
    if (!this.lies) { super.step(dt); return; } this.flat = 0; this.fig.mesh.frustumCulled = false; const p = this.pos, b = this.bed;
    /* standing at 0, her face to +z: first onto her back (the head to -z), then round to where the head belongs */ M.makeTranslation(b.x, b.y, b.z).multiply(N.makeRotationY(b.yaw + Math.PI)).multiply(N.makeRotationX(-Math.PI / 2)); const back = N.copy(M).invert(), keep = p.clone(), yaw = this.yaw, R = this.reach, was = { ...R }; p.set(0, 0, 0); this.yaw = 0; super.look(this.far ? v.copy(this.far).applyMatrix4(back) : null); for (const s of ['left', 'right'] as const) R[s] = was[s] ? was[s]!.clone().applyMatrix4(back) : null;
    super.step(dt); for (const o of this.fig.bones) o.matrixWorld.premultiply(M); /* her head lies higher than her back, on the pillow */ { const n = v.setFromMatrixPosition(this.fig.bone.neck_01.matrixWorld); N.makeTranslation(n.x, n.y, n.z).multiply(T.makeRotationX(-0.42)).multiply(T.makeTranslation(-n.x, -n.y, -n.z)); for (const o of (this.top ??= this.above())) o.matrixWorld.premultiply(N); } p.copy(keep); this.yaw = yaw; R.left = was.left; R.right = was.right;
  }
}
/** his head may sink on his chest: 0 awake .. 1 asleep. The neck gives first, the head hangs a little more */
export class Nodding extends Folk { nod = 0; private low = 0; private parts: [string, number, THREE.Object3D[]][] | null = null; wrist(out: THREE.Vector3) { return out.setFromMatrixPosition(this.fig.bone.hand_r.matrixWorld); }
  override step(dt: number) { super.step(dt); /* sinks slowly, comes up with a jerk */ const d = this.nod - this.low; this.low += d * (1 - Math.exp(-dt * (d > 0 ? 5 : 14))); if (!(this.low >= 0.01)) return; this.parts ??= ([['neck_01', 0.34], ['Head', 0.3]] as const).map(([n, k]) => { const o: THREE.Object3D[] = []; this.fig.bone[n].traverse((b) => o.push(b)); return [n, k, o]; });
    v.set(-Math.cos(this.yaw), 0, Math.sin(this.yaw)); const side = v.clone(); for (const [n, k, all] of this.parts) { const c = v.setFromMatrixPosition(this.fig.bone[n].matrixWorld); N.makeTranslation(c.x, c.y, c.z).multiply(T.makeRotationAxis(side, -k * this.low)).multiply(T.makeTranslation(-c.x, -c.y, -c.z)); for (const o of all) o.matrixWorld.premultiply(N); } }
}
const bodies = new Map<string, Promise<Body>>(), files = new Map<string, Promise<Acts>>(), kept = <T>(m: Map<string, Promise<T>>, k: string, f: () => Promise<T>) => { let p = m.get(k); if (!p) { m.set(k, (p = f())); p.catch(() => m.delete(k)); } return p; };
/** before the scene begins. Whoever does not load stays grey */
export async function dress21(g: Game): Promise<void> {
  if (new URLSearchParams(location.search).has('grey')) return; const seen = pictures(g.gl); await Promise.all([seen, ...[...g.people].map(async ([w, old]) => { const c = CAST[w as string]; if (!c) return; try {
    /* Nora has a figure of her own; hut21.ts puts her into the bed */ if ((w as string) === 'x_nora' && !new URLSearchParams(location.search).has('oldnora')) { const n = await nora({ renderer: g.gl }, { x: 0, y: 0.66, z: 1.45, yaw: 0 }); old.root.removeFromParent(); old.free(); g.people.set(w, Object.assign(n, { flat: 0, arms: () => undefined }) as unknown as typeof old); g.world.add(n.root); return; }
    const [file, who, act] = BASE[c.body], [B, A] = await Promise.all([kept(bodies, c.body, () => body(c.body, g.gl)), kept(files, file, () => Acts.read(`inch/town/acts/${file}.act`))]), n = new ((w as string) === 'x_nora' ? Lying : (w as string) === 'x_general' ? Nodding : Folk)(w as Who, new Figure(B, c.look, w), A, [who, act], old.pos, old.yaw, c); n.root.visible = old.root.visible; old.root.removeFromParent(); old.free(); g.people.set(w, n); g.world.add(n.root);
  } catch (e) { console.warn(w + ' stays grey', e); } })]);
}
export function undress21() { for (const b of bodies.values()) void b.then(freeBody); bodies.clear(); }
