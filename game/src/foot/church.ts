import { IVY } from './sprigs';
import { slices } from './slices';
import { fewer, pair } from './weigh';
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { earthy, Leaves } from './yard';

/* What gives the baked church its depth: a coping of heavy stones up the gable with a cross on top, a row of small brackets under it, two
   stepped buttresses against the nave, a moulding round the foot, knops up the edges of the spire and a cock on its point, ivy in the
   corner where the tower meets the nave. One draw for the stone, one for the leaves. s along the street, w across it, as in town.ts;
   the measures were taken from church.glb: nave wall s 76.5 (w -1 to 8), its gable from (8.4, 11.6) up to (3.4, 16.6), tower wall s 74.9 (w -6 to -1). */
type G = THREE.BufferGeometry;
const dice = (seed: number) => () => (seed = (seed * 16807) % 2147483647) / 2147483647, C = (a: number, b: number, c: number) => new THREE.Color(a, b, c);
const NAVE = 76.5, TOP = 16.62, MID = 3.4, SLOPE = 1.0;
/** the buttresses, for whoever walks there: s, w, half sizes, height */
export const PIERS: [number, number, number, number, number][] = [[76.0, MID, 0.62, 0.46, 9]];
export function churchwork(wx: (s: number) => number, wz: (w: number) => number, Y: number): THREE.Group {
  const o = new THREE.Group(), r = dice(6007), gs: G[] = [], rr = (a: number, b: number) => a + r() * (b - a), stone = () => C(0.205, 0.182, 0.145).multiplyScalar(rr(0.74, 1.1)); o.name = 'churchwork';
  const lay = (g: G, c: THREE.Color) => { const q = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(q.attributes)) if (k !== 'position' && k !== 'normal') q.deleteAttribute(k); const n = q.getAttribute('position').count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) c.toArray(a, i * 3); q.setAttribute('color', new THREE.BufferAttribute(a, 3)); gs.push(q); };
  /** a block: its middle, its size (along the street, up, across), leaning by `turn` in the plane of the wall */
  const block = (s: number, w: number, y: number, a: number, h: number, l: number, turn = 0, c = stone()) => { const g = new THREE.BoxGeometry(a, h, l); if (turn) g.rotateX(turn); g.translate(wx(s), Y + y, wz(w)); lay(g, c); };
  /** a stone with a sloping top, for the steps of a buttress: from the wall outward it falls from h to h - fall */
  const weathered = (s0: number, s1: number, w: number, y: number, h: number, l: number, fall: number) => { const sh = new THREE.Shape(); sh.moveTo(0, 0); sh.lineTo(s1 - s0, 0); sh.lineTo(s1 - s0, h); sh.lineTo(0, h - fall); sh.closePath(); const g = new THREE.ExtrudeGeometry(sh, { depth: l, bevelEnabled: false }); g.translate(wx(s0), Y + y, wz(w) - l / 2); lay(g, stone()); };
  // the gable: coping stones, each its own length, lying on the slope and standing out over the wall
  const a = Math.atan(SLOPE), up = Math.SQRT2; for (const e of [-1, 1]) { const long = (e < 0 ? 4.35 : 4.9) * up; for (let d = 0.18; d < long;) { const l = Math.min(rr(0.62, 0.95), long - d + 0.05), k = d + l / 2; block(NAVE - 0.02, MID + e * k / up, TOP - k / up + 0.10, 0.62, 0.20, l - 0.014, -e * a); d += l; }
    for (let d = 0.75; d < long - 0.2; d += 0.62) { const w = MID + e * d / up, y = TOP - d / up - 0.30; block(NAVE - 0.13, w, y, 0.24, 0.26, 0.17); block(NAVE - 0.08, w, y - 0.16, 0.14, 0.12, 0.15); } if (e > 0) { block(NAVE - 0.05, 8.35, 11.42, 0.72, 0.42, 0.62); block(NAVE - 0.03, 8.35, 11.14, 0.5, 0.2, 0.46); } }
  // the cross on the point, on a small saddle stone
  block(NAVE, MID, TOP + 0.26, 0.46, 0.34, 0.5); block(NAVE, MID, TOP + 0.52, 0.28, 0.24, 0.28); block(NAVE, MID, TOP + 1.18, 0.15, 1.15, 0.17); block(NAVE, MID, TOP + 1.38, 0.14, 0.16, 0.74); { const g = new THREE.TorusGeometry(0.21, 0.045, 6, 20).rotateY(Math.PI / 2); g.translate(wx(NAVE), Y + TOP + 1.38, wz(MID)); lay(g, stone()); }
  // a buttress between the two windows, in three steps, block upon block
  { const w = MID, step: [number, number, number, number][] = [[0.0, 3.3, 75.40, 0.86], [3.6, 6.4, 75.72, 0.78], [6.7, 9.0, 76.02, 0.70]]; for (const [y0, y1, s0, l] of step) { const n = Math.round((y1 - y0) / 0.36), h = (y1 - y0) / n; for (let j = 0; j < n; j++) { const y = y0 + (j + 0.5) * h; if (j % 2) block((s0 + NAVE) / 2, w, y, NAVE - s0, h - 0.012, l); else { const m = rr(-0.12, 0.12); block((s0 + NAVE) / 2, w - l / 4 + m / 2, y, NAVE - s0, h - 0.012, l / 2 + m - 0.012); block((s0 + NAVE) / 2, w + l / 4 + m / 2, y, NAVE - s0, h - 0.012, l / 2 - m - 0.012); } } weathered(s0 - 0.06, NAVE, w, y1, 0.62, l + 0.10, 0.50); } block(75.9, w, 0.35, 1.2, 0.7, 1.02); }
  // the moulded foot of the wall, and a course of stone under the windows
  for (const [w0, w1] of [[-0.62, 2.95], [3.85, 7.6]]) { for (let w = w0; w < w1 - 0.05;) { const l = Math.min(rr(0.7, 1.15), w1 - w); block(NAVE - 0.09, w + l / 2, 0.42, 0.2, 0.84, l - 0.012); const g = new THREE.BoxGeometry(0.18, 0.18, l - 0.012).rotateZ(Math.PI / 4); g.translate(wx(NAVE - 0.05), Y + 0.86, wz(w + l / 2)); lay(g, stone()); w += l; } for (let w = w0; w < w1 - 0.05;) { const l = Math.min(rr(0.8, 1.3), w1 - w); block(NAVE - 0.06, w + l / 2, 4.02, 0.14, 0.16, l - 0.01); w += l; } }
  // rain spouts: a plain stone throat at each corner of the tower, under its parapet
  for (const w of [-6.1, -0.9]) { const g = new THREE.CylinderGeometry(0.10, 0.15, 0.95, 8).rotateZ(Math.PI / 2 + 0.22); g.translate(wx(73.95), Y + 21.6, wz(w)); lay(g, stone()); }
  const m = new THREE.Mesh(mergeGeometries(gs)!, earthy()); m.name = 'churchstone'; m.castShadow = m.receiveShadow = true; o.add(m);
  // ivy up the corner between tower and nave, and at the foot of the far pier
  const ivy = new Leaves(dice(77), IVY), n = new THREE.Vector3(), q = new THREE.Vector3(); for (const [W, H, wide, count, side] of [[-0.35, 8.2, 1.2, 4200, 1], [7.1, 5.0, 0.9, 2200, -1]] as const) for (let i = 0; i < count; i++) { const h = Math.pow(r(), 0.8), u = Math.pow(r(), 1.5), w = W + side * u * wide * (0.5 + 0.8 * Math.sin(h * 3.0 + 0.3)) * (1 + 0.3 * Math.sin(h * 13)), y = h * H * (1 - 0.45 * u); if (Math.sin(w * 4.1 + y * 1.3) * Math.sin(y * 2.1 - w * 2) > 0.62 - 0.4 * u) continue; n.set(-1, 0.4 + 0.4 * r(), (r() - 0.5) * 0.9).normalize(); q.set(wx(NAVE - 0.04 - 0.16 * r()), Y + 0.1 + y, wz(w)); ivy.leaf(q, n, rr(0.07, 0.115), r() < 0.08 ? [0.085, 0.055, 0.022] : [0.034, 0.050, 0.019], rr(0.4, 1.1), 0.7); }
  const l = ivy.mesh('churchivy'), l2 = fewer(l, 2), l4 = fewer(l, 4); pair([l, l2, l4].map((q) => slices(q, 1e3)), [16, 36]); o.add(l, l2, l4); return o;
}
