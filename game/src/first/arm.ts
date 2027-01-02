/* His own sleeve, when a hand swings far across the view: the cloth follows the arm to the shoulder, so the open end of the sleeve never comes into the picture.
   `at` is the shoulder, in the same frame as the hand's root (the view: x right, y up, z towards him). Without `at` the sleeve is straight again. */
import * as THREE from 'three';
type Kept = { p: Float32Array; n: Float32Array; bent: boolean }; const kept = new WeakMap<THREE.Mesh, Kept>();
type H = { root: THREE.Object3D; sleeve: THREE.Mesh };
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), c = V(), t = V(), o = V(), nn = V(), q = new THREE.Quaternion(), S = V(), A = V(), B = V(), I = new THREE.Quaternion();
export function sleeveTo(hand: H, at?: THREE.Vector3, w = 1): void {
  const g = hand.sleeve.geometry, P = g.getAttribute('position') as THREE.BufferAttribute, N = g.getAttribute('normal') as THREE.BufferAttribute; let k = kept.get(hand.sleeve); if (!k) { k = { p: new Float32Array(P.array), n: new Float32Array(N.array), bent: false }; kept.set(hand.sleeve, k); }
  if (!at || w < 1e-3) { if (k.bent) { (P.array as Float32Array).set(k.p); (N.array as Float32Array).set(k.n); P.needsUpdate = N.needsUpdate = true; k.bent = false; } return; }
  const x0 = 0.045, L = 0.44 + 0.0235 - x0, side = Math.sign(k.p[3 * (P.count - 1)]) || 1, dir = V(side, 0, 0); S.copy(at).sub(hand.root.position).applyQuaternion(I.copy(hand.root.quaternion).invert()); A.set(side * x0, 0, 0);
  const far = S.distanceTo(A), on = Math.max(-1, Math.min(1, t.copy(S).sub(A).dot(dir) / (far || 1))); B.copy(A).addScaledVector(dir, L / 2 + (Math.min(0.26, far * (0.34 + 0.16 * on)) - L / 2) * w); S.lerp(t.copy(A).addScaledVector(dir, L), 1 - w);
  for (let i = 0; i < P.count; i++) { const x = k.p[3 * i], u = (Math.abs(x) - x0) / L; if (u <= 0) { P.setXYZ(i, x, k.p[3 * i + 1], k.p[3 * i + 2]); N.setXYZ(i, k.n[3 * i], k.n[3 * i + 1], k.n[3 * i + 2]); continue; }
    const v = 1 - u; c.set(0, 0, 0).addScaledVector(A, v * v).addScaledVector(B, 2 * v * u).addScaledVector(S, u * u); t.copy(B).sub(A).multiplyScalar(v).addScaledVector(S, u).addScaledVector(B, -u).normalize(); q.setFromUnitVectors(dir, t);
    o.set(0, k.p[3 * i + 1], k.p[3 * i + 2]).applyQuaternion(q).add(c); nn.set(k.n[3 * i], k.n[3 * i + 1], k.n[3 * i + 2]).applyQuaternion(q); P.setXYZ(i, o.x, o.y, o.z); N.setXYZ(i, nn.x, nn.y, nn.z); }
  P.needsUpdate = N.needsUpdate = true; k.bent = true;
}
const e = V(), to = V(), ax = V(), from = V(); const smooth = (k: number) => { const u = Math.max(0, Math.min(1, k)); return u * u * (3 - 2 * u); };
/** one hand on a round handle that swings (its axis is the thing's z): the fist turns round the handle until the forearm comes from his own shoulder, and the sleeve goes on to it. Nothing changes while the arm already points there. */
export function armTo(hand: H & { side: 'l' | 'r' }, on: THREE.Object3D): void {
  const r = hand.root, s = hand.side === 'r' ? 1 : -1; e.set(s, 0, 0).applyQuaternion(r.quaternion); to.set(0.21 * s, -0.42, 0.10).sub(r.position).normalize(); const w = smooth((Math.acos(Math.max(-1, Math.min(1, e.dot(to)))) - 0.62) / 0.5); if (w > 0) { ax.set(0, 0, 1).applyQuaternion(on.quaternion); from.copy(e).addScaledVector(ax, -e.dot(ax)).normalize(); const p = to.clone().addScaledVector(ax, -to.dot(ax)).normalize(); const a = Math.atan2(nn.copy(from).cross(p).dot(ax), from.dot(p)) * w; q.setFromAxisAngle(ax, a); r.position.sub(on.position).applyQuaternion(q).add(on.position); r.quaternion.premultiply(q); }
  r.updateMatrix(); sleeveTo(hand, to.set(0.21 * s, -0.42, 0.10), w);
}
