import * as THREE from 'three';
import { glow } from './remake';
import { CAMP } from '../world/camp';
import type { Terrain } from '../world/terrain';

// LAST LIGHT. Era VIII is the prologue's city at the end of its last day: the towers' windows coming on one by one, lamps
// on the deck, and down in the valley the first fires of the camps the player's people started from. Everything here is
// emissive (no extra lights): display-relative like every glow in the game (x 2^-exposureEv via remake.ts `glow`).

/** the hour's own light level: 0 = full day, 1 = lamps fully on. Views ease it (the intro brings the lights up). */
export const dusk = { value: 1 };
const WARM = new THREE.Color(1.0, 0.58, 0.26);

/** lit windows: a share of every glazed cell (about 1.6 x 3.3 m, one room) glows warm, the rest stay dark glass */
export function litWindows(root: THREE.Object3D) {
  root.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return;
    for (const mt of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) {
      if (!/^(window_glass|hw_glass)/.test(mt.name) || mt.userData.e8lit) continue; mt.userData.e8lit = true;
      mt.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, { uGlowW: glow, uDuskW: dusk });
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWin;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWin = (modelMatrix * vec4(transformed, 1.0)).xyz;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWin; uniform float uGlowW, uDuskW;\nfloat e8h(vec3 p){ return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }')
          .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          { vec3 cell = floor(vec3(vWin.x / 1.6, vWin.y / 3.3, vWin.z / 1.6)); float r = e8h(cell);
            float lit = step(r, 0.52) * uDuskW; float tone = e8h(cell + 7.1);
            vec3 c = mix(vec3(1.0, 0.56, 0.24), vec3(1.0, 0.82, 0.55), tone) * (0.35 + 0.65 * e8h(cell + 3.3));
            totalEmissiveRadiance += c * lit * 0.55 * uGlowW; }`);
      };
      mt.customProgramCacheKey = () => 'e8win' + mt.type; mt.needsUpdate = true;
    }
  });
}

/** first lights in the valley: camp fires and early lamps in clusters around the era I camp, 2 km below the deck */
export function valleyLights(terrain: Terrain) {
  const pos: number[] = [], col: number[] = [], sz: number[] = [];
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let c = 0; c < 46; c++) {
    const a = rnd() * Math.PI * 2, d = 250 + Math.pow(rnd(), 0.8) * 5200; const cx = CAMP.x + Math.cos(a) * d, cz = CAMP.z + Math.sin(a) * d;
    const n = 3 + Math.floor(rnd() * (d < 1500 ? 16 : 9)), spread = 18 + rnd() * 60;
    for (let i = 0; i < n; i++) { const x = cx + (rnd() - 0.5) * spread * 2, z = cz + (rnd() - 0.5) * spread * 2; const y = terrain.heightAt(x, z);
      if (!Number.isFinite(y)) continue; pos.push(x, y + 3, z); const w = rnd(); col.push(1, 0.48 + w * 0.3, 0.16 + w * 0.2); sz.push(1.6 + rnd() * 2.2); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setAttribute('aSize', new THREE.Float32BufferAttribute(sz, 1));
  const m = new THREE.ShaderMaterial({ uniforms: { uG: glow, uD: dusk, uPx: { value: Math.min(devicePixelRatio, 2) } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float aSize; varying vec3 vC; uniform float uPx; void main(){ vC = color; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = aSize * uPx; }`,
    fragmentShader: `varying vec3 vC; uniform float uG, uD; void main(){ vec2 d = gl_PointCoord - 0.5; float a = exp(-dot(d, d) * 14.0); gl_FragColor = vec4(vC * a * 1.6 * uG * uD, 1.0); }`, vertexColors: true });
  const p = new THREE.Points(g, m); p.frustumCulled = false; p.renderOrder = 1; p.name = 'e8_valley_lights'; return p;
}

let halo: THREE.Texture | null = null;
function haloTex() {
  if (halo) return halo;
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d')!; const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.18, 'rgba(255,255,255,0.55)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.12)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64); halo = new THREE.CanvasTexture(c); return halo;
}

/** deck lamps: a slim post, a warm globe, its halo and a pool of light on the paving. One shared material set. */
export class Lamps {
  group = new THREE.Group();
  private post = new THREE.MeshStandardMaterial({ color: 0x1c1d20, metalness: 0.7, roughness: 0.45 });
  private bulb = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false });
  private hal = new THREE.SpriteMaterial({ map: haloTex(), color: 0xffffff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false });
  private pool = new THREE.MeshBasicMaterial({ map: haloTex(), color: 0xffffff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -3 });
  private gPost = new THREE.CylinderGeometry(0.045, 0.07, 4.2, 10).translate(0, 2.1, 0);
  private gArm = new THREE.CylinderGeometry(0.11, 0.16, 0.22, 12).translate(0, 4.31, 0);
  private gBulb = new THREE.SphereGeometry(0.17, 16, 10).translate(0, 4.08, 0);
  private gPool = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
  add(x: number, y: number, z: number) {
    const g = new THREE.Group(); g.position.set(x, y, z);
    const p = new THREE.Mesh(this.gPost, this.post); p.castShadow = true; const a = new THREE.Mesh(this.gArm, this.post);
    const b = new THREE.Mesh(this.gBulb, this.bulb); const h = new THREE.Sprite(this.hal); h.position.y = 4.08; h.scale.setScalar(1.7); h.renderOrder = 3;
    const o = new THREE.Mesh(this.gPool, this.pool); o.position.y = 0.03; o.scale.setScalar(7.5); o.renderOrder = 1;
    g.add(p, a, b, h, o); this.group.add(g); return g;
  }
  /** per frame: lamp brightness follows the display (glow) and the hour (dusk) */
  update() { const k = glow.value * dusk.value; this.bulb.color.copy(WARM).multiplyScalar(5 * k).lerp(new THREE.Color(0.25, 0.22, 0.2), 1 - dusk.value);
    this.hal.color.copy(WARM).multiplyScalar(1.1 * k); this.pool.color.copy(WARM).multiplyScalar(0.16 * k); }
}

/** the sunset grade: a dome round the camera that multiplies whatever lies far behind it (the sky HDR, the far land): a
 *  warm band at the horizon that burns hottest under the sun, the zenith deepened toward evening blue. The HDR's own
 *  sunset is a narrow glow in a pale sky; this is the last light the chapter is about. */
export function skyGrade(sunDir: THREE.Vector3) {
  const m = new THREE.ShaderMaterial({
    uniforms: { uSun: { value: new THREE.Vector3(sunDir.x, 0, sunDir.z).normalize() }, uD: dusk },
    vertexShader: `varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform vec3 uSun; uniform float uD; varying vec3 vW;
      void main(){ vec3 d = normalize(vW); float e = d.y; vec2 hz = normalize(d.xz + 1e-5); float s = max(dot(hz, uSun.xz), 0.0);
        float band = exp(-max(e, -0.02) * 7.0);
        vec3 zen = vec3(0.52, 0.58, 0.9), warm = mix(vec3(1.3, 0.78, 0.68), vec3(1.55, 0.8, 0.36), s * s), g = mix(zen, warm, clamp(band, 0.0, 1.0));
        g *= mix(vec3(1.0), vec3(0.95, 0.72, 0.42), pow(s, 6.0) * exp(-max(e, 0.0) * 3.0));
        gl_FragColor = vec4(mix(vec3(1.0), g, uD), 1.0); }`,
    side: THREE.BackSide, depthWrite: false, fog: false, transparent: true,
    blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(30000, 48, 24), m); dome.frustumCulled = false; dome.renderOrder = -5; dome.name = 'e8_sky_grade';
  dome.onBeforeRender = (_r, _s, cam) => { dome.position.copy(cam.position); dome.updateMatrixWorld(); };
  return dome;
}
