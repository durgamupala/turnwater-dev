import * as THREE from 'three';
import { local, STEP_UP, type Solids } from '../foot/solids';
/* A walking body is more than a round post: a knee, a swinging hand or a coat hem reaches further out than its middle.
   After each step the limbs themselves are asked against the hard edges, and the whole body is put back by as much as the deepest one asks. */
/** bone, how thick he is there with his clothes on, m; and how far on towards the next one to look too */
const PARTS: [string, number, string?][] = [['foot', 0.055, 'ball'], ['ball', 0.065], ['calf', 0.085, 'foot'], ['thigh', 0.11, 'calf'], ['upperarm', 0.085, 'lowerarm'], ['lowerarm', 0.065, 'hand'], ['hand', 0.07]];
/** a finger's breadth is always left, because he goes on moving before he is asked again */ const AIR = 0.04, MOST = 0.12;
const a = new THREE.Vector3(), b = new THREE.Vector3();
export interface Limbs { bones: Record<string, THREE.Object3D>; pos: { x: number; y: number; z: number } }
/** how far this body has to go back, m. `free` = hands that hold or reach for something are not asked */
export function pushed(who: Limbs, solids: Solids, free: { l: boolean; r: boolean }, own?: object, held: THREE.Object3D[] = []): [number, number] {
  let x0 = 0, x1 = 0, z0 = 0, z1 = 0; /* a step he can stand on is no wall: his foot is set on top of it (human.ts land), or he would be thrown back at every door step */ const near = [...solids.near(who.pos.x, who.pos.z, held.length ? 1.6 : 0.9)].filter((s) => !s.eye && s.y1 > who.pos.y + STEP_UP);
  const ask = (p: THREE.Vector3, r: number, over = 0) => { for (const s of near) { if (p.y + r * 0.5 < s.y0 || p.y - r * 0.5 > s.y1 + over || s.y1 < who.pos.y + 0.06) continue; const [u, v] = local(s, p.x, p.z), R = r + AIR; let ex: number, ez: number, d: number;
    if (s.round) { d = Math.hypot(u, v) || 1e-6; ex = u / d; ez = v / d; d -= s.round; } else { const gu = Math.abs(u) - s.hx, gv = Math.abs(v) - s.hz; if (gu <= 0 && gv <= 0) { /* out again on the side where he stands, never through to the other */ const [mu, mv] = local(s, who.pos.x, who.pos.z), su = Math.abs(mu) > s.hx, sv = Math.abs(mv) > s.hz, du = s.hx - u * Math.sign(mu || 1), dv = s.hz - v * Math.sign(mv || 1); if (su && (!sv || du < dv) || !su && !sv && gu > gv) { ex = Math.sign(mu) || 1; ez = 0; d = -du; } else { ex = 0; ez = Math.sign(mv) || 1; d = -dv; } } else { ex = gu > 0 ? gu * Math.sign(u) : 0; ez = gv > 0 ? gv * Math.sign(v) : 0; d = Math.hypot(ex, ez); ex /= d; ez /= d; } }
    if (d >= R) continue; const k = R - d, c = Math.cos(s.turn), n = Math.sin(s.turn), px = (ex * c + ez * n) * k, pz = (-ex * n + ez * c) * k; x0 = Math.min(x0, px); x1 = Math.max(x1, px); z0 = Math.min(z0, pz); z1 = Math.max(z1, pz); } };
  /* other people are round and stand on the ground */ for (const b of solids.bodies) if (b !== own && b.r > 0 && Math.hypot(b.x - who.pos.x, b.z - who.pos.z) < 0.9) { const r = b.r - 0.03 - (b.give ?? 0); if (r > 0.05) near.push({ x: b.x, z: b.z, turn: 0, hx: r, hz: r, round: r, y0: who.pos.y - 0.5, y1: who.pos.y + 1.7 }); }
  if (!near.length) return [0, 0];
  for (const s of ['l', 'r'] as const) for (const [n, r, on] of PARTS) { if (free[s] && /lowerarm|hand/.test(n)) continue; const o = who.bones[`${n}_${s}`]; if (!o) continue; a.setFromMatrixPosition(o.matrixWorld); /* a hand does not swing in over a table where things stand */ const over = n === 'hand' ? 0.15 : 0; ask(a, r, over); if (on) { const q = who.bones[`${on}_${s}`]; if (q) { b.setFromMatrixPosition(q.matrixWorld).lerp(a, 0.5); ask(b, r); } } }
  /* a long thing he carries, a plank or a ladder, is as hard as he is */ for (const o of held) { const l = length(o); if (l.long < 0.5) continue; o.updateWorldMatrix(true, false); for (let i = 0; i <= 8; i++) { b.copy(l.a).lerp(l.b, i / 8).applyMatrix4(o.matrixWorld); ask(b, l.thick); } }
  /* squeezed from two sides he stays in the middle */ const c = (v: number) => Math.max(-MOST, Math.min(MOST, v)); return [c(x0 + x1), c(z0 + z1)];
}
/** the middle line of a thing, in its own frame, and how far its edge is from it across */
const known = new WeakMap<THREE.Object3D, { a: THREE.Vector3; b: THREE.Vector3; long: number; thick: number }>();
function length(o: THREE.Object3D) { let l = known.get(o); if (l) return l; o.updateWorldMatrix(true, true); const box = new THREE.Box3(), back = o.matrixWorld.clone().invert(), m4 = new THREE.Matrix4(); o.traverse((q) => { const m = q as THREE.Mesh; if (!m.isMesh) return; m.geometry.computeBoundingBox(); box.union(m.geometry.boundingBox!.clone().applyMatrix4(m4.multiplyMatrices(back, m.matrixWorld))); });
  const s = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3()), k = s.x >= s.y && s.x >= s.z ? 'x' : s.y >= s.z ? 'y' : 'z', w = [s.x, s.y, s.z].sort((p, q) => p - q), a = c.clone(), e = c.clone(), t = w[1] / 2; a[k] -= Math.max(0, w[2] / 2 - t * 0.5); e[k] += Math.max(0, w[2] / 2 - t * 0.5); l = { a, b: e, long: w[2], thick: t }; known.set(o, l); return l; }

/** the limbs a loose ball bounces off: from, to, how thick with clothes on */
const LIMBS: [string, string, number][] = [['pelvis', 'spine_03', 0.17], ['spine_03', 'Head', 0.12], ...(['l', 'r'] as const).flatMap((s): [string, string, number][] => [['thigh_' + s, 'calf_' + s, 0.09], ['calf_' + s, 'foot_' + s, 0.07], ['foot_' + s, 'ball_' + s, 0.06], ['upperarm_' + s, 'lowerarm_' + s, 0.065], ['lowerarm_' + s, 'hand_' + s, 0.05]])];
const c = new THREE.Vector3(), n = new THREE.Vector3(), HEAD = 0.12;
/** a ball that flies, rolls or lies there never goes into somebody: it is put before the limb and springs back a little. True if it touched */
export function off(who: Limbs, f: { p: { x: number; y: number; z: number }; v: { x: number; y: number; z: number }; r: number }): boolean {
  if (Math.hypot(f.p.x - who.pos.x, f.p.z - who.pos.z) > 1.7) return false; let hit = false;
  for (const [u, w, r] of LIMBS) { const A = who.bones[u], B = who.bones[w]; if (!A || !B) continue; a.setFromMatrixPosition(A.matrixWorld); b.setFromMatrixPosition(B.matrixWorld); if (w === 'Head') { n.copy(b).sub(a).normalize(); b.addScaledVector(n, HEAD); } c.set(f.p.x, f.p.y, f.p.z); n.copy(b).sub(a); const k = Math.max(0, Math.min(1, c.clone().sub(a).dot(n) / (n.lengthSq() || 1))); n.multiplyScalar(k).add(a).negate().add(c); const d = n.length(), R = r + f.r; if (d >= R) continue;
    if (d < 1e-4) n.set(1, 0, 0); else n.divideScalar(d); if (n.y < -0.3) { n.y = 0; if (n.lengthSq() < 1e-4) n.set(1, 0, 0); n.normalize(); } f.p.x += n.x * (R - d); f.p.y += n.y * (R - d); f.p.z += n.z * (R - d); const v = f.v.x * n.x + f.v.y * n.y + f.v.z * n.z; if (v < 0) { f.v.x -= 1.35 * v * n.x; f.v.y -= 1.35 * v * n.y; f.v.z -= 1.35 * v * n.z; } hit = true; }
  return hit;
}
