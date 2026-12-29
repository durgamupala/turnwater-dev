import * as THREE from 'three';
/* A HAND THAT CHANGES ITS HOLD slides along the wood: it neither lifts off nor goes in. Asked of the skin of the hand itself, about 160 corners of it. */
const V = () => new THREE.Vector3(), HAND = /^(hand|thumb|index|middle|ring|pinky)(_|$)/;
/** m from the skin to the wood that are left alone */ const NEAR = 0.009, DEEP = 0.002, AIM = 0.0055;
export class Hug {
  private pts: [THREE.SkinnedMesh, number][] = []; private p = V(); private at = V(); private g = V();
  constructor(skins: THREE.SkinnedMesh[], side: 'l' | 'r', /** how many corners */ many = 160) {
    for (const m of skins) { const I = m.geometry.getAttribute('skinIndex'), W = m.geometry.getAttribute('skinWeight'), X = m.geometry.index; if (!I || !X || m.name === 'hair') continue; const n = Math.min(X.count, m.geometry.drawRange.count), seen = new Set<number>(); for (let k = 0; k < n; k++) seen.add(X.getX(k)); for (const i of seen) { let w = 0, b = 0; for (let c = 0; c < 4; c++) if (W.getComponent(i, c) > w) { w = W.getComponent(i, c); b = I.getComponent(i, c); } const N = m.skeleton.bones[b].name; if (HAND.test(N) && N.endsWith('_' + side)) this.pts.push([m, i]); } }
    const every = Math.max(1, Math.floor(this.pts.length / many)); this.pts = this.pts.filter((_, i) => i % every === 0);
  }
  /** how the hand has to move to lie on it, m; nothing when it does already, or when it is far away */
  push(shape: (p: THREE.Vector3) => number, out: THREE.Vector3, near = NEAR, aim = AIM): THREE.Vector3 | null {
    let d = 1; for (const [m, i] of this.pts) { m.getVertexPosition(i, this.p).applyMatrix4(m.matrixWorld); const x = shape(this.p); if (x < d) { d = x; this.at.copy(this.p); } } if (d > 0.09 || (d < near && d > DEEP)) return null;
    const e = 0.003, f = (x: number, y: number, z: number) => shape(this.p.set(this.at.x + x, this.at.y + y, this.at.z + z)); this.g.set(f(e, 0, 0) - f(-e, 0, 0), f(0, e, 0) - f(0, -e, 0), f(0, 0, e) - f(0, 0, -e)); if (this.g.lengthSq() < 1e-12) return null; return out.copy(this.g).normalize().multiplyScalar(aim - d);
  }
}
