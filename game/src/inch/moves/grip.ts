import * as THREE from 'three';
/* Fingers that close on the thing itself. Each finger bends joint by joint from open until it touches, as real fingers do; so a hand on a plank, a cup or a sheet of paper is a different hand each time, and no finger goes in. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion();
/** how far a point (in the world) is outside the thing, m; below 0 it is inside */
export type Shape = (p: THREE.Vector3) => number;
/** the shape of a thing as its hard edge: a ball, something round and long, or a box. userData.shape = 'ball' | 'round' | 'box' says which when the mesh does not; userData.away(point in its own space) knows a crooked one exactly */
export function shapeOf(o: THREE.Object3D): { shape: Shape; size: THREE.Vector3; mid: THREE.Vector3; kind: 'ball' | 'round' | 'box' } {
  o.updateMatrixWorld(true); const inv = o.matrixWorld.clone().invert(), b = new THREE.Box3(), M = new THREE.Matrix4(); let type = ''; o.traverse((x) => { const m = x as THREE.Mesh; if (!m.isMesh) return; m.geometry.boundingBox ?? m.geometry.computeBoundingBox(); type ||= m.geometry.type; b.union(m.geometry.boundingBox!.clone().applyMatrix4(M.multiplyMatrices(inv, m.matrixWorld))); });
  if (b.isEmpty()) b.set(V(-0.03, -0.03, -0.03), V(0.03, 0.03, 0.03)); const s = o.getWorldScale(V()).x, size = b.getSize(V()).multiplyScalar(s), mid = b.getCenter(V()), kind = (o.userData.shape as 'ball' | 'round' | 'box') ?? (/Sphere|Icosa/.test(type) ? 'ball' : /Cylinder/.test(type) ? 'round' : 'box'), h = size.clone().multiplyScalar(0.5), q = V();
  const own = o.userData.away as ((q: THREE.Vector3) => number) | undefined; const shape: Shape = (p) => { q.copy(p); if (own) return own(o.worldToLocal(q)) * s; o.worldToLocal(q).sub(mid).multiplyScalar(s); if (kind === 'ball') return q.length() - Math.max(h.x, h.y, h.z); if (kind === 'round') { const r = Math.hypot(q.x, q.z) - Math.max(h.x, h.z), y = Math.abs(q.y) - h.y; return Math.min(Math.max(r, y), 0) + Math.hypot(Math.max(r, 0), Math.max(y, 0)); } const x = Math.abs(q.x) - h.x, y = Math.abs(q.y) - h.y, z = Math.abs(q.z) - h.z; return Math.min(Math.max(x, y, z), 0) + Math.hypot(Math.max(x, 0), Math.max(y, 0), Math.max(z, 0)); };
  return { shape, size, mid, kind };
}
const NAMES = ['index', 'middle', 'ring', 'pinky', 'thumb'] as const;
/** how far each joint can bend from straight, rad */ const MOST = [1.45, 1.75, 1.1], THUMB = [0.6, 0.75, 1.1];
export interface Fingers { /** each finger bone, straight and half a fist, in its parent */ rest: Map<THREE.Object3D, [THREE.Quaternion, THREE.Quaternion, THREE.Quaternion]>; bones: Record<string, THREE.Object3D> }
/** half as thick as a finger is, m, from its root to its tip */ const THICK = [0.0095, 0.0085, 0.0075];
export function grip(f: Fingers, s: 'l' | 'r', shape: Shape, /** 0 to 1: how firmly; under 1 the fingers stop short */ firm = 1, thumb: Shape = shape): Map<THREE.Object3D, THREE.Quaternion> {
  const out = new Map<THREE.Object3D, THREE.Quaternion>(), H = f.bones['hand_' + s]; H.updateWorldMatrix(true, true); const at = (o: THREE.Object3D) => V().setFromMatrixPosition(o.matrixWorld);
  for (const n of NAMES) { const J = [1, 2, 3].map((k) => f.bones[`${n}_0${k}_${s}`]).filter(Boolean); if (J.length < 3) continue; const tip = f.bones[`${n}_04_leaf_${s}`], end = tip ? tip.position.clone() : J[2].position.clone().multiplyScalar(0.82), was = J.map((b) => b.quaternion.clone());
    const ax = J.map((b) => { const [a, e] = f.rest.get(b)!, d = a.clone().invert().multiply(e); if (d.w < 0) d.set(-d.x, -d.y, -d.z, -d.w); const l = Math.hypot(d.x, d.y, d.z); return l > 1e-4 ? V(d.x, d.y, d.z).divideScalar(l) : V(0, 0, 1); }); /* the last joint of the thumb folds as its middle one does */ const most = n === 'thumb' ? THUMB : MOST;
    const bend = [0, 0, 0], put = () => J.forEach((b, k) => { b.quaternion.copy(f.rest.get(b)![0]).multiply(Q().setFromAxisAngle(ax[k], bend[k])); b.updateMatrixWorld(true); });
    const free = (from: number) => { put(); const P = [at(J[0]), at(J[1]), at(J[2]), end.clone().applyMatrix4(J[2].matrixWorld)]; let d = 9; for (let k = from; k < 3; k++) for (const u of [0.35, 0.7, 1]) d = Math.min(d, (n === 'thumb' ? thumb : shape)(P[k].clone().lerp(P[k + 1], u)) - THICK[k]); return d; };
    /* open first: a hand that comes to a thing is wider than the thing */ bend[0] = -0.35; bend[1] = -0.35; bend[2] = -0.15; if (n === 'thumb') bend.fill(-0.2); const open = [...bend]; let stop = [false, false, false];
    /* a relaxed hand bends all three at once; whichever part touches first stops everything before it, the rest goes on round the thing */
    for (let i = 0; i < 90 && !stop[2]; i++) { for (let k = 0; k < 3; k++) if (!stop[k]) { const b = bend[k]; bend[k] = Math.min(most[k], b + 0.03 * [1, 1.25, 0.8][k]); if (free(k) < 0) { bend[k] = b; for (let m = 0; m <= k; m++) stop[m] = true; } else if (bend[k] >= most[k]) stop[k] = true; } }
    J.forEach((b, k) => { bend[k] = open[k] + (bend[k] - open[k]) * firm; }); put(); J.forEach((b, k) => { out.set(b, b.quaternion.clone()); b.quaternion.copy(was[k]); }); J[0].updateMatrixWorld(true); }
  return out;
}
