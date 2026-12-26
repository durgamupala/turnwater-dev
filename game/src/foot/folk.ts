import { Crowd, NEIGHBOURS, type Clip } from '../next/crowd';
import type * as THREE from 'three';
import { seeded } from '../next/cine';
import { HALF, LANES, LEN, PLACE, wx, wz } from './town';
import type { Solids, P3 } from './solids';

/* The people of the street on their own errands: each has a round of places, walks it, stands a while, and looks up when you pass. */
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a)), P = HALF - 0.75, B = (LANES.back[0] + LANES.back[1]) / 2, [A0, A1] = LANES.cut[0], [C0, C1] = LANES.cut[1], a = (A0 + A1) / 2, c = (C0 + C1) / 2;
/** places (s, w, seconds to stand there) in the order they are visited, then back again or round */
type Stop = [number, number, number?];
const ROUNDS: { way: Stop[]; loop?: boolean; v: number; dress: { coat: number; gear: number; kin?: number; scale?: number } }[] = [
  { way: [[24, P, 5], [44, P], [58, P, 7]], v: 1.15, dress: { coat: 0x7a5a48, gear: 0x9a8a6c, kin: 0 } },
  { way: [[3, -P, 4], [26, -P], [49, -P, 6], [70, -P, 3]], v: 1.3, dress: { coat: 0x4a5560, gear: 0x6a6f5c, kin: 2 } },
  { way: [[a, P], [a, B], [c, B], [c, 0], [a, 0]], loop: true, v: 1.2, dress: { coat: 0x8a6a4a, gear: 0x8b7355, kin: 1 } },
  { way: [[PLACE.plot[0] - 6, B, 8], [PLACE.plot[1] + 14, B, 5]], v: 1.0, dress: { coat: 0x5b4a5a, gear: 0xa39478, kin: 2, scale: 0.7 } },
  { way: [[66, 1.5, 9], [52, -2.5, 5], [38, 2.5, 6]], v: 1.1, dress: { coat: 0x6b5a48, gear: 0x5a5146, kin: 2 } },
  { way: [[LEN - 6, -1, 6], [40, -3.2], [8, -2.6, 8]], v: 1.35, dress: { coat: 0x3f4a5c, gear: 0x9a8a6c } },
  { way: [[20.5, P, 60], [18.5, P, 30]], v: 0.8, dress: { coat: 0x77604a, gear: 0x8b7355 } },
];
interface One { id: number; r: (typeof ROUNDS)[number]; i: number; d: 1 | -1; x: number; z: number; yaw: number; v: number; wait: number; t: number; hail: number; /** seconds left of keeping well away from you */ fear: number; seen: number; body: { x: number; z: number; r: number } }
export class Folk {
  crowd!: Crowd; /** nobody is about */ empty = false; all: One[] = [];
  /** `few`: the short story shows none of them */ constructor(private few = false) { }
  async load(solids: Solids) {
    const c = this.crowd = await Crowd.load('next/army.bin', { folk: this.few ? [] : NEIGHBOURS, max: 48, shadowFar: 40, budget: 7e4 }), R = seeded(9); c.close = 7;
    for (const r of this.few ? [] : ROUNDS) { const id = c.add('civilian', r.dress), i = Math.floor(R() * r.way.length), [s, w] = r.way[i], body = { x: wx(s), z: wz(w), r: 0.26 }; solids.bodies.push(body); this.all.push({ id, r, i, d: 1, x: wx(s), z: wz(w), yaw: R() * 6, v: 0, wait: R() * 4, t: R() * 5, hail: 0, fear: 0, seen: 0, body }); }
  }
  update(dt: number, cam: THREE.PerspectiveCamera, h: number, you: P3, solids: Solids) {
    for (const o of this.all) {
      const near = Math.hypot(you.x - o.x, you.z - o.z), way = o.r.way, [s, w, stay] = way[o.i], tx = wx(s) - o.x, tz = wz(w) - o.z, L = Math.hypot(tx, tz); let face = Math.atan2(tx, tz), want = 0; o.wait -= dt; o.seen -= dt;
      if (near < 2.4 && o.seen <= 0) { o.hail = 2.4; o.seen = 25; o.t = 0; }
      if (o.fear > 0) { /* back to the wall, eyes on what you carry */ o.fear -= dt; const w0 = wz(0) - o.z, wall = Math.abs(w0) < HALF + 1 ? Math.sign(w0 || 1) * (HALF - 0.62) - w0 : 0; if (Math.abs(wall) > 0.15) { face = wall > 0 ? Math.PI : 0; want = 1.7; } else face = Math.atan2(you.x - o.x, you.z - o.z); }
      else if (o.hail > 0) { o.hail -= dt; face = Math.atan2(you.x - o.x, you.z - o.z); }
      else if (L < 0.35) { if (stay && o.wait < -1e3) o.wait = stay; if (o.wait <= 0) { o.wait = -1e4; if (o.r.loop) o.i = (o.i + 1) % way.length; else { if (o.i + o.d < 0 || o.i + o.d >= way.length) o.d = -o.d as 1; o.i += o.d; } } face = o.yaw; }
      else if (near < 0.95 && Math.abs(wrap(Math.atan2(you.x - o.x, you.z - o.z) - face)) < 1) /* you are in the way */ want = 0; else { want = o.r.v; o.wait = Math.max(-1e4, o.wait - 1e4); }
      const e = wrap(face - o.yaw); o.yaw = wrap(o.yaw + Math.sign(e) * Math.min(Math.abs(e), dt * 3.4)); o.v += (want * (Math.abs(e) > 1 ? 0.2 : 1) - o.v) * Math.min(1, dt * 5); o.x += Math.sin(o.yaw) * o.v * dt; o.z += Math.cos(o.yaw) * o.v * dt; if (near < 0.85 && near > 1e-3) { /* a step aside for you */ const k = (0.85 - near) * 3 * dt, u = (o.x - you.x) / near, m = (o.z - you.z) / near; o.x += (u * 0.7 + m * 0.7) * k; o.z += (m * 0.7 - u * 0.7) * k; } o.body.x = o.x; o.body.z = o.z; if (this.empty) o.body.r = -9;
      const clip: Clip = o.v > 0.18 ? 'Walk' : 'Stand'; o.t += clip === 'Walk' ? dt * o.v / 1.16 : dt; this.crowd.set(o.id, o.x, /* nobody's back fills the picture */ Math.hypot(cam.position.x - o.x, cam.position.z - o.z) < 1.6 || this.empty ? -60 : solids.floor(o.x, o.z, solids.ground(o.x, o.z)), o.z, o.yaw, clip, o.t);
    } this.crowd.update(cam, dt, h);
  }
}
