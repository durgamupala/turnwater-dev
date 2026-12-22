// SHEARLINE rules. Fixed step 1/60, seeded, no drawing, no DOM.
// x = across the slope, s = metres down the slope (world z = -s), h = height.
export const DT = 1 / 60;
export const CELL = 2, X0 = -110, S0 = -60, GW = 111, GS = 581; // grid covers x -110..110, s -60..1100
export const HALF = 74;            // rideable half width
export const COURSE = 900;         // where the walking fortress makes its stand
export const LATCH = 7;            // how near a rock the blades catch
export const CUT_LIFE = 9;         // seconds before a cut heals (a 90 m cut takes about 6)
export const CHAIN = 5;            // next release within this long merges with the last
export const LIMIT = 135;          // soldiers allowed past
export const MAXP = 900;

export function rng(seed: number) {
  let a = (seed * 2654435761) >>> 0 || 1;
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const clamp = (v: number, a: number, b: number) => v < a ? a : v > b ? b : v;
const smooth = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
function hash(ix: number, iy: number, k: number) { let h = Math.imul(ix, 374761393) + Math.imul(iy, 668265263) + Math.imul(k, 1274126177); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
export function vnoise(x: number, y: number, k: number) {
  const ix = Math.floor(x), iy = Math.floor(y); let fx = x - ix, fy = y - iy; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
  const a = hash(ix, iy, k), b = hash(ix + 1, iy, k), c = hash(ix, iy + 1, k), d = hash(ix + 1, iy + 1, k);
  return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
}

export type Rock = { x: number; s: number; r: number; kind: number; rot: number };
export type Tree = { x: number; s: number; h: number; down: number; dir: number };
export type Soldier = { x: number; s: number; h: number; vx: number; vs: number; vh: number; st: number; t: number; co: number; ox: number; sp: number; ph: number };  // st 0 climb 1 run 2 hit 3 past 4 buried
export type Machine = { x: number; s: number; hp: number; max: number; st: number; t: number; fire: number; kind: number; hitBy: number; ph: number };
export type Plate = { on: number; x: number; s: number; vx: number; vs: number; size: number; delay: number; run: number; slide: number; seed: number; t: number; edge: number };
export type Slide = { id: number; t: number; x: number; s: number; span: number; weight: number; reach: number; mult: number; kills: number; front: number; cx: number; cs: number; live: number; speed: number; pts: number[]; len: number };
export type Shell = { x: number; s: number; t: number; T: number; fx: number; fs: number; fh: number };
export type Ev = { k: string; x: number; s: number; h?: number; a?: number; b?: number; c?: number };

export class Sim {
  seed: number; r: () => number; t = 0; over = 0; overT = 0; why = '';
  H = new Float32Array(GW * GS); D = new Float32Array(GW * GS);          // bed height, snow depth left
  flow = new Float32Array(GW * GS); spd = new Float32Array(GW * GS); rub = new Float32Array(GW * GS); who = new Int16Array(GW * GS); prev = new Float32Array(GW * GS); ptouch: number[] = [];
  touched: number[] = []; dirty = true; s0phase: number[];
  rocks: Rock[] = []; trees: Tree[] = []; men: Soldier[] = []; machines: Machine[] = []; plates: Plate[] = []; slides: Slide[] = []; shells: Shell[] = [];
  px = -2; ps = 0; dir = 0; v = 18; hp = 100; draft = 0; hurtT = 0; air = 0;
  touch = false; steer = 0; press = 0;     // input: steer -1..1, press 1 = blades down, 0 = up
  cutting = false; from = -1; lastRock = -1; cut: number[] = []; cutT = 0; cutLen = 0;
  kills = 0; past = 0; best = 0; chain = 0; lastRel = -99; releases = 0; total = 0; crawl = 0;
  ev: Ev[] = []; pi = 0; sid = 0; exposure = 0;

  constructor(seed = 1) {
    this.seed = seed; const r = this.r = rng(seed); this.s0phase = [r() * 6.28, r() * 6.28, r() * 6.28, r() * 99 | 0];
    for (let j = 0; j < GS; j++) for (let i = 0; i < GW; i++) {
      const x = X0 + i * CELL, s = S0 + j * CELL, k = j * GW + i;
      this.H[k] = this.bed(x, s);
      const g = this.gully(x, s), w = vnoise(x / 38 + 9, s / 46, this.s0phase[3] + 5);
      this.D[k] = clamp(0.9 + 2.0 * w + 0.9 * g, 0.8, 3.6) * (1 - 0.75 * smooth(HALF - 2, HALF + 14, Math.abs(x)));
    }
    this.level();
    for (let i = 0; i < MAXP; i++) this.plates.push({ on: 0, x: 0, s: 0, vx: 0, vs: 0, size: 0, delay: 0, run: 0, slide: 0, seed: r(), t: 0, edge: 0 });
  }
  gx(k: number, s: number) { return k ? 35 + 17 * Math.sin(s * 0.0105 + this.s0phase[0]) : -31 + 19 * Math.sin(s * 0.0092 + this.s0phase[1]); }
  gully(x: number, s: number) { const a = (x - this.gx(0, s)) / 19, b = (x - this.gx(1, s)) / 18; return Math.exp(-a * a) + Math.exp(-b * b); }
  bed(x: number, s: number) {
    const p = this.s0phase, n = p[3], ax = Math.abs(x);
    let h = -0.42 * Math.min(s, 1010) - 0.1 * Math.max(0, s - 1010);
    h += 4.2 * Math.sin(s * 0.027 + p[2]) + 1.6 * Math.sin(s * 0.071 + x * 0.03);
    h -= 5 * this.gully(x, s);
    h += 5 * (vnoise(x / 34, s / 40, n) - 0.5) + 1.6 * (vnoise(x / 11, s / 12, n + 1) - 0.5);
    const f = Math.max(0, ax - HALF - 6 * vnoise(s / 30, x > 0 ? 3 : 8, n + 2));
    h += 27 * smooth(0, 40, f) + (f > 0 ? Math.min(1, f / 14) * 13 * Math.pow(vnoise(x / 17, s / 23, n + 3), 1.6) : 0) - Math.max(0, ax - 120) * 0.55;
    return h;
  }
  idx(x: number, s: number) { return clamp(Math.round((s - S0) / CELL), 0, GS - 1) * GW + clamp(Math.round((x - X0) / CELL), 0, GW - 1); }
  bil(A: Float32Array, x: number, s: number) {
    const u = clamp((x - X0) / CELL, 0, GW - 1.001), v = clamp((s - S0) / CELL, 0, GS - 1.001), i = u | 0, j = v | 0, fx = u - i, fy = v - j, k = j * GW + i;
    return (A[k] * (1 - fx) + A[k + 1] * fx) * (1 - fy) + (A[k + GW] * (1 - fx) + A[k + GW + 1] * fx) * fy;
  }
  ground(x: number, s: number) { return this.bil(this.H, x, s); }
  top(x: number, s: number) { return this.bil(this.H, x, s) + this.bil(this.D, x, s); }

  level() {
    const r = this.r, R = this.rocks;
    const add = (x: number, s: number) => { x = clamp(x, -62, 62); for (const q of R) if (Math.hypot(q.x - x, q.s - s) < 23) return; R.push({ x, s, r: 2.6 + r() * 1.4, kind: r() * 4 | 0, rot: r() * 6.28 }); };
    const f = r() < 0.5 ? 1 : -1;
    const gg = this.gx(f > 0 ? 1 : 0, 80); add(0, 14); add(clamp(gg + f * 10, -46, 46), 43); add(-f * 30, 74); add(f * 6, 101);
    for (let s = 128, k = 0; s < COURSE + 8; s += 29 + r() * 5, k++) {
      const off = (r() - 0.5) * 26;
      if (k % 2) { add(-46 + off, s + (r() - .5) * 12); add(42 + off, s + (r() - .5) * 12); }
      else { add(off * 1.2, s); if (r() < 0.45) add((r() < .5 ? -1 : 1) * 60, s + (r() - .5) * 12); }
    }
    // the army: companies climbing in columns
    const company = (gu: number, s: number, n: number, sp: number) => {
      const co = gu, w = 4;
      for (let i = 0; i < n; i++) {
        const row = i / w | 0, ox = (i % w - (w - 1) / 2) * 2.5 + (r() - .5) * 1.3;
        const ss = s + row * 2.9 + (r() - .5) * 1.4; this.men.push({ x: this.gx(gu, ss) + ox, s: ss, h: 0, vx: 0, vs: 0, vh: 0, st: 0, t: 0, co, ox, sp: sp * (0.94 + r() * 0.12), ph: r() * 6.28 });
      }
    };
    const g0 = f > 0 ? 1 : 0; company(g0, 98, 48, 2.0); company(1 - g0, 190, 44, 2.0);
    let side = g0;
    for (let s = 268; s < COURSE - 40; s += 62 + r() * 14) {
      side = r() < 0.7 ? 1 - side : side; company(side, s, 38 + (r() * 16 | 0), 1.9 + r() * 0.5);
      if (s > 330 && r() < 0.72) { const ms = s + 16 + r() * 14; this.machine(1, this.gx(1 - side, ms), ms); }
    }
    this.total = this.men.length;
    this.machine(2, 0, COURSE + 84);
    // forests: clumps, never on a rock
    for (let c = 0; c < 46; c++) {
      const cs = 70 + r() * (COURSE + 60), sd = r() < .5 ? -1 : 1, cx = c % 3 ? sd * (56 + r() * 22) : (r() - .5) * 100, n = c % 3 ? 9 : 5;
      for (let i = 0; i < n; i++) {
        const x = cx + (r() - .5) * 24, s = cs + (r() - .5) * 26; let ok = Math.abs(x) < 92;
        for (const q of R) if (Math.hypot(q.x - x, q.s - s) < 8) ok = false;
        if (Math.abs(x) < 9 && s < 60) ok = false;
        if (ok) this.trees.push({ x, s, h: 5.5 + r() * 7, down: 0, dir: 0 });
      }
    }
  }
  machine(kind: number, x: number, s: number) { this.machines.push({ x, s, hp: kind === 2 ? 150 : 52, max: kind === 2 ? 150 : 52, st: 0, t: 0, fire: 2 + this.r() * 3, kind, hitBy: -1, ph: this.r() * 6 }); }

  input(steer: number, press: boolean, touch = true) { this.steer = clamp(steer, -1, 1); this.press = press ? 1 : 0; this.touch = touch; }

  // rock you would reach if you keep this heading while cutting
  aim() {
    let b = -1, bs = 1e9; const cx = Math.sin(this.dir), cs = Math.cos(this.dir);
    for (let i = 0; i < this.rocks.length; i++) {
      const q = this.rocks[i]; if (i === this.from || i === this.lastRock) continue;
      const dx = q.x - this.px, ds = q.s - this.ps, d = Math.hypot(dx, ds); if (d > 115 || ds < -4) continue;
      const along = dx * cx + ds * cs, off = Math.abs(dx * cs - ds * cx); if (along < 0) continue;
      if (off > 9 + along * 0.32) continue;
      const sc = along + off * 1.6; if (sc < bs) { bs = sc; b = i; }
    }
    return b;
  }

  step() {
    this.ev.length = 0; const t = (this.t += DT);
    if (this.over) this.overT += DT;
    this.rider(); this.flowStep(); this.army(); this.shellStep();
    if (!this.over) {
      if (this.hp <= 0) this.end(-1, 'shot');
      else if (this.past > LIMIT) this.end(-1, 'past');
    }
    return t;
  }
  end(o: number, why: string) { if (this.over) return; this.over = o; this.why = why; this.ev.push({ k: o > 0 ? 'win' : 'lose', x: this.px, s: this.ps }); this.cutting = false; }

  rider() {
    if (this.over && this.hp <= 0) { this.v *= 0.96; }
    const down = this.touch && this.press === 1 && !this.over;
    let want = (this.touch ? this.steer : this.steer * 0.0) * 1.08;            // up to 62 degrees off the fall line
    if (down && this.touch) { // a light pull towards the rock you are already heading for
      const i = this.aim(); if (i >= 0) { const q = this.rocks[i], a = Math.atan2(q.x - this.px, q.s - this.ps); if (Math.abs(a - want) < 0.42) want += (clamp(a, -1.12, 1.12) - want) * 0.62; }
    }
    if (this.px > HALF - 12) want = Math.min(want, 0.7 - (this.px - HALF + 12) * 0.12);
    if (this.px < -HALF + 12) want = Math.max(want, -0.7 + (-this.px - HALF + 12) * 0.12);
    const rate = (down ? 2.5 : 3.1) * DT; this.dir += clamp(want - this.dir, -rate, rate);
    // speed: steep is fast, blades drag, slipstream behind a slide helps
    this.draft = Math.max(0, this.draft - DT);
    let tv = 12.5 + 8 * Math.cos(this.dir) * Math.cos(this.dir); if (down) tv *= 0.86; else tv *= 1.12; if (this.draft > 0) tv *= 1.18;
    if (this.over && (this.hp <= 0 || this.overT > 0.6)) tv = 0;
    this.v += (tv - this.v) * 2.2 * DT;
    this.px += Math.sin(this.dir) * this.v * DT; this.ps += Math.cos(this.dir) * this.v * DT;
    for (let i = 0; i < this.rocks.length; i++) {
      const q = this.rocks[i], dx = this.px - q.x, ds = this.ps - q.s, d = Math.hypot(dx, ds);
      if (d < q.r + 1.3) { const k = (q.r + 1.3 - d) / (d || 1); this.px += dx * k + (dx >= 0 ? 0.04 : -0.04); this.ps += ds * k * 0.4; }
      if (d < LATCH && i !== this.lastRock && !this.over) {
        if (this.cutting && i !== this.from) { this.addPt(q.x, q.s); this.release(this.from, i); this.lastRock = i; if (down) this.startCut(i); }
        else if (down && !this.cutting) this.startCut(i);
      }
      if (i === this.lastRock && d > LATCH + 5) this.lastRock = -1;
    }
    if (this.cutting) {
      this.cutT += DT;
      if (!down || this.cutT > CUT_LIFE) { this.cutting = false; this.ev.push({ k: 'heal', x: this.px, s: this.ps }); }
      else { const n = this.cut.length, d = Math.hypot(this.px - this.cut[n - 2], this.ps - this.cut[n - 1]); if (d > 1.5) this.addPt(this.px, this.ps); }
    }
    const k = this.idx(this.px, this.ps);
    if (this.flow[k] > 0.35 && this.spd[k] > 9) {
      const sl = this.slides.find(q => q.id === this.who[k]);
      if (sl && t_since(sl, this.t) > 3 && sl.cs < this.ps - 2) { this.hurt(70 * DT); }
    }
    for (const sl of this.slides) if (sl.live > 10 && this.t - sl.t > 0.4 && Math.abs(sl.cx - this.px) < sl.span * 0.6 && sl.cs - this.ps > 4 && sl.cs - this.ps < 75) this.draft = 0.2;
    if (this.hurtT > 0) this.hurtT -= DT; else if (!this.over) this.hp = Math.min(100, this.hp + 7 * DT);
  }
  startCut(i: number) { const q = this.rocks[i]; this.cutting = true; this.from = i; this.cutT = 0; this.cutLen = 0; this.cut = [q.x, q.s]; this.addPt(this.px, this.ps); this.ev.push({ k: 'bite', x: q.x, s: q.s, a: i }); }
  addPt(x: number, s: number) { const n = this.cut.length; this.cutLen += Math.hypot(x - this.cut[n - 2], s - this.cut[n - 1]); this.cut.push(x, s); }
  hurt(d: number) { if (this.over) return; this.hp -= d; this.hurtT = 2.2; }

  release(a: number, b: number) {
    const A = this.rocks[a], B = this.rocks[b], span = Math.hypot(A.x - B.x, A.s - B.s); this.cutting = false;
    const pts = this.cut.slice(), n = pts.length / 2, len: number[] = [0]; for (let i = 1; i < n; i++) len.push(len[i - 1] + Math.hypot(pts[2 * i] - pts[2 * i - 2], pts[2 * i + 1] - pts[2 * i - 1]));
    const L = len[n - 1], id = ++this.sid, r = this.r;
    const hang = clamp(span * 0.62, 17, 46), pitch = clamp(3.1 + span * 0.013, 3.2, 4.4);
    this.chain = this.t - this.lastRel < CHAIN ? Math.min(3, this.chain + 1) : 0; this.lastRel = this.t; this.releases++;
    const mult = 1 + this.chain * 0.3;
    const sl: Slide = { id, t: this.t, x: (A.x + B.x) / 2, s: (A.s + B.s) / 2, span, weight: 0, reach: 0, mult, kills: 0, front: 0, cx: (A.x + B.x) / 2, cs: (A.s + B.s) / 2, live: 1, speed: 0, pts, len: L };
    let vol = 0, made = 0; const seg = (u: number) => { const d = u * L; let i = 1; while (i < n - 1 && len[i] < d) i++; const f = (d - len[i - 1]) / ((len[i] - len[i - 1]) || 1); return [pts[2 * i - 2] + (pts[2 * i] - pts[2 * i - 2]) * f, pts[2 * i - 1] + (pts[2 * i + 1] - pts[2 * i - 1]) * f]; };
    const dx = Math.abs(B.x - A.x), cols = Math.max(4, Math.round(Math.max(dx, L * 0.5) / pitch));
    const born: Plate[] = [];
    for (let c = 0; c < cols; c++) {
      const u = (c + 0.5) / cols, [lx, ls] = seg(u), Lm = hang * (0.4 + 0.6 * Math.sin(Math.PI * u)), rows = Math.max(2, Math.round(Lm / pitch));
      for (let q = 0; q < rows; q++) {
        if (made > 330) break;
        const x = lx + (r() - .5) * pitch * 0.35, s = ls + 1.2 + (q + 0.5 + (c & 1 ? 0.5 : 0)) * pitch + (r() - .5) * pitch * 0.3, d = this.bil(this.D, x, s);
        if (d < 0.55 || Math.abs(x) > HALF + 14) continue;
        vol += d * pitch * pitch; made++;
        const p = this.plates[this.pi = (this.pi + 1) % MAXP];
        p.on = 1; p.x = x; p.s = s; p.vx = 0; p.vs = 0; p.size = pitch * (0.92 + 0.28 * r()); p.delay = 0.26 + (s - ls) / 130 + r() * 0.12; p.run = 0; p.slide = id; p.t = 0; p.seed = r(); p.edge = (q + 1) / rows; born.push(p);
      }
    }
    for (const p of born) { // the sheet leaves the bed bare
      const R = 1 + (p.size / CELL | 0), i0 = Math.round((p.x - X0) / CELL), j0 = Math.round((p.s - S0) / CELL);
      for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) if (i * i + j * j <= R * R * 0.8 && i0 + i >= 0 && i0 + i < GW) { const k = (j0 + j) * GW + i0 + i; if (S0 + (j0 + j) * CELL > this.lineAt(pts, X0 + (i0 + i) * CELL) + 0.6) { this.D[k] = Math.min(this.D[k], 0.12); this.rub[k] = Math.max(this.rub[k], 0.12); } }
    }
    this.dirty = true;
    sl.weight = vol / 22 * mult; sl.reach = (48 + span * 1.1) * (0.55 + 0.45 * Math.min(1.3, vol / (span * hang + 1) / 1.4)) * (1 + this.chain * 0.18); sl.front = sl.s + hang * 0.6; sl.live = made;
    this.slides.push(sl); if (this.slides.length > 12) this.slides.shift();
    this.best = Math.max(this.best, span);
    this.ev.push({ k: 'release', x: sl.x, s: sl.s, a: span, b: sl.weight, c: id });
  }
  lineAt(p: number[], x: number) { let best = 1e9, s = 1e9; for (let i = 0; i + 3 < p.length; i += 2) { const a = p[i], b = p[i + 2], lo = Math.min(a, b), hi = Math.max(a, b); if (x >= lo && x <= hi) { const v = p[i + 1] + (p[i + 3] - p[i + 1]) * (hi - lo < 1e-3 ? 0 : (x - a) / (b - a)); if (v < s) s = v; best = 0; } } if (best) { const n = p.length; return Math.abs(x - p[0]) < Math.abs(x - p[n - 2]) ? p[1] : p[n - 1]; } return s; }

  flowStep() {
    { const F = this.flow, T = this.touched; for (const k of this.ptouch) this.prev[k] = 0; for (const k of T) this.spd[k] = 0; this.flow = this.prev; this.prev = F; this.touched = this.ptouch; this.ptouch = T; this.touched.length = 0; } const P = this.prev;
    const agg = new Map<number, Slide>(); for (const s of this.slides) { s.live = 0; s.speed = 0; agg.set(s.id, s); (s as any).ax = 0; (s as any).as = 0; (s as any).f = -1e9; }
    for (const p of this.plates) if (p.on === 1) {
      p.t += DT; const sl = agg.get(p.slide);
      if (p.t > p.delay && sl) {
        const k = this.idx(p.x, p.s), i = k % GW, j = (k / GW) | 0;
        const l = i > 0 ? k - 1 : k, rr = i < GW - 1 ? k + 1 : k, u = j > 0 ? k - GW : k, d = j < GS - 1 ? k + GW : k;
        let ax = -(this.H[rr] - this.H[l]) / 4 * 30 - (P[rr] - P[l]) * 13, as = -(this.H[d] - this.H[u]) / 4 * 62 - (P[d] - P[u]) * 3; const v = Math.hypot(p.vx, p.vs) + 1e-3;
        const spent = p.run / sl.reach, mu = spent < 0.75 ? 1.6 : 1.6 + 90 * (spent - 0.75);
        const f = Math.min(mu + 0.026 * v * v, v / DT); ax -= p.vx / v * f; as -= p.vs / v * f;
        if (as < 1.5 && spent < 0.6) as = 8;
        p.vx += ax * DT; p.vs += as * DT; p.x += p.vx * DT; p.s += p.vs * DT; p.run += v * DT;
        p.size = Math.max(1.5, p.size - v * DT * (0.02 + p.seed * 0.05));
        for (const q of this.rocks) { const a = p.x - q.x, b = p.s - q.s; if (a < 5 && a > -5 && b < 5 && b > -5) { const e = Math.hypot(a, b), R = q.r + 0.8; if (e < R) { p.x += a / e * (R - e); p.vx += a / e * 7; p.vs *= 0.94; } } }
        const D = this.D[k]; if (D > 0.6 && v > 8) { this.D[k] = D - 0.05; this.rub[k] = Math.min(1, this.rub[k] + 0.03); this.dirty = true; if (p.size < 3) p.size += 0.03; }
        if ((v < 1.6 && p.t > p.delay + 1) || p.s > S0 + (GS - 4) * CELL) { p.on = 2; this.rub[k] = 1; this.D[k] = Math.min(3.8, this.D[k] + 0.35); this.dirty = true; continue; }
        sl.live++; (sl as any).ax += p.x; (sl as any).as += p.s; sl.speed += v; if (p.s > (sl as any).f) (sl as any).f = p.s;
        const w = p.size * 0.16; for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { const q = k + b * GW + a; if (q < 0 || q >= GW * GS) continue; if (!this.flow[q]) this.touched.push(q); this.flow[q] += (a || b) ? w * 0.6 : w; if (v > this.spd[q]) { this.spd[q] = v; this.who[q] = p.slide; } }
      } else if (sl) sl.live++;
    }
    for (const s of this.slides) if (s.speed > 0) { s.cx = (s as any).ax / s.live; s.cs = (s as any).as / s.live; s.speed /= s.live; s.front += ((s as any).f - s.front) * 0.2; }
    for (const q of this.trees) if (!q.down) { const k = this.idx(q.x, q.s); if (this.flow[k] > 0.6 && this.spd[k] > 8) { q.down = this.t; q.dir = q.x - (this.slides.find(z => z.id === this.who[k])?.cx ?? q.x); this.ev.push({ k: 'tree', x: q.x, s: q.s }); } }
  }

  army() {
    const t = this.t; let ex = 0;
    let near = 1e9, thr: Slide | null = null; for (const s of this.slides) if (s.live > 6 && t - s.t < 7) { thr = s; near = s.front; }
    for (let i = 0; i < this.men.length; i++) {
      const m = this.men[i]; if (m.st >= 3) continue;
      if (m.st === 2) { m.t += DT; m.vh -= 14 * DT; m.x += m.vx * DT; m.s += m.vs * DT; m.h += m.vh * DT; if (m.h < -0.3) { m.h = -0.3; m.vh = Math.abs(m.vh) * 0.3; m.vs *= 0.9; m.vx *= 0.9; } if (m.t > 1.5) m.st = 4; continue; }
      const rel = m.s - this.ps; if (rel > 330) continue;
      const k = this.idx(m.x, m.s);
      if (this.flow[k] > 0.3 && this.spd[k] > 6) {
        const sl = this.slides.find(q => q.id === this.who[k]); m.st = 2; m.t = 0; const v = this.spd[k]; m.vs = v * (0.6 + 0.4 * this.r()); m.vx = (this.r() - .5) * 9; m.vh = 3 + this.r() * 6; this.kills++; if (sl) sl.kills++;
        this.ev.push({ k: 'hit', x: m.x, s: m.s, a: this.who[k] }); continue;
      }
      if (thr && m.st === 0 && m.s > near - 8 && m.s - near < 34 && Math.abs(m.x - thr.cx) < thr.span * 0.7 && this.r() < 0.02) { m.st = 1; m.t = 0; m.vx = (m.x > thr.cx ? 1 : -1) * (2 + this.r() * 2.2); }
      if (m.st === 1) { m.t += DT; m.x += m.vx * DT; m.s += 1.8 * DT; if (m.t > 4) m.st = 0; }
      else { m.s -= m.sp * DT; m.x += (this.gx(m.co, m.s) + m.ox - m.x) * 0.8 * DT; }
      m.x = clamp(m.x, -70, 70);
      if (rel < -9 && !this.over) { m.st = 3; this.past++; this.ev.push({ k: 'past', x: m.x, s: m.s }); continue; }
      if (rel > 6 && rel < 92 && m.st === 0 && t > 3.2) ex += 1;
    }
    // rifles: one shared volley clock, damage from how many can see you and how hard you are carving
    this.exposure = ex;
    if (ex && !this.over) {
      const rate = Math.min(11, 2 + ex * 0.09); if (this.r() < rate * DT) {
        let c = this.r() * ex | 0; for (const m of this.men) { const rel = m.s - this.ps; if (m.st === 0 && rel > 6 && rel < 92 && c-- === 0) {
          const hit = this.r() < 0.21 - 0.09 * Math.min(1, Math.abs(this.dir)) - (this.draft > 0 ? 0.10 : 0); this.ev.push({ k: 'shot', x: m.x, s: m.s, a: hit ? 1 : 0, b: this.r() - .5, c: this.r() - .5 }); if (hit) { this.hurt(3); this.ev.push({ k: 'ouch', x: this.px, s: this.ps }); } break; } }
      }
    }
    for (const m of this.machines) {
      if (m.st === 2) { m.t += DT; continue; } if (m.st === 3) continue; const rel = m.s - this.ps, big = m.kind === 2;
      if (rel > (big ? 230 : 260)) continue;
      const sp = big ? (m.s > COURSE + 40 ? 3.2 : 0.2) : 2.0; m.s -= sp * DT; m.ph += sp * DT; m.t += DT;
      if (!big) m.x += (this.gx(m.x > 2 ? 1 : 0, m.s) - m.x) * 0.5 * DT; else m.x += (clamp(this.px, -26, 26) - m.x) * 0.10 * DT;
      const k = this.idx(m.x, m.s), id = this.who[k]; const w = big ? 7 : 2; let hit = -1;
      for (let a = -w; a <= w && hit < 0; a += big ? 3 : 2) { const q = k + a; if (this.flow[q] > 0.3 && this.spd[q] > 7) hit = this.who[q]; } void id;
      if (hit >= 0 && hit > m.hitBy) {
        m.hitBy = hit; const sl = this.slides.find(q => q.id === hit); if (sl) {
          m.hp -= sl.weight; this.ev.push({ k: big ? 'forthit' : 'crawlhit', x: m.x, s: m.s, a: sl.weight, b: m.hp });
          if (m.hp <= 0) { m.st = 2; m.t = 0; if (big) this.end(1, 'fortress'); else { this.crawl++; this.kills += 5; sl.kills += 5; this.ev.push({ k: 'crawldead', x: m.x, s: m.s }); } }
        }
      }
      if (m.st) continue;
      if (rel < -8 && !this.over) { if (big) this.end(-1, 'fortress'); else { m.st = 3; this.past += 10; this.ev.push({ k: 'past', x: m.x, s: m.s }); } continue; }
      m.fire -= DT; if (m.fire <= 0 && rel > 22 && rel < (big ? 170 : 125) && !this.over) {
        m.fire = big ? 2.1 : 4.2 + this.r() * 2; const T = 1.45; // aimed where you will be if you do nothing about it
        this.shells.push({ x: this.px + Math.sin(this.dir) * this.v * T + (this.r() - .5) * 13, s: this.ps + Math.cos(this.dir) * this.v * T + (this.r() - .5) * 13, t: 0, T, fx: m.x, fs: m.s, fh: big ? 17 : 2.6 });
        this.ev.push({ k: 'cannon', x: m.x, s: m.s, a: big ? 1 : 0 });
      }
    }
  }
  shellStep() {
    for (let i = this.shells.length - 1; i >= 0; i--) {
      const q = this.shells[i]; q.t += DT; if (q.t < q.T) continue; this.shells.splice(i, 1);
      const d = Math.hypot(q.x - this.px, q.s - this.ps); this.ev.push({ k: 'boom', x: q.x, s: q.s, a: d }); if (d < 4.4) { this.hurt(19); this.ev.push({ k: 'ouch', x: this.px, s: this.ps, a: 1 }); }
      const k = this.idx(q.x, q.s); this.D[k] = Math.max(0.1, this.D[k] - 1.2); this.rub[k] = 1; this.dirty = true;
    }
  }
}
function t_since(s: Slide, t: number) { return t - s.t; }
