import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

/** half the width of the iron ball, in metres */ export const BALL = 0.072;
/** where the fuse burns, in the bomb's own frame */ export const TIP = new THREE.Vector3(0.034, 0.139, 0.012);

/** one colour for a whole part, so the bomb is drawn in one go */
function paint(g: THREE.BufferGeometry, hex: number, rough: (p: THREE.Vector3) => number = () => 1) {
  const c = new THREE.Color(hex), at = g.attributes.position, p = new THREE.Vector3(), out = new Float32Array(at.count * 3);
  for (let i = 0; i < at.count; i++) { const k = rough(p.fromBufferAttribute(at, i)); out.set([c.r * k, c.g * k, c.b * k], i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(out, 3)); return g.index ? g.toNonIndexed() : g;
}

/** a hand bomb of 1905: two cast halves with the seam of the mould between them, a screwed plug, a cord that burns */
export function shape(): THREE.BufferGeometry {
  const ring: THREE.Vector2[] = [], R = BALL;
  for (let i = 0; i <= 34; i++) { const a = -Math.PI / 2 + (i / 34) * (Math.PI / 2 + 1.2); ring.push(new THREE.Vector2(Math.max(1e-4, Math.cos(a) * R), Math.sin(a) * R)); }
  const y = Math.sin(1.2) * R; ring.push(new THREE.Vector2(0.024, y + 0.005), new THREE.Vector2(0.024, y + 0.011), new THREE.Vector2(0.0005, y + 0.0112));
  const ball = new THREE.LatheGeometry(ring, 44), at = ball.attributes.position, p = new THREE.Vector3();
  /* cast in sand: never quite smooth, with the seam standing up a hair's breadth all the way round */
  const lump = (q: THREE.Vector3) => Math.sin(q.x * 190 + 2 * Math.sin(q.y * 130)) * Math.sin(q.z * 170 + 1.7) * Math.sin(q.y * 150 + 0.6);
  for (let i = 0; i < at.count; i++) { p.fromBufferAttribute(at, i); if (p.y < y) p.multiplyScalar(1 + 0.02 * lump(p)); at.setXYZ(i, p.x, p.y, p.z); }
  ball.computeVertexNormals();
  const seam = new THREE.TorusGeometry(R * 0.996, 0.0022, 5, 40);
  const plug = new THREE.CylinderGeometry(0.0165, 0.0175, 0.013, 6).translate(0, y + 0.016, 0), collar = new THREE.CylinderGeometry(0.008, 0.009, 0.01, 10).translate(0, y + 0.027, 0);
  const cord = new THREE.TubeGeometry(new THREE.CatmullRomCurve3([new THREE.Vector3(0, y + 0.028, 0), new THREE.Vector3(0.003, y + 0.045, 0.002), new THREE.Vector3(0.016, y + 0.062, 0.007), TIP]), 10, 0.0036, 6);
  const parts = [paint(ball, 0x35322e, (q) => 1 + 0.5 * lump(q) + 0.35 * Math.sin(q.x * 60 + 1) * Math.sin(q.z * 48 + q.y * 70)), paint(seam, 0x5a544c), paint(plug, 0x6e5228), paint(collar, 0x54401f), paint(cord, 0x9c8a66, (q) => (q.distanceTo(TIP) < 0.014 ? 0.12 : 1))];
  for (const g of parts) for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'color'].includes(k)) g.deleteAttribute(k);
  return mergeGeometries(parts)!;
}
export const iron = () => new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.7, metalness: 0.35 });

const X = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0), turned = new THREE.Quaternion();
/** how a thrown bomb lies in the air: end over end, a low hop on the stones, then it rolls out and comes to rest on its side */
export function tumble(b: { x: number; y: number; z: number; x0: number; z0: number; tx: number; tz: number; t: number; fly: number }, low: number, floor: number, pos: THREE.Vector3, q: THREE.Quaternion) {
  const dx = b.tx - b.x0, dz = b.tz - b.z0, d = Math.hypot(dx, dz) || 1, W = 9, after = b.t - b.fly;
  /* the angle still to come; it runs on without a jump when it lands */ const rest = after < 0 ? W / 5 - W * after : (W / 5) * Math.exp(-5 * after);
  X.set(dz / d, 0, -dx / d); q.setFromAxisAngle(X, 1.05 - rest);
  const back = (after < 0 ? (W / 5) * Math.min(1, b.t / b.fly) : rest) * BALL, hop = after > 0 && after < 0.26 ? 0.09 * Math.sin((after / 0.26) * Math.PI) : 0;
  pos.set(b.x - (dx / d) * back, Math.max(low + b.y, floor + BALL + hop), b.z - (dz / d) * back);
}
/** hanging at his shoulder: it turns slowly */
export const drift = (t: number, q: THREE.Quaternion) => q.setFromAxisAngle(UP, t * 0.9).multiply(turned.setFromAxisAngle(X.set(1, 0, 0), 0.35 + 0.12 * Math.sin(t * 1.3)));
