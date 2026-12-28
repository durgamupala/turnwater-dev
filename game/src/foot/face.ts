import * as THREE from 'three';
/* A face that is never still. What a face does by itself all day: the brows wander a little and not both alike, the lips part, press together or
   move to one side, the lids sink and open again, and it breathes. On top of that lies what somebody feels, and that comes at its own pace: a
   fright in a tenth of a second, a smile in half a second, and it goes slowly. Works on any figure whose skin has these shapes by name; what a
   figure does not have is left out. */
export const SHAPES = ['blink_L', 'blink_R', 'brow_up_L', 'brow_up_R', 'mouth_open', 'smile', 'pucker', 'worry', 'frown', 'squint_L', 'squint_R', 'sneer', 'press'] as const; type Shape = (typeof SHAPES)[number]; type Look = Partial<Record<Shape, number>>;
export type Feeling = 'effort' | 'fear' | 'relief' | 'warm' | 'sad' | 'watchful' | 'pain' | 'joy' | 'yawn';
/** how each feeling sits in the face when it is there in full. Raju, 28 Dec: at half these values she had "a flat face": from three metres away one must see what she feels */
const FELT: Record<Feeling, Look> = {
  effort: { frown: 0.8, squint_L: 0.6, squint_R: 0.7, press: 0.7, sneer: 0.45 }, fear: { brow_up_L: 0.9, brow_up_R: 0.8, worry: 0.85, mouth_open: 0.32 }, relief: { brow_up_L: 0.42, brow_up_R: 0.36, mouth_open: 0.2, smile: 0.42, blink_L: 0.2, blink_R: 0.2 },
  warm: { smile: 0.8, squint_L: 0.36, squint_R: 0.42, brow_up_L: 0.2, brow_up_R: 0.16 }, sad: { worry: 0.95, press: 0.3, blink_L: 0.22, blink_R: 0.22 }, watchful: { frown: 0.5, squint_L: 0.32, squint_R: 0.4, press: 0.2 }, pain: { frown: 0.95, squint_L: 0.95, squint_R: 0.9, sneer: 0.8, mouth_open: 0.25, worry: 0.3 },
  joy: { smile: 1, squint_L: 0.55, squint_R: 0.6, mouth_open: 0.26, brow_up_L: 0.24, brow_up_R: 0.2 }, yawn: { mouth_open: 0.95, blink_L: 0.95, blink_R: 0.95, brow_up_L: 0.5, brow_up_R: 0.5, squint_L: 0.6, squint_R: 0.6, frown: 0.25, sneer: 0.3 } };
/** seconds it takes to come, and to go */ const PACE: Record<Feeling, [number, number]> = { effort: [0.25, 0.9], fear: [0.09, 1.6], relief: [0.5, 2], warm: [0.4, 1.3], sad: [0.9, 2.5], watchful: [0.5, 1.5], pain: [0.08, 1.2], joy: [0.3, 1.6], yawn: [0.9, 0.45] };
/** small things a face does with no reason: what, how long it comes, stays and goes, s */
const HABITS: [Look, number, number, number][] = [[{ press: 0.4 }, 0.16, 0.35, 0.3], [{ brow_up_L: 0.3, brow_up_R: 0.26 }, 0.12, 0.2, 0.4], [{ mouth_open: 0.1 }, 0.3, 0.8, 0.5], [{ smile: 0.16 }, 0.35, 0.9, 0.8], [{ squint_L: 0.35, squint_R: 0.35 }, 0.15, 0.5, 0.4], [{ frown: 0.24 }, 0.25, 0.7, 0.6], [{ pucker: 0.16, press: 0.15 }, 0.25, 0.3, 0.4], [{ brow_up_L: 0.24 }, 0.15, 0.3, 0.4], [{ sneer: 0.12, squint_R: 0.14 }, 0.14, 0.12, 0.3]];
const ease = (x: number) => { const t = Math.max(0, Math.min(1, x)); return t * t * (3 - 2 * t); };
export class Face {
  private on: { m: THREE.Mesh; i: number; s: number }[] = []; private feel: Partial<Record<Feeling, number>> = {}; private want: Partial<Record<Feeling, number>> = {}; private t = 0; private next = 1.2; private habit: { h: (typeof HABITS)[number]; t: number; k: number } | null = null; private last = -1; private lid = 1.4; private twice = false; private ph: number[]; private breathAt = 0;
  /** 0 to 1: how much air is in the chest now, and how hard this body has to breathe */ air = 0; hard = 0; /** how far each shape is now */ readonly now: Record<Shape, number>;
  constructor(root: THREE.Object3D, private rnd: () => number = Math.random) { root.traverse((o) => { const m = o as THREE.Mesh, d = m.morphTargetDictionary; if (d) SHAPES.forEach((n, s) => { if (d[n] !== undefined) this.on.push({ m, i: d[n], s }); }); }); this.ph = Array.from({ length: 24 }, () => rnd() * 6.28); this.now = Object.fromEntries(SHAPES.map((s) => [s, 0])) as Record<Shape, number>; }
  /** what this somebody feels from now on, 0 to 1; 0 lets it go */ feels(f: Feeling, k: number) { this.want[f] = k; } calm() { for (const f of Object.keys(this.want) as Feeling[]) this.want[f] = 0; }
  /** a wandering value between -1 and 1 that never comes round the same */ private drift(i: number, slow: number) { const t = this.t / slow, p = this.ph; return (Math.sin(t + p[i]) + Math.sin(t * 1.73 + p[i + 8]) * 0.7 + Math.sin(t * 2.91 + p[i + 16]) * 0.4) / 2.1; }
  /** @param lids how far the look downwards takes the lids along  @param blink the eyes ask for a blink  @param mouth somebody else moves the mouth just now (speech): 0 to 1  @param up how far the eyes look up, rad */
  step(dt: number, o: { lids?: number; blink?: boolean; mouth?: number; up?: number; asleep?: boolean } = {}) {
    this.t += dt; const L = this.now, add = (l: Look, k: number) => { for (const s in l) L[s as Shape] += l[s as Shape]! * k; }; for (const s of SHAPES) L[s] = 0; let strong = 0;
    for (const f of Object.keys(FELT) as Feeling[]) { const w = this.want[f] ?? 0, v = this.feel[f] ?? 0, T = PACE[f][w > v ? 0 : 1]; const n = this.feel[f] = v + (w - v) * (1 - Math.exp(-dt * 2.3 / T)); if (n > 0.003) add(FELT[f], n * (1 + 0.14 * this.drift(3, 0.7))); strong = Math.max(strong, n); }
    // breathing: slow at rest, fast and through the open mouth after running
    this.breathAt += dt * (0.22 + 0.42 * this.hard); const b = this.breathAt % 1; this.air = b < 0.42 ? ease(b / 0.42) : 1 - ease((b - 0.42) / 0.5); const pant = Math.min(1, Math.max(0, this.hard - 0.2) / 0.6); /* one cannot pant with pressed lips */ L.press *= 1 - pant; L.mouth_open += pant * (0.16 + 0.2 * this.air); L.brow_up_L += 0.1 * pant; L.brow_up_R += 0.08 * pant; L.sneer += 0.05 * this.air * (0.4 + this.hard);
    if (!o.asleep) {
      // never still, and never the same on both sides
      L.brow_up_L += 0.05 + 0.07 * this.drift(0, 1.9); L.brow_up_R += 0.05 + 0.07 * this.drift(1, 2.3); L.smile += 0.035 + 0.05 * this.drift(2, 3.1); L.press += Math.max(0, 0.12 * this.drift(4, 2.7)); L.frown += Math.max(0, 0.12 * this.drift(5, 3.7)); L.squint_L += Math.max(0, 0.06 + 0.1 * this.drift(6, 1.7)); L.squint_R += Math.max(0, 0.06 + 0.1 * this.drift(7, 2.1)); L.mouth_open += 0.012 + 0.012 * this.drift(3, 1.3); const up = Math.max(0, o.up ?? 0) * 1.6; L.brow_up_L += up; L.brow_up_R += up;
      const H = this.habit; if (H) { H.t += dt; const [l, a, s, z] = H.h, k = H.t < a ? ease(H.t / a) : H.t < a + s ? 1 : 1 - ease((H.t - a - s) / z); add(l, k * H.k * (1 - 0.7 * strong)); if (H.t > a + s + z) this.habit = null; } else if ((this.next -= dt) <= 0) { let i = Math.floor(this.rnd() * HABITS.length); if (i === this.last) i = (i + 1) % HABITS.length; this.last = i; this.habit = { h: HABITS[i], t: 0, k: 0.9 + 0.7 * this.rnd() }; this.next = 0.5 + 2.6 * this.rnd(); }
    }
    // the lids: 75 thousandths down, twice that up, now and then two in a row
    if (o.blink && this.lid > 0.08) this.lid = 0; this.lid -= dt; const D = 0.075, U = 0.17; if (this.lid < -D - U) { this.twice = !this.twice && this.rnd() < 0.12; this.lid = this.twice ? 0.12 : 1.4 + this.rnd() * 4.2 * (1 - 0.4 * strong); } const s = -this.lid, shut = o.asleep ? 1 : s <= 0 ? 0 : s < D ? ease(s / D) : 1 - ease((s - D) / U); for (const e of ['L', 'R'] as const) { const n = `blink_${e}` as Shape; L[n] = Math.max(shut, Math.min(0.5 + 0.5 * (this.feel.yawn ?? 0), L[n] + (o.lids ?? 0) + 0.03 + 0.03 * this.drift(6, 2.9))); L[`squint_${e}` as Shape] += 0.12 * shut; L[`brow_up_${e}` as Shape] -= 0.05 * shut; }
    // speech has the mouth; lips that press do not part
    const talk = o.mouth ?? 0; L.press *= 1 - talk; L.pucker *= 1 - talk; if (talk) L.mouth_open *= 1 - talk; L.mouth_open *= 1 - Math.min(1, L.press); for (const n of SHAPES) L[n] = Math.max(0, Math.min(1, L[n])); for (const { m, i, s: n } of this.on) if (!(talk && SHAPES[n] === 'mouth_open')) m.morphTargetInfluences![i] = L[SHAPES[n]];
  }
}
/** the chest rises and the shoulders go up a little with the air; call it after the pose, before the hands are laid on anything */
export function breathe(bones: Record<string, THREE.Object3D | undefined>, air: number, hard: number, spin: (b: THREE.Object3D, q: THREE.Quaternion) => void, yaw: number) {
  const k = (air - 0.4) * (0.012 + 0.03 * hard), X = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw)), Z = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw)), q = (a: THREE.Vector3, r: number) => new THREE.Quaternion().setFromAxisAngle(a, r), c = bones.spine_03, n = bones.neck_01; if (c) spin(c, q(X, -k)); if (n) spin(n, q(X, k)); if (bones.clavicle_l) spin(bones.clavicle_l, q(Z, k * 1.3)); if (bones.clavicle_r) spin(bones.clavicle_r, q(Z, -k * 1.3));
}
