import * as THREE from 'three';
import type { Puffs } from '../next/cine';

/* What a shot looks like: the ragged flame at the muzzle, the smoke it leaves, the line of the bullet, what it breaks off
   stone, wood, sacking and cloth, and the bullets that hang in the air. Pictures only: fight.ts says where and when. */

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), R = (k = 1) => (Math.random() - 0.5) * 2 * k;
export type Stuff = 'stone' | 'wood' | 'bags' | 'cloth';
interface Flame { t: number; p: THREE.Vector3; d: THREE.Vector3; k: number; roll: number; pic: number }
interface Chip { p: THREE.Vector3; v: THREE.Vector3; q: THREE.Quaternion; w: THREE.Vector3; s: THREE.Vector3; t: number; life: number; c: THREE.Color; floor: number }
interface Wake { a: THREE.Vector3; b: THREE.Vector3; t: number; life: number }

/** fire as a camera catches it: no two alike, torn at the edge. Four seen from the front in the upper row, four from the side below */
function fire() {
  const N = 128, c = document.createElement('canvas'); c.width = N * 4; c.height = N * 2; const g = c.getContext('2d')!, im = g.createImageData(N * 4, N * 2);
  const h = (x: number, s: number) => { const v = Math.sin(x * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); }, ring = (a: number, n: number, s: number) => { const u = ((a / (Math.PI * 2)) % 1 + 1) % 1 * n, i = Math.floor(u), f = u - i, w = f * f * (3 - 2 * f); return h(i % n, s) * (1 - w) + h((i + 1) % n, s) * w; }, line = (x: number, s: number) => { const i = Math.floor(x), f = x - i, w = f * f * (3 - 2 * f); return h(i, s) * (1 - w) + h(i + 1, s) * w; };
  for (let k = 0; k < 8; k++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const px = (x / (N - 1)) * 2 - 1, py = (y / (N - 1)) * 2 - 1; let hot: number;
    if (k < 4) { const a = Math.atan2(py, px), r = Math.hypot(px, py), edge = 0.16 + 0.5 * ring(a, 7, k + 1) ** 2.2 + 0.26 * ring(a, 17, k + 9) ** 1.6 + 0.1 * ring(a + r * 2, 41, k + 20); hot = 1 - r / edge; }
    else { const u = (px + 1) / 2, wide = (0.10 + 0.34 * Math.sin(Math.min(1, u * 1.5) * Math.PI) ** 0.8) * (1 - u) ** 0.45 * (0.55 + 0.5 * line(u * 7, k + (py > 0 ? 3 : 40)) + 0.35 * line(u * 19 + py * 4, k + 70)); hot = (1 - Math.abs(py + 0.12 * (line(u * 4, k + 90) - 0.5)) / Math.max(0.01, wide)) * (u > 0.97 ? 0 : 1); }
    hot = Math.max(0, hot); const i = ((k < 4 ? y : y + N) * N * 4 + (k % 4) * N + x) * 4, e = Math.min(1, hot * 2.4), w = Math.min(1, Math.max(0, hot - 0.22) * 2.2);
    im.data[i] = 255; im.data[i + 1] = 96 + 128 * Math.min(1, hot * 1.7) + 31 * w; im.data[i + 2] = 22 + 60 * hot + 170 * w * w; im.data[i + 3] = 255 * Math.min(1, e * e * (0.55 + 0.45 * w) + w * 0.4); }
  g.putImageData(im, 0, 0); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
/** a rifle bullet of 1905: a long round nose in copper, a groove, a flat end */
const bullet = () => new THREE.LatheGeometry([[0, -1], [0.27, -1], [0.3, -0.94], [0.3, -0.5], [0.275, -0.47], [0.3, -0.44], [0.3, 0.2], [0.285, 0.5], [0.23, 0.76], [0.14, 0.93], [0, 1]].map(([x, y]) => new THREE.Vector2(x, y)), 20).rotateX(Math.PI / 2);

const MAXF = 16, MAXC = 200, MAXW = 24, Z = V(0, 0, 1);
export class Shots {
  group = new THREE.Group(); private flames: Flame[] = []; private chips: Chip[] = []; private wakes: Wake[] = []; private n = 0;
  private fire: THREE.InstancedMesh; private pic: THREE.InstancedBufferAttribute; private bits: THREE.InstancedMesh; private trail: THREE.InstancedMesh; private slugs: THREE.InstancedMesh; private air: THREE.InstancedMesh; private airT = { value: 0 }; private hung = 0;
  constructor(private puffs: Puffs, private cam: THREE.Camera) {
    const map = fire(), q = new THREE.PlaneGeometry(1, 1); this.pic = new THREE.InstancedBufferAttribute(new Float32Array(MAXF * 2), 2); q.setAttribute('aPic', this.pic);
    const fm = new THREE.MeshBasicMaterial({ map, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false }); fm.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 aPic;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvMapUv = (uv + aPic) * vec2(0.25, 0.5);'); }; this.fire = new THREE.InstancedMesh(q, fm, MAXF);
    this.bits = new THREE.InstancedMesh(new THREE.TetrahedronGeometry(1).scale(1, 0.55, 0.8), new THREE.MeshStandardMaterial({ roughness: 1 }), MAXC); this.bits.castShadow = false;
    /* the air a bullet has torn: a thread of vapour, soft at both ends */ const tm = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, depthWrite: false, side: THREE.DoubleSide }); tm.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vQ;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvQ = uv;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vQ;').replace('#include <opaque_fragment>', 'float vy = vQ.y * 2.0 - 1.0; float s0 = vQ.x * 23.0 + vColor.g * 40.0, torn = 0.5 + 0.5 * sin(s0 + 2.1 * sin(s0 * 0.37 + vColor.g * 9.0)) * sin(s0 * 0.61 + 1.7); vy += 0.35 * sin(s0 * 0.8) * (1.0 - vQ.x); diffuseColor.a = vColor.r * mix(0.25, 1.0, torn) * max(0.0, 1.0 - vy * vy) * max(0.0, 1.0 - vy * vy) * smoothstep(0.0, 0.12, vQ.x) * smoothstep(1.0, 0.35, vQ.x); outgoingLight = vec3(0.86, 0.83, 0.78);\n#include <opaque_fragment>'); }; this.trail = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), tm, MAXW);
    this.slugs = new THREE.InstancedMesh(bullet(), new THREE.MeshPhysicalMaterial({ color: 0xb99a68, roughness: 0.28, metalness: 0.9, clearcoat: 0.4, emissive: 0x2a2012, emissiveIntensity: 0.6 }), 4);
    /* and what it pushes before it while it hangs: thin curved ripples that widen behind the nose */ const am = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uT: this.airT }, vertexShader: 'varying vec2 vQ; varying vec3 vN, vE; void main(){ vQ = uv; vec4 m = modelViewMatrix * instanceMatrix * vec4(position, 1.0); vE = -normalize(m.xyz); vN = normalize(mat3(modelViewMatrix) * mat3(instanceMatrix) * normal); gl_Position = projectionMatrix * m; }', fragmentShader: 'varying vec2 vQ; varying vec3 vN, vE; uniform float uT; void main(){ float l = 1.0 - vQ.y, w = pow(0.5 + 0.5 * sin(l * 24.0 - uT * 3.0), 6.0), rim = pow(1.0 - abs(dot(normalize(vN), vE)), 2.2); float a = (0.14 + 0.8 * w) * rim * smoothstep(0.02, 0.12, l) * pow(1.0 - l, 1.6) * 0.7; gl_FragColor = vec4(vec3(1.0, 0.96, 0.9), a); }' });
    const cone = Array.from({ length: 13 }, (_, i) => { const u = i / 12; return new THREE.Vector2(0.02 + 2.1 * u ** 0.72, 1.35 - u * 5.2); }); this.air = new THREE.InstancedMesh(new THREE.LatheGeometry(cone.reverse(), 28).rotateX(Math.PI / 2), am, 4);
    for (const m of [this.fire, this.bits, this.trail, this.slugs, this.air]) { m.frustumCulled = false; m.count = 0; this.group.add(m); } for (const m of [this.fire, this.bits, this.trail]) m.setColorAt(0, new THREE.Color(1, 1, 1)); this.fire.renderOrder = 12; this.trail.renderOrder = 9; this.air.renderOrder = 11;
  }
  /** a gun goes off at p, pointing at `to`; k = 1 is a rifle */
  shot(p: THREE.Vector3, to: THREE.Vector3, k = 1) {
    const d = to.clone().normalize();
    if (this.flames.length > 7) this.flames.shift(); this.flames.push({ t: 0, p: p.clone(), d, k, roll: Math.random() * 6.3, pic: this.n++ % 4 }); const side = V(d.z, 0, -d.x).normalize(), P = this.puffs;
    /* burning grains thrown out ahead */ for (let i = 0; i < 6; i++) P.add({ p: p.clone(), v: d.clone().multiplyScalar(5 + Math.random() * 9).addScaledVector(side, R(1.6)).add(V(0, R(1.2), 0)), life: 0.07 + Math.random() * 0.09, size: 0.012 * k, stretch: 0.03, drag: 5, up: -3, col: new THREE.Color(9, 4.2, 1.2), a: 1, kind: 2 });
    /* the smoke: a hard jet that stops at once, a collar at the muzzle, and a cloud that stays and leans away */ const jet = new THREE.Color(0.62, 0.59, 0.55), old = new THREE.Color(0.5, 0.48, 0.46);
    const grey = (c: THREE.Color) => c.clone().multiplyScalar(0.62 + Math.random() * 0.5);
    for (let i = 0; i < 9; i++) { const u = i / 8, w = 0.03 + u * 0.1; P.add({ p: p.clone().addScaledVector(d, 0.03 + u * 0.12), v: d.clone().multiplyScalar(1.5 + u * 11).add(V(R(0.4 + u), R(0.35 + u * 0.8), R(0.4 + u))), life: 0.4 + Math.random() * 0.5, size: (0.05 + w * 0.7) * k, grow: 1.6 + u * 1.6, drag: 7.5, up: 0.25, col: grey(jet), a: 0.42 - u * 0.2 }); }
    for (const s of [-1, 1]) P.add({ p: p.clone(), v: side.clone().multiplyScalar(s * 2.4).addScaledVector(d, 0.8).add(V(0, 0.3, 0)), life: 0.34, size: 0.05 * k, grow: 2.4, drag: 8, up: 0.3, col: grey(jet), a: 0.3 });
    /* wisps, each going its own way, so that the cloud has holes */ for (let i = 0; i < 6; i++) { const u = Math.random(); P.add({ p: p.clone().addScaledVector(d, 0.1 + u * 1.3).add(V(R(0.08), R(0.08), R(0.08))), v: d.clone().multiplyScalar(0.25 + Math.random() * 0.7).add(V(0.22 + R(0.35), 0.16 + R(0.2), R(0.35))), life: 1 + Math.random() * 1.6, size: (0.07 + Math.random() * 0.13) * k, grow: 1.8 + Math.random() * 1.6, drag: 1.7, up: 0.24, col: grey(old), a: 0.12 + Math.random() * 0.12 }); }
  }
  /** the way a bullet went stays in the air for a moment */
  wake(a: THREE.Vector3, b: THREE.Vector3, life = 0.5) { if (this.wakes.length >= MAXW) this.wakes.shift(); this.wakes.push({ a: a.clone(), b: b.clone(), t: 0, life }); }
  /** it strikes: from = where it came from */
  strike(p: THREE.Vector3, from: THREE.Vector3, what: Stuff, floor: number) {
    const n = from.clone().sub(p).setY(0).normalize(), P = this.puffs, side = V(n.z, 0, -n.x), out = (s: number, w: number, u: number) => n.clone().multiplyScalar(s * (0.4 + Math.random() * 0.8)).addScaledVector(side, R(w)).add(V(0, u * (0.3 + Math.random()), 0));
    const dust = { stone: 0xa39a8c, wood: 0xaa9c84, bags: 0xb0a48c, cloth: 0x8f8672 }[what], bit = { stone: 0x8c8478, wood: 0xa08a66, bags: 0xa8997a, cloth: 0x4a4a3a }[what], N = { stone: 14, wood: 13, bags: 16, cloth: 5 }[what], c = new THREE.Color(dust), a = p.clone().addScaledVector(n, 0.03);
    /* a jet straight back out of the hole, then what hangs */ for (let i = 0; i < 4; i++) P.add({ p: a.clone(), v: n.clone().multiplyScalar(1.5 + i * 1.7).add(V(R(0.5), 0.3 + R(0.4), R(0.5))), life: 0.3 + i * 0.08, size: 0.05 + i * 0.02, grow: 4.5, drag: 7, col: c, a: what === 'cloth' ? 0.45 : 0.75 });
    for (let i = 0; i < (what === 'cloth' ? 2 : 4); i++) P.add({ p: a.clone().add(V(R(0.06), R(0.06), R(0.06))), v: out(0.5, 0.35, 0.35), life: 0.8 + Math.random() * 0.7, size: 0.1, grow: 4, drag: 3, up: what === 'bags' ? -0.5 : -0.12, col: c, a: 0.36 });
    if (what === 'stone' && Math.random() < 0.6) for (let i = 0; i < 4; i++) P.add({ p: a.clone(), v: out(5, 3, 2.5), life: 0.1 + Math.random() * 0.1, size: 0.012, stretch: 0.03, drag: 3, up: -6, col: new THREE.Color(8, 4.5, 1.6), a: 1, kind: 2 });
    for (let i = 0; i < N; i++) { if (this.chips.length >= MAXC) this.chips.shift(); const s = 0.006 + Math.random() ** 2 * (what === 'bags' ? 0.007 : 0.017), long = what === 'wood' ? 3 + Math.random() * 4 : 1; this.chips.push({ p: a.clone(), v: what === 'bags' ? out(1.4, 0.7, 0.9) : out(3.4, 1.9, 2.6), q: new THREE.Quaternion().setFromEuler(new THREE.Euler(R(3), R(3), R(3))), w: V(R(18), R(18), R(18)), s: V(s * long, s, s * (what === 'wood' ? 0.6 : 1)), t: 0, life: 1.1 + Math.random() * 1.6, c: new THREE.Color(bit).multiplyScalar(0.6 + Math.random() * 0.7), floor }); }
  }
  /** the bullets that hang where a hand stopped them: call for each, then update() */
  hang(p: THREE.Vector3, d: THREE.Vector3, size: number, spin: number, wake: number) { if (this.hung > 3) return; const q = new THREE.Quaternion().setFromUnitVectors(Z, d.clone().normalize()).multiply(new THREE.Quaternion().setFromAxisAngle(Z, spin)), m = new THREE.Matrix4().compose(p, q, V(size, size, size)); this.slugs.setMatrixAt(this.hung, m); this.air.setMatrixAt(this.hung++, wake > 0.01 ? m.compose(p, q, V(size * wake, size * wake, size)) : m.makeScale(0, 0, 0)); }
  update(dt: number) {
    const M = new THREE.Matrix4(), C = new THREE.Color(), eye = this.cam.position, S = V(), O = V(); this.airT.value += dt; let n = 0;
    for (const f of this.flames) { f.t += dt; const life = 0.055 + 0.02 * f.k; if (f.t > life || n > MAXF - 2) continue; const u = f.t / life, to = eye.clone().sub(f.p).normalize(), on = Math.max(0, to.dot(f.d)), far = Math.min(1.7, Math.max(1, eye.distanceTo(f.p) / 11)) /* a flash seen from down the street blooms in the eye */, b = (1 - u * u) * 2.7;
      /* from the front: torn petals */ { const s = (0.34 + 0.3 * u) * f.k * far * (0.45 + 0.55 * on), q = this.cam.quaternion.clone().multiply(new THREE.Quaternion().setFromAxisAngle(Z, f.roll)); M.compose(O.copy(f.p).addScaledVector(f.d, 0.06), q, S.set(s, s, s)); this.fire.setMatrixAt(n, M); this.pic.setXY(n, f.pic, 1); this.fire.setColorAt(n++, C.setRGB(b, b * 0.8, b * 0.62)); }
      /* from the side: a tongue along the barrel's line */ { const l = (0.55 + 0.4 * u) * f.k * (1.15 - on), y = V().crossVectors(to, f.d).normalize(), z = V().crossVectors(f.d, y); M.makeBasis(f.d.clone().multiplyScalar(l), y.multiplyScalar(0.42 * f.k * (1 - 0.3 * u)), z).setPosition(O.copy(f.p).addScaledVector(f.d, l * 0.48)); this.fire.setMatrixAt(n, M); this.pic.setXY(n, (f.pic + 1) % 4, 0); this.fire.setColorAt(n++, C.setRGB(b, b * 0.8, b * 0.62)); } }
    this.flames = this.flames.filter((f) => f.t < 0.08); this.fire.count = n; this.pic.needsUpdate = true;
    n = 0; for (const c of this.chips) { c.t += dt; if (c.t > c.life) continue; if (c.p.y > c.floor + 0.01 || c.v.y > 0.2) { c.v.y -= 9.8 * dt; c.v.multiplyScalar(1 - 0.7 * dt); c.p.addScaledVector(c.v, dt); const w = c.w.length(); c.q.premultiply(new THREE.Quaternion().setFromAxisAngle(O.copy(c.w).divideScalar(w), w * dt)); if (c.p.y < c.floor + 0.01) { c.p.y = c.floor + 0.01; c.v.set(c.v.x * 0.4, -c.v.y * 0.28, c.v.z * 0.4); c.w.multiplyScalar(0.4); } } M.compose(c.p, c.q, S.copy(c.s).multiplyScalar(Math.min(1, (c.life - c.t) * 5))); this.bits.setMatrixAt(n, M); this.bits.setColorAt(n++, c.c); } this.chips = this.chips.filter((c) => c.t < c.life); this.bits.count = n;
    n = 0; for (const w of this.wakes) { w.t += dt; if (w.t > w.life) continue; const u = w.t / w.life, d = w.b.clone().sub(w.a), l = d.length(); if (l < 0.05) continue; d.divideScalar(l); const mid = w.a.clone().add(w.b).multiplyScalar(0.5), y = V().crossVectors(O.copy(eye).sub(mid).normalize(), d).normalize(), z = V().crossVectors(d, y); M.makeBasis(d.multiplyScalar(l), y.multiplyScalar(0.03 + 0.09 * u), z).setPosition(mid.setY(mid.y + u * 0.04)); this.trail.setMatrixAt(n, M); this.trail.setColorAt(n++, C.setRGB(0.2 * (1 - u) ** 2, (w.a.x * 7.3 + w.b.z * 3.1) % 1, 0)); } this.wakes = this.wakes.filter((w) => w.t < w.life); this.trail.count = n;
    this.slugs.count = this.air.count = this.hung; this.hung = 0; for (const m of [this.fire, this.bits, this.trail, this.slugs, this.air]) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }
  }
  clear() { this.flames = []; this.chips = []; this.wakes = []; this.hung = 0; this.update(0); }
}
