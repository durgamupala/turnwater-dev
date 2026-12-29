import * as THREE from 'three';
import type { Kit, Move } from '../contract';
import { shapeOf } from '../moves/grip';
import type { Solid, Solids } from '../../foot/solids';
import type { Spot, Who } from '../map';
import { Acts } from './acts';
import { CAST, thing } from './cast';
import { body, Figure, freeBody, type Body } from './figure';
import { Hug } from './hug';
import { Townsman } from './person';
/* HALDEN'S FIVE in the lane (S5). They play one rehearsed piece together (lab/inch_town/roles/soldiers.js): round the corner, short stop, one falls over the bucket, two aim, the shot, up and away.
   They answer to the same calls as the grey ones, but where they stand is the piece's business: whoever sets their place starts the piece, move('fall') lets it go on past the stop, and what else is asked happens in the piece by itself.
   The scene reads the clock (`five()`), so that every sound falls on its moment. */
/** moments of the piece, s: written by the rehearsal's log line CUE */ export const CUE = { there: 4.47, fall: 5.37, shot: 6.22, run: 7.35, end: 16.3 };
/** in slow time they go on for this much at most: nobody runs before the bullets have flown */ const CREEP = 0.2;
/** what of him can lie on the stones, and how far round each the cloth reaches */ const LAIN = ['pelvis', 'spine_02', 'spine_03', 'Head', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r'], ROUND = [[0, 0], [0.1, 0.1], [-0.1, 0.1], [0.1, -0.1], [-0.1, -0.1]];
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
class Troop {
  t = 0; going = false; past = false; private crept = 0; private most = 0; readonly men = new Map<string, Soldier>(); bucket: THREE.Object3D | null = null; private fell: Solid | null = null; private under: { P: THREE.BufferAttribute; I: number[]; x: number; z: number } | null = null; left = 5;
  constructor(readonly acts: Acts, readonly bodies: Body[], readonly young: Body) {}
  /** one of them has lived through `own` s in all; `slow` = how slow the world is now */ to(own: number, slow: number) { const d = own - this.most; if (d <= 0) return; this.most = own; if (!this.going) return; if (slow < 0.3) { const k = Math.max(0, 1 - this.crept / CREEP); this.crept += d * k; this.t += d * k; } else this.t += d; if (!this.past) this.t = Math.min(this.t, CUE.fall); this.t = Math.min(this.t, this.acts.long('base')); }
  get gone() { return this.t >= CUE.end; }
  /** the bucket of the lane itself is what he falls over */
  pail(solids: Solids, from: THREE.Object3D) {
    if (!this.bucket) { let r = from; while (r.parent) r = r.parent; const all: THREE.Object3D[] = []; r.traverse((o) => { if (o.name === 'lane_bucket') all.push(o); }); if (!all.length) return; const o = (this.bucket = all[0]), B = o.position; /* the dark under it (places/props.ts, done) */ r.traverse((q) => { if (q.name !== 'touch' || this.under) return; const P = (q as THREE.Mesh).geometry.getAttribute('position') as THREE.BufferAttribute, I: number[] = []; for (let i = 0; i < P.count; i++) if (Math.abs(P.getX(i) - B.x) < 0.3 && Math.abs(P.getZ(i) - B.z) < 0.3) I.push(i); if (I.length) this.under = { P, I, x: B.x, z: B.z }; }); } if (!this.going) return;
    const o = this.bucket; this.acts.thing('lane_bucket', 'base', this.t, o.position, o.quaternion); o.position.y += solids.ground(o.position.x, o.position.z); o.updateMatrixWorld(true); const u = this.under; if (u) { const dx = o.position.x - u.x, dz = o.position.z - u.z; if (Math.abs(dx) + Math.abs(dz) > 1e-4) { for (const i of u.I) u.P.setXYZ(i, u.P.getX(i) + dx, u.P.getY(i), u.P.getZ(i) + dz); u.P.needsUpdate = true; u.x = o.position.x; u.z = o.position.z; } }
    /* its hard edge lies where it lies */ if (this.t > CUE.fall + 0.5 && !this.fell) { const was = solids.list.find((s) => s.id === 'lane_bucket'); if (was) { solids.remove(was); const p = V(), q = new THREE.Quaternion(); this.acts.thing('lane_bucket', 'base', this.acts.long('base'), p, q); this.fell = solids.add({ ...was, x: p.x, z: p.z, round: undefined, turn: 0, hx: 0.19, hz: 0.19 }); } }
  }
  async free() { for (const b of this.bodies) b.geo.dispose(); freeBody(this.young); }
}
export class Soldier extends Townsman {
  override readonly root = new THREE.Group(); private own = 0; private was = 0; private set = V(1e9); private gunRoot: THREE.Object3D;
  constructor(who: Who, fig: Figure, readonly troop: Troop, readonly gun: THREE.Mesh, private kit: Kit, private solids: Solids) { super(who, fig, troop.acts); this.root.name = who; this.root.add(fig.root, gun); this.gunRoot = gun; this.was = kit.now(); this.holding = () => (this.grips ? [gun] : []); troop.men.set(who, this); this.step(0); this.root.visible = false; }
  /** soldier1 loses his when he falls */ get grips() { return this.who !== 'soldier1' || this.troop.t < CUE.fall + 0.35; }
  /** the clock of the piece, s */ get clock2() { return this.troop.t; }
  override move(m: Move) { if (m === 'fall') this.troop.past = true; }
  override step(dt: number) {
    const T = this.troop, now = this.kit.now(), real = now - this.was; this.was = now; /* somebody set him going */ if (dt > 0 && !T.going && this.set.x < 1e8 && Math.hypot(this.pos.x - this.set.x, this.pos.z - this.set.z) > 1e-3 && this.ready) T.going = true; this.ready ||= dt > 0;
    this.own += dt; T.to(this.own, real > 1e-4 ? dt / real : 1); this.at(T.t); super.step(dt); this.stand(dt); if (this.who === 'soldier1') this.lies(dt); this.set.copy(this.pos); this.root.visible = T.going && !T.gone;
    const g = this.gunRoot; T.acts.thing('rifle_' + this.who.slice(-1), 'base', T.t, g.position, g.quaternion); g.position.y += this.grips ? this.lift : this.solids.ground(g.position.x, g.position.z); this.hug(dt); if (this.who === 'soldier1' && this.root.parent) T.pail(this.solids, this.root);
  } private ready = false;
  /** the two who aim: from the cheek to the chest and back their hands stay on the wood */ private hug(dt: number) { const t = this.troop.t; if ((this.who !== 'soldier2' && this.who !== 'soldier5') || t < CUE.fall || t > CUE.run + 1.2) return; this.gunRoot.updateMatrixWorld(true); this.shape ??= shapeOf(this.gunRoot).shape; for (const s of ['l', 'r'] as const) { const H = (this.hugs[s] ??= { h: new Hug([this.fig.mesh], s), by: V() }); H.by.multiplyScalar(Math.exp(-dt * 6)); if (H.by.lengthSq() > 1e-8) this.reaches(s, H.by); for (let i = 0; i < 5; i++) { const p = H.h.push(this.shape, step1, 0.011, 0.0085); if (!p) break; H.by.add(p); if (H.by.length() > 0.08) { H.by.setLength(0.08); break; } this.reaches(s, p); } } } private hugs: { l?: { h: Hug; by: THREE.Vector3 }; r?: { h: Hug; by: THREE.Vector3 } } = {}; private shape: ((p: THREE.Vector3) => number) | null = null;
  /** who sits or lies has the stones under his back, not under his shoes: he lies on the highest of them */ private bed = 0; private flat01 = 0; override get lift() { const l = super.lift; return l + (Math.max(this.bed, l) - l) * this.flat01; }
  private lies(dt: number) { const B = this.fig.bone, low = B.pelvis.matrixWorld.elements[13] - this.pos.y; this.flat01 = 1 - THREE.MathUtils.smoothstep(low, 0.35, 0.75); if (this.flat01 <= 0) return; let h = -1; for (const n of LAIN) { const e = B[n].matrixWorld.elements; for (const [x, z] of ROUND) h = Math.max(h, this.solids.ground(e[12] + x, e[14] + z) + 0.02); } this.bed += (h - this.bed) * Math.min(1, dt * 13); }
  /** the drawn ground under each shoe */ private stand(dt: number) { for (const s of ['l', 'r'] as const) { const e = this.fig.bone['ball_' + s].matrixWorld.elements, h = this.solids.ground(e[12], e[14]); if (Math.abs(h) < 0.12) this.sole[s] += (h - this.sole[s]) * (dt ? Math.min(1, dt * 13) : 1); } }
  override free() { super.free(); this.root.removeFromParent(); if (--this.troop.left <= 0) { if (troop && this.troop.men.size) troop = null; void this.troop.free(); } }
}
const step1 = V();
let troop: Promise<Troop> | null = null;
async function gather(kit: Kit): Promise<Troop> { const base = 'inch/town/', [A, young] = await Promise.all([Acts.read(base + 'acts/soldiers.act'), body('young', kit.renderer)]); return new Troop(A, [], young); }
/** one of them by name. All five share one piece, one body and its pictures */
export async function soldier(kit: Kit, who: Who, _at: Spot, _floor: number, solids: Solids): Promise<Soldier> {
  const p = (troop ??= gather(kit)); p.catch(() => { troop = null; }); const T = await p, { soldierBody } = await import('./soldier'), B = soldierBody(T.young, who); T.bodies.push(B); return new Soldier(who, new Figure(B, CAST[who].look, who), T, (await thing('rifle_' + who.slice(-1))) as THREE.Mesh, kit, solids);
}
/** the clock of the piece, for the scene; null = the grey ones are there */ export const five = (p: object | undefined): (() => number) | null => (p instanceof Soldier ? () => p.clock2 : null);
