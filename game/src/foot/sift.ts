import * as THREE from 'three';
import { NOISE } from '../next/cine';
/* Old plaster dust that a shock shakes out of the joints of a ceiling: many hair-thin streams that start together, fall at the pace of
   dust, spread as they come down and are gone before the floor. One upright sheet for each joint, turned to the eye; one drawing. */
const N = 24, TALL = 2.6, WIDE = 1.1;
export class Sift {
  readonly mesh: THREE.InstancedMesh; private how: THREE.InstancedBufferAttribute; private u = { uT: { value: 0 } }; private n = 0; private until = 0;
  constructor() {
    const g = new THREE.PlaneGeometry(WIDE, TALL).translate(0, -TALL / 2, 0); this.how = new THREE.InstancedBufferAttribute(new Float32Array(N * 4).fill(-99), 4); g.setAttribute('aHow', this.how);
    this.mesh = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: `attribute vec4 aHow; varying vec2 vP; varying vec4 vHow; void main(){ vP = vec2(position.x, -position.y); vHow = aHow; vec3 o = instanceMatrix[3].xyz, e = cameraPosition - o; vec2 f = e.xz / max(length(e.xz), 1e-3); gl_Position = projectionMatrix * viewMatrix * vec4(o + vec3(f.y, 0.0, -f.x) * position.x + vec3(0.0, position.y, 0.0), 1.0); }`,
      fragmentShader: `varying vec2 vP; varying vec4 vHow; uniform float uT; ${NOISE}
        void main(){ float age = uT - vHow.x, sd = vHow.y * 50.0, y = vP.y, x = vP.x + 0.05 * y * (n3(vec3(y * 1.3 - age * 0.5, sd, age * 0.3)) - 0.5) * 2.0, open = 1.0 + 0.55 * y; float q = x / open; /* the stream it belongs to keeps its place in the joint */
          float each = n3(vec3(q * 34.0, sd, 0.0)), pace = 0.75 + 0.75 * each, s = age - y / pace - 0.5 * n3(vec3(q * 9.0, sd + 9.0, 0.0)); if (age < 0.0 || s < 0.0) discard;
          float thin = smoothstep(0.42, 0.85, n3(vec3(q * 62.0, sd + 3.0, y * 0.25)) * 0.6 + each * 0.5), veil = n3(vec3(q * 7.0, y * 2.2 - age * 1.3, sd)) , a = mix(thin, veil * 0.55, smoothstep(0.1, 1.9, y));
          a *= smoothstep(0.0, 0.16 + 0.2 * y, s) * exp(-s * 1.5) * smoothstep(vHow.w, vHow.w * 0.35, abs(q)) * (0.6 + 0.4 * n3(vec3(q * 40.0, y * 9.0 - age * 9.0, sd))) * smoothstep(${TALL.toFixed(1)}, 1.0, y); a = clamp(a * vHow.z, 0.0, 1.0); if (a < 0.003) discard; gl_FragColor = vec4(vec3(0.43, 0.375, 0.285) * (0.8 + 0.3 * veil), a); }` }), N);
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 10; this.mesh.visible = false;
  }
  /** a joint lets go at p (on the ceiling), `run` metres to either side, k = how much */
  add(p: THREE.Vector3, run: number, k: number, wait = 0) { const i = this.n++ % N; this.mesh.setMatrixAt(i, new THREE.Matrix4().makeTranslation(p)); this.how.setXYZW(i, this.u.uT.value + wait, Math.random(), k, Math.min(run, WIDE * 0.3)); this.how.needsUpdate = this.mesh.instanceMatrix.needsUpdate = true; this.mesh.visible = true; this.until = this.u.uT.value + 8; }
  update(dt: number) { this.u.uT.value += dt; if (this.u.uT.value > this.until) this.mesh.visible = false; }
}
