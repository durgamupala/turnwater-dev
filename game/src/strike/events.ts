import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { ss, V } from '../proof/common';
import type { Card } from '../proof/fx';
import { AIR, burst, DROP, earth, LANDS, type End, rolling, rollAt, type Second } from './throws';

/** where the hull parts, along the ship's own length (its nose is at +50), and when the tale ends */
export const CUT = 22, TOLD = 60;
/** story time after the blow at which the falling nose hangs over you */
export const OVER = 2.55;
export const NOISE3 = ' float h3(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); } float nz(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y), mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); } ';
const R0 = (i: number) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
/** the hull's radius along its length, read off the model */
const radius = (x: number) => { const T = [[0, 11.4], [6, 11.1], [12, 10.6], [18, 9.8], [24, 9], [30, 7.7], [36, 6.4], [42, 4.4]]; for (let i = 1; i < T.length; i++) if (x < T[i][0]) return T[i - 1][1] + (T[i][1] - T[i - 1][1]) * (x - T[i - 1][0]) / 6; return 3; };

/** what the skin was stretched over: hoops and long girders, sticking out of the break and bent by it */
export function ribs(side: number) {
  const L: THREE.BufferGeometry[] = [], bar = (a: THREE.Vector3, b: THREE.Vector3, w: number) => { const d = b.clone().sub(a), g = new THREE.BoxGeometry(w, w, d.length()); g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), d.normalize())); const m = a.clone().lerp(b, .5); g.translate(m.x, m.y, m.z); L.push(g); };
  for (let k = 0; k < 22; k++) { const an = k / 22 * Math.PI * 2, out = 1 + 7 * R0(k + side * 40 + 50), bend = (R0(k * 3 + side) - .6) * 2.6; let p: THREE.Vector3 | null = null; for (let s = 0; s <= 6; s++) { const x = CUT + side * (9 - (9 + out) * s / 6), past = Math.max(0, (CUT - x) * side), r = radius(x) * .965 + bend * past * past * .06, q = V(x, Math.cos(an + past * .02 * bend) * r, Math.sin(an + past * .02 * bend) * r); if (p) bar(p, q, .34); p = q; } }
  for (const x of [CUT + side * 8, CUT + side * 4, CUT + side * .5, CUT - side * 2.6]) { const past = (CUT - x) * side > 0, n = 30, r = radius(x) * .95; for (let k = 0; k < n; k++) { if (past && R0(k + side * 9 + 70) < .45) continue; const a = k / n * Math.PI * 2, b = (k + 1) / n * Math.PI * 2; bar(V(x, Math.cos(a) * r, Math.sin(a) * r), V(x, Math.cos(b) * r, Math.sin(b) * r), .5); } }
  const g = mergeGeometries(L)!; g.computeBoundingSphere(); return g;
}

type Mark = { p: THREE.Vector3; t: number; r: number };
type Free = { t0: number; m0: THREE.Matrix4; v: THREE.Vector3; w: THREE.Vector3; end: number };
const G = 13, M4 = () => new THREE.Matrix4(), rotAbout = (m: THREE.Matrix4, c: THREE.Vector3, q: THREE.Quaternion) => m.premultiply(M4().makeTranslation(-c.x, -c.y, -c.z)).premultiply(M4().makeRotationFromQuaternion(q)).premultiply(M4().makeTranslation(c.x, c.y, c.z));

export class Events {
  /** story time at which you stopped the nose, and at which you threw it back */ caught = 1e9; hurl = 1e9; /** where you threw it */ end: End = 'gate'; /** 0 to 1: how far the stopped nose has been lifted clear of the view, and how long it has hung */ lift = 0; hung = 0; gate = V(-8, 9, -222); second!: Second; marks: Mark[] = []; private free: Free[] = []; private pop: Free[] = []; private q0 = new THREE.Quaternion(); private q1 = new THREE.Quaternion(); private c0: THREE.Vector3; private mid = V(35, 0, 0);
  ground: (x: number, z: number) => number;
  constructor(private carAt: (i: number, t: number) => THREE.Matrix4, private shipM: THREE.Matrix4, men: THREE.Vector3[], private TI: number) {
    const ground = this.ground = (x: number, z: number) => { let b = 1e9, y = 0; for (const m of men) { const d = (m.x - x) ** 2 + (m.z - z) ** 2; if (d < b) { b = d; y = m.y; } } return y; };
    // the wagons let go one after another and come down among the men
    ([[5, -58, 1.45, .10], [15, -74, 1.75, .20], [-24, -88, 1.5, .28], [-28, -108, 1.0, .34]] as const).forEach(([x, z, T, w], i) => { const t0 = TI + w, m0 = carAt(i + 1, t0), p = V().setFromMatrixPosition(m0), e = V(x, ground(x, z) + 1.2, z); this.free[i + 1] = { t0, m0, v: V((e.x - p.x) / T, (e.y - p.y) / T + .5 * G * T, (e.z - p.z) / T), w: V(1.3 + i * .5, (i % 2 ? 1 : -1) * .9, (i % 2 ? -1 : 1) * 1.1), end: t0 + T }; this.marks.push({ p: e.setY(e.y - 1.2), t: t0 + T, r: 11 - i }); });
    // the engine, in two, out over the top of the hull
    const s = 1.75, up = V(23, 8, 1).applyMatrix4(shipM); [[-9, 27, 9, 0], [5, 21, 6, .05]].forEach(([x, y, z, w], i) => { const d = V(x, y, z).normalize(), side = V(1, 0, .3).cross(d).normalize(); this.pop.push({ t0: TI + .15 + w, m0: M4().makeBasis(side.clone().multiplyScalar(s), d.clone().cross(side).multiplyScalar(s), d.clone().multiplyScalar(s)).setPosition(up.clone().add(V(i * 3, 0, 0))), v: V(x, y, z), w: V(i ? 2.2 : -1.5, .5, i ? 1.4 : -.9), end: TI + 9 }); });
    this.shipM.decompose(V(), this.q0, V()); const d = V(-.20, -.50, .84).normalize(), z = d.clone().cross(V(.25, 1, 0)).normalize(); this.q1.setFromRotationMatrix(M4().makeBasis(d, z.clone().cross(d), z)); this.c0 = this.mid.clone().applyMatrix4(shipM);
  }
  private fly(f: Free, t: number) { const a = Math.min(t, f.end) - f.t0, c = V().setFromMatrixPosition(f.m0), m = f.m0.clone(); rotAbout(m, c, new THREE.Quaternion().setFromAxisAngle(f.w.clone().normalize(), f.w.length() * a)); return m.premultiply(M4().makeTranslation(f.v.x * a, f.v.y * a - .5 * G * a * a, f.v.z * a)); }
  car(i: number, t: number) { const f = this.free[i]; return f && t > f.t0 ? this.fly(f, t) : this.carAt(i, t); }
  /** torn engine piece i at t; false while it is still inside */
  out(i: number, t: number, m: THREE.Matrix4) { const f = this.pop[i % 2]; if (t < f.t0) return false; m.copy(this.fly(f, t)); return m.elements[13] > -4; }
  /** the shove of the blow, shared by both halves */
  private knock(a: number) { const e = 1 - Math.exp(-a * 14), o = Math.exp(-a * 1.7); return V(3.6 * e * o + .6 * e, 6.2 * e * o, -4.6 * e * o); }
  ship(t: number) { const a = Math.max(0, t - this.TI), m = this.shipM.clone().premultiply(M4().makeTranslation((t - 1.6) * -.5, 0, (t - 1.6) * .4)); if (!a) return m; const k = this.knock(a), e = a * a / (a + .55), c = V().setFromMatrixPosition(m); rotAbout(m, c, new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1).transformDirection(this.shipM), -.20 * e - .10 * Math.sin(a * 7) * Math.exp(-a * 1.8))); return m.premultiply(M4().makeTranslation(k.x + 2.2 * e, k.y - 3.4 * e, k.z - 1.5 * e)); }
  /** the nose half: thrown up, hangs a moment, then comes down on you, broken end behind it */
  nose(t: number): THREE.Matrix4 { return t > this.hurl ? this.thrown(t) : t > this.caught ? this.held() : this.falling(t); }
  /** seconds since it struck what you threw it at; below zero it is still on its way */
  since(t: number) { return t - this.hurl - AIR[this.end]; }
  /** the same for their gate, which also goes when the airship comes down on it */
  atGate(t: number) { return this.end === 'gate' ? this.since(t) : this.end === 'ship' ? this.since(t) - DROP : -1; }
  /** is there still a nose to draw: it goes up with the gate and the airship, but lies there after the line and the miss */
  gone(t: number) { return this.since(t) > 0 && (this.end === 'gate' || this.end === 'ship'); }
  /** stopped: hangs where you caught it, then goes up and back out of the way while you choose */
  private held() {
    const m = this.falling(this.caught), k = this.lift; if (k <= 0) return m; const p = V(), q = new THREE.Quaternion(), s = V(); m.decompose(p, q, s); const c = this.mid.clone().applyMatrix4(m), d = V(-.62, -.22, .75).normalize(), z = d.clone().cross(V(.2, 1, 0)).normalize(), q1 = new THREE.Quaternion().setFromRotationMatrix(M4().makeBasis(d, z.clone().cross(d), z)); q.slerp(q1, k); c.lerp(V(19 + .6 * Math.sin(this.hung * 1.1), 52 + 1.3 * Math.sin(this.hung * 1.7), -74), k);
    return M4().makeRotationFromQuaternion(q).multiply(M4().makeTranslation(-this.mid.x, 0, 0)).premultiply(M4().makeTranslation(c.x, c.y, c.z));
  }
  private thrown(t: number) {
    const m = this.held(), g = this.since(t), u = Math.min(1, (t - this.hurl) / AIR[this.end]), k = u * u * .6 + u * .4, c = this.mid.clone().applyMatrix4(m);
    if (this.end === 'line') { const e = rolling(g, this.mid, this.ground); if (g >= 0) return e; const p = V(), p1 = V(), q = new THREE.Quaternion(), q1 = new THREE.Quaternion(), s = V(); m.decompose(p, q, s); e.decompose(p1, q1, s); q.slerp(q1, k); const to = c.clone().lerp(this.mid.clone().applyMatrix4(e), k); to.y += 9 * Math.sin(k * Math.PI) * (1 - k); return M4().makeRotationFromQuaternion(q).multiply(M4().makeTranslation(-this.mid.x, 0, 0)).premultiply(M4().makeTranslation(to.x, to.y, to.z)); }
    const aim = this.aim(), to = c.clone().lerp(aim, k); to.y += (this.end === 'ship' ? 10 : this.end === 'miss' ? 26 : 14) * Math.sin(k * Math.PI) * (1 - k * .4); rotAbout(m, c, new THREE.Quaternion().setFromAxisAngle(V(1, .25, .1).normalize(), (this.end === 'miss' ? -3.4 : -5.2) * k)); return m.premultiply(M4().makeTranslation(to.x - c.x, to.y - c.y, to.z - c.z));
  }
  /** where the thrown nose strikes */
  aim() { return this.end === 'gate' ? V(-8, 15, -207) : this.end === 'ship' ? this.second.at() : this.end === 'line' ? rollAt(0, this.ground) : V(-20, this.ground(-20, -128) + 5, -128); }
  private falling(t: number): THREE.Matrix4 {
    const a = Math.max(0, t - this.TI); const base = this.shipM.clone().premultiply(M4().makeTranslation((t - 1.6) * -.5, 0, (t - 1.6) * .4)); const k = this.knock(a), u = Math.max(0, a - .12) / (OVER - .12), h = Math.pow(u, 1.25), q = this.q0.clone().slerp(this.q1, Math.min(1.15, ss(0, 1.15, u) * 1.06)); if (!a) return base;
    const c = this.c0.clone().add(k), part = 1 - Math.exp(-a * 3.2); c.x -= 7.5 * part * Math.exp(-u * .9); c.y += 2.6 * part * Math.exp(-u); c.z += 4 * part * Math.exp(-u); c.x += (1.2 - this.c0.x) * h - .35 * (this.TI - 1.6); c.z += (-25 - this.c0.z) * h; c.y += 5 * u - (this.c0.y + 5 - 17) * Math.pow(u, 1.9); return M4().makeRotationFromQuaternion(q).multiply(M4().makeTranslation(-this.mid.x, 0, 0)).premultiply(M4().makeTranslation(c.x, c.y, c.z)); }
  /** a point on the torn rim of one half */
  edge(an: number, nose: number, t: number) { const r = radius(CUT) * .9; return V(CUT + (nose ? 1 : -1), Math.cos(an) * r, Math.sin(an) * r).applyMatrix4(nose ? this.nose(t) : this.ship(t)); }

  /** flames that stand on the wreck and on whatever came down */
  flames(t: number, put: (p: THREE.Vector3, w: number, h: number, seed: number, a: number) => void) {
    const a = t - this.TI; if (a < .12) return; const up = ss(.12, .7, a);
    const gt = this.end === 'gate' ? this.atGate(t) : -1, up1 = ss(.2, 1.2, gt); if (gt > .2) for (let i = 0; i < 8; i++) put(this.gate.clone().add(V((R0(i + 20) - .5) * 44, -8 + 13 * R0(i + 40) * R0(i + 41), 2 + 9 * R0(i + 60))), (2 + 3 * R0(i + 80)) * up1, (4 + 11 * R0(i + 90) * R0(i + 91) + 3) * up1, i + 90, 1);
    const g0 = this.since(t); if (this.end === 'ship' && g0 > .1) for (const h of [0, 1]) for (let i = 0; i < 6; i++) { const an = i / 6 * 6.28; put(V(CUT + (h ? 1 : -1) * (1 + 6 * R0(i + 7)), Math.cos(an) * 7, Math.sin(an) * 7).applyMatrix4(this.second.half(h, g0)), 3.2 * ss(.1, .4, g0), (7 + 6 * R0(i + h * 9)) * ss(.1, .4, g0), i + h * 8 + 120, 1); }
    for (const nose of this.gone(t) ? [0] : [0, 1]) for (let i = 0; i < 11; i++) { const an = (i / 11) * Math.PI * 2 + nose, top = Math.cos(an), r = radius(CUT) * (.62 + .36 * R0(i + 5)), p = V(CUT + (nose ? 1 : -1) * (1 + 5 * R0(i + nose * 17)), top * r, Math.sin(an) * r).applyMatrix4(nose ? this.nose(t) : this.ship(t)), k = .7 + .6 * R0(i * 3 + nose); put(p, 3.4 * k * up, (6.5 + 5.5 * Math.max(0, top)) * k * up, i + nose * 20, 1); }
    this.marks.forEach((m, i) => { const b = t - m.t; if (b > .08) for (let n = 0; n < 3; n++) put(m.p.clone().add(V((n - 1) * 2.4, .4, 2 + n % 2)), 2.2 * ss(0, .4, b), (n === 1 ? 7.5 : 5) * ss(0, .4, b), i * 5 + n + 50, 1); });
    for (const [f, z, s] of [[this.pop[0], -4, 60], [this.pop[1], -4, 61], [this.free[1], -4, 62], [this.free[2], -4, 63]] as const) if (f && t > f.t0 && t < f.end) put(V(0, 1.6, z).applyMatrix4(this.fly(f, t)), 2.6, 5.5, s, 1);
  }
  clouds(t: number, L: Card[], hit: THREE.Vector3, rn: (i: number) => number) {
    const a = t - this.TI; if (a <= 0) return; const SOOT = [.085, .08, .08] as const;
    // the blow: a hard white heart, then arms of fire flung out along the tear, not a ball
    if (a < .8) for (let i = 0; i < 16; i++) { const b = a - (i % 4) * .02; if (b <= 0) continue; const an = i * 2.4, q = Math.sqrt((i + .5) / 16), e = 1 - Math.exp(-b * 15); L.push({ fire: true, p: hit.clone().add(V(Math.cos(an) * q * 6 * e, Math.sin(an) * q * 5 * e + 4 * b, 3 + rn(i * 3 + 90) * 3 * e)), s: (1.8 + 3.6 * e) * (1 + .5 * rn(i * 3 + 91)), f: 9 + b * 52, glow: 3 + 6 * Math.exp(-b * 5), a: ss(0, .02, b) * ss(.5, .16, b), tint: SOOT, flip: i % 2 ? 1 : -1, rot: rn(i * 3 + 92) * 1.4, under: 2 }); }
    if (a < 1.5) for (let j = 0; j < 9; j++) { const an = j * .698 + rn(j + 700) * .6, sp = 40 + 34 * rn(j + 710), v = V(Math.cos(an) * sp, Math.sin(an) * sp + 7, 6 + 9 * rn(j + 720)); for (let n = 0; n < 6; n++) { const b = a - n * .034; if (b <= 0) continue; const e = (1 - Math.exp(-b * 2.2)) / 2.2; L.push({ fire: true, p: hit.clone().addScaledVector(v, e).add(V(0, -4 * b * b, 2)), s: (.8 + .33 * n + 1.7 * e) * (1 + .3 * rn(j * 5 + n)), f: 13 + b * 34 + n * 2, glow: 11 * Math.exp(-b * 1.2), a: ss(0, .05, b) * ss(.62, .25, b), tint: SOOT, flip: n % 2 ? 1 : -1, rot: an + rn(n + j) }); } }
    if (a > .05 && a < 1.9) for (let i = 0; i < 13; i++) { const b = a - .05 - (i % 5) * .03, e = 1 - Math.exp(-b * 6); if (b > 0) L.push({ p: hit.clone().add(V(rn(i * 6 + 900) * 9 * e, rn(i * 6 + 901) * 6 * e + 7 * b, -1 + rn(i * 6 + 902) * 5)), s: (2.5 + 5.5 * e) * (1 + .35 * rn(i + 905)), f: 7 + b * 9, a: .85 * ss(0, .1, b) * ss(1.8, .7, b), tint: SOOT, flip: i % 2 ? 1 : -1, rot: rn(i + 910), under: 6 * Math.exp(-b * 3) }); }
    // where the engine came out: the skin goes up with it
    const o = a - .14, exit = V(23, 9, 1).applyMatrix4(this.shipM); if (o > 0 && o < .8) for (let i = 0; i < 9; i++) { const e = 1 - Math.exp(-o * 9); L.push({ fire: true, p: exit.clone().add(V(rn(i * 4 + 800) * 7 * e, (3 + 11 * Math.abs(rn(i * 4 + 801))) * e, 2)), s: (1.4 + 3 * e) * (1 + .4 * rn(i + 805)), f: 9 + o * 46, glow: 3 + 8 * Math.exp(-o * 4), a: ss(0, .03, o) * ss(.75, .3, o), tint: SOOT, flip: i % 2 ? 1 : -1, rot: rn(i + 810) }); }
    // the gate: a short white heart, then fire rolling up into black, over a low wall of thrown earth
    const gs = this.atGate(t), g = this.end === 'gate' ? gs : -1; if (this.end === 'ship' && gs > 0) { burst(L, V(-25, 46, -204), gs, 17, rn, 20, 14); burst(L, LANDS.clone().add(V(0, 4, 6)), gs, 12, rn, 33, 12); earth(L, LANDS, gs, 24, rn, 9, 10); }
    if (g > 0) { for (let i = 0; i < 24; i++) { const an = i * 2.4, q = Math.sqrt((i + .5) / 24), e = 1 - Math.exp(-g * 6), b = g - (i % 6) * .035; if (b > 0) L.push({ fire: true, p: this.gate.clone().add(V(Math.cos(an) * q * 30 * e, 2 + Math.abs(Math.sin(an)) * q * 40 * e + 16 * b, 14 + rn(i + 820) * 8)), s: (4 + 9 * e) * (1 + .6 * rn(i + 830)), f: 12 + b * 46, glow: 1.2 + 9 * Math.exp(-b * 6), a: ss(0, .02, b) * ss(.55, .18, b), tint: SOOT, flip: i % 2 ? 1 : -1, rot: rn(i + 840) * 1.5, under: 2 }); }
      for (let i = 0; i < 20; i++) { const b = g - .30 - i * .05; if (b > 0) L.push({ p: this.gate.clone().add(V(rn(i + 850) * 27, 8 + 19 * b + rn(i + 860) * 9, 8)), s: 8 + 13 * (1 - Math.exp(-b)), f: 8 + b * 5, a: .5 * ss(0, .2, b) * ss(2.2, .9, b), tint: SOOT, flip: i % 2 ? 1 : -1, rot: rn(i + 870), under: 5 * Math.exp(-b * 2) }); }
      earth(L, V(-8, 0, -204), g, 40, rn, 7, 12); }
    // the other ends
    const g0 = this.since(t); if (g0 > 0) {
      if (this.end === 'ship') { burst(L, this.second.at().add(V(0, 0, 8)), g0, 21, rn, 40, 18); for (const h of [0, 1]) { const A = (te: number, k: number) => V(CUT + (h ? 2 : -2), rn(k * 5 + h) * 6, rn(k * 5 + h + 1) * 6).applyMatrix4(this.second.half(h, te - this.hurl - AIR.ship)); for (let k = Math.floor(t / .07), n = 0; n < 14; n++, k--) { const te = k * .07, b = t - te; if (te < this.hurl + AIR.ship) break; L.push(n < 6 ? { fire: true, p: A(te, k).add(V(0, b * 10, 1)), s: (3 + 5 * b) * (1 + .4 * rn(k * 7 + h)), f: 20 + b * 40, glow: 5, a: .8 * ss(.5, .2, b) * ss(0, .06, b), tint: SOOT, flip: k % 2 ? 1 : -1, rot: rn(k * 7 + 3) } : { p: A(te, k).add(V(rn(k * 9) * 5 * b, 7 * b, -3)), s: (4 + 11 * b) * (1 + .3 * rn(k * 9 + 1)), f: 8 + b * 10, a: .8 * ss(1.0, .5, b), tint: SOOT, flip: k % 2 ? 1 : -1, rot: rn(k * 9 + 2), rim: .4, under: 2 * Math.exp(-b * 3) }); } } }
      if (this.end === 'line') { burst(L, this.aim().add(V(0, 5, 3)), g0, 12, rn, 60, 12); earth(L, this.aim(), g0, 17, rn, 3, 10); for (let k = Math.floor(t / .13), n = 0; n < 15; n++, k--) { const te = k * .13, b = t - te, q = this.since(te); if (q < .1) break; const w = Math.exp(-q * 1.15); if (w < .1) continue; L.push({ p: rollAt(q, this.ground).add(V(rn(k * 3) * 6, 1.5 + 5 * b, 5 + rn(k * 3 + 1) * 3)), s: (2 + 4.5 * (1 - Math.exp(-b * 2))) * (.6 + .6 * w), f: 7 + b * 8, a: .5 * w ** .5 * ss(1.9, .7, b) * ss(0, .06, b), tint: [.36, .29, .22], flip: k % 2 ? 1 : -1, rot: rn(k * 3 + 2), under: 2.5 * Math.exp(-b * 3) }); } }
      if (this.end === 'miss') { burst(L, this.aim(), g0, 15, rn, 80, 12); earth(L, this.aim().setY(0), g0, 22, rn, 5, 10); }
    }
    // both broken ends burn: flames that stream off the moving wreck, black smoke left hanging behind them
    for (const nose of this.gone(t) ? [0] : [0, 1]) { if (a < .1) continue; const A = (te: number, i: number, d: number) => { const an = rn(i * 5 + nose * 31) * 3.14, r = radius(CUT) * (.2 + .7 * Math.abs(rn(i * 5 + 1 + nose))); return V(CUT + (nose ? 1 : -1) * d, Math.cos(an) * r + 1.5, Math.sin(an) * r).applyMatrix4(nose ? this.nose(te) : this.ship(te)); };
      const st = .035; for (let k = Math.floor(t / st), n = 0; n < 20; n++, k--) { const te = k * st, b = t - te; if (te < this.TI + .08) break; L.push({ fire: true, p: A(te, k, 2 + 2 * rn(k)).add(V(rn(k * 7) * b * 3, b * 13, 0)), s: (2.3 + 1.2 * b) * (1 + .5 * rn(k * 7 + 1)), f: 27 + b * 34, glow: 6, a: .5 * ss(.66, .25, b) * ss(0, .08, b), tint: SOOT, flip: rn(k * 7 + 2) > 0 ? 1 : -1, rot: rn(k * 7 + 3) * .8 }); }
      const sm = .16; for (let k = Math.floor(t / sm), n = 0; n < 12; n++, k--) { const te = k * sm, b = t - te; if (te < this.TI + .12) break; const g = 1 - Math.exp(-b * .9); L.push({ p: A(te, k * 3, 0).add(V(rn(k * 9) * 5 * g + 2 * b, 6 * b + 7 * g, -3 * b - 2)), s: (3.2 + 13 * g) * (1 + .25 * rn(k * 9 + 1)), f: 9 + b * 6, a: (nose && this.since(te) > -.3 ? .4 : .92) * ss(2.1, 1.1, b) * ss(0, .15, b), tint: SOOT, flip: k % 2 ? 1 : -1, rot: rn(k * 9 + 2), rim: .55, under: 3.4 * Math.exp(-b * 2.4) }); } }
    // whatever is in the air drags fire and soot after it
    const trail = (f: Free, z: number, n0: number, off: number) => { for (let n = 0; n < n0; n++) { const b = n * .06 + (t % .06), te = t - b; if (te < f.t0 || te > f.end) continue; const p = V(0, 1.5, z).applyMatrix4(this.fly(f, te)).add(V(rn(n + off) * b, b * 3, 0)), hot = b < .3; L.push(hot ? { fire: true, p, s: 1.6 + b * 6, f: 12 + b * 60, glow: 12, a: ss(.34, .2, b), tint: SOOT, flip: n % 2 ? 1 : -1, rot: rn(n + off + 3) } : { p, s: 1.6 + b * 5, f: 9 + b * 9, a: .8 * ss(n0 * .06, .3, b), tint: SOOT, flip: n % 2 ? 1 : -1, rot: rn(n + off + 3), under: 1 }); } };
    this.pop.forEach((f, i) => trail(f, -5, 13, i * 20)); for (let i = 1; i < 5; i++) if (this.free[i]) trail(this.free[i], -3, 8, 60 + i * 20);
    // each wagon that lands: a hard burst, earth thrown up, and it goes on burning there
    this.marks.forEach((m, i) => { const b = t - m.t; if (b <= 0) return; const e = 1 - Math.exp(-b * 5); for (let n = 0; n < 6; n++) L.push({ fire: true, p: m.p.clone().add(V(rn(i * 9 + n) * 5 * e, 2 + e * 4 * (1 + rn(i * 9 + n + 3)) + b * 3, rn(i * 9 + n + 5) * 3 + 2)), s: (1.6 + 2.8 * e) * (1 + .4 * rn(n + i)), f: 9 + b * 42, glow: 3 + 8 * Math.exp(-b * 4), a: ss(.85, .4, b), tint: SOOT, flip: n % 2 ? 1 : -1, rot: rn(n * 3 + i) * .6 }); for (let n = 0; n < 6; n++) { const an = n * 1.05 + i; L.push({ p: m.p.clone().add(V(Math.cos(an) * 8 * e, 1.6 + 5 * e * Math.abs(rn(n + i * 7)), Math.sin(an) * 4 * e)), s: 2.5 + 6 * e, f: 7 + b * 7, a: .62 * ss(2.4, .8, b), tint: [.36, .29, .22], flip: n % 2 ? 1 : -1, rot: rn(n * 5 + i), under: 4 * Math.exp(-b * 2) }); }
      for (let n = 0, k = Math.floor(t / .1); n < 7; n++, k--) { const te = k * .1, c = t - te; if (te < m.t + .3) break; L.push({ fire: true, p: m.p.clone().add(V(rn(k * 3 + i) * 2.5, 1.5 + c * 7, 1.5)), s: 1.8 + c * 3, f: 9 + c * 34, glow: 10 * Math.exp(-Math.max(0, b - .8) * 1.5) + 1.5, a: ss(.7, .4, c) * ss(0, .1, c) * (.35 + .65 * ss(2.6, .8, b)), tint: SOOT, flip: k % 2 ? 1 : -1, rot: rn(k + i) * .5 }); } });
  }
}
