import * as THREE from 'three';
import { hookAir, rnd, type Puffs } from './cine';
import { groundY } from './stage';

// Impact kinds for Deadstill: what a hit is made of decides how it goes up. Each reads at a glance on a phone and gives
// the field back fast: a core that is gone in 0.12 s, and a coverage cap so no burst holds more than a quarter of the frame
// after 0.3 s, or a tenth after 1 s. Particles go through the shared Puffs pools; the solid pieces (blocks, clods,
// shards, hot scrap) are one InstancedMesh that steps itself from the Puffs clock. Nothing here allocates per frame.
export type BlastKind = 'default' | 'stone' | 'steel' | 'ground' | 'airship' | 'glass';
interface RingsLike { add(p: THREE.Vector3, size: number, dur: number, col: THREE.Color, dir?: THREE.Vector3): void }
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** screen-coverage limits (fraction of the frame) and the share of them a burst may plan for: overlap, haze and bloom eat the rest */
export const COVER = { t1: 0.3, max1: 0.25, t2: 1.0, max2: 0.1, plan: 0.55 };

const CORE: Record<Exclude<BlastKind, 'default'>, THREE.Color> = { stone: C(5.5, 4.2, 2.8), steel: C(8, 8, 8.6), ground: C(4.6, 3.2, 1.8), airship: C(7, 3.8, 1.3), glass: C(5, 7.2, 9) };
const DUST_A = C(0.36, 0.33, 0.28), DUST_B = C(0.5, 0.46, 0.39), EARTH = C(0.085, 0.066, 0.05), EARTH_B = C(0.17, 0.13, 0.095), SOOT = C(0.028, 0.028, 0.032), POWDER = C(0.62, 0.68, 0.72);
const FIRE = C(3.0, 2.2, 1.5), HOT = C(8.5, 7.8, 6.6), AMBER = C(8, 4.6, 1.6), ICE = C(4.2, 6.4, 8.4), EMBER = C(6, 2.6, 0.8);
const RING_STEEL = C(4, 4, 4.4), RING_GLASS = C(1.6, 2.5, 3.4), RING_STONE = C(0.9, 0.75, 0.55), RING_CLANG = C(3.6, 3.7, 4.2), RING_WAVE = C(1.15, 1.25, 1.45), DUST_KICK = C(0.34, 0.29, 0.23);

// ---- staging: a burst is planned here, measured against the coverage cap, then sent to the pools ----
const NS = 512, S = new Float32Array(NS * 16);   // kind, px py pz, vx vy vz, life, size, grow, drag, up, colour index, a, stretch, -
const COLS: THREE.Color[] = [];
const ci = (c: THREE.Color) => { let i = COLS.indexOf(c); if (i < 0) { i = COLS.length; COLS.push(c); } return i; };

/** the solid bits: thrown, spun, bounced once, settled, shrunk away */
class Pieces {
  mesh: THREE.InstancedMesh; private n: number; private next = 0; private st: Float32Array; private last = -1; private m4 = new THREE.Matrix4(); private q = new THREE.Quaternion(); private e = new THREE.Euler(); private pv = new THREE.Vector3(); private sv = new THREE.Vector3(); private col = new THREE.Color(); live = 0;
  // per piece: p(3) v(3) rot(3) spin(3) scale(3) life, bounced, on
  constructor(n: number, private clock: Puffs) {
    this.n = n; this.st = new Float32Array(n * 18);
    const m = new THREE.MeshStandardMaterial({ roughness: 0.85, metalness: 0.05, flatShading: true });
    // colour above 1 glows (hot scrap, cold glass); blue above 1 is glass: polished, so the sun glints off it as it spins
    m.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', '#if defined( USE_COLOR )\n diffuseColor.rgb *= min(vColor.rgb, vec3(1.0));\n#endif')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n#if defined( USE_COLOR )\n if (vColor.b > 1.0) roughnessFactor = 0.07;\n#endif')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n#if defined( USE_COLOR )\n totalEmissiveRadiance += max(vColor.rgb - 1.0, vec3(0.0)) * 1.6;\n#endif'); };
    m.customProgramCacheKey = () => 'fxkit-pieces'; hookAir(m);
    this.mesh = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.5, 0), m, n); this.mesh.frustumCulled = false; this.mesh.castShadow = false; this.mesh.receiveShadow = false; this.mesh.renderOrder = 2;
    const z = new THREE.Matrix4().makeScale(0, 0, 0); for (let i = 0; i < n; i++) { this.mesh.setMatrixAt(i, z); this.mesh.setColorAt(i, this.col.setRGB(1, 1, 1)); }
    this.mesh.onBeforeRender = () => this.step(); this.mesh.visible = false;
  }
  add(p: THREE.Vector3, vx: number, vy: number, vz: number, sx: number, sy: number, sz: number, col: THREE.Color, life: number) {
    const i = this.next; this.next = (i + 1) % this.n; const o = i * 18, s = this.st;
    s[o] = p.x; s[o + 1] = p.y; s[o + 2] = p.z; s[o + 3] = vx; s[o + 4] = vy; s[o + 5] = vz; s[o + 6] = rnd(0, 6.3); s[o + 7] = rnd(0, 6.3); s[o + 8] = rnd(0, 6.3);
    s[o + 9] = rnd(-11, 11); s[o + 10] = rnd(-11, 11); s[o + 11] = rnd(-11, 11); s[o + 12] = sx; s[o + 13] = sy; s[o + 14] = sz; s[o + 15] = life; s[o + 16] = 0; s[o + 17] = 1;
    this.mesh.setColorAt(i, col); this.mesh.instanceColor!.needsUpdate = true; this.mesh.visible = true; if (this.live === 0) { this.live = 1; this.last = this.clock.t; }
  }
  clear() { const s = this.st; for (let i = 0; i < this.n; i++) s[i * 18 + 17] = 0; this.live = 0; this.mesh.visible = false; this.m4.makeScale(0, 0, 0); for (let i = 0; i < this.n; i++) this.mesh.setMatrixAt(i, this.m4); this.mesh.instanceMatrix.needsUpdate = true; }
  /** game time comes from the particle clock, so slow time slows the pieces too */
  step() {
    const t = this.clock.t; if (this.last < 0) this.last = t; const dt = Math.min(0.1, Math.max(0, t - this.last)); this.last = t; if (dt <= 0) return;
    const s = this.st; let live = 0;
    for (let i = 0; i < this.n; i++) { const o = i * 18; if (!s[o + 17]) continue; s[o + 15] -= dt;
      if (s[o + 15] <= 0) { s[o + 17] = 0; this.m4.makeScale(0, 0, 0); this.mesh.setMatrixAt(i, this.m4); continue; } live++;
      s[o + 4] -= 12 * dt; s[o] += s[o + 3] * dt; s[o + 1] += s[o + 4] * dt; s[o + 2] += s[o + 5] * dt;
      const g = groundY(s[o], s[o + 2]) + s[o + 13] * 0.3;
      if (s[o + 1] < g && s[o + 1] > g - 6) { s[o + 1] = g; if (!s[o + 16] && s[o + 4] < -2.5) { s[o + 16] = 1; s[o + 4] *= -0.32; s[o + 3] *= 0.5; s[o + 5] *= 0.5; s[o + 9] *= 0.5; s[o + 10] *= 0.5; s[o + 11] *= 0.5; } else { s[o + 3] = s[o + 4] = s[o + 5] = 0; s[o + 9] = s[o + 10] = s[o + 11] = 0; } }
      s[o + 6] += s[o + 9] * dt; s[o + 7] += s[o + 10] * dt; s[o + 8] += s[o + 11] * dt;
      const k = Math.min(1, s[o + 15] * 2); this.e.set(s[o + 6], s[o + 7], s[o + 8]); this.pv.set(s[o], s[o + 1], s[o + 2]); this.sv.set(s[o + 12] * k, s[o + 13] * k, s[o + 14] * k);
      this.mesh.setMatrixAt(i, this.m4.compose(this.pv, this.q.setFromEuler(this.e), this.sv)); }
    this.live = live; this.mesh.instanceMatrix.needsUpdate = true; /* idle: not drawn at all */ if (!live) this.mesh.visible = false;
  }
}

export class FxKit {
  pieces: Pieces; private n = 0; private puff = { p: new THREE.Vector3(), v: new THREE.Vector3(), life: 1, size: 1, grow: 1, drag: 1, up: 0, col: COLS[0] ?? DUST_A, a: 1, kind: 0 as 0 | 1 | 2 | 3, stretch: 0 };
  private t = new THREE.Vector3(); private u = new THREE.Vector3(); private w = new THREE.Vector3(); private q = new THREE.Vector3(); private dirN = new THREE.Vector3(); private pp = new THREE.Vector3();
  /** what the last burst planned to cover at the two checkpoints, after the cap (for the gate) */
  last = { kind: '', k: 0, cover1: 0, cover2: 0, scale1: 1, scale2: 1, puffs: 0, pieces: 0 };
  constructor(scene: THREE.Scene, private cam: THREE.PerspectiveCamera, private puffs: Puffs, private rings: RingsLike) { this.pieces = new Pieces(192, puffs); scene.add(this.pieces.mesh); }

  /** far off, smoke and fire are drawn a little bigger so the hit still reads at the gate (the coverage cap still holds) */
  private boost = 1;
  private emit(kind: number, p: THREE.Vector3, vx: number, vy: number, vz: number, life: number, size: number, grow: number, drag: number, up: number, col: THREE.Color, a = 1, stretch = 0) {
    if (this.n >= NS) return; const o = this.n++ * 16; S[o] = kind; S[o + 1] = p.x; S[o + 2] = p.y; S[o + 3] = p.z; S[o + 4] = vx; S[o + 5] = vy; S[o + 6] = vz; S[o + 7] = life; S[o + 8] = kind <= 1 ? size * this.boost : size; S[o + 9] = grow; S[o + 10] = drag; S[o + 11] = up; S[o + 12] = ci(col); S[o + 13] = a; S[o + 14] = stretch;
  }
  /** the fraction of the frame a quad of this size covers at this point */
  private frac(x: number, y: number, z: number, size: number) { const c = this.cam, d = Math.max(1, Math.hypot(x - c.position.x, y - c.position.y, z - c.position.z)), h = 2 * d * Math.tan(c.fov * Math.PI / 360); return size * size / (h * h * c.aspect); }
  /** how much of the frame the staged smoke and fire cover t seconds in (a disc of the puff's grown size; overlap ignored, so it errs high) */
  private cover(t: number) {
    let a = 0; for (let i = 0; i < this.n; i++) { const o = i * 16, k = S[o]; if (k > 1) continue; const life = S[o + 7]; if (t >= life * 0.9) continue; const x = t / life, dr = Math.max(S[o + 10], 1e-3), e = (1 - Math.exp(-dr * t)) / dr;
      const s = S[o + 8] * (1 + S[o + 9] * (1 - Math.exp(-3 * x))); a += this.frac(S[o + 1] + S[o + 4] * e, S[o + 2] + S[o + 5] * e, S[o + 3] + S[o + 6] * e, s) * 0.5 * (k === 1 ? 0.7 : 1); }
    return a;
  }
  /** shrink what would hold the frame too long, then send it all */
  private flush() {
    const c1 = this.cover(COVER.t1), c2 = this.cover(COVER.t2), f1 = Math.min(1, Math.sqrt(COVER.max1 * COVER.plan / Math.max(c1, 1e-9))), f2 = Math.min(1, Math.sqrt(COVER.max2 * COVER.plan / Math.max(c2, 1e-9)));
    const P = this.puff; for (let i = 0; i < this.n; i++) { const o = i * 16, k = S[o]; let sz = S[o + 8], life = S[o + 7]; if (k <= 1) { if (life * 0.9 > COVER.t2) sz *= Math.min(f1, f2); else if (life * 0.9 > COVER.t1) sz *= f1; }
      /* a smoke that would still hang about past 1 s at its full size is cut short rather than made tiny */ if (k <= 1 && f2 < 0.6 && life > 1.6) life = 1.6 + (life - 1.6) * f2;
      P.kind = k as 0 | 1 | 2 | 3; P.p.set(S[o + 1], S[o + 2], S[o + 3]); P.v.set(S[o + 4], S[o + 5], S[o + 6]); P.life = life; P.size = sz; P.grow = S[o + 9]; P.drag = S[o + 10]; P.up = S[o + 11]; P.col = COLS[S[o + 12]]; P.a = S[o + 13]; P.stretch = S[o + 14]; this.puffs.add(P); }
    Object.assign(this.last, { cover1: c1 * Math.min(1, f1 * f1), cover2: c2 * Math.min(1, f2 * f2), scale1: f1, scale2: f2, puffs: this.n }); this.n = 0;
  }
  /** a random unit vector in a cone round d (spread 0 = straight, 1 = a hemisphere) */
  private cone(d: THREE.Vector3, spread: number, out: THREE.Vector3) { out.set(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).multiplyScalar(spread).add(d).normalize(); return out; }
  private at(p: THREE.Vector3, r: number) { return this.t.set(p.x + rnd(-r, r), p.y + rnd(-r * 0.5, r), p.z + rnd(-r, r)); }

  /**
   * one hit. k: size after the near-camera shrink. rs: how much bigger the small sharp things are drawn far off, so they still
   * read as pieces from 400 m. Returns the light, shake and white flash the view should add.
   */
  blast(p: THREE.Vector3, k: number, dir: THREE.Vector3, smoke: boolean, kind: Exclude<BlastKind, 'default'>) {
    const dist = p.distanceTo(this.cam.position), rs = Math.min(3, Math.max(1, dist / 120)), sk = Math.sqrt(k), D = this.dirN.copy(dir).normalize(), npc = this.pieces.live; this.boost = Math.min(1.6, Math.sqrt(rs));
    if (kind === 'airship') { /* an airship goes up on the skin we can see, not inside the hull where it would be hidden */ const e = this.w.copy(this.cam.position).sub(p).normalize(); p = this.pp.copy(p).addScaledVector(e, Math.min(14, 6 + 1.6 * k)); }
    this.n = 0; this.emit(3, p, 0, 0, 0, 0.12, (kind === 'glass' ? 4.5 : 6.5) * k * Math.max(1, rs * 0.7), 1, 1, 0, CORE[kind]);
    let light = 0, pieces = 0; const up = this.u.set(0, 1, 0);
    if (kind === 'stone') {
      // dust thrown out in a handful of jets, blocks that fall, almost no fire
      const jets = 6 + Math.round(k); for (let j = 0; j < jets; j++) { const a = (j / jets) * 6.283 + rnd(-0.3, 0.3), jd = this.w.set(Math.cos(a), rnd(0.5, 1.4), Math.sin(a)).addScaledVector(D, 0.5).normalize(), sp = rnd(14, 24) * sk;
        for (let i = 0; i < 5; i++) { const f = 0.35 + i * 0.16, q = this.at(p, 0.4 * k); this.emit(0, q, jd.x * sp * f, jd.y * sp * f, jd.z * sp * f, rnd(1.0, 1.9) * (0.8 + 0.1 * k), (0.8 + i * 0.3) * k * 0.8, 1.3, 2.4, -0.6, i % 2 ? DUST_A : DUST_B, 0.85); } }
      if (smoke) for (let i = 0; i < 6 * k; i++) { const q = this.at(p, 0.7 * k); this.emit(0, q, rnd(-3, 3) * k, rnd(0.5, 3) * k, rnd(-3, 3) * k, rnd(1.4, 2.4), rnd(1.8, 3) * k * 0.8, 1.6, 2, 0.2, DUST_A, 0.55); }
      for (let i = 0; i < 6; i++) { const v = this.cone(up, 0.9, this.w).multiplyScalar(rnd(12, 22) * sk); this.emit(2, p, v.x, v.y, v.z, rnd(0.25, 0.5), 0.12 * rs, 1, 0.8, -11, AMBER, 1, 0.05); }
      pieces = Math.min(28, 8 + Math.round(4 * k)); for (let i = 0; i < pieces; i++) { const v = this.cone(this.q.copy(up).addScaledVector(D, 0.6), 0.85, this.w).multiplyScalar(rnd(8, 17) * sk), s = rnd(0.45, 1.1) * sk * Math.max(1, rs * 0.8), g = rnd(0.82, 1.08);
        this.pieces.add(this.at(p, 0.5 * k), v.x, v.y, v.z, s, s * rnd(0.55, 0.9), s * rnd(0.6, 1), this.tint(0.3 * g, 0.28 * g, 0.25 * g), rnd(2.2, 3.2)); }
      this.rings.add(p, 7 * k, 0.4, RING_STONE, D); light = 260 * k * k;
    } else if (kind === 'steel') {
      // white-hot sparks: fast streaks that fall, and one short hard ring
      const n = Math.min(150, Math.round(34 + 16 * k)); for (let i = 0; i < n; i++) { const v = this.cone(this.q.copy(up).multiplyScalar(0.6).add(D), 1.1, this.w).multiplyScalar(rnd(18, 46) * sk); this.emit(2, p, v.x, v.y, v.z, rnd(0.22, 0.6), rnd(0.09, 0.17) * rs, 1, 1.1, -16, i % 4 ? HOT : AMBER, 1, rnd(0.05, 0.11)); }
      for (let i = 0; i < 6; i++) this.emit(3, this.at(p, 0.8 * k), 0, 0, 0, rnd(0.06, 0.13), rnd(1.2, 2.4) * k * 0.6 * Math.max(1, rs * 0.7), 1, 1, 0, HOT);
      if (smoke) for (let i = 0; i < 4 * k; i++) { const q = this.at(p, 0.5 * k); this.emit(0, q, rnd(-2, 2) * k, rnd(1, 3) * k, rnd(-2, 2) * k, rnd(1.0, 1.8), rnd(1.4, 2.4) * k * 0.7, 1.5, 2, 1, SOOT, 0.5); }
      pieces = Math.min(14, 4 + Math.round(2 * k)); for (let i = 0; i < pieces; i++) { const v = this.cone(up, 1, this.w).multiplyScalar(rnd(10, 20) * sk), s = rnd(0.25, 0.55) * sk * rs; this.pieces.add(p, v.x, v.y, v.z, s * 1.6, s * 0.3, s, i % 2 ? this.tint(2.2, 1.35, 0.7) : this.tint(0.24, 0.25, 0.27), rnd(1.4, 2.2)); }
      this.rings.add(p, 6.5 * k, 0.22, RING_STEEL, D); light = 420 * k * k;
    } else if (kind === 'ground') {
      // a dark plume of earth thrown up in a cone; clods come back down out of it
      const n = Math.round(18 * k); for (let i = 0; i < n; i++) { const v = this.cone(up, 0.42, this.w), sp = rnd(10, 26) * sk, q = this.at(p, 0.3 * k); this.emit(0, q, v.x * sp, v.y * sp, v.z * sp, rnd(1.0, 1.9) * (0.85 + 0.08 * k), rnd(1.2, 2.4) * k * 0.62, 1.2, 1.9, -4, i % 3 ? EARTH : EARTH_B, 0.9); }
      for (let i = 0; i < 6 * k; i++) { const a = rnd(0, 6.283), r = rnd(5, 11) * sk; this.emit(0, this.at(p, 0.3 * k), Math.cos(a) * r, rnd(0.3, 1.5), Math.sin(a) * r, rnd(0.9, 1.6), rnd(1.2, 2) * k * 0.6, 1.6, 2.6, -0.3, EARTH_B, 0.6); }
      for (let i = 0; i < 8; i++) { const v = this.cone(up, 0.5, this.w).multiplyScalar(rnd(10, 20) * sk); this.emit(2, p, v.x, v.y, v.z, rnd(0.2, 0.4), 0.1 * rs, 1, 0.8, -12, AMBER, 1, 0.05); }
      pieces = Math.min(30, 10 + Math.round(4 * k)); for (let i = 0; i < pieces; i++) { const v = this.cone(up, 0.55, this.w).multiplyScalar(rnd(9, 21) * sk), s = rnd(0.35, 0.85) * sk * Math.max(1, rs * 0.8), g = rnd(0.7, 1.2); this.pieces.add(this.at(p, 0.4 * k), v.x, v.y, v.z, s, s * 0.75, s * 0.9, this.tint(0.15 * g, 0.115 * g, 0.085 * g), rnd(1.8, 2.8)); }
      light = 220 * k * k;
    } else if (kind === 'airship') {
      // slow rolling fire, heavy black smoke climbing out of it, a little burning scrap
      const n = Math.round(13 * k); for (let i = 0; i < n; i++) { const q = this.at(p, 1.1 * k); this.emit(1, q, rnd(-1, 1) * 2.4 * k, rnd(0, 1.5) * 1.6 * k, rnd(-1, 1) * 2.4 * k, rnd(1.0, 1.9) * (0.85 + 0.1 * k), rnd(1.6, 3.0) * k * 0.75, 1.3, 1.4, 2.4, FIRE, 1, i % 4 ? 0 : 0.04); }
      if (smoke) for (let i = 0; i < 12 * k; i++) { const q = this.at(p, 0.9 * k); q.y += k; this.emit(0, q, rnd(-1, 1) * 1.6 * k, rnd(1, 2.6) * k, rnd(-1, 1) * 1.6 * k, rnd(2.2, 3.8), rnd(2, 3.4) * k * 0.8, 2, 1.2, 2.6, SOOT, 0.9); }
      for (let i = 0; i < 24 + 4 * k; i++) { const v = this.cone(up, 1, this.w).multiplyScalar(rnd(4, 12) * sk); this.emit(2, this.at(p, 0.6 * k), v.x, v.y, v.z, rnd(0.8, 1.8), rnd(0.12, 0.2) * rs, 1, 0.6, -3, EMBER, 1, 0.03); }
      pieces = Math.min(12, 4 + Math.round(1.5 * k)); for (let i = 0; i < pieces; i++) { const v = this.cone(up, 1.1, this.w).multiplyScalar(rnd(5, 12) * sk), s = rnd(0.5, 1.2) * sk * rs; this.pieces.add(this.at(p, 0.8 * k), v.x, v.y, v.z, s * 1.5, s * 0.25, s, i % 3 ? this.tint(0.2, 0.18, 0.17) : this.tint(2.4, 1.3, 0.6), rnd(2.4, 3.4)); }
      light = 560 * k * k;
    } else {
      // glass: cold white shards that glint as they turn, a powder of it, no fire
      pieces = Math.min(40, 14 + Math.round(6 * k)); for (let i = 0; i < pieces; i++) { const v = this.cone(this.q.copy(up).addScaledVector(D, 0.8), 0.9, this.w).multiplyScalar(rnd(6, 15) * sk), s = rnd(0.28, 0.6) * sk * rs, g = rnd(0.9, 1.1);
        this.pieces.add(this.at(p, 0.4 * k), v.x, v.y, v.z, s * 0.08, s * rnd(0.8, 1.4), s * rnd(0.45, 0.8), this.tint(0.8 * g, 0.98 * g, 1.12 * g), rnd(1.0, 1.6)); }
      for (let i = 0; i < 26 + 6 * k; i++) { const v = this.cone(up, 1, this.w).multiplyScalar(rnd(8, 22) * sk); this.emit(2, p, v.x, v.y, v.z, rnd(0.15, 0.45), rnd(0.08, 0.15) * rs, 1, 1.4, -10, ICE, 1, 0.025); }
      for (let i = 0; i < 10; i++) this.emit(3, this.at(p, 1.4 * k), 0, 0, 0, rnd(0.06, 0.15), rnd(0.8, 1.7) * Math.max(1, rs * 0.8), 1, 1, 0, ICE);
      for (let i = 0; i < 4 * k; i++) this.emit(0, this.at(p, 0.6 * k), rnd(-2, 2) * k, rnd(0, 2) * k, rnd(-2, 2) * k, rnd(0.7, 1.2), rnd(1.2, 2) * k * 0.6, 1.2, 2.4, -0.4, POWDER, 0.32);
      this.rings.add(p, 6 * k, 0.3, RING_GLASS, D); light = 120 * k * k;
    }
    this.flush(); this.boost = 1; this.last.kind = kind; this.last.k = k; this.last.pieces = pieces; void npc;
    return { light, shake: Math.min(1.4, (kind === 'glass' ? 0.12 : kind === 'steel' ? 0.18 : 0.22) * k), white: kind === 'airship' || kind === 'stone' ? (k > 2 ? 0.06 : 0) : 0 };
  }

  /** iron rings: hard white sparks off the plate and one brief ring, drawn larger far off so it reads from 30 to 120 m */
  clang(p: THREE.Vector3) {
    const d = p.distanceTo(this.cam.position), s = Math.min(1.8, Math.max(0.7, d / 65)), f = this.q.copy(p); f.z += 4; this.n = 0;
    this.emit(3, f, 0, 0, 0, 0.11, 7 * s, 1, 1, 0, HOT);
    for (let i = 0; i < 64; i++) { const v = this.w.set(rnd(-1, 1), rnd(-0.2, 1), rnd(0.3, 1.2)).normalize().multiplyScalar(rnd(16, 40) * Math.sqrt(s)); this.emit(2, f, v.x, v.y, v.z, rnd(0.25, 0.7), rnd(0.12, 0.24) * s, 1, 1, -14, i % 5 ? HOT : AMBER, 1, rnd(0.05, 0.1)); }
    this.flush(); this.rings.add(f, 13 * s, 0.26, RING_CLANG, this.u.set(0, 0.15, 1));
  }

  /** something leaves the ground: a dust skirt kicked out flat along it, a few clods; low enough to leave the thing itself in view */
  kick(p: THREE.Vector3, low: boolean) {
    const g = this.q.set(p.x, groundY(p.x, p.z) + 0.4, p.z); this.n = 0; const n = low ? 18 : 30;
    for (let i = 0; i < n; i++) { const a = (i / n) * 6.283 + rnd(-0.12, 0.12), r = rnd(14, 26); this.emit(0, this.t.set(g.x + Math.cos(a) * 1.8, g.y, g.z + Math.sin(a) * 1.8), Math.cos(a) * r, rnd(0.2, 1.6), Math.sin(a) * r, low ? rnd(0.5, 0.9) : rnd(0.8, 1.4), rnd(1.2, 2.2), 1.5, 3.2, -0.2, DUST_KICK, 0.6); }
    this.flush(); this.rings.add(g, 26, 0.38, RING_WAVE);
    for (let i = 0; i < (low ? 6 : 10); i++) { const a = rnd(0, 6.283), r = rnd(5, 11), s = rnd(0.3, 0.6); this.pieces.add(g, Math.cos(a) * r, rnd(3, 7), Math.sin(a) * r, s, s * 0.7, s * 0.9, this.tint(0.2, 0.16, 0.12), rnd(1.2, 1.8)); }
  }
  clear() { this.pieces.clear(); }
  private tc = [0, 1, 2, 3, 4, 5, 6, 7].map(() => new THREE.Color()); private ti = 0;
  private tint(r: number, g: number, b: number) { const c = this.tc[this.ti = (this.ti + 1) % 8]; return c.setRGB(r, g, b); }
}

const kits = new WeakMap<THREE.Scene, FxKit>();
/** one kit per scene, made the first time something goes off */
export function fxkit(scene: THREE.Scene, cam: THREE.PerspectiveCamera, puffs: Puffs, rings: RingsLike) { let k = kits.get(scene); if (!k) { k = new FxKit(scene, cam, puffs, rings); kits.set(scene, k); (globalThis as { __fxkit?: FxKit }).__fxkit = k; } return k; }
