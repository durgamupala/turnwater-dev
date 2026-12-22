// Planted torches: a rough stake, a bound head, and a flame. One draw for the wood, one for the fire, three lights that
// stay with the torches nearest the camera. How many burn is up to the battle.
import * as THREE from 'three';
import { url } from '../assets';

export class Torches {
  group = new THREE.Group(); private wood: THREE.InstancedMesh; private head: THREE.InstancedMesh; private fire: THREE.InstancedMesh; private mat: THREE.ShaderMaterial; private lights: THREE.PointLight[] = [];
  private P: THREE.Vector3[] = []; private lit: Float32Array; private t = 0; static H = 1.95;
  constructor(max: number) {
    const stick = new THREE.CylinderGeometry(0.022, 0.034, Torches.H, 7, 4); { const p = stick.attributes.position as THREE.BufferAttribute; for (let i = 0; i < p.count; i++) { const y = p.getY(i); p.setX(i, p.getX(i) + Math.sin(y * 3.1) * 0.02); p.setZ(i, p.getZ(i) + Math.sin(y * 2.3 + 1) * 0.015); } stick.translate(0, Torches.H / 2, 0); stick.computeVertexNormals(); }
    this.wood = new THREE.InstancedMesh(stick, new THREE.MeshStandardMaterial({ color: 0x4a3826, roughness: 0.95 }), max); this.wood.castShadow = true;
    const knob = new THREE.CapsuleGeometry(0.055, 0.12, 4, 9).translate(0, Torches.H, 0); this.head = new THREE.InstancedMesh(knob, new THREE.MeshStandardMaterial({ color: 0x17110c, roughness: 1 }), max);
    // the flame is the campfire's own film (public/fx/campfire_atlas: 48 frames of a real night fire), each torch at its own moment
    const quad = new THREE.PlaneGeometry(0.6, 0.72).translate(0, 0.33, 0); this.lit = new Float32Array(max); quad.setAttribute('lit', new THREE.InstancedBufferAttribute(this.lit, 1)); quad.setAttribute('seed', new THREE.InstancedBufferAttribute(Float32Array.from({ length: max }, () => Math.random() * 48), 1));
    const film = new THREE.TextureLoader().load(url('fx/campfire_atlas.webp')); film.colorSpace = THREE.SRGBColorSpace; film.generateMipmaps = false; film.minFilter = THREE.LinearFilter;
    this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { t: { value: 0 }, e: { value: 1 }, film: { value: film } },
      vertexShader: `attribute float lit, seed; varying vec2 vU; varying float vL, vF; uniform float t; void main(){ vU = uv; vL = lit; vF = mod(t * 24.0 + seed, 48.0); vec4 o = modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0);
        vec3 f = normalize(vec3(cameraPosition.x - o.x, 0.0, cameraPosition.z - o.z)), r = vec3(f.z, 0.0, -f.x); gl_Position = projectionMatrix * viewMatrix * vec4(o.xyz + r * position.x + vec3(0.0, position.y * (0.35 + 0.65 * lit), 0.0), 1.0); }`,
      fragmentShader: `varying vec2 vU; varying float vL, vF; uniform float e; uniform sampler2D film;
        vec3 at(float f){ f = mod(f, 48.0); vec2 c = vec2(mod(f, 8.0), 5.0 - floor(f / 8.0)); return texture2D(film, (c + clamp(vU, 0.004, 0.996)) / vec2(8.0, 6.0)).rgb; }
        void main(){ if (vL < 0.02) discard; vec3 c = mix(at(floor(vF)), at(floor(vF) + 1.0), fract(vF)); gl_FragColor = vec4(c * 5.0 * e * vL, 1.0); }` });
    this.fire = new THREE.InstancedMesh(quad, this.mat, max); this.fire.renderOrder = 3;
    for (const m of [this.wood, this.head, this.fire]) { m.frustumCulled = false; m.count = 0; this.group.add(m); }
    for (let i = 0; i < 3; i++) { const l = new THREE.PointLight(0xff8a3a, 0, 16, 1.7); this.lights.push(l); this.group.add(l); }
  }
  place(P: THREE.Vector3[], keep = false) {
    this.P = P; const M = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1), up = new THREE.Vector3();
    P.forEach((p, i) => { q.setFromEuler(new THREE.Euler(Math.sin(i * 7.1) * 0.06, i * 2.4, Math.cos(i * 5.3) * 0.06)); M.compose(up.set(p.x, p.y - 0.05, p.z), q, s); this.wood.setMatrixAt(i, M); this.head.setMatrixAt(i, M);
      up.set(0, Torches.H + 0.02, 0).applyQuaternion(q).add(p); this.fire.setMatrixAt(i, M.makeTranslation(up.x, up.y, up.z)); if (!keep) this.lit[i] = 1; });
    for (const m of [this.wood, this.head, this.fire]) { m.count = P.length; m.instanceMatrix.needsUpdate = true; }
  }
  /** courage 0..1: that share of the torches burns, the outermost dying first */
  update(dt: number, e: number, courage: number, cam: THREE.Camera | null) {
    this.t += dt; this.mat.uniforms.t.value = this.t; this.mat.uniforms.e.value = e; const n = this.P.length, mid = (n - 1) / 2;
    for (let i = 0; i < n; i++) { const rank = Math.abs(i - mid) / Math.max(1, mid), on = rank <= courage * 1.05 ? 1 : 0; this.lit[i] += (on - this.lit[i]) * Math.min(1, dt * 2.2); } this.fire.geometry.attributes.lit.needsUpdate = true;
    if (!cam) return; const near = this.P.map((p, i) => ({ p, i, d: p.distanceToSquared(cam.position) })).filter((x) => this.lit[x.i] > 0.1).sort((a, b) => a.d - b.d);
    this.lights.forEach((l, k) => { const x = near[k * 2] ?? near[k]; if (!x) { l.intensity = 0; return; } l.position.set(x.p.x, x.p.y + Torches.H + 0.3, x.p.z); l.intensity = 16 * e * this.lit[x.i] * (0.86 + 0.14 * Math.sin(this.t * 12 + x.i * 3) * Math.sin(this.t * 7.7 + x.i)); });
  }
}
