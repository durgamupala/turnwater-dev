import * as THREE from 'three';
import type { HouseSound } from './housesound';

/* You: one pair of eyes that walks, sits, lies down or rides, a place in front of you where the thing you carry is held, and
   the clock every small action runs on. A tap says where to go; the way round the furniture is found here. */
type V3 = THREE.Vector3; const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const ease = (t: number) => t * t * (3 - 2 * t), wrap = (a: number) => { while (a > Math.PI) a -= Math.PI * 2; while (a < -Math.PI) a += Math.PI * 2; return a; };
interface Job { t: number; d: number; f: (k: number) => void; done: () => void }

/** where you can put your feet: a fine grid round the home; beyond it you walk straight and walls stop you */
export class Nav {
  s = 0.2; nx: number; nz: number; g: Uint8Array;
  constructor(public x0: number, public z0: number, x1: number, z1: number) { this.nx = Math.ceil((x1 - x0) / this.s); this.nz = Math.ceil((z1 - z0) / this.s); this.g = new Uint8Array(this.nx * this.nz); }
  inside(x: number, z: number) { return x > this.x0 + 0.4 && z > this.z0 + 0.4 && x < this.x0 + this.nx * this.s - 0.4 && z < this.z0 + this.nz * this.s - 0.4; }
  private i(x: number, z: number) { return Math.floor((z - this.z0) / this.s) * this.nx + Math.floor((x - this.x0) / this.s); }
  free(x: number, z: number) { return !this.inside(x, z) || !this.g[this.i(x, z)]; }
  /** a solid thing on the floor: centre, size, turn. `v` counts, so a thing that leaves (the horse) can be lifted off again */
  rect(cx: number, cz: number, w: number, d: number, r = 0, pad = 0.2, v = 1) { const c = Math.cos(r), n = Math.sin(r), R = Math.hypot(w, d) / 2 + pad; for (let z = cz - R; z <= cz + R; z += this.s) for (let x = cx - R; x <= cx + R; x += this.s) { if (!this.inside(x, z)) continue; const o = this.i(x, z), px = this.x0 + (o % this.nx + 0.5) * this.s - cx, pz = this.z0 + (Math.floor(o / this.nx) + 0.5) * this.s - cz, a = px * c - pz * n, b = px * n + pz * c; if (Math.abs(a) < w / 2 + pad && Math.abs(b) < d / 2 + pad) this.g[o] = Math.max(0, Math.min(200, v > 0 ? this.g[o] | v : this.g[o] & ~-v)); } }
  near(x: number, z: number): [number, number] { if (this.free(x, z)) return [x, z]; for (let r = 1; r < 24; r++) { let best: [number, number] | null = null, bd = 1e9; for (let k = 0; k < r * 8; k++) { const a = k / (r * 8) * Math.PI * 2, u = x + Math.cos(a) * r * this.s, v = z + Math.sin(a) * r * this.s; if (this.free(u, v)) { const d = Math.hypot(u - x, v - z); if (d < bd) { bd = d; best = [u, v]; } } } if (best) return best; } return [x, z]; }
  sees(a: [number, number], b: [number, number]) { const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(L / (this.s * 0.5)); for (let i = 0; i <= n; i++) if (!this.free(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) return false; return true; }
  path(a: [number, number], b: [number, number]): [number, number][] {
    b = this.near(...b); a = this.near(...a); if (this.sees(a, b)) return [b]; if (!this.inside(...a) || !this.inside(...b)) { const cl = (p: [number, number]): [number, number] => this.near(Math.min(this.x0 + this.nx * this.s - 0.6, Math.max(this.x0 + 0.6, p[0])), Math.min(this.z0 + this.nz * this.s - 0.6, Math.max(this.z0 + 0.6, p[1]))); const p = cl(a), q = cl(b), mid = this.path(p, q); return [...(this.inside(...a) ? [] : [p]), ...mid, ...(this.inside(...b) ? [] : [b])]; }
    const N = this.nx, S = this.i(...a), E = this.i(...b), G = new Float32Array(this.g.length).fill(1e9), from = new Int32Array(this.g.length).fill(-1), heap: [number, number][] = [], ex = E % N, ez = Math.floor(E / N);
    const push = (n: [number, number]) => { let i = heap.push(n) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } }, pop = () => { const r = heap[0], l = heap.pop()!; if (heap.length) { heap[0] = l; let i = 0; for (;;) { let m = i; const a = i * 2 + 1; if (a < heap.length && heap[a][0] < heap[m][0]) m = a; if (a + 1 < heap.length && heap[a + 1][0] < heap[m][0]) m = a + 1; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return r; };
    const h = (o: number) => Math.hypot(o % N - ex, Math.floor(o / N) - ez); G[S] = 0; push([h(S), S]); while (heap.length) { const [, o] = pop(); if (o === E) break; const x = o % N, z = Math.floor(o / N); for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) { if (!dx && !dz) continue; const q = o + dz * N + dx; if (x + dx < 0 || x + dx >= N || z + dz < 0 || z + dz >= this.nz || this.g[q] || (dx && dz && (this.g[o + dx] || this.g[o + dz * N]))) continue; const c = G[o] + (dx && dz ? 1.414 : 1); if (c < G[q] - 1e-4) { G[q] = c; from[q] = o; push([c + h(q), q]); } } }
    if (from[E] < 0) return []; const P: [number, number][] = [b]; for (let o = from[E]; o >= 0 && o !== S; o = from[o]) P.push([this.x0 + (o % N + 0.5) * this.s, this.z0 + (Math.floor(o / N) + 0.5) * this.s]); P.push(a); P.reverse(); const out: [number, number][] = []; let i = 0; while (i < P.length - 1) { let j = P.length - 1; while (j > i + 1 && !this.sees(P[i], P[j])) j--; out.push(P[j]); i = j; } return out;
  }
}

export class Body {
  feet = V(); yaw = 0; pitch = -0.05; roll = 0; eyeH = 1.6; mode: 'walk' | 'still' | 'ride' = 'walk'; /** where the eyes are when you do not stand */ eye = V(); hand = new THREE.Group(); busy = 0; bob = 0; speed = 0; free = true;
  private jobs: Job[] = []; private way: [number, number][] = []; private arrived: ((ok: boolean) => void) | null = null; private aim: V3 | null = null; private aimK = 0; private stride = 0; key = { x: 0, z: 0 }; floor: (x: number, z: number) => number = () => 0; indoors: (x: number, z: number) => boolean = () => false; blocked: (a: V3, dx: number, dz: number) => boolean = () => false; fov = 0;
  constructor(public cam: THREE.PerspectiveCamera, public nav: Nav, public snd: HouseSound) { cam.add(this.hand); }
  tw(d: number, f: (k: number) => void, e = ease) { return new Promise<void>((done) => this.jobs.push({ t: 0, d: Math.max(1e-3, d), f: (k) => f(e(k)), done })); }
  wait(d: number) { return this.tw(d, () => { /* time passes */ }); }
  dir(out = V()) { const c = Math.cos(this.pitch); return out.set(Math.sin(this.yaw) * c, Math.sin(this.pitch), Math.cos(this.yaw) * c); }
  /** turn the eyes to a point and hold them there while it moves; a drag takes them back */
  look(p: V3 | null) { this.aim = p; this.aimK = 0; }
  turn(dx: number, dy: number) { this.aim = null; this.yaw = wrap(this.yaw + dx); this.pitch = Math.max(-1.35, Math.min(1.2, this.pitch + dy)); }
  stop() { this.way = []; const a = this.arrived; this.arrived = null; a?.(false); }
  go(x: number, z: number) { this.stop(); if (this.mode !== 'walk') return Promise.resolve(false); if (Math.hypot(x - this.feet.x, z - this.feet.z) < 0.12) return Promise.resolve(true); this.way = this.nav.path([this.feet.x, this.feet.z], [x, z]); if (!this.way.length) return Promise.resolve(false); return new Promise<boolean>((r) => { this.arrived = r; }); }
  get walking() { return this.way.length > 0 || this.key.x !== 0 || this.key.z !== 0; }
  get dest() { return this.way.length ? this.way[this.way.length - 1] : null; }
  /** eyes move from here to a seat, a bed, a saddle */
  async to(eye: V3, d = 0.9, mode: Body['mode'] = 'still') { const a = this.cam.position.clone(); this.stop(); this.mode = 'still'; this.eye.copy(a); await this.tw(d, (k) => { this.eye.lerpVectors(a, eye, k); this.eye.y += Math.sin(k * Math.PI) * 0.06; }); this.eye.copy(eye); this.mode = mode; }
  async stand(x: number, z: number, d = 0.8) { const a = this.eye.clone(), [u, v] = this.nav.near(x, z), b = V(u, this.floor(u, v) + this.eyeH, v), r = this.roll; await this.tw(d, (k) => { this.eye.lerpVectors(a, b, k); this.roll = r * (1 - k); }); this.feet.set(u, b.y - this.eyeH, v); this.mode = 'walk'; }
  /** take a thing into your hand: it keeps its place in the world, then comes to you */
  take(o: THREE.Object3D, p: V3, r: THREE.Euler = new THREE.Euler(), d = 0.5) { this.hand.attach(o); return this.ease(o, p, r, d); }
  put(o: THREE.Object3D, to: THREE.Object3D, p: V3, r: THREE.Euler | THREE.Quaternion = new THREE.Euler(), d = 0.5) { to.attach(o); return this.ease(o, p, r, d); }
  ease(o: THREE.Object3D, p: V3, r: THREE.Euler | THREE.Quaternion, d = 0.5, arc = 0) { const a = o.position.clone(), qa = o.quaternion.clone(), qb = r instanceof THREE.Quaternion ? r.clone() : new THREE.Quaternion().setFromEuler(r); return this.tw(d, (k) => { o.position.lerpVectors(a, p, k); o.position.y += Math.sin(k * Math.PI) * arc; o.quaternion.slerpQuaternions(qa, qb, k); }); }
  update(dt: number) {
    for (const j of [...this.jobs]) { j.t += dt; const k = Math.min(1, j.t / j.d); j.f(k); if (k >= 1) { this.jobs.splice(this.jobs.indexOf(j), 1); j.done(); } }
    const f = this.feet; let want = 0;
    if (this.mode === 'walk') {
      let dx = 0, dz = 0; const run = this.indoors(f.x, f.z) ? 1.75 : 3.2;
      if (this.key.x || this.key.z) { if (this.way.length) this.stop(); const s = Math.sin(this.yaw), c = Math.cos(this.yaw); dx = s * this.key.z - c * this.key.x; dz = c * this.key.z + s * this.key.x; const L = Math.hypot(dx, dz) || 1; dx /= L; dz /= L; want = run; }
      else if (this.way.length) { const [x, z] = this.way[0]; dx = x - f.x; dz = z - f.z; const L = Math.hypot(dx, dz), last = this.way.length === 1; if (L < (last ? 0.05 : 0.14)) { this.way.shift(); if (last) { const a = this.arrived; this.arrived = null; a?.(true); } } if (L > 1e-4) { dx /= L; dz /= L; } want = last ? Math.min(run, 0.35 + L * 3.4) : run; if (!this.aim && L > 0.3) { const w = wrap(Math.atan2(dx, dz) - this.yaw); this.yaw = wrap(this.yaw + w * Math.min(1, dt * 2.6)); this.pitch += (-0.08 - this.pitch) * Math.min(1, dt * 1.2); } }
      this.speed += (want - this.speed) * Math.min(1, dt * (want > this.speed ? 7 : 14)); const m = this.speed * dt;
      if (want > 0 && m > 0) { const ok = (x: number, z: number) => this.nav.free(x, z) && !this.blocked(f, x - f.x, z - f.z); const nx = f.x + dx * m, nz = f.z + dz * m; if (this.way.length || ok(nx, nz)) { if (this.way.length && this.blocked(f, nx - f.x, nz - f.z)) this.stop(); else { f.x = nx; f.z = nz; } } else if (ok(nx, f.z)) f.x = nx; else if (ok(f.x, nz)) f.z = nz; else this.speed = 0; }
      const y = this.floor(f.x, f.z); f.y += (y - f.y) * Math.min(1, dt * 12); const L = this.indoors(f.x, f.z) ? 0.68 : 0.95, was = Math.floor(this.stride / L); this.stride += want ? this.speed * dt : 0; if (Math.floor(this.stride / L) !== was) this.snd.play(this.indoors(f.x, f.z) ? 'step' : 'stepOut', 0.6 + this.speed * 0.15);
      const a = Math.min(1, this.speed / 2); this.bob = Math.sin(this.stride / L * Math.PI * 2) * 0.014 * a; this.eye.set(f.x, f.y + this.eyeH + this.bob, f.z);
    }
    if (this.aim) { const d = this.aim.clone().sub(this.eye), y = Math.atan2(d.x, d.z), p = Math.atan2(d.y, Math.hypot(d.x, d.z)); this.aimK = Math.min(1, this.aimK + dt * 1.6); const k = 1 - Math.exp(-dt * (2 + 6 * this.aimK)); this.yaw = wrap(this.yaw + wrap(y - this.yaw) * k); this.pitch += (p - this.pitch) * k; }
    const c = this.cam; c.position.copy(this.eye); c.up.set(0, 1, 0); c.lookAt(this.eye.clone().add(this.dir())); if (this.roll) c.rotateZ(this.roll); this.hand.position.set(0, -this.bob * 0.6 - Math.min(0.02, this.speed * 0.006), 0); c.updateMatrixWorld();
  }
}
