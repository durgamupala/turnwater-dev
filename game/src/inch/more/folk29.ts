import * as THREE from 'three';
import type { Game } from '../game';
import type { Grey } from '../grey';
import type { Who } from '../map';
import { Acts } from '../town/acts';
import { body, Figure, type Body } from '../town/figure';
import { BASE, CAST, Folk, bodies, files, kept, type Cast } from './folk';
import { Lying } from './folk21';
/* THE PEOPLE OF S29 TO THE END get bodies and clothes: the light figures of the living town, led by the scene (folk.ts). The bodies are fetched before the scene begins (load29), so that Stage.who has them at once.
   Whoever is named elsewhere looks the same here. Colours a scene asks for (Looks) are kept: they become the colour of the coat, the hair, the skin. */
type C3 = [number, number, number]; interface Looks { tall?: number; coat?: number; skin?: number; hair?: number }
const lin = (c: number, k = 1): C3 => { const q = new THREE.Color(c); return [q.r * k, q.g * k, q.b * k]; }, light = (c: number) => { const [r, g, b] = lin(c); return 0.3 * r + 0.59 * g + 0.11 * b; };
const WHO: Record<string, Partial<Cast> & { body: string }> = {
  x_general: CAST.x_general, x_victor: { ...CAST.x_victor, tall: 1.76 }, x_rosa: { body: 'nurse', tall: 1.68, look: { top: [0.2, 0.075, 0.04], low: [0.05, 0.05, 0.058], hair: [0.11, 0.05, 0.028, 0.85], skin: [0.92, 0.86, 0.82] } }, x_cook: CAST.x_cook, x_nurse: CAST.x_nurse,
  x_nora: { body: 'pia', tall: 1.3, look: { top: [0.3, 0.3, 0.28], low: [0.22, 0.22, 0.21], hair: [0.16, 0.1, 0.05, 0.85], skin: [1.08, 1.1, 1.12] } }, x_doctor: { body: 'senior', tall: 1.76, look: { top: [0.27, 0.27, 0.26], low: [0.05, 0.05, 0.055], hair: [0.3, 0.29, 0.28, 0.75], skin: [0.62, 0.58, 0.56] } },
  x_mother: { body: 'tove' }, x_cards1: { body: 'senior' }, /* who sits has no apron to hang through the seat */ x_cards2: { body: 'young' }, x_leg: { body: 'bram3' }, x_boots1: { body: 'young' }, x_boots2: { body: 'bram3' }, x_gunboy: { body: 'young' }, x_c1: { body: 'nurse' }, x_c2: { body: 'young' }, x_c3: { body: 'senior' }, x_c4: { body: 'bram3' }, x_c5: { body: 'tove' }, x_c6: { body: 'senior' }, x_c7: { body: 'nurse' }, x_c8: { body: 'bram3' },
};
const KINDS = ['young', 'bram3', 'senior', 'nurse', 'young', 'tove', 'bram3'], got = new Map<string, Body>(), acts = new Map<string, Acts>();
export async function load29(g: Game): Promise<void> {
  if (new URLSearchParams(location.search).has('grey') || new URLSearchParams(location.search).has('plain')) return;
  await Promise.all(['senior', 'nurse', 'young', 'bram3', 'tove', 'pia', 'soldier8'].map(async (k) => { try { const [B, A] = await Promise.all([kept(bodies, k, () => body(k, g.gl)), kept(files, BASE[k][0], () => Acts.read(`inch/town/acts/${BASE[k][0]}.act`))]); got.set(k, B); acts.set(k, A); } catch (e) { got.delete(k); console.warn(k + ' stays grey', e); } }));
}
function cast(who: string, l: Looks): Cast {
  let h = 0; for (const c of who) h = (h * 31 + c.charCodeAt(0)) % 9973; const w = WHO[who.startsWith('x_nora') ? 'x_nora' : who] ?? { body: KINDS[h % KINDS.length] }, coat = lin(l.coat ?? 0x7d7a74, 0.62), k = THREE.MathUtils.clamp(light(l.skin ?? 0xb98a64) / light(0xb98a64), 0.45, 1.4), low = lin([0x3b3a3a, 0x4a4238, 0x35383f, 0x453c30][h % 4]);
  return { ...w, body: w.body, tall: w.tall ?? l.tall ?? 1.7, look: w.look ?? { top: coat, wool: coat, low, hair: [...lin(l.hair ?? 0x3b3a3a), 0.85], skin: [k, k * 0.98, k * 0.97] } };
}
/** the figure for this name, or null: then he stays grey */
export function made29(who: string, x: number, y: number, z: number, yaw: number, l: Looks): Grey | null {
  const c = cast(who, l), B = got.get(c.body), A = acts.get(c.body); if (!B || !A) return null; const [, w, a] = BASE[c.body]; return new Folk(who as Who, new Figure(B, c.look, who), A, [w, a], new THREE.Vector3(x, y, z), yaw, c);
}
const M = new THREE.Matrix4(), T = new THREE.Matrix4(), v = new THREE.Vector3();
/** a child in a bed that is carried: she goes with it, also up a slope */
class InBed extends Lying {
  frame: THREE.Object3D | null = null; heels = -0.6;
  override step(dt: number) {
    const G = this.frame; if (!G) return; let on = true; for (let o: THREE.Object3D | null = G; o; o = o.parent) on &&= o.visible; this.root.visible = on; if (!on) return; G.updateWorldMatrix(true, false); v.set(0, 0.755, this.heels).applyMatrix4(G.matrixWorld); const e = G.matrixWorld.elements, yaw = Math.atan2(e[8], e[10]);
    this.lies = true; Object.assign(this.bed, { x: v.x, y: v.y, z: v.z, yaw }); this.pos.copy(v); super.step(dt); M.makeTranslation(v.x, v.y, v.z).multiply(T.extractRotation(G.matrixWorld)).multiply(T.makeRotationY(-yaw)).multiply(T.makeTranslation(-v.x, -v.y, -v.z)); for (const o of this.fig.bones) o.matrixWorld.premultiply(M);
  }
}
/** lays her into this bed (its head is at +z); false: no body, the plain shapes stay */
export function bedded(g: Game, who: string, bed: THREE.Object3D, long: number): boolean {
  const c = cast(who, {}), B = got.get(c.body), A = acts.get(c.body); if (!B || !A) return false; const [, w, a] = BASE[c.body], id = (who + '_lies') as Who, p = new InBed(id, new Figure(B, c.look, id), A, [w, a], new THREE.Vector3(), 0, c); p.frame = bed; p.heels = long / 2 - 0.12 - c.tall!; /* the pillow is under her head, not under her back */ bed.parent?.traverse((o) => { if (/_pillow$/.test(o.name)) { o.scale.z = 0.6; o.position.z = long / 2 - 0.14; } }); g.people.get(id)?.root.removeFromParent(); g.people.set(id, p); g.world.add(p.root); return true;
}
