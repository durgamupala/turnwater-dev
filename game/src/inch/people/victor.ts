import * as THREE from 'three';
import type { Kit } from '../contract';
import type { Spot, Who } from '../map';
import { human, type Human } from '../moves/human';
/* VICTOR, 52: his own figure (tools/people/victor), moved like everybody else (moves/human.ts) with the movements fitted to a body of the same bones and size (Adam's). */
export const VICTOR = { file: 'foot/victor.glb', fits: 'inch/adam_fits.bin', walks: 'man.bin' };
export const victor = (kit: Kit, at: Spot, who = 'x_victor' as Who, file = VICTOR.file): Promise<Human> => human(kit, who, at, file, VICTOR.fits, VICTOR.walks);
/** his umbrella, rolled up, 0.9 m: the crook at y = 0.08, the tip at y = -0.82. h.holds(umbrella(), 'left') carries it by the middle, level with the ground; cane() stands him with it */
export function umbrella(): THREE.Group {
  const g = new THREE.Group(), black = new THREE.MeshStandardMaterial({ color: 0x16171a, roughness: 0.8 }), wood = new THREE.MeshStandardMaterial({ color: 0x4a2c17, roughness: 0.42 }), steel = new THREE.MeshStandardMaterial({ color: 0x9a9994, roughness: 0.35, metalness: 0.8 });
  /* the cloth, wound round the stick in eight folds */ const R = [[-0.13, 0.0085], [-0.15, 0.017], [-0.2, 0.021], [-0.24, 0.0165], [-0.26, 0.0165], [-0.34, 0.023], [-0.5, 0.0205], [-0.66, 0.0135], [-0.74, 0.0075]], n = 40, P: number[] = [], I: number[] = [];
  R.forEach(([y, r], i) => { for (let k = 0; k <= n; k++) { const a = k / n * Math.PI * 2, t = a * 8 + y * 26, q = r * (1 + 0.13 * Math.sin(t) + 0.05 * Math.sin(2 * t + 1)); P.push(Math.cos(a) * q, y, Math.sin(a) * q); if (i && k < n) { const b = i * (n + 1) + k, c = b - n - 1; I.push(c, c + 1, b, c + 1, b + 1, b); } } });
  const cloth = new THREE.BufferGeometry(); cloth.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); cloth.setIndex(I); cloth.computeVertexNormals(); g.add(new THREE.Mesh(cloth, black));
  const stick = (y0: number, y1: number, r0: number, r1: number, m: THREE.Material) => { const o = new THREE.Mesh(new THREE.CylinderGeometry(r1, r0, y1 - y0, 12), m); o.position.y = (y0 + y1) / 2; g.add(o); }; stick(-0.15, 0.03, 0.0062, 0.0072, wood); stick(-0.82, -0.735, 0.0032, 0.0058, steel); stick(-0.255, -0.245, 0.0175, 0.0175, black);
  /* the crook */ const c: THREE.Vector3[] = [new THREE.Vector3(0, 0.02, 0)]; for (let k = 0; k <= 14; k++) { const a = Math.PI * (1 - k / 14 * 1.08); c.push(new THREE.Vector3(0, 0.045 + Math.sin(a) * 0.034, 0.034 + Math.cos(a) * 0.034)); } g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(c), 40, 0.0072, 10), wood)); const end = new THREE.Mesh(new THREE.SphereGeometry(0.0074, 10, 8), wood); end.position.copy(c[c.length - 1]); g.add(end);
  g.traverse((o) => { o.castShadow = true; }); g.name = 'umbrella'; return g;
}
/** He stands with his hand on the crook, the tip on the ground beside his shoe. Call it once while he stands; the answer lets go again (before he walks: then h.holds(u, side)) */
export function cane(h: Human, u: THREE.Object3D, side: 'left' | 'right' = 'right'): () => void {
  const s = side === 'left' ? 'l' : 'r', out = side === 'left' ? 1 : -1, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), foot = V(h.pos.x, h.floor, h.pos.z).addScaledVector(h.dir(out, 0, 0), 0.3).addScaledVector(h.dir(0, 0, 1), 0.2);
  /* upright, the crook to the outside and forward, across the palm */ const turn = Math.atan2(h.dir(out * 0.75, 0, 0.66).x, h.dir(out * 0.75, 0, 0.66).z), top = foot.clone().add(V(0, 0.904, 0)).add(V(0, 0, 0.034).applyAxisAngle(V(0, 1, 0), turn));
  h.holds(null, side); u.position.copy(foot).y += 0.82; u.quaternion.setFromAxisAngle(V(0, 1, 0), turn); u.updateMatrixWorld(true);
  h.send(s, { time: 0.6, at: () => top.clone().add(V(0, 0.007, 0)), palm: () => V(0, -1, 0), fingers: () => h.dir(-out * 0.62, -0.18, 0.76).normalize() }); h.fistTo(s, 0.62); return () => { h.send(s, null); h.open(s); };
}
