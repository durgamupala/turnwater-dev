import * as THREE from 'three';
import type { Design } from './inventions';
import { matFor } from './inventions';

// The engine's designs are voxel studies: which materials, how much, how big, how tall. Seen raw they read as noise,
// so each kind of invention is shown as the crafted object those numbers describe: the same size, the same timber or
// stone, the same proportions and heft. The numbers are the engine's; the craft is how Ama's hands would make them.
type Stats = { w: number; d: number; h: number; fill: number; main: string; second: string; layers: number[] };
function stats(d: Design): Stats {
  const c = d.cell_m || 0.05; const [nx, ny, nz] = d.shape;
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9; const count = new Map<string, number>();
  const layers = new Array(nz).fill(0);
  for (const [x, y, z, m] of d.cells) {
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); z0 = Math.min(z0, z); z1 = Math.max(z1, z);
    count.set(m, (count.get(m) || 0) + 1); layers[z]++;
  }
  const sorted = [...count.entries()].sort((a, b) => b[1] - a[1]);
  return { w: (x1 - x0 + 1) * c, d: (y1 - y0 + 1) * c, h: (z1 - z0 + 1) * c, fill: d.cells.length / (nx * ny * nz), main: sorted[0]?.[0] || 'oak', second: sorted[1]?.[0] || sorted[0]?.[0] || 'pine', layers };
}
const shade = (m: THREE.Mesh) => { m.castShadow = m.receiveShadow = true; return m; };

/** A carved vessel: a lathe profile as wide and tall as the design, walls as thick as its fill. */
function vessel(s: Stats, k: number) {
  const r = Math.max(s.w, s.d) * 0.5 * k, h = s.h * k, wall = Math.max(0.04, Math.min(0.25, s.fill)) * r * 0.6;
  const pts: THREE.Vector2[] = [];
  const prof = (t: number) => r * (0.55 + 0.5 * Math.sin(Math.PI * (0.15 + 0.7 * t))) * (t > 0.86 ? 0.92 : 1);
  for (let i = 0; i <= 16; i++) { const t = i / 16; pts.push(new THREE.Vector2(prof(t), t * h)); }
  pts.push(new THREE.Vector2(prof(1) * 1.04, h)); // lip
  for (let i = 16; i >= 1; i--) { const t = i / 16; pts.push(new THREE.Vector2(Math.max(0.01, prof(t) - wall), Math.max(wall, t * h))); }
  pts.push(new THREE.Vector2(0.001, wall));
  const g = new THREE.Group(); g.add(shade(new THREE.Mesh(new THREE.LatheGeometry(pts, 40), matFor(s.main))));
  // a band of the second material round the shoulder
  const band = new THREE.Mesh(new THREE.TorusGeometry(prof(0.62) + 0.004 * k, Math.max(0.006, h * 0.03), 8, 40).rotateX(Math.PI / 2), matFor(s.second)); band.position.y = h * 0.62; g.add(shade(band));
  return g;
}

/** A load roller: logs as long as the design is wide, under a plank sled of the second material. */
function roller(s: Stats, k: number) {
  const g = new THREE.Group(); const L = Math.max(s.w, s.d) * k, rad = Math.max(0.03, s.h * 0.22) * k, n = s.fill > 0.3 ? 3 : 2;
  for (let i = 0; i < n; i++) {
    const log = new THREE.Mesh(new THREE.CylinderGeometry(rad, rad * 1.04, L, 20).rotateZ(Math.PI / 2), matFor(s.main));
    log.position.set(0, rad, (i - (n - 1) / 2) * rad * 2.6); g.add(shade(log));
  }
  const sled = new THREE.Mesh(new THREE.BoxGeometry(L * 0.8, rad * 0.5, rad * 2.6 * n), matFor(s.second)); sled.position.y = rad * 2.25; g.add(shade(sled));
  // the load it was made for: a stone on the sled
  const stone = new THREE.Mesh(new THREE.DodecahedronGeometry(rad * 1.3, 1), matFor('granite')); stone.position.y = rad * 2.5 + rad * 1.1; stone.scale.set(1.3, 0.8, 1); g.add(shade(stone));
  return g;
}

/** A watch tower: four lashed legs to the design's height, a brace wherever the design was densest, a platform on top. */
function tower(s: Stats, k: number) {
  const g = new THREE.Group(); const H = s.h * k, base = Math.max(s.w, s.d) * 0.5 * k, top = base * 0.45, legR = Math.max(0.05, H * 0.012);
  const leg = (sx: number, sz: number) => {
    const a = new THREE.Vector3(sx * base, 0, sz * base), b = new THREE.Vector3(sx * top, H, sz * top);
    const m = new THREE.Mesh(new THREE.CylinderGeometry(legR * 0.8, legR, a.distanceTo(b), 10), matFor(s.main));
    m.position.copy(a).add(b).multiplyScalar(0.5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize()); g.add(shade(m));
  };
  leg(1, 1); leg(-1, 1); leg(1, -1); leg(-1, -1);
  // braces at the design's densest layers
  const idx = s.layers.map((v, i) => [v, i]).filter(([v]) => v > 0).sort((a, b) => b[0] - a[0]).slice(0, 6).map(([, i]) => i);
  const nz = s.layers.length;
  for (const i of idx) {
    const t = i / Math.max(1, nz - 1); if (t < 0.08 || t > 0.95) continue; const y = t * H, w = base + (top - base) * t;
    for (const [ax, az, rot] of [[0, 1, 0], [0, -1, 0], [1, 0, Math.PI / 2], [-1, 0, Math.PI / 2]] as const) {
      const b = new THREE.Mesh(new THREE.CylinderGeometry(legR * 0.6, legR * 0.6, w * 2, 8).rotateZ(Math.PI / 2), matFor(s.second));
      b.position.set(ax * w, y, az * w); b.rotation.y = rot; g.add(shade(b));
    }
  }
  const deck = new THREE.Mesh(new THREE.BoxGeometry(top * 2.6, legR * 2, top * 2.6), matFor(s.second)); deck.position.y = H; g.add(shade(deck));
  return g;
}

export function craftedForm(need: string, d: Design, scale = 1) {
  const s = stats(d);
  const g = need === 'vessel' ? vessel(s, scale) : need === 'roller' ? roller(s, scale) : tower(s, scale);
  return g;
}
