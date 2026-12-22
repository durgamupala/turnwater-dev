import * as THREE from 'three';
import { AIR, seeded } from './cine';
import { part, box, cyl, join } from './geo';

// Thousands of small people, drawn as one mesh per army: about 170 triangles each, legs and arms swung in the vertex shader.
export type Role = 'soldier' | 'civil';
function body(role: Role) {
  const g: THREE.BufferGeometry[] = [], C = 0xffffff;   // coat colour comes from the instance; aId: 0 body, 1/2 legs, 3/4 arms; aEmit marks fixed-colour parts
  const p = (geo: THREE.BufferGeometry, col: number, o: Parameters<typeof part>[2], fixed = true) => g.push(part(geo, col, { ...o, emit: fixed ? 1 : 0 }));
  p(cyl(0.2, 0.17, 0.5, 7), C, { p: [0, 1.22, 0], s: [1.2, 1, 0.78] }, false); p(cyl(0.17, role === 'civil' ? 0.33 : 0.29, 0.5, 7, true), C, { p: [0, 0.78, 0], s: [1.12, 1, 0.85] }, false); p(new THREE.SphereGeometry(0.2, 7, 4), C, { p: [0, 1.43, 0], s: [1.35, 0.5, 0.8] }, false); p(new THREE.SphereGeometry(0.12, 7, 5), 0x8a6448, { p: [0, 1.62, 0.01] });
  if (role === 'soldier') { p(new THREE.SphereGeometry(0.165, 8, 4, 0, 6.3, 0, 1.6), 0x3a3d3a, { p: [0, 1.65, 0], s: [1.05, 0.95, 1.2] }); p(box(0.3, 0.36, 0.2), 0x2e2a20, { p: [0, 1.24, -0.23] }); } else { p(new THREE.SphereGeometry(0.14, 7, 5), 0x1c1510, { p: [0, 1.65, -0.03] }); p(box(0.36, 0.44, 0.26), 0x7a5c3a, { p: [0, 1.2, -0.27] }); p(cyl(0.09, 0.09, 0.46, 6), 0x9a8a70, { p: [0, 1.46, -0.27], r: [0, 0, Math.PI / 2] }); p(box(0.14, 0.26, 0.4), 0x5a3a26, { p: [0.3, 0.62, 0], id: 4 }); p(cyl(0.1, 0.13, 0.12, 6), 0xb09070, { p: [0, 1.5, 0.02] }); }
  for (const s of [-1, 1]) { p(cyl(0.085, 0.07, 0.82, 5), 0x24221f, { p: [s * 0.1, 0.42, 0], id: s < 0 ? 1 : 2 }); p(box(0.12, 0.1, 0.27), 0x14110e, { p: [s * 0.1, 0.05, 0.05], id: s < 0 ? 1 : 2 }); p(cyl(0.075, 0.06, 0.6, 5), C, { p: [s * 0.27, 1.15, 0], id: s < 0 ? 3 : 4 }, false); p(new THREE.SphereGeometry(0.07, 5, 4), 0x8a6448, { p: [s * 0.27, 0.82, 0], id: s < 0 ? 3 : 4 }); }
  if (role === 'soldier') { p(box(0.045, 0.07, 1.05), 0x1b1512, { p: [0.12, 1.12, 0.42], r: [-0.35, 0.25, 0], id: 5 }); p(box(0.02, 0.02, 0.32), 0xc8ccd0, { p: [0.28, 1.33, 1.02], r: [-0.35, 0.25, 0], id: 5 }); }
  return join(g);
}
const VERT = /* glsl */ `attribute float aEmit, aId; attribute vec4 iA; attribute vec3 iC; varying vec3 vCoat; varying float vFix;
  vec3 rx(vec3 p, float py, float a){ float c = cos(a), s = sin(a); p.y -= py; p = vec3(p.x, c * p.y - s * p.z, s * p.y + c * p.z); p.y += py; return p; }`;
// iA: x phase, y stride 0..1.4, z forward lean, w kneel
const BODY = /* glsl */ `{ float ph = iA.x, st = iA.y; float sw = sin(ph) * st; vec3 q = transformed;
  if (aId > 0.5 && aId < 1.5) q = rx(q, 0.84, -sw * 0.75); else if (aId > 1.5 && aId < 2.5) q = rx(q, 0.84, sw * 0.75);
  else if (aId > 2.5 && aId < 3.5) q = rx(q, 1.42, iA.w > 0.5 ? -1.2 : sw * 0.7); else if (aId > 3.5 && aId < 4.5) q = rx(q, 1.42, iA.w > 0.5 ? -1.3 : -sw * 0.7); 
  if (aId < 0.5 || aId > 2.5) q = rx(q, 0.84, iA.z + 0.08 * st); q.y += abs(cos(ph)) * 0.06 * st - iA.w * 0.42; if (iA.w > 0.5 && aId > 0.5 && aId < 2.5) q = rx(q, 0.42, aId < 1.5 ? 0.9 : -0.6); transformed = q; }`;
export class Army {
  mesh: THREE.InstancedMesh; a: THREE.InstancedBufferAttribute; n: number; uGlow = { value: 0 }; private m4 = new THREE.Matrix4(); private q = new THREE.Quaternion(); private e = new THREE.Euler(); private s = new THREE.Vector3(1, 1, 1); private p = new THREE.Vector3();
  constructor(role: Role, n: number, coats: number[], seed = 1, shadow = true) {
    this.n = n; const g = body(role), R = seeded(seed), c = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const k = new THREE.Color(coats[Math.floor(R() * coats.length)]).multiplyScalar(0.65 + R() * 0.8); k.toArray(c, i * 3); }
    this.a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4).setUsage(THREE.DynamicDrawUsage); g.setAttribute('iA', this.a); g.setAttribute('iC', new THREE.InstancedBufferAttribute(c, 3));
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85 }); m.userData.air = true; const glow = this.uGlow;
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, AIR, { uGlow: glow }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + VERT).replace('#include <begin_vertex>', '#include <begin_vertex>\nvCoat = iC; vFix = aEmit;\n' + BODY);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vCoat; varying float vFix; uniform float uGlow;').replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = mix(vCoat, vColor.rgb, vFix);').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n{ float fr = pow(1.0 - abs(dot(normalize(vNormal), normalize(vViewPosition))), 1.6); totalEmissiveRadiance += diffuseColor.rgb * vec3(0.55, 0.62, 0.72) * (0.10 + fr * 0.9) + uGlow * vec3(3.0, 1.7, 0.7) * (0.12 + fr); }'); };
    m.customProgramCacheKey = () => 'army'; this.mesh = new THREE.InstancedMesh(g, m, n); this.mesh.frustumCulled = false; this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.mesh.receiveShadow = true; this.mesh.castShadow = shadow;
    const d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); d.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + VERT).replace('#include <begin_vertex>', '#include <begin_vertex>\n' + BODY); }; this.mesh.customDepthMaterial = d;
  }
  set(i: number, x: number, y: number, z: number, yaw: number, phase: number, stride: number, o: { lean?: number; kneel?: number; tip?: number; roll?: number; scale?: number } = {}) {
    this.e.set(o.tip ?? 0, yaw, o.roll ?? 0, 'YXZ'); this.q.setFromEuler(this.e); this.p.set(x, y, z); const k = o.scale ?? 1; this.s.set(k, k, k); this.mesh.setMatrixAt(i, this.m4.compose(this.p, this.q, this.s)); this.a.setXYZW(i, phase, stride, o.lean ?? 0, o.kneel ?? 0);
  }
  flush(count = this.n) { this.mesh.count = count; this.mesh.instanceMatrix.needsUpdate = true; this.a.needsUpdate = true; }
}
