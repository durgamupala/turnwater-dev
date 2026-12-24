import * as THREE from 'three';
import type { Solids } from './solids';
/* The camera behind your shoulder. It gives way to walls at once and comes back slowly, drifts round behind you when you leave it
   alone, and takes wishes from others (a fight, a doorway) through addYaw, addPitch, wantDist and wantFov, set afresh each frame. */
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a)), go = (a: number, b: number, r: number, dt: number) => a + (b - a) * (1 - Math.exp(-r * dt));
export class Eye {
  yaw = 0; pitch = -0.06; addYaw = 0; addPitch = 0; wantDist: number | null = null; wantFov: number | null = null; wantSide: number | null = null;
  dist = 2.85; side = 0.66; up = 1.6; fov = 60; /** how far the camera really is, after walls */ far = 2.6; private pivot = new THREE.Vector3(); private set = false; private shake = 0; private t = 0; private fovNow = 60; private s = 0.5; private shoulder = 1; private pick = 0;
  constructor(public cam: THREE.PerspectiveCamera, public solids: Solids) { }
  /** straight there, no travel */ snap() { this.set = false; }
  jolt(k: number) { this.shake = Math.max(this.shake, k); }
  look(lx: number, ly: number) { const k = 2.7 / Math.min(innerWidth, 620); this.yaw = wrap(this.yaw - lx * k); this.pitch = Math.max(-0.85, Math.min(0.62, this.pitch - ly * k * 0.8)); }
  /** `idle`: seconds since the player turned the view. `head`: the way you walk; `pace` in m/s */
  update(dt: number, feet: THREE.Vector3, idle: number, head: number, pace: number, room: boolean) {
    this.t += dt; const d = wrap(head - this.yaw);
    if (pace > 0.4 && idle > 0.9) { const k = Math.min(1, (idle - 0.9) / 1.2) * Math.min(1, pace / 3); this.yaw = wrap(this.yaw + Math.sin(d) * (Math.abs(d) > 2.6 ? 0.2 : 1) * 1.35 * k * dt); this.pitch = go(this.pitch, room ? -0.2 : -0.07, 0.8 * k, dt); }
    const P = this.pivot, up = room ? 1.56 : this.up; if (!this.set) { P.set(feet.x, feet.y + up, feet.z); this.far = this.wantDist ?? (room ? 1.75 : this.dist); this.set = true; } P.x = go(P.x, feet.x, 16, dt); P.z = go(P.z, feet.z, 16, dt); P.y = go(P.y, feet.y + up, 7, dt);
    const yaw = this.yaw + this.addYaw, pit = this.pitch + this.addPitch, c = Math.cos(pit), f = new THREE.Vector3(Math.sin(yaw) * c, Math.sin(pit), Math.cos(yaw) * c), r = new THREE.Vector3(-Math.cos(yaw), 0, Math.sin(yaw));
    // first out to the shoulder, then back from it: neither may pass through a wall
    const wish = this.wantSide ?? (room ? (this.cam.aspect < 0.8 ? 0.52 : 0.55) : this.cam.aspect < 0.8 ? this.side : 0.8); { /* in a narrow place look from whichever shoulder has room */ const see = (q: number) => { const o = P.clone().addScaledVector(r, Math.sign(q) * this.solids.ray(P, r.clone().multiplyScalar(Math.sign(q) || 1), Math.abs(q), 0.16).t); return this.solids.ray(o, f.clone().negate(), 2.2, 0.17).t; }; this.pick -= dt; if (this.pick <= 0) { this.pick = 0.12; let b = see(wish), k = 1; if (b < 1.5) for (const q of [0.1, -1]) { const t = see(wish * q); if (t > b + 0.35) { b = t; k = q; } } this.shoulder = k; } } { /* close behind you, a wide step aside would push you out of the picture */ const most = Math.max(0.12, this.far * (this.cam.aspect < 0.8 ? 0.2 : 0.42)); this.s = go(this.s, Math.max(-most, Math.min(most, wish * this.shoulder)), 5, dt); } const sg = Math.sign(this.s) || 1, so = this.solids.ray(P, r.clone().multiplyScalar(sg), Math.abs(this.s), 0.16).t, sh = P.clone().addScaledVector(r, sg * Math.max(0, so)); const tall = this.cam.aspect < 0.8; /* a tall screen is narrow: stand further back, or you hide the street */ const want = this.wantDist ?? (room ? (tall ? 2.6 : 2.05) : this.dist * (tall ? 1.6 : 1.2) + Math.min(0.7, Math.max(0, pace - 3.2) * 0.3)), back = f.clone().negate(); let t = this.solids.ray(sh, back, want, 0.17).t; const g = this.solids.ground(sh.x + back.x * t, sh.z + back.z * t) + 0.22; if (sh.y + back.y * t < g && back.y < 0) t = Math.min(t, Math.max(0.1, (g - sh.y) / back.y)); this.far = t < this.far ? go(this.far, t, 30, dt) : go(this.far, t, 3.2, dt); if (this.far > t + 0.12) this.far = t + 0.12;
    const C = this.cam; C.position.copy(sh).addScaledVector(back, this.far); this.shake *= Math.exp(-dt * 5); if (this.shake > 0.002) { C.position.x += Math.sin(this.t * 61) * this.shake * 0.05; C.position.y += Math.sin(this.t * 73 + 1) * this.shake * 0.05; } C.up.set(0, 1, 0); C.lookAt(sh.addScaledVector(f, 20));
    const fw = this.wantFov ?? ((tall ? this.fov + 6 : this.fov - 10) + (room ? 8 : 0) + Math.min(5, Math.max(0, pace - 3.6) * 2.4)); this.fovNow = go(this.fovNow, fw, 6, dt); if (Math.abs(C.fov - this.fovNow) > 0.01) { C.fov = this.fovNow; C.updateProjectionMatrix(); } C.updateMatrixWorld(); this.addYaw = this.addPitch = 0; this.wantDist = this.wantFov = this.wantSide = null;
  }
}
