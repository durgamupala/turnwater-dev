// Tidewright water: a heightfield wave simulation plus a current (flow) field on one square grid.
// The player bends water by dragging: each drag segment raises a ridge of water and pushes the current along it.
// Everything here is plain numbers so it runs the same on every phone and can be rewound (snapshot/restore).

export const N = 128;            // grid cells per side
export const SIZE = 160;         // metres the grid covers
export const CELL = SIZE / N;

export class Sea {
  h = new Float32Array(N * N);     // height now (m)
  hp = new Float32Array(N * N);    // height one step ago
  u = new Float32Array(N * N);     // current, x (m/s)
  v = new Float32Array(N * N);     // current, z (m/s)
  private tmp = new Float32Array(N * N);
  c2 = 0.18;                       // wave speed squared (in cells per step)
  damp = 0.992;

  step(dt: number) {
    const { h, hp, tmp } = this;
    // Wave equation, explicit, fixed edges absorb a little.
    for (let j = 1; j < N - 1; j++) {
      for (let i = 1; i < N - 1; i++) {
        const k = j * N + i;
        const lap = h[k - 1] + h[k + 1] + h[k - N] + h[k + N] - 4 * h[k];
        tmp[k] = (2 * h[k] - hp[k] + this.c2 * lap) * this.damp;
      }
    }
    // Soft absorbing border so waves do not bounce back from the edge of the world.
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
      const e = Math.min(i, j, N - 1 - i, N - 1 - j);
      if (e < 10) tmp[j * N + i] *= 0.9 + 0.01 * e;
    }
    this.hp.set(h); this.h.set(tmp);
    // Current: relaxes slowly back to calm, spreads a little.
    const { u, v } = this;
    const keep = Math.pow(0.7, dt);
    for (let j = 1; j < N - 1; j++) for (let i = 1; i < N - 1; i++) {
      const k = j * N + i;
      tmp[k] = (u[k] * 4 + u[k - 1] + u[k + 1] + u[k - N] + u[k + N]) / 8 * keep;
    }
    u.set(tmp);
    for (let j = 1; j < N - 1; j++) for (let i = 1; i < N - 1; i++) {
      const k = j * N + i;
      tmp[k] = (v[k] * 4 + v[k - 1] + v[k + 1] + v[k - N] + v[k + N]) / 8 * keep;
    }
    v.set(tmp);
  }

  /** Bend the water along a drag from (x0,z0) to (x1,z1) in metres; power 0..1 grows with finger speed. */
  bend(x0: number, z0: number, x1: number, z1: number, power: number) {
    const dx = x1 - x0, dz = z1 - z0, len = Math.hypot(dx, dz) || 1e-6;
    const nx = dx / len, nz = dz / len;
    const R = 7;                                     // ridge half-width (m)
    const lift = 0.9 * power, push = 9 * power;
    const ia = Math.max(1, Math.floor((Math.min(x0, x1) - R) / CELL + N / 2)), ib = Math.min(N - 2, Math.ceil((Math.max(x0, x1) + R) / CELL + N / 2));
    const ja = Math.max(1, Math.floor((Math.min(z0, z1) - R) / CELL + N / 2)), jb = Math.min(N - 2, Math.ceil((Math.max(z0, z1) + R) / CELL + N / 2));
    for (let j = ja; j <= jb; j++) for (let i = ia; i <= ib; i++) {
      const px = (i - N / 2) * CELL, pz = (j - N / 2) * CELL;
      const t = Math.max(0, Math.min(1, ((px - x0) * dx + (pz - z0) * dz) / (len * len)));
      const d = Math.hypot(px - (x0 + dx * t), pz - (z0 + dz * t));
      if (d > R) continue;
      const w = Math.exp(-(d * d) / (R * R * 0.35));
      const k = j * N + i;
      this.h[k] += lift * w * Math.max(0, 1 - this.h[k] / 2.6);   // water piles up to about a man's height, no more
      this.u[k] += nx * push * w * 0.6; this.v[k] += nz * push * w * 0.6;
      const sp = Math.hypot(this.u[k], this.v[k]); if (sp > 14) { this.u[k] *= 14 / sp; this.v[k] *= 14 / sp; }
    }
  }

  /** A sudden push of water, e.g. something heavy falling in. */
  splash(x: number, z: number, amount: number, r = 4) {
    const ci = Math.round(x / CELL + N / 2), cj = Math.round(z / CELL + N / 2), rr = Math.ceil(r / CELL);
    for (let j = cj - rr; j <= cj + rr; j++) for (let i = ci - rr; i <= ci + rr; i++) {
      if (i < 1 || j < 1 || i > N - 2 || j > N - 2) continue;
      const d = Math.hypot(i - ci, j - cj) * CELL;
      if (d < r) this.h[j * N + i] -= amount * (1 - d / r);
    }
  }

  private idx(x: number, z: number) {
    const fx = x / CELL + N / 2, fz = z / CELL + N / 2;
    const i = Math.max(1, Math.min(N - 3, Math.floor(fx))), j = Math.max(1, Math.min(N - 3, Math.floor(fz)));
    return { i, j, a: Math.max(0, Math.min(1, fx - i)), b: Math.max(0, Math.min(1, fz - j)) };
  }
  private lerp(f: Float32Array, x: number, z: number) {
    const { i, j, a, b } = this.idx(x, z), k = j * N + i;
    return (f[k] * (1 - a) + f[k + 1] * a) * (1 - b) + (f[k + N] * (1 - a) + f[k + N + 1] * a) * b;
  }
  height(x: number, z: number) { return this.lerp(this.h, x, z); }
  current(x: number, z: number): [number, number] { return [this.lerp(this.u, x, z), this.lerp(this.v, x, z)]; }
  slope(x: number, z: number): [number, number] {
    const e = CELL;
    return [(this.height(x + e, z) - this.height(x - e, z)) / (2 * e), (this.height(x, z + e) - this.height(x, z - e)) / (2 * e)];
  }

  snapshot() { return [this.h.slice(), this.hp.slice(), this.u.slice(), this.v.slice()]; }
  restore(s: Float32Array[]) { this.h.set(s[0]); this.hp.set(s[1]); this.u.set(s[2]); this.v.set(s[3]); }
}
