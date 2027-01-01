import * as THREE from 'three';
/* One long piece of the town, cut every so many metres along x, so that what lies behind you is not drawn. The pieces share all points
   of the whole; only the list of triangles is cut. The whole stays as their parent (its material, its name, seen or not) and draws nothing. */
export function slices(m: THREE.Mesh, step: number, /** and across, where the piece is wide */ wide = 1e6): Map<number, THREE.Mesh> {
  const g = m.geometry, P = g.getAttribute('position'), I = g.index, n = I ? I.count : P.count, cells = new Map<number, number[]>(), at = (i: number) => (I ? I.getX(i) : i);
  for (let i = 0; i < n; i += 3) { const a = at(i), b = at(i + 1), c = at(i + 2), k = Math.floor((P.getX(a) + P.getX(b) + P.getX(c)) / 3 / step) * 1000 + Math.floor((P.getZ(a) + P.getZ(b) + P.getZ(c)) / 3 / wide), l = cells.get(k); if (l) l.push(a, b, c); else cells.set(k, [a, b, c]); }
  const parts = new Map<number, THREE.Mesh>(); if (!cells.size) return parts; const v = new THREE.Vector3();
  for (const [key, l] of cells) {
    const q = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(g.attributes)) q.setAttribute(k, a); q.setIndex(P.count > 65535 ? new THREE.Uint32BufferAttribute(l, 1) : new THREE.Uint16BufferAttribute(l, 1));
    const box = new THREE.Box3(); for (const i of l) box.expandByPoint(v.fromBufferAttribute(P, i)); q.boundingBox = box; q.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
    const o = new THREE.Mesh(q); /* a material given to the whole later is theirs too */ Object.defineProperty(o, 'material', { get: () => m.material }); o.name = m.name; o.castShadow = m.castShadow; o.receiveShadow = m.receiveShadow; o.renderOrder = m.renderOrder; if (m.customDepthMaterial) o.customDepthMaterial = m.customDepthMaterial; m.add(o); parts.set(key, o);
  }
  m.layers.disableAll(); return parts;
}

/** a piece that squeeze.mjs has cut into houses, each with plainer versions for further off: one mesh a house, which takes the list that fits its distance when it is drawn. Shadows are thrown by a plainer one.
    `at` = from how many metres on the next plainer version does (the versions differ by 25, 55 and 120 mm in their outline) */
export const LOOKS = { at: [12, 24, 45], shade: [2, 3, 3, 3], /** beyond this many metres no shadow */ cast: 70 };
export function houses(m: THREE.Mesh): THREE.Mesh[] {
  const parts = (m.userData.parts ?? []) as { lo: number[]; hi: number[]; lods: [number, number][] }[], g = m.geometry, I = g.index!, out: THREE.Mesh[] = [], c = new THREE.Vector3(), b = new THREE.Box3();
  for (const p of parts) {
    if (!p.lods[0][1]) continue; const q = new THREE.BufferGeometry(), from = p.lods[0][0], n = p.lods.reduce((a, l) => a + l[1], 0); for (const [k, a] of Object.entries(g.attributes)) q.setAttribute(k, a); q.setIndex(new THREE.BufferAttribute(I.array.slice(from, from + n), 1)); q.userData.fine = p.lods[0][1]; q.setDrawRange(0, p.lods[0][1]);
    q.boundingBox = new THREE.Box3(new THREE.Vector3().fromArray(p.lo), new THREE.Vector3().fromArray(p.hi)); q.boundingSphere = q.boundingBox.getBoundingSphere(new THREE.Sphere()); const o = new THREE.Mesh(q); Object.defineProperty(o, 'material', { get: () => m.material }); o.name = m.name; o.castShadow = m.castShadow; o.receiveShadow = m.receiveShadow; o.renderOrder = m.renderOrder;
    const step = (cam: THREE.Camera) => { const d = b.copy(q.boundingBox!).applyMatrix4(o.matrixWorld).distanceToPoint(c.setFromMatrixPosition(cam.matrixWorld)); let k = 0; while (k < LOOKS.at.length && d > LOOKS.at[k]) k++; return k; }, take = (k: number) => { const l = p.lods[Math.min(k, p.lods.length - 1)]; q.setDrawRange(l[0] - from, l[1]); };
    o.onBeforeRender = (_r, _s, cam) => take(step(cam)); o.onBeforeShadow = (_r, _o, cam) => take(LOOKS.shade[step(cam)]); /** for checks: every detail, however far the eye is */ o.userData.fine = () => take(0); { const l = p.lods[Math.min(3, p.lods.length - 1)]; /** the list for its shadow, for whoever joins shadows (first/lite.ts) */ o.userData.dark = [l[0] - from, l[1]]; } m.add(o); out.push(o);
  }
  m.layers.disableAll(); return out;
}
