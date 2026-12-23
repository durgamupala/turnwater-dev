import * as THREE from 'three';
import { ss, V } from '../proof/common';
import type { Card } from '../proof/fx';
import { NOISE3 } from './events';

/** the two gate towers: where each stands, how high it snaps, which way it goes down, and when */
const TOWERS = [{ x: [-2.8, 20.8], h: 20, at: V(9, 20, -219), way: V(-.62, 0, .78), t0: .12, dur: 2.0, far: 1.42 }, { x: [-36.8, -13.6], h: 34, at: V(-25, 34, -219), way: V(.72, 0, .69), t0: .55, dur: 1.9, far: 1.62 }] as const, Z = [-239.5, -217] as const;
/** seconds since the gate was hit; below zero it stands */
export const uGate = { value: -1 };
const R0 = (i: number) => { const x = Math.sin(i * 91.7 + 47.3) * 43758.5453; return x - Math.floor(x); };

/** what is still standing: breached in the middle, both towers broken off. Goes at the top of the city's own shader. */
export const STANDING = /* glsl */ `if (uGate > 0.0 && vO.z > -262.0 && vO.z < -212.0) { float n = nz(vO * .22) * .6 + nz(vO * .7) * .4, e = 99.0; vec2 q = (vO.xy - vec2(-8.0, 4.0)) / vec2(13.5, 44.0); e = (length(q) - 1.0) * 13.0 + (n - .5) * 9.0;
  if (vO.z > ${Z[0].toFixed(1)} && vO.z < ${Z[1].toFixed(1)}) { ${TOWERS.map((t) => `if (vO.x > ${t.x[0].toFixed(1)} && vO.x < ${t.x[1].toFixed(1)}) e = min(e, ${t.h.toFixed(1)} + (n - .5) * 13.0 - vO.y);`).join(' ')} }
  if (e < 0.0) discard; c *= mix(.22, 1.0, smoothstep(0.0, 9.0, e)); c += vec3(3.4, .9, .14) * exp(-e * .9) * (.25 + n) * exp(-uGate * .25); }`;
const FALLEN = (h: number) => /* glsl */ `{ float n = nz(vO * .22) * .6 + nz(vO * .7) * .4, e = vO.y - ${h.toFixed(1)} - (n - .5) * 13.0; if (e < 0.0) discard; c *= mix(.3, 1.0, smoothstep(0.0, 7.0, e)); c += vec3(3.4, .9, .14) * exp(-e * .9) * (.25 + n); }`;

/** the pieces that come down: each tower rigid from its break, and the masonry blown out of the arch */
export class Gate {
  group = new THREE.Group(); private tops: THREE.Mesh[] = []; private stones: THREE.InstancedMesh; private S: { p: THREE.Vector3; v: THREE.Vector3; w: number; s: THREE.Vector3; land: number }[] = [];
  constructor(city: THREE.BufferGeometry, mat: (cut: string) => THREE.Material, stone: THREE.Material) {
    const p = city.getAttribute('position'), I = city.index!;
    for (const t of TOWERS) { const k: number[] = []; for (let i = 0; i < I.count; i += 3) { const v = [I.getX(i), I.getX(i + 1), I.getX(i + 2)]; if (v.every((j) => p.getX(j) > t.x[0] && p.getX(j) < t.x[1] && p.getZ(j) > Z[0] && p.getZ(j) < Z[1]) && v.some((j) => p.getY(j) > t.h - 8)) k.push(...v); } const g = new THREE.BufferGeometry(); for (const n of Object.keys(city.attributes)) g.setAttribute(n, city.getAttribute(n)); g.setIndex(k); const m = new THREE.Mesh(g, mat(FALLEN(t.h))); m.matrixAutoUpdate = false; m.frustumCulled = false; this.tops.push(m); this.group.add(m); }
    const n = 110; this.stones = new THREE.InstancedMesh(new THREE.BoxGeometry(1.5, 1.5, 1.5), stone, n); this.stones.frustumCulled = false; this.group.add(this.stones); this.group.visible = false;
    for (let i = 0; i < n; i++) { const big = i < 26, s = big ? 1.1 + 1.5 * R0(i) : .25 + .7 * R0(i), vy = big ? 5 + 9 * R0(i + 9) : 12 + 26 * R0(i + 9), y = 4 + 26 * R0(i + 200), land = (vy + Math.sqrt(vy * vy + 2 * 14 * y)) / 14; this.S.push({ p: V(-8 + (R0(i + 300) - .5) * 24, y, -220), v: V((R0(i + 400) - .5) * (big ? 10 : 46), vy, big ? 2 + 7 * R0(i + 500) : 8 + 40 * R0(i + 500)), w: 2 + 5 * R0(i + 600), s: V(s * (.7 + 1.3 * R0(i + 700)), s * (.4 + .5 * R0(i + 800)), s), land }); }
  }
  /** how far tower i has gone over, 0 to 1 */
  private lean(i: number, g: number) { const t = TOWERS[i], u = Math.min(1, Math.max(0, (g - t.t0) / t.dur)); return Math.pow(u, 2.3); }
  pose(g: number) {
    uGate.value = g; this.group.visible = g > 0; if (g <= 0) return;
    TOWERS.forEach((t, i) => { const k = this.lean(i, g), q = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0).cross(t.way).normalize(), t.far * k); this.tops[i].matrix.makeTranslation(t.at.x, t.at.y - 13 * k * k, t.at.z).multiply(new THREE.Matrix4().makeRotationFromQuaternion(q)).multiply(new THREE.Matrix4().makeTranslation(-t.at.x, -t.at.y, -t.at.z)); this.tops[i].matrixWorldNeedsUpdate = true; });
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), ax = V(.6, .5, .62).normalize(); this.S.forEach((s, i) => { const a = Math.min(g, s.land); this.stones.setMatrixAt(i, M.compose(V(s.p.x + s.v.x * a, Math.max(-.4, s.p.y + s.v.y * a - 7 * a * a), s.p.z + s.v.z * a), q.setFromAxisAngle(ax, i + s.w * a), s.s)); }); this.stones.instanceMatrix.needsUpdate = true;
  }
  /** dust where each tower comes to earth */
  clouds(g: number, L: Card[], rn: (i: number) => number) { TOWERS.forEach((t, i) => { const b = g - t.t0 - t.dur * .93; if (b <= 0) return; const e = 1 - Math.exp(-b * 2.2); for (let n = 0; n < 12; n++) { const s = n / 11; L.push({ p: t.at.clone().setY(3).addScaledVector(t.way, 8 + 46 * s).add(V(rn(n + i * 30) * 14 * e, 3 + 9 * e * Math.abs(rn(n + i * 30 + 1)), rn(n + i * 30 + 2) * 8)), s: 5 + 11 * e, f: 7 + b * 6, a: .8 * ss(3.2, 1.2, b) * ss(0, .1, b), tint: [.40, .31, .23], flip: n % 2 ? 1 : -1, rot: rn(n + i * 7), under: 2.4 * Math.exp(-b) }); } }); }
}
