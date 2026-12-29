import * as THREE from 'three';
import type { Thing } from '../things';
/* One baked piece, many things: every triangle goes to the thing of the list whose box it lies in, so each thing is there by its own name and the checks can look at it alone. What is in no box (roofs, hills, the ground) stays under the name of the piece.
   A wall takes what is above and a little behind it too (its roof). All share the points of the whole. */
export interface Cut { root: THREE.Group; part: Record<string, THREE.Mesh> }
const near = (t: Thing, x: number, y: number, z: number, g: number, up: number) => { const c = Math.cos(t.turn ?? 0), n = Math.sin(t.turn ?? 0), a = (x - t.x) * c - (z - t.z) * n, b = (x - t.x) * n + (z - t.z) * c, y0 = t.y ?? 0; return Math.abs(a) < t.size[0] / 2 + g && Math.abs(b) < t.size[2] / 2 + g && y > y0 - g && y < y0 + t.size[1] + up; };
/** these triangles as a shape of their own, with only the points they need: whoever measures the thing (or throws it away) finds nothing of its neighbours */
export function own(g: THREE.BufferGeometry, l: number[]): THREE.BufferGeometry {
  const to = new Map<number, number>(), from: number[] = [], at = l.map((i) => { let n = to.get(i); if (n === undefined) { n = from.length; to.set(i, n); from.push(i); } return n; }), q = new THREE.BufferGeometry();
  for (const [k, a] of Object.entries(g.attributes)) { const src = a as THREE.BufferAttribute | THREE.InterleavedBufferAttribute, il = (src as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute, arr = (il ? (src as THREE.InterleavedBufferAttribute).data.array : (src as THREE.BufferAttribute).array) as Float32Array, step = il ? (src as THREE.InterleavedBufferAttribute).data.stride : src.itemSize, off = il ? (src as THREE.InterleavedBufferAttribute).offset : 0, w = Math.max(src.itemSize, Math.ceil(src.itemSize * arr.BYTES_PER_ELEMENT / 4) * 4 / arr.BYTES_PER_ELEMENT), out = new (arr.constructor as Float32ArrayConstructor)(from.length * w); from.forEach((i, n) => { for (let c = 0; c < src.itemSize; c++) out[n * w + c] = arr[i * step + off + c]; }); q.setAttribute(k, w === src.itemSize ? new THREE.BufferAttribute(out, w, src.normalized) : new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(out, w), src.itemSize, 0, src.normalized)); }
  q.setIndex(from.length > 65535 ? new THREE.Uint32BufferAttribute(at, 1) : new THREE.Uint16BufferAttribute(at, 1)); return q;
}
export function cut(m: THREE.Mesh, name: string, things: Thing[], drop: (t: Thing) => boolean = () => false): Cut {
  const g = m.geometry, P = g.getAttribute('position'), I = g.index!, root = new THREE.Group(), lists = new Map<string, number[]>(), v = new THREE.Vector3(), part: Cut['part'] = {}; root.name = name; m.updateMatrixWorld(true); const M = m.matrixWorld, XYZ = new Float32Array(P.count * 3); for (let i = 0; i < P.count; i++) v.fromBufferAttribute(P, i).applyMatrix4(M).toArray(XYZ, i * 3);
  const size = (t: Thing) => t.size[0] * t.size[1] * t.size[2], small = things.filter((t) => t.kind !== 'wall').sort((a, b) => size(a) - size(b)), walls = things.filter((t) => t.kind === 'wall').sort((a, b) => size(a) - size(b));
  for (let i = 0; i < I.count; i += 3) {
    const a = I.getX(i), b = I.getX(i + 1), c = I.getX(i + 2), x = (XYZ[a * 3] + XYZ[b * 3] + XYZ[c * 3]) / 3, y = (XYZ[a * 3 + 1] + XYZ[b * 3 + 1] + XYZ[c * 3 + 1]) / 3, z = (XYZ[a * 3 + 2] + XYZ[b * 3 + 2] + XYZ[c * 3 + 2]) / 3;
    const flat = Math.max(XYZ[a * 3 + 1], XYZ[b * 3 + 1], XYZ[c * 3 + 1]) < 0.012; // the ground is nobody's
    const t = flat ? undefined : small.find((q) => near(q, x, y, z, 0.02, 0.02) && /* only what is wholly its own: not the lintel beside a door, not the wall behind a shelf */ [a, b, c].every((i) => near(q, XYZ[i * 3], XYZ[i * 3 + 1], XYZ[i * 3 + 2], 0.07, q.kind === 'move' ? 0.07 : 0.4))) ?? walls.find((q) => near(q, x, y, z, 0.075, 0.05)) ?? walls.find((q) => near(q, x, y, z, 0.7, 9) && y > (q.y ?? 0) + q.size[1] - 0.6), id = t?.id ?? name; if (t && drop(t)) continue; const l = lists.get(id); if (l) l.push(a, b, c); else lists.set(id, [a, b, c]);
  }
  for (const [id, l] of lists) {
    const q = own(g, l); const box = new THREE.Box3(); { const p = q.getAttribute('position'); for (let i = 0; i < p.count; i++) box.expandByPoint(v.fromBufferAttribute(p, i)); } q.boundingBox = box; q.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
    const o = new THREE.Mesh(q, m.material); o.applyMatrix4(M); o.name = id; o.castShadow = id !== name && m.castShadow; o.receiveShadow = m.receiveShadow; root.add(o); part[id] = o;
  }
  return { root, part };
}
/** how a thing opens: turns about an upright edge at (x, z) by `turn`, or slides by (dx, dz). `half` = only what lies on that side of x (a gate of two leaves is two of these) */
export type Way = { x: number; z: number; turn: number; half?: 'left' | 'right'; mid?: number } | { dx: number; dz: number };
export class Doors {
  private at: Record<string, ((k: number) => void)[]> = {}; now: Record<string, number> = {};
  add(o: THREE.Mesh | undefined, id: string, ways: Way[]) {
    if (!o) throw new Error(`no ${id} to open`); const home = o.parent!, all = new THREE.Group(); all.name = id; home.add(all); home.remove(o); this.at[id] = [];
    for (const w of ways) {
      let q = o; if ('half' in w && w.half) { const g = o.geometry, P = g.getAttribute('position'), I = g.index!, l: number[] = [], v = new THREE.Vector3(); for (let i = 0; i < I.count; i += 3) { let x = 0; for (let k = 0; k < 3; k++) x += v.fromBufferAttribute(P, I.getX(i + k)).applyMatrix4(o.matrix).x / 3; if (x < w.mid! === (w.half === 'left')) l.push(I.getX(i), I.getX(i + 1), I.getX(i + 2)); } const n = own(g, l); n.boundingBox = g.boundingBox!.clone(); n.boundingSphere = g.boundingSphere!.clone(); q = new THREE.Mesh(n, o.material); q.applyMatrix4(o.matrix); q.castShadow = o.castShadow; q.receiveShadow = o.receiveShadow; }
      q.name = ways.length > 1 ? `${id}_leaf` : `${id}_door`; const p = new THREE.Group(); all.add(p); p.add(q);
      if ('dx' in w) this.at[id].push((k) => p.position.set(w.dx * k, 0, w.dz * k)); else { p.position.set(w.x, 0, w.z); q.position.x -= w.x; q.position.z -= w.z; this.at[id].push((k) => { p.rotation.y = w.turn * k; }); }
    } this.now[id] = 0;
  }
  set(id: string, k: number) { const l = this.at[id]; if (!l) return; k = Math.min(1, Math.max(0, k)); this.now[id] = k; const s = k * k * (3 - 2 * k); for (const f of l) f(s); }
}
