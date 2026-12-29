import { darkSpots } from './spots';
import * as THREE from 'three';
import { made } from '../next/hearth';
import { seeded } from '../next/cine';
import type { Hero } from './hero';
import { Bram } from './bram';
import { Holding, Round, type Grip } from './fingers';
import FITTED from './loafgrips.json';
/* The loaf after it is yours, handled as people handle bread: taken from the baker with both hands, then in the crook of the right
   arm: on forearm and open hand, leaning on the chest, wrapped in paper; laid on the bed beside you at night. It is always held by something or lies on
   something, never in the air. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), soft = (k: number) => { k = Math.max(0, Math.min(1, k)); return k * k * (3 - 2 * k); };
/** a square of brown paper the loaf stands in: flat under it, pushed up round it, its four corners standing higher; crumpled, so it is made of small flat faces with sharp creases between them */
export function paper() {
  const A = 130, B = 24, R0 = 0.092, HALF = 0.172, R = seeded(23), pt: THREE.Vector3[] = [], c: number[] = [], P: number[] = [], C: number[] = [], k = new THREE.Color(), D = (a: number, b: number) => a + (b - a) * R();
  const pleat = Array.from({ length: 26 }, () => [D(0, 6.283), D(0.04, 0.12), D(0.003, 0.010) * (R() < 0.4 ? -0.5 : 1)]);
  for (let j = 0; j <= B; j++) for (let i = 0; i < A; i++) {
    const a = (i + (j && j < B ? D(-0.42, 0.42) : 0)) / A * 6.2832, edge = Math.min(HALF / Math.max(Math.abs(Math.cos(a - 0.1)), Math.abs(Math.sin(a - 0.1))), 0.210) + 0.006 * Math.sin(a * 13) * Math.sin(a * 5 + 1), s = (j + (j && j < B ? D(-0.3, 0.3) : 0)) / B * edge, /* so far along the paper from the middle */
      up = Math.max(0, s - R0), bend = Math.min(1, up / 0.035), h = up < 0.035 ? 0.0011 + 0.017 * bend * bend : 0.018 + (up - 0.035) * 0.97, free = Math.max(0, h - 0.052); let out = up <= 0 ? s : R0 + 0.034 * Math.sin(bend * 1.5708) + 0.006 * Math.min(1, h / 0.05) + free * 0.13, w = 0;
    for (const [at, wide, deep] of pleat) { let d = Math.abs(a - at) % 6.2832; d = Math.min(d, 6.2832 - d); w += Math.max(0, 1 - d / wide) * deep; } const dent = 0.0035 * Math.sin(a * 11 + s * 70 + 2 * Math.sin(a * 4)) * Math.sin(s * 95 + a * 3); if (up > 0) out += (w + dent) * Math.min(1, up / 0.05) + D(-0.0009, 0.0013) * Math.min(1, up / 0.02);
    pt.push(V(Math.cos(a) * out, h + (up > 0.01 ? D(-0.0008, 0.0008) : 0), Math.sin(a) * out * 0.955)); c.push(D(0.93, 1.06) * (1 - 0.18 * Math.max(0, 1 - w / 0.006) * bend * 0.6) * (j === B ? 1.12 : 1) * (0.50 + 0.62 * Math.min(1, h / 0.055)));
  }
  const tri = (a: number, b: number, d: number) => { for (const q of [a, b, d]) { P.push(pt[q].x, pt[q].y, pt[q].z); k.setRGB(0.30, 0.232, 0.160).multiplyScalar(c[q]).toArray(C, C.length); } };
  for (let j = 0; j < B; j++) for (let i = 0; i < A; i++) { const a = j * A + i, b = j * A + (i + 1) % A, d = a + A, e = b + A; if (R() < 0.5) { tri(a, d, b); tri(b, d, e); } else { tri(a, d, e); tri(a, e, b); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.computeVertexNormals(); /* a little of its own face, more of its neighbours': creases stay sharp, faces are not cut like a stone */
  { const N = g.getAttribute('normal') as THREE.BufferAttribute, sum = new Map<string, THREE.Vector3>(), key = (i: number) => `${P[i * 3].toFixed(5)},${P[i * 3 + 1].toFixed(5)},${P[i * 3 + 2].toFixed(5)}`, v = V(); for (let i = 0; i < N.count; i++) { const q = key(i); if (!sum.has(q)) sum.set(q, V()); sum.get(q)!.add(v.fromBufferAttribute(N, i)); } for (const q of sum.values()) q.normalize(); for (let i = 0; i < N.count; i++) { v.fromBufferAttribute(N, i).lerp(sum.get(key(i))!, 0.72).normalize(); N.setXYZ(i, v.x, v.y, v.z); } }
  const m = new THREE.Mesh(g, made({ vertexColors: true, roughness: 0.94, side: THREE.DoubleSide }, 'kraft2', `float a = n3(p * 60.0), b = n3(p * vec3(700.0, 90.0, 700.0)); diffuseColor.rgb *= 0.88 + 0.14 * a + 0.12 * b; roughnessFactor = 0.93;`, 'n3(p * 260.0) * 0.0004', 1)); m.castShadow = true; m.name = 'paper'; return m;
}
export class Bread {
  /** seconds since he began to hand it over; < 0 = nobody is handing anything over */ t = -1; private from = V(); private mid = V(); private done: (() => void) | null = null; private got = false; private onGot: (() => void) | null = null;
  constructor(private hero: Hero, private bram: Bram, private scene: THREE.Object3D) { }
  get busy() { return this.t >= 0; }
  /** seconds he has been walking up to the counter */ private near = 0;
  take(got: () => void) { this.t = this.near = this.bow = 0; this.got = false; this.onGot = got; return new Promise<void>((r) => { this.done = r; }); }
  /** where he has to stand for it, while he is still on his way there */
  /** the way round counter and crates, wherever in the shop he stands */ route: ((x: number, z: number) => { x: number; z: number }[] | null) | null = null; private walks: { x: number; z: number }[] | null = null; private long = 1.6;
  way(): [number, number] | null {
    if (this.t !== 0) { this.walks = null; return null; } const [x, z] = this.bram.stand, p = this.hero.pos;
    if (!this.walks) { this.walks = (Math.hypot(x - p.x, z - p.z) > 0.6 && this.route?.(x, z)?.slice(1)) || [{ x, z }]; let l = 0, a: { x: number; z: number } = p; for (const q of this.walks) { l += Math.hypot(q.x - a.x, q.z - a.z); a = q; } this.long = 1.6 + l * 1.4; }
    if (this.near > this.long) return null; while (this.walks.length > 1 && Math.hypot(this.walks[0].x - p.x, this.walks[0].z - p.z) < 0.22) this.walks.shift(); const q = this.walks[0], dx = q.x - p.x, dz = q.z - p.z; return Math.hypot(dx, dz) < 0.05 ? null : [dx, dz]; }
  /** how far he bows for it, rad */ private bow = 0; private fromQ = new THREE.Quaternion(); private grips: { r: Grip[]; l: Grip[] } | null = null; private jobs: (() => void | Generator<void, void>)[] | null = null; private turn = 0; private going: Generator<void, void> | null = null;
  /** The fitted hands as a list to keep: working them out took half a second of a phone's time while he walked. After a change of the hands or of the loaf: open the page with ?fit and run lab/footwalk/fitloaf.cjs, which writes loafgrips.json anew */
  kept() { const G = this.grips, B = this.bram.grips; return G && B && this.night ? [...G.r, ...G.l, B.l, B.r, this.night].map((g) => ({ p: g.p.toArray(), q: g.q.toArray(), into: g.into.toArray(), f: [...g.f].map(([o, q]) => [o.name, ...q.toArray()]) })) : null; }
  private known() {
    const L = FITTED as unknown as { p: number[]; q: number[]; into: number[]; f: [string, number, number, number, number][] }[]; if (L.length !== 11 || /[?&]fit\b/.test(location.search)) return false; const names = (root: THREE.Object3D) => { const m = new Map<string, THREE.Object3D>(); root.traverse((o) => { if ((o as THREE.Bone).isBone && !m.has(o.name)) m.set(o.name, o); }); return m; }, H = names(this.hero.o), W = names(this.bram.man);
    const all: Grip[] = []; for (let i = 0; i < L.length; i++) { const g = L[i], N = i === 8 || i === 9 ? W : H, f = new Map<THREE.Object3D, THREE.Quaternion>(); for (const [n, x, y, z, w] of g.f) { const o = N.get(n); if (!o) return false; f.set(o, new THREE.Quaternion(x, y, z, w)); } all.push({ p: V(...g.p), q: new THREE.Quaternion(...(g.q as [number, number, number, number])), into: V(...g.into), f }); }
    this.night = all[10]; this.bram.grips = { l: all[8], r: all[9] }; this.hero.grips = { r: all[2], l: all[7] }; this.grips = { r: all.slice(0, 3), l: all.slice(3, 8) }; return true;
  }
  /** every hand is fitted to the loaf once, a little of it in each picture after all is loaded; `all` = the rest of it now */
  fit(all = false) {
    if (this.grips) return; const me = this; if (!this.jobs) {
      const m = this.bram.mine, B = this.bram, hero = [this.hero.palmskin('r'), this.hero.palmskin('l')], his = [B.grasp('l'), B.grasp('r')], p = m?.getObjectByName('paper') as THREE.Mesh | undefined; if (!p || !hero[0] || !hero[1] || !his[0] || !his[1]) return; if (this.known()) return;
      const C = V(0, 0.055, 0), r: Grip[] = [], l: Grip[] = [], b: Grip[] = []; let o: Round; /* `s` = the side of the loaf towards him, `x` = the side of that hand, a = how far round, rad */ const side = (s: number, x: number, a: number, y: number, up: number) => [V(x * Math.sin(a), (y - C.y) / 0.125, s * Math.cos(a)), V(x * Math.cos(a) * 0.8, up, -s * Math.sin(a) * 0.8)] as const;
      this.jobs = [() => { o = new Round(m, [m, p], C); }, ...[0, 1].map((i) => function* () { const [u, d] = side(1, i ? 1 : -1, i ? 1.08 : 1.3, 0.053, i ? -0.1 : -0.25); b.push(yield* his[i]!.steps(o, u, d, true)); }), ...[0, 1, 2].map((i) => function* () { const k = i / 2; r.push(yield* hero[0]!.steps(o, V(-0.015, 0, -0.072).lerp(V(-0.065, 0, -0.024), k).sub(C), V(0.3, 0, 1).normalize().lerp(V(1, 0, 0.45).normalize(), k), true)); }), ...[0, 1, 2, 3, 4].map((i) => function* () { const k = i / 4, [u, d] = side(-1, 1, 0.42 + 1.5 * k, 0.075 - 0.022 * k, 0.1 - 0.05 * k); l.push(yield* hero[1]!.steps(o, u, d, true)); }), function* (this: void) { /* asleep: his left hand lies on top of it. The way of the fingers is given in the room, the loaf lies turned */ const T = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), -Bread.TURN); me.night = yield* hero[1]!.steps(o, Bread.ON.clone().applyQuaternion(T), Bread.ALONG.clone().applyQuaternion(T), true); }, () => { /* on its way round, every finger goes from how it lay to how it will lie */ for (const i of [1, 2, 3]) for (const [q, a] of l[0].f) l[i].f.set(q, a.clone().slerp(l[4].f.get(q)!, i / 4)); B.grips = { l: b[0], r: b[1] }; this.hero.grips = { r: r[2], l: l[4] }; this.grips = { r, l }; }];
    }
    do { this.going ??= this.jobs.shift()?.() || null; if (this.going?.next().done) this.going = null; } while (all && (this.going || this.jobs.length)); if (!this.going && !this.jobs.length) this.jobs = null;
  }
  /** how the loaf lies on the bed; where on it his hand lies and where its fingers point, in the room */ static TURN = 0.7; static ON = V(0.3, 1, -0.2); static ALONG = V(-1, 0, 0.08); /** his hand on it while he sleeps */ night: Grip | null = null;
  private at(out: THREE.Vector3) { return out.copy(this.hero.bread.p); }
  /** in the crook of his arm: the flat side on forearm and palm, its rim against his chest */
  private tucked(m: THREE.Object3D, p: THREE.Vector3, k: number) { m.quaternion.setFromAxisAngle(V(0, 1, 0), this.hero.yaw).slerp(this.hero.bread.q, k); m.position.copy(p); }
  private lies: THREE.Group | null = null;
  /** after everybody is posed. `bed` = the place on the quilt while you sleep; `seen` = he is in the picture */
  /** shots fall: nothing is prepared now */ wait = false;
  update(dt: number, mine: boolean, bed: THREE.Vector3 | null, seen: boolean) {
    const h = this.hero, m = this.bram.mine; if (!this.grips && (this.t >= 0 || !this.wait && ++this.turn % (h.speed > 0.1 ? 8 : 3) === 0)) this.fit(this.t >= 0);
    if (this.t >= 0) {
      if (this.way()) { this.near += dt; return; } if (this.t === 0) { /* he comes to his counter first, and puts the cloth down */ if (!this.bram.ready(dt)) return; this.bram.give(); } this.t += dt * (this.got ? 1 : this.bram.pace); const t0 = Bram.RELEASE - 0.12, u = this.t - t0;
      const G = this.grips; h.given = !!G; /* he bows towards it, just as far as his arms need, and is upright again with it */ if (G && !this.got && u > -0.85) { m.updateWorldMatrix(true, false); const lack = Math.max(h.lack(1, G.r[0], m.matrixWorld), h.lack(0, G.l[0], m.matrixWorld)); this.bow = Math.max(0, Math.min(0.62, this.bow + Math.max(-dt * 0.5, Math.min(dt * 1.1, (lack + 0.014) * 1.6)))); } h.heave = this.bow * (1 - soft((u - 0.15) / 0.7));
      if (!this.got) { /* the right hand goes under it, the left to its side, while the baker still holds it */ const k = soft((u + 0.75) / 0.6), kf = soft((u + 0.7) / 0.35); if (G) { m.updateWorldMatrix(true, false); h.clasp(1, G.r[0], m.matrixWorld, k, 0.06 * (1 - soft((u + 0.3) / 0.3)), kf); h.clasp(0, G.l[0], m.matrixWorld, k, 0.06 * (1 - soft((u + 0.3) / 0.3)), kf); } if (u >= 0.12) { this.got = true; this.t = t0; m.getWorldPosition(this.from); this.scene.attach(m); this.fromQ.copy(m.quaternion); this.onGot?.(); } }
      else { /* he draws it to him, and lets it down into the crook of his arm; both hands stay on it */ const c = V(0.02, 1.1, 0.33).applyAxisAngle(V(0, 1, 0), h.yaw).add(h.pos), a = soft((u - 0.12) / 0.6), b = soft((u - 0.7) / 0.65); h.tuck = b; this.mid.lerpVectors(this.from, c, a); this.tucked(m, this.mid.lerp(this.at(V()), b), b); m.quaternion.copy(this.fromQ.clone().slerp(m.quaternion, a)); m.updateMatrixWorld(true); if (G) { h.clasp(1, Holding.between(G.r, b), m.matrixWorld, 1); /* his left hand goes round to the side while there is still room between him and it */ h.clasp(0, Holding.between(G.l, soft((u - 0.22) / 0.5)), m.matrixWorld, 1); } m.visible = seen; if (u > 1.45) { this.t = -1; h.heave = 0; h.keeps(); this.done?.(); } }
      return;
    }
    h.tuck = mine && !bed ? 1 : 0; if (this.lies) this.lies.visible = false; if (!mine) return; if (m.parent !== this.scene) this.scene.attach(m);
    if (!this.lies) { this.lies = darkSpots(2); this.scene.add(this.lies); } this.lies.visible = !!bed; if (bed) { /* it is dark under it */ this.lies.children.forEach((d, i) => { d.position.set(bed.x, bed.y + 0.008, bed.z); d.scale.set([0.8, 0.62][i], 1, [0.76, 0.6][i]); }); m.position.copy(bed);  m.quaternion.setFromAxisAngle(V(0, 1, 0), Bread.TURN); m.visible = true; } else { m.visible = seen; this.tucked(m, this.at(V()), 1); }
  }
}
