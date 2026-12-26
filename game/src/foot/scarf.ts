import * as THREE from 'three';

/* The two ends of his scarf hang from his chest, the front of his coat goes with his belly. When he leaned into a turn the coat came
   through the wool and left only a spike of it. Before each picture both ends are laid on the cloth again, as far off it as they were made. */
export class Scarf {
  private ends: { b: THREE.Bone; y: number; at: { i: number; w: number; gap: number; on: number[] }[] }[] = []; private cloth: number[] = []; private now: Float32Array; private chest: number; private put = new Map<THREE.Bone, [THREE.Quaternion, THREE.Quaternion]>();
  constructor(private coat: THREE.SkinnedMesh) {
    const g = coat.geometry, P = g.getAttribute('position'), I = g.getAttribute('skinIndex'), W = g.getAttribute('skinWeight'), S = coat.skeleton, names = S.bones.map((b) => b.name), v = new THREE.Vector3(), L = names.indexOf('scarf_l'), R = names.indexOf('scarf_r'); this.chest = names.indexOf('spine_03');
    const wool: Record<number, { i: number; w: number; p: THREE.Vector3 }[]> = { [L]: [], [R]: [] }, coatAt: { i: number; p: THREE.Vector3 }[] = [];
    if (L >= 0 && R >= 0 && this.chest >= 0) for (let i = 0; i < P.count; i++) { let l = 0, r = 0; for (let k = 0; k < 4; k++) { const b = I.getComponent(i, k), w = W.getComponent(i, k); if (b === L) l += w; else if (b === R) r += w; } v.fromBufferAttribute(P, i).applyMatrix4(coat.bindMatrix); if (l + r > 0.4) wool[l > r ? L : R].push({ i, w: l + r, p: v.clone() }); else if (l + r === 0 && v.z > 0.04 && Math.abs(v.x) < 0.17 && v.y > 0.1 && v.y < 0.62) coatAt.push({ i, p: v.clone() }); }
    const place = new Map<number, number>(); for (const k of [L, R]) { if (k < 0 || !wool[k].length) continue; const pivot = v.setFromMatrixPosition(S.boneInverses[k].clone().invert()).y; /* the points nearest the coat, a few on every height */ const rows = new Map<string, typeof wool[number]>(); for (const q of wool[k]) { if (pivot - q.p.y < 0.08) continue; const c = Math.round(q.p.y / 0.035) + ',' + Math.round(q.p.x / 0.035); (rows.get(c) ?? rows.set(c, []).get(c)!).push(q); }
      const at: (typeof this.ends)[number]['at'] = []; for (const row of rows.values()) { const q = row.reduce((a, b) => (b.p.z > a.p.z ? b : a)), on = coatAt.filter((c) => Math.abs(c.p.x - q.p.x) < 0.05 && Math.abs(c.p.y - q.p.y) < 0.05); if (!on.length) continue; at.push({ i: q.i, w: q.w, gap: q.p.z - Math.max(...on.map((c) => c.p.z)), on: on.map((c) => { let n = place.get(c.i); if (n === undefined) { place.set(c.i, n = this.cloth.length); this.cloth.push(c.i); } return n; }) }); }
      this.ends.push({ b: S.bones[k], y: pivot, at }); }
    this.now = new Float32Array(this.cloth.length * 3);
  }
  /** once the whole body stands as it will be seen */
  lay() {
    for (const [b, [own, laid]] of this.put) if (b.quaternion.equals(laid)) b.quaternion.copy(own); this.put.clear(); if (!this.ends.length || !this.coat.visible) return;
    const { coat } = this, S = coat.skeleton, P = coat.geometry.getAttribute('position'), v = new THREE.Vector3(), C = new THREE.Matrix4().multiplyMatrices(S.bones[this.chest].matrixWorld, S.boneInverses[this.chest]), back = C.clone().invert(), A = this.now, see = (i: number) => { v.fromBufferAttribute(P, i); coat.applyBoneTransform(i, v); return v.applyMatrix4(coat.matrixWorld).applyMatrix4(back); }, side = new THREE.Vector3(1, 0, 0).transformDirection(C), Q = new THREE.Quaternion(), T = new THREE.Quaternion();
    S.bones[this.chest].updateWorldMatrix(true, true); this.cloth.forEach((i, n) => see(i).toArray(A, n * 3));
    for (const e of this.ends) { const own = e.b.quaternion.clone(); let all = 0; for (let pass = 0; pass < 3; pass++) { let a = 0; for (const q of e.at) { const p = see(q.i); let z = -9; /* thick wool: a finger off the coat */ for (const n of q.on) z = Math.max(z, A[n * 3 + 2]); /* a cloth point that has gone elsewhere no longer lies under it */ const under = z + q.gap + 0.012 - p.z, arm = Math.max(0.08, (e.y - p.y) * q.w); if (under > 0) a = Math.max(a, Math.atan(under / arm)); } a = Math.min(a, 1.1 - all); if (a < 0.004) break; all += a; Q.setFromAxisAngle(side, -a); e.b.parent!.getWorldQuaternion(T); e.b.quaternion.premultiply(T.clone().invert().multiply(Q).multiply(T)); e.b.updateMatrixWorld(true); }
      if (all) this.put.set(e.b, [own, e.b.quaternion.clone()]); this.last = Math.max(this.last * 0.9, all); }
  }
  /** for the tests: how far it was turned */ last = 0;
}
