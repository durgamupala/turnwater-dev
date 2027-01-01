import * as THREE from 'three';
import type { Clip, Crowd } from '../next/crowd';
import { look, wrap, type Foe, type P3, type Sim } from './sim';
/* THE CAMERA'S PLACE, for every mission: 0 = through his eyes, 1 = over the right shoulder, 2 = further back and a little higher. And he himself as others see him, drawn by the same crowd as everybody else.
   The rules never know: he still aims and shoots from his eye. So the cross on the screen is put where that line really ends, which from behind isn't quite the middle.
   The camera stops at everything solid (S.solids) and comes back in front of it; if there's no room at all it goes into his eyes. */
export type Place = 0 | 1 | 2; const WHERE: Record<1 | 2, { side: number; up: number; back: number }> = { 1: { side: 0.56, up: 0.14, back: 1.95 }, 2: { side: 0.42, up: 0.52, back: 3.5 } };
const hyp = Math.hypot, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export class Me {
  place: Place = (() => { try { return (Number(localStorage.getItem('inch.cam')) || 0) as Place; } catch { return 0; } })(); /** 0 = in his eyes, 1 = all the way out */ out = 0; private far = 0; /** he's seen: the hands before the camera are not */ on = false; /** where his line of fire ends */ at = V(); private w = { side: 0.5, up: 0.1, back: 1.55 };
  foe: Foe | null = null; private was = { x: 0, z: 0, yaw: 0 }; private step = 0; private vx = 0; private vz = 0; private shotT = 9; private body = 0; private deadT = 0; private side = 1; private hug = 0;
  constructor(private S: Sim) {}
  next(): string { this.place = ((this.place + 1) % 3) as Place; try { localStorage.setItem('inch.cam', String(this.place)); } catch { /* then only for now */ } return ['Through your eyes', 'Over the shoulder', 'From behind'][this.place]; }
  shot() { this.shotT = 0; }
  /** parts that are played with the eyes only */ private may() { const S = this.S, y = S.you, p = S.phase, q = S.part as { still?: boolean; eyes?: boolean } | null; return this.place > 0 && !S.lead && y.gun !== 'mg' && y.glass < 0.1 && !q?.still && !q?.eyes && p !== 'first' && p !== 'build' && p !== 'won' && p !== 'carry' && p !== 'gun' && y.lean < 0.3; }
  /** after the camera has been put into his eye and turned: back and aside from there */
  camera(cam: THREE.PerspectiveCamera, dt: number) {
    const S = this.S, y = S.you, go = this.may(); this.out += ((go ? 1 : 0) - this.out) * (1 - Math.exp(-dt * 9)); if (!go && this.out < 0.03) { this.out = 0; this.on = false; this.far = 0; return; }
    const t = WHERE[(this.place || 1) as 1 | 2], k = 1 - Math.exp(-dt * 7), w = this.w, a = y.aim; w.side += (t.side - w.side) * k; w.up += (t.up * (1 - 0.6 * a) - w.up) * k; w.back += (t.back * (1 - 0.45 * a) - w.back) * k;
    const e = cam.position.clone(), R = V(1, 0, 0).applyQuaternion(cam.quaternion), B = V(Math.sin(y.yaw) * -Math.cos(y.pitch * 0.85), -Math.sin(y.pitch * 0.85), Math.cos(y.yaw) * -Math.cos(y.pitch * 0.85));
    /* first beside his head, then back: each time as far as there's room for the camera itself (a ball of 14 cm) */ const room = (o: THREE.Vector3, d: THREE.Vector3, L: number) => { let m = L; const s = V(d.z, 0, -d.x).normalize(), u = d.clone().cross(s); for (const [i, j] of [[0, 0], [0.13, 0], [-0.13, 0], [0, 0.12], [0, -0.12]]) { const p = o.clone().addScaledVector(s, i).addScaledVector(u, j); m = Math.min(m, S.solids.ray(p, d, L + 0.16, 0, 'eye').t - 0.16); } return Math.max(0, m); };
    const sd = w.side * this.out, side = room(e, R, sd), o = e.clone().addScaledVector(R, side), up = w.up * this.out; if (up > 0.01) o.y += room(o, V(0, 1, 0), up); const want = room(o, B, w.back * this.out); this.far = want < this.far ? want : this.far + (want - this.far) * (1 - Math.exp(-dt * 5)); cam.position.copy(o.addScaledVector(B, this.far));
    this.on = cam.position.distanceTo(e) > 1.0; if (!this.on) cam.position.copy(e);
    /* never inside somebody either */ if (this.on) for (const f of [...S.foes, ...S.pals]) { if (f.st === 'dead' || Math.abs(f.y + 1 - cam.position.y) > 1.1) continue; const x = cam.position.x - f.x, z = cam.position.z - f.z, d = hyp(x, z); if (d < 0.45 && d > 0.001) { cam.position.x += x / d * (0.45 - d); cam.position.z += z / d * (0.45 - d); } }
  }
  /** where the cross belongs in the picture, from -1 to 1; null = the middle */
  cross(cam: THREE.PerspectiveCamera, L: number | null): { x: number; y: number } | null { if (!this.on) return null; const S = this.S, y = S.you, e = S.eye(), d = look(y.yaw, y.pitch), t = Math.min(60, L ?? S.solids.ray(e, d, 60).t); this.at.set(e.x + d.x * t, e.y + d.y * t, e.z + d.z * t); cam.updateMatrixWorld(); const v = this.at.clone().project(cam); return v.z < 1 ? { x: v.x, y: v.y } : null; }
  /** the man himself: where he stands and what he does, told from the rules */
  man(dt: number): Foe | null {
    const S = this.S, y = S.you; this.shotT += dt; const mx = (y.x - this.was.x) / Math.max(dt, 1e-3), mz = (y.z - this.was.z) / Math.max(dt, 1e-3), k = 1 - Math.exp(-dt * 12), jump = hyp(mx, mz) > 14; this.was.x = y.x; this.was.z = y.z; if (!jump) { this.vx += (mx - this.vx) * k; this.vz += (mz - this.vz) * k; } if (!this.on) { this.body = y.yaw; return null; }
    const f = this.foe ??= { id: 900001, side: 0, st: 'yield', own: 'me', seed: 0.1, hp: 100, tx: 0, tz: 0, s: 3, zone: 'part', ladder: -1, reload: 0, vx: 0, vy: 0, vz: 0, t: 0, path: [], dress: { coat: 0x9d907a, gear: 0x5b4632, man: 1, tone: 1, hat: 'slouch', beard: 0, scale: 1, mine: true } } as unknown as Foe;
    const v = hyp(this.vx, this.vz), fw = this.vx * Math.sin(y.yaw) + this.vz * Math.cos(y.yaw), moving = v > 0.35, bare = !!S.part?.bare || y.gun !== 'rifle' || S.calm > 0; f.bare = bare; let clip: Clip, t = S.t, yaw = y.yaw; const fired = this.shotT < 0.45 || y.aim > 0.3, hard = S.phase;
    void hard; if (moving) { let a = wrap(Math.atan2(this.vx, this.vz) - y.yaw); const back = Math.abs(a) > 1.9; if (back) a = wrap(a + Math.PI); yaw = y.yaw + Math.max(-1.1, Math.min(1.1, a)) * (fired ? 0.45 : 0.9); this.step += dt * (back || fw < -0.5 ? -1 : 1) * v; }
    if (S.dead) { this.deadT += dt; clip = 'DownBack'; t = this.deadT; } else { this.deadT = 0;
      if (y.climb) { clip = y.climb.k === 'ladder' ? 'Ladder' : 'Over'; t = y.climb.k === 'ladder' ? y.y / 0.64 : 0.7 + 0.9 * Math.min(1, y.climb.t / y.climb.T); }
      else if (y.stun > 0) { clip = 'Cower'; } else if (y.swing < 0.42) { clip = bare ? 'Shoved' : (['Butt', 'Stab', 'Butt', 'Aside'] as Clip[])[y.blow]; t = y.swing * 1.9; }
      else if (y.full) { clip = moving ? 'Push' : 'IdleB'; t = moving ? Math.abs(this.step) / 1.6 : S.t; if (moving) f.bare = true; } else if (y.holding) { clip = 'Wave'; t = 0.35; }
      else if (y.y > S.solids.floor(y.x, y.z, y.y) + 0.35) { clip = 'RunA'; t = 0.25; } else if (y.load > 0 && !moving) { clip = y.duck > 0.5 ? 'LowLoad' : 'StandLoad'; t = 1.5 - y.load; }
      else if (moving) { if (v < 2.1 || fired && !bare) { clip = bare ? 'Walk' : 'Advance'; t = this.step / (bare ? 1.35 : 1.7); } else { clip = bare ? 'Jog' : 'RunA'; t = this.step / 4.1; } }
      else if (y.duck > 0.5) { clip = bare ? 'Cower' : 'LowA'; t = bare ? S.t : this.shotT < 0.4 ? this.shotT : 9; } else if (bare) { clip = 'IdleB'; } else if (this.shotT < 0.5) { clip = 'FireA'; t = this.shotT; } else { clip = S.calm > 0 ? 'IdleA' : 'AimA'; t = 9; } }
    /* before a wall he takes the rifle up against him, and closer still he stands side-on to it: how far each clip reaches forward was measured */ if (!S.dead && !y.climb && !y.full) { const ahead = (a: number, L: number) => { let m = L; for (const h of [0.9, 1.45]) m = Math.min(m, S.solids.ray({ x: y.x, y: y.y + h, z: y.z }, { x: Math.sin(a), y: 0, z: Math.cos(a) }, L, 0.1).t); return m; }; const L = Math.min(ahead(yaw, 2.1), ahead(this.body, 2.1)), near = L < 0.95; if (near) this.hug = 1; this.hug = Math.max(0, this.hug - dt * 3); const close = ['AimA', 'FireA', 'Stab', 'Aside', 'StandLoad'].includes(clip) ? 1.95 : ['Advance', 'Jog', 'Walk', 'Butt'].includes(clip) ? 1.5 : 0;
      if (!bare && L < close) { clip = moving ? 'RunA' : 'Guard'; if (moving) t = this.step / 4.1; else t = S.t; } if (L < 0.85) { const q = ahead(yaw + 1.25, 1) >= ahead(yaw - 1.25, 1) - (this.side > 0 ? 0.15 : -0.15) ? 1 : -1; this.side = q; yaw += q * 1.25 * Math.min(1, (0.85 - L) / 0.25); } }
    this.body += wrap(yaw - this.body) * (1 - Math.exp(-dt * (this.hug > 0 ? 24 : moving ? 12 : 16))); f.x = y.x; f.z = y.z; f.y = y.y; f.yaw = this.body; f.clip = clip; f.clipT = t; f.st = S.dead ? 'yield' : 'yield'; return f;
  }
  /** the end of his barrel as it's drawn */ muzzle(c: Crowd, id: number): THREE.Vector3 | null { return this.on && !this.foe?.bare ? c.spot(id, 23, V(0, 0.01, 0.86)) : null; }
}
export type { P3 };
