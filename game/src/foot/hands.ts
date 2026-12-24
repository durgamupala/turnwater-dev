import * as THREE from 'three';
import type { Eye } from './eye';
import type { Hero } from './hero';
import type { Solids } from './solids';
/* The one thing your hands can do: stop what flies at you, keep it floating at your shoulder while you walk, and send it where you
   look. One thing in each hand. Balls, shells and flower pots are all the same to them. */
export interface Thing { o: THREE.Object3D; p: THREE.Vector3; v: THREE.Vector3; r: number; /** how much it falls (1 = as it should) */ g: number; bounce: number; state: 'fly' | 'held' | 'rest'; hand: 0 | 1; /** who had it last: 0 you, else theirs */ by: number; /** seconds since it was stopped, sent or thrown */ t: number; /** stopped at the last moment: it leaves faster */ hot: boolean; hitYou: boolean; gone: boolean; near: number; /** it goes off at the first thing it touches */ burst?: (at: THREE.Vector3) => void; /** it hangs here by itself until a hand takes it */ hold?: THREE.Vector3 }
/** what a sent thing bends towards, and who may take it out of the air */
export interface Mark { p: THREE.Vector3; r: number; hit: (t: Thing) => boolean }
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), G = 9.8;
export class Hands {
  things: Thing[] = []; marks: Mark[] = []; root = new THREE.Group(); held: [Thing | null, Thing | null] = [null, null]; /** a hand is up, waiting: seconds left */ private open = 0; private wait = 0; private lift: [number, number] = [0, 0]; private push = 0; private pushHand: 0 | 1 = 0; private rings: { m: THREE.Mesh; t: number }[] = []; private t = 0; private gl: THREE.BufferGeometry;
  /** not yet: what you hold cannot be sent */ lock = false; /** a last look before it goes: may it? */ may: ((dir: THREE.Vector3) => boolean) | null = null;
  /** how much the air helps you: 1 as on the first day, 0 not at all */ thick = 1;
  onStop: (t: Thing, late: boolean) => void = () => { /* game */ }; onSend: (t: Thing) => void = () => { /* game */ }; onHurt: (t: Thing) => void = () => { /* game */ }; onLand: (t: Thing) => void = () => { /* game */ }; sound: (k: 'stop' | 'late' | 'send' | 'knock' | 'thud', v?: number) => void = () => { /* page */ };
  constructor(public hero: Hero, public eye: Eye, public solids: Solids, public cam: THREE.PerspectiveCamera) { this.gl = new THREE.RingGeometry(0.93, 1, 48); }
  add(o: THREE.Object3D, p: THREE.Vector3, v: THREE.Vector3, r: number, by: number, bounce = 0.5): Thing { const t: Thing = { o, p: p.clone(), v: v.clone(), r, g: 1, bounce, state: 'fly', hand: 0, by, t: 0, hot: false, hitYou: false, gone: false, near: 9 }; o.position.copy(p); this.root.add(o); this.things.push(t); return t; }
  drop(t: Thing) { t.gone = true; this.root.remove(t.o); this.things = this.things.filter((x) => x !== t); this.held = this.held.map((h) => (h === t ? null : h)) as [Thing | null, Thing | null]; }
  clear() { for (const t of [...this.things]) this.drop(t); this.open = 0; }
  get full() { return !!this.held[0] && !!this.held[1]; } get any() { return !!this.held[0] || !!this.held[1]; }
  private chest() { return this.hero.pos.clone().add(V(0, 1.3, 0)); }
  /** on its way to you: seconds until it is here */
  private due(t: Thing) { if (t.state !== 'fly' || t.by === 0 || t.hitYou) return 9; const d = this.chest().sub(t.p), s = t.v.length(); if (s < 2) return 9; const a = d.dot(t.v) / s; if (a < -0.3) return 9; const miss = Math.sqrt(Math.max(0, d.lengthSq() - a * a)); return miss > 1.5 ? 9 : Math.max(0, a) / s; }
  get coming() { return this.things.some((t) => this.due(t) < 1.3); }
  /** the word on the button now */
  get word(): 'Stop' | 'Send' | null { return this.coming && !this.full ? 'Stop' : this.any && !this.lock ? 'Send' : null; }
  press() { if (this.word === 'Stop') { if (this.wait <= 0) { this.open = 0.34; this.wait = 0.5; this.grab(); } } else if (this.any && !this.lock) this.send(); }
  private grab() { if (this.full || this.open <= 0) return; let b: Thing | null = null, bd = 3.1; const c = this.chest(); for (const t of this.things) { if (this.due(t) > 1.2) continue; const d = t.p.distanceTo(c); if (d < bd) { bd = d; b = t; } } if (!b) return; const right = this.right(), side = b.p.clone().sub(c).dot(right) > 0 ? 1 : 0, h = (this.held[side] ? 1 - side : side) as 0 | 1; this.held[h] = b; b.hand = h; b.state = 'held'; b.t = 0; b.hot = bd < 1.45; this.open = 0; this.wait = 0.12; this.ring(b.p, b.hot); this.eye.jolt(b.hot ? 0.5 : 0.25); this.sound(b.hot ? 'late' : 'stop'); this.onStop(b, b.hot); }
  private right() { const y = this.eye.yaw; return V(-Math.cos(y), 0, Math.sin(y)); }
  /** what a throw would go to now */
  private aim(from: THREE.Vector3) { const dir = V(); this.cam.getWorldDirection(dir); const o = this.cam.position; let best: Mark | null = null, k = Math.cos(9 * Math.PI / 180); for (const m of this.marks) { const c = m.p.clone().sub(o).normalize().dot(dir); if (c > k && !this.wall(from, m.p)) { k = c; best = m; } } return best; }
  private sight: THREE.Mesh | null = null;
  /** while you hold something, a thin ring stands round the one you would send it to */
  private aimed() { const b = this.held[0] ?? this.held[1], m = b && b.t > 0.35 && !this.lock ? this.aim(b.p) : null; if (!this.sight) { this.sight = new THREE.Mesh(this.gl, new THREE.MeshBasicMaterial({ color: new THREE.Color(1.5, 0.95, 0.25), transparent: true, depthTest: false, depthWrite: false, fog: false, side: THREE.DoubleSide })); this.sight.renderOrder = 5; this.root.add(this.sight); } this.sight.visible = !!m; if (m) { const d = m.p.distanceTo(this.cam.position); this.sight.position.copy(m.p); this.sight.quaternion.copy(this.cam.quaternion); this.sight.scale.setScalar(Math.max(0.62, d * 0.055) * (1 + 0.04 * Math.sin(this.t * 5))); } }
  /** out along your look, bent a little towards what you meant */
  send() {
    const h = (!this.held[0] ? 1 : !this.held[1] ? 0 : this.held[0].t >= this.held[1].t ? 0 : 1) as 0 | 1, b = this.held[h]; if (!b) return; const dir = V(); this.cam.getWorldDirection(dir); const o = this.cam.position, best = this.aim(b.p); if (this.may && !this.may(best ? best.p.clone().sub(o).normalize() : dir)) return;
    const far = best ? best.p.clone() : o.clone().addScaledVector(dir, this.solids.ray(o, dir, 60).t), sp = b.burst ? 46 : b.hot ? 36 : 25, d = far.sub(b.p), T = d.length() / sp; b.v.copy(d).multiplyScalar(1 / Math.max(0.05, T)); b.v.y += G * 0.35 * T / 2; b.g = 0.35; b.state = 'fly'; b.by = 0; b.t = 0; b.hitYou = false; this.held[h] = null; this.pushHand = h; this.push = 0.32; this.wait = 0.16; this.ring(b.p, b.hot); this.sound('send', b.hot ? 1.3 : 1); this.onSend(b);
  }
  private wall(a: THREE.Vector3, b: THREE.Vector3) { const d = b.clone().sub(a), L = d.length(); d.normalize(); return this.solids.ray(a, d, L, 0, true).t < L - 0.8; }
  private ring(p: THREE.Vector3, hot: boolean) { const m = new THREE.Mesh(this.gl, new THREE.MeshBasicMaterial({ color: hot ? new THREE.Color(2.4, 1.5, 0.5) : new THREE.Color(1.4, 1.4, 1.35), transparent: true, side: THREE.DoubleSide, depthWrite: false, fog: false })); m.position.copy(p); m.quaternion.copy(this.cam.quaternion); this.root.add(m); this.rings.push({ m, t: 0 }); }
  update(dt: number) {
    this.t += dt; this.wait -= dt; if (this.open > 0) { this.grab(); this.open -= dt; } const c = this.chest(), R = this.right(), F = V(-R.z, 0, R.x), n = V();
    for (const b of [...this.things]) {
      b.t += dt; if (b.state === 'held') { const s = b.hand ? 1 : -1, q = c.clone().addScaledVector(R, s * 0.5).addScaledVector(F, 0.36); q.y += 0.32 + Math.sin(this.t * 2.1 + b.hand * 2) * 0.03; if (b.t < 0.22) { /* it stops dead, and only then comes to you */ b.v.multiplyScalar(Math.exp(-dt * 60)); } else b.p.lerp(q, 1 - Math.exp(-dt * (b.t < 0.7 ? 7 : 13))); b.o.rotation.x += dt * 0.5; b.o.rotation.y += dt * 0.7; }
      else if (b.state === 'fly' && b.by && b.hold) b.p.copy(b.hold);
      else if (b.state === 'fly') {
        const due = this.due(b), dist = b.p.distanceTo(c); b.near = dist; /* the air grows thick in front of you: time enough to lift a hand */ const slow = due < 9 && !this.full && dist < 4.2 ? 1 - this.thick * 0.66 * (1 - Math.max(0, (dist - 2.6) / 1.6)) : 1, h = dt * slow; b.v.y -= G * b.g * h; const L = b.v.length() * h; if (L > 1e-5) {
          n.copy(b.v).normalize(); let stop = L; for (const m of this.marks) if (b.by === 0) { const d = m.p.clone().sub(b.p), a = d.dot(n); if (a > -m.r && a < L + m.r && d.lengthSq() - a * a < (m.r + b.r) ** 2) if (m.hit(b)) { stop = -1; break; } } if (stop < 0 || b.gone) continue;
          if (b.by !== 0 && !b.hitYou && dist < 0.55) { b.hitYou = true; b.v.multiplyScalar(-0.25); b.v.y = 1.5; b.g = 1; this.eye.jolt(0.9); this.sound('knock'); this.onHurt(b); continue; }
          const r = this.solids.ray(b.p, n, L + b.r, 0, true); if (r.hit && r.t < L + b.r) { b.p.addScaledVector(n, Math.max(0, r.t - b.r)); if (b.burst) { b.burst(b.p.clone()); continue; } const s = r.hit, cs = Math.cos(s.turn), sn = Math.sin(s.turn), x = b.p.x - s.x, z = b.p.z - s.z, u = x * cs - z * sn, w = x * sn + z * cs, ex = Math.abs(u) - s.hx, ez = Math.abs(w) - s.hz, ey = b.p.y - s.y1, m = V(); if (ey > ex && ey > ez) m.set(0, 1, 0); else if (ex > ez) m.set(Math.sign(u) * cs, 0, -Math.sign(u) * sn); else m.set(Math.sign(w) * sn, 0, Math.sign(w) * cs); const k = b.v.dot(m); if (k < 0) { b.v.addScaledVector(m, -k * (1 + b.bounce)); b.v.multiplyScalar(0.8); this.sound('thud', Math.min(1, -k / 12)); } b.g = 1; b.by = b.by || 0; } else b.p.addScaledVector(b.v, h);
        }
        const f = this.solids.ground(b.p.x, b.p.z) + b.r; if (b.p.y < f) { b.p.y = f; if (b.burst) { b.burst(b.p.clone()); continue; } if (b.v.y < -1.2) { b.v.y *= -b.bounce; this.sound('thud', Math.min(1, b.v.y / 5)); b.v.x *= 0.72; b.v.z *= 0.72; } else { b.v.y = 0; const q = Math.exp(-dt * 1.6); b.v.x *= q; b.v.z *= q; } if (b.g < 1) b.g = 1; if (b.v.lengthSq() < 0.05) { b.state = 'rest'; b.t = 0; this.onLand(b); } }
        b.o.rotation.x += b.v.z * h * 3; b.o.rotation.z -= b.v.x * h * 3;
      } b.o.position.copy(b.p);
    }
    for (const r of [...this.rings]) { r.t += dt; const k = r.t / 0.38; if (k >= 1) { this.root.remove(r.m); (r.m.material as THREE.Material).dispose(); this.rings.splice(this.rings.indexOf(r), 1); continue; } r.m.scale.setScalar(0.12 + 0.16 * (1 - (1 - k) ** 3)); (r.m.material as THREE.MeshBasicMaterial).opacity = 0.6 * (1 - k) ** 1.5; }
    this.aimed();
    // your arms: up towards what they hold, and out when they push
    this.push = Math.max(0, this.push - dt); for (const h of [0, 1] as const) { const b = this.held[h], out = this.push > 0 && this.pushHand === h, up = b || out || (this.open > 0 && h === 1) ? 1 : 0; this.lift[h] += (up - this.lift[h]) * Math.min(1, dt * (up ? 16 : 6)); const to = b && b.t < 0.5 ? b.p : out || !b ? c.clone().addScaledVector(F, 2).addScaledVector(R, h ? 0.4 : -0.4) : b.p; this.hero.reach(h, to, this.lift[h] * (b && b.t > 0.6 ? 0.72 : 1)); }
  }
}
