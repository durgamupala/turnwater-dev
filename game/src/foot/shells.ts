import * as THREE from 'three';
import { airOn, type Puffs, seeded } from '../next/cine';
import { scan } from '../next/place';
import type { Folk } from './folk';
import type { Hands, Thing } from './hands';
import type { Marks } from './marks';
import type { Solid, Solids } from './solids';
import { LANES, LEN, wx, wz, Y } from './town';
/* "So. Where do they go?" Two live shells come over the church. Each waits in the air in front of you until you lift a hand, and then
   both hang at your shoulders for as long as you like: you walk through your own street with them. Two places are good, back to their
   guns or into the old stone yard at the end of the lane. Anywhere else works too, and the hole stays. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), YARD = { s: LANES.s0 + 3.2, w: (LANES.back[0] + LANES.back[1]) / 2 };
interface World { hands: Hands; folk: Folk; marks: Marks; solids: Solids; /** one round as the opening has it, standing on its base */ round: () => THREE.Mesh; /** fire and smoke here */ blast: (p: THREE.Vector3) => void; /** the same, big and far away */ far: (p: THREE.Vector3) => void; puffs: Puffs; bang: (vol: number, delay: number) => void; say: (s: string, d: number) => void; inside: (x: number, z: number) => boolean; /** the old wall falls */ breach: () => void; soon: () => void }
/** where each comes into sight: low over the houses, one on either side of the tower */ const high = (i: number) => V(wx(LEN + 8), Y + 23 + i * 2, wz(i ? 8 : -9));
export class TwoShells {
  state: 'wait' | 'come' | 'carry' | 'done' = 'wait'; /** where each of them went */ went: ('guns' | 'yard' | 'street')[] = []; /** seconds since the last one was gone */ after = 0; day = 1; root = new THREE.Group();
  private t = 0; private two: { th: Thing; from: number; here: boolean }[] = []; private guns = V(); private yard = V(wx(YARD.s), Y + 0.9, wz(YARD.w)); private later: { t: number; f: () => void }[] = []; private stones: { o: THREE.Mesh; v: THREE.Vector3 | null; w: THREE.Vector3; box: Solid }[] = []; private told = new Set<string>(); private refused = 0;
  constructor(private W: World) { }
  /** the heap of cut stone somebody meant to build with */
  load(tl: THREE.TextureLoader) {
    const R = seeded(41), m = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/plaster_d', true, 1), color: 0x9a917f, roughness: 0.92 }), rows: [number, number, number][] = []; for (const [n, up] of [[4, 0], [3, 1], [2, 2]] as const) for (let i = 0; i < n; i++) rows.push([(i - (n - 1) / 2) * 0.92, up * 0.44, 0]); for (let i = 0; i < 5; i++) rows.push([-2.4 + i * 1.15 + R() * 0.3, 0, -1.05 - R() * 0.3]);
    for (const [a, h, b] of rows) { const o = new THREE.Mesh(new THREE.BoxGeometry(0.42 + R() * 0.06, 0.42, 0.86), m); o.position.set(wx(YARD.s) - 1.5 + b, Y + 0.21 + h, wz(YARD.w) + a); o.rotation.y = (R() - 0.5) * 0.12; o.castShadow = o.receiveShadow = true; this.root.add(o); const box = this.W.solids.add({ x: o.position.x, z: o.position.z, turn: o.rotation.y, hx: 0.22, hz: 0.43, y0: Y + h, y1: Y + h + 0.42, thin: true }); this.stones.push({ o, v: null, w: V(R() - 0.5, R() - 0.5, R() - 0.5).multiplyScalar(9), box }); }
    airOn(this.root);
  }
  get carrying() { return this.state === 'come' || this.state === 'carry'; }
  places = { guns: () => this.guns, yard: () => this.yard.clone().add(V(0, 1.7, 0)) };
  begin() {
    if (this.state !== 'wait') return; const { hands } = this.W; this.state = 'come'; this.t = 0; this.W.soon(); hands.clear(); hands.lock = true; this.W.bang(0.55, 0); this.W.bang(0.5, 0.5); this.W.say('Two shells, over the church!', 4);
    for (let i = 0; i < 2; i++) { const o = new THREE.Group(), r = this.W.round(); r.scale.setScalar(1.45); r.position.y = -0.31; o.add(r); airOn(o); const p = high(i); const th = hands.add(o, p, V(-1, 0, 0), 0.1, 1); th.g = 0; th.burst = (at) => this.burst(th, at); this.two.push({ th, from: 0.9 + i * 1.3, here: false }); }
    hands.may = (dir) => this.may(dir); hands.marks.push({ p: this.guns, r: 6, hit: (t) => this.at('guns', t) }, { p: this.yard, r: 1.9, hit: (t) => this.at('yard', t) });
  }
  /** not at a person, and not in the kitchen */
  private may(dir: THREE.Vector3) {
    const { hands, folk, inside, say } = this.W, h = hands.hero.pos, o = hands.cam.position; let no = inside(h.x, h.z) ? 'Pia: \u201cNot in here!\u201d' : ''; for (const a of [...folk.all, ...this.others]) { const x = a.x - o.x, z = a.z - o.z, on = x * dir.x + z * dir.z; if (on > 0 && on < 40 && Math.hypot(x, z) ** 2 - on * on < 1.4 && dir.y < 0.12) no = 'Not at them.'; } if (no && this.t - this.refused > 1) { this.refused = this.t; say(no, 2.5); } return !no;
  }
  /** people who do not walk about: the brothers, the baker */ others: { x: number; z: number }[] = [];
  private at(where: 'guns' | 'yard', t: Thing) {
    if (!this.two.some((q) => q.th === t)) return false; if (where === 'yard') { this.burst(t, this.yard.clone().setY(Y + 0.2), true); return true; }
    const n = this.went.length, p = this.guns.clone(); this.gone(t, 'guns'); this.later.push({ t: this.t + 0.5, f: () => { const you = this.W.hands.hero.pos, D = V(wx(LEN + 190) - you.x, 0, wz(n ? 34 : -22) - you.z), d = D.length(), k = Math.max(0.1, (17 - 1.6) / Math.max(12, wx(LEN + 9) - you.x)); void p; this.W.far(V(you.x + D.x, Y + Math.min(95, d * k + 4), you.z + D.z)); } }, { t: this.t + 1.3, f: () => this.W.bang(0.8, 0) }); return true;
  }
  private burst(t: Thing, at: THREE.Vector3, yard = false) {
    if (!this.two.some((q) => q.th === t)) return; const { marks, solids, hands, blast, bang, inside } = this.W, g = solids.ground(at.x, at.z), low = at.y - g < 1.6; yard ||= Math.hypot(at.x - this.yard.x, at.z - this.yard.z) < 4.6; this.gone(t, yard ? 'yard' : 'street'); blast(at); blast(at.clone().add(V(0.7, 0.5, -0.5))); bang(1, 0);
    if (low && !inside(at.x, at.z) && Math.abs((wz(0) - at.z)) < 30) { const x = at.x, z = at.z; marks.add(x, z, yard ? 1.25 : 0.95, this.day); } const d = Math.hypot(at.x - hands.hero.pos.x, at.z - hands.hero.pos.z); hands.eye.jolt(Math.max(0.35, 1.5 - d * 0.06)); if (d < 4.5) hands.hero.play('hurt', 1.4);
    for (const a of this.W.folk.all) if (Math.hypot(a.x - at.x, a.z - at.z) < 40) a.fear = 4;
    if (yard) { this.W.breach(); this.dust(this.yard); for (const k of [0.12, 0.3]) this.later.push({ t: this.t + k, f: () => blast(this.yard.clone().add(V((Math.random() - 0.5) * 2, 0.6, (Math.random() - 0.5) * 2))) }); }
    if (yard) for (const s of this.stones) { const e = s.o.position.clone().sub(this.yard).setY(0), l = e.length() || 1; s.v = e.multiplyScalar((2.4 + 4 / l) / l).setY(3 + Math.abs(s.w.y) * 0.7); s.box.off = true; }
  }
  private gone(t: Thing, where: 'guns' | 'yard' | 'street') { this.W.hands.drop(t); this.two = this.two.filter((q) => q.th !== t); this.went.push(where); this.after = 0; if (!this.two.length) { this.state = 'done'; const h = this.W.hands; h.may = null; h.lock = false; h.marks = h.marks.filter((m) => m.p !== this.guns && m.p !== this.yard); } }
  /** grey smoke behind a shell on its way down, so that you see it come from far off */
  private trail(p: THREE.Vector3, L: number) { const R = () => (Math.random() - 0.5) * 0.3; for (let i = 0; i < 2; i++) this.W.puffs.add({ p: V(p.x + 0.4 + R(), p.y + 0.15 + R(), p.z + R()), v: V(1.5 + R(), 0.5, R()), life: 1.9 + Math.random(), size: 0.22 + L * 0.02, grow: 0.8, drag: 1.4, up: 0.2, col: new THREE.Color(0.17, 0.16, 0.15), a: 0.62 }); this.W.puffs.add({ p: V(p.x + 0.35, p.y + 0.1, p.z), v: V(0.5, 0, 0), life: 0.16, size: 0.4 + L * 0.035, grow: 0.4, drag: 2, up: 0, col: new THREE.Color(5, 2.6, 1), a: 0.9, kind: 1 }); }
  /** the yard goes up: a column of stone dust over the walls, and it rolls down the lane towards you */
  private dust(at: THREE.Vector3) { const R = (k: number) => (Math.random() - 0.5) * 2 * k, P = this.W.puffs; for (let i = 0; i < 26; i++) P.add({ p: V(at.x + R(1.2), at.y + Math.random() * 1.5, at.z + R(1.2)), v: V(R(2.4), 4 + Math.random() * 8, R(2.4)), life: 3 + Math.random() * 2.5, size: 0.9 + Math.random(), grow: 1.8, drag: 1.7, up: 0.3, col: new THREE.Color(0.27, 0.225, 0.18).multiplyScalar(0.6 + Math.random() * 0.6), a: 0.85 }); for (let i = 0; i < 16; i++) P.add({ p: V(at.x + 0.5, at.y + 0.3 + Math.random() * 0.6, at.z + R(1)), v: V(5 + Math.random() * 7, 0.3 + Math.random(), R(1)), life: 1.8 + Math.random() * 1.6, size: 0.6, grow: 1.7, drag: 1.8, up: 0.12, col: new THREE.Color(0.42, 0.37, 0.3), a: 0.5 }); }
  /** before the hands: where a waiting shell hangs */
  before(dt: number) {
    this.t += dt; for (const l of this.later.filter((q) => q.t <= this.t)) { this.later.splice(this.later.indexOf(l), 1); l.f(); } if (this.state === 'done') this.after += dt;
    /* whatever clears the church comes down among their guns, however high you sent it */
    for (const q of [...this.two]) if (q.th.state === 'fly' && q.th.by === 0 && q.th.p.x > wx(LEN - 6) && q.th.p.y > Y + 14) this.at('guns', q.th);
    for (const s of this.stones) if (s.v) { s.v.y -= 9.8 * dt; s.o.position.addScaledVector(s.v, dt); /* the walls keep it in the lane */ s.o.position.x = Math.max(wx(-4.4), s.o.position.x); s.o.position.z = Math.max(wz(LANES.back[1] - 0.5), Math.min(wz(LANES.back[0] + 0.5), s.o.position.z)); s.o.rotation.x += s.w.x * dt; s.o.rotation.z += s.w.z * dt; if (s.o.position.y < Y + 0.2) { s.o.position.y = Y + 0.2; if (s.v.y < -2) { s.v.set(s.v.x * 0.5, -s.v.y * 0.25, s.v.z * 0.5); s.w.multiplyScalar(0.4); } else { s.v = null; s.o.rotation.x = Math.round(s.o.rotation.x / (Math.PI / 2)) * Math.PI / 2; s.o.rotation.z = Math.round(s.o.rotation.z / (Math.PI / 2)) * Math.PI / 2; } } }
    if (!this.carrying) return; const { hands, say, folk } = this.W, you = hands.hero.pos, y = hands.eye.yaw, F = V(Math.sin(y), 0, Math.cos(y)), R = V(-Math.cos(y), 0, Math.sin(y)), c = V(you.x, you.y + 1.3, you.z);
    { const D = V(wx(LEN + 60) - you.x, 0, wz(5) - you.z); this.guns.copy(you).add(D); this.guns.y = you.y + 1.5 + D.length() * Math.tan(Math.max(0.44, Math.min(0.72, Math.atan(20 / Math.max(6, wx(LEN + 3) - you.x)) + 0.1))); }
    for (const q of this.two) { const b = q.th, i = this.two.indexOf(q), side = b.p.clone().sub(c).dot(R) > 0 ? 1 : -1; if (b.state !== 'fly' || b.by === 0) continue; b.o.visible = this.t > q.from; if (!b.o.visible) { b.v.set(0, 0, 0); b.p.copy(high(i)); continue; } const goal = c.clone().addScaledVector(F, 1.95).addScaledVector(R, (this.two.length > 1 ? (i ? 0.8 : -0.8) : side * 0.8)); goal.y += 0.42 + Math.sin(this.t * 1.9 + i * 2) * 0.03; const d = goal.clone().sub(b.p), L = d.length(); if (L > 0.12 && !q.here) { b.p.addScaledVector(d, Math.min(1, Math.min(28, 5 + L * 2.2) * dt / L)); this.trail(b.p, L); } else { if (!q.here) { q.here = true; hands.eye.jolt(0.3); hands.sound('late', 0.6); if (!this.told.has('stop')) { this.told.add('stop'); say('Tap Stop. One in each hand.', 6); } } b.p.lerp(goal, 1 - Math.exp(-dt * 9)); } /* the hands see it coming, but it does not move by itself */ b.v.copy(c).sub(b.p).normalize().multiplyScalar(q.here ? 2.5 : 1e-3); b.hold = b.p.clone(); }
    if (this.state === 'come' && this.two.length === 2 && this.two.every((q) => q.th.state === 'held')) { this.state = 'carry'; hands.lock = false; this.asked = this.t + 1.6; }
    if (this.asked && this.t > this.asked) { this.asked = 0; say('Corin: \u201cSo. Where do they go?\u201d', 5); }
    for (const a of folk.all) if (this.state === 'carry' && Math.hypot(a.x - you.x, a.z - you.z) < 5.5) a.fear = 1.2;
    const b = this.baker; if (this.state === 'carry' && b && !this.told.has('bram') && Math.hypot(b.x - you.x, b.z - you.z) < 5.5) { this.told.add('bram'); say('Bram, in his door: \u201cNot in here.\u201d', 4); }
  }
  private asked = 0; baker: { x: number; z: number } | null = null;
  /** after the hands: a shell does not tumble, it points where you look */
  settle(dt: number) { const y = this.W.hands.eye.yaw; for (const q of this.two) { const b = q.th, o = b.o, aim = b.state === 'held' ? V(Math.sin(y), 0.12, Math.cos(y)) : b.by === 0 ? b.v.clone() : this.W.hands.hero.pos.clone().setY(this.W.hands.hero.pos.y + 1.3).sub(b.p); if (aim.lengthSq() < 1e-8) continue; o.quaternion.slerp(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), aim.normalize()), b.t < 0.05 ? 1 : 1 - Math.exp(-dt * 7)); } }
}
