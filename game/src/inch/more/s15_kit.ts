import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { MakePlace, Place } from '../contract';
import type { Game } from '../game';
import type { Thing } from '../things/list';
import { tr } from '../ui/words';
import { cup as tinCup, dialFace, knob, wireless } from './s15_props';
/* What scenes S15 to S20 share: places drawn straight from their list of solid things (so a thing and its hard edge are one size), snow, mountains, and small helpers. */
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const near = (a: { x: number; z: number }, b: { x: number; z: number }) => Math.hypot(a.x - b.x, a.z - b.z);
export const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
export const soft = (k: number) => { const q = Math.max(0, Math.min(1, k)); return q * q * (3 - 2 * q); };
export function dice(n: number) { return () => { n = (n * 1664525 + 1013904223) >>> 0; return n / 4294967296; }; }
/** turns the view gently to somebody, unless the thumb is doing it */
export function face(g: Game, to: { x: number; z: number }, dt: number, k = 2.5, pitch?: number) { if (g.thumbs.idle < 0.6) return; const d = wrap(Math.atan2(to.x - g.you.pos.x, to.z - g.you.pos.z) - g.eye.yaw); g.eye.yaw += Math.max(-2.2 * dt, Math.min(2.2 * dt, d * Math.min(1, dt * k))); if (pitch !== undefined) g.eye.pitch += (pitch - g.eye.pitch) * Math.min(1, dt * k); }

type Stuff = 'wood' | 'paint' | 'snow' | 'iron' | 'cloth' | 'brick' | 'glass' | 'plaster' | 'coal' | 'grass';
export type Look = [stuff: Stuff, colour: number];
const TILE: Record<Stuff, [size: number, rough: number, metal: number]> = { wood: [1.6, 0.82, 0], paint: [2.4, 0.5, 0], snow: [3, 0.92, 0], iron: [1.2, 0.5, 0.75], cloth: [0.8, 0.95, 0], brick: [1.6, 0.9, 0], glass: [2, 0.12, 0], plaster: [2.6, 0.92, 0], coal: [0.7, 0.75, 0], grass: [6, 0.97, 0] };
/** a grey picture of the surface; the colour comes from the material, so that everything arrives neutral */
function picture(k: Stuff): THREE.CanvasTexture {
  const N = 256, c = document.createElement('canvas'); c.width = c.height = N; const x = c.getContext('2d')!, r = dice(k.length * 97 + k.charCodeAt(0)); x.fillStyle = '#d8d8d8'; x.fillRect(0, 0, N, N); const spot = (n: number, s0: number, s1: number, a: number) => { for (let i = 0; i < n; i++) { const v = r() < 0.5 ? 0 : 255, s = s0 + r() * (s1 - s0), u = r() * N, w = r() * N; for (const [p, q] of [[0, 0], [N, 0], [-N, 0], [0, N], [0, -N]]) { x.fillStyle = `rgba(${v},${v},${v},${a * r()})`; x.beginPath(); x.ellipse(u + p, w + q, s, s * (0.4 + r() * 0.6), r() * 3, 0, 7); x.fill(); } } };
  if (k === 'wood') { for (let b = 0; b < 8; b++) { const v = 185 + r() * 50; x.fillStyle = `rgb(${v},${v},${v})`; x.fillRect(b * 32, 0, 32, N); for (let i = 0; i < 26; i++) { x.strokeStyle = `rgba(40,40,40,${0.05 + r() * 0.14})`; x.lineWidth = 0.6 + r(); const u = b * 32 + r() * 32; x.beginPath(); x.moveTo(u, 0); x.bezierCurveTo(u + r() * 4 - 2, 80, u + r() * 4 - 2, 170, u, N); x.stroke(); } x.fillStyle = 'rgba(0,0,0,.55)'; x.fillRect(b * 32, 0, 1.6, N); } }
  else if (k === 'brick') { x.fillStyle = '#b9b9b9'; x.fillRect(0, 0, N, N); for (let j = 0; j < 16; j++) for (let i = -1; i < 9; i++) { const v = 150 + r() * 80; x.fillStyle = `rgb(${v},${v},${v})`; x.fillRect(i * 32 + (j % 2) * 16 + 1, j * 16 + 1, 30, 14); } spot(200, 1, 5, 0.18); }
  else if (k === 'coal') { x.fillStyle = '#777'; x.fillRect(0, 0, N, N); spot(700, 5, 20, 0.7); }
  else if (k === 'snow') { x.fillStyle = '#f2f2f2'; x.fillRect(0, 0, N, N); spot(120, 12, 50, 0.05); spot(500, 0.6, 1.6, 0.16); }
  else if (k === 'grass') { spot(420, 6, 30, 0.12); for (let i = 0; i < 2600; i++) { const v = r() < 0.5 ? 40 : 240; x.strokeStyle = `rgba(${v},${v},${v},.22)`; const u = r() * N, w = r() * N; x.beginPath(); x.moveTo(u, w); x.lineTo(u + r() * 4 - 2, w - 4 - r() * 5); x.stroke(); } }
  else if (k === 'cloth') { for (let i = 0; i < N; i += 3) { x.fillStyle = `rgba(0,0,0,${0.05 + r() * 0.06})`; x.fillRect(i, 0, 1, N); x.fillRect(0, i, N, 1); } spot(40, 10, 40, 0.05); }
  else spot(k === 'plaster' ? 260 : 130, 2, k === 'iron' ? 16 : 34, k === 'iron' ? 0.16 : 0.018);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
/** surfaces of one place: made once, thrown away together */
export class Paints {
  private maps = new Map<Stuff, THREE.Texture>(); private mats = new Map<string, THREE.MeshStandardMaterial>(); geos: THREE.BufferGeometry[] = [];
  of([k, colour]: Look): THREE.MeshStandardMaterial { const id = k + colour; let m = this.mats.get(id); if (!m) { let t = this.maps.get(k); if (!t) this.maps.set(k, t = picture(k)); const [, rough, metal] = TILE[k]; m = new THREE.MeshStandardMaterial({ color: colour, map: k === 'glass' ? null : t, bumpMap: k === 'glass' ? null : t, bumpScale: k === 'snow' ? 1.5 : 0.8, roughness: rough, metalness: metal }); if (k === 'glass') { m.transparent = true; m.opacity = 0.42; } this.mats.set(id, m); } return m; }
  /** a box whose picture keeps its real size on every side */
  box(w: number, h: number, d: number, look: Look): THREE.Mesh { const g = new THREE.BoxGeometry(w, h, d), uv = g.getAttribute('uv') as THREE.BufferAttribute, s = TILE[look[0]][0], F: [number, number][] = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]]; for (let i = 0; i < uv.count; i++) { const [a, b] = F[i >> 2]; uv.setXY(i, uv.getX(i) * a / s, uv.getY(i) * b / s); } this.geos.push(g); return this.mesh(g, look); }
  mesh(g: THREE.BufferGeometry, look: Look): THREE.Mesh { if (!this.geos.includes(g)) this.geos.push(g); const m = new THREE.Mesh(g, this.of(look)); m.castShadow = look[0] !== 'glass'; m.receiveShadow = true; return m; }
  free() { for (const g of this.geos) g.dispose(); for (const m of this.mats.values()) m.dispose(); for (const t of this.maps.values()) t.dispose(); this.maps.clear(); this.mats.clear(); this.geos = []; }
}
/** how a thing is drawn when it is more than a box: gets the box's size, gives back something centred on the middle of its foot */
export type Shape = (t: Thing, p: Paints) => THREE.Object3D;
export interface Own { things: () => Thing[]; look: (id: string) => Look; shape?: (id: string) => Shape | undefined; /** things that never move, drawn together: all with the same word become one mesh for each stuff */ still?: (id: string) => string | undefined; /** what is not solid: ground, sky line, snow */ more?: (root: THREE.Group, p: Paints) => ((dt: number) => void) | void }
/** one drawing for many still things. The things stay as they are for whoever asks what is solid (layer 31), only the copy is drawn */
function together(root: THREE.Group, of: (id: string) => string | undefined, p: Paints) {
  const by = new Map<string, { mat: THREE.MeshStandardMaterial; shade: boolean; l: THREE.BufferGeometry[] }>(); root.updateMatrixWorld(true);
  for (const o of root.children) { const w = of(o.name); if (!w) continue; o.traverse((q) => { const m = q as THREE.Mesh, a = m.material as THREE.MeshStandardMaterial; if (!m.isMesh) return; const k = `${w}|${a.map?.uuid ?? 'glass'}|${a.roughness}|${m.castShadow}`; let b = by.get(k); if (!b) { const mat = a.clone(); mat.color.set(0xffffff); mat.vertexColors = true; by.set(k, b = { mat, shade: m.castShadow, l: [] }); }
    const g = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone(); g.applyMatrix4(m.matrixWorld); const n = g.getAttribute('position').count, c = new Float32Array(n * 3); for (let i = 0; i < n; i++) a.color.toArray(c, i * 3); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); b.l.push(g); m.layers.set(31); }); }
  let i = 0; for (const [k, b] of by) { const g = mergeGeometries(b.l)!; for (const q of b.l) q.dispose(); p.geos.push(g); const m = new THREE.Mesh(g, b.mat); m.name = `still_${k.split('|')[0]}_${i++}`; m.userData.copy = true; m.castShadow = b.shade; m.receiveShadow = true; root.add(m); }
}
/** a place of our own from its list. A door turns on its side; a round thing is round */
export const placeOf = (o: Own): MakePlace => async (kit): Promise<Place> => {
  const root = new THREE.Group(), p = new Paints(), hinge = new Map<string, THREE.Object3D>();
  for (const t of o.things()) { if (t.in && !t.in.includes(kit.scene)) continue; const own = o.shape?.(t.id), y = t.y ?? 0; let m: THREE.Object3D; if (own) { m = own(t, p); m.position.set(t.x, y, t.z); } else if (t.round) { const s = Math.min(...t.size) === Math.max(...t.size); m = p.mesh(s ? new THREE.SphereGeometry(t.size[0] / 2, 18, 12) : new THREE.CylinderGeometry(t.size[0] / 2, t.size[0] / 2, t.size[1], 20), o.look(t.id)); m.position.set(t.x, y + t.size[1] / 2, t.z); } else { m = p.box(...t.size, o.look(t.id)); m.position.set(t.x, y + t.size[1] / 2, t.z); }
    m.name = t.id; m.rotation.y = t.turn ?? 0; if (t.kind === 'move' && t.size[1] > 1.5) { const long = t.size[0] > t.size[2], h = new THREE.Group(), o1 = t.opens?.[0], T = (long ? t.size[2] : t.size[0]) / 2 + 0.001, L = (long ? t.size[0] : t.size[2]) / 2 - T, hx = o1 && 'x' in o1 ? o1.x : t.x - (long ? L : 0), hz = o1 && 'x' in o1 ? o1.z : t.z - (long ? 0 : L); h.position.set(hx, m.position.y, hz); m.position.set(t.x - hx, 0, t.z - hz); h.userData.turn = o1 && 'x' in o1 ? o1.turn : -Math.PI / 2; h.add(m); root.add(h); hinge.set(t.id, h); } else root.add(m); }
  if (o.still) together(root, o.still, p); const step = o.more?.(root, p) ?? undefined;
  return { root, open: (id, k) => { const h = hinge.get(id); if (h) h.rotation.y = (h.userData.turn as number) * k; }, step, free: () => { p.free(); root.traverse((q) => { const m = q as THREE.Mesh; if (m.isMesh || (q as THREE.Points).isPoints) { m.geometry.dispose(); const k = m.material as THREE.Material; if (!Array.isArray(k)) k.dispose(); } }); } };
};
/** height of soft hills: a few waves laid over each other */
const wave = (x: number, z: number) => Math.sin(x * 0.021 + 1.3) * Math.cos(z * 0.017) + 0.5 * Math.sin(x * 0.053 + z * 0.031) + 0.27 * Math.sin(x * 0.117 - z * 0.093 + 2) + 0.13 * Math.sin(x * 0.27 + z * 0.23);
/** mountains round a place: rock where it is steep, snow where it can lie. `open` = how far from the middle they begin */
export function mountains(p: Paints, open: number, high: number, towards = 0): THREE.Mesh {
  const A = 96, B = 26, P: number[] = [], C: number[] = [], I: number[] = [], far = open * 5, h = (x: number, z: number) => { const d = Math.hypot(x, z), a = Math.atan2(x, z) - towards, k = soft((d - open) / (far * 0.42)), ridge = 1 - Math.abs(Math.sin(x * 0.013 + wave(x * 0.6, z * 0.6) * 0.9)); return -2 + k * high * (0.42 + 0.33 * Math.cos(a) + 0.34 * ridge + 0.12 * wave(x * 2.4, z * 2.4)); };
  for (let j = 0; j <= B; j++) for (let i = 0; i <= A; i++) { const a = (i / A * 2 - 1) * Math.PI, d = open + (far - open) * (j / B) ** 1.25, x = Math.sin(a) * d, z = Math.cos(a) * d; P.push(x, h(x, z), z); }
  for (let j = 0; j < B; j++) for (let i = 0; i < A; i++) { const a = j * (A + 1) + i, b = a + A + 1; I.push(a, a + 1, b, b, a + 1, b + 1); }
  let g: THREE.BufferGeometry = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); const N = g.getAttribute('normal'); for (let i = 0; i < N.count; i++) { if (N.getY(i) < 0) N.setXYZ(i, -N.getX(i), -N.getY(i), -N.getZ(i)); const s = soft((N.getY(i) - 0.62) / 0.16); C.push(0.19 + 0.66 * s, 0.2 + 0.68 * s, 0.22 + 0.7 * s); } g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); p.geos.push(g);
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, side: THREE.DoubleSide })); m.name = 'far_mountains'; return m;
}
/** snow that falls round whoever looks */
export function snowfall(n: number, at: () => THREE.Vector3): { o: THREE.Points; step: (dt: number) => void; wind: THREE.Vector3 } {
  const r = dice(5), S = 24, P = new Float32Array(n * 3), v = new Float32Array(n), g = new THREE.BufferGeometry(), wind = V(0.5, 0, 0.2); for (let i = 0; i < n; i++) { P[i * 3] = r() * S; P[i * 3 + 1] = r() * 12; P[i * 3 + 2] = r() * S; v[i] = 0.9 + r() * 0.9; } g.setAttribute('position', new THREE.BufferAttribute(P, 3)); const o = new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 0.045, transparent: true, opacity: 0.8, depthWrite: false })); o.name = 'snowfall'; o.frustumCulled = false; let t = 0;
  const round = (a: number, m: number) => { const d = (a - m) % S; return m + (d < -S / 2 ? d + S : d > S / 2 ? d - S : d); };
  return { o, wind, step: (dt) => { t += dt; const c = at(); for (let i = 0; i < n; i++) { const k = i * 3; P[k] = round(P[k] + (wind.x + Math.sin(t * 1.3 + i) * 0.25) * dt, c.x); P[k + 1] -= v[i] * dt; if (P[k + 1] < c.y - 2.2) P[k + 1] += 12; if (P[k + 1] > c.y + 10) P[k + 1] -= 12; P[k + 2] = round(P[k + 2] + (wind.z + Math.cos(t + i * 1.7) * 0.25) * dt, c.z); } g.getAttribute('position').needsUpdate = true; } };
}
/** things that happen later, on the clock of the game */
export class Later { private l: { t: number; f: () => void }[] = []; private t = 0; in(s: number, f: () => void) { this.l.push({ t: this.t + s, f }); } step(dt: number) { this.t += dt; for (const q of [...this.l]) if (q.t <= this.t) { this.l.splice(this.l.indexOf(q), 1); q.f(); } } clear() { this.l = []; } }
/** the picture goes black, something is changed, and it comes back */
export class Fade { private p: 'off' | 'out' | 'in' = 'off'; private f: (() => void) | null = null; constructor(private g: Game, private pace = 1.6) { } get on() { return this.p !== 'off'; } to(f: () => void) { if (this.p === 'off') { this.p = 'out'; this.f = f; } } step(dt: number) { const g = this.g; if (this.p === 'out') { g.dark = Math.min(1, g.dark + dt * this.pace); if (g.dark >= 1) { this.f?.(); this.f = null; this.p = 'in'; } } else if (this.p === 'in') { g.dark = Math.max(0, g.dark - dt * this.pace); if (!g.dark) this.p = 'off'; } } }
/** puts you somewhere, standing, looking there */
export function stand(g: Game, x: number, z: number, yaw: number, y?: number) { const p = g.you.pos; p.set(x, y ?? g.solids.floor(x, z, 0.4), z); g.you.yaw = g.eye.yaw = yaw; g.eye.pitch = -0.06; const me = g.you as unknown as { place?: (x: number, z: number, yaw: number) => void }; me.place?.(x, z, yaw); p.y = y ?? p.y; g.eye.snap(); }

/** two answers light up. He taps one of them, or neither */
export class Answers { private el: HTMLElement | null = null; list: string[] = []; constructor(private pick: (i: number) => void) { }
  show(list: string[]) { this.hide(); this.list = list; const e = this.el = document.createElement('div'); e.className = 'answers'; e.style.cssText = 'position:fixed;z-index:20;left:22px;right:22px;bottom:calc(env(safe-area-inset-bottom) + 120px);display:flex;flex-direction:column;gap:12px;align-items:center;pointer-events:none'; list.forEach((t, i) => { const b = document.createElement('button'); b.textContent = tr(t); b.dataset.i = String(i); b.style.cssText = 'pointer-events:auto;max-width:340px;width:100%;padding:14px 20px;border:1.5px solid rgba(255,255,255,.75);border-radius:26px;background:rgba(10,14,20,.55);color:#fff;font:600 19px/1.25 BC,"Arial Narrow",system-ui,sans-serif;text-shadow:0 1px 4px #000'; b.addEventListener('pointerdown', (q) => { q.preventDefault(); q.stopPropagation(); this.take(i); }); e.append(b); }); document.body.append(e); }
  take(i: number) { if (!this.el) return; this.hide(); this.pick(i); } get on() { return !!this.el; } hide() { this.el?.remove(); this.el = null; }
}
/** the shelf beside your bed with the radio on it, at night: a small room of its own far away from everything (x, z = its middle) */
export class Radio { root = new THREE.Group(); knob: THREE.Mesh; dial: THREE.MeshBasicMaterial; at: THREE.Vector3; private p = new Paints(); private light = new THREE.PointLight(0xffc98a, 0, 4, 1.8);
  constructor(private g: Game, x: number, z: number, cup = false) { const y = 30, p = this.p, o = this.root, add = (m: THREE.Mesh, a: number, b: number, c: number) => { m.position.set(x + a, y + b, z + c); o.add(m); return m; }; o.name = 'radio_room'; this.at = V(x, y, z);
    for (const [w, h, d, a, b, c, l] of [[3, 0.1, 3, 0, -0.05, 0, ['wood', 0x3a2c20]], [3, 0.1, 3, 0, 2.55, 0, ['plaster', 0x2e2c2c]], [0.1, 2.6, 3, -1.55, 1.3, 0, ['plaster', 0x37343a]], [0.1, 2.6, 3, 1.55, 1.3, 0, ['plaster', 0x37343a]], [3.2, 2.6, 0.1, 0, 1.3, 1.55, ['plaster', 0x3a373c]], [3.2, 2.6, 0.1, 0, 1.3, -1.55, ['plaster', 0x37343a]], [1.5, 0.04, 0.34, 0, 1.18, 1.32, ['wood', 0x5b4431]]] as [number, number, number, number, number, number, Look][]) add(p.box(w, h, d, l), a, b, c);
    const set = wireless(p); set.position.set(x, y + 1.37, z + 1.34); o.add(set); this.dial = new THREE.MeshBasicMaterial({ color: 0x3a2f20 }); dialFace(this.dial); const d = add(new THREE.Mesh(new THREE.PlaneGeometry(0.12, 0.05), this.dial), 0.17, 1.44, 1.226); d.rotation.y = Math.PI; this.knob = add(knob(p), 0.17, 1.31, 1.215); this.knob.rotation.x = Math.PI / 2; if (cup) { const c = tinCup({ size: [0.09, 0.09, 0.09] } as unknown as Thing, p); c.position.set(x - 0.45, y + 1.245, z + 1.3); c.rotation.y = 2.2; o.add(c); const w = p.mesh(new THREE.CylinderGeometry(0.036, 0.036, 0.004, 28), ['glass', 0x9fb6c4]); w.position.set(-0.004, 0.018, -0.004); c.add(w); w.name = 'melted'; }
    this.light.position.set(x + 0.2, y + 1.6, z + 0.7); o.add(this.light); g.world.add(o); }
  /** he sits up in bed and looks at it with his own eyes */ enter() { const g = this.g; g.solids.ground = () => this.at.y; g.still = true; g.own = 1; stand(g, this.at.x, this.at.z + 0.45, 0, this.at.y); g.you.pos.y = this.at.y; g.eye.pitch = -0.2; this.on(true); }
  on(k: boolean) { this.dial.color.set(k ? 0xffd08a : 0x2a2420); this.light.intensity = k ? 2.6 : 0.9; }
  free() { this.p.free(); this.dial.dispose(); this.root.removeFromParent(); }
}

/** a mark in the picture that shows what to do: an arrow that glides the way the thumb should go, and a ring for where a sound comes from. Seen through everything, touched by nobody */
export class Mark { private m = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, depthTest: false, depthWrite: false, fog: false }); readonly arrow = new THREE.Group(); readonly ring: THREE.Mesh; readonly line: THREE.Mesh; private geos: THREE.BufferGeometry[] = []; private side = new THREE.Vector3();
  constructor(private g: Game) { const c = new THREE.ConeGeometry(0.075, 0.12, 3), b = new THREE.BoxGeometry(0.035, 0.18, 0.004), r = new THREE.TorusGeometry(1, 0.035, 6, 40), l = new THREE.BoxGeometry(0.34, 0.012, 0.004); this.geos.push(c, b, r, l); const C = new THREE.Mesh(c, this.m), B = new THREE.Mesh(b, this.m); C.rotation.x = Math.PI; C.scale.z = 0.04; B.position.y = 0.13; this.arrow.add(C, B); this.ring = new THREE.Mesh(r, this.m.clone()); this.line = new THREE.Mesh(l, this.m); for (const o of [C, B, this.ring, this.line]) { o.name = 'mark'; o.renderOrder = 8; } g.world.add(this.arrow, this.ring, this.line); this.off(); }
  off() { this.arrow.visible = this.ring.visible = this.line.visible = false; }
  /** glides from a thing down to where it has to be, beside it */ down(x: number, y: number, z: number, to: number, t: number) { const q = this.g.cam.quaternion, k = t % 1.1 / 1.1; this.side.set(0.2, 0, 0).applyQuaternion(q); this.arrow.visible = this.line.visible = true; this.arrow.scale.setScalar(1); this.arrow.quaternion.copy(q); this.line.quaternion.copy(q); const a = Math.max(y, to + 0.3); this.arrow.position.set(x + this.side.x, a + (to + 0.06 - a) * soft(k), z + this.side.z); this.line.position.set(x + this.side.x, to, z + this.side.z); }
  /** where a sound comes from: a ring that opens there; or, when it is out of the picture, an arrow at the edge that points to it */ from(at: THREE.Vector3, t: number, size = 0.5) { const g = this.g, d = wrap(Math.atan2(at.x - g.you.pos.x, at.z - g.you.pos.z) - g.eye.yaw), q = g.cam.quaternion, R = this.ring.material as THREE.MeshBasicMaterial; this.arrow.visible = this.ring.visible = false; if (Math.abs(d) < 0.42) { const k = Math.min(1, t / 0.9); this.ring.visible = k < 1; this.ring.position.copy(at); this.ring.quaternion.copy(q); this.ring.scale.setScalar(0.1 + size * soft(k)); R.opacity = 1 - k; } else { this.arrow.visible = true; this.arrow.scale.setScalar(0.7); const s = d > 0 ? -1 : 1; this.arrow.position.set(s * (0.3 + 0.05 * Math.sin(t * 6)), 0.05, -1.6).applyQuaternion(q).add(g.cam.position); this.arrow.quaternion.copy(q).multiply(TURN.setFromAxisAngle(AXIS, s * Math.PI / 2)); } }
  free() { for (const o of [this.arrow, this.ring, this.line]) o.removeFromParent(); for (const q of this.geos) q.dispose(); (this.ring.material as THREE.Material).dispose(); this.m.dispose(); } }
const TURN = new THREE.Quaternion(), AXIS = V(0, 0, 1);
