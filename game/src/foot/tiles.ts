import * as THREE from 'three';
/* The back slopes of the houses behind the back lane lost some of their tiles when faces nobody could see from the ground were left out.
   The first shell's flight sees them from above. A slope is a grid of squares in x and z, sagging a little like an old roof: every square
   that is missing is laid again from its nearest neighbour, on the corners of those around it, with the same tiles running on and the same light. */
type Tri = { i: [number, number, number]; x: number; y: number; z: number; s: number };
export function mend(m: THREE.Mesh): THREE.Mesh | null {
  const g = m.geometry, I = g.index!, P = g.getAttribute('position'), names = Object.keys(g.attributes), V = () => new THREE.Vector3(), a = V(), b = V(), c = V(), n = V(), f = V(), slopes: { lay: number; t: Tri[] }[] = [], all: { lay: number; t: Tri }[] = [];
  for (let i = 0; i < I.count; i += 3) {
    const t = [I.getX(i), I.getX(i + 1), I.getX(i + 2)] as [number, number, number]; a.fromBufferAttribute(P, t[0]); b.fromBufferAttribute(P, t[1]); c.fromBufferAttribute(P, t[2]); n.subVectors(b, a).cross(f.subVectors(c, a)); const area = n.length() / 2; n.normalize(); if (n.y < 0) n.negate();
    if (area < 0.12 || area > 0.6 || n.y < 0.5 || n.y > 0.92 || Math.abs(n.x) > 0.08) continue; all.push({ lay: g.getAttribute('_layer').getX(t[0]), t: { i: t, x: (a.x + b.x + c.x) / 3, y: (a.y + b.y + c.y) / 3, z: (a.z + b.z + c.z) / 3, s: -n.z / n.y } });
  }
  all.sort((p, q) => p.t.x - q.t.x); const near = (p: Tri, q: Tri) => Math.abs(p.x - q.x) < 2 && Math.abs(p.z - q.z) < 1.3 && Math.abs(p.s - q.s) < 0.25 && Math.abs(q.y - p.y - (q.z - p.z) * p.s) < 0.16;
  for (const { lay, t } of all) { const hit = slopes.filter((s) => s.lay === lay && s.t.some((q) => near(q, t))); if (!hit.length) { slopes.push({ lay, t: [t] }); continue; } hit[0]!.t.push(t); for (const h of hit.slice(1)) { hit[0]!.t.push(...h.t); slopes.splice(slopes.indexOf(h), 1); } }
  const out: Record<string, number[]> = Object.fromEntries(names.map((q) => [q, []])), lines = (l: number[]) => { l.sort((x, y) => x - y); const o: number[] = []; for (const v of l) if (!o.length || v - o[o.length - 1]! > 0.1) o.push(v); return o; }, at = (l: number[], v: number) => { let i = 0; while (i < l.length - 2 && v > l[i + 1]!) i++; return i; };
  for (const s of slopes) {
    if (s.t.length < 24) continue; const X: number[] = [], Z: number[] = [], pts: THREE.Vector3[] = []; for (const t of s.t) for (const i of t.i) { const p = V().fromBufferAttribute(P, i); X.push(p.x); Z.push(p.z); pts.push(p); } const xs = lines(X), zs = lines(Z), full = new Map<string, Tri[]>(), incline = s.t.reduce((q, t) => q + t.s, 0) / s.t.length;
    const high = (x: number, z: number) => { let y = 0, best = 1e9; for (const p of pts) { const d = Math.abs(p.x - x) + Math.abs(p.z - z) * 3; if (d < best) { best = d; y = p.y + (z - p.z) * incline; } } return y - (best < 0.05 ? 0 : 0.002); };
    for (const t of s.t) { const q = at(xs, t.x) + ',' + at(zs, t.z); (full.get(q) ?? full.set(q, []).get(q)!).push(t); }
    /* the light: as in the open middle of the slope, for the nearest square may lie in the shade of a dormer */ const mx = (xs[0]! + xs[xs.length - 1]!) / 2, mz = (zs[0]! + zs[zs.length - 1]!) / 2, open = s.t.reduce((p, q) => (Math.hypot(q.x - mx, q.z - mz) < Math.hypot(p.x - mx, p.z - mz) ? q : p)).i[0];
    for (let i = 0; i < xs.length - 1; i++) for (let j = 0; j < zs.length - 1; j++) {
      const have = full.get(i + ',' + j); if (have && have.length > 1) continue; let src: Tri | null = null, best = 1e9; for (const [q, t] of full) { const [u, v] = q.split(',').map(Number) as [number, number], far = Math.hypot(u - i, (v - j) * 1.5); if (far < best) { best = far; src = t[0]!; } } if (!src) continue;
      /* how the tiles run along the slope, from the neighbour's own three corners */ const [p, q, r] = src.i, x0 = P.getX(p), z0 = P.getZ(p), ax = P.getX(q) - x0, az = P.getZ(q) - z0, bx = P.getX(r) - x0, bz = P.getZ(r) - z0, D = ax * bz - az * bx; if (Math.abs(D) < 1e-6) continue;
      /* seen from above, not from below */ for (const [u, v] of [[0, 0], [1, 1], [1, 0], [0, 0], [0, 1], [1, 1]] as const) {
        const x = xs[i + u]!, z = zs[j + v]!, w1 = ((x - x0) * bz - (z - z0) * bx) / D, w2 = (ax * (z - z0) - az * (x - x0)) / D;
        for (const name of names) { const A = g.getAttribute(name); if (name === 'position') { out.position!.push(x, high(x, z), z); continue; } for (let e = 0; e < A.itemSize; e++) { const o = A.getComponent(name === 'uv1' || name === '_lit' || name === '_litgone' || name === '_tint' ? open : p, e); out[name]!.push(name === 'uv' ? o + w1 * (A.getComponent(q, e) - o) + w2 * (A.getComponent(r, e) - o) : o); } }
      }
    }
  }
  if (!out.position!.length) return null; const e = new THREE.BufferGeometry(); for (const name of names) e.setAttribute(name, new THREE.Float32BufferAttribute(out[name]!, g.getAttribute(name).itemSize)); const o = new THREE.Mesh(e, m.material); o.name = 'mended tiles'; o.position.copy(m.position); o.quaternion.copy(m.quaternion); o.scale.copy(m.scale); o.receiveShadow = true; return o;
}
