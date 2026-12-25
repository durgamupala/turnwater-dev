import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { earthy } from './yard';

/** A gate of tarred boards across the path beside your house, from wall to wall. Its two leaves stand open into the garden. */
const OPEN = 1.5;
export const SIDE_GATE = { s0: 20.2, s1: 22.6, w: -7.5, h: 2.05 };
export function sideGate(wx: (s: number) => number, wz: (w: number) => number, Y: number): THREE.Mesh {
  const parts: THREE.BufferGeometry[] = [] /* posts and sill */, leaf: [THREE.BufferGeometry[], THREE.BufferGeometry[]] = [[], []]; let to = parts; const { s0, s1, w, h } = SIDE_GATE, mid = (s0 + s1) / 2; let seed = 733; const r = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const box = (s: number, y: number, off: number, ls: number, lh: number, lw: number, c: [number, number, number], turn = 0) => {
    const g = new THREE.BoxGeometry(ls, lh, lw).toNonIndexed(); g.deleteAttribute('uv'); g.rotateZ(turn); g.translate(wx(s), Y + y, wz(w + off)); const n = g.getAttribute('position').count, a = new Float32Array(n * 3);
    for (let i = 0; i < n; i += 6) { const k = 0.85 + 0.3 * r(); for (let j = 0; j < 6; j++) a.set(c.map((v) => v * k), (i + j) * 3); } g.setAttribute('color', new THREE.BufferAttribute(a, 3)); to.push(g); };
  const oak = (): [number, number, number] => { const k = 0.75 + 0.5 * r(); return [0.085 * k, 0.07 * k, 0.05 * k]; }, iron: [number, number, number] = [0.028, 0.027, 0.028];
  for (const s of [s0 + 0.1, s1 - 0.1]) { box(s, (h + 0.12) / 2 - 0.05, 0, 0.2, h + 0.22, 0.2, oak()); box(s, h + 0.15, 0, 0.25, 0.06, 0.25, oak()); }
  const a = s0 + 0.21, b = s1 - 0.21, n = 14, one = (b - a) / n; for (let i = 0; i < n; i++) { to = leaf[i < n / 2 ? 0 : 1]; const top = h - 0.1 + r() * 0.025; box(a + (i + 0.5) * one + (i < n / 2 ? -0.004 : 0.004), top / 2 + 0.03, r() * 0.006, one - 0.007, top - 0.06, 0.035, oak()); }
  /* a dark board behind the cracks, the ledges and the braces on the garden's side, straps and a bolt on yours */ for (const e of [0, 1]) { to = leaf[e]; box(mid + (e - 0.5) * (b - a) / 2, h / 2, -0.03, (b - a) / 2 - 0.01, h - 0.2, 0.012, [0.012, 0.011, 0.01]); }
  for (const e of [-1, 1]) { to = leaf[e < 0 ? 0 : 1]; const c = mid + e * (b - a) / 4; for (const y of [0.4, 1.62]) { box(c, y, -0.06, (b - a) / 2 - 0.03, 0.13, 0.04, oak()); box(e < 0 ? a + 0.36 : b - 0.36, y, 0.028, 0.72, 0.05, 0.012, iron); for (const k of [0.1, 0.35, 0.6]) box(e < 0 ? a + k : b - k, y, 0.036, 0.026, 0.026, 0.012, iron); } box(c, 1.01, -0.06, 0.12, 1.45, 0.036, oak(), e * 0.7); }
  to = leaf[1]; box(mid + 0.12, 1.08, 0.036, 0.2, 0.03, 0.025, iron); to = leaf[0]; box(mid - 0.09, 1.08, 0.034, 0.05, 0.1, 0.016, iron); to = leaf[1]; box(mid + 0.11, 1.08, 0.034, 0.05, 0.1, 0.016, iron); to = parts; box(mid, 0.03, 0, b - a, 0.04, 0.1, [0.06, 0.055, 0.05]);
  leaf.forEach((l, e) => { const x = wx(e ? b : a), z = wz(w); for (const g of l) parts.push(g.translate(-x, 0, -z).rotateY(e ? OPEN : -OPEN).translate(x, 0, z)); });
  const m = new THREE.Mesh(mergeGeometries(parts)!, earthy()); m.name = 'sidegate'; m.castShadow = m.receiveShadow = true; return m;
}
