import * as THREE from 'three';
import { Hero } from '../../foot/hero';
import type { Solids } from '../../foot/solids';
import type { Move, Person } from '../contract';
import type { Grey } from '../grey';
import type { Spot } from '../map';
import { cuffs } from './cuff';
/* You. The body and the walk are the finished figure's (foot/hero.ts); what is new is the power: a hand is held out to a thing far off and closes round it as if it were there.
   The arm points at the thing, never touches it, and shakes a little more the longer it holds. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 1, 0), clamp = (a: number, l: number, h: number) => Math.max(l, Math.min(h, a)), ease = (k: number) => k * k * (3 - 2 * k);
type Side = 'left' | 'right';
/** how far each joint closes round the thing in the air, rad: knuckle, middle, tip */ const CLAW: Record<string, [number, number, number]> = { index: [0.34, 0.52, 0.3], middle: [0.42, 0.6, 0.34], ring: [0.44, 0.62, 0.35], pinky: [0.4, 0.58, 0.34] };
/** and how wide the fingers stand while it does, rad to the thumb's side */ const WIDE: Record<string, number> = { index: 0.1, middle: 0.015, ring: -0.07, pinky: -0.17 };
/** where the wrist is beside a thing close by, m from its middle */ const NEAR = { out: 0.135, fw: 0.02, up: -0.07 };
/** seen with your own eyes: the wrist before you, m along the line to the thing, but always where you can see it, out to its side, and below */ const OWN = { far: 0.47, out: 0.05, down: 0.1 };
let kept: Hero | null = null;
/** loaded once, used in every scene */
async function body(solids: Solids, gl: THREE.WebGLRenderer) { if (kept) { kept.solids = solids; return kept; } const h = new Hero(solids); await h.load(undefined, undefined, gl); { const s = h.o.getObjectByName('hero_lod0_1'), c = h.o.getObjectByName('coat2'); /* the newer body has its own */ if (s && c) cuffs(s as THREE.SkinnedMesh, c as THREE.SkinnedMesh, (n) => h.bones[n]); } return (kept = h); }

export async function you(solids: Solids, gl: THREE.WebGLRenderer, at: Spot, floor: number): Promise<Grey> {
  const h = await body(solids, gl), B = h.bones, root = h.o, pos = V(at.x, floor, at.z); root.name = 'you'; root.position.copy(pos); h.yaw = at.yaw; h.speed = 0;
  const pow: Record<Side, { k: number; shut: number; to: THREE.Vector3; long: number }> = { left: { k: 0, shut: 0, to: V(), long: 0 }, right: { k: 0, shut: 0, to: V(), long: 0 } }; let t = 0, mine = false, gaze: THREE.Vector3 | null = null, gx = 0, gy = 0;
  const wp = (n: string) => V().setFromMatrixPosition(B[n].matrixWorld), q = new THREE.Quaternion(), P = new THREE.Quaternion(), keep = h['rest'] as Map<THREE.Object3D, THREE.Quaternion>;
  /** turns a joint about a line in the world; the figure takes it back before the next picture */
  const spin = (b: THREE.Object3D, ax: THREE.Vector3, a: number) => { if (!keep.has(b)) keep.set(b, b.quaternion.clone()); b.parent!.getWorldQuaternion(P); q.setFromAxisAngle(ax, a); b.quaternion.premultiply(P.clone().invert().multiply(q).multiply(P)).normalize(); b.updateMatrixWorld(true); };
  const frame = (s: 'l' | 'r') => { const w = wp('hand_' + s), D = wp('middle_01_' + s).sub(w).normalize(), I = wp('index_01_' + s).sub(w), K = wp('pinky_01_' + s).sub(w), M = s === 'r' ? I.cross(K) : K.cross(I); M.addScaledVector(D, -M.dot(D)).normalize(); return { D, M }; };
  function power(side: Side, dt: number) {
    const w = pow[side], to = p.reach[side], s = side === 'left' ? 'l' : 'r', i = side === 'left' ? 0 : 1; if (to) { w.to.copy(to); w.long += dt; } else w.long = 0; w.k += clamp((to ? 1 : 0) - w.k, -dt * 3.6, dt * 6.5); w.shut += clamp((to ? 1 : 0) - w.shut, -dt * 9, dt * 6); if (w.k < 0.002) return; const k = ease(w.k), shut = ease(w.shut);
    for (const n of ['clavicle_', 'upperarm_', 'lowerarm_', 'hand_']) if (!keep.has(B[n + s])) keep.set(B[n + s], B[n + s].quaternion.clone());
    const S = wp('upperarm_' + s), L = S.distanceTo(wp('lowerarm_' + s)) + wp('lowerarm_' + s).distanceTo(wp('hand_' + s)), dir = w.to.clone().sub(S), far = dir.length(); dir.normalize(); /* no arm goes behind its own back */ const fw = V(Math.sin(h.yaw), 0, Math.cos(h.yaw)), a = dir.dot(fw); if (a < 0.25) dir.addScaledVector(fw, 0.25 - a).normalize();
    const shake = Math.min(0.004, 0.0008 + w.long * 0.00016), out = V(-Math.cos(h.yaw), 0, Math.sin(h.yaw)).multiplyScalar(i ? 1 : -1), near = 1 - THREE.MathUtils.smoothstep(far, 0.62, 0.95);
    /* far off: the arm is held out to it, palm before it. Close to your face, as the shell is: the hand stands beside it, as if to take it, and never touches it */
    const wrist = S.clone().addScaledVector(dir, L * 0.86); wrist.y -= 0.05; if (p.eyes && near < 1) { const E = p.eyes, e = w.to.clone().sub(E.at), a = Math.atan2(e.x, e.z) - E.yaw, ya = E.yaw + clamp(Math.atan2(Math.sin(a), Math.cos(a)), i ? -0.19 : 0.1, i ? -0.1 : 0.19), pi = E.pitch + clamp(Math.atan2(e.y, Math.hypot(e.x, e.z)) - E.pitch, -0.12, 0.2), r = E.at.clone().addScaledVector(V(Math.sin(ya) * Math.cos(pi), Math.sin(pi), Math.cos(ya) * Math.cos(pi)), OWN.far).addScaledVector(out, OWN.out); r.y -= OWN.down; const v = r.clone().sub(S), l = v.length(); if (l > L * 0.95) r.copy(S).addScaledVector(v, L * 0.95 / l); wrist.lerp(r, 1 - near); } if (near > 0) wrist.lerp(w.to.clone().addScaledVector(out, NEAR.out).addScaledVector(fw, NEAR.fw).setY(w.to.y + NEAR.up), near); wrist.x += Math.sin(t * 43 + i) * shake; wrist.y += Math.sin(t * 37 + i * 2) * shake;
    h['bend'](i as 0 | 1, { p: wrist, k });
    const F0 = wp('hand_' + s).sub(wp('lowerarm_' + s)).normalize(), was = frame(s).M, eye = w.to.clone().sub(wp('hand_' + s)).normalize(), d = UP.clone().multiplyScalar(0.66).addScaledVector(eye, 0.62).addScaledVector(out, -0.12).normalize(); if (near > 0) { d.lerp(fw.clone().multiplyScalar(0.8).addScaledVector(UP, 0.55), near).normalize(); eye.lerp(out.clone().negate(), near); } /* a wrist folds only so far, else the skin leaves the sleeve */ { const a = d.angleTo(F0), most = 0.6; if (a > most) d.copy(F0).applyAxisAngle(F0.clone().cross(d.clone()).normalize(), most); } const N = eye.clone().addScaledVector(d, -eye.dot(d)).normalize();
    /* the forearm rolls with the palm, as the two bones in it do: turned in the wrist alone the cuff is wrung */ const a0 = was.addScaledVector(F0, -was.dot(F0)).normalize(), a1 = N.clone().addScaledVector(F0, -N.dot(F0)).normalize(), roll = Math.atan2(a0.clone().cross(a1).dot(F0), a0.dot(a1)); spin(B['upperarm_' + s], wp('lowerarm_' + s).sub(S).normalize(), 0); spin(B['lowerarm_' + s], F0, roll * 0.62 * k);
    h['flat'](i as 0 | 1, N, k, d);
    const f = frame(s), K = f.D.clone().cross(f.M).normalize(), tip = 0.18 + 0.82 * shut; for (const [n, c] of Object.entries(CLAW)) { const b = B[`${n}_01_${s}`], v = wp(`${n}_02_${s}`).sub(wp(`${n}_01_${s}`)).normalize(), e = K.clone().multiplyScalar(i ? -1 : 1), nowA = Math.atan2(v.dot(e), v.dot(f.D)); void nowA; if (!keep.has(b)) keep.set(b, b.quaternion.clone()); spin(b, f.M, (i ? 1 : -1) * WIDE[n] * k); c.forEach((r, j) => spin(B[`${n}_0${j + 1}_${s}`], K, r * tip * k)); }
    for (const [j, r] of [['01', 0.12], ['02', 0.22], ['03', 0.24]] as const) spin(B[`thumb_${j}_${s}`], f.D, (i ? -1 : 1) * r * tip * k);
  }
  const p: Grey = { who: 'you', root, pos, yaw: at.yaw, height: 1.78, held: [], reach: { left: null, right: null }, flat: 0,
    move: (m: Move, o) => { if (o?.once && m === 'throw' && h.has('send')) void h.play('send', 1.6); if (m === 'miss' && h.has('hurt')) void h.play('hurt'); }, look: (a) => { gaze = a; }, talk: () => { /* his mouth: with the living face */ }, hand: (side) => { const s = side === 'left' ? 'l' : 'r', f = frame(s); return wp('hand_' + s).addScaledVector(f.D, 0.085).addScaledVector(f.M, 0.03); }, holds: (o) => { p.held = o ? [o] : []; },
    step: (dt) => { t += dt; h.glide(dt, pos.x, pos.z, p.yaw, 0, true); root.position.copy(pos); root.updateMatrixWorld(true); power('left', dt); power('right', dt);
      { let x = 0, y = 0; if (gaze && B.Head) { const v = gaze.clone().sub(wp('Head')); x = clamp(Math.atan2(Math.sin(Math.atan2(v.x, v.z) - h.yaw), Math.cos(Math.atan2(v.x, v.z) - h.yaw)), -1, 1); y = clamp(Math.atan2(v.y, Math.hypot(v.x, v.z)), -0.5, 0.5); } const c = Math.min(1, dt * 5); gx += (x - gx) * c; gy += (y - gy) * c; if (Math.abs(gx) + Math.abs(gy) > 0.005) { const r = V(Math.cos(h.yaw), 0, -Math.sin(h.yaw)); for (const n of ['neck_01', 'Head']) { spin(B[n], UP, gx * 0.5); spin(B[n], r, -gy * 0.5); } } } },
    arms: (on) => { if (on === mine) return; mine = on; B.neck_01.scale.setScalar(on ? 0.001 : 1); root.updateMatrixWorld(true); root.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && /scarf|plug/i.test(m.name + (m.material as THREE.Material).name)) { m.userData.was ??= m.visible; m.visible = on ? false : (m.userData.was as boolean); } }); },
    free: () => { p.arms(false); root.removeFromParent(); } };
  p.step(0); return p;
}
export type { Person };
