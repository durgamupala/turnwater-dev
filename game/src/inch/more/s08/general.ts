import * as THREE from 'three';
import type { Game } from '../../game';
import type { Flyer } from '../../hands';
import type { Grey } from '../../grey';
import { V, clamp, type Stage } from './stage';
/* The General in the open: he walks after you, stops with his left hand whatever comes at him, and puts it down beside the road. His right hand never leaves his coat.
   He has only the one: while something hangs before it, a second thing gets through. */
export class General {
  p: Grey; /** what hangs before his hand, and how long already */ has: { o: THREE.Object3D; t: number; to: THREE.Vector3; id: string } | null = null; hold = 0; /** s he stands and does nothing: he was hit */ stun = 0; caught = 0; hits = 0; /** how many he has put beside the road */ row = 0; /** m/s, before he hurries */ pace = 1.5; follow = true; /** s he stands there with it before he puts it down */ slow = 1.6;
  constructor(readonly g: Game, readonly s: Stage, x: number, z: number, yaw: number, readonly road: { x0: number; x1: number }, y = 0) { this.p = s.person('x_general', x, z, yaw, y, { coat: 0x4a3b2c, tall: 1.86 }); /* the right hand is in his coat */ this.p.reach.right = V(); }
  /** he can't stop anything now */ get full() { return !!this.has || this.stun > 0; }
  get chest() { return V(this.p.pos.x, this.p.pos.y + 1.35, this.p.pos.z); }
  /** the right hand stays in his coat, whatever he does */ coat() { const p = this.p, x = Math.sin(p.yaw), z = Math.cos(p.yaw); (p.reach.right ??= V()).set(p.pos.x + x * 0.2 + z * 0.02, p.pos.y + 1.24, p.pos.z + z * 0.2 - x * 0.02); }
  target(r = 0.5) { this.g.h.targets = [{ id: 'x_general', p: this.chest, r }]; }
  private down() { const h = this.has!; this.has = null; { h.o.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(h.o), S = b.getSize(V()), c = b.getCenter(V()); this.s.hard(h.id + '_row', c.x, c.z, b.min.y, [S.x, S.y, S.z], { kind: 'loose' }); } this.row++; this.g.sound.play('plank', h.o.position.clone()); }
  step(dt: number, way?: { x: number; z: number }) {
    const { g, p } = this, y = g.you.pos, f = V(Math.sin(p.yaw), 0, Math.cos(p.yaw)); this.stun = Math.max(0, this.stun - dt); this.coat(); this.target(); p.look(V(y.x, y.y + 1.5, y.z));
    for (const q of [...g.h.things]) { if (q.by !== 'you' || q.state !== 'fly' || q.done) continue; const c = this.chest, d = Math.hypot(q.p.x - c.x, q.p.y - c.y, q.p.z - c.z), going = (c.x - q.p.x) * q.v.x + (c.z - q.p.z) * q.v.z > 0; if (d > 3.4 || !going) continue; const o = g.find(q.id); if (!o) continue;
      if (!this.full) this.take(q, o); else if (d < 0.75 + q.r) { q.done = true; q.v = { x: -q.v.x * 0.15, y: 1.5, z: -q.v.z * 0.15 }; this.hits++; this.stun = 2.6; g.sound.play('thud', c); g.h.ev.push({ k: 'pass', f: q, at: 'x_general' }); } }
    const h = this.has; if (h) { h.t += dt; const at = V(p.pos.x + f.x * 1.9, 1.75, p.pos.z + f.z * 1.9); if (h.t < this.hold) h.o.position.lerp(at, 1 - Math.exp(-dt * 9)); else { h.o.position.lerp(h.to, 1 - Math.exp(-dt * 5)); h.o.rotation.x *= 1 - Math.min(1, dt * 6); h.o.rotation.z *= 1 - Math.min(1, dt * 6); if (h.o.position.distanceTo(h.to) < 0.05) { h.o.position.copy(h.to); this.down(); } } p.reach.left = (p.reach.left ?? V()).copy(h.o.position); this.s.face('x_general', y, dt); return; } p.reach.left = null;
    if (this.stun > 0 || !this.follow) { this.s.face('x_general', y, dt); return; }
    const d = Math.hypot(y.x - p.pos.x, y.z - p.pos.z), v = this.pace + clamp((d - 6) * 0.28, 0, 2.6); if (d > 1.3) this.s.walk('x_general', way?.x ?? y.x, way?.z ?? y.z, v, dt, 0.4);
  }
  /** his hand stops it */
  take(q: Flyer, o: THREE.Object3D) { const { p, g } = this; g.h.drop(q); this.caught++; g.sound.play('close', this.chest); const b = new THREE.Box3().setFromObject(o), w = Math.max(b.max.x - b.min.x, 0.3) / 2, low = o.position.y - b.min.y, x = this.road.x0 + Math.max(w, 0.5) + 0.05; /* one behind the other, tidily, all on the same side */ this.has = { o, t: 0, id: q.id, to: V(x, low + 0.01, p.pos.z) }; this.hold = this.slow; }
}
