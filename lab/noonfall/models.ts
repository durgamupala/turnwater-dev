import * as THREE from 'three';
import { radius, topOf, WALLS, WALL_Y, GATES, type Struct, rng } from './sim.ts';
type G = THREE.BufferGeometry;
class MB { p: number[] = []; a: number[] = []; // a: part tag
  tri(a: number[], b: number[], c: number[], t: number) { this.p.push(...a, ...b, ...c); this.a.push(t, t, t); }
  quad(a: number[], b: number[], c: number[], d: number[], t: number) { this.tri(a, b, c, t); this.tri(a, c, d, t); }
  box(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, t: number, caps = true) {
    const P = (x: number, y: number, z: number) => [x, y, z];
    this.quad(P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1), t); this.quad(P(x1, y0, z0), P(x0, y0, z0), P(x0, y1, z0), P(x1, y1, z0), t);
    this.quad(P(x1, y0, z1), P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), t); this.quad(P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1), P(x0, y1, z0), t); if (caps) this.quad(P(x0, y1, z1), P(x1, y1, z1), P(x1, y1, z0), P(x0, y1, z0), t); }
  geo(smooth = false): G { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('part', new THREE.Float32BufferAttribute(this.a, 1)); g.computeVertexNormals(); void smooth; return g; }
}
/** One soldier, 3.2 m at game scale, facing +z. Parts: 0 cape/body, 1 left leg, 2 right leg, 3 head, 4 rifle, 5 pack. About 44 triangles. */
export function soldier(): G {
  const m = new MB(); m.box(-.34, -.06, 0, 1.35, -.14, .16, 1, false); m.box(.06, .34, 0, 1.35, -.14, .16, 2, false);
  const N = 6, ring = (y: number, rx: number, rz: number, oz: number) => Array.from({ length: N }, (_, i) => { const t = i / N * Math.PI * 2 + .26; return [Math.sin(t) * rx, y, Math.cos(t) * rz + oz]; });
  const A = ring(1.02, .6, .5, -.2), B = ring(2.55, .5, .3, 0), C = ring(2.72, .16, .14, .02);
  for (let i = 0; i < N; i++) { const j = (i + 1) % N; m.quad(A[i], A[j], B[j], B[i], 0); m.tri(B[i], B[j], C[i], 0); }
  const H = ring(2.94, .26, .28, .04), t = [0, 3.24, 0], b = [0, 2.64, .04]; for (let i = 0; i < N; i += 1) { const j = (i + 1) % N; m.tri(H[i], H[j], t, 3); if (i % 2) m.tri(b, H[j], H[i], 3); }
  m.quad([.42, 1.3, .1], [.54, 1.3, .1], [.62, 3.35, -.12], [.5, 3.35, -.12], 4); m.quad([.54, 1.3, .1], [.42, 1.3, .1], [.5, 3.35, -.12], [.62, 3.35, -.12], 4);
  return m.geo();
}
export function flag(): G { const m = new MB(); m.box(-.07, .07, 0, 8.6, -.07, .07, 4, false); const N = 7; for (let i = 0; i < N; i++) { const a = i / N * 3.6, b = (i + 1) / N * 3.6, y0 = 8.4, y1 = 5.7 + .0; m.quad([a, y1 + a * .12, 0], [b, y1 + b * .12, 0], [b, y0 - b * .1, 0], [a, y0 - a * .1, 0], 0); } return m.geo(); }
/** Butte, tower or spire: the same outline function the shade grid was cut from. */
export function structure(s: Struct, h = s.h, from = 0): G {
  const seg = s.kind === 'spire' ? 40 : s.kind === 'tower' ? 140 : 88, rows = s.kind === 'spire' ? 14 : 22, P: number[] = [], I: number[] = [], q: Struct = { ...s, h };
  const T: number[] = []; for (let r = 0; r <= rows; r++) T.push(from + (1 - from) * (r / rows)); if (s.kind === 'butte') T.push(.341, .345, .621, .625); if (s.kind === 'wall') return wall(s); if (s.kind === 'tower') T.push(.861, .865, .061); const ts = [...new Set(T)].filter(t => t >= from).sort((a, b) => a - b);
  const jag = (th: number, y: number) => s.kind === 'tower' ? 0 : (Math.sin(th * 23 + y * .5 + s.seed) * .22 + Math.sin(th * 41 - y * .9) * .16 + Math.sin(y * 1.7 + s.seed) * .2) * (s.kind === 'spire' ? .8 : 1.5);
  for (const t of ts) for (let i = 0; i < seg; i++) { const th = i / seg * Math.PI * 2, top = topOf(q, th), y = top * t, r = radius(q, th, h < s.full && s.kind === 'tower' ? t * h / s.full : t) + jag(th, y) * (t > .03 && t < .99 ? 1 : 0); P.push(Math.cos(th) * r, t === 0 ? -1.5 : y, -Math.sin(th) * r); }
  for (let r = 0; r < ts.length - 1; r++) for (let i = 0; i < seg; i++) { const a = r * seg + i, b = r * seg + (i + 1) % seg, c = a + seg, d = b + seg; I.push(a, b, d, a, d, c); }
  let L = (ts.length - 1) * seg; const tw = s.kind === 'tower', fl = h * .9 - 1.5;
  for (const k of tw ? [.9, .89, .3] : [.93, .8, .55, .28]) { const o = P.length / 3; for (let i = 0; i < seg; i++) { const e = ((ts.length - 1) * seg + i) * 3, x = P[e] * k, z = P[e + 2] * k; P.push(x, tw ? (k === .9 ? P[e + 1] : fl) : h * 1.0 + (P[e + 1] - h) * k * k * k * k * .8 + Math.sin(x * .5 + s.seed) * Math.cos(z * .6) * .8 + (1 - k) * 1.2, z); } for (let i = 0; i < seg; i++) { const j = (i + 1) % seg; I.push(L + i, L + j, o + j, L + i, o + j, o + i); } L = o; }
  const cen = P.length / 3; P.push(0, tw ? fl : h * 1.0 + .9, 0); for (let i = 0; i < seg; i++) I.push(L + i, L + (i + 1) % seg, cen);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); return g;
}
/** The broken curtain wall the army starts behind. Same box as the rule grid. */
function wall(s: Struct): G {
  const m = new MB(), r = rng(7), x0 = -s.rx, x1 = s.rx, z = s.ry; m.box(x0, x1, -1.5, s.h, -z, z, 0);
  for (let x = x0; x < x1 - 2; x += 3.4) { const h = r() > .22 ? 1.7 : .5 * r(); for (const e of [-z + .5, z - .5]) m.box(x, x + 2, s.h - .1, s.h + h, e - .5, e + .5, 0); }
  for (let x = x0 + 3; x < x1; x += 10) for (const e of [-1, 1]) m.box(x - 1, x + 1, -1, s.h - 3, e > 0 ? z : -z - .9, e > 0 ? z + .9 : -z, 0);
  m.box(x0 - .6, x1 + .6, s.h - 2.2, s.h - 1.3, -z - .6, z + .6, 0); return m.geo();
}
/** Citadel: drawn from the same boxes the rule grid holds, with battlements, buttresses and gate arches. */
export function citadel(): G {
  const m = new MB(); const zf = (y: number) => -y;
  const mer = (x0: number, x1: number, y: number, h: number) => { for (let x = x0; x < x1 - .6; x += 3.2) m.box(x, x + 1.9, h - .2, h + 1.7, zf(y) - .5, zf(y) + .5, 0); };
  for (const [i, w] of WALLS.entries()) {
    const ex = i === 0 ? 190 : 0; m.box(w.x0 - ex, w.x1 + ex, -2, w.h, zf(w.y1), zf(w.y0), 0); mer(w.x0 - ex, w.x1 + ex, w.y0 + .4, w.h); if (i) { mer(w.x0, w.x1, w.y1 - .4, w.h); m.box(w.x0 - .7, w.x1 + .7, w.h - 3, w.h - 1.6, zf(w.y1) - .7, zf(w.y0) + .7, 0); }
    if (i === 0) for (let x = -250; x < 250; x += 9) if (!GATES.some(g => Math.abs(g - x) < 10)) m.box(x - .9, x + .9, -1, w.h - 3.4, zf(w.y0), zf(w.y0) + 1.3, 0);
  }
  const k = WALLS[WALLS.length - 1], yb = k.y1; for (const [x, h, r] of [[-29, 20, 5], [27, 22, 5], [-9, 34, 4.2], [8, 30, 3.4], [-62, 19, 7], [64, 21, 7], [-90, 18, 8], [96, 20, 8], [42, 18, 6], [-46, 17, 6]]) { m.box(x - r, x + r, 0, h, zf(yb + 8) - r, zf(yb + 8) + r, 0); mer(x - r, x + r, yb + 8 - r + .4, h); m.box(x - r - .6, x + r + .6, h - 2.6, h - 1.4, zf(yb + 8) - r - .6, zf(yb + 8) + r + .6, 0); }
  for (const g of GATES) { // arch: tag 1 is the dark mouth
    const z = zf(WALL_Y) + .35, N = 10; const pts: number[][] = [[g - 6.5, -1, z], [g + 6.5, -1, z]]; for (let i = 0; i <= N; i++) { const t = i / N * Math.PI; pts.push([g + Math.cos(t) * 6.5, 4 + Math.sin(t) * 4.6, z]); }
    for (let i = 1; i < pts.length - 1; i++) m.tri(pts[0], pts[i], pts[i + 1], 1);
    for (let i = 0; i < N; i++) { const a = i / N * Math.PI, b = (i + 1) / N * Math.PI, R = 7.9; m.quad([g + Math.cos(a) * 6.5, 4 + Math.sin(a) * 4.6, z + .5], [g + Math.cos(a) * R, 4 + Math.sin(a) * (R - 2), z + .5], [g + Math.cos(b) * R, 4 + Math.sin(b) * (R - 2), z + .5], [g + Math.cos(b) * 6.5, 4 + Math.sin(b) * 4.6, z + .5], 0); }
  }
  // long banners, tag 2
  for (const w of WALLS.slice(1, 5)) { const x = (w.x0 + w.x1) / 2, z = zf(w.y0) + .45; for (let i = 0; i < 6; i++) m.quad([x - 2.3, w.h - 3.4 - (i + 1) * 1.8, z], [x + 2.3, w.h - 3.4 - (i + 1) * 1.8, z], [x + 2.3, w.h - 3.4 - i * 1.8, z], [x - 2.3, w.h - 3.4 - i * 1.8, z], 2); }
  return m.geo();
}
export function rock(seed: number): G { const g = new THREE.IcosahedronGeometry(1, 1).toNonIndexed(), r = rng(seed), off: number[] = [r() * 9, r() * 9, r() * 9], p = g.getAttribute('position') as THREE.BufferAttribute; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = 1 + .28 * Math.sin(x * 3.1 + off[0]) * Math.sin(y * 2.7 + off[1]) + .2 * Math.sin(z * 4.3 + off[2] + x * 2); p.setXYZ(i, x * k * 1.15, Math.max(-.3, y * k * .8), z * k); } g.computeVertexNormals(); g.deleteAttribute('uv'); return g; }
export function airship(): G { const pts: THREE.Vector2[] = []; for (let i = 0; i <= 22; i++) { const t = i / 22 * Math.PI; pts.push(new THREE.Vector2(Math.max(.01, Math.pow(Math.sin(t), .75) * 7.4 * (1 - .12 * Math.cos(t))), -Math.cos(t) * 24)); }
  const hull = new THREE.LatheGeometry(pts, 28).toNonIndexed(); hull.rotateZ(Math.PI / 2); hull.deleteAttribute('uv'); const m = new MB(); m.box(-7, 6, -9.6, -7, -1.5, 1.5, 0); m.box(-17, -13.5, -8, -5.4, -1.1, 1.1, 0);
  for (const [y, z] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = [15, y * 5.2, z * 5.2], b = [23.5, y * 2, z * 2], c = [25.5, y * 9.5, z * 9.5], d = [20, y * 9.8, z * 9.8]; m.quad(a, b, c, d, 0); m.quad(d, c, b, a, 0); }
  const n = m.geo(); n.deleteAttribute('part'); const P = [...(hull.getAttribute('position').array as Float32Array), ...(n.getAttribute('position').array as Float32Array)], Nn = [...(hull.getAttribute('normal').array as Float32Array), ...(n.getAttribute('normal').array as Float32Array)];
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(Nn, 3)); return g; }
