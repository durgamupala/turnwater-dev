import * as THREE from 'three';
import { rnd } from './cine';
import { groundY, L_BR, railX } from './stage';
import type { Mover, View } from './view';

// A stand-in for the rules: plays the hero moment on a loop so the look can be judged before the real sim is connected.
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const TOUCH = 3.05, DRAG = 1.25, FIRE = TOUCH + DRAG + 0.08;
export class Demo {
  t = 0; get real() { return this.t; } slow = 1; m: Mover[] = []; private id = 1; private done = new Set<string>(); private volley: Mover[] = []; stroke = 0;
  train: Mover; car: Mover; ship: Mover; wag: Mover[] = [];
  constructor(private v: View) {
    const add = (kind: Mover['kind'], p: THREE.Vector3, yaw = 0): Mover => { const m = { id: this.id++, kind, p, v: V(), yaw, pitch: 0, roll: 0, heat: 0, dead: 0 }; this.m.push(m); return m; };
    this.train = add('train', V(0, 0.55, -99)); for (let i = 0; i < 4; i++) this.wag.push(add(i === 1 ? 'gunwagon' : 'wagon', V())); this.car = add('car', V(-8.5, groundY(-8.5, -15) + 0.05, -15), 0.75); add('crates', V(8.5, groundY(8.5, -14), -14), 0.4); add('boulder', V(14, groundY(14, -17) + 0.9, -17)); add('gun', V(-13, groundY(-13, -33), -33), Math.PI + 0.3); this.ship = add('airship', V(-14, 58, -176), -0.42);
    for (let i = 0; i < 12; i++) { const x = -44 + i * 8 + (i > 5 ? 6 : 0); add('gun', V(x, groundY(x, -190), -190 - Math.abs(i - 6)), rnd(-0.08, 0.08)); }
  }
  private once(k: string, t: number, f: () => void) { if (this.t >= t && !this.done.has(k)) { this.done.add(k); f(); } }
  step(dtReal: number) {
    this.stroke = this.t >= TOUCH && this.t < FIRE ? (this.t - TOUCH) / DRAG : this.t >= FIRE ? 2 : 0;
    this.slow = this.t >= TOUCH && this.t < FIRE ? 0.15 : this.v.riding ? 0.62 : 1; const dt = dtReal * this.slow; this.t += dtReal; const T = this.train, t = this.t;
    if (t < TOUCH) { T.v.set(0, 0, 28); T.p.z += 28 * dt; T.heat = 0.9; } this.once('stop', TOUCH, () => { this.v.stopped(T, T.v.clone()); T.v.set(0, 0, 0); T.heat = 0; T.dead = 1; });
    const place = (m: Mover, z: number) => { m.p.set(railX(z), 0.55, z); m.yaw = Math.atan2(railX(z + 1) - railX(z - 1), 2); }; place(T, T.p.z); this.wag.forEach((w, i) => { place(w, T.p.z - 11.4 - i * 9.5); w.p.y = 0.62; w.heat = T.heat * 0.45; w.dead = T.dead; w.v.copy(T.v); });
    const c = this.car; c.mark = this.stroke > 0.25 && this.stroke < 2 ? 1 : 0; if (this.stroke > 0.3 && this.stroke < 2) { const u = Math.min(1, (this.stroke - 0.3) * 2.2); c.p.y = groundY(-8.5, -15) + 0.05 + 2.2 * u * (2 - u); c.roll = Math.sin(t * 31) * 0.03 * u; c.pitch = -0.22 * u; c.yaw = 0.75 + (Math.PI - 0.25 - 0.75) * u; } if (this.stroke > 0.3 && this.stroke < 2) c.heat = Math.min(0.45, (this.stroke - 0.3) * 0.8);
    this.once('fire', FIRE, () => { const d = this.ship.p.clone().add(V(2, -1, 0)).sub(c.p); c.v.copy(d.normalize().multiplyScalar(180)); c.heat = 1.5; this.v.launched(c); this.v.follow(c.p, c.v, 0.95, 2.4); }); if (t > FIRE && t < FIRE + 1.3) { c.p.addScaledVector(c.v, dt); c.pitch = -Math.asin(c.v.y / 180); c.yaw = Math.atan2(c.v.x, c.v.z); c.roll = Math.sin((t - FIRE) * 4) * 0.7; }
    this.once('hit', FIRE + 1.3, () => { this.v.opened(this.ship, 3); const p = this.ship.p.clone(); this.v.blast(p.clone().add(V(4, -2, 15)), 5, V(0.1, 0.1, 1)); this.v.blast(p.clone().add(V(0, 5, 14)), 4.4, c.v.clone().normalize()); }); this.once('hit2', FIRE + 1.55, () => this.v.blast(this.ship.p.clone().add(V(-13, 2, 16)), 3.4)); this.once('hit3', FIRE + 1.9, () => this.v.blast(this.ship.p.clone().add(V(17, -4, 16)), 3.8)); if (t > FIRE + 1.3) this.m = this.m.filter((x) => x !== c);
    if (t > FIRE + 1.3) { const S = this.ship, k = t - FIRE - 1.3; S.v.set(4, -k * 7, 10); S.p.addScaledVector(S.v, dt); }
    // the battery behind keeps firing
    this.once('volley', 1.5, () => { for (let i = 0; i < 12; i++) { const x = -44 + i * 8 + (i > 5 ? 6 : 0), a = V(x, 3, -186), b = V(x * 0.3 + rnd(-4, 4), 1, -24 - rnd(0, 22)), T0 = 3.6; const vv = b.clone().sub(a).divideScalar(T0); vv.y += 4.9 * T0 * 0.5; const m: Mover = { id: this.id++, kind: 'ball', p: a.clone(), v: vv, yaw: 0, pitch: 0, roll: 0, heat: 1, dead: 0 }; this.m.push(m); this.volley.push(m); this.v.blast(a, 0.8, V(0, 0.2, 1)); } });
    this.volley = this.volley.filter((b) => { b.v.y -= 4.9 * dt; b.p.addScaledVector(b.v, dt); if (b.p.y > groundY(b.p.x, b.p.z)) return true; this.v.blast(b.p, 0.8); this.m = this.m.filter((x) => x !== b); return false; });
    this.armies(dt); for (const p of this.v.st.panes.keys()) if (p === 6 && t > TOUCH + 0.02) this.v.pane(6, 0.28);
  }
  private at = 0;
  armies(dt: number) {
    this.at += dt; const T = this.at, A = this.v, S = A.crowd.stride;
    for (let i = 0; i < 150; i++) { const row = i % 3, x = -21 + (i / 150) * 42 + Math.sin(i * 7.7) * 0.4, xx = Math.abs(x - railX(-28)) < 3.6 ? x + Math.sign(x || 1) * 3.6 : x, z = -23.6 + row * 1.5 + Math.sin(i * 3.1) * 0.6, busy = Math.sin(i * 12.9 + Math.floor(T * 0.7 + i * 0.37)) > 0.1; A.ours.set(i, xx, groundY(xx, z), z, Math.PI + Math.sin(i) * 0.14, busy ? 'Fire' : 'Aim', T + i * 0.77);
      if (Math.random() < dt * 0.55) A.tracer(V(xx, groundY(xx, z) + 1.4, z - 0.8), V(xx * 1.4 + rnd(-9, 9), rnd(0.5, 4), -130 + rnd(-30, 20))); }
    for (let i = 0; i < 600; i++) { const f = Math.floor(i / 100), c = i % 100, col = c % 20, row = Math.floor(c / 20), v = 2.2 + Math.sin(i * 4.1) * 0.1, z = -112 - Math.floor(f / 3) * 34 - row * 2.1 + T * v + Math.sin(i * 1.7) * 0.8 + Math.sin(col * 0.5 + f) * 1.6, x = (f % 3 - 1) * 27 + (col - 9.5) * 1.2 + Math.sin(i * 5.3) * 0.55 + (f % 3 === 1 ? (col < 10 ? -3.4 : 3.4) + railX(z) : 0); A.foes.set(i, x, groundY(x, z), z, Math.sin(i * 2.1) * 0.12, f < 3 ? 'Charge' : 'March', T * (v / (S[f < 3 ? 'Charge' : 'March'] || 1.4)) + i * 0.61); }
    for (let i = 0; i < 230; i++) { const run = i % 5 !== 0, s = run ? 2.6 + (i * 0.37) % 1.1 : 1.5, x = ((i / 230 * L_BR + T * s) % L_BR) - L_BR / 2, z = -3.4 + ((i * 2.618) % 1) * 6.8, near = Math.abs(x - this.train.p.x) < 9 && this.t > TOUCH - 1.6 && this.t < FIRE + 0.8 && i % 3 === 0; A.folk.set(i, x, 0.02, z, near ? Math.PI : Math.PI / 2 + Math.sin(i * 1.3 + T) * 0.16, near ? 'Cower' : run ? 'Run' : 'Walk', near ? T + i : T * (s / (S[run ? 'Run' : 'Walk'] || 1.4)) + i * 0.7); }
  }
}
