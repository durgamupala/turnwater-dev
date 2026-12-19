import * as THREE from 'three';
import { CSM } from 'three/examples/jsm/csm/CSM.js';
import type { Sky } from '../look';

// Cascaded sun shadows for the open world: one sun (the pipeline's measured lamp) split over 4 cascades, so a tent
// at your feet and a wood 300 m off both cast shadows with no hard edge where one shadow map ends. Cascade fade hides
// the seams. Every material in the world is registered (chaining any onBeforeCompile it already has).
export class SunShadows {
  csm: CSM; private seen = new WeakSet<THREE.Material>();
  constructor(scene: THREE.Scene, camera: THREE.PerspectiveCamera, private sky: Sky, opts: { far?: number; cascades?: number; size?: number } = {}) {
    const sun = sky.sun; scene.remove(sun, sun.target);
    this.csm = new CSM({
      camera, parent: scene, cascades: opts.cascades ?? 4, maxFar: opts.far ?? 420, mode: 'practical',
      shadowMapSize: opts.size ?? 2048, lightDirection: sky.sunDir.clone().negate(), lightIntensity: sun.intensity,
      lightNear: 1, lightFar: 3000, lightMargin: 260, shadowBias: -0.00015,
    });
    this.csm.fade = true;
    for (const l of this.csm.lights) { l.color.copy(sun.color); l.castShadow = sun.castShadow; l.shadow.normalBias = 0.03; }
  }
  // register materials under root that are not yet CSM-aware
  register(root: THREE.Object3D) {
    root.traverse((o) => {
      const m = (o as THREE.Mesh).material; if (!m) return;
      for (const mat of Array.isArray(m) ? m : [m]) {
        if (this.seen.has(mat)) continue; this.seen.add(mat);
        if (!(mat as any).isMeshStandardMaterial && !(mat as any).isMeshLambertMaterial && !(mat as any).isMeshPhongMaterial) continue;
        const prev = mat.onBeforeCompile; this.csm.setupMaterial(mat); const csmHook = mat.onBeforeCompile;
        if (prev && prev !== THREE.Material.prototype.onBeforeCompile) {
          mat.onBeforeCompile = (sh, r) => { prev.call(mat, sh, r); csmHook.call(mat, sh, r); };
          const key = mat.customProgramCacheKey.bind(mat); mat.customProgramCacheKey = () => key() + '|csm';
        }
        mat.needsUpdate = true;
      }
    });
  }
  // follows the sky's sun (day cycle): direction, colour, irradiance
  update() {
    const s = this.sky.sun; this.csm.lightDirection.copy(this.sky.sunDir).negate();
    for (const l of this.csm.lights) { l.intensity = s.intensity; l.color.copy(s.color); l.castShadow = s.castShadow; }
    this.csm.update();
  }
}
