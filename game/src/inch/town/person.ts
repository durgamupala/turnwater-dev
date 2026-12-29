import * as THREE from 'three';
import type { Move } from '../contract';
import type { Grey } from '../grey';
import type { Acts, Way } from './acts';
import type { Figure } from './figure';
/* ONE TOWNSPERSON as the game plays him: a light figure that wears rehearsed pieces. What is alive here and now: where he looks, his lids, his mouth. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep, wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), v0 = V(), v1 = V(), v2 = V(), E = new THREE.Euler(0, 0, 0, 'YXZ');
/** a moment of a piece at which somebody begins to look: at a place, at a person, or where he likes */ export type Gaze = [number, (string | [number, number, number])?];
let made = 0;
export class Townsman implements Grey {
  readonly root: THREE.Object3D; readonly pos = V(); yaw = 0; height: number; readonly held: THREE.Object3D[] = []; readonly reach: Grey['reach'] = { left: null, right: null }; flat = 0; eyes = null;
  private map: Int16Array; private way: Way = { x: 0, y: 0, z: 0, yaw: 0 }; private act = ''; private t = 0; private old: { act: string; t: number } | null = null; private u = 1; private T = 0.5; private level = new THREE.Quaternion(); private see = { yaw: 0, pitch: 0, k: 0, vy: 0, vp: 0 }; private live: THREE.Vector3 | null = null; private words = { t: 0, loud: () => 0 }; private lid = 1 + (made++ % 7) * 0.6; private shut = 0; private clock = 0;
  /** who else is there, for `gaze` */ others: Map<string, Townsman> | null = null; /** 1 while the player is close: he looks at you, not at his work */ private mind = 0;
  constructor(readonly who: Grey['who'], readonly fig: Figure, readonly acts: Acts) { this.root = fig.root; this.height = fig.body.head.height; const P = acts.head.people[who]; this.map = Int16Array.from(P.bones, (n) => fig.body.name.get(n)!); const h = fig.body.inverse[fig.body.name.get('Head')!]; this.level.setFromRotationMatrix(h); this.play('base', 0, 0); this.lay(); }
  /** which piece he is in and where */ get now() { return { act: this.act, t: this.t }; } get long() { return this.acts.long(this.act); }
  /** begins a piece at `t`; `fade` s from what he does now */ play(act: string, t = 0, fade = 0.5) { if (this.act && fade > 0) { this.old = { act: this.act, t: this.t }; this.u = 0; this.T = fade; } else { this.old = null; this.u = 1; } this.act = act; this.t = t; }
  /** the piece stands at this moment (the group leads it) */ at(t: number) { this.t = t; }
  step(dt: number) { this.clock += dt; if (this.u < 1) this.u = Math.min(1, this.u + dt / this.T); if (this.u >= 1) this.old = null; this.words.t -= dt; const F = this.fig.face, loud = this.words.t > 0 ? clamp(this.words.loud(), 0, 1) : 0; F.open += (loud * 0.75 - F.open) * Math.min(1, dt * 18); /* lids: shut in 0.07 s, open in 0.15 */ this.lid -= dt; if (this.lid < 0) { this.lid = 2.2 + ((Math.sin(this.clock * 91.7) + 1) / 2) * 3.4; this.shut = 0.24; } if (this.shut > 0) { this.shut -= dt; const x = 0.24 - this.shut; F.blink = x < 0.07 ? x / 0.07 : x < 0.09 ? 1 : Math.max(0, 1 - (x - 0.09) / 0.15); } else F.blink = 0; this.lay(dt); }
  private lay(dt = 0) {
    const G = this.fig, A = this.acts, w = this.way; if (this.old) { A.pose(this.who, this.old.act, this.old.t, this.map, G.q, G.hip, w); A.pose(this.who, this.act, this.t, this.map, G.q, G.hip, w, smooth(this.u, 0, 1)); } else A.pose(this.who, this.act, this.t, this.map, G.q, G.hip, w);
    this.pos.set(w.x, w.y, w.z); this.yaw = w.yaw; G.lay(w.x, w.y, w.z, w.yaw); if (this.gaze(dt)) G.lay(w.x, w.y, w.z, w.yaw);
  }
  /** what the piece says he looks at now */ private wish(out: THREE.Vector3): boolean { if (this.live) { out.copy(this.live); return true; } const L = this.acts.head.people[this.who].gaze?.[this.act]; if (!L) return false; let g: Gaze | undefined; for (const x of L) if (x[0] <= this.t) g = x; if (!g || g[1] === undefined) return false; if (typeof g[1] === 'string') { const o = this.others?.get(g[1]); if (!o) return false; out.setFromMatrixPosition(o.fig.bone.Head.matrixWorld); out.y += 0.07; } else out.set(...g[1]); return true; }
  /** head and neck turn to it, as far as a neck goes, at the speed of a neck */
  private gaze(dt: number) {
    const S = this.see, G = this.fig, on = this.wish(v0); S.k = clamp(S.k + (on ? dt : -dt) / 0.7, 0, 1); if (S.k <= 0) { S.vy = S.vp = 0; return false; }
    /* where the head of the piece looks now, and where he should */ G.turn('Head', q0).multiply(this.level); v1.set(0, 0, 1).applyQuaternion(q0); const yaw = Math.atan2(v1.x, v1.z), pitch = Math.asin(clamp(v1.y, -1, 1)); if (on) { v2.setFromMatrixPosition(G.bone.Head.matrixWorld); v2.y += 0.07; v0.sub(v2); const chest = this.yaw, a = clamp(wrap(Math.atan2(v0.x, v0.z) - chest), -1.2, 1.2), b = clamp(Math.atan2(v0.y, Math.hypot(v0.x, v0.z)), -0.6, 0.6); if (dt === 0 || S.k <= dt / 0.7 + 1e-6) { S.yaw = wrap(yaw - chest); S.pitch = pitch; } /* critically damped, 0.35 s */ const y = 9, f = (x: number, to: number, v: number): [number, number] => { const j = v + (x - to) * y, e = Math.exp(-y * dt); return [to + (x - to + j * dt) * e, (v - j * y * dt) * e]; }; [S.yaw, S.vy] = f(S.yaw, a, S.vy); [S.pitch, S.vp] = f(S.pitch, b, S.vp); }
    const k = smooth(S.k, 0, 1), dy = clamp(wrap(S.yaw + this.yaw - yaw), -1.3, 1.3) * k, dp = clamp(S.pitch - pitch, -0.9, 0.9) * k; if (Math.abs(dy) + Math.abs(dp) < 1e-4) return false;
    /* a third in the neck, the rest in the head; the chin turns round the upright line, the nod round the line through the ears */ for (const [n, s] of [['neck_01', 0.36], ['Head', 0.64]] as const) { const o = G.body.name.get(n)! * 4; const p = G.body.head.bones[G.body.name.get(n)!].p; G.turn(G.body.head.bones[p].n, q1); if (n === 'Head') { /* the neck has turned already */ q1.copy(this.neck); } const ear = yaw + dy * (n === 'Head' ? 1 : s); v1.set(Math.cos(ear), 0, -Math.sin(ear)); q0.setFromAxisAngle(v1, -dp * s).multiply(q2.setFromAxisAngle(UP, dy * s)); /* world turn W on bone: q' = P^-1 W P q */ q3.set(G.q[o], G.q[o + 1], G.q[o + 2], G.q[o + 3]); q3.premultiply(q1).premultiply(q0); if (n === 'neck_01') this.neck.copy(q3); q3.premultiply(q1.invert()); q3.toArray(G.q, o); } void E; return true;
  } private neck = new THREE.Quaternion();
  move(_: Move) { /* what he does is decided by his piece */ } look(at: THREE.Vector3 | null) { this.live = at ? (this.live ?? V()).copy(at) : null; } talk(seconds: number, loud: () => number) { this.words = { t: seconds, loud }; }
  hand(side: 'left' | 'right') { const s = side === 'left' ? 'l' : 'r'; return V().setFromMatrixPosition(this.fig.bone['middle_01_' + s].matrixWorld).lerp(v1.setFromMatrixPosition(this.fig.bone['hand_' + s].matrixWorld), 0.4); }
  holds() { /* the piece says what he holds */ } arms() { /* nobody sees through his eyes */ } free() { this.fig.free(); }
}
const UP = V(0, 1, 0), q2 = new THREE.Quaternion(), q3 = new THREE.Quaternion();
