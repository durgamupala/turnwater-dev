import * as THREE from 'three';
import { asset, gltf } from './loader';
import { groundHeight, RIVER, CAMP } from './terrain';
import { Design, matFor } from './inventions';
import { craftedForm } from './forms';

// Moments two and three of The First Spark, and the jump.
//  Two Stones: Echo shows three futures Ama's people could grow into, computed by the invention engine (futures.json).
//    The Walker brings her the two things one future needs; she builds it, from the engine's own design.
//  The Unturner: he takes it and runs, blinking ahead; Echo shows where he will reappear; Freeze only slows him.
//  The jump: 400 years pass in seconds and the valley becomes what that choice made of it.
export type Snap = { generation: number; best_credit: number; works: { name: string; said: string; design: Design }[]; verdict: string | null };
export type Future = { need: 'vessel' | 'roller' | 'tower'; why: string; their_word: string; groups: string[]; snaps: Snap[] };

const texLoader = new THREE.TextureLoader();
function tex(name: string, srgb: boolean, rep = 1) { const t = texLoader.load(asset(`tex/${name}.webp`)); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep, rep); if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; }

export async function loadFutures(): Promise<Future[]> {
  try { const r = await fetch(asset('world/futures.json')); if (r.ok) return (await r.json()).futures; } catch { /* offline first visit */ }
  return [];
}

// where each future's ghost stands and its two things lie
export const SPOTS: Record<Future['need'], { at: THREE.Vector3; label: string; items: [string, THREE.Vector3][] }> = {
  vessel: { at: new THREE.Vector3(RIVER(4) + 11, 0, 4), label: 'Keep water', items: [['River clay', new THREE.Vector3(RIVER(10) + 10, 0, 10)], ['Pine resin', new THREE.Vector3(RIVER(-6) + 14, 0, -6)]] },
  roller: { at: new THREE.Vector3(36, 0, 6), label: 'Move the fallen stones', items: [['Round log', new THREE.Vector3(32, 0, 12)], ['Flat stone', new THREE.Vector3(39, 0, 1)]] },
  tower: { at: new THREE.Vector3(30, 0, -26), label: 'Watch the ridge', items: [['Long pole', new THREE.Vector3(24, 0, -32)], ['Hide and sinew', new THREE.Vector3(35, 0, -31)]] },
};
for (const s of Object.values(SPOTS)) { s.at.y = groundHeight(s.at.x, s.at.z); for (const [, p] of s.items) p.y = groundHeight(p.x, p.z); }

function itemMesh(name: string) {
  const g = new THREE.Group();
  const bark = new THREE.MeshStandardMaterial({ map: tex('bark_brown_02_d', true), normalMap: tex('bark_brown_02_n', false), roughness: 0.9 });
  const hide = new THREE.MeshStandardMaterial({ map: tex('brown_leather_d', true), normalMap: tex('brown_leather_n', false), roughness: 0.7 });
  const add = (m: THREE.Mesh) => { m.castShadow = true; g.add(m); return m; };
  if (name === 'River clay') { const m = add(new THREE.Mesh(new THREE.SphereGeometry(0.28, 24, 16), new THREE.MeshStandardMaterial({ color: 0x8a5a3c, roughness: 0.55 }))); m.scale.set(1, 0.6, 1.1); m.position.y = 0.15; }
  else if (name === 'Pine resin') { const m = add(new THREE.Mesh(new THREE.IcosahedronGeometry(0.16, 2), new THREE.MeshPhysicalMaterial({ color: 0xd88a1a, roughness: 0.15, transmission: 0.4, thickness: 0.3 }))); m.position.y = 0.14; }
  else if (name === 'Round log') { const m = add(new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.24, 1.8, 18), bark)); m.rotation.z = Math.PI / 2; m.position.y = 0.23; }
  else if (name === 'Flat stone') { const m = add(new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.5, 0.14, 9), new THREE.MeshStandardMaterial({ color: 0x77736d, roughness: 0.85, flatShading: true }))); m.position.y = 0.07; }
  else if (name === 'Long pole') { const m = add(new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 4.2, 10), bark)); m.rotation.z = Math.PI / 2; m.position.y = 0.08; }
  else { const m = add(new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.9, 16), hide)); m.rotation.z = Math.PI / 2; m.position.y = 0.2; }
  return g;
}

function ghostify(o: THREE.Object3D) {
  const mat = new THREE.MeshBasicMaterial({ color: 0xffb04a, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, wireframe: true });
  o.traverse((m) => { if ((m as THREE.Mesh).isMesh) { (m as THREE.Mesh).material = mat; (m as THREE.Mesh).castShadow = false; } });
  return mat;
}

/** Two Stones: ghosts of the three futures (shown with Echo) and the things to carry. */
export function makeStones(scene: THREE.Scene, futures: Future[]) {
  const group = new THREE.Group(); scene.add(group); group.visible = false;
  const ghosts: { need: Future['need']; obj: THREE.Object3D; mat: THREE.MeshBasicMaterial; label: HTMLElement }[] = [];
  const items: { need: Future['need']; name: string; obj: THREE.Object3D; ring: THREE.Mesh; at: THREE.Vector3; taken: boolean }[] = [];
  for (const f of futures) {
    const s = SPOTS[f.need]; const best = f.snaps[f.snaps.length - 1].works[0]; if (!best) continue;
    // hand-sized things are shown large as ghosts so they read from afar; the tower at its own size
    const ghost = craftedForm(f.need, best.design, f.need === 'tower' ? 0.5 : 6); ghost.position.copy(s.at); group.add(ghost);
    const label = document.createElement('div'); label.className = 'flabel'; label.innerHTML = `<b>${s.label}</b>${f.their_word}`; document.body.appendChild(label);
    ghosts.push({ need: f.need, obj: ghost, mat: ghostify(ghost), label });
    for (const [name, at] of s.items) {
      const obj = itemMesh(name); obj.position.copy(at); group.add(obj);
      const ring = new THREE.Mesh(new THREE.RingGeometry(0.7, 0.85, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffb04a, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false }));
      ring.position.copy(at).setY(at.y + 0.05); group.add(ring);
      items.push({ need: f.need, name, obj, ring, at, taken: false });
    }
  }
  let chosen: Future['need'] | null = null;
  const carried: string[] = [];
  function update(t: number, echo: number, hero: THREE.Vector3, camera: THREE.Camera) {
    for (const g of ghosts) {
      g.mat.opacity = echo * 0.55 * (chosen && chosen !== g.need ? 0.25 : 1);
      g.obj.rotation.y = t * 0.15;
      const v = g.obj.position.clone().setY(g.obj.position.y + (g.need === 'tower' ? 6 : 3)).project(camera);
      const on = echo > 0.3 && v.z < 1 && Math.abs(v.x) < 1.1 && Math.abs(v.y) < 1.1;
      g.label.style.opacity = on ? String(echo * (chosen && chosen !== g.need ? 0.3 : 1)) : '0';
      g.label.style.transform = `translate(${(v.x + 1) / 2 * innerWidth}px, ${(1 - v.y) / 2 * innerHeight}px) translate(-50%, -100%)`;
    }
    let picked: string | null = null;
    for (const it of items) {
      const usable = !it.taken && (!chosen || chosen === it.need);
      (it.ring.material as THREE.MeshBasicMaterial).opacity = usable ? 0.55 + Math.sin(t * 4) * 0.3 : 0;
      it.obj.visible = !it.taken;
      if (usable && Math.hypot(hero.x - it.at.x, hero.z - it.at.z) < 1.6) { it.taken = true; chosen = it.need; carried.push(it.name); picked = it.name; }
    }
    return picked;
  }
  function nearest(hero: THREE.Vector3) {
    let best: THREE.Vector3 | null = null, bd = 1e9;
    for (const it of items) { if (it.taken || (chosen && chosen !== it.need)) continue; const d = hero.distanceTo(it.at); if (d < bd) { bd = d; best = it.at; } }
    return best;
  }
  function hide() { group.visible = false; ghosts.forEach((g) => g.label.remove()); }
  return { group, update, nearest, hide, get chosen() { return chosen; }, carried, show() { group.visible = true; } };
}

/** Ama builds the engine's design: it rises from the ground, cell layer by layer. */
export function makeBuild(scene: THREE.Scene, need: string, d: Design, at: THREE.Vector3, scale: number) {
  const obj = craftedForm(need, d, scale); obj.position.copy(at); scene.add(obj);
  const box = new THREE.Box3().setFromObject(obj); const h = Math.max(0.01, box.max.y - box.min.y);
  const planes = [new THREE.Plane(new THREE.Vector3(0, -1, 0), at.y)];
  obj.traverse((m) => { const mm = m as THREE.Mesh; if (mm.isMesh) { const mat = (mm.material as THREE.Material).clone(); mat.clippingPlanes = planes; (mat as THREE.MeshStandardMaterial).emissive?.set(0x000000); mm.material = mat; } });
  return { obj, h, set(k: number) { planes[0].constant = at.y + h * k + 0.001; } };
}

/** The Unturner's run: a path from the camp to the forest edge, blinking ahead now and then. */
export function makeChase() {
  const path: THREE.Vector3[] = [];
  const pts: [number, number][] = [[40, -4], [30, 4], [20, 10], [10, 14], [2, 22], [-4, 32], [-6, 44], [2, 56], [12, 66]];
  for (const [x, z] of pts) path.push(new THREE.Vector3(x, groundHeight(x, z), z));
  const curve = new THREE.CatmullRomCurve3(path); const L = curve.getLength();
  return { curve, L, at: (s: number) => { const p = curve.getPointAt(THREE.MathUtils.clamp(s / L, 0, 1)); p.y = groundHeight(p.x, p.z); return p; } };
}

/** The jump: the camp of 400 years later, built around what Ama's people kept improving. */
export function makeFutureVillage(scene: THREE.Scene, f: Future, kit: Record<string, THREE.Object3D>) {
  const g = new THREE.Group(); scene.add(g);
  const best = f.snaps[f.snaps.length - 1].works[0];
  const rnd = (() => { let a = 77; return () => { a = (a * 1664525 + 1013904223) >>> 0; return a / 4294967296; }; })();
  // 400 years on: timber longhouses in two rows along a street through the old camp, tents only on the edge,
  // fields beyond, and what they kept improving everywhere in use
  const oak = matFor('oak'), pine = matFor('pine');
  const thatch = new THREE.MeshStandardMaterial({ color: 0x5e4c2e, roughness: 1 });
  // modelled longhouses (tools/art/longhouse.py) dressed in scanned PBR wood, thatch and stone; placed now, filled on load
  const slots: { o: THREE.Group; L: number }[] = [];
  const longhouse = (x: number, z: number, yaw: number, L: number) => {
    const o = new THREE.Group(); o.position.set(x, groundHeight(x, z) - 0.12, z); o.rotation.y = yaw; g.add(o); slots.push({ o, L }); return o;
  };
  houseKit().then((kit) => {
    for (const { o, L } of slots) { const src = L > 9 ? kit.b : L < 7.5 ? kit.c : kit.a; o.add(src.clone()); }
  });
  const doors: THREE.Vector3[] = [];
  for (let i = 0; i < 7; i++) for (const side of [-1, 1]) {
    const x = CAMP.x - 22 + i * 7.5, z = CAMP.z + side * 9; if (x > 42) continue;
    longhouse(x, z, side < 0 ? 0 : Math.PI, 7 + rnd() * 3);
    doors.push(new THREE.Vector3(x, groundHeight(x, z - side * 5.5), z - side * 5.5));
  }
  for (let i = 0; i < 14; i++) { // the old tents, now on the edge
    const a = i / 14 * Math.PI * 2 + rnd() * 0.2, r = 30 + rnd() * 6; const x = CAMP.x + Math.cos(a) * r, z = CAMP.z + Math.sin(a) * r * 0.9;
    if (x > 44) continue; const src = kit[rnd() < 0.5 ? 'hut_a' : 'hut_b']; if (!src) continue;
    const o = new THREE.Group(); const inner = src.clone(); inner.position.x -= Math.round(inner.position.x); o.add(inner);
    o.position.set(x, groundHeight(x, z) - 0.04, z); o.rotation.y = a + Math.PI / 2; g.add(o);
  }
  // fields: furrowed strips west of the village, each with a fence line
  const soil = new THREE.MeshStandardMaterial({ color: 0x4a3626, roughness: 1 }), crop = new THREE.MeshStandardMaterial({ color: 0x6f7a2e, roughness: 0.9 });
  for (let f2 = 0; f2 < 6; f2++) {
    const x = CAMP.x - 48 + (f2 % 3) * 13, z = CAMP.z - 14 + Math.floor(f2 / 3) * 22;
    for (let r2 = 0; r2 < 10; r2++) { const zz = z + r2 * 1.6; const strip = new THREE.Mesh(new THREE.BoxGeometry(11, 0.18, 0.8), r2 % 2 ? soil : crop); strip.position.set(x, groundHeight(x, zz) + 0.05, zz); strip.receiveShadow = true; g.add(strip); }
  }
  // what they kept: the tower stands over the square; vessels and rollers are everywhere, at their own size, in use
  const movers: { o: THREE.Object3D; dir: THREE.Vector3; from: THREE.Vector3; len: number; t: number }[] = [];
  if (best) {
    if (f.need === 'tower') { const o = craftedForm('tower', best.design, 0.35); o.position.set(CAMP.x + 2, groundHeight(CAMP.x + 2, CAMP.z), CAMP.z); g.add(o); }
    else for (let i = 0; i < 16; i++) {
      const along = i < 8; const x = along ? CAMP.x - 22 + rnd() * 48 : CAMP.x + (rnd() - 0.5) * 50, z = along ? CAMP.z + 5.6 : CAMP.z + (rnd() < 0.5 ? -1 : 1) * (16 + rnd() * 8); // the hauling lane runs clear of the old fires
      const o = craftedForm(f.need, best.design, f.need === 'roller' ? 3 : 2.2); o.position.set(x, groundHeight(x, z), z); g.add(o);
      if (f.need === 'roller' && along) { const dir = new THREE.Vector3(rnd() < 0.5 ? 1 : -1, 0, 0); o.rotation.y = Math.PI / 2; movers.push({ o, dir, from: o.position.clone(), len: 10 + rnd() * 10, t: rnd() * 10 }); }
      else o.rotation.y = rnd() * 6;
    }
  }
  g.userData.doors = doors;
  g.userData.update = (dt: number, time: number) => {
    for (const m of movers) { m.t = (m.t + dt * 0.9) % m.len; const p = m.from.clone().addScaledVector(m.dir, m.t); p.y = groundHeight(p.x, p.z); m.o.position.copy(p); }
    void time;
  };
  g.visible = false;
  return g;
}

// the longhouse kit, loaded once, with the PBR sets swapped in by material name
let kitP: Promise<Record<'a' | 'b' | 'c', THREE.Object3D>> | null = null;
function pbr(name: string, rep = 1, arm = true) {
  const tl = new THREE.TextureLoader(); const t = (s: string, srgb: boolean) => { const x = tl.load(asset(`tex/${name}_${s}.webp`)); x.wrapS = x.wrapT = THREE.RepeatWrapping; x.repeat.set(rep, rep); x.anisotropy = 8; if (srgb) x.colorSpace = THREE.SRGBColorSpace; return x; };
  if (!arm) return new THREE.MeshStandardMaterial({ map: t('d', true), normalMap: t('n', false), roughness: 0.9, metalness: 0 });
  const a = t('arm', false); return new THREE.MeshStandardMaterial({ map: t('d', true), normalMap: t('n', false), roughnessMap: a, metalnessMap: a, roughness: 1, metalness: 1 });
}
export function houseKit() {
  if (!kitP) kitP = gltf().loadAsync(asset('models/longhouse.glb')).then((gl) => {
    const M: Record<string, THREE.Material> = { wood: pbr('rough_wood', 0.9), thatch: pbr('thatch_roof_angled', 0.8), stone: pbr('rock_face', 1, false),
      dark: new THREE.MeshStandardMaterial({ color: 0x0b0907, roughness: 1 }), rope: new THREE.MeshStandardMaterial({ color: 0x6b5a3c, roughness: 0.95 }) };
    (M.wood as THREE.MeshStandardMaterial).color.set(0xa88866); (M.thatch as THREE.MeshStandardMaterial).color.set(0xd2aa6a); // warm the grey scans toward sun-dried timber and straw
    const pick = (n: string) => { const o = gl.scene.getObjectByName(n)!; o.traverse((m) => { const me = m as THREE.Mesh; if (me.isMesh) { me.material = M[(me.material as THREE.Material).name] || me.material; me.castShadow = me.receiveShadow = true; } }); return o; };
    return { a: pick('longhouse_a'), b: pick('longhouse_b'), c: pick('longhouse_c') };
  });
  return kitP;
}
