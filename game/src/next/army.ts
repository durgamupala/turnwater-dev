import * as THREE from 'three';
import type { Crowd, Dress } from './crowd';
import { Troop } from './troop';

// One-thumb army (from the Bannerfall test: 3 of 3 fresh judges read it in 5 s).
//   Drag that starts on or near your own army: the banner marches the way the thumb moves (a floating stick), and the men follow.
//   Let go: they halt and close into a spear square, which takes half damage.   Tap the banner: hold / march toggles.
//   The press is always passed on (input() returns false on pointerdown), so a tap on a bullet over our men still stops it; only the drag that follows,
//   and a tap on the banner, are ours. Anything else: input() returns false and the event goes on to whoever owns taps (Deadstill's stop and throw).
// The owner of the rules calls hit() for volleys and blasts, meet() for army against army, and reads targets() to aim.

export type Ground = (x: number, z: number) => number;
export interface ArmyOptions { x?: number; z?: number; yaw?: number; dress?: Dress[]; speed?: number; /** px around a soldier that starts a drag */ grab?: number }
type Mode = 'march' | 'square';

const V = new THREE.Vector3(), F = new THREE.Vector3(), R = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
const SPACING = 0.9, TAP_MS = 220, TAP_PX = 12, STICK_PX = 60;

export class Army {
  troop: Troop;
  /** banner (the leader's point) */ pos = new THREE.Vector3(); yaw = 0;
  mode: Mode = 'square'; /** a firing line: standing men all face the way the army faces, not outwards */ front = false; /** the thumb is down on us */ held = false;
  /** stick 0..1 on the ground plane */ dir = new THREE.Vector2(); push = 0;
  onClash?: (at: THREE.Vector3, lost: number, flank: boolean) => void;
  onSquare?: (formed: boolean) => void;
  private alive: boolean[]; private sx: Float32Array; private sz: Float32Array; private vx: Float32Array; private vz: Float32Array; private ct: Float32Array; private fy: Float32Array;
  private down = { id: -1, x: 0, y: 0, t: 0, moved: false, banner: false };
  private vel = new THREE.Vector2(); private speed: number; private grab: number; private clashCd = 0;

  constructor(private crowd: Crowd, private ground: Ground, n: number, o: ArmyOptions = {}) {
    this.troop = new Troop(crowd, 'soldier', n, o.dress ?? []);
    this.speed = o.speed ?? 3.2; this.grab = o.grab ?? 48; this.yaw = o.yaw ?? 0;
    this.pos.set(o.x ?? 0, 0, o.z ?? 0); this.pos.y = ground(this.pos.x, this.pos.z);
    const f = () => new Float32Array(n); this.sx = f(); this.sz = f(); this.vx = f(); this.vz = f(); this.ct = f(); this.fy = f(); this.alive = new Array(n).fill(true);
    this.slots(); for (let i = 0; i < n; i++) { this.sx[i] = this.tx[i]; this.sz[i] = this.tz[i]; this.ct[i] = Math.random() * 3; this.fy[i] = this.yaw; }
  }

  get n() { let k = 0; for (const a of this.alive) if (a) k++; return k; }

  /** pointer events, first in line. True = we used it. */
  input(e: PointerEvent, camera: THREE.Camera): boolean {
    const el = typeof Element !== 'undefined' && e.target instanceof Element ? e.target.getBoundingClientRect() : { left: 0, top: 0, width: innerWidth, height: innerHeight };
    const px = e.clientX - el.left, py = e.clientY - el.top;
    if (e.type === 'pointerdown') {
      if (this.down.id >= 0) return false;
      const near = this.near(px, py, camera, el.width, el.height); if (!near) return false;
      this.down = { id: e.pointerId, x: px, y: py, t: performance.now(), moved: false, banner: near === 'banner' }; this.held = true;
      // the press itself is never ours: a tap on a bullet passing over our men must still reach stop-and-throw. Only the drag that follows is.
      return false;
    }
    if (e.pointerId !== this.down.id) return false;
    const dx = px - this.down.x, dy = py - this.down.y, L = Math.hypot(dx, dy);
    if (e.type === 'pointermove') {
      if (L > TAP_PX) this.down.moved = true; if (!this.down.moved) return false;
      // screen drag -> ground direction, in the camera's own frame
      camera.getWorldDirection(F); F.y = 0; F.normalize(); R.crossVectors(F, UP).normalize();
      V.copy(R).multiplyScalar(dx).addScaledVector(F, -dy); this.dir.set(V.x, V.z).normalize(); this.push = Math.min(1, L / STICK_PX);
      if (this.mode !== 'march') { this.mode = 'march'; this.onSquare?.(false); } return true;
    }
    if (e.type === 'pointerup' || e.type === 'pointercancel') {
      const tap = !this.down.moved && performance.now() - this.down.t < TAP_MS; this.down.id = -1; this.held = false; this.push = 0;
      if (!this.down.moved && !this.down.banner) return false;   // a plain tap near our men: not ours
      if (tap && this.down.banner && this.mode === 'square') { this.mode = 'march'; this.onSquare?.(false); return true; }   // tap the banner: march on the way we face
      if (this.mode !== 'square') { this.mode = 'square'; this.onSquare?.(true); } return true;
    }
    return false;
  }

  update(dt: number) {
    // banner
    if (this.mode === 'march') {
      const want = this.held && this.push > 0 ? this.push : this.down.id < 0 ? 0.6 : 0; const ty = Math.atan2(this.dir.x, this.dir.y);
      if (this.held && this.push > 0) this.yaw += Math.atan2(Math.sin(ty - this.yaw), Math.cos(ty - this.yaw)) * Math.min(1, dt * 6);
      const s = this.speed * want; this.vel.set(Math.sin(this.yaw) * s, Math.cos(this.yaw) * s);
    } else this.vel.multiplyScalar(Math.max(0, 1 - dt * 6));
    this.pos.x += this.vel.x * dt; this.pos.z += this.vel.y * dt; this.pos.y = this.ground(this.pos.x, this.pos.z);
    this.slots(); this.clashCd -= dt;
    const n = this.troop.n, fast = this.vel.length() > this.speed * 0.8;
    for (let i = 0; i < n; i++) {
      if (!this.alive[i]) continue;
      const ex = this.tx[i] - this.sx[i], ez = this.tz[i] - this.sz[i], d = Math.hypot(ex, ez), k = Math.min(1, dt * 3);
      this.vx[i] += (ex * 2.2 - this.vx[i]) * k; this.vz[i] += (ez * 2.2 - this.vz[i]) * k;
      const v = Math.hypot(this.vx[i], this.vz[i]), cap = this.speed * 1.5; if (v > cap) { this.vx[i] *= cap / v; this.vz[i] *= cap / v; }
      this.sx[i] += this.vx[i] * dt; this.sz[i] += this.vz[i] * dt;
      const moving = v > 0.35 && d > 0.15, clip = !moving ? 'Ready' : fast || v > this.speed * 1.1 ? 'Charge' : 'March';
      if (moving) { const ty = Math.atan2(this.vx[i], this.vz[i]); this.fy[i] += Math.atan2(Math.sin(ty - this.fy[i]), Math.cos(ty - this.fy[i])) * Math.min(1, dt * 8); }
      else { const out = this.mode === 'square' && !this.front ? Math.atan2(this.sx[i] - this.pos.x, this.sz[i] - this.pos.z) : this.yaw; this.fy[i] += Math.atan2(Math.sin(out - this.fy[i]), Math.cos(out - this.fy[i])) * Math.min(1, dt * 4); }
      this.ct[i] += moving ? (v / (this.crowd.stride[clip] || 1.4)) * dt : dt;
      this.troop.set(i, this.sx[i], this.ground(this.sx[i], this.sz[i]), this.sz[i], this.fy[i], clip, this.ct[i]);
    }
    this.troop.update(dt);
  }

  /** a volley or blast at p: kills up to `dmg` men inside r (half in a square), the nearest first; the rest of r is thrown if power */
  hit(p: THREE.Vector3, r: number, dmg: number, power = 0): number {
    const list: [number, number][] = []; for (let i = 0; i < this.troop.n; i++) if (this.alive[i]) { const d = Math.hypot(this.sx[i] - p.x, this.sz[i] - p.z); if (d < r) list.push([d, i]); }
    list.sort((a, b) => a[0] - b[0]); const k = Math.min(list.length, Math.ceil(dmg * (this.mode === 'square' ? 0.5 : 1)));
    for (let j = 0; j < k; j++) this.kill(list[j][1], p, power || 4); return k;
  }

  /** army against army for this frame. Men at the contact cancel; the side hit on its flank or rear loses double. */
  meet(o: Army, dt: number, rate = 6) {
    const D = Math.hypot(o.pos.x - this.pos.x, o.pos.z - this.pos.z), reach = this.radius + o.radius + 0.6; if (D > reach) return;
    const at = V.set((this.pos.x * o.radius + o.pos.x * this.radius) / (this.radius + o.radius), 0, (this.pos.z * o.radius + o.pos.z * this.radius) / (this.radius + o.radius)); at.y = this.ground(at.x, at.z);
    const side = (a: Army, b: Army) => { const ax = b.pos.x - a.pos.x, az = b.pos.z - a.pos.z, L = Math.hypot(ax, az) || 1; return (Math.sin(a.yaw) * ax + Math.cos(a.yaw) * az) / L < 0 && a.mode === 'march'; };   // b came at a's back half
    const base = rate * dt, mine = base * (side(this, o) ? 2 : 1) * (this.mode === 'square' ? 0.5 : 1), theirs = base * (side(o, this) ? 2 : 1) * (o.mode === 'square' ? 0.5 : 1);
    const a = this.take(at, mine, 6), b = o.take(at, theirs, 6);
    if (this.clashCd <= 0 && a + b > 0) { this.clashCd = 0.35; this.onClash?.(at.clone(), a, side(this, o)); o.onClash?.(at.clone(), b, side(o, this)); }
  }

  /** where the living stand, for enemy aim (x, y, z each) */
  targets(out: number[] = []): number[] { out.length = 0; for (let i = 0; i < this.troop.n; i++) if (this.alive[i]) out.push(this.sx[i], this.troop.y(i), this.sz[i]); return out; }
  /** recruits join at p (they walk in from there) */
  join(k: number, p: THREE.Vector3) { let j = 0; for (let i = 0; i < this.troop.n && j < k; i++) if (!this.alive[i]) { this.troop.rise(i); this.alive[i] = true; this.sx[i] = p.x; this.sz[i] = p.z; j++; } return j; }

  /** a new battle: every man back on his feet, in ranks at x, z */
  reform(x: number, z: number, yaw = 0) {
    this.pos.set(x, this.ground(x, z), z); this.yaw = yaw; this.mode = 'square'; this.held = false; this.push = 0; this.down.id = -1; this.vel.set(0, 0); this.carry = 0;
    for (let i = 0; i < this.troop.n; i++) if (!this.alive[i]) { this.troop.rise(i); this.alive[i] = true; }
    this.slots(); for (let i = 0; i < this.troop.n; i++) { this.sx[i] = this.tx[i]; this.sz[i] = this.tz[i]; this.vx[i] = this.vz[i] = 0; this.fy[i] = yaw; }
  }

  get radius() { return Math.max(1.2, Math.sqrt(this.n) * SPACING * 0.62); }

  // --- inside ---
  private tx = new Float32Array(0); private tz = new Float32Array(0); private carry = 0;
  private slots() {
    const n = this.troop.n; if (this.tx.length !== n) { this.tx = new Float32Array(n); this.tz = new Float32Array(n); }
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw); let j = 0;
    if (this.mode === 'square') {   // a square ring in ranks round the banner, facing out
      const m = this.n, side = Math.max(2, Math.ceil(Math.sqrt(m))), h = (side - 1) / 2;
      for (let i = 0; i < n; i++) { if (!this.alive[i]) continue; const r = Math.floor(j / side), q = j % side; const lx = (q - h) * SPACING, lz = (r - h) * SPACING; this.tx[i] = this.pos.x + lx * c + lz * s; this.tz[i] = this.pos.z - lx * s + lz * c; j++; }
    } else {   // a loose column behind the banner, widening with numbers
      const w = Math.max(3, Math.round(Math.sqrt(this.n) * 0.8));
      for (let i = 0; i < n; i++) { if (!this.alive[i]) continue; const r = Math.floor(j / w) + 1, q = (j % w) - (w - 1) / 2, wob = Math.sin(i * 1.7) * 0.18; const lx = q * SPACING + wob, lz = -r * SPACING * 0.95; this.tx[i] = this.pos.x + lx * c + lz * s; this.tz[i] = this.pos.z - lx * s + lz * c; j++; }
    }
  }
  /** fractional losses carry over between frames */
  private take(at: THREE.Vector3, amount: number, power: number) { this.carry += amount; let k = 0; while (this.carry >= 1) { this.carry -= 1; let best = -1, bd = 1e9; for (let i = 0; i < this.troop.n; i++) if (this.alive[i]) { const d = Math.hypot(this.sx[i] - at.x, this.sz[i] - at.z); if (d < bd) { bd = d; best = i; } } if (best < 0) break; this.kill(best, at, power); k++; } return k; }
  private kill(i: number, from: THREE.Vector3, power: number) { this.alive[i] = false; this.troop.toss(i, from, power); }
  private near(px: number, py: number, cam: THREE.Camera, w: number, h: number): false | 'banner' | 'army' {
    const scr = (x: number, y: number, z: number) => { V.set(x, y, z).project(cam); return V.z < 1 ? [(V.x + 1) / 2 * w, (1 - V.y) / 2 * h] : [-1e9, -1e9]; };
    const b = scr(this.pos.x, this.pos.y + 2.6, this.pos.z); if (Math.hypot(b[0] - px, b[1] - py) < this.grab) return 'banner';
    const g2 = this.grab * this.grab, step = Math.max(1, Math.floor(this.troop.n / 160));
    for (let i = 0; i < this.troop.n; i += step) { if (!this.alive[i]) continue; const p = scr(this.sx[i], this.troop.y(i) + 0.9, this.sz[i]); const dx = p[0] - px, dy = p[1] - py; if (dx * dx + dy * dy < g2) return 'army'; }
    return false;
  }
}

/** build one army */
export function create(crowd: Crowd, ground: Ground, n: number, o: ArmyOptions = {}) { return new Army(crowd, ground, n, o); }
