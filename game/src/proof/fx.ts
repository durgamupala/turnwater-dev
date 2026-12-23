import * as THREE from 'three';
import { HAZE, V, rng } from './common';
// Everything here is a pure function of the shot's time, so any instant can be drawn on its own.
export interface Card { p: THREE.Vector3; s: number; f: number; a: number; fire?: boolean; tint: readonly [number, number, number]; under?: number; flip?: number; rot?: number; rim?: number; amb?: number; glow?: number }
/** smoke and fire: flipbooks rendered from Blender volumes, each card lit again here from its left / right / top / behind channels */
export class Cards {
  mesh: THREE.Mesh; private g = new THREE.InstancedBufferGeometry(); private A: THREE.InstancedBufferAttribute[]; list: Card[] = []; u: Record<string, THREE.IUniform>;
  constructor(private max: number, tx: Record<'sa' | 'sb' | 'fa' | 'fb', THREE.Texture>) {
    const q = new THREE.PlaneGeometry(2, 2); this.g.index = q.index; this.g.setAttribute('position', q.getAttribute('position')); this.A = ['aP', 'aF', 'aC', 'aL'].map((n) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4).setUsage(THREE.DynamicDrawUsage); this.g.setAttribute(n, a); return a; });
    this.u = { sa: { value: tx.sa }, sb: { value: tx.sb }, fa: { value: tx.fa }, fb: { value: tx.fb } };
    this.mesh = new THREE.Mesh(this.g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: this.u,
      vertexShader: `attribute vec4 aP, aF, aC, aL; varying vec2 vU; varying vec4 vC; varying vec4 vL; varying vec3 vW, vF; varying vec2 vR;
        void main(){ vec4 mv = viewMatrix * vec4(aP.xyz, 1.0); float c = cos(aF.w), s = sin(aF.w); vec2 o = mat2(c, s, -s, c) * position.xy * aP.w; vR = vec2(c, s); mv.xy += o; vU = vec2(position.x * (aF.z < 0.0 ? -1.0 : 1.0), position.y) * .5 + .5; vC = aC; vL = aL; vF = aF.xyz; vW = (vec4(mv.xyz, 1.0) * viewMatrix).xyz; vW = aP.xyz + o.x * vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]) + o.y * vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]); gl_Position = projectionMatrix * mv;
          /* a cloud has depth: test it from its near side so walls do not slice it */ vec4 nr = mv; nr.xyz *= 1.0 - min(.6, aP.w * (aF.y > .5 ? .5 : .16) / length(mv.xyz)); vec4 c2 = projectionMatrix * nr; gl_Position.z = c2.z / c2.w * gl_Position.w; }`,
      fragmentShader: `uniform sampler2D sa, sb, fa, fb; varying vec2 vU, vR; varying vec4 vC, vL; varying vec3 vW, vF; ${HAZE}
        vec2 at(float f, float n){ f = clamp(f, 0.0, n * n - 1.0); vec2 u = clamp(vU, .01, .99); return vec2(mod(f, n) + u.x, floor(f / n) + 1.0 - u.y) / n; }
        void main(){ bool F = vF.y > .5; float n = F ? 8.0 : 6.0, f0 = floor(vF.x), k = vF.x - f0; vec2 u0 = at(f0, n), u1 = at(f0 + 1.0, n); vec4 a; vec3 b;
          if (F) { a = mix(textureLod(fa, u0, 0.0), textureLod(fa, u1, 0.0), k); if (a.a < .004) discard; b = mix(textureLod(fb, u0, 0.0).rgb, textureLod(fb, u1, 0.0).rgb, k); } else { a = mix(textureLod(sa, u0, 0.0), textureLod(sa, u1, 0.0), k); if (a.a < .004) discard; b = mix(textureLod(sb, u0, 0.0).rgb, textureLod(sb, u1, 0.0).rgb, k); }
          float dv = F ? 4.0 : 1.6; vec3 L = a.rgb * a.rgb / dv; if (vF.z < 0.0) L.xy = L.yx; float bk = b.r * b.r / dv;
          vec3 V = normalize(vW - cameraPosition); float m = max(dot(V, uSun), 0.0);
          vec3 c = (L.x + L.z) * vec3(.60,.62,.72) * .6 * vL.z + L.y * vec3(.55,.60,.74) * .34 * vL.z + vec3(.13,.12,.12) * 1.1 * vL.z + min(bk, .5) * vec3(1.0,.60,.32) * 5.0 * vL.y * (.25 + .75 * smoothstep(.5, 1.0, m));
          c += vec3(1.0,.36,.09) * vL.x * (1.15 - L.z * 1.2) * (.35 + .65 * bk + .4 * (L.x + L.y)); c *= vC.rgb;
          float al = min(1.0, a.a * vC.a) * smoothstep(-1.5, 3.0, vW.y); vec3 e = F ? vec3(8.0 * b.g * b.g, 8.0 * min(b.b * b.b, .42 * b.g * b.g), 1.0 * b.g * b.g) * vL.w * vC.a : vec3(0.0);
          c = haze(c, vW); gl_FragColor = vec4(c * al + e * smoothstep(-1.5, 2.0, vW.y), al); }` }));
    Object.assign(this.u, UH); this.mesh.frustumCulled = false; this.mesh.renderOrder = 10;
  }
  flush(cam: THREE.Camera) {
    const e = cam.matrixWorld.elements, d = (c: Card) => (c.p.x - e[12]) * e[8] + (c.p.y - e[13]) * e[9] + (c.p.z - e[14]) * e[10]; this.list = this.list.filter((c) => c.a > .01); this.list.sort((a, b) => d(a) - d(b)); const n = Math.min(this.max, this.list.length), [P, F, C, L] = this.A;
    for (let i = 0; i < n; i++) { const c = this.list[i]; P.setXYZW(i, c.p.x, c.p.y, c.p.z, c.s); F.setXYZW(i, c.f, c.fire ? 1 : 0, c.flip ?? 1, c.rot ?? 0); C.setXYZW(i, c.tint[0], c.tint[1], c.tint[2], c.a); L.setXYZW(i, c.under ?? 0, c.rim ?? 1, c.amb ?? 1, c.glow ?? 9); }
    this.g.instanceCount = n; for (const a of this.A) a.needsUpdate = true;
  }
}
export const UH: Record<string, THREE.IUniform> = {};

/** sparks, embers, glass, tracers: thrown at t0 from p0, falling; stretched along their own path */
export class Sparks {
  mesh: THREE.Mesh; u = { uT: { value: 0 } }; private n = 0; private A: THREE.InstancedBufferAttribute[]; private g = new THREE.InstancedBufferGeometry();
  constructor(max: number) { const q = new THREE.PlaneGeometry(1, 1); this.g.index = q.index; this.g.setAttribute('position', q.getAttribute('position')); this.A = ['aP', 'aV', 'aC', 'aG'].map((n) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); this.g.setAttribute(n, a); return a; });
    this.mesh = new THREE.Mesh(this.g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: this.u, vertexShader: `attribute vec4 aP, aV, aC, aG; uniform float uT; varying vec3 vC; varying vec2 vU;
      void main(){ float a = uT - aP.w, x = a / aV.w; if (a < 0.0 || x > 1.0) { gl_Position = vec4(2.0,2.0,2.0,1.0); return; } float k = max(aG.y, .001), e = (1.0 - exp(-k * a)) / k; vec3 p = aP.xyz + aV.xyz * e + vec3(0.0, -.5 * aG.x * a * a, 0.0), v = aV.xyz * exp(-k * a) + vec3(0.0, -aG.x * a, 0.0);
        vec4 m = viewMatrix * vec4(p, 1.0); vec2 d = (viewMatrix * vec4(v, 0.0)).xy; float L = length(d); vec2 ax = L > .01 ? d / L : vec2(1.0,0.0); float w = max(aC.w * (.5 + 1.1 * fract(aP.x * 91.7 + aV.y * 13.3)), -m.z * .0009); float ln = w * 1.6 + L * aG.z; m.xy += ax * position.x * ln + vec2(-ax.y, ax.x) * position.y * w * 2.0 * (.35 + .65 * (position.x + .5)); float fl = aG.w > .5 ? .35 + .65 * step(.55, fract(sin(floor(uT * 22.0 + aP.x * 9.0) * 12.98 + aP.y) * 437.5)) : 1.0; vC = aC.rgb * mix(vec3(1.0), vec3(.75, .32, .14), x) * (1.0 - x * x) * min(1.0, a * 40.0 + .2) * fl * sqrt(aC.w / w); vU = position.xy * 2.0; gl_Position = projectionMatrix * m; }`,
      fragmentShader: 'varying vec3 vC; varying vec2 vU; void main(){ float r = max(0.0, 1.0 - abs(vU.y)) * smoothstep(1.0, .5, abs(vU.x)); gl_FragColor = vec4(vC * r * 1.6, 1.0); }' })); this.mesh.frustumCulled = false; this.mesh.renderOrder = 12; this.g.instanceCount = 0; }
  add(p: THREE.Vector3, v: THREE.Vector3, t0: number, life: number, c: readonly [number, number, number], w: number, g = 9.8, drag = .4, st = .02, glint = 0) { const max = this.A[0].count, i = this.n++ % max; this.A[0].setXYZW(i, p.x, p.y, p.z, t0); this.A[1].setXYZW(i, v.x, v.y, v.z, life); this.A[2].setXYZW(i, c[0], c[1], c[2], w); this.A[3].setXYZW(i, g, drag, st, glint); this.g.instanceCount = Math.min(this.n, max); for (const a of this.A) a.needsUpdate = true; }
}
/** glowing points that always face the eye: lamps, eyes, the flash */
export class Glows {
  mesh: THREE.Mesh; private g = new THREE.InstancedBufferGeometry(); private P: THREE.InstancedBufferAttribute; private C: THREE.InstancedBufferAttribute;
  constructor(max: number) { const q = new THREE.PlaneGeometry(2, 2); this.g.index = q.index; this.g.setAttribute('position', q.getAttribute('position')); this.P = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); this.C = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); this.g.setAttribute('aP', this.P); this.g.setAttribute('aC', this.C);
    this.mesh = new THREE.Mesh(this.g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: 'attribute vec4 aP, aC; varying vec2 u; varying vec4 c; void main(){ u = position.xy; c = aC; vec4 m = viewMatrix * vec4(aP.xyz, 1.0); m.xyz *= 1.0 - 1.6 / length(m.xyz); m.xy += position.xy * aP.w; gl_Position = projectionMatrix * m; }', fragmentShader: 'varying vec2 u; varying vec4 c; void main(){ float r = length(u); float o = max(0.0, 1.0 - r), k = c.a < 0.0 ? o * o * o : smoothstep(c.a, c.a * .5, r) + .012 * o * o * o; gl_FragColor = vec4(c.rgb * k, 1.0); }' })); this.mesh.frustumCulled = false; this.mesh.renderOrder = 13; }
  set(l: { p: THREE.Vector3; s: number; c: readonly [number, number, number]; core: number }[]) { l.forEach((o, i) => { this.P.setXYZW(i, o.p.x, o.p.y, o.p.z, o.s); this.C.setXYZW(i, o.c[0], o.c[1], o.c[2], o.core); }); this.g.instanceCount = l.length; this.P.needsUpdate = this.C.needsUpdate = true; }
}
void V; void rng;
