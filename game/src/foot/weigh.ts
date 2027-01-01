import * as THREE from 'three';
/* What is too far away to be told apart is drawn with less, or not at all. Everything here stands still, so its place is measured once
   (unless it `moves`).
   Seen or not goes by layers, so that `visible` stays free for the story. */
interface Thing { o: THREE.Mesh; /** drawn from so many metres away */ from: number; /** up to so many */ to: number; /** throws a shadow up to so many; not touched when left out */ cast?: number; /** it can be carried about */ moves?: boolean; c?: THREE.Vector3; r: number }
const things: Thing[] = [];
export function far(o: THREE.Mesh, by: { from?: number; to?: number; cast?: number; moves?: boolean }) { if (o.layers.mask === 0) return; /* the whole of something cut in slices draws nothing */ things.push({ o, from: by.from ?? -1, to: by.to ?? 1e9, cast: by.cast, moves: by.moves, r: 0 }); }
/** its shadow is chosen here */ export const weighed = (o: THREE.Object3D) => things.some((t) => t.o === o && t.cast !== undefined);
/** whether it is drawn is chosen here */ export const chosen = (o: THREE.Object3D) => things.some((t) => t.o === o);
/** others that choose by distance themselves */ export const also: ((eye: THREE.Vector3) => void)[] = [];
/** a scene is put away: nobody asks for its loaves any more (else the whole old street stays in memory, 150 MB each time) */ export const forget = () => { also.length = 0; };
export function weigh(eye: THREE.Vector3) {
  for (const f of also) f(eye);
  for (const t of things) {
    if (!t.c) { const g = t.o.geometry; if (!g.boundingSphere) g.computeBoundingSphere(); t.o.updateWorldMatrix(true, false); const s = g.boundingSphere!.clone().applyMatrix4(t.o.matrixWorld); t.c = s.center; t.r = s.radius; } else if (t.moves) t.c.setFromMatrixPosition(t.o.matrixWorld);
    const d = Math.max(0, t.c.distanceTo(eye) - t.r); if (d > t.from && d <= t.to) t.o.layers.enable(0); else t.o.layers.disable(0); if (t.cast !== undefined) t.o.castShadow = d <= t.cast;
  }
}
/** versions of one piece, the finest first, all cut alike (slices.ts); each gives way to the next at so many metres */
export function pair(kinds: Map<number, THREE.Mesh>[], at: number[]) {
  for (const k of new Set(kinds.flatMap((m) => [...m.keys()]))) {
    const here = kinds.map((m) => m.get(k)), all = here.filter((o) => o) as THREE.Mesh[], ball = all[0].geometry.boundingSphere!.clone(); for (const o of all) ball.union(o.geometry.boundingSphere!); /* one ball for all: they change at the same step */
    here.forEach((o, i) => { if (!o) return; o.geometry.boundingSphere = ball.clone(); far(o, { from: i ? at[i - 1] : -1, to: at[i] ?? 1e9 }); });
  }
}
/** leaves (yard.ts Leaves, six points each) for further off: one in `every`, larger, so that the bush stays as thick */
export function fewer(m: THREE.Mesh, every: number): THREE.Mesh {
  const g = m.geometry, q = new THREE.BufferGeometry(), n = Math.floor(g.getAttribute('position').count / 6), take = Math.floor(n / every), grow = Math.sqrt(every), /* not every second one in a row: they were made bunch by bunch */ pick = (i: number) => i * every + Math.floor(Math.abs(Math.sin(i * 12.9898) * 43758.5453) % every);
  for (const [k, a] of Object.entries(g.attributes)) { const w = a.itemSize, S = a.array as Float32Array, A = new (S.constructor as Float32ArrayConstructor)(take * 6 * w); for (let i = 0; i < take; i++) A.set(S.subarray(pick(i) * 6 * w, (pick(i) + 1) * 6 * w), i * 6 * w);
    if (k === 'position') for (let i = 0; i < take; i++) for (let x = 0; x < 3; x++) { /* its two tips */ const c = (A[i * 18 + x] + A[i * 18 + 6 + x]) / 2; for (let j = 0; j < 6; j++) A[i * 18 + j * 3 + x] = c + (A[i * 18 + j * 3 + x] - c) * grow; }
    q.setAttribute(k, new THREE.BufferAttribute(A, w, a.normalized)); }
  const o = new THREE.Mesh(q, m.material); o.name = m.name; o.castShadow = m.castShadow; o.receiveShadow = m.receiveShadow; o.renderOrder = m.renderOrder; return o;
}
