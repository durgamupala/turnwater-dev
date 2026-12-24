import * as THREE from 'three';

/* Grass where nobody treads: along the feet of the walls and the kerbs, thick in some places and missing in others. One draw.
   `at` = places in metres (page frame), `size` = how high a tuft stands. */
export interface Tuft { x: number; y: number; z: number; size: number }
const dice = (seed: number) => () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
/** tufts along a line, in clumps */
export function along(a: THREE.Vector3, b: THREE.Vector3, seed: number, thick = 5, wide = 0.12, out: Tuft[] = []): Tuft[] {
  const r = dice(seed), len = a.distanceTo(b), n = Math.round(len * thick), d = b.clone().sub(a).normalize(), side = new THREE.Vector3(-d.z, 0, d.x), f = [r() * 9, r() * 9];
  for (let i = 0; i < n; i++) { const t = r() * len, k = 0.5 + 0.5 * Math.sin(t * 0.9 + f[0]) * Math.sin(t * 0.37 + f[1]) + 0.35 * Math.sin(t * 2.9 + f[0]); if (r() > k * 1.15) continue; const p = a.clone().addScaledVector(d, t).addScaledVector(side, (r() + r() - 1) * wide); out.push({ x: p.x, y: p.y, z: p.z, size: (0.045 + 0.085 * r() * r()) * (0.6 + 0.7 * k) }); }
  return out;
}
export class Grass {
  mesh = new THREE.Group(); /** the light from the sky, as on the walls */ sky = { value: new THREE.Color(1, 1, 1) }; private t = { value: 0 };
  constructor(at: Tuft[]) {
    const r = dice(77), pos: number[] = [], nor: number[] = [], col: number[] = [], idx: number[] = [];
    for (let i = 0; i < 15; i++) { const a = i / 15 * Math.PI * 2 + r(), lean = 0.25 + r() * 0.75, h = 0.55 + r() * 0.55, w = 0.016 + r() * 0.013, dx = Math.cos(a), dz = Math.sin(a), ox = dx * 0.34 * r(), oz = dz * 0.34 * r(), base = pos.length / 3, tone = 0.75 + r() * 0.5, dry = r() < 0.18 ? 1 : 0;
      for (let j = 0; j <= 2; j++) { const k = j / 2, out = lean * k * k * h * 0.7, y = h * (k - 0.22 * lean * k * k), hw = w * (1 - k * 0.94), x = ox + dx * out, z = oz + dz * out; for (const s of [-1, 1]) { pos.push(x - dz * hw * s, y, z + dx * hw * s); nor.push(dx * 0.35, 0.93, dz * 0.35); const g = (0.22 + 0.78 * k) * tone; col.push(g * (dry ? 0.24 : 0.082 + 0.05 * k), g * (dry ? 0.20 : 0.115 + 0.04 * k), g * (dry ? 0.09 : 0.034)); } if (j) { const q = base + j * 2; idx.push(q - 2, q - 1, q, q, q - 1, q + 1); } } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx);
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.75, side: THREE.DoubleSide }), sky = this.sky, t = this.t; m.envMapIntensity = 0.12;
    m.onBeforeCompile = (s) => { s.uniforms.uSky = sky; s.uniforms.uT = t; s.vertexShader = 'uniform float uT;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n{ vec3 o = instanceMatrix[3].xyz; float k = position.y * position.y; transformed.x += k * 0.09 * sin(uT * 1.6 + o.x * 0.8 + o.z); transformed.z += k * 0.07 * sin(uT * 2.3 + o.x + o.z * 1.7); }'); s.fragmentShader = 'uniform vec3 uSky;\n' + s.fragmentShader.replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\nirradiance += uSky * 0.9; radiance *= 0.25;'); }; m.customProgramCacheKey = () => 'grass';
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color(), cells = new Map<string, Tuft[]>(); for (const p of at) { const k = `${Math.floor(p.x / 10)},${Math.floor(p.z / 10)}`, l = cells.get(k); if (l) l.push(p); else cells.set(k, [p]); }
    for (const l of cells.values()) { const o = new THREE.InstancedMesh(g, m, l.length); l.forEach((p, i) => { q.setFromAxisAngle(up, r() * 6.28); M.compose(new THREE.Vector3(p.x, p.y, p.z), q, new THREE.Vector3(p.size, p.size * (0.8 + r() * 0.5), p.size).multiplyScalar(1.5)); o.setMatrixAt(i, M); const k = 0.7 + r() * 0.5; o.setColorAt(i, c.setRGB(k * (0.9 + r() * 0.3), k, k * 0.9)); }); o.receiveShadow = true; o.computeBoundingSphere(); this.mesh.add(o); } this.mesh.name = 'grass';
  }
  /** cells of ten metres: the far ones are not drawn */
  update(dt: number, cam?: THREE.Vector3) { this.t.value += dt; if (cam) for (const o of this.mesh.children) { const s = (o as THREE.InstancedMesh).boundingSphere!; const d = s.center.distanceTo(cam), m = o as THREE.InstancedMesh & { userData: { all?: number } }, all = m.userData.all ??= m.count; o.visible = d < 32; /* fewer tufts where they are only a few dots high */ m.count = Math.ceil(all * (d < 10 ? 1 : d < 18 ? 0.55 : 0.28)); } }
}
/** hills beyond the roofs, each row paler: `near` = colour of the first row, `far` = colour of the air at the horizon */
export function hills(near: THREE.Color, far: THREE.Color, at: THREE.Vector3): THREE.Group {
  const g = new THREE.Group(), N = 180; g.name = 'hills';
  [[260, 52, 0.42], [420, 104, 0.64], [640, 190, 0.82]].forEach(([R, H, k], row) => { const p: number[] = [], c: number[] = [], ix: number[] = [], top = near.clone().lerp(far, k), low = near.clone().lerp(far, Math.min(1, k + 0.3));
    for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2, h = H * (0.62 + 0.22 * Math.sin(a * 3 + row * 2.1) + 0.12 * Math.sin(a * 7 + row * 4.7) + 0.05 * Math.sin(a * 17 + row) + 0.02 * Math.sin(a * 41 + row * 3) + 0.012 * Math.sin(a * 90)); for (const [y, q] of [[-8, low], [h * 0.45, low], [h, top]] as const) { p.push(at.x + Math.cos(a) * R, at.y + y, at.z + Math.sin(a) * R); c.push(q.r, q.g, q.b); } if (i) { const b = i * 3; for (const j of [0, 1]) ix.push(b - 3 + j, b + j, b - 2 + j, b - 2 + j, b + j, b + 1 + j); } }
    const e = new THREE.BufferGeometry(); e.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); e.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); e.setIndex(ix); const m = new THREE.Mesh(e, new THREE.MeshBasicMaterial({ vertexColors: true, fog: false, side: THREE.DoubleSide })); m.userData.air = true; (m.material as THREE.Material).userData.air = true; m.renderOrder = -3 + row * -1; g.add(m); });
  return g;
}
