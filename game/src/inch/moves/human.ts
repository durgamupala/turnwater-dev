import * as THREE from 'three';
import { JOINTS } from '../../foot/motion';
import { face, reach } from '../../foot/take';
import { Woman, type Playing } from '../../foot/woman';
import type { Feeling } from '../../foot/face';
import type { Kit, Move, Person } from '../contract';
import type { Spot, Who } from '../map';
import { Fits, type Fit } from './fits';
import { grip, shapeOf, type Shape } from './grip';
import { PLANS, type More, type Plan } from './plans';
/* ONE LIVING PERSON for An Inch, out of any figure with our bones: stands, walks and turns as recorded people do, goes from one movement into the next with real steps (a foot on the ground never slides),
   hands that go to a thing and close on it, eyes and head that look at somebody, a face that feels. Body, breath, eyes, face, ponytail and joints come from foot/woman.ts.
   `make` below is what people/<name>.ts hands to the page; a person's own file only names the figure and its fitted movements. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), UP = V(0, 1, 0), clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep, wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a)), SIDES = ['l', 'r'] as const;
export type Side = (typeof SIDES)[number];
interface Pose { q: THREE.Quaternion[]; hip: THREE.Vector3; x: number; z: number; yaw: number }
interface Foot { at: THREE.Vector3; q: THREE.Quaternion; toe: THREE.Quaternion; /** bears on the ground */ on: boolean }
/** something that gives poses: the recorded walk, one fitted movement, or a pose held still */
interface Layer { kind: 'walk' | 'fit' | 'still'; name: string; fit?: Fit; t: number; speed: number; plan?: Plan; ox: number; oz: number; oyaw: number; still?: Pose; feet?: Record<Side, Foot>; again?: boolean }
/** where a hand is meant to be. All in the world, asked again in every picture */
export interface Goal { /** the middle of the palm */ at: () => THREE.Vector3; /** where the palm looks */ palm: () => THREE.Vector3; /** where the fingers point */ fingers: () => THREE.Vector3; /** s it takes to get there */ time?: number; /** where the elbow likes to be, seen from the shoulder */ elbow?: () => THREE.Vector3 }
const pose = (): Pose => ({ q: Array.from({ length: JOINTS.length }, Q), hip: V(), x: 0, z: 0, yaw: 0 });
export class Human implements Person {
  readonly root: THREE.Object3D = new THREE.Group(); readonly pos = V(); yaw = 0; height = 1.7; readonly held: THREE.Object3D[] = []; readonly body = new Woman(); fits!: Fits;
  private out = { x: 0, z: 0, yaw: 0 }; private now!: Layer; private old: Layer | null = null; private u = 1; private T = 0.4; private step0: Record<Side, Foot> | null = null; private first: Side = 'l'; private want: Move | More = 'stand'; private pace = 1;
  private v = { x: 0, z: 0 }; private driven = 9; private way: { x: number; z: number }[] = []; private end: number | null = null; private top = 1.25; private pin: Record<Side, { at: THREE.Vector3; off: THREE.Vector3; on: boolean }> = { l: { at: V(), off: V(), on: false }, r: { at: V(), off: V(), on: false } };
  private goal: Record<Side, { g: Goal | null; last: Goal | null; k: number; want: number }> = { l: { g: null, last: null, k: 0, want: 0 }, r: { g: null, last: null, k: 0, want: 0 } }; private fist: Record<Side, { to: Map<THREE.Object3D, THREE.Quaternion> | null; k: number; want: number }> = { l: { to: null, k: 0, want: 0 }, r: { to: null, k: 0, want: 0 } };
  /** what hangs on a hand: the thing, and how it lies in that hand */ private hang: { o: THREE.Object3D; s: Side; m: THREE.Matrix4 }[] = []; private eye: THREE.Vector3 | null = null; private words = { t: 0, loud: () => 0 }; private own = 0; /** the part of a pose that others lay over it, after hands and before the skin (pair.ts) */ over: (() => void) | null = null; clock = 0;
  /** where the ground is, m */ floor = 0; /** top of the shoulder over its joint, m */ crown = { l: 0.05, r: 0.05 };
  constructor(readonly who: Who) { }
  get at() { return this.want; } get bones() { return this.body.bones; }
  async load(file: string, fits: string, gl: THREE.WebGLRenderer, at: Spot, walks = 'woman.bin') {
    const w = this.body, [f] = await Promise.all([Fits.read(fits), w.load(file, gl, walks)]); this.fits = f; this.root.add(w.o); this.place(at.x, at.z, at.yaw); w.o.updateMatrixWorld(true); const b = new THREE.Box3(), v = V(); for (const m of w.skins) for (let i = 0; i < m.geometry.getAttribute('position').count; i += 3) b.expandByPoint(m.getVertexPosition(i, v).applyMatrix4(m.matrixWorld)); this.height = b.max.y - b.min.y;
    for (const s of SIDES) { const a = this.P('clavicle_' + s), c = this.P('upperarm_' + s), m = a.clone().lerp(c, 0.72); let top = 0; for (const k of w.skins) for (let i = 0; i < k.geometry.getAttribute('position').count; i++) { k.getVertexPosition(i, v).applyMatrix4(k.matrixWorld); if (Math.hypot(v.x - m.x, v.z - m.z) < 0.035) top = Math.max(top, v.y - m.y); } this.crown[s] = top; }
    this.now = this.layer('walk'); const me: Playing = { name: 'inch', long: 1e9, heel: { l: new Float32Array([2]), r: new Float32Array([3]) }, wear: () => this.wear(), hand: (_t, s, p) => (this.now.fit ? this.now.fit.hand(this.now.t, s, p === me.heel[s] ? this.now.fit.heel[s] : undefined) * (this.old ? smooth(this.u, 0.4, 1) : 1) : 0) }; w.now = { take: me, t: 0 }; w.after = () => this.after(); w.face.calm(); return this;
  }
  private P(n: string) { return V().setFromMatrixPosition(this.bones[n].matrixWorld); }
  /** put there at once */ place(x: number, z: number, yaw = this.yaw) { this.pos.set(x, this.floor, z); this.yaw = yaw; this.out = { x, z, yaw }; this.v.x = this.v.z = 0; for (const s of SIDES) { this.pin[s].on = false; this.pin[s].off.set(0, 0, 0); } if (this.now && this.now.kind !== 'walk') this.root0(this.now, x, z, yaw); this.old = null; this.u = 1; }
  private layer(kind: Layer['kind'], name = kind as string): Layer { return { kind, name, t: 0, speed: 1, ox: 0, oz: 0, oyaw: 0 }; }
  /** begins this movement so that he stands where he stands now */ private root0(l: Layer, x: number, z: number, yaw: number) { if (!l.fit) return; const w = l.fit.way(l.t); l.oyaw = wrap(yaw - w.yaw); const c = Math.cos(l.oyaw), s = Math.sin(l.oyaw); l.ox = x - (w.x * c + w.z * s); l.oz = z - (w.z * c - w.x * s); }
  private rootOf(l: Layer) { if (!l.fit) return { ...this.out }; const w = l.fit.way(l.t), c = Math.cos(l.oyaw), s = Math.sin(l.oyaw); return { x: l.ox + w.x * c + w.z * s, z: l.oz + w.z * c - w.x * s, yaw: wrap(l.oyaw + w.yaw) }; }

  // ---- what a scene asks for
  move(m: Move | More, o: { once?: boolean; speed?: number } = {}) {
    this.pace = o.speed ?? 1; if (m === this.want && !o.once) return; this.want = m; const p = PLANS[m]; if (!p || !p.fit || !this.fits.has(p.fit)) { this.top = (m === 'run' ? 3.1 : 1.25) * this.pace; if (this.now.kind !== 'walk') this.to(this.layer('walk'), 0.45); this.hands(p); return; }
    const l = this.layer('fit', p.fit); l.fit = this.fits.get(p.fit); l.plan = p; l.t = p.from ?? 0; l.speed = this.pace; l.again = !o.once; this.root0(l, this.out.x, this.out.z, this.out.yaw); this.to(l, p.fade ?? 0.4); this.hands(p); for (const [f, k] of p.feels ?? []) this.feels(f, k);
  }
  private hands(p?: Plan) { for (const s of SIDES) { const g = p?.hands?.[s]; if (g) this.reach(s, g(this)); else if (this.goal[s].g && !this.kept.has(s)) this.reach(s, null); if (p?.fist?.[s] !== undefined) this.fistTo(s, p.fist[s]!); else if (!this.hang.some((h) => h.s === s) && !this.kept.has(s)) this.fist[s].want = 0; } }
  /** hands a scene leads itself: a new movement leaves them alone */ readonly kept = new Set<Side>();
  /** walks along these points and stops at the last; `yaw`: the way he faces there. Gives back true when he is there: ask `going` */
  go(way: [number, number][] | { x: number; z: number }[], o: { speed?: number; yaw?: number } = {}) { this.way = way.map((p) => (Array.isArray(p) ? { x: p[0], z: p[1] } : { x: p.x, z: p.z })); this.end = o.yaw ?? null; this.move((o.speed ?? 1.25) > 2 ? 'run' : 'walk'); this.top = o.speed ?? 1.25; }
  get going() { return this.way.length > 0 || this.end !== null; }
  halt() { this.way = []; this.end = null; }
  look(at: THREE.Vector3 | null) { this.eye = at; }
  talk(seconds: number, loud: () => number) { this.words = { t: seconds, loud }; }
  feels(f: Feeling, k: number) { this.body.face.feels(f, k); }
  hand(side: 'left' | 'right') { return this.body.body.palm(side === 'left' ? 'l' : 'r', V()); }
  /** a hand goes there and stays there until it is told otherwise */ reach(s: Side, g: Goal | null) { const h = this.goal[s]; if (g) { if (h.g && h.k > 0.05) { /* from where it is now, not from the body */ } h.g = h.last = g; h.want = 1; } else { h.g = null; h.want = 0; } }
  /** closes that hand round a shape, or into a fist (0 to 1) */ fistTo(s: Side, k: number) { const T = this.bones['hand_' + s], c = V(); this.fist[s].to = grip({ rest: this.body.fingers, bones: this.bones }, s, (p) => { c.setFromMatrixPosition(T.matrixWorld); return 1; }, k); this.fist[s].want = 1; }
  close(s: Side, shape: Shape, firm = 1) { this.fist[s].to = grip({ rest: this.body.fingers, bones: this.bones }, s, shape, firm); this.fist[s].want = 1; } open(s: Side) { this.fist[s].want = 0; }
  /** the thing goes into the hand: across the palm if it is long, in the middle of the palm if it is a ball. userData.held: its own place in the hand (Matrix4), if it needs one. For both hands see things.ts */
  holds(o: THREE.Object3D | null, side: 'left' | 'right' | 'both') {
    const S: Side[] = side === 'both' ? ['l', 'r'] : [side === 'left' ? 'l' : 'r']; if (!o) { for (const s of S) { this.hang = this.hang.filter((h) => h.s !== s); if (!this.kept.has(s)) this.open(s); } this.keepList(); return; }
    if (side === 'both') { S.forEach((s) => { this.hang = this.hang.filter((h) => h.s !== s); }); this.hang.push({ o, s: 'r', m: new THREE.Matrix4() }); this.keepList(); this.both?.(o); return; } const s = S[0], H = this.bones['hand_' + s]; H.updateWorldMatrix(true, true); const { size, mid, kind, shape } = shapeOf(o), p = this.body.body.palm(s, V()), n = this.palmWay(s), f = this.fingerWay(s), L = [size.x, size.y, size.z], long = L.indexOf(Math.max(...L)), thin = L.indexOf(Math.min(...L));
    const m = (o.userData.held as THREE.Matrix4 | undefined)?.clone() ?? new THREE.Matrix4(); if (!o.userData.held) { const across = n.clone().cross(f).normalize(), M = new THREE.Matrix4(); if (kind === 'ball') M.makeRotationFromQuaternion(H.getWorldQuaternion(Q())); else { const e = [V(), V(), V()], t = long === thin ? (long + 1) % 3 : thin; e[long].copy(across); e[t].copy(n); const r = 3 - long - t; e[r].crossVectors(e[(r + 1) % 3], e[(r + 2) % 3]); M.makeBasis(e[0], e[1], e[2]); } const half = kind === 'ball' ? Math.max(...L) / 2 : L[thin] / 2, sc = o.getWorldScale(V()); M.scale(sc); const c = p.clone().addScaledVector(n, half + 0.001), off = mid.clone().applyMatrix4(M.clone().setPosition(0, 0, 0)); M.setPosition(c.sub(off)); m.copy(H.matrixWorld).invert().multiply(M); }
    this.hang = this.hang.filter((h) => h.s !== s); this.hang.push({ o, s, m }); this.keepList(); this.carry(); this.close(s, shape);
  }
  /** set by things.ts: how a thing for two hands is held */ both: ((o: THREE.Object3D) => void) | null = null;
  private keepList() { this.held.length = 0; for (const h of this.hang) if (!this.held.includes(h.o)) this.held.push(h.o); }
  palmWay(s: Side) { const H = this.bones['hand_' + s]; return V(0, -1, 0).applyQuaternion((H.userData.flat as THREE.Quaternion).clone().invert()).applyQuaternion(H.getWorldQuaternion(Q())).normalize(); }
  fingerWay(s: Side) { const H = this.bones['hand_' + s]; return V().copy(H.userData.points).applyQuaternion((H.userData.flat as THREE.Quaternion).clone().invert()).applyQuaternion(H.getWorldQuaternion(Q())).normalize(); }
  /** a point beside the body: to his left, up from the ground, ahead of him, m */ beside(left: number, up: number, ahead: number) { const c = Math.cos(this.out.yaw), s = Math.sin(this.out.yaw); return V(this.out.x + left * c + ahead * s, this.floor + up, this.out.z - left * s + ahead * c); }
  /** a direction beside the body */ dir(left: number, up: number, ahead: number) { const c = Math.cos(this.out.yaw), s = Math.sin(this.out.yaw); return V(left * c + ahead * s, up, -left * s + ahead * c).normalize(); }

  // ---- one step
  step(dt: number) {
    const d = { x: this.pos.x - this.out.x, z: this.pos.z - this.out.z, yaw: wrap(this.yaw - this.out.yaw) }, far = Math.hypot(d.x, d.z), led = far > 1e-5 || Math.abs(d.yaw) > 1e-5; this.floor = this.pos.y; if (far > 1.2) { this.place(this.pos.x, this.pos.z, this.yaw); d.x = d.z = d.yaw = 0; } this.clock += dt;
    for (const l of [this.old, this.now]) if (l?.fit) { l.t += dt * l.speed; const p = l.plan!; if (l === this.now) { if (p.loop && l.again && l.t >= p.loop[1]) { const n = { ...l, t: p.loop[0] + (l.t - p.loop[1]) }; const r = this.rootOf(l); this.root0(n, r.x, r.z, r.yaw); this.to(n, 0.55); } else if (!p.loop && l.t >= Math.min(l.fit.long, p.to ?? 99) && !p.stay) { this.want = p.then ?? 'stand'; this.move(this.want, { once: true }); } } l.t = Math.min(l.t, l.fit.long); }
    if (led) { this.driven = 0; for (const l of [this.old, this.now]) if (l?.fit) { const r = this.rootOf(l); this.root0(l, r.x + d.x, r.z + d.z, r.yaw + d.yaw); } } else this.driven += dt;
    if (this.now.kind === 'walk' || this.old?.kind === 'walk') this.walk(dt, d, led); if (this.old) { this.u = Math.min(1, this.u + dt / this.T); if (this.u >= 1) { this.old = null; this.step0 = null; for (const s of SIDES) { this.pin[s].on = false; this.pin[s].off.set(0, 0, 0); } } }
    const A = this.rootOf(this.now); if (this.old && this.now.fit) { const B = this.rootOf(this.old), k = smooth(this.u, 0, 1); A.x = B.x + (A.x - B.x) * k; A.z = B.z + (A.z - B.z) * k; A.yaw = wrap(B.yaw + wrap(A.yaw - B.yaw) * k); } this.out = A; this.pos.x = A.x; this.pos.z = A.z; this.yaw = A.yaw;
    if (dt > 0 && this.now.fit) { this.v.x *= Math.exp(-dt * 6); this.v.z *= Math.exp(-dt * 6); } const w = this.body; w.at.x = 0; w.from = { x: A.x, y: this.floor, z: A.z, yaw: A.yaw }; if (this.words.t > 0) { this.words.t -= dt; w.mouth = this.words.t > 0 ? clamp(this.words.loud(), 0, 1) : undefined; } const own = this.eye ? (this.now.plan?.eyes ?? 1) : 0; this.own += (own - this.own) * Math.min(1, dt * 3); w.own = this.own;
    w.step(dt, { who: this.eye, speed: Math.hypot(this.v.x, this.v.z) }); this.carry();
  }
  private to(l: Layer, T: number) { const w = this.body; w.o.updateMatrixWorld(true); this.step0 = { l: this.footNow('l'), r: this.footNow('r') }; if (this.old && this.u < 0.85) { const s = this.layer('still'); s.still = this.last ? { ...this.last, q: this.last.q.map((q) => q.clone()), hip: this.last.hip.clone() } : pose(); s.feet = this.step0; this.old = s; } else this.old = this.now; this.now = l; this.u = 0; this.T = T; this.first = 'l'; this.long = 0; }
  private long = 0; private last: Pose | null = null;
  private footNow(s: Side): Foot { const F = this.bones['foot_' + s], B = this.bones['ball_' + s]; return { at: V().setFromMatrixPosition(F.matrixWorld), q: F.getWorldQuaternion(Q()), toe: B.getWorldQuaternion(Q()), on: this.lowest(s) < this.floor + 0.03 }; }
  /** lowest point of a shoe now */ private lowest(s: Side) { const S = this.body.body.soles[s], F = this.bones['foot_' + s].matrixWorld, B = this.bones['ball_' + s].matrixWorld, p = V(); let y = 9; for (const [q, m] of [[S.heel, F], [S.end, F], [S.toe, B], [S.tip, B]] as const) y = Math.min(y, p.copy(q).applyMatrix4(m).y); return y; }
  /** where he goes, and the recorded walk that fits it */
  private walk(dt: number, d: { x: number; z: number; yaw: number }, led: boolean) {
    const m = this.body.mover, o = this.out; let wish = 0, turn = 0; if (led && dt > 0) { const k = Math.min(1, dt / 0.08); this.v.x += (d.x / dt - this.v.x) * k; this.v.z += (d.z / dt - this.v.z) * k; o.x += d.x; o.z += d.z; o.yaw = wrap(o.yaw + d.yaw); wish = Math.hypot(this.v.x, this.v.z); turn = clamp(d.yaw / dt * 0.4, -1.2, 1.2); }
    else if (this.driven > 0.1) { let go = 0, to = o.yaw; const L = this.way; while (L.length && Math.hypot(L[0].x - o.x, L[0].z - o.z) < (L.length > 1 ? 0.45 : 0.04)) L.shift(); if (L.length) { let left = 0, p = o as { x: number; z: number }; for (const q of L) { left += Math.hypot(q.x - p.x, q.z - p.z); p = q; } to = Math.atan2(L[0].x - o.x, L[0].z - o.z); go = Math.min(this.top, Math.sqrt(2 * 0.9 * left) + 0.04); const a = Math.abs(wrap(to - o.yaw)); if (left < 0.25 && this.end !== null) to = this.end; else go *= clamp(1.25 - a / 1.6, 0.12, 1); } else if (this.end !== null) { to = this.end; if (Math.abs(wrap(to - o.yaw)) < 0.02) this.end = null; }
      turn = wrap(to - o.yaw); const spin = go > 0.3 ? 2.6 : 2.2, by = Math.sign(turn) * Math.min(Math.abs(turn), dt * spin * clamp(Math.abs(turn) * 2.2 + 0.05, 0, 1)); o.yaw = wrap(o.yaw + by); /* on the last steps he goes to the point itself, whichever way he faces */ const L0 = L[0], near = L0 && L.length === 1 && Math.hypot(L0.x - o.x, L0.z - o.z) < 0.3, h = near ? Math.atan2(L0.x - o.x, L0.z - o.z) : o.yaw, a = 1.9 * dt, vx = Math.sin(h) * go - this.v.x, vz = Math.cos(h) * go - this.v.z, l = Math.hypot(vx, vz), k = l > a * (go > 0.05 ? 1 : 1.6) ? a * (go > 0.05 ? 1 : 1.6) / l : 1; this.v.x += vx * k; this.v.z += vz * k; o.x += this.v.x * dt; o.z += this.v.z * dt; wish = go; if (!L.length && Math.hypot(this.v.x, this.v.z) < 0.02) this.v.x = this.v.z = 0; }
    const c = Math.cos(o.yaw), s = Math.sin(o.yaw), vx = this.v.x * c - this.v.z * s, vz = this.v.x * s + this.v.z * c, v = Math.hypot(vx, vz); m.step(dt, vx, vz, { v: wish, side: v > 0.12 ? Math.atan2(vx, vz) : 0, turn, gain: 2, spin: 2.6 });
  }
  private read(l: Layer): Pose { const p = pose(), r = l.kind === 'still' ? l.still! : this.rootOf(l); if (l.kind === 'still') { l.still!.q.forEach((q, i) => p.q[i].copy(q)); p.hip.copy(l.still!.hip); } else if (l.fit) { JOINTS.forEach((_, j) => l.fit!.turn(l.t, j, p.q[j])); l.fit.hips(l.t, p.hip); } else { this.body.mover.wear(1); JOINTS.forEach((n, j) => p.q[j].copy(this.bones[n].quaternion)); p.hip.copy(this.bones.pelvis.position); } p.x = r.x; p.z = r.z; p.yaw = r.yaw; return p; }
  private put(p: Pose) { JOINTS.forEach((n, j) => this.bones[n].quaternion.copy(p.q[j])); this.bones.pelvis.position.copy(p.hip); const o = this.body.o; o.position.set(p.x, this.floor, p.z); o.rotation.set(0, p.yaw, 0); o.updateMatrixWorld(true); }
  private feetOf(l: Layer, p: Pose): Record<Side, Foot> { if (l.feet) return l.feet; this.put(p); const f = { l: this.footNow('l'), r: this.footNow('r') }; if (l.fit) for (const s of SIDES) f[s].on = l.fit.down(l.t, s) > 0; else for (const s of SIDES) f[s].on = this.body.mover.stands(s === 'r'); return f; }
  private wear() {
    const n = this.now, A = this.read(n); A.x = this.out.x; A.z = this.out.z; A.yaw = this.out.yaw; if (!this.old) { this.put(A); this.last = A; if (n.kind === 'walk') this.pins(); return { x: 0, z: 0, yaw: 0 }; }
    /* from one movement into the next: the body flows over, the feet take steps, one after the other */ const o = this.old, k = smooth(this.u, 0, 1), B = this.read(o), rA = n.fit ? this.rootOf(n) : this.out, C = pose(), FA = this.feetOf(n, { ...A, ...rA }), FB = this.feetOf(o, o.kind === 'still' ? { ...B } : B); JOINTS.forEach((_, j) => C.q[j].copy(B.q[j]).slerp(A.q[j], k)); C.hip.copy(B.hip).lerp(A.hip, k); C.x = A.x; C.z = A.z; C.yaw = A.yaw; if (n.kind === 'walk' && o.kind === 'still') { C.x = B.x + (A.x - B.x) * k; C.z = B.z + (A.z - B.z) * k; }
    const far = (s: Side) => this.step0![s].at.distanceTo(FA[s].at); if (!this.long) { this.first = far('l') > far('r') ? 'l' : 'r'; const most = Math.max(far('l'), far('r')); this.long = 1; if (most > 0.03) this.T = Math.max(this.T, Math.min(1.1, 0.5 + most * 0.9)); }
    this.put(C); this.last = C; const to = {} as Record<Side, Foot>; for (const s of SIDES) { const a = this.step0![s].on ? this.step0![s] : FB[s], b = FA[s], D = a.at.distanceTo(b.at), late = s === this.first ? 0 : D > 0.03 ? 0.42 : 0, t = smooth(this.u, late, late + 0.58), up = D < 0.012 ? 0 : Math.min(0.07, 0.02 + D * 0.22) * Math.sin(Math.PI * t); to[s] = { at: a.at.clone().lerp(b.at, t).add(V(0, up, 0)), q: a.q.clone().slerp(b.q, t), toe: a.toe.clone().slerp(b.toe, t), on: true }; }
    this.stand(to); return { x: 0, z: 0, yaw: 0 };
  }
  /** both feet exactly there; the hips give way if a leg is too short for it */
  private stand(to: Partial<Record<Side, Foot>>) {
    const E = this.bones, P = E.pelvis; let drop = 0; for (const s of SIDES) { const f = to[s]; if (!f) continue; const h = this.P('thigh_' + s), k = this.P('calf_' + s), a = this.P('foot_' + s), L = (h.distanceTo(k) + k.distanceTo(a)) * 0.9988, x = Math.hypot(h.x - f.at.x, h.z - f.at.z); drop = Math.max(drop, h.y - f.at.y - Math.sqrt(Math.max(0, L * L - x * x))); }
    if (drop > 0) { const p = V().setFromMatrixPosition(P.matrixWorld); p.y -= drop; P.position.copy(P.parent!.worldToLocal(p)); P.updateMatrixWorld(true); } const ahead = this.dir(0, 0, 1);
    for (const s of SIDES) { const f = to[s]; if (!f) continue; reach(E['thigh_' + s], E['calf_' + s], E['foot_' + s], f.at, ahead); face(E['foot_' + s], f.q); face(E['ball_' + s], f.toe); }
    /* no sole under the ground */ for (const s of SIDES) { const f = to[s], y = this.lowest(s) - this.floor; if (f && y < -0.001) { const at = f.at.clone(); at.y -= y; reach(E['thigh_' + s], E['calf_' + s], E['foot_' + s], at, ahead); face(E['foot_' + s], f.q); face(E['ball_' + s], f.toe); } }
  }
  /** walking: the ball of a foot that bears him stays where it came down */
  private pins() {
    const to: Partial<Record<Side, Foot>> = {}, S = this.body.body.soles; for (const s of SIDES) { const p = this.pin[s], b = S[s].toe.clone().applyMatrix4(this.bones['ball_' + s].matrixWorld), on = this.body.mover.stands(s === 'r'), low = this.lowest(s) - this.floor; if (on && !p.on) { p.on = true; p.at.copy(b).add(p.off); } else if (!on) p.on = false; if (p.on) { p.off.set(p.at.x - b.x, 0, p.at.z - b.z); if (p.off.length() > 0.11) { p.on = false; } } else p.off.multiplyScalar(0.8); p.off.y = 0;
      const lift = low < 0 ? -low : on && low < 0.035 ? -low : 0; if (p.off.lengthSq() < 1e-8 && !lift) continue; const f = this.footNow(s); f.at.add(p.off); f.at.y += lift; to[s] = f; } if (to.l || to.r) this.stand(to);
  }
  /** hands that go to something, and fingers that hold: after the recording, before the skin */
  private after() {
    const E = this.bones, dt = this.clock - this.lastT; this.lastT = this.clock; for (const s of SIDES) { const h = this.goal[s], g = h.last; const T = g?.time ?? 0.35; h.k = clamp(h.k + Math.sign(h.want - h.k) * Math.min(Math.abs(h.want - h.k), dt / T), 0, 1); if (!g || h.k <= 0) continue; const k = smooth(h.k, 0, 1), H = E['hand_' + s], body = this.body.body, at = g.at(), q1 = body.against(s, g.palm(), g.fingers()), q0 = H.getWorldQuaternion(Q()), p0 = body.palm(s, V()), off = p0.clone().sub(this.P('hand_' + s)).applyQuaternion(q0.clone().invert());
      const q = q0.clone().slerp(q1, k), p = p0.clone().lerp(at, k), w = p.sub(off.clone().applyQuaternion(q)), A = () => this.P('upperarm_' + s), L = (A().distanceTo(this.P('lowerarm_' + s)) + this.P('lowerarm_' + s).distanceTo(this.P('hand_' + s))) * 0.985; /* too far for the arm alone: the shoulder and the back go along */
      for (const [n, most] of [['clavicle_' + s, 0.3], ['spine_02', 0.22], ['spine_01', 0.22]] as const) { const a = A(), d = a.distanceTo(w) - L; if (d <= 0) break; const c = this.P(n), u = a.clone().sub(c), v = w.clone().sub(a).normalize().multiplyScalar(d).add(u); const ang = Math.min(most, u.angleTo(v)); if (ang > 0.001) { const o = E[n], ax = u.clone().cross(v).normalize(), P = o.parent!.getWorldQuaternion(Q()); o.quaternion.premultiply(P.clone().invert().multiply(Q().setFromAxisAngle(ax, ang)).multiply(P)); o.updateMatrixWorld(true); } }
      reach(E['upperarm_' + s], E['lowerarm_' + s], H, w, (g.elbow?.() ?? this.dir(s === 'l' ? 0.5 : -0.5, -1, -0.25)).clone().multiplyScalar(4 * k)); face(H, q); }
    this.over?.(); for (const s of SIDES) { const f = this.fist[s]; f.k = clamp(f.k + Math.sign(f.want - f.k) * Math.min(Math.abs(f.want - f.k), dt / 0.18), 0, 1); if (f.k > 0 && f.to) for (const [b, q] of f.to) b.quaternion.slerp(q, smooth(f.k, 0, 1)); } this.body.o.updateMatrixWorld(true);
  } private lastT = 0;
  /** things in the hands go with them */ private carry() { for (const h of this.hang) { if (this.both && h.o.userData.two) continue; const M = this.bones['hand_' + h.s].matrixWorld.clone().multiply(h.m), P = h.o.parent; if (P) { P.updateWorldMatrix(true, false); M.premultiply(P.matrixWorld.clone().invert()); } M.decompose(h.o.position, h.o.quaternion, h.o.scale); h.o.updateMatrixWorld(true); } }
  free() { this.root.removeFromParent(); this.root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; m.geometry.dispose(); for (const a of [m.material].flat()) { for (const v of Object.values(a)) if ((v as THREE.Texture)?.isTexture) (v as THREE.Texture).dispose(); a.dispose(); } (m as THREE.SkinnedMesh).skeleton?.dispose(); }); }
}
/** a person of the game: people/<name>.ts calls this with the figure and its fitted movements */
export async function human(kit: Kit, who: Who, at: Spot, file: string, fits: string, walks?: string): Promise<Human> { return new Human(who).load(file, fits, kit.renderer, at, walks); }
