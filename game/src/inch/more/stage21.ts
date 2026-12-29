import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Game } from '../game';
import type { Flyer, V3 } from '../hands';
import type { Solid } from '../../foot/solids';
import type { Thing } from '../things';
import type { Side } from '../thumbs';
import type { Who } from '../map';
/* A place that a scene of S21 to S28 builds for itself. What gets an id is solid at once and stands in the list for the checks; what has none is far off or lies flat and is drawn in one piece. */
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a)), clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));
/** the same dice every time */ export const dice = (i: number, k = 1) => { const n = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return n - Math.floor(n); };
export interface Box { turn?: number; /** nobody bumps into it */ soft?: boolean; thin?: boolean; round?: boolean; kind?: Thing['kind']; to?: THREE.Object3D; step?: false }
export class Stage {
  root = new THREE.Group(); list: Thing[] = []; private mats = new Map<number, THREE.MeshStandardMaterial>(); private flat: THREE.BufferGeometry[] = []; private solid = new Map<string, Solid>();
  constructor(readonly g: Game, name: string) { this.root.name = name; g.world.add(this.root); /* the page finds things by name in here, and throws all of it away with the scene */ g.places.set(`x_${name}`, { root: this.root, free: () => this.free() }); }
  mat(c: number, o: Partial<THREE.MeshStandardMaterialParameters> = {}) { const k = Object.keys(o).length ? -1 : c; let m = this.mats.get(k); if (!m || k < 0) { m = new THREE.MeshStandardMaterial({ color: c, roughness: 0.9, ...o }); this.mats.set(k < 0 ? -this.mats.size - 2 : k, m); } return m; }
  /** x, z: its middle; y: its foot */
  box(id: string, x: number, y: number, z: number, w: number, h: number, d: number, c: number, o: Box = {}) { const G = o.round ? new THREE.CylinderGeometry(w / 2, w / 2, h, 16) : new THREE.BoxGeometry(w, h, d), m = new THREE.Mesh(G, this.mat(c)); m.name = id; m.position.set(x, y + h / 2, z); m.rotation.y = o.turn ?? 0; m.castShadow = m.receiveShadow = true; (o.to ?? this.root).add(m); if (!o.soft) this.edge(id, x, y, z, w, h, d, o); return m; }
  /** only the hard edge */
  edge(id: string, x: number, y: number, z: number, w: number, h: number, d: number, o: Box = {}) { const s = this.g.solids.add({ id, x, z, turn: o.turn ?? 0, hx: w / 2, hz: d / 2, y0: y, y1: y + (o.step === false ? Math.max(0.45, h) : h), thin: o.thin, round: o.round ? w / 2 : undefined }); this.solid.set(id, s); this.g.edge.set(id, s); this.list.push({ id, x, z, y, turn: o.turn, size: [w, h, d], kind: o.kind ?? 'heavy', thin: o.thin, round: o.round }); return s; }
  /** it is no longer there */
  gone(id: string) { const s = this.solid.get(id); if (s) { this.g.solids.remove(s); this.solid.delete(id); this.g.edge.delete(id); } this.list = this.list.filter((t) => t.id !== id); const o = this.root.getObjectByName(id); if (o) o.visible = false; }
  /** far away or flat: all of these become one mesh */
  far(G: THREE.BufferGeometry, c: number | ((x: number, y: number, z: number) => number), x = 0, y = 0, z = 0, turn = 0) { const q = G.index ? G.toNonIndexed() : G; if (q !== G) G.dispose(); if (turn) q.rotateY(turn); q.translate(x, y, z); q.deleteAttribute('uv'); q.computeVertexNormals(); const p = q.getAttribute('position'), a = new Float32Array(p.count * 3), C = new THREE.Color(); for (let i = 0; i < p.count; i++) { C.set(typeof c === 'number' ? c : c(p.getX(i), p.getY(i), p.getZ(i))); a.set([C.r, C.g, C.b], i * 3); } q.setAttribute('color', new THREE.BufferAttribute(a, 3)); this.flat.push(q); }
  /** call once when everything flat is there */
  done(to: THREE.Object3D = this.root, name = 'far', shadow = false) { if (!this.flat.length) return null; const G = mergeGeometries(this.flat)!; for (const f of this.flat) f.dispose(); this.flat = []; const m = new THREE.Mesh(G, this.mat(0xffffff, { vertexColors: true, roughness: 0.95 })); m.name = name; m.receiveShadow = true; m.castShadow = shadow; to.add(m); return m; }
  /** soft puffs that open and go: dust, smoke, a shell that bursts far off */
  private puffs: { o: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>; t: number; long: number; big: number; up: number }[] = []; private soft: THREE.Texture | null = null; private card = new THREE.PlaneGeometry(1, 1);
  puff(at: V3, big = 2, c = 0xb9b0a2, long = 1.8, n = 5) { if (!this.soft) { const q = document.createElement('canvas'); q.width = q.height = 64; const x = q.getContext('2d')!; for (let i = 0; i < 9; i++) { const a = i * 0.7, r = i ? 13 : 0, X = 32 + Math.cos(a) * r, Y = 32 + Math.sin(a) * r, k = x.createRadialGradient(X, Y, 0, X, Y, 18); k.addColorStop(0, 'rgba(255,255,255,.34)'); k.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = k; x.fillRect(0, 0, 64, 64); } this.soft = new THREE.CanvasTexture(q); } for (let i = 0; i < n + 2; i++) { const m = new THREE.Mesh(this.card, new THREE.MeshBasicMaterial({ map: this.soft, color: c, transparent: true, opacity: 0.9, depthWrite: false })); m.name = 'puff'; m.userData.turn = dice(i, at.x) * 6; m.position.set(at.x + (dice(i, at.x + at.z) - 0.5) * big, at.y + dice(i, 3) * big * 0.5, at.z + (dice(i, 5) - 0.5) * big); m.scale.setScalar(0.01); this.root.add(m); this.puffs.push({ o: m, t: -i * 0.05, long: long * (0.8 + dice(i, 7) * 0.4), big: big * (1.3 + dice(i, 9) * 1.1), up: 0.5 + dice(i, 2) }); } }
  step(dt: number) { this.puffs = this.puffs.filter((p) => { p.t += dt; const k = clamp(p.t / p.long); p.o.scale.setScalar(Math.max(0.01, p.big * Math.sqrt(k))); p.o.position.y += p.up * dt; p.o.quaternion.copy(this.g.cam.quaternion); p.o.rotateZ(p.o.userData.turn); p.o.material.opacity = 0.9 * (1 - k); if (k < 1) return true; p.o.removeFromParent(); p.o.material.dispose(); return false; }); }
  /** rock: a block whose skin goes in and out */
  rock(x: number, y: number, z: number, w: number, h: number, d: number, seed = 1, c = [0x8d8478, 0x6f675d, 0x9a9184]) { const a = Math.max(2, Math.round(w / 5)), b = Math.max(2, Math.round(h / 6)), e = Math.max(2, Math.round(d / 5)), G = new THREE.BoxGeometry(w, h, d, Math.min(a, 14), Math.min(b, 26), Math.min(e, 30)), p = G.getAttribute('position'); for (let i = 0; i < p.count; i++) { const X = p.getX(i), Y = p.getY(i), Z = p.getZ(i), n = Math.sin(X * 0.31 + seed) + Math.sin(Y * 0.23 + seed * 2.1) + Math.sin(Z * 0.27 + seed * 3.7) + Math.sin((X + Y + Z) * 0.61 + seed), k = 1 - 0.11 * (n + 4) / 4; /* inwards only: the block is its hard edge */ p.setXYZ(i, X * k, Y, Z * k); } this.far(G, (u, v, q) => c[Math.floor(Math.abs(Math.sin(v * 0.35 + u * 0.05 + q * 0.04 + seed)) * 2.99)], x, y + h / 2, z); }
  free() { this.root.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.geometry.dispose(); for (const q of [m.material].flat()) q.dispose(); } }); this.card.dispose(); this.soft?.dispose(); this.soft = null; this.root.removeFromParent(); }
}
/** something your two hands can take hold of that nobody throws: it hangs beside you, and when a hand opens it hangs there again */
export class Grips { all: Flyer[] = []; constructor(private g: Game) { }
  add(id: string, side: Side, at: V3, by = 'thing') { const f = this.g.h.add(id, at, V(), by, { g: 0, hang: 0, side, r: 0.05 }); this.all.push(f); return f; }
  step() { for (const f of this.all) if (f.state === 'fly' && f.hang === undefined) { f.hang = 0; f.v = { x: 0, y: 0, z: 0 }; } }
  clear() { for (const f of this.all) this.g.h.drop(f); this.all = []; } }
export const held = (g: Game) => ({ L: !!g.h.hand.left.has, R: !!g.h.hand.right.has });
/** somebody turns to a direction, not in one picture */
export const face = (g: Game, w: Who, x: number, z: number, dt: number) => { const p = g.people.get(w)!, e = wrap(Math.atan2(x - p.pos.x, z - p.pos.z) - p.yaw); p.yaw += clamp(e, -4 * dt, 4 * dt); return Math.abs(e) < 0.05; };
/** the view turns by itself to a place, unless he turns it */
export const see = (g: Game, x: number, y: number, z: number, dt: number, k = 2.5) => { if (g.thumbs.idle < 0.8) return; const e = g.cam.position, a = wrap(Math.atan2(x - g.you.pos.x, z - g.you.pos.z) - g.eye.yaw), p = Math.atan2(y - (g.you.pos.y + 1.55), Math.hypot(x - g.you.pos.x, z - g.you.pos.z)); void e; g.eye.yaw += a * Math.min(1, dt * k); g.eye.pitch += (clamp(p, -0.7, 0.6) - g.eye.pitch) * Math.min(1, dt * k); };
/** a camera of the scene's own; gives it back when called */
export function camera(g: Game, put: (cam: THREE.PerspectiveCamera, dt: number) => void) { const e = g.eye as unknown as { update?: unknown }; e.update = (dt: number) => { put(g.cam, dt); g.cam.updateProjectionMatrix(); g.cam.updateMatrixWorld(); }; return () => { delete e.update; g.eye.snap(); g.cam.up.set(0, 1, 0); }; }
/** the splinter goes into the left hand and no other, so that the right one stays free; and nobody can throw it */
export function leftOnly(g: Game, id: string) { const h = g.h, was = h.close.bind(h), send = h.send.bind(h); h.close = (s, f) => { if (s === 'right' && f.id === id) { h.hand.right.pressed = null; return; } was(s, f); }; h.send = (s) => { const q = h.hand[s]; if (q.has?.id === id) { /* a flick is only a thumb that came up */ if (!g.thumbs.fingers.some((f) => f.side === s)) { q.finger = -1; q.let = 0.2; } return; } send(s); }; }
/** no SEND over this hand, whatever it holds */
export function noSendButton(side: Side, off: boolean) { const e = document.querySelector('.ib')?.children[side === 'left' ? 3 : 4] as HTMLElement | undefined; if (e) e.style.display = off ? 'none' : ''; }
