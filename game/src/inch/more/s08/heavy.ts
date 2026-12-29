import * as THREE from 'three';
import type { Game } from '../../game';
import { lob, type Flyer } from '../../hands';
import { V } from './stage';
/* Something you can lift from afar. It lies somewhere (a cart, a chimney, a tree); its ring lights when you are near enough. Heavy things need both hands: one hand only makes them rattle.
   Held, it hangs before you; SEND or a flick lets it fly where you look; both hands off, and it sinks back to where it was. */
export class Heavy {
  state: 'lies' | 'held' | 'back' | 'gone' = 'lies'; private f: Flyer[] = []; readonly home: { p: THREE.Vector3; q: THREE.Quaternion }; private t = 0; /** it may be taken now */ on = true; /** it has just been sent: the thing in the air */ sent: Flyer | null = null; private rattle = 0;
  constructor(readonly g: Game, readonly id: string, readonly o: THREE.Object3D, readonly at: { /** you can reach it from here, m round this place */ x: number; z: number; r: number }, readonly two = true, readonly size = 0.5, readonly speed = 12, /** how it hangs: before you, over the ground, m */ private hang: [number, number] = [2.7, 2.1]) { this.home = { p: o.position.clone(), q: o.quaternion.clone() }; }
  get near() { const p = this.g.you.pos; return Math.hypot(p.x - this.at.x, p.z - this.at.z) < this.at.r; }
  get hands() { return this.f.filter((q) => q.state === 'held').length; }
  private offer() { const y = this.g.you.pos, a = this.g.eye.yaw, F = [Math.sin(a), Math.cos(a)], n = this.two ? 2 : 1; return Array.from({ length: n }, (_, i) => { const s = n === 1 ? 0.25 : i ? -0.45 : 0.45; return { x: y.x + F[0] * 1.3 + F[1] * s, y: y.y + 1.35, z: y.z + F[1] * 1.3 - F[0] * s }; }); }
  private end() { for (const q of this.f) this.g.h.drop(q); this.f = []; }
  step(dt: number) {
    const g = this.g; this.t += dt; if (this.state === 'gone') return; const ready = this.on && (this.near || this.state === 'held');
    if (!ready) { if (this.f.length) this.end(); } else { const P = this.offer(); if (!this.f.length) this.f = P.map((p, i) => g.h.add(`${this.id}_h${i}`, p, { x: 0, y: 0, z: 0 }, 'thing', { g: 0, hang: 0, r: 0.05, side: this.two ? (i ? 'right' : 'left') : null })); this.f.forEach((q, i) => { Object.assign(q.p, P[i]); if (q.state === 'fly' && q.by !== 'you') { q.hang = 0; q.v = { x: 0, y: 0, z: 0 }; q.done = false; q.t = 0; } }); }
    const n = this.hands, shot = this.f.find((q) => q.by === 'you' && q.state === 'fly'), o = this.o;
    if (shot && (this.state === 'held')) { /* away with it */ const best = g.h.aimed(), a = g.h.aim, p = { x: o.position.x, y: o.position.y, z: o.position.z }, G = 9.8; this.end(); this.state = 'gone'; const v = best ? lob(p, best.p, this.speed, G) : { x: a.x * this.speed, y: a.y * this.speed + 3.5, z: a.z * this.speed }; this.sent = g.h.add(this.id, p, v, 'you', { r: this.size, g: G }); g.sound.play('send'); return; }
    if (shot) { this.end(); return; }
    if (n === (this.two ? 2 : 1)) { if (this.state !== 'held') { this.state = 'held'; this.t = 0; g.sound.play('plank', o.position.clone()); } } else if (this.state === 'held') { this.state = 'back'; this.t = 0; } else if (n === 1) this.rattle += dt;
    if (this.state === 'held') { const y = g.you.pos, a = g.eye.yaw, to = V(y.x + Math.sin(a) * this.hang[0], y.y + this.hang[1], y.z + Math.cos(a) * this.hang[0]); o.position.lerp(to, 1 - Math.exp(-dt * Math.min(7, 1.5 + this.t * 5))); o.rotation.y += (Math.sin(this.t * 1.3) * 0.12 - 0) * dt; g.pull = Math.min(1, 0.35 + this.t * 0.08); }
    else if (this.state === 'back') { o.position.lerp(this.home.p, 1 - Math.exp(-dt * 5)); o.quaternion.slerp(this.home.q, 1 - Math.exp(-dt * 5)); g.pull = 0; if (o.position.distanceTo(this.home.p) < 0.02) { o.position.copy(this.home.p); o.quaternion.copy(this.home.q); this.state = 'lies'; g.sound.play('plank', o.position.clone()); } }
    else if (n === 1 && this.two) o.position.y = this.home.p.y + Math.abs(Math.sin(this.rattle * 23)) * 0.025;
  }
  free() { this.end(); }
}
