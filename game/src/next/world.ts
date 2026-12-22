import * as THREE from 'three';
import type { World } from './sim';
import { groundY, railX } from './stage';

/** what the rules need to know about the place and the screen */
export function world(cam: THREE.PerspectiveCamera, size = () => ({ w: innerWidth, h: innerHeight }), random?: () => number): World {
  const v = new THREE.Vector3(), o = new THREE.Vector3();
  return {
    ground: groundY, rail: railX, random,
    project: (p) => { const { w, h } = size(); v.copy(p).project(cam); return { x: (v.x * 0.5 + 0.5) * w, y: (0.5 - v.y * 0.5) * h, back: v.z > 1 }; },
    ray: (x, y) => {
      const { w, h } = size(); o.setFromMatrixPosition(cam.matrixWorld); v.set((x / w) * 2 - 1, 1 - (y / h) * 2, 0.5).unproject(cam).sub(o).normalize();
      const t = v.y < -0.02 ? -o.y / v.y : 1e9; return t < 460 ? o.clone().addScaledVector(v, t).setY(0.5) : o.clone().addScaledVector(v, 330);
    },
  };
}
