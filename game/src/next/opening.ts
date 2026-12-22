import * as THREE from 'three';
import { hookAir } from './cine';
import type { Body, Sim } from './sim';

// The first ten seconds, told without a word: families run for their lives over the glass, one figure steps to the edge,
// a train comes for all of them, and the hand that stops it is yours.
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), ease = (k: number) => { const t = Math.min(1, Math.max(0, k)); return t * t * (3 - 2 * t); };
/** where the figure stands: over the rails, at the edge the train is coming for */
export const STAND = V(0.4, 0.03, -3.95);
const FAMILIES = 1.9, FIGURE = 2.1, RISE = 1.2, /** the train starts this far out, so it arrives as the player takes over */ FAR = -176;

/** a hooded cloak in the wind, boots, and one arm with light in the hand */
export class Figure {
  group = new THREE.Group(); private uT = { value: 0 }; private uK = { value: 0 }; private arm = new THREE.Group(); private palm = new THREE.Object3D(); private halo: THREE.Mesh; private light = new THREE.PointLight(0x9fe0ff, 0, 14, 1.8); private raise = 0;
  constructor() {
    const nu = 56, nv = 30, P: number[] = [], U: number[] = [], I: number[] = [];
    for (let j = 0; j <= nv; j++) { const v = j / nv, y = 1.52 - 1.36 * v, sh = ease(v / 0.13), fl = Math.pow(v, 1.5); for (let i = 0; i <= nu; i++) { const a = (i / nu) * Math.PI * 1.72 + Math.PI * 0.14, fold = 1 + 0.10 * fl * Math.sin(a * 11 + v * 2) + 0.05 * fl * Math.sin(a * 23), rx = (0.08 + 0.18 * sh + 0.17 * fl) * fold, rz = (0.08 + 0.08 * sh + 0.23 * fl) * fold; P.push(Math.sin(a) * rx, y - 0.05 * sh * Math.abs(Math.sin(a)), Math.cos(a) * -rz * -1); U.push(i / nu, v); } }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + 1, c = a + nu + 1, d = c + 1; I.push(a, c, b, b, c, d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals();
    const cloth = new THREE.MeshStandardMaterial({ color: 0x16324f, roughness: 0.96, side: THREE.DoubleSide, emissive: 0x061422, emissiveIntensity: 0.35, envMapIntensity: 0.45 }); cloth.userData.air = true;
    cloth.onBeforeCompile = (s) => { Object.assign(s.uniforms, { uT: this.uT, uK: this.uK }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uT; varying vec2 vC;').replace('#include <begin_vertex>', `#include <begin_vertex>
      vC = uv; { float d = uv.y * uv.y; transformed.x += d * (0.30 + 0.13 * sin(uT * 4.1 - uv.y * 5.0 + uv.x * 9.0) + 0.05 * sin(uT * 9.7 - uv.y * 9.0 + uv.x * 17.0)); transformed.z += d * (0.16 * sin(uT * 3.3 - uv.y * 4.0 + uv.x * 6.0) + 0.22); transformed.y += d * d * (0.10 + 0.07 * sin(uT * 5.0 + uv.x * 12.0)); }`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vC; uniform float uK;').replace('#include <map_fragment>', '#include <map_fragment>\n{ float hem = smoothstep(0.955, 0.965, vC.y) * (1.0 - smoothstep(0.985, 0.99, vC.y)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.75, 0.5, 0.2), hem); float f1 = sin(vC.x * 58.0 + sin(vC.y * 9.0) * 0.7), f2 = sin(vC.x * 131.0 + vC.y * 4.0); diffuseColor.rgb *= (0.78 + 0.30 * f1 * (0.3 + vC.y) + 0.12 * f2) * (0.9 + 0.14 * sin(vC.x * 900.0) * sin(vC.y * 700.0)) * mix(1.0, 0.62, smoothstep(0.75, 1.0, vC.y)); }').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n{ float hem = smoothstep(0.955, 0.965, vC.y) * (1.0 - smoothstep(0.985, 0.99, vC.y)); totalEmissiveRadiance += hem * vec3(0.5, 0.9, 1.3) * uK; }'); };
    cloth.customProgramCacheKey = () => 'cloak'; hookAir(cloth); const cloak = new THREE.Mesh(g, cloth); cloak.castShadow = true; this.group.add(cloak);
    const dark = new THREE.MeshStandardMaterial({ color: 0x14304c, roughness: 0.96, side: THREE.DoubleSide, emissive: 0x05101c, emissiveIntensity: 0.35, envMapIntensity: 0.45 }), boot = new THREE.MeshStandardMaterial({ color: 0x17120e, roughness: 0.7 }); for (const m of [dark, boot]) { m.userData.air = true; hookAir(m); }
    // the hood: one piece of cloth from the shoulders up, its long point falling down the back
    const h = new THREE.LatheGeometry([[0.27, -0.27], [0.235, -0.2], [0.175, -0.13], [0.148, -0.06], [0.15, 0.02], [0.142, 0.09], [0.112, 0.15], [0.07, 0.19], [0.03, 0.215], [0.001, 0.22]].map(([r, y]) => new THREE.Vector2(r, y)), 28), p = h.getAttribute('position');
    for (let i = 0; i < p.count; i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); const up = Math.max(0, (y - 0.02) / 0.2), a = Math.atan2(x, z), low = Math.max(0, -(y + 0.1) / 0.17); z += up * up * 0.17; y -= up * up * 0.07; const fold = Math.sin(a * 7 + y * 9) * 0.008 * (1 + low); x += Math.sin(a) * fold; z += Math.cos(a) * fold; if (low) { z *= 1 - 0.3 * low; if (Math.cos(a) > 0) y -= low * Math.pow(Math.cos(a), 6) * 0.12; } p.setXYZ(i, x, y, z); }
    h.computeVertexNormals(); dark.side = THREE.DoubleSide; const hood = new THREE.Mesh(h, dark); hood.position.set(0, 1.63, 0.01); hood.castShadow = true; this.group.add(hood);
    for (const s of [-1, 1]) { const b = new THREE.Mesh(new THREE.CapsuleGeometry(0.062, 0.34, 4, 10), boot); b.position.set(s * 0.12, 0.22, s * -0.05); b.castShadow = true; this.group.add(b); }
    const sleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.1, 0.5, 12, 1, true), dark); sleeve.position.y = 0.25; const fore = new THREE.Mesh(new THREE.CapsuleGeometry(0.036, 0.1, 4, 10), new THREE.MeshStandardMaterial({ color: 0x7a4c33, roughness: 0.7 })); fore.position.y = 0.55; this.palm.position.y = 0.66; this.arm.add(sleeve, fore, this.palm); this.arm.position.set(0.2, 1.4, 0); sleeve.castShadow = true;
    for (let i = 0; i < 4; i++) { const f = new THREE.Mesh(new THREE.CapsuleGeometry(0.011, 0.055, 3, 6), fore.material); f.position.set((i - 1.5) * 0.024, 0.665, 0); f.rotation.z = (1.5 - i) * 0.16; this.arm.add(f); }
    this.halo = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: this.uT, uK: this.uK, uS: { value: 1 } }, vertexShader: 'varying vec2 u; uniform float uS; void main(){ u = uv * 2.0 - 1.0; vec4 c = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); c.xy += position.xy * uS; c.xyz *= 1.0 - 0.3 / max(1.0, length(c.xyz)); gl_Position = projectionMatrix * c; }', fragmentShader: 'varying vec2 u; uniform float uT, uK; void main(){ float r = length(u), a = atan(u.y, u.x); float ray = 0.6 + 0.4 * sin(a * 7.0 + uT * 2.0) * sin(a * 3.0 - uT * 1.3); float g = pow(max(0.0, 1.0 - r), 4.0) * 2.2 * ray + exp(-r * r * 90.0) * 6.0; gl_FragColor = vec4(vec3(0.55, 0.9, 1.25) * g * uK, 1.0); }' })); this.halo.renderOrder = 19;
    this.palm.add(this.halo, this.light); this.group.add(this.arm); this.group.position.copy(STAND); this.group.rotation.y = 0;
  }
  /** the light in the hand, in the world */
  hand(to = V()) { return this.palm.getWorldPosition(to); }
  /** up: 0 arm down, 1 held out against what is coming; at: what the hand points to */
  frame(dt: number, up: number, power: number, at: THREE.Vector3 | null, eye: THREE.Vector3) {
    this.uT.value += dt; this.raise += (up - this.raise) * (1 - Math.exp(-dt * 7)); this.uK.value += (power - this.uK.value) * (1 - Math.exp(-dt * 9));
    const s = this.arm.getWorldPosition(V()), d = at ? at.clone().sub(s).normalize() : V(0, 0.1, -1), k = this.raise; d.multiplyScalar(0.75).add(V(0.5, 0.5, 0)).normalize(); d.lerp(V(0.25, -1, 0.05).normalize(), 1 - k).normalize(); this.arm.quaternion.setFromUnitVectors(V(0, 1, 0), d);
    // seen from the far camera the light has to carry, close to it must not blind
    const far = eye.distanceTo(s); (this.halo.material as THREE.ShaderMaterial).uniforms.uS.value = 0.35 + far * 0.05; this.light.intensity = this.uK.value * 9;
  }
}

/** the camera's part of it. t runs in real seconds; done when the player has the bridge */
export class Opening {
  t = 0; on = false; private from = V(); private look = V();
  begin(sim: Sim) { this.on = true; this.t = 0; const e = sim.bodies[0]; e.p.z = FAR; sim.t = -(FAMILIES + FIGURE + RISE) + 2.2; }
  /** a tap skips to the player's turn */
  skip(sim: Sim) { if (!this.on || this.t > FAMILIES + FIGURE) return; const left = FAMILIES + FIGURE - this.t, e = sim.bodies[0]; sim.t += left; e.p.z = Math.min(-78, e.p.z + left * e.v.z); this.t = FAMILIES + FIGURE; }
  /** marks over the picture come in with the player's turn */
  get hud() { return this.on ? ease((this.t - FAMILIES - FIGURE - RISE * 0.5) / (RISE * 0.5)) : 1; }
  get raise() { return !this.on || this.t > FAMILIES + 0.7 ? 1 : 0; }
  camera(cam: THREE.PerspectiveCamera, dt: number, train: Body | undefined) {
    if (!this.on) return; this.t += dt; const t = this.t, home = cam.position.clone(), hq = cam.quaternion.clone(), hf = cam.fov, T = train ? train.p.clone().add(V(0, 3, 6)) : V(0, 3, -60);
    if (t < FAMILIES) { const k = t / FAMILIES; this.from.set(-7.5 + k * 3.4, 1.95 + k * 0.1, 6.6 - k * 0.7); this.look.set(-2.2 + k * 2, 2.2, -30); this.put(cam, this.from, this.look, 50); }
    else if (t < FAMILIES + FIGURE) { const k = (t - FAMILIES) / FIGURE; this.from.set(STAND.x - 0.62 + k * 0.12, 1.5 - k * 0.2, STAND.z + 3.7 - k * 0.7); this.look.set(STAND.x - 0.18, 1.32 + k * 0.1, STAND.z); this.look.sub(this.from).normalize().multiplyScalar(10).add(this.from); this.put(cam, this.from, this.look, 46); }
    else { const k = ease((t - FAMILIES - FIGURE) / RISE); if (k >= 1) { this.on = false; return; } const q0 = cam.quaternion.clone(), a = V(STAND.x - 0.5, 1.3, STAND.z + 3); this.put(cam, a, this.look, 46); const qa = cam.quaternion.clone(); cam.position.copy(a).lerp(home, k); cam.position.y += Math.sin(k * Math.PI) * 3; cam.quaternion.copy(qa).slerp(q0, k); cam.fov = 46 + (hf - 46) * k; cam.updateProjectionMatrix(); void hq; }
    cam.updateMatrixWorld();
  }
  private put(cam: THREE.PerspectiveCamera, p: THREE.Vector3, at: THREE.Vector3, fov: number) { cam.position.copy(p); cam.lookAt(at); cam.fov = fov; cam.updateProjectionMatrix(); }
}
