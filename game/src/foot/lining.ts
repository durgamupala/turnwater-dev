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
  /* the inner edge lies a little higher on the neck, over the ragged rim of his jumper */ { const q = out.getAttribute('position'), up = new THREE.Vector3(), w = coat.bindMatrix.clone().invert(); for (let j = 1; j < q.count; j += 2) { v.fromBufferAttribute(q, j).applyMatrix4(coat.bindMatrix); up.set(v.x, v.y + 0.024, v.z).applyMatrix4(w); q.setXYZ(j, up.x, up.y, up.z); } }
  const idx: number[] = []; for (let j = 0; j + 1 < ks.length; j++) { const a = j * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } out.setIndex(idx);
  const m = new THREE.SkinnedMesh(out, coat.material); m.name = 'lining'; m.frustumCulled = false; m.receiveShadow = true; m.position.copy(coat.position); m.quaternion.copy(coat.quaternion); m.scale.copy(coat.scale); coat.parent!.add(m); m.bind(coat.skeleton, coat.bindMatrix); return m;
}
