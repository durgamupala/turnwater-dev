import * as THREE from 'three';
import { NOISE } from '../next/cine';

/* Grass where nobody treads: along the feet of the walls and the kerbs, thick in some places and missing in others. One draw.
   `at` = places in metres (page frame), `size` = how high a tuft stands. */
export interface Tuft { x: number; y: number; z: number; size: number; /** long grass: how high in metres (then `size` is only how wide) */ tall?: number }
const dice = (seed: number) => () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
/** tufts along a line, in clumps */
export function along(a: THREE.Vector3, b: THREE.Vector3, seed: number, thick = 5, wide = 0.12, out: Tuft[] = []): Tuft[] {
  const r = dice(seed), len = a.distanceTo(b), n = Math.round(len * thick), d = b.clone().sub(a).normalize(), side = new THREE.Vector3(-d.z, 0, d.x), f = [r() * 9, r() * 9];
  for (let i = 0; i < n; i++) { const t = r() * len, k = 0.5 + 0.5 * Math.sin(t * 0.9 + f[0]) * Math.sin(t * 0.37 + f[1]) + 0.35 * Math.sin(t * 2.9 + f[0]); if (r() > k * 1.15) continue; const p = a.clone().addScaledVector(d, t).addScaledVector(side, (r() + r() - 1) * wide); out.push({ x: p.x, y: p.y, z: p.z, size: (0.045 + 0.085 * r() * r()) * (0.6 + 0.7 * k) }); }
  return out;
}
/** long grass over a whole plot, between two corners: lower at the rim where feet pass, in soft waves inside. `thick` = clumps a square metre */
export function field(a: THREE.Vector3, b: THREE.Vector3, ground: (x: number, z: number) => number, thick = 30, high = 0.98, seed = 41, out: Tuft[] = []): Tuft[] {
  const r = dice(seed), x0 = Math.min(a.x, b.x), z0 = Math.min(a.z, b.z), w = Math.abs(a.x - b.x), d = Math.abs(a.z - b.z), n = Math.round(w * d * thick);
  // it grows in tussocks: drawn towards the middle of its own, high or low together, with thin places between
  const G = 0.62, own = (i: number, j: number, k: number) => { const v = Math.sin(i * 127.1 + j * 311.7 + k * 74.7 + seed) * 43758.5; return v - Math.floor(v); };
  for (let i = 0; i < n; i++) { let x = x0 + r() * w, z = z0 + r() * d; const ci = Math.floor(x / G), cj = Math.floor(z / G), cx = (ci + 0.2 + 0.6 * own(ci, cj, 1)) * G, cz = (cj + 0.2 + 0.6 * own(ci, cj, 2)) * G, tus = own(ci, cj, 3), pull = 0.35 + 0.35 * own(ci, cj, 4); if (r() > 0.45 + tus * 0.8) continue; x += (cx - x) * pull; z += (cz - z) * pull;
    const rim = Math.min(1, 0.32 + Math.min(z - z0, z0 + d - z) * 0.75), wave = 0.74 + 0.3 * Math.sin(x * 1.7 + z * 0.6) * Math.sin(z * 1.1 - x * 0.4) + 0.2 * Math.sin(x * 4.1 + z * 3.3) * Math.sin(z * 5.2 - x * 1.9); if (rim < 0.95 && r() > rim * (0.35 + 0.75 * wave)) continue; out.push({ x, y: ground(x, z) - 0.02, z, size: 0.24 + r() * 0.16, tall: high * rim * wave * (0.5 + r() * 0.5) * (0.45 + 0.85 * tus) }); }
  return out;
}
/** the earth under long grass, dark, with an edge that wanders: `front` = the side people see it from (+1 = the greater z) */
export function soil(a: THREE.Vector3, b: THREE.Vector3, ground: (x: number, z: number) => number, front: 1 | -1): THREE.Mesh {
  const x0 = Math.min(a.x, b.x), z0 = Math.min(a.z, b.z), w = Math.abs(a.x - b.x), d = Math.abs(a.z - b.z), g = new THREE.PlaneGeometry(w, d, 60, 24); g.rotateX(-Math.PI / 2); g.translate(x0 + w / 2, 0, z0 + d / 2);
  const p = g.getAttribute('position'), c = new Float32Array(p.count * 3), r = dice(5); for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), k = front > 0 ? (z - z0) / d : 1 - (z - z0) / d; if (k > 0.999) p.setZ(i, z - front * (0.35 + 0.22 * Math.sin(x * 2.3) + 0.14 * Math.sin(x * 5.9 + 1) + 0.1 * Math.sin(x * 13.7))); p.setY(i, ground(x, z) + (k > 0.999 ? 0.002 : 0.012)); const m = 0.7 + r() * 0.6; c.set([0.030 * m, 0.034 * m, 0.014 * m], i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeVertexNormals(); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, envMapIntensity: 0.5 })); m.receiveShadow = true; return m;
}
/** gardens nobody enters, seen across a yard: rough grass, a hedge and old fruit trees made of loose leaves round a dark core, from 15 m on. One draw. `at(s, w)` = place on the ground */
export function gardens(at: (s: number, w: number) => THREE.Vector3, s0: number, s1: number, w0: number, w1: number): THREE.Mesh {
  const r = dice(211), P: number[] = [], N: number[] = [], C: number[] = [], v = new THREE.Vector3(), n = new THREE.Vector3(), t = new THREE.Vector3(), u = new THREE.Vector3(), a = at(s0, w0), b = at(s1, w1), y = a.y - 0.09, cells = 26;
  const corner = (p: THREE.Vector3, m: THREE.Vector3, c: number[], k: number) => { P.push(p.x, p.y, p.z); N.push(m.x, m.y, m.z); C.push(c[0] * k, c[1] * k, c[2] * k); };
  const solid = (g: THREE.BufferGeometry, x: number, h: number, z: number, c: number[], rough = 0) => { const q = g.index ? g.toNonIndexed() : g, p = q.getAttribute('position'), m = q.getAttribute('normal'); for (let i = 0; i < p.count; i++) corner(v.fromBufferAttribute(p, i).add(t.set(x, h, z)), n.fromBufferAttribute(m, i), c, 1 - rough * r()); };
  solid(new THREE.PlaneGeometry(Math.abs(b.x - a.x), Math.abs(b.z - a.z), cells, cells).rotateX(-Math.PI / 2), (a.x + b.x) / 2, y, (a.z + b.z) / 2, [0.085, 0.088, 0.042], 0.35);
  const crown = (s: number, w: number, h: number, size: [number, number, number], tone: number, leaves: number) => { const o = at(s, w); o.y += h; solid(new THREE.IcosahedronGeometry(1, 1).scale(size[0] * 0.8, size[1] * 0.8, size[2] * 0.8), o.x, o.y, o.z, [0.016, 0.022, 0.009]);
    for (let i = 0; i < leaves; i++) { const q = r() * Math.PI * 2, e = r() * 2 - 1, f = Math.sqrt(1 - e * e), k = 0.8 + r() * 0.35, big = 0.1 + r() * 0.13; n.set(Math.cos(q) * f, e, Math.sin(q) * f); const c = new THREE.Vector3(n.x * size[0], n.y * size[1], n.z * size[2]).multiplyScalar(k).add(o); t.set(r() - 0.5, r() - 0.5, r() - 0.5).normalize(); u.set(r() - 0.5, r() - 0.5, r() - 0.5).normalize(); const l = tone * (0.55 + 0.45 * (e * 0.5 + 0.5)) * (0.6 + r() * 0.8), col = [0.082 * l, 0.1 * l, 0.036 * l]; for (const [x, z] of [[-1, -0.6], [1, -0.6], [0, 1.1]]) corner(v.copy(c).addScaledVector(t, x * big).addScaledVector(u, z * big), n, col, 1); } };
  const d = Math.sign(w1 - w0); for (let s = s0; s < s1; s += 1.4) crown(s, w0 + d * (1.2 + r() * 0.5), 0.6, [1.1 + r() * 0.3, 0.85 + r() * 0.3, 0.7], 0.85, 230);
  for (let s = s0 + 3; s < s1; s += 4 + r() * 4) { const w = w0 + d * (3 + r() * Math.abs(w1 - w0) * 0.5), h = 2.8 + r() * 1.8, p = at(s, w); solid(new THREE.CylinderGeometry(0.09, 0.17, h + 0.6, 7), p.x, p.y + h / 2, p.z, [0.06, 0.047, 0.035]); for (let i = 0; i < 7; i++) crown(s + (r() - 0.5) * 2.4, w + (r() - 0.5) * 2, h + 0.2 + r() * 1.7, [0.95 + r() * 0.6, 0.75 + r() * 0.45, 0.95 + r() * 0.5], 0.8 + r() * 0.5, 120); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, envMapIntensity: 0.7, side: THREE.DoubleSide }); /* a leaf is lit as the crown is, from whichever side it is seen */ m.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'float faceDirection = 1.0; vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;'); }; m.customProgramCacheKey = () => 'gardens'; const o = new THREE.Mesh(g, m); o.name = 'gardens'; return o;
}
/** small flowers standing in window boxes or grass: one draw */
export function flowers(at: { x: number; y: number; z: number }[], colours: THREE.Color[]): THREE.InstancedMesh {
  const pos: number[] = [], col: number[] = []; for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2, b = a + 0.55, c = a - 0.55; for (const [q, k, y] of [[a, 0, 0], [c, 1, 0.3], [b, 1, 0.3]] as const) { pos.push(Math.cos(q) * k, y, Math.sin(q) * k); col.push(...(k ? [1, 1, 1] : [0.55, 0.45, 0.3])); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals(); const o = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8, side: THREE.DoubleSide, envMapIntensity: 0.6 }), at.length), r = dice(31), M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new THREE.Vector3(), s = new THREE.Vector3();
  at.forEach((p, i) => { q.setFromEuler(e.set((r() - 0.5) * 1.8, r() * 6.28, (r() - 0.5) * 1.8)); o.setMatrixAt(i, M.compose(v.set(p.x, p.y, p.z), q, s.setScalar(0.016 + r() * 0.012))); o.setColorAt(i, colours[Math.floor(r() * colours.length)]); }); o.computeBoundingSphere(); return o;
}
export class Grass {
  mesh = new THREE.Group(); /** share of the tufts that is drawn: less on a slow phone */ thin = 1; /** the light from the sky, as on the walls */ sky = { value: new THREE.Color(1, 1, 1) }; private t = { value: 0 };
  constructor(at: Tuft[]) {
    const r = dice(77), pos: number[] = [], nor: number[] = [], col: number[] = [], idx: number[] = [];
    for (let i = 0; i < 15; i++) { const a = i / 15 * Math.PI * 2 + r(), lean = 0.25 + r() * 0.75, h = 0.55 + r() * 0.55, w = 0.016 + r() * 0.013, dx = Math.cos(a), dz = Math.sin(a), ox = dx * 0.34 * r(), oz = dz * 0.34 * r(), base = pos.length / 3, tone = 0.75 + r() * 0.5, dry = r() < 0.18 ? 1 : 0;
      for (let j = 0; j <= 2; j++) { const k = j / 2, out = lean * k * k * h * 0.7, y = h * (k - 0.22 * lean * k * k), hw = w * (1 - k * 0.94), x = ox + dx * out, z = oz + dz * out; for (const s of [-1, 1]) { pos.push(x - dz * hw * s, y, z + dx * hw * s); nor.push(dx * 0.35, 0.93, dz * 0.35); const g = (0.22 + 0.78 * k) * tone; col.push(g * (dry ? 0.24 : 0.082 + 0.05 * k), g * (dry ? 0.20 : 0.115 + 0.04 * k), g * (dry ? 0.09 : 0.034)); } if (j) { const q = base + j * 2; idx.push(q - 2, q - 1, q, q, q - 1, q + 1); } } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx);
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.75, side: THREE.DoubleSide }), sky = this.sky, t = this.t; m.envMapIntensity = 0.12;
    m.onBeforeCompile = (s) => { s.uniforms.uSky = sky; s.uniforms.uT = t; s.vertexShader = 'uniform float uT;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n{ vec3 o = instanceMatrix[3].xyz; float k = position.y * position.y; transformed.x += k * 0.09 * sin(uT * 1.6 + o.x * 0.8 + o.z); transformed.z += k * 0.07 * sin(uT * 2.3 + o.x + o.z * 1.7); }'); s.fragmentShader = 'uniform vec3 uSky;\n' + s.fragmentShader.replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\nirradiance += uSky * 0.9; radiance *= 0.25;'); }; m.customProgramCacheKey = () => 'grass';
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color(), cells = new Map<string, Tuft[]>(); for (const p of at) { const k = `${Math.floor(p.x / 10)},${Math.floor(p.z / 10)}`, l = cells.get(k); if (l) l.push(p); else cells.set(k, [p]); }
    for (const l of cells.values()) { const o = new THREE.InstancedMesh(g, m, l.length); l.forEach((p, i) => { q.setFromAxisAngle(up, r() * 6.28); M.compose(new THREE.Vector3(p.x, p.y, p.z), q, p.tall ? new THREE.Vector3(p.size * 1.5, p.tall, p.size * 1.5) : new THREE.Vector3(p.size, p.size * (0.8 + r() * 0.5), p.size).multiplyScalar(1.5)); o.setMatrixAt(i, M); const k = 0.7 + r() * 0.5; o.setColorAt(i, p.tall ? c.setRGB(k * (0.55 + r() * 0.3), k * 0.8, k * 0.9) : c.setRGB(k * (0.9 + r() * 0.3), k, k * 0.9)); }); o.receiveShadow = true; o.computeBoundingSphere(); o.userData.long = !!l[0].tall; this.mesh.add(o); } this.mesh.name = 'grass';
  }
  /** cells of ten metres: the far ones are not drawn */
  update(dt: number, cam?: THREE.Vector3) { this.t.value += dt; if (cam) for (const o of this.mesh.children) { const s = (o as THREE.InstancedMesh).boundingSphere!; const d = s.center.distanceTo(cam), m = o as THREE.InstancedMesh & { userData: { all?: number } }, all = m.userData.all ??= m.count; o.visible = d < 32; /* fewer tufts where they are only a few dots high */ m.count = Math.ceil(all * this.thin * (d < 10 ? 1 : d < 18 ? 0.48 : 0.2) ** (m.userData.long ? 0.45 : 1)); } }
}
/** hills beyond the roofs, each row paler: `near` = colour of the first row, `far` = colour of the air at the horizon */
/** a far slope: woods, fields and gullies from noise, brighter where it turns to the light, paler toward its foot where the haze lies */
function slopes(at: THREE.Vector3, R: number, H: number) {
  const m = new THREE.MeshBasicMaterial({ vertexColors: true, fog: false, side: THREE.DoubleSide });
  m.onBeforeCompile = (s) => { s.uniforms.uHl = { value: new THREE.Vector4(at.x, at.y, at.z, R) }; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vHl;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvHl = position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vHl; uniform vec4 uHl; ${NOISE}
    float land(vec2 q) { return 0.55 * n3(vec3(q * 0.022, 1.0)) + 0.28 * n3(vec3(q * vec2(0.06, 0.045), 5.0)) + 0.17 * n3(vec3(q * 0.15, 9.0)); }`).replace('#include <color_fragment>', `#include <color_fragment>
    { vec3 d = vHl - uHl.xyz; vec2 q = vec2(atan(d.z, d.x) * uHl.w + d.y * 0.6, d.y * 1.6); float a = land(q), b = land(q + vec2(5.0, 2.0)), k = clamp(d.y / ${H.toFixed(1)}, 0.0, 1.0), slope = clamp((a - b) * 5.0, -1.0, 1.0), wood = smoothstep(0.47, 0.56, a + 0.12 * (n3(vec3(q * 0.5, 2.0)) - 0.5)), crowns = n3(vec3(q * vec2(0.55, 0.8), 3.0));
      float see = smoothstep(0.02, 0.5, k); diffuseColor.rgb *= 1.0 + see * (0.24 * slope + mix(0.10, -0.26 + 0.22 * crowns, wood)); }`); };
  m.customProgramCacheKey = () => 'hill' + R; return m;
}
export function hills(near: THREE.Color, far: THREE.Color, at: THREE.Vector3): THREE.Group {
  const g = new THREE.Group(), N = 720; g.name = 'hills';
  [[260, 60, 0.20], [420, 128, 0.42], [640, 235, 0.66]].forEach(([R, H, k], row) => { const p: number[] = [], c: number[] = [], ix: number[] = [], top = near.clone().lerp(far, k), low = near.clone().lerp(far, Math.min(1, k + 0.3));
    for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2, h = H * (0.62 + 0.22 * Math.sin(a * 3 + row * 2.1) + 0.12 * Math.sin(a * 7 + row * 4.7) + 0.05 * Math.sin(a * 17 + row) + 0.02 * Math.sin(a * 41 + row * 3) + 0.012 * Math.sin(a * 90) + (row < 2 ? 0.02 * Math.abs(Math.sin(a * 173 + Math.sin(a * 61) * 2)) + 0.014 * Math.abs(Math.sin(a * 311 + row)) : 0) /* woods along the ridge */); for (const [y, q] of [[-8, low], [h * 0.45, low], [h, top]] as const) { p.push(at.x + Math.cos(a) * R, at.y + y, at.z + Math.sin(a) * R); c.push(q.r, q.g, q.b); } if (i) { const b = i * 3; for (const j of [0, 1]) ix.push(b - 3 + j, b + j, b - 2 + j, b - 2 + j, b + j, b + 1 + j); } }
    const e = new THREE.BufferGeometry(); e.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); e.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); e.setIndex(ix); const m = new THREE.Mesh(e, slopes(at, R, H)); m.userData.air = true; (m.material as THREE.Material).userData.air = true; m.renderOrder = -3 + row * -1; g.add(m); });
  return g;
}
