import * as THREE from 'three';
import { seeded } from './cine';
import { airshipGeo, box, cyl, gunGeo, join, part, solid, towerGeo } from './geo';
import { gable, groundMat } from './fields';
import { groundY } from './stage';
import type { Site } from './worldsave';

/** the home's plot (home.ts, thread "Live, drive and fly in Veyra"): kept clear of houses */
export const HOME = { x: -60, z: 262, x0: -88, x1: -34, z0: 236, z1: 306 };
/* Your town behind the glass bridge: the ground (hC) and every building, shared by the city page, the Firefight and the home. */
// ---------- the ground behind the bridge: a narrow pass opening into a wide basin ----------
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), ss = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const hs = (x: number, y: number) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
const vn = (x: number, y: number) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g); return (hs(i, j) * (1 - u) + hs(i + 1, j) * u) * (1 - v) + (hs(i, j + 1) * (1 - u) + hs(i + 1, j + 1) * u) * v; };
const fb = (x: number, y: number) => { let a = 0.5, s = 0; for (let i = 0; i < 4; i++) { s += a * vn(x, y); x = x * 2.03 + 17; y = y * 2.03 + 5; a *= 0.5; } return s; };
const basin = (x: number, z: number) => { const w = 150 + 40 * fb(z * 0.01, 3), d = Math.abs(x) - w; return (fb(x * 0.02, z * 0.02) - 0.5) * 3 + ss(-20, 120, d) * (35 + 45 * fb(x * 0.01 + 5, z * 0.012)) + ss(380, 560, z) * 90 * fb(x * 0.012, 7); };
export const hC = (x: number, z: number) => { const k = ss(38, 70, z), flat = Math.max(0, 1 - Math.max(0, Math.abs(x) - 150) / 40); return groundY(x, Math.min(z, 40)) * (1 - k) + (basin(x, z) * (1 - flat * 0.85)) * k; };
export function ground(tl: THREE.TextureLoader) {
  const nx = 150, nz = 150, P: number[] = [], U: number[] = [], C: number[] = [], I: number[] = [];
  for (let j = 0; j <= nz; j++) { const t = j / nz, z = 36 + 620 * Math.pow(t, 1.5); for (let i = 0; i <= nx; i++) { const s = i / nx * 2 - 1, x = Math.sign(s) * (Math.abs(s) * 120 + Math.pow(Math.abs(s), 3) * 380); const y = hC(x, z); P.push(x, y, z); U.push(x / 9, z / 9); const town = 1 - ss(60, 200, Math.hypot(x * 0.8, z - 170)); const k = 0.75 + 0.5 * fb(x * 0.05, z * 0.05) - town * 0.25; C.push(k, k * 0.97, k * 0.92); } }
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1; I.push(a, c, b, b, c, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); g.computeVertexNormals();
  const m = groundMat(tl);
  const mesh = new THREE.Mesh(g, m); mesh.receiveShadow = true; return mesh;
}

// ---------- what gets built ----------
export const BRICK = solid({ rough: 0.9, metal: 0, brick: 0.22, wear: 0.7, emit: new THREE.Color(3.4, 1.9, 0.8) }), STEELM = solid({ rough: 0.45, metal: 0.7, wear: 0.4, panel: 1.6, emit: new THREE.Color(4, 2.1, 0.8) }), STONE = solid({ rough: 0.95, metal: 0, brick: 2.6, wear: 0.9 });
type G = THREE.BufferGeometry;
export const on = (x: number, z: number) => hC(x, z);
/** a town house: plaster or brick, a pitched roof with eaves, sills, a door, sometimes a wing and a timber frame */
function house(g: G[], x: number, z: number, w: number, d: number, h: number, yaw: number, R: () => number) {
  const y = on(x, z) - 0.4, r = R(), wall = new THREE.Color(r < 0.4 ? 0xb9a88c : r < 0.7 ? 0x8a6a58 : 0x9c9384).multiplyScalar(0.8 + R() * 0.3), roof = new THREE.Color(R() < 0.62 ? 0x6b4536 : 0x4a4d52).multiplyScalar(0.75 + R() * 0.4), wood = 0x3a2a1e, cs = Math.cos(yaw), sn = Math.sin(yaw), P = (a: number, b: number, e: number): [number, number, number] => [x + a * cs + e * sn, y + b, z - a * sn + e * cs], rh = d * (0.42 + R() * 0.18), rot: [number, number, number] = [0, yaw, 0];
  g.push(part(box(w, h, d), wall, { p: P(0, h / 2, 0), r: rot }), part(gable(w, rh, d), roof, { p: P(0, h, 0), r: rot }), part(box(w + 0.25, 0.7, d + 0.25), 0x5d564c, { p: P(0, 0.35, 0), r: rot }));
  if (R() < 0.4) { const ww = w * 0.45, wd = d * 0.6, wh = h * 0.7; g.push(part(box(ww, wh, wd), wall, { p: P(w * 0.2, wh / 2, d / 2 + wd / 2 - 0.1), r: rot }), part(gable(wd, wd * 0.3, ww, 0.3), roof, { p: P(w * 0.2, wh, d / 2 + wd / 2 - 0.1), r: [0, yaw + Math.PI / 2, 0] })); }
  const n = Math.max(1, Math.floor(w / 2.6)), fl = Math.max(1, Math.floor(h / 3)), timber = r < 0.4;
  for (let f = 0; f < fl; f++) for (const sd of [-1, 1]) { const Z = sd * (d / 2 + 0.05), ry = yaw + (sd < 0 ? Math.PI : 0); if (timber) g.push(part(box(w + 0.1, 0.2, 0.12), wood, { p: P(0, 0.75 + f * 3, Z), r: rot }));
    for (let i = 0; i < n; i++) { const a = ((i + 0.5) / n - 0.5) * w, lit = R() < 0.4; if (f === 0 && sd > 0 && i === (n >> 1)) { g.push(part(box(1.1, 2.1, 0.14), wood, { p: P(a, 1.5, Z), r: rot })); continue; } g.push(part(box(1.15, 1.5, 0.1), timber ? wood : 0xcabfa8, { p: P(a, 2.2 + f * 3, Z), r: rot }), part(new THREE.PlaneGeometry(0.85, 1.2), lit ? 0xffc27a : 0x151a22, { p: P(a, 2.2 + f * 3, Z + sd * 0.07), r: [0, ry, 0], emit: lit ? 0.35 + R() * 0.5 : 0 })); } }
  const cx = w * (R() < 0.5 ? 0.3 : -0.3); g.push(part(box(0.8, rh * 0.75 + 1.2, 0.8), 0x6a4a3a, { p: P(cx, h + rh * 0.62 + 0.4, d * 0.12), r: rot }), part(box(1.0, 0.2, 1.0), 0x3a322c, { p: P(cx, h + rh + 1.0, d * 0.12), r: rot }));
}
/** the town's clock: a stone tower with corner piers, an open belfry and a slate spire */
function clockTower(g: G[], st: G[], x: number, y: number, z: number) {
  st.push(part(box(8.4, 23, 8.4), 0x8d8272, { p: [x, y + 11.5, z] }), part(box(10, 2.4, 10), 0x6f665a, { p: [x, y + 1.2, z] })); for (const h of [9, 16, 23]) st.push(part(box(9.6, 0.6, 9.6), 0xa29784, { p: [x, y + h, z] }));
  for (const a of [-1, 1]) for (const b of [-1, 1]) st.push(part(box(1.5, 28, 1.5), 0x988c7a, { p: [x + a * 4, y + 14, z + b * 4] }), part(new THREE.ConeGeometry(1.1, 3.4, 4), 0x343a42, { p: [x + a * 4, y + 29.7, z + b * 4], r: [0, Math.PI / 4, 0] }));
  st.push(part(box(9.8, 0.7, 9.8), 0xa29784, { p: [x, y + 27.8, z] })); g.push(part(cyl(1.5, 2.1, 2.2, 10), 0x8a6a34, { p: [x, y + 25.6, z] }), part(new THREE.ConeGeometry(5.6, 14, 4), 0x39414b, { p: [x, y + 35, z], r: [0, Math.PI / 4, 0] }), part(cyl(0.09, 0.14, 4, 5), 0xb08a40, { p: [x, y + 43.5, z] }));
  for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2, s = Math.sin(a), c = Math.cos(a), at = (u: number, v: number, w: number): [number, number, number] => [x + s * w + c * u, y + v, z + c * w - s * u], r: [number, number, number] = [0, a, 0];
    g.push(part(new THREE.CircleGeometry(2.5, 24), 0x2a2622, { p: at(0, 19.6, 4.26), r }), part(new THREE.CircleGeometry(2.15, 24), 0xffe0a8, { p: at(0, 19.6, 4.32), r, emit: 0.8 }), part(new THREE.PlaneGeometry(0.2, 1.7), 0x1a1614, { p: at(0, 20.3, 4.38), r }), part(new THREE.PlaneGeometry(1.2, 0.24), 0x1a1614, { p: at(0.5, 19.6, 4.38), r }), part(new THREE.PlaneGeometry(1, 3), 0x171a20, { p: at(0, 12.4, 4.26), r }), part(new THREE.PlaneGeometry(1, 3), 0x171a20, { p: at(0, 5.6, 4.26), r })); }
}
export function build(k: Site): THREE.Object3D {
  const o = new THREE.Group(), R = seeded(k.length * 31 + 7), g: G[] = [], st: G[] = [];
  const mesh = (gs: G[], m: THREE.Material) => { if (!gs.length) return; const me = new THREE.Mesh(join(gs), m); me.castShadow = me.receiveShadow = true; o.add(me); };
  if (k === 'town') { for (let i = 0; i < 95; i++) { const a = R() * Math.PI * 2, r = 14 + Math.pow(R(), 0.8) * 78, x = Math.cos(a) * r * 1.25, z = 170 + Math.sin(a) * r; if (Math.abs(x) < 9 || (x > -92 && x < -30 && z > 232 && z < 310)) continue; house(g, x, z, 6 + R() * 6, 6 + R() * 5, 4 + R() * R() * 9, Math.round(a / (Math.PI / 2)) * Math.PI / 2 + (R() - 0.5) * 0.15, R); }
    const y = on(-24, 168); clockTower(g, st, -24, y, 168); mesh(g, BRICK); mesh(st, STONE); }
  if (k === 'wall') { for (let x = -46; x <= 46; x += 4) { if (Math.abs(x) < 6) continue; const y = on(x, 64); st.push(part(box(4.2, 9, 4), 0x6f675e, { p: [x, y + 3.5, 64] }), part(box(1.6, 1.4, 4.2), 0x6f675e, { p: [x - 1, y + 8.7, 64] })); } for (const s of [-1, 1]) { const y = on(s * 8, 64); st.push(part(box(6, 15, 6), 0x6a6259, { p: [s * 8, y + 6.5, 64] })); } mesh(st, STONE); }
  if (k === 'rail' || k === 'armoured') { if (k === 'rail') { for (let z = 30; z < 470; z += 6) for (const s of [-1.45, 1.45]) g.push(part(box(0.17, 0.2, 6.05), 0xb4b8bb, { p: [s, on(0, z) + 0.45, z + 3] })); for (let z = 30; z < 470; z += 1.2) st.push(part(box(3.9, 0.22, 0.42), 0x2b221b, { p: [0, on(0, z) + 0.25, z] }));
      const y = on(16, 230); g.push(part(box(6.6, 0.3, 70), 0x3a3634, { p: [12.6, y + 10, 230], r: [0, 0, 0.3] }), part(box(6.6, 0.3, 70), 0x46403c, { p: [18.6, y + 10, 230], r: [0, 0, -0.3] }), part(box(1.6, 0.8, 66), 0x8a949c, { p: [15.6, y + 11, 230] }), ...Array.from({ length: 8 }, (_, i) => part(box(12.4, 0.35, 0.35), 0x24282c, { p: [15.6, y + 9, 198 + i * 9] })), part(box(10, 1.4, 70), 0x5a4a3c, { p: [9, y + 0.7, 230] })); for (let i = 0; i < 8; i++) for (const s of [9.5, 21.5]) g.push(part(box(0.5, 9, 0.5), 0x24282c, { p: [s, y + 4.5, 198 + i * 9] })); mesh(g, STEELM); mesh(st, STONE); }
    else { const y = on(-16, 300); g.push(part(box(16, 12, 48), 0x3a3f44, { p: [-16, y + 6, 300] }), part(cyl(8, 8, 48, 12, true), 0x2c3034, { p: [-16, y + 12, 300], r: [Math.PI / 2, 0, 0], s: [1, 1, 0.5] }), part(new THREE.PlaneGeometry(10, 9), 0xffb060, { p: [-16, y + 5, 324.1], emit: 1.6 })); mesh(g, STEELM); } }
  if (k === 'foundry') { const x = -112, z = 150, y = on(x, z); g.push(part(box(54, 16, 26), 0x4a3c34, { p: [x, y + 8, z] }), part(box(55, 0.8, 27), 0x6a5a4c, { p: [x, y + 16.2, z] }), part(box(55, 1.4, 27), 0x3a302a, { p: [x, y + 0.7, z] }));
    // a saw-tooth roof with lit north lights, brick piers between tall windows
    for (let i = 0; i < 9; i++) { const rx = x - 24 + i * 6; g.push(part(box(6.3, 0.35, 26.6), i % 2 ? 0x3b3a3c : 0x444246, { p: [rx + 0.3, y + 18.3, z], r: [0, 0, 0.6] }), part(box(0.3, 3.4, 26.4), 0x4a3c34, { p: [rx + 2.8, y + 18.2, z] }), part(new THREE.PlaneGeometry(24, 1.9), 0xffb060, { p: [rx + 2.98, y + 18.6, z], r: [0, Math.PI / 2, 0], emit: 0.7 })); }
    for (let i = 0; i <= 10; i++) g.push(part(box(1, 16, 0.8), 0x5c4a3e, { p: [x - 26.5 + i * 5.3, y + 8, z + 13.2] })); for (let i = 0; i < 10; i++) g.push(part(new THREE.PlaneGeometry(2.6, 5), i % 3 ? 0xffb060 : 0x1a1c20, { p: [x - 23.85 + i * 5.3, y + 11, z + 13.06], emit: i % 3 ? 0.6 : 0 }), part(box(3, 0.3, 0.4), 0x7a6a5a, { p: [x - 23.85 + i * 5.3, y + 8.3, z + 13.1] }));
    for (let i = 0; i < 3; i++) g.push(part(cyl(1.8, 2.6, 38, 10), 0x5a4436, { p: [x - 16 + i * 16, y + 19, z - 8] }), part(cyl(2.0, 2.0, 1.2, 10), 0x2a2522, { p: [x - 16 + i * 16, y + 38, z - 8] }));
    for (let i = 0; i < 5; i++) g.push(part(new THREE.PlaneGeometry(4.5, 6), 0xff7a2a, { p: [x - 20 + i * 10, y + 3.2, z + 13.05], emit: 5 })); mesh(g, BRICK); const gu: G[] = []; for (let i = 0; i < 8; i++) { const gx = x - 22 + (i % 4) * 8, gz = z + 22 + Math.floor(i / 4) * 8; gu.push(gunGeo().translate(gx, on(gx, gz), gz)); } mesh(gu, STEELM); }
  if (k === 'airfield' || k === 'jets2') { const x = 128; if (k === 'airfield') { for (let z = 150; z < 400; z += 10) g.push(part(box(20, 0.3, 10.2), 0x24272b, { p: [x, on(x, z) + 0.2, z] }), part(box(0.6, 0.05, 4), 0xc8c0b0, { p: [x, on(x, z) + 0.37, z], emit: 0.15 })); for (let z = 150; z < 400; z += 18) for (const s of [-1, 1]) g.push(part(box(0.6, 0.4, 0.6), 0xffd080, { p: [x + s * 10.6, on(x, z) + 0.4, z], emit: 6 }));
      for (const hz of [170, 210]) { const hx = x - 34, hy = on(hx, hz); g.push(part(cyl(14, 14, 30, 16, true), 0x50555a, { p: [hx, hy, hz], r: [0, 0, Math.PI / 2], s: [1, 1, 1] }), part(new THREE.CircleGeometry(14, 16, 0, Math.PI), 0x3a3f44, { p: [hx + 15, hy, hz], r: [0, Math.PI / 2, 0] })); } mesh(g, STEELM); }
    else { const hx = x + 36, hz = 260, hy = on(hx, hz); g.push(part(cyl(18, 18, 40, 16, true), 0x4a4f55, { p: [hx, hy, hz], r: [0, 0, Math.PI / 2] }), part(new THREE.CircleGeometry(18, 16, 0, Math.PI), 0x34393f, { p: [hx - 20.1, hy, hz], r: [0, -Math.PI / 2, 0] }), part(new THREE.PlaneGeometry(30, 14), 0xffc070, { p: [hx - 20.2, hy + 7, hz], r: [0, -Math.PI / 2, 0], emit: 0.9 })); mesh(g, STEELM); } }
  if (k === 'barracks') { const x = 74, z = 268, y = on(x, z); g.push(part(box(64, 0.25, 44), 0x6a5a44, { p: [x, y + 0.1, z] })); for (const s of [-1, 1]) { g.push(part(box(64, 7, 10), 0x6a5a4a, { p: [x, y + 3.5, z + s * 30] }), part(box(65, 1.5, 11), 0x2c3034, { p: [x, y + 7.6, z + s * 30] })); for (let i = 0; i < 14; i++) g.push(part(new THREE.PlaneGeometry(1, 1.4), 0xffc27a, { p: [x - 30 + i * 4.6, y + 3.6, z + s * 30 - s * 5.05], r: [0, s > 0 ? Math.PI : 0, 0], emit: i % 3 ? 0.5 : 0 })); } g.push(part(cyl(0.2, 0.2, 18, 6), 0x2a2522, { p: [x - 34, y + 9, z] })); mesh(g, BRICK); }
  if (k === 'mast') { const x = -84, z = 330, y = on(x, z); for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2; g.push(part(box(0.7, 56, 0.7), 0x30353a, { p: [x + Math.cos(a) * 2.6, y + 28, z + Math.sin(a) * 2.6] })); } for (let h = 4; h < 56; h += 6) g.push(part(box(6, 0.4, 6), 0x30353a, { p: [x, y + h, z] })); g.push(part(cyl(1.2, 1.2, 2, 8), 0xffd080, { p: [x, y + 57, z], emit: 2 })); mesh(g, STEELM);
    const a = new THREE.Mesh(airshipGeo(), solid({ rough: 0.6, metal: 0.4, wear: 0.4, panel: 2.2 })); a.position.set(x + 46, y + 70, z); a.rotation.y = 0.3; a.castShadow = true; o.add(a); }
  if (k === 'watch') { const t = new THREE.Mesh(towerGeo(64, 12, 3), solid({ rough: 0.55, metal: 0.3, wear: 0.5, emit: new THREE.Color(3.2, 1.8, 0.8) })); t.position.set(44, on(44, 96), 96); t.castShadow = true; o.add(t); }
  if (k === 'battery') { for (let x = -40; x <= 40; x += 10) { if (Math.abs(x) < 9) continue; g.push(gunGeo().translate(x, on(x, 64) + 9.4, 63).rotateY(0)); } mesh(g, STEELM); }
  return o;
}
/** where the camera goes to watch a site rise, and what it looks at */
export const LOOK: Record<Site, [THREE.Vector3, THREE.Vector3]> = {
  town: [V(-90, 120, 330), V(0, 8, 160)], wall: [V(-50, 50, 140), V(0, 6, 64)], rail: [V(70, 60, 330), V(0, 4, 210)], foundry: [V(-40, 55, 230), V(-112, 12, 150)], airfield: [V(60, 70, 420), V(128, 4, 260)],
  barracks: [V(10, 55, 350), V(74, 4, 268)], mast: [V(-10, 70, 420), V(-70, 50, 330)], watch: [V(90, 50, 170), V(44, 30, 96)], armoured: [V(30, 40, 370), V(-16, 8, 300)], battery: [V(-30, 30, 120), V(0, 10, 64)], jets2: [V(220, 60, 340), V(164, 8, 260)],
};
export const WIDE: [THREE.Vector3, THREE.Vector3] = [V(-170, 175, 520), V(10, 0, 150)];

