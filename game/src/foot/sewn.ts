import * as THREE from 'three';
/** What is sewn or laid on a coat belongs to its cloth: a button lies flat on it, the end of a muffler rests on it, and both go where the cloth under them goes. Worked out once, in the pose the coat was made in. */
type Skin = THREE.SkinnedMesh;
interface Under { z: number; n: THREE.Vector3; tie: Map<number, number> }

export function sewOn(coat: Skin, buttons: Skin | null, scarf: Skin | null) {
  const pos = coat.geometry.getAttribute('position'), nor = coat.geometry.getAttribute('normal'), ix = coat.geometry.index!, N = pos.count;
  const P: THREE.Vector3[] = [], Nn: THREE.Vector3[] = [], turn = new THREE.Matrix3().getNormalMatrix(coat.bindMatrix);
  for (let i = 0; i < N; i++) { P.push(new THREE.Vector3().fromBufferAttribute(pos, i).applyMatrix4(coat.bindMatrix)); Nn.push(new THREE.Vector3().fromBufferAttribute(nor, i).applyMatrix3(turn).normalize()); }
  // the triangles of its front, in squares of 4 cm
  const grid = new Map<string, number[]>(), S = 0.04;
  for (let t = 0; t < ix.count; t += 3) {
    const a = P[ix.getX(t)], b = P[ix.getX(t + 1)], c = P[ix.getX(t + 2)]; if (Math.max(a.z, b.z, c.z) < 0.02) continue;
    for (let x = Math.floor(Math.min(a.x, b.x, c.x) / S); x <= Math.floor(Math.max(a.x, b.x, c.x) / S); x++) for (let y = Math.floor(Math.min(a.y, b.y, c.y) / S); y <= Math.floor(Math.max(a.y, b.y, c.y) / S); y++) { const k = x + ',' + y; let l = grid.get(k); if (!l) grid.set(k, l = []); l.push(t); }
  }
  let si = coat.geometry.getAttribute('skinIndex'), sw = coat.geometry.getAttribute('skinWeight');
  /** the outside of the cloth straight behind a point of his front; with a floor, the lowest layer above it instead */
  const under = (x: number, y: number, floor?: number): Under | null => {
    let best: Under | null = null;
    for (const t of grid.get(Math.floor(x / S) + ',' + Math.floor(y / S)) ?? []) {
      const I = [ix.getX(t), ix.getX(t + 1), ix.getX(t + 2)], [a, b, c] = I.map((i) => P[i]), d = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y); if (Math.abs(d) < 1e-9) continue;
      const u = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / d, v = ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / d, w = 1 - u - v; if (u < -1e-4 || v < -1e-4 || w < -1e-4) continue;
      const z = u * a.z + v * b.z + w * c.z; if (floor === undefined ? best && z <= best.z : z < floor || (best && z >= best.z)) continue;
      const tie = new Map<number, number>(); I.forEach((i, k) => { for (let q = 0; q < 4; q++) { const g = sw.getComponent(i, q) * [u, v, w][k]; if (g > 0) tie.set(si.getComponent(i, q), (tie.get(si.getComponent(i, q)) ?? 0) + g); } });
      best = { z, tie, n: new THREE.Vector3().addScaledVector(Nn[I[0]], u).addScaledVector(Nn[I[1]], v).addScaledVector(Nn[I[2]], w).normalize() };
      if (best.n.z < 0) best.n.negate();
    }
    return best;
  };
  /* its lapels lie on its own front: where cloth lies on cloth all of it goes with the lowest, or a lapel lifts off like a blade as he bends */
  { const W = Float32Array.from({ length: N * 4 }, (_, i) => sw.getComponent(i >> 2, i & 3)), I = Uint16Array.from({ length: N * 4 }, (_, i) => si.getComponent(i >> 2, i & 3)), low: [number, number][] = [];
    // the pieces that are sewn on: lapels, collar, the flaps of the pockets, the tab at the back. All that does not hang together with the coat itself
    const up = Array.from({ length: N }, (_, i) => i), root = (i: number) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, at = new Map<string, number>(); P.forEach((p, i) => { const k = [p.x, p.y, p.z].map((c) => Math.round(c * 5000)).join(), j = at.get(k); if (j === undefined) at.set(k, i); else up[root(i)] = root(j); });
    for (let t = 0; t < ix.count; t += 3) { up[root(ix.getX(t))] = root(ix.getX(t + 1)); up[root(ix.getX(t + 2))] = root(ix.getX(t + 1)); }
    const many = new Map<number, number>(); for (let i = 0; i < N; i++) many.set(root(i), (many.get(root(i)) ?? 0) + 1); const main = [...many].sort((a, b) => b[1] - a[1])[0][0], own = P.map((_, i) => i).filter((i) => root(i) === main);
    const over = coat.geometry.getAttribute('aUnder');
    for (let i = 0; i < N; i++) { const v = P[i], r = root(i); if (r === main || v.y > 0.7) continue; /* the flaps bend less finely than the coat below them: 2.5 cm nearer to the eye, so that no fold comes up through them */ if (over && v.y < 0.24) over.setX(i, -0.2); const near: [number, number][] = [[9, 0], [9, 0], [9, 0]]; for (const j of own) { const e = P[j].distanceToSquared(v); if (e < near[2][0]) { near[2] = [e, j]; near.sort((a, b) => a[0] - b[0]); } }
      const tie = new Map<number, number>(); for (const [e, j] of near) for (let k = 0; k < 4; k++) { const w = sw.getComponent(j, k) / (Math.sqrt(e) + 0.004); if (w > 0) tie.set(si.getComponent(j, k), (tie.get(si.getComponent(j, k)) ?? 0) + w); }
      const top = [...tie].sort((a, b) => b[1] - a[1]).slice(0, 4), all = top.reduce((t, q) => t + q[1], 0); for (let k = 0; k < 4; k++) { I[i * 4 + k] = top[k]?.[0] ?? 0; W[i * 4 + k] = (top[k]?.[1] ?? 0) / all; }
      /* and pressed down as an iron leaves it: the lapels stood 5 to 13 mm off, blades against a bright wall */ const u = v.y > 0.24 && v.z > 0.1 ? under(v.x, v.y, v.z - 0.045) : null, g = u ? v.z - u.z : 0; if (g > 0.002) low.push([i, (0.0012 + Math.max(0, g - 0.004) * 0.4 - g) * (1 - THREE.MathUtils.smoothstep(v.y, 0.46, 0.6))]); }
    coat.geometry.setAttribute('skinIndex', si = new THREE.BufferAttribute(I, 4)); coat.geometry.setAttribute('skinWeight', sw = new THREE.BufferAttribute(W, 4));
    const Z = Float32Array.from({ length: N * 3 }, (_, i) => pos.getComponent(Math.floor(i / 3), i % 3)), back = coat.bindMatrix.clone().invert(), v = new THREE.Vector3(); for (const [i, d] of low) { P[i].z += d; v.copy(P[i]).applyMatrix4(back); v.toArray(Z, i * 3); } coat.geometry.setAttribute('position', new THREE.BufferAttribute(Z, 3)); }
  /** its own numbers, free to be changed, and the four bones that hold it most */
  const free = (m: Skin) => { const g = m.geometry; for (const k of ['position', 'normal', 'skinWeight']) { const a = g.getAttribute(k), f = new Float32Array(a.count * a.itemSize); for (let i = 0; i < a.count; i++) for (let c = 0; c < a.itemSize; c++) f[i * a.itemSize + c] = a.getComponent(i, c); g.setAttribute(k, new THREE.BufferAttribute(f, a.itemSize)); } const s = g.getAttribute('skinIndex'), u = new Uint16Array(s.count * 4); for (let i = 0; i < u.length; i++) u[i] = s.getComponent(i >> 2, i & 3); g.setAttribute('skinIndex', new THREE.BufferAttribute(u, 4)); };
  const hold = (m: Skin, i: number, tie: Map<string, number>) => { const top = [...tie].sort((a, b) => b[1] - a[1]).slice(0, 4), all = top.reduce((s, q) => s + q[1], 0), I = m.geometry.getAttribute('skinIndex'), W = m.geometry.getAttribute('skinWeight'); for (let k = 0; k < 4; k++) { I.setComponent(i, k, top[k] ? m.skeleton.bones.findIndex((b) => b.name === top[k][0]) : 0); W.setComponent(i, k, top[k] ? top[k][1] / all : 0); } };
  const names = (t: Map<number, number>) => new Map([...t].map(([b, w]) => [coat.skeleton.bones[b].name, w] as [string, number]));
  /** from the numbers of another garment to the coat's metres: through a bone both hang on */
  const across = (m: Skin) => { const b = m.skeleton.bones.findIndex((q) => q.name === 'spine_03'), c = coat.skeleton.bones.findIndex((q) => q.name === 'spine_03'); return coat.skeleton.boneInverses[c].clone().invert().multiply(m.skeleton.boneInverses[b]).multiply(m.bindMatrix); };

  if (buttons) {
    // the six of the model were pressed out of shape: here is a round horn button, 26 mm wide and 5 mm thick, with a rim, six times
    free(buttons); const old = buttons.geometry, p = old.getAttribute('position'), M = across(buttons), back = M.clone().invert(), Bn = new THREE.Matrix3().getNormalMatrix(back), one = p.count / 6;
    const shape = new THREE.LatheGeometry([[0, 0.0026], [0.0075, 0.0026], [0.0095, 0.0042], [0.0115, 0.0044], [0.013, 0.003], [0.013, 0.0004], [0.0115, -0.001]].map(([r, h]) => new THREE.Vector2(r, h)).reverse(), 18), c = shape.getAttribute('position').count, tri = shape.index!.array;
    const g = new THREE.BufferGeometry(), A = (n: number) => new THREE.BufferAttribute(new Float32Array(c * 6 * n), n); g.setAttribute('position', A(3)); g.setAttribute('normal', A(3)); g.setAttribute('skinWeight', A(4)); g.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint16Array(c * 24), 4)); const all: number[] = [];
    buttons.geometry = g; const v = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
    for (let b = 0; b < 6; b++) {
      const o = new THREE.Vector3(); for (let i = 0; i < one; i++) o.add(v.fromBufferAttribute(p, b * one + i).applyMatrix4(M)); o.divideScalar(one); const u = under(o.x, o.y); if (!u) continue;
      // the cloth is not flat under it: it lies on three places round its edge, not in them
      const ring = [0, 1, 2, 3, 4, 5].map((k) => { const x = o.x + Math.cos(k * Math.PI / 3) * 0.012, y = o.y + Math.sin(k * Math.PI / 3) * 0.012, e = under(x, y); return new THREE.Vector3(x, y, e && Math.abs(e.z - u.z) < 0.012 ? e.z : u.z); }), n = new THREE.Vector3(), mid = ring.reduce((s, q) => s.add(q), new THREE.Vector3()).divideScalar(6);
      ring.forEach((q, k) => n.add(q.clone().sub(mid).cross(ring[(k + 1) % 6].clone().sub(mid)))); n.normalize(); const high = Math.max(0, ...[...ring, new THREE.Vector3(o.x, o.y, u.z)].map((q) => q.clone().sub(mid).dot(n)));
      const R = new THREE.Quaternion().setFromUnitVectors(up, n), at = mid.addScaledVector(n, high), tie = names(u.tie);
      for (let i = 0; i < c; i++) { const j = b * c + i; v.fromBufferAttribute(shape.getAttribute('position'), i).applyQuaternion(R).add(at).applyMatrix4(back); g.getAttribute('position').setXYZ(j, v.x, v.y, v.z); v.fromBufferAttribute(shape.getAttribute('normal'), i).applyQuaternion(R).applyMatrix3(Bn).normalize(); g.getAttribute('normal').setXYZ(j, v.x, v.y, v.z); hold(buttons, j, tie); }
      for (let i = 0; i < tri.length; i++) all.push(tri[i] + b * c);
    }
    g.setIndex(all); shape.dispose(); old.dispose();
  }
  if (scarf) {
    free(scarf); const p = scarf.geometry.getAttribute('position'), M = across(scarf), back = M.clone().invert(), q = Array.from({ length: p.count }, (_, i) => new THREE.Vector3().fromBufferAttribute(p, i).applyMatrix4(M));
    const free0 = q.map((v) => { const u = v.z > 0.05 && Math.abs(v.x) < 0.14 ? under(v.x, v.y) : null; return u && { u, gap: v.z - u.z }; });
    // its lower edge lies on the coat all round and goes with it: when he bent, the neck was bare between the two
    const wrap = q.filter((v) => v.y > 0.62), cx = wrap.reduce((t, v) => t + v.x, 0) / wrap.length, cz = wrap.reduce((t, v) => t + v.z, 0) / wrap.length, round = (v: THREE.Vector3) => Math.floor((Math.atan2(v.x - cx, v.z - cz) / Math.PI + 1) * 11.999), rim = new Array(24).fill(9); for (const v of wrap) rim[round(v)] = Math.min(rim[round(v)], v.y);
    const SI = scarf.geometry.getAttribute('skinIndex'), SW = scarf.geometry.getAttribute('skinWeight');
    q.forEach((v, i) => { if (v.y < 0.6) return; const k = round(v), low = Math.min(rim[k], rim[(k + 1) % 24], rim[(k + 23) % 24]), on = 1 - THREE.MathUtils.smoothstep(v.y - low, 0.015, 0.085); if (on <= 0) return; let near = 0, d = 9; for (let j = 0; j < N; j++) { const e = P[j].distanceToSquared(v); if (e < d) { d = e; near = j; } }
      const tie = new Map<string, number>(); for (let c = 0; c < 4; c++) { const a = coat.skeleton.bones[si.getComponent(near, c)].name, w = sw.getComponent(near, c) * on; if (w > 0) tie.set(a, (tie.get(a) ?? 0) + w); const b = scarf.skeleton.bones[SI.getComponent(i, c)].name, z = SW.getComponent(i, c) * (1 - on); if (z > 0) tie.set(b, (tie.get(b) ?? 0) + z); } hold(scarf, i, tie); });
    q.forEach((v, i) => {
      const f = free0[i]; if (!f) return; const on = 1 - THREE.MathUtils.smoothstep(v.y, 0.57, 0.66); if (on <= 0) return;
      // the back of the knitting here, from what lies within 3 cm: that is what comes to rest, the front keeps its thickness
      let gap = 9; for (let k = 0; k < q.length; k++) { const e = free0[k]; if (e && Math.hypot(q[k].x - v.x, q[k].y - v.y) < 0.03) gap = Math.min(gap, e.gap); }
      const s = v.clone(); s.z -= (gap - 0.003) * on; s.applyMatrix4(back); p.setXYZ(i, s.x, s.y, s.z);
      const I = scarf.geometry.getAttribute('skinIndex'), W = scarf.geometry.getAttribute('skinWeight'), tie = new Map<string, number>(); for (const [b, w] of names(f.u.tie)) tie.set(b, w * on); for (let k = 0; k < 4; k++) { const b = scarf.skeleton.bones[I.getComponent(i, k)].name, w = W.getComponent(i, k) * (1 - on); if (w > 0) tie.set(b, (tie.get(b) ?? 0) + w); } hold(scarf, i, tie);
    });
  }
}
