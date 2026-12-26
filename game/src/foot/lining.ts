import * as THREE from 'three';
/* His collar stands off the neck, and when he bows you could look in under it and out at the front. A band of the same cloth joins
   the collar to the coat, from one side round his back to the other. It is made of points the coat already has, so it moves with it. */
export function lining(coat: THREE.SkinnedMesh, neck: THREE.Object3D, body: THREE.Object3D): THREE.SkinnedMesh | null {
  const g = coat.geometry, P = g.getAttribute('position'), v = new THREE.Vector3(), N = 40, outer = new Array<number>(N + 1).fill(-1), inner = new Array<number>(N + 1).fill(-1), so = new Array<number>(N + 1).fill(9), si = new Array<number>(N + 1).fill(9);
  body.updateMatrixWorld(true); coat.skeleton.update(); const back = body.matrixWorld.clone().invert(), n = new THREE.Vector3().setFromMatrixPosition(neck.matrixWorld).applyMatrix4(back), span = 1.95;
  for (let i = 0; i < P.count; i++) {
    v.fromBufferAttribute(P, i); coat.applyBoneTransform(i, v); v.applyMatrix4(coat.matrixWorld).applyMatrix4(back).sub(n); const r = Math.hypot(v.x, v.z); if (r > 0.22 || v.y < -0.06 || v.y > 0.09) continue;
    const a = Math.atan2(v.x, -v.z) / span, at = (a + 1) / 2 * N, k = Math.round(at); if (k < 0 || k > N) continue; const off = Math.abs(at - k) * 0.012;
    if (r > 0.128 && v.y > 0.015) { const s = Math.abs(v.y - 0.045) + off; if (s < so[k]) { so[k] = s; outer[k] = i; } } else if (r < 0.11 && r > 0.05 && v.y < 0.02) { const s = Math.abs(r - 0.078) + off; if (s < si[k]) { si[k] = s; inner[k] = i; } }
  }
  const ks = outer.map((_, k) => k).filter((k) => outer[k] >= 0 && inner[k] >= 0); if (ks.length < 8) return null;
  const out = new THREE.BufferGeometry(), src = ks.flatMap((k) => [outer[k], inner[k]]); for (const [name, A] of Object.entries(g.attributes)) { const a = A as THREE.BufferAttribute, w = a.itemSize, T = new Float32Array(src.length * w); src.forEach((s, j) => { for (let c = 0; c < w; c++) T[j * w + c] = a.getComponent(s, c); }); /* all of it the collar's colour, from one spot of the cloth */ if (name.startsWith('uv') || name === 'tangent') { const one = src[(ks.length >> 1) * 2]; src.forEach((_, j) => { for (let c = 0; c < w; c++) T[j * w + c] = a.getComponent(one, c); }); } out.setAttribute(name, name === 'skinIndex' ? new THREE.Uint16BufferAttribute(Uint16Array.from(T), w) : new THREE.Float32BufferAttribute(T, w)); }
  /* The inner edge is one even line round his neck, a little inside the skin and over the ragged rim of his jumper, and it moves as one piece with the neck. */ {
    const q = out.getAttribute('position'), w = coat.bindMatrix.clone().invert(), M = ks.length, I: THREE.Vector3[] = [], c = new THREE.Vector3(); for (let k = 0; k < M; k++) { I.push(v.fromBufferAttribute(q, k * 2 + 1).applyMatrix4(coat.bindMatrix).clone()); c.add(I[k]); } c.divideScalar(M);
    /* the middle of the neck from the outermost points left and right and the hindmost */ const xs = I.map((p) => p.x), zs = I.map((p) => p.z); c.x = (Math.min(...xs) + Math.max(...xs)) / 2; c.z = (Math.min(...zs) + Math.max(...zs)) / 2;
    const polar = I.map((p) => ({ a: Math.atan2(p.x - c.x, p.z - c.z), r: Math.hypot(p.x - c.x, p.z - c.z), y: p.y })); for (let k = 1; k < M; k++) { while (polar[k].a - polar[k - 1].a > Math.PI) polar[k].a -= 2 * Math.PI; while (polar[k].a - polar[k - 1].a < -Math.PI) polar[k].a += 2 * Math.PI; }
    const even = (get: (p: { a: number; r: number; y: number }) => number, k: number, wide: number) => { let t = 0, n = 0; for (let j = Math.max(0, k - wide * 2); j <= Math.min(M - 1, k + wide * 2); j++) { const g = Math.exp(-((j - k) ** 2) / (wide * wide)); t += get(polar[j]) * g; n += g; } return t / n; }, a0 = polar[0].a, a1 = polar[M - 1].a;
    const SI = out.getAttribute('skinIndex'), SW = out.getAttribute('skinWeight'), mid = (M >> 1) * 2 + 1; for (let k = 0; k < M; k++) { const a = a0 + (a1 - a0) * k / (M - 1), r = even((p) => p.r, k, 4) - 0.024, y = even((p) => p.y, k, 5) + 0.044, j = k * 2 + 1; v.set(c.x + Math.sin(a) * r, y, c.z + Math.cos(a) * r).applyMatrix4(w); q.setXYZ(j, v.x, v.y, v.z); for (let e = 0; e < 4; e++) { SI.setComponent(j, e, SI.getComponent(mid, e)); SW.setComponent(j, e, SW.getComponent(mid, e)); } }
  }
  under(coat, src[(ks.length >> 1) * 2], out);
  const idx: number[] = []; for (let j = 0; j + 1 < ks.length; j++) { const a = j * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } out.setIndex(idx);
  const m = new THREE.SkinnedMesh(out, coat.material); m.name = 'lining'; m.frustumCulled = false; m.receiveShadow = true; m.position.copy(coat.position); m.quaternion.copy(coat.quaternion); m.scale.copy(coat.scale); coat.parent!.add(m); m.bind(coat.skeleton, coat.bindMatrix); return m;
}

/** His bare shoulders are modelled under the coat and come to light below the collar's edge when he walks. Behind and at the sides they take the coat's own cloth. `one`: a point of the coat whose cloth they take, `ring`: the band above. */
function under(coat: THREE.SkinnedMesh, one: number, ring: THREE.BufferGeometry) {
  const g = coat.geometry, P = g.getAttribute('position'), n = P.count, I = g.index!, id = new Int32Array(n).map((_, i) => i), find = (i: number) => { while (id[i] !== i) i = id[i] = id[id[i]]; return i; }, seen = new Map<string, number>(), at: THREE.Vector3[] = [];
  for (let i = 0; i < n; i++) { const v = new THREE.Vector3().fromBufferAttribute(P, i).applyMatrix4(coat.bindMatrix), k = `${Math.round(v.x * 5000)},${Math.round(v.y * 5000)},${Math.round(v.z * 5000)}`, j = seen.get(k); at.push(v); if (j === undefined) seen.set(k, i); else id[find(i)] = find(j); }
  for (let t = 0; t < I.count; t += 3) { const a = find(I.getX(t)); id[find(I.getX(t + 1))] = a; id[find(I.getX(t + 2))] = a; }
  const boxes = new Map<number, THREE.Box3>(); at.forEach((v, i) => { const r = find(i); let b = boxes.get(r); if (!b) boxes.set(r, b = new THREE.Box3()); b.expandByPoint(v); });
  const c = new THREE.Vector3(), q = ring.getAttribute('position'), v = new THREE.Vector3(); for (let j = 1; j < q.count; j += 2) c.add(v.fromBufferAttribute(q, j).applyMatrix4(coat.bindMatrix)); c.divideScalar(q.count / 2);
  const uv = Object.keys(g.attributes).filter((k) => k.startsWith('uv')).map((k) => g.getAttribute(k));
  at.forEach((p, i) => { const b = boxes.get(find(i))!; if (b.max.x - b.min.x > 0.4 || b.max.x - b.min.x < 0.2 || b.min.y < c.y - 0.2 || b.max.y < c.y - 0.03 || p.y > c.y - 0.015 || p.z > c.z + 0.12) return; if (Math.hypot(p.x - c.x, p.z - c.z - 0.03) < 0.085) return; for (const u of uv) for (let e = 0; e < u.itemSize; e++) u.setComponent(i, e, u.getComponent(one, e)); });
  for (const u of uv) u.needsUpdate = true;
}
/** Under the buttons the two fronts of his coat part when he walks, and you looked in at its black inside. As on a real coat a strip of the same cloth lies behind them. It borrows its weights from the front above it, so it goes with both. */
export function facing(coat: THREE.SkinnedMesh): THREE.SkinnedMesh | null {
  const g = coat.geometry, P = g.getAttribute('position'), v = new THREE.Vector3(), all: { i: number; x: number; y: number; z: number }[] = [], XS = [-0.046, -0.03, -0.015, 0, 0.015, 0.03, 0.046], ROWS = 12;
  for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(coat.bindMatrix); if (Math.abs(v.x) < 0.11 && v.y > -0.34 && v.y < 0.12 && v.z > 0.07) all.push({ i, x: v.x, y: v.y, z: v.z }); } if (all.length < 40) return null;
  /* the outermost cloth near a spot */ const near = (x: number, y: number) => { let b = all[0], s = 9; for (const p of all) { const d = Math.hypot(p.x - x, (p.y - y) * 0.7) - p.z * 0.6; if (d < s) { s = d; b = p; } } return b; }, front = all.filter((p) => p.z > 0.1), foot = XS.map((x) => Math.min(...front.filter((p) => Math.abs(p.x - x) < 0.025).map((p) => p.y))), top = 0.035;
  const src: number[] = [], pos: number[] = [], w = coat.bindMatrix.clone().invert(); for (let r = 0; r < ROWS; r++) XS.forEach((x, c) => { const lo = Number.isFinite(foot[c]) ? foot[c] + 0.012 : -0.2, y = top + (lo - top) * r / (ROWS - 1), n = near(x, y); src.push(n.i); v.set(x, y, n.z - DEEP).applyMatrix4(w); pos.push(v.x, v.y, v.z); });
  const out = new THREE.BufferGeometry(), one = near(0.05, -0.05).i; for (const [name, A] of Object.entries(g.attributes)) { const a = A as THREE.BufferAttribute, k = a.itemSize, T = new Float32Array(src.length * k); src.forEach((s, j) => { const from = name.startsWith('uv') || name === 'tangent' || name === 'normal' ? one : s; for (let c = 0; c < k; c++) T[j * k + c] = a.getComponent(from, c); }); out.setAttribute(name, name === 'skinIndex' ? new THREE.Uint16BufferAttribute(Uint16Array.from(T), k) : new THREE.Float32BufferAttribute(name === 'position' ? Float32Array.from(pos) : T, k)); }
  const idx: number[] = [], C = XS.length; for (let r = 0; r + 1 < ROWS; r++) for (let c = 0; c + 1 < C; c++) { const a = r * C + c; idx.push(a, a + C, a + 1, a + 1, a + C, a + C + 1); } out.setIndex(idx);
  const m = new THREE.SkinnedMesh(out, coat.material); m.name = 'lining'; m.frustumCulled = false; m.receiveShadow = true; m.position.copy(coat.position); m.quaternion.copy(coat.quaternion); m.scale.copy(coat.scale); coat.parent!.add(m); m.bind(coat.skeleton, coat.bindMatrix); return m;
}
const DEEP = -0.011;

/* The two halves of his coat front hang on two bones. Where they meet, single points followed one or the other, and with one knee up
   the front tore into rags with holes between. Now the pull goes over from one side to the other little by little: one piece of cloth. */
export function whole(coat: THREE.SkinnedMesh) {
  const g = coat.geometry, P = g.getAttribute('position'), I = g.getAttribute('skinIndex') as THREE.BufferAttribute, W = g.getAttribute('skinWeight') as THREE.BufferAttribute, names = coat.skeleton.bones.map((b) => b.name), L = names.indexOf('hem_fl'), R = names.indexOf('hem_fr'), H = names.indexOf('pelvis'); if (L < 0 || R < 0 || H < 0) return;
  const v = new THREE.Vector3(), at: [number, number, number, number][] = [], sum: number[] = [], many: number[] = [], bin = (y: number) => (0.06 - y) / 0.03;
  for (let i = 0; i < P.count; i++) { let h = 0; for (let k = 0; k < 4; k++) { const b = I.getComponent(i, k); if (b === L || b === R) h += W.getComponent(i, k); } if (h < 0.01) continue; v.fromBufferAttribute(P, i).applyMatrix4(coat.bindMatrix); if (v.z < 0.08 || Math.abs(v.x) > 0.13) continue; at.push([i, v.x, v.y, h]); if (Math.abs(v.x) > 0.045) { const b = Math.max(0, Math.round(bin(v.y))); sum[b] = (sum[b] ?? 0) + h; many[b] = (many[b] ?? 0) + 1; } }
  const mean = (y: number) => { let s = 0, n = 0; const b = Math.max(0, bin(y)); for (let j = 0; j < sum.length; j++) { const w = Math.exp(-((j - b) ** 2)); if (many[j]) { s += w * sum[j]; n += w * many[j]; } } return n ? s / n : 0; }, ss = (x: number) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
  for (const [i, x, y, h] of at) {
    const mid = 1 - ss((Math.abs(x) - 0.03) / 0.05), T = h + (Math.max(h, mean(y)) - h) * mid, l = ss((x + 0.09) / 0.18), old = new Map<number, number>(); for (let k = 0; k < 4; k++) { const b = I.getComponent(i, k), w = W.getComponent(i, k); if (w > 0 && b !== L && b !== R) old.set(b, (old.get(b) ?? 0) + w); }
    /* two places for the hem, the two strongest of the rest beside them */ const rest = [...old].sort((a, b) => b[1] - a[1]).slice(0, 2), r = rest.reduce((a, b) => a + b[1], 0), k = r > 0 ? (1 - T) / r : 0, set: [number, number][] = [[L, T * l], [R, T * (1 - l)], ...rest.map(([b, w]) => [b, w * k] as [number, number])]; if (!rest.length) set.push([H, 1 - T]); while (set.length < 4) set.push([H, 0]);
    set.forEach(([b, w], c) => { I.setComponent(i, c, b); W.setComponent(i, c, w); });
  }
  I.needsUpdate = W.needsUpdate = true;
}

/** The piece of throat under his chin goes round as a tube, and at the back it stood out from his neck like a cardboard collar. In front it stays; at the sides and behind it goes into the neck, which is whole there. */
export function throat(m: THREE.SkinnedMesh) {
  const g = m.geometry, P = g.getAttribute('position'), n = P.count, T = new Float32Array(n * 3); let x0 = 0, z0 = 0; for (let i = 0; i < n; i++) { x0 += P.getX(i) / n; z0 += P.getZ(i) / n; }
  for (let i = 0; i < n; i++) { const x = P.getX(i) - x0, z = P.getZ(i) - z0, b = THREE.MathUtils.smoothstep(0.5 - 0.5 * z / (Math.hypot(x, z) || 1), 0.32, 0.62), k = 1 - 0.5 * b; T.set([x0 + x * k, P.getY(i), z0 + z * k], i * 3); }
  g.setAttribute('position', new THREE.BufferAttribute(T, 3)); g.computeBoundingSphere();
}
