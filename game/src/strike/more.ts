import * as THREE from 'three';
import { V } from '../proof/common';
import { HAZE } from './haze';
import { UH } from '../proof/fx';
import { NOISE3 } from './events';

/** standing flames on upright cards: tongues that climb, split and tear off. One draw for all of them. */
export class Tongues {
  mesh: THREE.Mesh; u = { uT: { value: 0 } }; private g = new THREE.InstancedBufferGeometry(); private P: THREE.InstancedBufferAttribute; private S: THREE.InstancedBufferAttribute; private n = 0;
  constructor(private max: number) {
    const q = new THREE.PlaneGeometry(2, 1).translate(0, .42, 0); this.g.index = q.index; this.g.setAttribute('position', q.getAttribute('position')); this.g.setAttribute('uv', q.getAttribute('uv')); this.P = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); this.S = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); this.g.setAttribute('aP', this.P); this.g.setAttribute('aS', this.S);
    this.mesh = new THREE.Mesh(this.g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { ...this.u, ...UH },
      vertexShader: 'attribute vec4 aP, aS; varying vec2 u; varying vec3 vW; varying vec3 vS; void main(){ u = uv; vS = vec3(aS.zw, aP.w); vW = aP.xyz; vec4 m = viewMatrix * vec4(aP.xyz, 1.0); m.xy += position.xy * vec2(aS.x, aS.y); vec4 n = m; n.xyz *= 1.0 - min(.4, aS.y * .35 / length(m.xyz)); gl_Position = projectionMatrix * m; vec4 q = projectionMatrix * n; gl_Position.z = q.z / q.w * gl_Position.w; }',
      fragmentShader: `varying vec2 u; varying vec3 vW, vS; uniform float uT; ${NOISE3} ${HAZE} void main(){ float s = vS.x, y = u.y, x = (u.x - .5) * 2.0, t = uT * 1.9; x += (nz(vec3(x * 1.3 + s, y * 2.0 - t * 1.6, s)) - .5) * 1.5 * y; float a = nz(vec3(x * 2.4 + s, y * 2.2 - t * 2.0, t * .5 + s)), b = nz(vec3(x * 5.5 - s, y * 4.6 - t * 3.4, t + s)), d = nz(vec3(x * 12.0, y * 9.0 - t * 5.0, s)); float n = a * .52 + b * .33 + d * .15, w = (1.0 - pow(y, 1.2)) * .9 * smoothstep(0.0, .18, y + .04), f = w - abs(x) * .85 + (n - .5) * (.7 + y * 1.6); float k = smoothstep(.12, .62, f) * vS.y; if (k < .01) discard;
        vec3 c = mix(vec3(1.5, .26, .03), vec3(6.5, 2.7, .5), smoothstep(.25, .75, f)); c = mix(c, vec3(11.0, 7.2, 2.6), smoothstep(.7, 1.15, f)); c *= .55 + .6 * n; gl_FragColor = vec4(haze(c, vW) * k, k * .62); }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 11;
  }
  begin() { this.n = 0; }
  add(p: THREE.Vector3, w: number, h: number, seed: number, a: number) { if (this.n >= this.max || a < .02) return; const i = this.n++; this.P.setXYZW(i, p.x, p.y, p.z, 0); this.S.setXYZW(i, w, h, seed * 13.7, a); }
  end(t: number) { this.u.uT.value = t; this.g.instanceCount = this.n; this.mesh.visible = this.n > 0; this.P.needsUpdate = this.S.needsUpdate = true; }
}

/** the hold: a line of light from the hand to what it has hold of */
export class Beam {
  mesh: THREE.Mesh; u = { uA: { value: V() }, uB: { value: V() }, uK: { value: 0 }, uT: { value: 0 } };
  constructor() { this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 2, 32, 1).translate(.5, 0, 0), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: this.u, vertexShader: 'uniform vec3 uA, uB; uniform float uT; varying vec2 u; vec3 at(float s){ vec3 p = mix(uA, uB, s), c = mix(uA, uB, .4) + vec3(0.0, -.10 * distance(uA, uB), 0.0); return mix(mix(uA, c, s), mix(c, uB, s), s); } void main(){ float s = position.x * position.x; u = vec2(position.x, position.y); vec4 a = viewMatrix * vec4(at(s), 1.0), b = viewMatrix * vec4(at(s + .01), 1.0); vec2 d = normalize(b.xy / -b.z - a.xy / -a.z + 1e-6); a.xy += vec2(-d.y, d.x) * position.y * (.05 - a.z * .012); gl_Position = projectionMatrix * a; }', fragmentShader: 'uniform float uK, uT; varying vec2 u; void main(){ float y = abs(u.y), c = pow(max(0.0, 1.0 - y), 2.0), h = pow(max(0.0, 1.0 - y * 3.2), 2.0), p = .7 + .3 * sin(u.x * 34.0 - uT * 13.0); gl_FragColor = vec4((vec3(.10, .55, 1.5) * c * p + vec3(3.0, 5.0, 6.5) * h) * uK, 1.0); }' })); this.mesh.frustumCulled = false; this.mesh.renderOrder = 12; }
  set(a: THREE.Vector3, b: THREE.Vector3, k: number, t: number) { this.u.uA.value.copy(a); this.u.uB.value.copy(b); this.u.uK.value = k; this.u.uT.value = t; this.mesh.visible = k > .01; }
}
