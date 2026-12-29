import * as THREE from 'three';
/* Eyes that live. Between two looks an eye does not glide, it jumps (30 to 100 thousandths of a second), then holds still on a point of the
   world while head and body move under it. It jumps to where he is going, to who is near, to the ground before his feet, to what his hand
   reaches for. A look far to the side takes the head along, a little later than the eyes, and a big one often comes with a blink.
   Needs the bones `eye_l` and `eye_r` under `Head`, looking along their own z at rest; a figure without them only turns his head. */
const D = Math.PI / 180, clamp = (x: number, a: number, b: number) => Math.max(a, Math.min(b, x)), V = () => new THREE.Vector3();
/** how far an eye turns before too much white shows: to the side, up, down, rad */ const SIDE = 24 * D, UP = 11 * D, DOWN = 15 * D;
export interface Sees {
  /** how far up his face points (tangent), when his head is not led by his eyes but by a recording: then he looks where it points */ tilt?: number;
  /** where he stands and faces, how fast he goes (m/s) and turns (rad/s) */ x: number; y: number; z: number; yaw: number; speed: number; turn: number;
  /** people, how high their eyes are over the ground (1.55 m if not told); r < 0: not there */ people: { x: number; z: number; r: number; eyes?: number }[];
  /** what his hand goes to just now */ hand?: THREE.Vector3 | null; /** who speaks with him */ who?: THREE.Vector3 | null; /** both hands and his head belong to a fight: the eyes stay ahead */ busy?: boolean;
}
type Kind = 'way' | 'who' | 'near' | 'hand' | 'ground' | 'aside';
export class Eyes {
  private e: { b: THREE.Object3D; q: THREE.Quaternion; from: [number, number]; now: [number, number] }[] = []; private kind: Kind = 'way'; private left = 0; private small = 0.4; private jig: [number, number] = [0, 0];
  /** where he looks, in the world */ readonly at = V(); private aside: [number, number, number] = [0, 0, 8]; private one: Sees['people'][number] | null = null; private seen = new WeakMap<object, number>(); private t = 0; private u = 1; private d = 0.05; private set = false;
  /** the head's share, rad: to his left, down */ private turn = [0, 0]; private v = [0, 0];
  /** 0..1: the lids come down by this much with a look at the ground */ lids = 0; /** 0..1: how much he holds his look just now: somebody who smiles at you keeps his eyes on you */ still = 0; /** a jump of the eyes that asks for a blink */ blink = false; /** tests: looks so far */ looks = 0;
  constructor(private head: THREE.Object3D, bones: Record<string, THREE.Object3D | undefined>, private rnd: () => number = Math.random) { for (const n of ['eye_l', 'eye_r']) { const b = bones[n]; if (b) this.e.push({ b, q: b.quaternion.clone(), from: [0, 0], now: [0, 0] }); } }
  /** how far up in the face an eye may turn: further, and the lid hides what it looks with */ up = UP; get real() { return this.e.length > 0; }
  private span(a: number, b: number) { return a + (b - a) * this.rnd(); }
  /** what he looks at next */
  private next(s: Sees) {
    const was = this.kind; this.one = null; const F = [Math.sin(s.yaw), Math.cos(s.yaw)]; let best = 0;
    if (s.who && !(was === 'who' && this.rnd() < 0.3)) { this.kind = 'who'; this.left = this.span(1.4, 3.6); return; }
    if (s.who) { this.kind = 'aside'; this.aside = [this.span(-1, 1) > 0 ? this.span(0.14, 0.34) : -this.span(0.14, 0.34), this.span(-0.22, 0.02), 3]; this.left = this.span(0.35, 0.9); return; }
    if (!s.busy) for (const p of s.people) { if (p.r <= 0) continue; const dx = p.x - s.x, dz = p.z - s.z, d = Math.hypot(dx, dz); if (d < 0.5 || d > 9 || (dx * F[0] + dz * F[1]) / d < 0.25) continue; /* whoever he has just looked at is less new to him */ const since = this.t - (this.seen.get(p) ?? -30), w = (1.4 - d / 9) * Math.min(1, since / (d < 2.5 ? 3 : 7)) * this.span(0.6, 1.1); if (w > best) { best = w; this.one = p; } }
    if (this.one && best > 0.35) { this.kind = 'near'; this.seen.set(this.one, this.t); this.left = this.span(0.7, 2.2); return; } this.one = null;
    const r = this.rnd(), moving = s.speed > 0.4; if (moving && r < 0.16 && was !== 'ground') { this.kind = 'ground'; this.aside = [this.span(-0.12, 0.12), 0, 1.6 + s.speed * 1.1]; this.left = this.span(0.25, 0.55); return; }
    if (!s.busy && r > (moving ? 0.55 : 0.3) && was !== 'aside') { this.kind = 'aside'; const a = this.span(0.12, moving ? 0.5 : 0.75); this.aside = [this.rnd() < 0.5 ? a : -a, this.span(-0.12, 0.1), this.span(5, 16)]; this.left = this.span(0.4, moving ? 1.1 : 2.4); return; }
    this.kind = 'way'; this.aside = [this.span(-0.05, 0.05), this.span(-0.03, 0.02), this.span(7, 14)]; this.left = this.span(0.5, moving ? 1.8 : 3);
  }
  /** the point it is about, now */
  private point(s: Sees, eye: number) {
    const k = this.kind; if (k === 'hand' && s.hand) { this.at.copy(s.hand); return; } if (k === 'who' && s.who) { this.at.copy(s.who); return; } if (k === 'near' && this.one) { this.at.set(this.one.x, s.y + (this.one.eyes ?? 1.55), this.one.z); return; }
    /* before a turn the eyes are there first */ const [a, up, d] = this.aside, y = s.yaw + a + clamp(s.turn * 0.4, -0.6, 0.6) * (k === 'ground' ? 0.6 : 1); this.at.set(s.x + Math.sin(y) * d, k === 'ground' ? s.y : eye + (up + (s.tilt ?? 0)) * d, s.z + Math.cos(y) * d);
  }
  /** After the clips and before the hands. `spin` turns a bone in the world and remembers to give it back; `free` 0..1: how much his head is his own */
  heads(dt: number, s: Sees, free: number, spin: (b: THREE.Object3D, q: THREE.Quaternion) => void) {
    this.t += dt; const h = V().setFromMatrixPosition(this.head.matrixWorld), eye = h.y + 0.09, old: Kind = this.kind;
    if (s.hand && this.kind !== 'hand' && !s.who) { this.kind = 'hand'; this.left = 0.7; } else if (this.kind === 'hand' && !s.hand) this.left = 0; else if (s.who && this.kind !== 'who' && this.kind !== 'aside') this.left = 0; else if (s.busy && (this.kind === 'near' || this.kind === 'aside')) this.left = 0;
    let fresh = old !== this.kind || !this.set; this.left -= dt * (1 - 0.9 * this.still); if (this.left <= 0) { this.next(s); fresh = true; } if (this.kind === 'who' && !s.who || this.kind === 'near' && (!this.one || this.one.r <= 0)) { this.next(s); fresh = true; } this.point(s, eye);
    if (fresh) { this.jump([0, 0]); this.looks++; } else if ((this.small -= dt) <= 0) { /* also a still look is never quite still */ const face = this.kind === 'who' || this.kind === 'near', a = (face ? 1.5 : 0.8) * D * (1 - 0.8 * this.still); this.jump([this.span(-a, a), this.span(-a, a) * 0.7]); this.small = this.span(0.35, 1.1); }
    /* the head: nothing for a small look, more than half of a big one, and never further than a neck likes */
    const dx = this.at.x - h.x, dz = this.at.z - h.z, L = Math.hypot(dx, dz) || 1, yaw = Math.atan2(Math.sin(Math.atan2(dx, dz) - s.yaw), Math.cos(Math.atan2(dx, dz) - s.yaw)), down = Math.atan2(eye - this.at.y, L), short = this.kind === 'ground' || this.left < 0.25 && !s.who ? 0.4 : 1;
    const part = (a: number, dead: number, k: number, most: number) => Math.sign(a) * Math.min(most, Math.max(0, Math.abs(a) - dead) * k), want = [part(yaw, 0.1, 0.72, 0.85) * short, part(down, 0.1, 0.55, 0.3) * short];
    for (const i of [0, 1]) { const w = 7.5, t = Math.min(dt, 0.05), x = this.turn[i] - want[i] * free, c = (this.v[i] + w * x) * t, k = Math.exp(-w * t); this.v[i] = (this.v[i] - w * c) * k; this.turn[i] = want[i] * free + (x + c) * k; if (!this.set) { this.turn[i] = want[i] * free; this.v[i] = 0; } }
    this.set = true; const [a, b] = this.turn; if (Math.abs(a) + Math.abs(b) > 0.002) { const X = V().set(Math.cos(s.yaw + a), 0, -Math.sin(s.yaw + a)), Y = V().set(0, 1, 0), n = this.head.parent, q = (k: number) => new THREE.Quaternion().setFromAxisAngle(X, b * k).multiply(new THREE.Quaternion().setFromAxisAngle(Y, a * k)); if (n) spin(n, q(0.4)); spin(this.head, q(0.6)); }
  }
  private jump(jig: [number, number]) { this.jig = jig; for (const e of this.e) e.from = [...e.now]; this.u = 0; this.d = -1; }
  /** After everything that moves his head: the balls themselves */
  balls(dt: number, asleep = false) {
    if (!this.e.length) return; this.lids = 0; let far = 0; const c = V(), v = V(), P = new THREE.Quaternion(), E = new THREE.Euler(), to: [number, number][] = [];
    for (const e of this.e) { const n = e.b.parent!; n.updateWorldMatrix(true, false); c.copy(e.b.position).applyMatrix4(n.matrixWorld); n.getWorldQuaternion(P).multiply(e.q).invert(); v.copy(this.at).sub(c).normalize().applyQuaternion(P); to.push(asleep ? [0, -0.1] : [Math.atan2(v.x, Math.max(v.z, 0.05)) + this.jig[0], Math.asin(clamp(v.y, -1, 1)) + this.jig[1]]); }
    /* two eyes are one pair: they turn by the same angle, up and down exactly alike, and only draw together a little for something near. Each held at its own limit they came apart */ if (!asleep) { const n = to.length, y = clamp(to.reduce((s, t) => s + t[0], 0) / n, -SIDE, SIDE), x = clamp(to.reduce((s, t) => s + t[1], 0) / n, -DOWN, this.up), near = n === 2 ? clamp((to[0][0] - to[1][0]) / 2, -3 * D, 3 * D) : 0; to.forEach((t, i) => { t[0] = y + (i ? -near : near); t[1] = x; }); }
    this.e.forEach((e, i) => { far = Math.max(far, Math.hypot(to[i][0] - e.from[0], to[i][1] - e.from[1])); });
    if (this.d < 0) { this.d = 0.021 + 0.0022 * far / D; if (far > 15 * D && this.rnd() < 0.55) this.blink = true; } this.u = Math.min(1, this.u + dt / this.d); const k = this.u * this.u * (3 - 2 * this.u);
    this.e.forEach((e, i) => { const t = to[i]; e.now = [e.from[0] + (t[0] - e.from[0]) * k, e.from[1] + (t[1] - e.from[1]) * k]; e.b.quaternion.copy(e.q).multiply(P.setFromEuler(E.set(-e.now[1], e.now[0], 0, 'YXZ'))); this.lids = Math.max(this.lids, clamp(-e.now[1] / D * 0.02, 0, 0.35)); });
  }
}
