import * as THREE from 'three';
import { Thumb } from './bot';
import { Sim, type Body } from './sim';
import { world } from './world';

/* STRIKING BACK. The same battle from the other end: you send, the rival's robot stands on his bridge and catches.
   What he catches he throws at your gate. Break his bridge before the clock runs out. No drawing here. */
export type Sent = 'jet' | 'charge' | 'train' | 'tower';
export const COST: Record<Sent, number> = { jet: 2, charge: 2, train: 3, tower: 8 };
/** seconds before the same card can go again, so one card over and over is never the answer */ export const RELOAD: Record<Sent, number> = { jet: 2, charge: 3, train: 4, tower: 8 };
export const FULL = 10, SECS = 40;
type Inner = { beats: [number, () => void][]; jet(k: number): void; train(): void; charging(): void; uproot(): void };

export class Strike {
  sim: Sim; energy = 6; sent = 0; readonly wait: Record<Sent, number> = { jet: 0, charge: 0, train: 0, tower: 0 }; private thumb: Thumb; private side = 1;
  constructor(skill: number, R: () => number = Math.random) {
    const cam = new THREE.PerspectiveCamera(57, 390 / 844, 0.5, 2400); cam.position.set(0, 31, 50); cam.lookAt(0, 15.2, -50); cam.updateMatrixWorld();   // what he sees
    const w = world(cam, () => ({ w: 390, h: 844 }), R), S = this.sim = new Sim(w, false, false, false, true); this.thumb = new Thumb(S, w, skill, R);
    (S as unknown as Inner).beats = [[1e9, () => {}]]; S.bodies = S.bodies.filter((b) => b.kind !== 'airship' && !b.enemy); S.arrive = 3; S.hold = 1;
  }
  get left() { return Math.max(0, SECS - this.sim.t); }
  get gone() { let n = 0; for (const p of this.sim.panes) if (p >= 1) n++; return n; }
  /** the nine lengths that must fall, worst first from the right, as his bar shows them */
  get toGo() { const d = Array.from(this.sim.panes).sort((a, b) => a - b); return d.slice(3); }
  /** his men are already running: one battalion at a time */ busy(k: Sent) { return (k === 'charge' || k === 'tower') && this.sim.bodies.some((b) => b.kind === k); }
  can(k: Sent) { return !this.sim.over && this.left > 0 && this.energy >= COST[k] && !this.busy(k) && this.wait[k] <= 0; }
  send(k: Sent) {
    if (!this.can(k)) return false; this.energy -= COST[k]; this.wait[k] = RELOAD[k]; this.sent++; const S = this.sim, I = S as unknown as Inner, had = new Set<Body>(S.bodies), fresh = () => S.bodies.find((b) => !had.has(b) && b.kind === k);
    if (k === 'jet') { I.jet((this.side = -this.side)); const j = fresh(); if (j?.goal) { j.p.lerp(j.goal, 0.47); } }   // it comes in over your own shoulder
    else if (k === 'train') { I.train(); const e = fresh(); if (e) { e.p.z = -152; e.p.x = S.w.rail(-152); } }
    else if (k === 'charge') I.charging(); else I.uproot();
    return true;
  }
  tick(dt: number) { for (const k in this.wait) this.wait[k as Sent] = Math.max(0, this.wait[k as Sent] - dt); this.energy = Math.min(FULL, this.energy + dt * 1.15); this.thumb.tick(dt); }
}
