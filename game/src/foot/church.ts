import { IVY } from './sprigs';
import { slices } from './slices';
import { fewer, pair } from './weigh';
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { earthy, Leaves } from './yard';

/* The ivy on the church. The church itself, stone by stone, comes baked (tools/game/walkstreet/church.py). s along the street, w across it, as in
   town.ts; its measures: nave wall s 76.5 (w -1 to 8.4), windows 1.5 wide round w 0.7 and 6.1 from y 4.6 up, a pier between them, tower wall s 74.9 (w -6.4 to -1). */
type G = THREE.BufferGeometry;
const dice = (seed: number) => () => (seed = (seed * 16807) % 2147483647) / 2147483647, C = (a: number, b: number, c: number) => new THREE.Color(a, b, c);
const NAVE = 76.5, MID = 3.4;
/** the buttresses, for whoever walks there: s, w, half sizes, height */
export const PIERS: [number, number, number, number, number][] = [[76.0, MID, 0.62, 0.46, 9]];
export function churchwork(wx: (s: number) => number, wz: (w: number) => number, Y: number): THREE.Group {
  const o = new THREE.Group(), r = dice(6007), gs: G[] = [], rr = (a: number, b: number) => a + r() * (b - a); o.name = 'churchwork';
  const lay = (g: G, c: THREE.Color) => { const q = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(q.attributes)) if (k !== 'position' && k !== 'normal') q.deleteAttribute(k); const n = q.getAttribute('position').count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) c.toArray(a, i * 3); q.setAttribute('color', new THREE.BufferAttribute(a, 3)); gs.push(q); };
  // ivy that climbs from two roots beside the piers: shoots that wander up and fork, leaves thick where many shoots lie over each other, dark inside and lit on the outside; nobody lets it grow over the glass
  const ivy = new Leaves(dice(77), IVY), n = new THREE.Vector3(), q = new THREE.Vector3(), stems: G[] = [], CELL = 0.12, FOOT = 0.5;
  for (const [W, lo, hi, tall, shoots, leaves] of [[0.1, -0.95, 2.75, 8.4, 44, 11500], [7.25, 5.6, 7.62, 4.6, 16, 3300]] as const) {
    const pts: [number, number, number][] = [], glass = (w: number, y: number) => y > 4.28 + 0.16 * Math.sin(w * 5.0) + 0.10 * Math.sin(w * 13.0) && y < 10.4 && Math.abs(Math.abs(w - MID) - 2.7) < 0.92 + 0.07 * Math.sin(y * 3.1) + 0.04 * Math.sin(y * 8.3), D = new Map<string, number>(), id = (w: number, y: number) => `${Math.round(w / CELL)},${Math.round(y / CELL)}`, dens = (w: number, y: number) => D.get(id(w, y)) ?? 0;
    for (let k = 0; k < shoots; k++) { let w = W + (r() + r() - 1) * (hi - lo) * 0.42, y = FOOT, a = (r() - 0.5) * 1.5; const far = tall * (0.14 + 0.86 * Math.pow(r(), 1.7)) * (1 - 0.35 * Math.min(1, Math.abs(w - W) / 1.2)), P: THREE.Vector3[] = [];
      while (y < far) { a += (r() - 0.5) * 0.9 - a * 0.10; const dw = Math.sin(a) * 0.11, dy = Math.cos(a) * 0.11; if (w + dw < lo || w + dw > hi || glass(w + dw, y + dy)) { a = (w > MID - 2.7 && w < MID ? -0.8 : w <= MID - 2.7 ? -0.5 : 0.5) * (glass(w + dw, y + dy) ? 1 : -1); w += w < (lo + hi) / 2 && !glass(w + dw, y + dy) ? 0.03 : -0.03; if (glass(w, y + dy)) break; y += 0.05; continue; } w += dw; y += dy; pts.push([w, y, 1 - 0.75 * y / far]); if (y < 3.95) P.push(q.set(wx(NAVE - 0.05), Y + y, wz(w)).clone()); }
      if (P.length > 3 && k < 24) { const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(P), Math.min(30, P.length), k < 9 ? 0.012 + 0.014 * r() : 0.006 + 0.004 * r(), 4); lay(g, C(0.060, 0.046, 0.032).multiplyScalar(rr(0.7, 1.2))); stems.push(gs.pop()!); } }
    for (const [w, y, t] of pts) for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) { const k = id(w + i * CELL, y + j * CELL); D.set(k, (D.get(k) ?? 0) + t * Math.exp(-(i * i + j * j) / 2.2)); }
    const thick = (w: number, y: number) => { const d = dens(w, y); return 0.05 + 0.30 * d / (d + 9) * (0.65 + 0.35 * Math.sin(w * 6.1 + y * 2.3) * Math.sin(y * 5.3 - w * 1.7)); };
    for (let i = 0; i < leaves; i++) { const [pw, py, t] = pts[Math.floor(r() * pts.length)], w = pw + (r() + r() - 1) * 0.30 * (0.35 + t), y = py + (r() + r() - 1) * 0.30; if (y < FOOT + 0.02 || w < lo - 0.1 || w > hi + 0.02 || glass(w, y + 0.06)) continue;
      const H = thick(w, y), k = Math.pow(r(), 0.45), e = CELL; n.set(-1, 0.45 + (thick(w, y - e) - thick(w, y + e)) * 3.2, (thick(w - e, y) - thick(w + e, y)) * -3.2 + (r() - 0.5) * 0.5).normalize(); q.set(wx(NAVE - 0.03 - H * k), Y + y, wz(w));
      const old = r(), sp = i % 3 === 0 && dens(w, y) > 7; /* sprays only where it is thick, single leaves at the edge */ if (sp) q.x += 0.05; (sp ? (...z: [THREE.Vector3, THREE.Vector3, number, [number, number, number], number]) => ivy.leaf(...z, 0.55) : (...z: [THREE.Vector3, THREE.Vector3, number, [number, number, number], number]) => ivy.one(...z))(q, n, sp ? rr(0.055, 0.10) : rr(0.028, 0.052), old < 0.05 ? [0.060, 0.042, 0.016] : old < 0.30 ? [0.036, 0.046, 0.016] : [0.021, 0.031, 0.013], (sp ? 0.45 : 0.55 + 0.75 * k * k) * rr(0.7, 1.15)); } }
  const m = new THREE.Mesh(mergeGeometries(stems)!, earthy()); m.name = 'churchstone'; m.castShadow = m.receiveShadow = true; o.add(m);
  const l = ivy.mesh('churchivy'), l2 = fewer(l, 2), l4 = fewer(l, 4); pair([l, l2, l4].map((q) => slices(q, 1e3)), [16, 36]); o.add(l, l2, l4); return o;
}
