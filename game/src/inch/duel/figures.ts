// Plain grey stand-ins. Every thing has its real size, so the real models can take their place one by one.
import * as T from 'three';
const mat = (c: number) => new T.MeshStandardMaterial({ color: c, roughness: 0.85 });
const M = { a: mat(0xb9b9b4), b: mat(0x8e8f8c), c: mat(0x6d6f70), d: mat(0xd8d7d0), e: mat(0x4c4f52) };
const box = (g: T.Group, m: T.Material, w: number, h: number, d: number, x = 0, y = 0, z = 0, rz = 0) => { const q = new T.Mesh(new T.BoxGeometry(w, h, d), m); q.position.set(x, y, z); q.rotation.z = rz; q.castShadow = true; g.add(q); return q; };
const cyl = (g: T.Group, m: T.Material, r1: number, r2: number, h: number, x = 0, y = 0, z = 0) => { const q = new T.Mesh(new T.CylinderGeometry(r1, r2, h, 18), m); q.position.set(x, y, z); q.castShadow = true; g.add(q); return q; };
/** origin = middle of the thing's underside */
export function thing(id: string): T.Group { const g = new T.Group();
  const ball = (r: number, m: T.Material) => { const q = new T.Mesh(new T.SphereGeometry(r, 20, 14), m); q.position.y = r; q.castShadow = true; g.add(q); };
  switch (id) {
    case 'ball': ball(0.17, M.d); break;
    case 'bucket': cyl(g, M.b, 0.23, 0.16, 0.38, 0, 0.19); cyl(g, M.e, 0.2, 0.2, 0.01, 0, 0.385); break;
    case 'door': box(g, M.a, 0.95, 1.7, 0.07, 0, 0.85); box(g, M.b, 0.7, 0.6, 0.09, 0, 1.25); box(g, M.b, 0.7, 0.6, 0.09, 0, 0.45); break;
    case 'cart': box(g, M.a, 1.7, 0.12, 0.8, 0, 0.55); box(g, M.b, 1.7, 0.35, 0.06, 0, 0.78, 0.38); box(g, M.b, 1.7, 0.35, 0.06, 0, 0.78, -0.38); for (const x of [-0.5, 0.5]) for (const z of [-0.47, 0.47]) { const w = cyl(g, M.e, 0.32, 0.32, 0.07, x, 0.32, z); w.rotation.x = Math.PI / 2; } break;
    case 'net': for (let i = -3; i <= 3; i++) { box(g, M.d, 0.025, 0.9, 0.025, i * 0.14, 0.45); box(g, M.d, 0.86, 0.025, 0.025, 0, 0.45 + i * 0.14); } break;
    case 'smoke': cyl(g, M.e, 0.16, 0.2, 0.26, 0, 0.13); cyl(g, M.d, 0.06, 0.1, 0.12, 0, 0.32); break;
    case 'bell': cyl(g, M.d, 0.09, 0.27, 0.36, 0, 0.2); cyl(g, M.e, 0.05, 0.05, 0.1, 0, 0.43); break;
    case 'ladder': for (const x of [-0.22, 0.22]) box(g, M.a, 0.06, 1.9, 0.06, x, 0.95); for (let i = 0; i < 6; i++) box(g, M.b, 0.44, 0.05, 0.05, 0, 0.25 + i * 0.28); break;
    case 'snowball': ball(0.13, M.d); break;
    case 'spoon': box(g, M.d, 0.05, 0.4, 0.03, 0, 0.2); { const q = new T.Mesh(new T.SphereGeometry(0.09, 12, 8), M.d); q.position.y = 0.45; g.add(q); } break;
    case 'slipper': box(g, M.b, 0.17, 0.05, 0.42, 0, 0.025); box(g, M.a, 0.17, 0.09, 0.2, 0, 0.09, -0.1); break;
    case 'roll': { const q = new T.Mesh(new T.SphereGeometry(0.17, 16, 10), M.a); q.scale.set(1.2, 0.7, 0.9); q.position.y = 0.12; q.castShadow = true; g.add(q); } break;
    case 'button': { const q = cyl(g, M.d, 0.15, 0.15, 0.05, 0, 0.15); q.rotation.x = Math.PI / 2; } break;
    case 'card': box(g, M.d, 0.26, 0.38, 0.012, 0, 0.19); break;
    case 'bowl': cyl(g, M.a, 0.24, 0.12, 0.16, 0, 0.08); cyl(g, M.e, 0.21, 0.21, 0.01, 0, 0.155); break;
  } return g; }
export interface Fig { g: T.Group; pose(up: [number, number], tired: [number, number], walk: number, tied: boolean): void; hand(i: number): T.Vector3 }
/** a grey person, real height, arms with shoulder and elbow; `face` = +1 looks to -z (you), -1 looks to +z */
export function person(h: number, shade: number, face: 1 | -1, hands: number): Fig { const g = new T.Group(), m = mat(shade), skin = M.d, s = h / 1.75; const body = new T.Group(); body.scale.setScalar(s); body.rotation.y = face === 1 ? 0 : Math.PI; g.add(body);
  const cap = (r: number, l: number, mm: T.Material) => { const q = new T.Mesh(new T.CapsuleGeometry(r, l, 6, 12), mm); q.castShadow = true; return q; };
  const chest = cap(0.19, 0.34, m); chest.scale.set(1.12, 1, 0.72); chest.position.y = 1.16; body.add(chest); const hips = cap(0.16, 0.08, m); hips.scale.set(1.1, 1, 0.8); hips.position.y = 0.88; body.add(hips);
  const head = new T.Mesh(new T.SphereGeometry(0.115, 18, 14), skin); head.scale.set(0.88, 1.18, 1); head.position.y = 1.62; head.castShadow = true; body.add(head); const neck = cap(0.055, 0.06, skin); neck.position.y = 1.47; body.add(neck);
  const legs = [-1, 1].map((x) => { const p = new T.Group(); p.position.set(x * 0.1, 0.88, 0); const a = cap(0.075, 0.68, M.c); a.position.y = -0.42; p.add(a); const f = new T.Mesh(new T.BoxGeometry(0.1, 0.07, 0.26), M.e); f.position.set(0, -0.845, -0.06); p.add(f); body.add(p); return p; });
  const arms = [-1, 1].map((x) => { const sh = new T.Group(); sh.position.set(x * 0.25, 1.38, 0); const u = cap(0.05, 0.22, m); u.position.y = -0.15; sh.add(u); const el = new T.Group(); el.position.y = -0.3; sh.add(el); const lo = cap(0.042, 0.18, m); lo.position.y = -0.12; el.add(lo); const ha = new T.Group(); ha.position.y = -0.29; el.add(ha); const pa = new T.Mesh(new T.BoxGeometry(0.085, 0.1, 0.03), skin); ha.add(pa); for (let i = 0; i < 4; i++) { const f = new T.Mesh(new T.CapsuleGeometry(0.0095, 0.06, 3, 6), skin); f.position.set(-0.031 + i * 0.021, -0.085, 0); ha.add(f); } const th = new T.Mesh(new T.CapsuleGeometry(0.011, 0.045, 3, 6), skin); th.position.set(-x * 0.055, -0.02, 0); th.rotation.z = -x * 0.6; ha.add(th); body.add(sh); return { sh, el, ha }; });
  const cur = [0, 0]; let ph = 0;
  return { g, pose(up, tired, walk, tied) { ph += walk * 0.35; for (const i of [0, 1]) { const on = i < hands || hands === 2; cur[i] += ((on ? up[i] : 0) - cur[i]) * 0.3; const a = arms[i]; a.sh.rotation.x = 0.12 + cur[i] * 1.35 - tired[i] * 0.1; a.sh.rotation.z = (i ? 1 : -1) * (0.09 + cur[i] * 0.12); a.el.rotation.x = 0.25 + cur[i] * 0.45; legs[i].rotation.x = Math.sin(ph + i * Math.PI) * Math.min(0.55, walk * 9); } if (hands === 1) { arms[1].sh.rotation.x = -0.35; arms[1].el.rotation.x = 0.2; arms[1].sh.rotation.z = -0.25; } body.rotation.x = tied ? 0.06 * face : 0; }, hand(i) { const v = new T.Vector3(); arms[i].ha.getWorldPosition(v); return v; } }; }
