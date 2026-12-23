import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { hookAir } from './cine';
import { papered } from './cosy';
import { indoor, IN, WALL_X, type Pane } from './indoor';
import { scan } from './place';

/* The house itself: brick outside, plaster inside, sash windows, two doors on hinges, a slate roof. House frame: +z north (the kitchen
   window and the hills), -z south (the front door and the lane). Floor at y = 0. */
type G = THREE.BufferGeometry; type V3 = [number, number, number];
export const OUT = { x: 6, z: 4.5 }, H = IN.h, DOOR = { x: -1.2, w: 1.0, h: 2.1 }, ARCH = { z: 0.55, w: 0.95, h: 2.08 };
interface Hole { c: number; w: number; y0: number; y1: number }
const WIN = { kitchen: { c: -2.2, w: 1.9, y0: 1.12, y1: 2.32 }, bedN: { c: 3.7, w: 1.3, y0: 1.25, y1: 2.3 }, living: { c: -3.75, w: 1.6, y0: 0.8, y1: 2.3 }, bedS: { c: 3.7, w: 1.7, y0: 0.8, y1: 2.3 }, south: { c: 0.45, w: 1.66, y0: 0.9, y1: 2.42 }, west: { c: 1.35, w: 1.5, y0: 0.95, y1: 2.3 } } satisfies Record<string, Hole>;
export const PANES: Pane[] = [
  { p: [WIN.kitchen.c, 1.72, IN.z1], n: [0, 0, -1], w: 1.8, h: 1.1 }, { p: [WIN.bedN.c, 1.78, IN.z1], n: [0, 0, -1], w: 1.2, h: 0.95 }, { p: [WIN.living.c, 1.55, IN.z0], n: [0, 0, 1], w: 1.5, h: 1.4 },
  { p: [WIN.bedS.c, 1.55, IN.z0], n: [0, 0, 1], w: 1.6, h: 1.4 }, { p: [IN.x0, 1.62, WIN.west.c], n: [1, 0, 0], w: 1.4, h: 1.25 }, { p: [DOOR.x, 1.05, IN.z0], n: [0, 0, 1], w: 0.01, h: 0.01 }, { p: [WIN.south.c, 1.66, IN.z0], n: [0, 0, 1], w: 1.56, h: 1.42 },
];
/** a box whose texture runs at true size on every face */
function bx(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, s = 1): G { const g = new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0); g.translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); return uv(g, s); }
function uv(g: G, s = 1): G { const p = g.getAttribute('position'), n = g.getAttribute('normal'), u = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) { const a = Math.abs(n.getX(i)), b = Math.abs(n.getY(i)), c = Math.abs(n.getZ(i)); u[i * 2] = (a > b && a > c ? p.getZ(i) : p.getX(i)) / s; u[i * 2 + 1] = (b > a && b > c ? p.getZ(i) : p.getY(i)) / s; } g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); return g; }
/** a wall with holes, along x or z, cut into plain boxes */
function wall(out: G[], along: 'x' | 'z', a0: number, a1: number, t0: number, t1: number, top: number, holes: Hole[], s: number, y0 = 0) {
  const put = (a: number, b: number, c: number, d: number) => { if (b - a > 1e-3 && d - c > 1e-3) out.push(along === 'x' ? bx(a, b, c, d, t0, t1, s) : bx(t0, t1, c, d, a, b, s)); }; let at = a0;
  for (const h of [...holes].sort((p, q) => p.c - q.c)) { put(at, h.c - h.w / 2, y0, top); put(h.c - h.w / 2, h.c + h.w / 2, y0, h.y0); put(h.c - h.w / 2, h.c + h.w / 2, h.y1, top); at = h.c + h.w / 2; } put(at, a1, y0, top);
}
export interface House { root: THREE.Group; doors: { front: THREE.Group; bed: THREE.Group }; curtains: THREE.Mesh[]; glass: THREE.Mesh[] }
export function house(tl: THREE.TextureLoader): House {
  const root = new THREE.Group(), T = (f: string, srgb = true) => scan(tl, 'next/home/' + f, srgb), std = (o: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial(o);
  const add = (gs: G[], m: THREE.Material, cast = true) => { const me = new THREE.Mesh(mergeGeometries(gs.map((g) => { const q = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(q.attributes)) if (!['position', 'normal', 'uv'].includes(k)) q.deleteAttribute(k); return q; }))!, m); me.castShadow = cast; me.receiveShadow = true; root.add(me); return me; };
  const D: Hole = { c: DOOR.x, w: DOOR.w, y0: 0, y1: DOOR.h };
  // brick outside
  const br: G[] = [], S = 1.5; wall(br, 'x', -OUT.x, OUT.x, OUT.z - 0.18, OUT.z, H + 0.25, [WIN.kitchen, WIN.bedN], S, -0.6); wall(br, 'x', -OUT.x, OUT.x, -OUT.z, -OUT.z + 0.18, H + 0.25, [WIN.living, WIN.south, WIN.bedS, { ...D, y0: -0.02 }], S, -0.6);
  wall(br, 'z', -OUT.z, OUT.z, -OUT.x, -OUT.x + 0.18, H + 0.25, [WIN.west], S, -0.6); wall(br, 'z', -OUT.z, OUT.z, OUT.x - 0.18, OUT.x, H + 0.25, [], S, -0.6);
  const RISE = 2.5, EAVE = H + 0.2; for (const s of [-1, 1]) { const sh = new THREE.Shape([new THREE.Vector2(-OUT.z, EAVE), new THREE.Vector2(OUT.z, EAVE), new THREE.Vector2(0, EAVE + RISE)]), g = new THREE.ExtrudeGeometry(sh, { depth: 0.18, bevelEnabled: false }); g.rotateY(-Math.PI / 2); g.translate(s > 0 ? OUT.x : -OUT.x + 0.18, 0, 0); br.push(uv(g, S)); }
  br.push(bx(-OUT.x - 0.28, -OUT.x + 0.29, -0.6, EAVE + RISE + 0.9, -2.85, -1.75, S), bx(-OUT.x + 0.29, -OUT.x + 0.62, 0.98, EAVE + RISE + 0.9, -2.85, -1.75, S), bx(-OUT.x - 0.36, -OUT.x + 0.70, EAVE + RISE + 0.72, EAVE + RISE + 0.9, -2.93, -1.67, S));
  const brick = hookM(grey(std({ map: T('brick_d'), normalMap: T('brick_n', false), roughness: 0.92, color: 0xc4bdb6 }), 0.42)); add(br, brick);
  // plaster inside, with a warmer bedroom
  const holesN = [WIN.kitchen, WIN.bedN], pl: G[] = [], pb: G[] = [], split = (o: G[], x0: number, x1: number) => { const f = (h: Hole) => h.c > x0 && h.c < x1; wall(o, 'x', x0, x1, IN.z1, OUT.z - 0.17, H, holesN.filter(f), 1.6); wall(o, 'x', x0, x1, -OUT.z + 0.17, IN.z0, H, [WIN.living, WIN.south, WIN.bedS, D].filter(f), 1.6); };
  split(pl, IN.x0, WALL_X); split(pb, WALL_X, IN.x1); wall(pl, 'z', IN.z0, IN.z1, -OUT.x + 0.17, IN.x0, H, [WIN.west], 1.6); wall(pb, 'z', IN.z0, IN.z1, IN.x1, OUT.x - 0.17, H, [], 1.6);
  const arch: Hole = { c: ARCH.z, w: ARCH.w, y0: 0, y1: ARCH.h }; wall(pl, 'z', IN.z0, IN.z1, WALL_X - 0.07, WALL_X, H, [arch], 1.6); wall(pb, 'z', IN.z0, IN.z1, WALL_X, WALL_X + 0.07, H, [arch], 1.6);
  const pd = T('plaster_d'), pn = T('plaster_n', false); add(pl, indoor(papered(std({ map: pd, normalMap: pn, roughness: 0.9 })))); add(pb, indoor(std({ map: pd, normalMap: pn, roughness: 0.95, color: 0xc9d6cf })));
  add([bx(IN.x0, IN.x1, H, H + 0.08, IN.z0, IN.z1, 1.6)], indoor(std({ map: pd, normalMap: pn, roughness: 0.97, color: 0xfff6ea })));
  // boards, tiles behind the stove
  const fl = T('floor_d'), fn = T('floor_n', false); add([bx(IN.x0, IN.x1, -0.05, 0, IN.z0, IN.z1, 2.1), bx(DOOR.x - DOOR.w / 2, DOOR.x + DOOR.w / 2, -0.05, 0, -OUT.z, IN.z0, 2.1)], indoor(grey(std({ map: fl, normalMap: fn, roughness: 0.5, color: 0xfff0dc }), 0.35, 1.9)), false);
  add([bx(-3.86, -1.12, 0.86, 1.12, IN.z1 - 0.012, IN.z1, 0.62), bx(-3.86, WIN.kitchen.c - WIN.kitchen.w / 2 - 0.07, 1.12, 1.56, IN.z1 - 0.012, IN.z1, 0.62)], indoor(std({ map: T('tile_d'), normalMap: T('tile_n', false), roughness: 0.18, color: 0xe9efe9 })), false);
  // painted wood: skirting, cornice, casings, sashes; beams
  const w: G[] = [], bm: G[] = [], ot: G[] = [], sill: G[] = []; const line = (x0: number, x1: number, skip?: Hole) => { for (const [z, d] of [[IN.z1, -1], [IN.z0, 1]]) { const a = Math.min(z, z + d * 0.018), b = Math.max(z, z + d * 0.018); if (skip && d > 0 && skip.c > x0 && skip.c < x1) w.push(bx(x0, skip.c - skip.w / 2 - 0.08, 0, 0.14, a, b), bx(skip.c + skip.w / 2 + 0.08, x1, 0, 0.14, a, b)); else w.push(bx(x0, x1, 0, 0.14, a, b)); w.push(bx(x0, x1, H - 0.07, H, Math.min(z, z + d * 0.06), Math.max(z, z + d * 0.06))); } };
  line(IN.x0, WALL_X - 0.07, D); line(WALL_X + 0.07, IN.x1);
  for (const [x, d] of [[IN.x0, 1], [WALL_X - 0.07, -1], [WALL_X + 0.07, 1], [IN.x1, -1]]) { const q = (a: number, b: number, y0: number, y1: number, t: number) => w.push(bx(Math.min(x, x + d * t), Math.max(x, x + d * t), y0, y1, a, b)); if (Math.abs(x - WALL_X) < 0.1) { q(IN.z0, ARCH.z - ARCH.w / 2 - 0.08, 0, 0.14, 0.018); q(ARCH.z + ARCH.w / 2 + 0.08, IN.z1, 0, 0.14, 0.018); for (const s of [-1, 1]) q(ARCH.z + s * (ARCH.w / 2 + 0.04) - 0.04, ARCH.z + s * (ARCH.w / 2 + 0.04) + 0.04, 0, ARCH.h, 0.022); q(ARCH.z - ARCH.w / 2 - 0.08, ARCH.z + ARCH.w / 2 + 0.08, ARCH.h, ARCH.h + 0.09, 0.026); } else q(IN.z0, IN.z1, 0, 0.14, 0.018); q(IN.z0, IN.z1, H - 0.07, H, 0.06); }
  for (const s of [-1, 1]) w.push(bx(WALL_X - 0.07, WALL_X + 0.07, 0, ARCH.h, ARCH.z + s * ARCH.w / 2 - (s > 0 ? 0.02 : 0), ARCH.z + s * ARCH.w / 2 + (s > 0 ? 0 : 0.02))); w.push(bx(WALL_X - 0.07, WALL_X + 0.07, ARCH.h - 0.02, ARCH.h, ARCH.z - ARCH.w / 2, ARCH.z + ARCH.w / 2));
  for (const s of [-1, 1]) w.push(bx(DOOR.x + s * (DOOR.w / 2 + 0.04) - 0.04, DOOR.x + s * (DOOR.w / 2 + 0.04) + 0.04, 0, DOOR.h, IN.z0, IN.z0 + 0.022)); w.push(bx(DOOR.x - DOOR.w / 2 - 0.08, DOOR.x + DOOR.w / 2 + 0.08, DOOR.h, DOOR.h + 0.09, IN.z0, IN.z0 + 0.026));
  for (const z of [-2.7, -0.9, 0.9, 2.7]) bm.push(bx(IN.x0, WALL_X - 0.07, H - 0.16, H, z - 0.08, z + 0.08, 1.2));
  const glass: THREE.Mesh[] = [], curtains: THREE.Mesh[] = [], gm = new THREE.MeshStandardMaterial({ color: 0x0a0c0e, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.13, depthWrite: false }); hookAir(gm);
  const linen = indoor(std({ map: T('linen_d'), normalMap: T('linen_n', false), roughness: 0.95, side: THREE.DoubleSide, color: 0xffffff, emissive: 0x000000 }), 0); (linen as THREE.MeshStandardMaterial).onBeforeCompile = ((was) => (s: THREE.WebGLProgramParametersWithUniforms, r: THREE.WebGLRenderer) => { was(s, r); s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb = vec3(dot(diffuseColor.rgb, vec3(0.33))) * vec3(1.5, 1.36, 1.12);'); })(linen.onBeforeCompile.bind(linen));
  const window = (h: Hole, ax: 'x' | 'z', side: 1 | -1, drape: boolean) => {   // built along x at z = 0 facing the room (-z when side = 1), then turned into place
    const g: G[] = [], ow: G[] = [], x0 = -h.w / 2, x1 = h.w / 2, y0 = h.y0, y1 = h.y1, f = 0.05, m = (y0 + y1) / 2;
    g.push(bx(x0 - 0.08, x0, y0, y1, -0.022, 0), bx(x1, x1 + 0.08, y0, y1, -0.022, 0), bx(x0 - 0.08, x1 + 0.08, y1, y1 + 0.09, -0.026, 0), bx(x0 - 0.12, x1 + 0.12, y0 - 0.035, y0, -0.09, 0.14));
    for (const [z, a, b] of [[0.15, m - 0.02, y1], [0.115, y0, m + 0.025]] as const) { ow.push(bx(x0, x0 + f, a, b, z, z + 0.035), bx(x1 - f, x1, a, b, z, z + 0.035), bx(x0 + f, x1 - f, a, a + f, z, z + 0.035), bx(x0 + f, x1 - f, b - f, b, z, z + 0.035)); const n = h.w > 1.55 ? 3 : 2; for (let i = 1; i < n; i++) { const x = x0 + h.w * i / n; ow.push(bx(x - 0.011, x + 0.011, a + f, b - f, z + 0.006, z + 0.029)); } }
    const so = bx(x0 - 0.1, x1 + 0.1, y0 - 0.09, y0 - 0.005, 0.2, 0.37), li = bx(x0 - 0.15, x1 + 0.15, y1, y1 + 0.2, 0.285, 0.31, 0.5);
    const M = new THREE.Matrix4().makeRotationY(ax === 'x' ? (side > 0 ? 0 : Math.PI) : side > 0 ? Math.PI / 2 : -Math.PI / 2).setPosition(ax === 'x' ? h.c : side * IN.x1, 0, ax === 'x' ? side * IN.z1 : h.c);
    for (const q of g) w.push(q.applyMatrix4(M)); for (const q of ow) ot.push(q.applyMatrix4(M)); sill.push(so.applyMatrix4(M), li.applyMatrix4(M));
    const p = new THREE.Mesh(new THREE.PlaneGeometry(h.w - 0.05, y1 - y0 - 0.05), gm); p.position.set(0, m, 0.15); p.applyMatrix4(M); glass.push(p); root.add(p);
    if (drape) { const rod = new THREE.CylinderGeometry(0.012, 0.012, h.w + 0.7, 8); rod.rotateZ(Math.PI / 2); rod.translate(0, y1 + 0.16, -0.09); const c: G[] = [uv(rod)]; bm.push(...c.map((q) => q.applyMatrix4(M)));
      for (const s of [-1, 1]) { const W = 0.42, cg = new THREE.PlaneGeometry(W, y1 - y0 + 0.62, 40, 14), pp = cg.getAttribute('position'), u2 = cg.getAttribute('uv'); for (let i = 0; i < pp.count; i++) { const x = pp.getX(i), t = (pp.getY(i) / (y1 - y0 + 0.62)) + 0.5; const fold = Math.sin(x * 62 + Math.sin(t * 2.1 + s) * 0.7) * (0.022 + 0.012 * (1 - t)) + Math.sin(x * 23 + 1) * 0.012; pp.setZ(i, fold); pp.setX(i, x * (1 + 0.12 * (1 - t))); u2.setXY(i, x * 3.2, t * 3); } cg.computeVertexNormals(); const me = new THREE.Mesh(cg, linen); me.position.set(s * (h.w / 2 + 0.13), (y1 + 0.15 + y0 - 0.47) / 2, -0.085); me.applyMatrix4(M); me.castShadow = me.receiveShadow = true; curtains.push(me); root.add(me); } }
  };
  window(WIN.kitchen, 'x', 1, false); window(WIN.bedN, 'x', 1, false); window(WIN.living, 'x', -1, true); window(WIN.bedS, 'x', -1, true); window(WIN.south, 'x', -1, true); window(WIN.west, 'z', -1, true);
  const paint = indoor(std({ color: 0xe9e2d2, roughness: 0.42 })), wt = T('wood_d'), wn = T('wood_n', false); add(w, paint); add(bm, indoor(std({ map: wt, normalMap: wn, roughness: 0.7, color: 0xb08a6a })));
  add(ot, hookM(std({ color: 0xd9d3c4, roughness: 0.45 }))); add(sill, hookM(std({ map: pd, color: 0x8f8a80, roughness: 0.9 })));
  // doors on hinges
  const leaf = (W: number, HH: number, m: THREE.Material, brassM: THREE.Material) => { const g: G[] = [], t = 0.044, st = 0.11, o = new THREE.Group(); g.push(bx(0, st, 0, HH, -t / 2, t / 2), bx(W - st, W, 0, HH, -t / 2, t / 2)); for (const [a, b] of [[0, 0.2], [0.86, 1.02], [HH - 0.12, HH]]) g.push(bx(st, W - st, a, b, -t / 2, t / 2)); g.push(bx(W / 2 - 0.045, W / 2 + 0.045, 0.2, HH - 0.12, -t / 2, t / 2), bx(st, W - st, 0.2, HH - 0.12, -0.009, 0.009)); for (const x of [[st, W / 2 - 0.045], [W / 2 + 0.045, W - st]]) for (const y of [[0.2, 0.86], [1.02, HH - 0.12]]) g.push(bx(x[0] + 0.05, x[1] - 0.05, y[0] + 0.05, y[1] - 0.05, -0.016, 0.016));
    const me = new THREE.Mesh(mergeGeometries(g.map((q) => q.toNonIndexed()))!, m); me.castShadow = me.receiveShadow = true; o.add(me); const kn: G[] = []; for (const s of [-1, 1]) { const k = new THREE.SphereGeometry(0.028, 20, 14); k.scale(1, 1, 0.75); k.translate(W - 0.06, 0.98, s * 0.066); const n = new THREE.CylinderGeometry(0.01, 0.01, 0.05, 10); n.rotateX(Math.PI / 2); n.translate(W - 0.06, 0.98, s * 0.04); const pl2 = new THREE.CylinderGeometry(0.026, 0.026, 0.006, 20); pl2.rotateX(Math.PI / 2); pl2.translate(W - 0.06, 0.98, s * 0.025); kn.push(k, n, pl2); } const kb = new THREE.Mesh(mergeGeometries(kn.map((q) => q.toNonIndexed()))!, brassM); o.add(kb); return o; };
  const brass = indoor(std({ color: 0xc9983e, metalness: 1, roughness: 0.24 })); const front = leaf(DOOR.w - 0.02, DOOR.h - 0.015, indoor(std({ color: 0x4f8378, roughness: 0.42 })), brass), bed = leaf(ARCH.w - 0.06, ARCH.h - 0.035, indoor(std({ color: 0xe9e2d2, roughness: 0.42 })), brass);
  front.position.set(DOOR.x - DOOR.w / 2 + 0.01, 0.005, IN.z0 - 0.06); bed.position.set(WALL_X + 0.05, 0.005, ARCH.z + ARCH.w / 2 - 0.03); bed.rotation.y = Math.PI / 2 - 1.62 ; root.add(front, bed);
  // the roof, gutters and step
  const rf: G[] = [], A = Math.atan2(RISE, OUT.z), L = Math.hypot(RISE, OUT.z) + 0.55; for (const s of [-1, 1]) { const g = new THREE.BoxGeometry(OUT.x * 2 + 0.9, 0.07, L), p = g.getAttribute('position'), u2 = g.getAttribute('uv'); for (let i = 0; i < p.count; i++) u2.setXY(i, p.getX(i) / 2.2, -s * p.getZ(i) / 2.2); g.translate(0, 0.04, s * L / 2); g.rotateX(s * A); g.translate(0, EAVE + RISE, 0); rf.push(g); }
  add(rf, hookM(std({ map: T('slate_d'), normalMap: T('slate_n', false), roughness: 0.75, color: 0xb6bcc2 }))); const ex: G[] = [bx(-OUT.x - 0.45, OUT.x + 0.45, EAVE + RISE + 0.03, EAVE + RISE + 0.12, -0.11, 0.11)]; for (const s of [-1, 1]) { const g = new THREE.CylinderGeometry(0.06, 0.06, OUT.x * 2 + 0.9, 10, 1, true, Math.PI / 2, Math.PI); g.rotateZ(Math.PI / 2); g.translate(0, EAVE - 0.27, s * (OUT.z + 0.50)); ex.push(uv(g)); for (const x of [-1, 1]) { const d = new THREE.CylinderGeometry(0.04, 0.04, EAVE + 0.3, 8); d.translate(x * (OUT.x - 0.15), EAVE / 2 - 0.45, s * (OUT.z + 0.06)); ex.push(uv(d)); } } add(ex, hookM(std({ color: 0x2f3336, roughness: 0.5, metalness: 0.6, side: THREE.DoubleSide })));
  add([bx(DOOR.x - 0.85, DOOR.x + 0.85, -0.6, -0.03, -OUT.z - 0.75, -OUT.z + 0.02, 1.4), bx(DOOR.x - 1.1, DOOR.x + 1.1, -0.6, -0.17, -OUT.z - 1.15, -OUT.z - 0.75, 1.4)], hookM(std({ map: T('cobble_d'), normalMap: T('cobble_n', false), roughness: 0.9, color: 0xa8a49c })));
  return { root, doors: { front, bed }, curtains, glass };
}
/** takes some colour out of a scan that was shot too red */
const grey = (m: THREE.MeshStandardMaterial, k: number, gain = 1) => { m.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>\ndiffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.3, 0.55, 0.15))), ${k.toFixed(2)}) * ${gain.toFixed(2)};`); }; m.customProgramCacheKey = () => 'grey' + k + gain; return m; };
const hookM = <T extends THREE.Material>(m: T) => { hookAir(m); return m; };
