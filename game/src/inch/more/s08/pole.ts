import * as THREE from 'three';
import { shapeOf } from '../../moves/grip';
import type { Human } from '../../moves/human';
/* Two hands round a pole, a broom for instance: the palms lie on the wood on both sides, then the fingers close round it where it really is. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export function pole(h: Human, /** the pole itself, its long side is y */ wood: THREE.Object3D, /** half as thick as it is, m */ r: number, /** how high up the pole, m from its foot */ up: { l: number; r: number }): { end: () => void } {
  let on = true, closed = false; const at = (s: 'l' | 'r') => { const o = wood.parent!; o.updateWorldMatrix(true, true); return o.localToWorld(V(0, up[s], 0)); }, out = (s: 'l' | 'r') => (s === 'l' ? 1 : -1);
  for (const s of ['l', 'r'] as const) { const k = out(s), palm = () => h.dir(-k * 0.9, 0, 0.45).normalize(); h.kept.add(s); h.send(s, { time: 0.4, at: () => at(s).addScaledVector(palm(), -(r + 0.003 + h.plump(s) * 0.5)), palm, fingers: () => h.dir(k * 0.42, 0.18, 0.88).normalize(), elbow: () => h.dir(k * 0.6, -0.85, -0.1) }); }
  const pre = h.over; h.over = () => { pre?.(); if (on && !closed && h.settled('l') && h.settled('r')) { closed = true; const s = shapeOf(wood).shape; h.close('l', s); h.close('r', s); } };
  return { end: () => { if (!on) return; on = false; h.over = pre; for (const s of ['l', 'r'] as const) { h.kept.delete(s); h.send(s, null); h.open(s); } } };
}
