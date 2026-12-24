import * as THREE from 'three';
/* One long piece of the town, cut every so many metres along x, so that what lies behind you is not drawn. The pieces share all points
   of the whole; only the list of triangles is cut. The whole stays as their parent (its material, its name, seen or not) and draws nothing. */
export function slices(m: THREE.Mesh, step: number, /** and across, where the piece is wide */ wide = 1e6) {
  const g = m.geometry, P = g.getAttribute('position'), I = g.index, n = I ? I.count : P.count, cells = new Map<number, number[]>(), at = (i: number) => (I ? I.getX(i) : i);
  for (let i = 0; i < n; i += 3) { const a = at(i), b = at(i + 1), c = at(i + 2), k = Math.floor((P.getX(a) + P.getX(b) + P.getX(c)) / 3 / step) * 1000 + Math.floor((P.getZ(a) + P.getZ(b) + P.getZ(c)) / 3 / wide), l = cells.get(k); if (l) l.push(a, b, c); else cells.set(k, [a, b, c]); }
  if (cells.size < 2) return; const v = new THREE.Vector3();
  for (const l of cells.values()) {
    const q = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(g.attributes)) q.setAttribute(k, a); q.setIndex(P.count > 65535 ? new THREE.Uint32BufferAttribute(l, 1) : new THREE.Uint16BufferAttribute(l, 1));
    const box = new THREE.Box3(); for (const i of l) box.expandByPoint(v.fromBufferAttribute(P, i)); q.boundingBox = box; q.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
    const o = new THREE.Mesh(q); /* a material given to the whole later is theirs too */ Object.defineProperty(o, 'material', { get: () => m.material }); o.name = m.name; o.castShadow = m.castShadow; o.receiveShadow = m.receiveShadow; o.renderOrder = m.renderOrder; m.add(o);
  }
  m.layers.disableAll();
}
