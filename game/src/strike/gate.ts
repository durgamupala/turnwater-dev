import * as THREE from 'three';
import { ss, V } from '../proof/common';
import type { Card } from '../proof/fx';
import { NOISE3 } from './events';

/** the two gate towers: where each stands, how high it snaps, where its top ends, which side it slumps to, and when */
const TOWERS = [{ x: [-2.8, 20.8], h: 20, top: 84, at: V(9, 20, -228), side: 1, t0: .10 }, { x: [-36.8, -13.6], h: 34, top: 96, at: V(-25, 34, -228), side: -1, t0: .42 }] as const, Z = [-239.5, -217] as const;
/** each tower comes apart in this many courses, the lowest going first */
const COURSES = 5, PULL = 19;
/** seconds since the gate was hit, and since each tower was; below zero it stands */
export const uGate = { value: -1 }, uTow = { value: new THREE.Vector2(-1, -1) };
const R0 = (i: number) => { const x = Math.sin(i * 91.7 + 47.3) * 43758.5453; return x - Math.floor(x); };

/** what is still standing: breached in the middle, both towers broken off. Goes at the top of the city's own shader. */
export const STANDING = /* glsl */ `if (max(uGate, max(uTow.x, uTow.y)) > 0.0 && vO.z > -262.0 && vO.z < -212.0) { float n = nz(vO * .22) * .6 + nz(vO * .7) * .4, e = 99.0; if (uGate > 0.0) { vec2 q = (vO.xy - vec2(-8.0, 4.0)) / vec2(13.5, 44.0); e = (length(q) - 1.0) * 13.0 + (n - .5) * 9.0; }
  if (vO.z > ${Z[0].toFixed(1)} && vO.z < ${Z[1].toFixed(1)}) { ${TOWERS.map((t, i) => `if (uTow.${'xy'[i]} > 0.0 && vO.x > ${t.x[0].toFixed(1)} && vO.x < ${t.x[1].toFixed(1)}) e = min(e, ${t.h.toFixed(1)} + (n - .5) * 13.0 - vO.y);`).join(' ')} }
  if (e < 0.0) discard; c *= mix(.22, 1.0, smoothstep(0.0, 9.0, e)); c += vec3(3.4, .9, .14) * exp(-e * .9) * (.25 + n) * exp(-max(uGate, uTow.y) * 1.1); }`;
/** one course of a falling tower: ragged above and below, its windows gone dark */
const COURSE = (lo: number, hi: number) => /* glsl */ `{ float n = nz(vO * .22) * .6 + nz(vO * .7) * .4, w = (n - .5) * 13.0, e = min(vO.y - ${lo.toFixed(1)} - w, ${hi.toFixed(1)} + w - vO.y); if (e < 0.0) discard; float lum = max(c.r, max(c.g, c.b)); c *= min(1.0, .42 / max(lum, .001)); c *= mix(.25, .8, smoothstep(0.0, 6.0, e)) * (gl_FrontFacing ? 1.0 : .5); c += vec3(2.6, .6, .09) * exp(-e * 1.4) * n * exp(-max(uGate, uTow.y) * 1.2); }`;

/** the pieces that come down: both towers course by course, and the masonry blown out of the arch */
export class Gate {
  group = new THREE.Group(); private parts: { of: number; m: THREE.Mesh; t0: number; c: THREE.Vector3; v: THREE.Vector3; ax: THREE.Vector3; w: number }[] = []; private stones: THREE.InstancedMesh; private S: { p: THREE.Vector3; v: THREE.Vector3; w: number; s: THREE.Vector3; land: number }[] = [];
  constructor(city: THREE.BufferGeometry, mat: (cut: string) => THREE.Material, stone: THREE.Material) {
    const p = city.getAttribute('position'), I = city.index!;
    TOWERS.forEach((t, ti) => {
      const tall = (t.top - t.h) / COURSES, k: number[][] = Array.from({ length: COURSES }, () => []);
      for (let i = 0; i < I.count; i += 3) {
        const v = [I.getX(i), I.getX(i + 1), I.getX(i + 2)]; if (!v.every((j) => p.getX(j) > t.x[0] && p.getX(j) < t.x[1] && p.getZ(j) > Z[0] && p.getZ(j) < Z[1])) continue;
        const y = v.map((j) => p.getY(j)), lo = Math.min(...y), hi = Math.max(...y); for (let c = 0; c < COURSES; c++) if (hi > t.h + c * tall - 7 && lo < t.h + (c + 1) * tall + 7) k[c].push(...v);
      }
      k.forEach((ix, c) => {
        if (!ix.length) return; const g = new THREE.BufferGeometry(); for (const n of Object.keys(city.attributes)) g.setAttribute(n, city.getAttribute(n)); g.setIndex(ix);
        const lo = t.h + c * tall, m = new THREE.Mesh(g, mat(COURSE(lo, c === COURSES - 1 ? 400 : lo + tall))), r = (n: number) => R0(ti * 50 + c * 7 + n) - .5; m.matrixAutoUpdate = false; m.frustumCulled = false; this.group.add(m);
        this.parts.push({ of: ti, m, t0: t.t0 + c * .10, c: V(t.at.x, lo + tall / 2, t.at.z), v: V(t.side * (1.5 + c * 1.5) + r(1) * 3, 0, 3 + c * 1.4 + r(2) * 3), ax: V(.5 + r(3), r(4) * .5, -t.side * (.7 + r(5))).normalize(), w: .16 + .10 * c + .12 * R0(c + ti * 9) });
      });
    });
    const n = 110; this.stones = new THREE.InstancedMesh(new THREE.BoxGeometry(1.5, 1.5, 1.5), stone, n); this.stones.frustumCulled = false; this.group.add(this.stones); this.group.visible = false;
    for (let i = 0; i < n; i++) { const big = i < 26, s = big ? 1.1 + 1.5 * R0(i) : .25 + .7 * R0(i), vy = big ? 5 + 9 * R0(i + 9) : 12 + 26 * R0(i + 9), y = 4 + 26 * R0(i + 200), land = (vy + Math.sqrt(vy * vy + 2 * 14 * y)) / 14; this.S.push({ p: V(-8 + (R0(i + 300) - .5) * 24, y, -220), v: V((R0(i + 400) - .5) * (big ? 10 : 46), vy, big ? 2 + 7 * R0(i + 500) : 8 + 40 * R0(i + 500)), w: 2 + 5 * R0(i + 600), s: V(s * (.7 + 1.3 * R0(i + 700)), s * (.4 + .5 * R0(i + 800)), s), land }); }
  }
  /** g since the gate itself was struck, or, with only = the left tower's own time, since that one was */
  pose(g: number, only = -1) {
    uGate.value = g; uTow.value.set(g, Math.max(g, only)); this.group.visible = g > 0 || only > 0; if (!this.group.visible) return; this.stones.visible = g > 0;
    const M = new THREE.Matrix4(), q = new THREE.Quaternion();
    for (const a of this.parts) { const on = a.of ? uTow.value.y : uTow.value.x; if (on <= 0) { a.m.visible = false; continue; } const b = Math.max(0, on - a.t0), fall = Math.min(a.c.y + 14, .5 * PULL * b * b), u = Math.min(b, Math.sqrt(2 * (a.c.y + 14) / PULL)); a.m.visible = fall < a.c.y + 13; a.m.matrix.makeTranslation(a.c.x + a.v.x * u, a.c.y - fall, a.c.z + a.v.z * u).multiply(M.makeRotationFromQuaternion(q.setFromAxisAngle(a.ax, a.w * u * u))).multiply(M.makeTranslation(-a.c.x, -a.c.y, -a.c.z)); a.m.matrixWorldNeedsUpdate = true; }
    const ax = V(.6, .5, .62).normalize(); this.S.forEach((s, i) => { const a = Math.min(g, s.land); this.stones.setMatrixAt(i, M.compose(V(s.p.x + s.v.x * a, Math.max(-.4, s.p.y + s.v.y * a - 7 * a * a), s.p.z + s.v.z * a), q.setFromAxisAngle(ax, i + s.w * a), s.s)); }); this.stones.instanceMatrix.needsUpdate = true;
  }
  /** the skirt of dust each tower drops into, rolling out along the ground */
  clouds(L: Card[], rn: (i: number) => number) { TOWERS.forEach((t, i) => { const b = (i ? uTow.value.y : uTow.value.x) - t.t0 - 1.35; if (b <= 0) return; const e = 1 - Math.exp(-b * 1.7); for (let n = 0; n < 13; n++) { const s = (n + .5) / 13 * 2 - 1; L.push({ p: V(t.at.x + s * (10 + 26 * e), 3 + (1 - s * s) * 11 * e + rn(n + i * 30) * 3, -212 + 14 * e * (1 - s * s) + rn(n + i * 30 + 2) * 4), s: 6 + 10 * e, f: 7 + b * 5, a: .7 * ss(3.4, 1.2, b) * ss(0, .18, b), tint: [.34, .28, .23], flip: n % 2 ? 1 : -1, rot: rn(n + i * 7), under: 2 * Math.exp(-b) }); } }); }
}
