// NOONFALL rules. No drawing, no DOM. Fixed step 1/60, seeded.
// World: x across the valley, y up the valley (towards the citadel and the sun). Ground height 0, metres at game scale.
// One height grid H drives everything: the sweep in shade() makes MASK (1 = dark), which is both the rule and the picture.
export const X0 = -72, Y0 = -26, GW = 144, GH = 344, DT = 1 / 60;
const FW = GW / 2, FH = GH / 2, D2R = Math.PI / 180;
export const DAY = 90, NEED = 2000, ARMY = 3600, WALL_Y = 304, AMAX = 62 * D2R;
export const elMinAt = (t: number) => 21.5 - 8.5 * Math.min(1, Math.max(0, t / DAY));
export const elMaxAt = (t: number) => 48 - 32 * Math.min(1, Math.max(0, t / DAY)) ** 1.25;

export type Kind = 'wall' | 'butte' | 'tower' | 'spire';
export interface Struct { kind: Kind; x: number; y: number; rx: number; ry: number; h: number; full: number; seed: number; hop: boolean }
export interface Batt { s: number; r: number; cols: number; n0: number; first: number; alive: number }
export interface Ev { type: 'kill' | 'foe' | 'clash' | 'enter' | 'shell' | 'break' | 'airship' | 'link' | 'win' | 'lose'; x: number; y: number; n?: number }
export const GATES = [-34, 0, 34];
export const WALLS: { x0: number; x1: number; y0: number; y1: number; h: number }[] = [
  { x0: -72, x1: 72, y0: WALL_Y, y1: WALL_Y + 8, h: 11.5 },
  ...[-52, -17, 17, 52].map(x => ({ x0: x - 6, x1: x + 6, y0: WALL_Y - 3, y1: WALL_Y + 10, h: 16.5 })),
  { x0: -20, x1: 20, y0: WALL_Y + 14, y1: WALL_Y + 25, h: 23 },
];

export function rng(seed: number) { let a = (seed * 2654435761) >>> 0 || 1; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const wob = (th: number, s: number) => Math.sin(th * 3 + s) * .5 + Math.sin(th * 5 + s * 2.3) * .3 + Math.sin(th * 11 + s * 4.1) * .2;
/** Outline radius of a structure at angle th and height fraction t (0 foot, 1 top). Shared with the mesh builder. */
export function radius(s: Struct, th: number, t: number): number {
  const c = Math.abs(Math.cos(th)) / s.rx, n = Math.abs(Math.sin(th)) / s.ry, p = s.kind === 'tower' ? 2 : s.kind === 'wall' ? 7 : 3.4;
  const base = 1 / Math.pow(Math.pow(c, p) + Math.pow(n, p), 1 / p);
  if (s.kind === 'tower') return base * (t < .06 ? 1.1 : t > .86 ? 1.05 : 1 - .06 * t);
  if (s.kind === 'wall') return base * (t < .08 ? 1.05 : 1);
  const w = 1 + wob(th, s.seed) * .16;
  if (s.kind === 'spire') return base * w * (t < .1 ? 1.5 - 4 * t : 1.1 - .42 * t);
  const ledge = t > .62 ? .93 : t > .34 ? .975 : 1;
  return base * w * (t < .14 ? 1.24 - 1.7 * t : 1 * ledge);
}
export function topOf(s: Struct, th: number): number {
  if (s.kind === 'tower') return s.h * (s.h < s.full ? .8 + .2 * wob(th, s.seed + 9) : .93 + .07 * Math.sign(Math.sin(th * 14)));
  if (s.kind === 'wall') return s.h;
  return s.h * (1 + .028 * wob(th * 1.3, s.seed + 3));
}
export function layout(seed: number): { structs: Struct[]; flip: number } {
  const r = rng(seed + 77), j = (k: number) => (r() * 2 - 1) * k, flip = seed % 2 ? -1 : 1;
  const mk = (kind: Kind, x: number, y: number, rx: number, ry: number, h: number, hop = false): Struct => ({ kind, x: x * flip, y, rx, ry, h, full: h, seed: r() * 6, hop });
  return { flip, structs: [
    mk('wall', 31, 33, 41, 4.5, 14.5),
    mk('butte', -30 + j(2), 97 + j(3), 18, 13, 34, true),
    mk('tower', 30 + j(3), 152 + j(3), 17, 17, 36, true),
    mk('butte', -29 + j(3), 205 + j(3), 18, 12, 33, true),
    mk('butte', 29 + j(3), 257 + j(3), 18, 12, 32, true),
    mk('spire', 15 + j(2), 86 + j(3), 8, 7.5, 24),
    mk('spire', -34 + j(2), 158 + j(3), 7.5, 7, 19),
    mk('spire', 36 + j(2), 208 + j(3), 7.5, 7, 19),
  ] };
}

export class Sim {
  seed: number; rand: () => number; t = 0; over: '' | 'win' | 'lose' = ''; overT = 0;
  structs: Struct[]; flip: number;
  a: number; cot: number; ta: number; tcot: number; held = false; ref = 1; touched = false; aVel = 0; cVel = 0;
  H = new Float32Array(GW * GH); mask = new Float32Array(GW * GH); ceil = new Float32Array(GW * GH);
  private soon = new Float32Array(GW * GH); private lines = new Float32Array(1600);
  // soldiers: 0..ARMY-1 ours, then theirs
  n: number; px: Float32Array; py: Float32Array; vx: Float32Array; vy: Float32Array; lit: Float32Array; state: Uint8Array; dead: Float32Array; spd: Float32Array;
  sx: Float32Array; sy: Float32Array; bat: Int8Array; // 0 alive, 1 dead, 2 inside
  batts: Batt[] = []; alive = ARMY; inside = 0; foes = 0; foes0 = 0; litNow = 0; front = 0; mid = 0;
  events: Ev[] = []; airship = { on: false, x: 0, y: 284, alt: 34, rx: 25, ry: 9.5, v: 0 }; shellT = 0; brokeT = 0;
  private V = new Int32Array(FW * FH); private fx = new Float32Array(FW * FH); private fy = new Float32Array(FW * FH);
  private fcost = new Uint8Array(FW * FH); private next = new Int32Array(FW * FH * 9); private node = new Int32Array(FW * FH * 9); private head = new Int32Array(14000);
  private hashH = new Int32Array(96 * 240); private hashN: Int32Array; private cO = new Int16Array(24 * 60); private cE = new Int16Array(24 * 60);
  private den = new Float32Array(FW * FH); private den2 = new Float32Array(FW * FH);
  tick = 0;
  constructor(seed = 1) {
    this.seed = seed; this.rand = rng(seed); const L = layout(seed); this.structs = L.structs; this.flip = L.flip;
    this.a = this.ta = 38 * D2R * L.flip; this.cot = this.tcot = 1 / Math.tan(27 * D2R);
    const spec: [number, number, number, number][] = [[5, 44, 13, 230], [2, 36, 22, 260], [6, 26, 12, 150], [3, 34, 20, 240], [7, 26, 12, 150], [4, 34, 18, 200]];
    const foes = spec.reduce((s, b) => s + b[3], 0); this.n = ARMY + foes; this.foes = this.foes0 = foes;
    const f = () => new Float32Array(this.n);
    this.px = f(); this.py = f(); this.vx = f(); this.vy = f(); this.lit = f(); this.dead = f(); this.spd = f(); this.sx = f(); this.sy = f();
    this.state = new Uint8Array(this.n); this.bat = new Int8Array(this.n).fill(-1); this.hashN = new Int32Array(this.n);
    this.raster(); this.shade();
    const spots: number[] = [];
    for (let y = -22; y < 34; y += .74) for (let x = -20; x < 60; x += .74) { const X = x * L.flip; if (this.shaded(X, y) > .9 && this.hAt(X, y) < .3) spots.push(X, y); }
    // men fill the best-covered ground nearest the way out
    const idx = Array.from({ length: spots.length / 2 }, (_, i) => i).sort((p, q) => (spots[p * 2] * L.flip * .8 - spots[p * 2 + 1] * .5) - (spots[q * 2] * L.flip * .8 - spots[q * 2 + 1] * .5));
    for (let i = 0; i < ARMY; i++) { const k = idx[i % idx.length]; this.px[i] = spots[k * 2] + (this.rand() - .5) * .5; this.py[i] = spots[k * 2 + 1] + (this.rand() - .5) * .5; this.spd[i] = 11 + this.rand() * 2.6; }
    let i = ARMY;
    spec.forEach(([s, r, cols, n], b) => {
      this.batts.push({ s, r, cols, n0: n, first: i, alive: n });
      for (let k = 0; k < n; k++, i++) { this.bat[i] = b; this.sx[i] = ((k % cols) - (cols - 1) / 2) * 1.02 + (this.rand() - .5) * .4; this.sy[i] = (Math.floor(k / cols) - n / cols / 2) * 1.12 + (this.rand() - .5) * .4; this.spd[i] = (b ? 4.6 : 3.2) + this.rand() * 2; const p = this.slot(i); this.px[i] = p[0]; this.py[i] = p[1]; }
    });
    this.flow();
  }
  private slot(i: number): [number, number] {
    const b = this.batts[this.bat[i]], s = this.structs[b.s], L = s.h * this.cot, ry = Math.max(s.rx, s.ry);
    const r = Math.max(ry + 9, Math.min(b.r, L - 11)), d = Math.max(ry + 1.5, r + this.sy[i]), sa = Math.sin(this.a), ca = Math.cos(this.a);
    return [s.x + sa * d + ca * this.sx[i], s.y - ca * d + sa * this.sx[i]];
  }
  raster() {
    const H = this.H; H.fill(0);
    for (const s of this.structs) {
      const R = Math.max(s.rx, s.ry) * 1.45;
      for (let gy = Math.max(0, Math.floor(s.y - R - Y0)); gy < Math.min(GH, s.y + R - Y0); gy++) for (let gx = Math.max(0, Math.floor(s.x - R - X0)); gx < Math.min(GW, s.x + R - X0); gx++) {
        const dx = gx + X0 + .5 - s.x, dy = gy + Y0 + .5 - s.y, rho = Math.hypot(dx, dy), th = Math.atan2(dy, dx), top = topOf(s, th);
        for (let k = 24; k >= 0; k--) if (radius(s, th, k / 24) >= rho) { const i = gy * GW + gx; H[i] = Math.max(H[i], Math.max(.9, top * k / 24)); break; }
      }
    }
    for (const w of WALLS) for (let gy = 0; gy < GH; gy++) for (let gx = 0; gx < GW; gx++) { const x = gx + X0 + .5, y = gy + Y0 + .5; if (x > w.x0 && x < w.x1 && y > w.y0 && y < w.y1) H[gy * GW + gx] = Math.max(H[gy * GW + gx], w.h); }
  }
  /** Sweep the height grid once along the light: exact, no smear, one pass over the cells. */
  shade(a = this.a, cot = this.cot, mask = this.mask, ceil: Float32Array | null = this.ceil) {
    const H = this.H, S = this.lines, OFF = 720, ta = Math.tan(a), drop = 1 / cot / Math.cos(a); S.fill(0);
    for (let k = 0; k < GH; k++) {
      const gy = GH - 1 - k, sh = k * ta, fl = Math.floor(sh), f = sh - fl, row = gy * GW; // line j sits at x = j + sh
      for (let gx = -1; gx < GW; gx++) { // cell pair gx,gx+1 holds line j = gx - fl
        const j = gx - fl + OFF, h0 = gx < 0 ? 0 : H[row + gx], h1 = gx + 1 >= GW ? 0 : H[row + gx + 1], h = h0 + (h1 - h0) * f, s = S[j] - drop; S[j] = s > h ? s : h;
      }
      for (let gx = 0; gx < GW; gx++) {
        const j = gx - fl + OFF, s1 = S[j], s0 = S[j - 1], m1 = s1 > 1.2 ? 1 : s1 > 0 ? s1 / 1.2 : 0, m0 = s0 > 1.2 ? 1 : s0 > 0 ? s0 / 1.2 : 0;
        mask[row + gx] = m1 + (m0 - m1) * f; if (ceil) ceil[row + gx] = Math.max(0, s1 + (s0 - s1) * f);
      }
    }
    const A = this.airship;
    if (A.on) {
      const cx = A.x + Math.sin(a) * A.alt * cot, cy = A.y - Math.cos(a) * A.alt * cot;
      for (let gy = Math.max(0, Math.floor(cy - 14 - Y0)); gy < Math.min(GH, cy + 14 - Y0); gy++) for (let gx = Math.max(0, Math.floor(cx - 30 - X0)); gx < Math.min(GW, cx + 30 - X0); gx++) {
        const dx = (gx + X0 + .5 - cx) / A.rx, dy = (gy + Y0 + .5 - cy) / A.ry, q = (1.08 - Math.sqrt(dx * dx + dy * dy)) * 6; if (q > 0) mask[gy * GW + gx] = Math.max(mask[gy * GW + gx], Math.min(1, q));
      }
    }
  }
  shaded(x: number, y: number) {
    let gx = x - X0 - .5, gy = y - Y0 - .5; gx = gx < 0 ? 0 : gx > GW - 1.01 ? GW - 1.01 : gx; gy = gy < 0 ? 0 : gy > GH - 1.01 ? GH - 1.01 : gy;
    const ix = gx | 0, iy = gy | 0, u = gx - ix, v = gy - iy, i = iy * GW + ix, m = this.mask;
    return (m[i] * (1 - u) + m[i + 1] * u) * (1 - v) + (m[i + GW] * (1 - u) + m[i + GW + 1] * u) * v;
  }
  hAt(x: number, y: number) { const gx = Math.floor(x - X0), gy = Math.floor(y - Y0); return gx < 0 || gy < 0 || gx >= GW || gy >= GH ? 99 : this.H[gy * GW + gx]; }
  /** One flow map for the whole army: Dijkstra from every dark cell, dark is cheap to cross, sunlight very dear. */
  flow(mask = this.mask) {
    const V = this.V, H = this.H, C = this.fcost, B = this.head, nx = this.next, nd = this.node, BN = B.length, E = this.den2, F = this.den; B.fill(-1); let cnt = 0;
    const push = (c: number, v: number) => { if (v < BN && v < V[c] && cnt < nd.length) { V[c] = v; nd[cnt] = c; nx[cnt] = B[v]; B[v] = cnt++; } };
    V.fill(1e9);
    for (let y = 0; y < FH; y++) for (let x = 0; x < FW; x++) {
      const i = y * 2 * GW + x * 2, c = y * FW + x, h = Math.max(H[i], H[i + 1], H[i + GW], H[i + GW + 1]), m = (mask[i] + mask[i + 1] + mask[i + GW] + mask[i + GW + 1]) / 4;
      C[c] = h > .8 ? 90 : m > .6 ? 1 : 46; E[c] = h > .8 || m > .6 ? 1 : 0;
    }
    // how deep in the dark each square is (box blur, 14 m): men keep to the middle of a road and rest well inside
    for (let y = 0; y < FH; y++) { let q = 0; const o = y * FW; for (let x = -3; x < FW; x++) { if (x + 3 < FW) q += E[o + x + 3]; if (x - 4 >= 0) q -= E[o + x - 4]; if (x >= 0) F[o + x] = q; } }
    for (let x = 0; x < FW; x++) { let q = 0; for (let y = -3; y < FH; y++) { if (y + 3 < FH) q += F[(y + 3) * FW + x]; if (y - 4 >= 0) q -= F[(y - 4) * FW + x]; if (y >= 0) E[y * FW + x] = 1 - q / 49; } }
    for (let y = 0; y < FH; y++) for (let x = 0; x < FW; x++) {
      const c = y * FW + x; if (C[c] === 90) continue; const m = C[c] === 1 ? 1 : 0; if (m) C[c] = 1 + Math.round(3 * E[c]);
      const wy = y * 2 + 1 + Y0, wx = x * 2 + 1 + X0;
      if (wy > WALL_Y - 5) { for (const g of GATES) if (Math.abs(wx - g) < 8) push(c, 0); }
      if (m > .6) push(c, Math.round(200 + 6 * (WALL_Y - wy) + .6 * Math.abs(wx) + 260 * E[c]));
    }
    for (let v = 0; v < BN; v++) for (let e = B[v]; e >= 0; e = nx[e]) {
      const c = nd[e]; if (V[c] !== v) continue; const x = c % FW, y = (c / FW) | 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { if (!dx && !dy) continue; const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= FW || Y >= FH) continue; const q = Y * FW + X; if (C[c] === 90 && C[q] !== 90) continue; push(q, v + (dx && dy ? 6 : 4) * C[q]); }
    }
    for (let y = 0; y < FH; y++) for (let x = 0; x < FW; x++) {
      const c = y * FW + x; let bx = 0, by = 0, bv = V[c];
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= FW || Y >= FH) continue; const v = V[Y * FW + X] + (dx && dy ? 1 : 0); if (v < bv) { bv = v; bx = dx; by = dy; } }
      const l = bx && by ? .7071 : 1; this.fx[c] = bx * l; this.fy[c] = by * l;
    }
  }
  /** Value of the flow map under a point: lower is nearer the citadel. For bots. */
  value(x: number, y: number) { const X = Math.min(FW - 1, Math.max(0, (x - X0) >> 1)), Y = Math.min(FH - 1, Math.max(0, (y - Y0) >> 1)); return this.V[Y * FW + X]; }
  get el() { return Math.atan(1 / this.cot) / D2R; }
  tip(s = this.structs[this.ref]): [number, number] { return [s.x + Math.sin(this.a) * s.h * this.cot, s.y - Math.cos(this.a) * s.h * this.cot]; }
  // --- input: a relative drag, in metres on the ground, moves the leading shadow's tip
  grab() { if (this.over) return; this.held = true; this.touched = true; this.ta = this.a; this.tcot = this.cot; }
  drag(dx: number, dy: number) {
    const s = this.structs[this.ref]; let x = Math.sin(this.ta) * s.h * this.tcot + dx, y = Math.cos(this.ta) * s.h * this.tcot - dy;
    if (y < 4) y = 4; this.aim(Math.atan2(x, y), Math.hypot(x, y) / s.h);
  }
  release() { this.held = false; }
  aim(a: number, cot: number) { this.ta = Math.max(-AMAX, Math.min(AMAX, a)); this.tcot = Math.max(1 / Math.tan(elMaxAt(this.t) * D2R), Math.min(1 / Math.tan(elMinAt(this.t) * D2R), cot)); }
  private ev(type: Ev['type'], x: number, y: number, n?: number) { if (this.events.length < 400) this.events.push({ type, x, y, n }); }
  step() {
    this.tick++; this.t += DT; const { px, py, vx, vy, lit, state, rand } = this, t = this.t;
    if (this.over) this.overT += DT;
    // sun
    const cmin = 1 / Math.tan(elMaxAt(t) * D2R); if (this.tcot < cmin) this.tcot = cmin;
    const ma = 58 * D2R * DT, mc = 1.9 * DT, ea = (this.ta - this.a) * .2, ec = (this.tcot - this.cot) * .2, a0 = this.a, c0 = this.cot;
    this.a += Math.max(-ma, Math.min(ma, ea)); this.cot += Math.max(-mc, Math.min(mc, ec)); this.aVel = (this.a - a0) / DT; this.cVel = (this.cot - c0) / DT;
    // day's events
    const T2 = this.structs[2], A = this.airship;
    if (t > 46 && T2.h === T2.full && !this.over) { if (!this.shellT) this.shellT = t; if (this.tick % 34 === 0) this.ev('shell', T2.x + (rand() - .5) * 18, T2.y); if (t > this.shellT + 3.4) { T2.h = 17; this.brokeT = t; this.raster(); this.ev('break', T2.x, T2.y); } }
    if (t > 56 && !A.on && A.v === 0) { A.on = true; A.v = 4.6 * this.flip; A.x = -76 * this.flip; A.y = 284; this.ev('airship', A.x, A.y); }
    if (A.on) { A.x += A.v * DT; if (Math.abs(A.x) > 110) A.on = false; }
    this.shade(); if (this.over === 'win') this.soon.fill(1);
    if (this.tick % 5 === 0) { // men read the moving light: ground about to be lit counts as dear already
      const w = .45, fa = this.a + this.aVel * w, fc = Math.max(.5, this.cot + this.cVel * w);
      if (this.over === 'win') this.flow(this.soon); else if (Math.abs(this.aVel) + Math.abs(this.cVel) > .02) { this.shade(Math.max(-AMAX, Math.min(AMAX, fa)), fc, this.soon, null); for (let i = 0; i < this.soon.length; i++) if (this.mask[i] < this.soon[i]) this.soon[i] = this.mask[i]; this.flow(this.soon); } else this.flow();
    }
    // who is near whom
    const cO = this.cO, cE = this.cE; if (this.tick % 6 === 0) { cO.fill(0); cE.fill(0); for (let i = 0; i < this.n; i++) if (!state[i]) { const c = (((py[i] - Y0) / 6) | 0) * 24 + (((px[i] - X0) / 6) | 0); i < ARMY ? cO[c]++ : cE[c]++; } }
    const near = (g: Int16Array, x: number, y: number) => { const X = ((x - X0) / 6) | 0, Y = ((y - Y0) / 6) | 0; let s = 0; for (let j = Math.max(0, Y - 1); j <= Math.min(59, Y + 1); j++) for (let i = Math.max(0, X - 1); i <= Math.min(23, X + 1); i++) s += g[j * 24 + i]; return s; };
    // crowd pressure: how full each 2 m square is, blurred, pushes men outwards so a column fills its road
    const D = this.den, E = this.den2; D.fill(0); for (let i = 0; i < ARMY; i++) if (!state[i]) D[(((py[i] - Y0) / 2) | 0) * FW + (((px[i] - X0) / 2) | 0)]++;
    for (let y = 1; y < FH - 1; y++) for (let x = 1; x < FW - 1; x++) { const c = y * FW + x; E[c] = (D[c] * 2 + D[c - 1] + D[c + 1] + D[c - FW] + D[c + FW]) / 6; }
    for (let y = 1; y < FH - 1; y++) for (let x = 1; x < FW - 1; x++) { const c = y * FW + x; D[c] = (E[c] * 2 + E[c - 1] + E[c + 1] + E[c - FW] + E[c + FW]) / 6; }
    // neighbours
    const hh = this.hashH, hn = this.hashN, HW = 96; hh.fill(-1);
    for (let i = 0; i < ARMY; i++) if (!state[i]) { const c = (((py[i] - Y0) / 1.5) | 0) * HW + (((px[i] - X0) / 1.5) | 0); hn[i] = hh[c]; hh[c] = i; }
    let litNow = 0; const fire = Math.min(1.7, 680 / (this.litNow + 1)); // their guns are many, not endless
    const par = this.tick & 1; const ys: number[] = [];
    for (let i = 0; i < ARMY; i++) {
      if (state[i]) continue; let x = px[i], y = py[i];
      const m = this.over === 'win' ? 1 : this.shaded(x, y), dark = m > .5; if (dark) lit[i] = Math.max(0, lit[i] - 2 * DT); else { lit[i] += DT; litNow++; }
      const X = Math.min(FW - 2, Math.max(0, (x - X0) / 2 - .5)), Y = Math.min(FH - 2, Math.max(0, (y - Y0) / 2 - .5)), ix = X | 0, iy = Y | 0, u = X - ix, v = Y - iy, c = iy * FW + ix, fx = this.fx, fy = this.fy;
      let dx = (fx[c] * (1 - u) + fx[c + 1] * u) * (1 - v) + (fx[c + FW] * (1 - u) + fx[c + FW + 1] * u) * v, dy = (fy[c] * (1 - u) + fy[c + 1] * u) * (1 - v) + (fy[c + FW] * (1 - u) + fy[c + FW + 1] * u) * v;
      if (dark) { const w = ((i * .61803) % 1 - .5) * .7, q = dx; dx -= dy * w; dy += q * w; } // everyone picks his own line
      const sp = this.spd[i] * (dark ? 1 : 1.22);
      if ((i & 1) === par) { // crowd pressure
        let sx = 0, sy = 0, k = 0; const hx = ((x - X0) / 1.5) | 0, hy = ((y - Y0) / 1.5) | 0;
        for (let j = hy > 0 ? hy - 1 : 0; j <= hy + 1 && j < 240; j++) for (let q = hx > 0 ? hx - 1 : 0; q <= hx + 1 && q < HW; q++) for (let o = hh[j * HW + q]; o >= 0 && k < 14; o = hn[o]) { if (o === i) continue; const ax = x - px[o], ay = y - py[o], d2 = ax * ax + ay * ay; if (d2 < .72 && d2 > 1e-6) { const d = Math.sqrt(d2), w = (.85 - d) / d; sx += ax * w; sy += ay * w; k++; } }
        this.sx[i] = sx; this.sy[i] = sy;
      }
      let ox = D[c] - D[c + 1] + D[c + FW] - D[c + FW + 1], oy = D[c] + D[c + 1] - D[c + FW] - D[c + FW + 1]; ox *= 1.7; oy *= 1.7;
      const al = ox * dx + oy * dy; if (al < 0) { ox -= al * dx * .7; oy -= al * dy * .7; } const om = Math.hypot(ox, oy); if (!dark) { ox *= .15; oy *= .15; } if (om > 8) { ox *= 8 / om; oy *= 8 / om; }
      const gx = dx * sp, gy = dy * sp, qx = this.sx[i] * (dark ? 12 : 4) + ox, qy = this.sy[i] * (dark ? 12 : 4) + oy;
      vx[i] += (gx + qx - vx[i]) * .16; vy[i] += (gy + qy - vy[i]) * .16;
      const vm = Math.hypot(vx[i], vy[i]); if (vm > 20) { vx[i] *= 20 / vm; vy[i] *= 20 / vm; }
      let nx = x + vx[i] * DT, ny = y + vy[i] * DT;
      // edge men balk: nobody is shoved out of the dark unless he chose to dash
      if (dark && m < .97) { const ah = this.shaded(x + (nx - x) * 5, y + (ny - y) * 5); if (ah < .5 && this.shaded(x + dx * 2, y + dy * 2) > .5) { nx = x + gx * DT * .5; ny = y + gy * DT * .5; vx[i] *= .5; vy[i] *= .5; } }
      const here = this.hAt(x, y) > .8;
      if (!here && this.hAt(nx, ny) > .8) { if (this.hAt(nx, y) <= .8) ny = y; else if (this.hAt(x, ny) <= .8) nx = x; else { nx = x; ny = y; } }
      px[i] = nx = Math.max(X0 + 2, Math.min(X0 + GW - 2, nx)); py[i] = ny = Math.max(Y0 + 2, ny);
      if (ny > WALL_Y - 6) { let g = 0; for (const q of GATES) if (Math.abs(nx - q) < 9) g = 1; if (g) { state[i] = 2; this.inside++; this.dead[i] = t; if (this.inside % 8 === 0) this.ev('enter', nx, ny); continue; } }
      let hz = lit[i] > .5 ? fire : 0; if (this.tick % 6 === i % 6) { const e = near(cE, nx, ny); if (e && this.over !== 'win') { if (rand() < Math.min(.32, e * .0016) * DT * 6) { this.kill(i, 'clash'); continue; } } }
      if (hz && rand() < hz * DT) { this.kill(i, 'kill'); continue; }
      if ((i & 31) === 0) ys.push(ny);
    }
    this.litNow = litNow;
    for (let i = ARMY; i < this.n; i++) {
      if (state[i]) continue; const b = this.batts[this.bat[i]], p = this.slot(i), x = px[i], y = py[i], dx = p[0] - x, dy = p[1] - y, d = Math.hypot(dx, dy), sp = Math.min(this.spd[i], d * 4);
      const k = d > .05 ? sp / d : 0; vx[i] += (dx * k - vx[i]) * .15; vy[i] += (dy * k - vy[i]) * .15; px[i] += vx[i] * DT; py[i] += vy[i] * DT;
      const dark = this.shaded(px[i], py[i]) > .5; lit[i] = dark ? Math.max(0, lit[i] - 2 * DT) : lit[i] + DT;
      let hz = this.over === 'win' ? 1.4 : lit[i] > .22 ? 3 : 0; if (this.tick % 6 === i % 6) { const o = near(cO, px[i], py[i]); if (o && rand() < Math.min(1.2, o * .004) * DT * 6) { this.killFoe(i, b); continue; } }
      if (hz && this.touched && rand() < hz * DT) this.killFoe(i, b);
    }
    ys.sort((p, q) => q - p); if (ys.length) { this.front = ys[Math.floor(ys.length * .3)]; this.mid = ys[Math.floor(ys.length * .5)]; }
    // the next tower is the one that leads
    let ref = 4; for (const k of [4, 3, 2, 1]) { const s = this.structs[k]; let c = 0; for (const y of ys) if (y > s.y - 24) c++; if (this.inside < 1 && c < ys.length * .22) ref = k; }
    if (!this.held) { if (ref !== this.ref && ref > this.ref) this.ev('link', this.structs[this.ref].x, this.structs[this.ref].y, this.ref); this.ref = Math.max(ref, this.ref); }
    if (!this.over) {
      if (this.inside >= NEED) { this.over = 'win'; this.ev('win', 0, WALL_Y); }
      else if (this.alive < NEED || t >= DAY) { this.over = 'lose'; this.ev('lose', 0, 0); }
    }
  }
  private kill(i: number, why: 'kill' | 'clash') { this.state[i] = 1; this.dead[i] = this.t; this.alive--; this.ev(why, this.px[i], this.py[i]); }
  private killFoe(i: number, b: Batt) { this.state[i] = 1; this.dead[i] = this.t; b.alive--; this.foes--; this.ev('foe', this.px[i], this.py[i]); }
  get score() { return this.over === 'win' ? this.alive : this.inside; }
}
