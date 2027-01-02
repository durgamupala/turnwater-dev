import * as THREE from 'three';
import type { Film } from '../../inch/film';
import { OUTDOORS, type Outdoors } from '../../inch/places/light';
import { LateLook } from '../late/look_late';
import { setMood } from '../mood';
import type { Sim, Work } from '../sim';
import { bagWall } from '../../foot/sandbags';
import { block, cannon, chunkOf, mesh, nothing, put, rand, rod, tone, V, wheel, type Made } from '../things';
import type { View } from '../view';
import type { World } from '../world';
import { DaylightLook } from './look_daylight';
import { HEAP, NEXT, PILES, SITES, type Mend, type Site } from './mend';
/* The last hour of daylight and the night: the light going, the heaps getting smaller, what's built and what's added to it, the bell on its post, fires in the street, and the Late. */
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** the sun low in the west, behind the storm */ const DUSK: Outdoors = { dir: V(-0.80, 0.34, 0.30).normalize(), sun: { color: C(1, 0.62, 0.34), power: 3.9 }, env: 0.7, eye: 1.14,
  sky: { zenith: C(0.06, 0.09, 0.20), mid: C(0.20, 0.20, 0.30), low: C(0.82, 0.42, 0.22), glow: C(1.7, 0.80, 0.32), disc: C(50, 28, 12), cloudLit: C(1.05, 0.52, 0.30), cloudDark: C(0.13, 0.12, 0.17), ground: C(0.10, 0.09, 0.08), cover: 0.62, seed: 5.4, scale: 0.9 },
  air: { cool: C(0.20, 0.22, 0.30), warm: C(0.72, 0.42, 0.24), haze: 0.0026, from: 0 }, walls: { sky: C(0.42, 0.40, 0.48), noon: 0.25, lamps: 0.8 }, hills: [C(0.09, 0.08, 0.10), C(0.34, 0.26, 0.28)] };
/** a high moon behind his left shoulder, so that whoever comes in by the gate is lit */ const DARK: Outdoors = { dir: V(0.50, 0.74, -0.45).normalize(), sun: { color: C(0.62, 0.77, 1), power: 3.1 }, env: 0.62, eye: 1.42,
  sky: { zenith: C(0.0045, 0.0075, 0.015), mid: C(0.012, 0.018, 0.031), low: C(0.040, 0.053, 0.074), glow: C(0.15, 0.18, 0.23), disc: C(26, 29, 34), cloudLit: C(0.20, 0.235, 0.29), cloudDark: C(0.010, 0.013, 0.021), ground: C(0.02, 0.022, 0.028), cover: 0.60, seed: 8.3, scale: 1.0 },
  air: { cool: C(0.026, 0.036, 0.054), warm: C(0.10, 0.12, 0.155), haze: 0.0050, from: 6 }, walls: { sky: C(0.12, 0.15, 0.23), noon: 0, lamps: 1 }, hills: null };
/** the sun comes up behind you and shines out through the gate */ const DAWN: Outdoors = { ...DUSK, dir: V(0.88, 0.31, 0.22).normalize(), sun: { color: C(1, 0.74, 0.50), power: 4.6 }, env: 0.85, eye: 1.08, walls: { sky: C(0.5, 0.52, 0.6), noon: 0.25, lamps: 0.3 } };
const FIRE = [V(3.4, 0, 5.3), V(18.4, 0, -5.7), V(-6.2, 0, -5.2)];
export class MendLook {
  late: LateLook; private root = new THREE.Group(); private pads = new Map<Site, THREE.Object3D>(); private heaps: THREE.Object3D[][] = []; private store: THREE.Object3D[] = []; private more = new Map<string, THREE.Object3D>(); private bell = new THREE.Group(); private light = ''; private t = 0; private fires: THREE.Object3D[] = []; private gateWas = false; private before: DaylightLook | null = null;
  constructor(private S: Sim, private M: Mend, private view: View, private world: World, private film: Film) { this.late = new LateLook(view, { all: [], melts: [], t: 0 } as never); }
  load() {
    const K = this.world.stuff, R = rand(77), one = (f: (m: Made) => void, n: string) => { const m = nothing(); f(m); const o = mesh(m, K, n); this.root.add(o); return o; };
    /* armfuls: each lies on the others, the last taken first */ const arm = (k: string, i: number, m: Made) => { if (k === 'wood') for (let j = 0; j < 4; j++) m.wood.push(tone(put(block(1.7 + R() * 0.5, 0.07, 0.17, 1.1, i * 7 + j), (R() - 0.5) * 0.12, 0.045 + i * 0.075, -0.33 + j * 0.21, 0, (i % 2 ? 0.16 : -0.08) + (R() - 0.5) * 0.05, 0), 0xa98f6c, 0.75 + R() * 0.4)); else if (k === 'stone') for (let j = 0; j < 4; j++) m.stone.push(chunkOf(0.34 + R() * 0.12, R, i * 5 + j, V(-0.45 + (j % 2) * 0.55 + (R() - 0.5) * 0.1 + (i > 1 ? 0.12 : 0), 0.13 + Math.floor(i) * 0.2, -0.28 + Math.floor(j / 2) * 0.5))); else for (let j = 0; j < 5; j++) m.iron.push(tone(rod(V(-0.8, 0.05 + i * 0.09, -0.25 + j * 0.12), V(0.8, 0.05 + i * 0.09, -0.25 + j * 0.12 + (R() - 0.5) * 0.1), 0.028, 0.028, 8), 0x5c5a56)); };
    PILES.forEach((p, a) => { const l: THREE.Object3D[] = []; for (let i = 0; i < p.n; i++) { const o = one((m) => arm(p.k, i, m), 'pile'); o.position.set(p.x, 0, p.z); o.rotation.y = a * 1.3; l.push(o); } this.heaps.push(l); });
    (['wood', 'stone', 'iron'] as const).forEach((k, q) => { for (let i = 0; i < 4; i++) { const o = one((m) => arm(k, i, m), 'store'); o.position.set(HEAP.x - 1.0, 0, HEAP.z - 1.9 + q * 1.5); o.userData = { k, i }; this.store.push(o); } });
    /* what's added to what stands there already */ const add = (n: string, f: (m: Made) => void) => this.more.set(n, one(f, n));
    add('gate2', (m) => { for (const y of [0.55, 1.5, 2.5]) m.iron.push(tone(put(block(0.05, 0.16, 4.2, 1), -9.2, y, 0), 0x3f3d3a)); for (const y of [0.55, 1.5, 2.5]) for (let z = -1.9; z <= 1.9; z += 0.38) m.iron.push(tone(put(block(0.09, 0.06, 0.06, 1), -9.17, y, z), 0x55524d)); }); add('gate3', (m) => { for (const s of [-1, 1]) for (let j = 0; j < 4; j++) for (let i = 0; i < 3 - Math.floor(j / 2); i++) m.stone.push(tone(put(block(0.62, 0.4, 0.62, 3.2, i * 4 + j, true), -8.55 + i * 0.05, 0.2 + j * 0.4, s * (1.85 - i * 0.6 + (j % 2) * 0.12)), 0xb9b4a8, 0.8 + R() * 0.3)); });
    add('tower2', (m) => { for (const s of [-1, 1]) m.wood.push(tone(put(block(2.9, 0.75, 0.07, 1.1, 9 + s), -1.5, 5.5, -4.3 + s * 1.42), 0xa58f70)); for (let i = 0; i < 7; i++) m.wood.push(tone(put(block(0.3, 0.04, 0.06, 1), -0.05, 0.5 + i * 0.68, -4.3), 0x8d7a5e)); }); add('tower3', (m) => { for (const s of [-1, 1]) m.iron.push(tone(rod(V(-1.5 + s * 0.35, 6.2, -3.3), V(-1.5 + s * 0.35, 6.2, -2.2), 0.05, 0.04, 12), 0x3c423c)); m.iron.push(tone(put(block(1.7, 0.5, 0.03, 1), -1.5, 5.95, -2.85), 0x4a5148)); });
    add('cannon2', (m) => { for (const z of [-1.45, 1.45]) m.wood.push(tone(put(block(0.9, 0.5, 0.42, 1.1, 5), 7.5, 0.25, -1.9 + z * 0.75), 0x9c8465)); for (let i = 0; i < 5; i++) m.iron.push(tone(rod(V(7.2 + i * 0.13, 0.5, -0.82), V(7.2 + i * 0.13, 0.86, -0.82), 0.05, 0.02, 12), 0x55503f)); }); add('cannon3', (m) => { const q = nothing(); cannon(q); const T = new THREE.Matrix4().makeRotationY(Math.PI).setPosition(6.2, 0, 0.55); for (const k of ['wood', 'iron', 'stone', 'flat'] as const) for (const g of q[k]) { g.applyMatrix4(T); m[k].push(g); } }); void wheel;
    { const o = bagWall({ x: 14.6, z: 0.4, hx: 0.4, hz: 1.9, y1: 1.05 }, 0, 31); o.castShadow = o.receiveShadow = true; this.root.add(o); this.more.set('post1', o); } { const o = bagWall({ x: 17.0, z: -3.6, hx: 0.4, hz: 1.0, y1: 1.05 }, 0, 32); o.castShadow = o.receiveShadow = true; this.root.add(o); this.more.set('post2', o); }
    { /* the bell post */ const m = nothing(); m.wood.push(tone(put(block(0.24, 3.4, 0.24, 1.2, 3), 0, 1.7, 0), 0x86725a), tone(put(block(0.16, 0.16, 1.5, 1.2, 4), 0, 3.3, -0.5), 0x86725a), tone(rod(V(0, 2.6, -0.05), V(0, 3.24, -0.7), 0.05, 0.05, 6), 0x7a6852)); const g = new THREE.Group(); g.add(mesh(m, K, 'bellpost')); const b = nothing(); b.iron.push(tone(new THREE.LatheGeometry([[0.02, 0], [0.1, -0.02], [0.17, -0.12], [0.2, -0.32], [0.27, -0.5], [0.3, -0.56], [0.27, -0.56], [0.17, -0.32], [0.02, -0.06]].map(([x, y]) => new THREE.Vector2(x, y)), 28).toNonIndexed(), 0x9a7440), tone(rod(V(0, -0.06, 0), V(0, -0.5, 0), 0.02, 0.045, 10), 0x4a4744)); this.bell.add(mesh(b, K, 'bell')); this.bell.position.set(0, 3.2, -0.95); g.add(this.bell); g.position.set(10.6, 0, 4.2); this.root.add(g); this.more.set('bell1', g); }
    { const glow = new THREE.MeshStandardMaterial({ color: 0xE9B44C, emissive: 0xE9B44C, emissiveIntensity: 0.8, transparent: true, opacity: 0.4, depthWrite: false }); for (const s of NEXT) { const q = SITES[s], o = new THREE.Mesh(new THREE.RingGeometry(0.8, 0.95, 40).rotateX(-Math.PI / 2), glow); o.position.set(q.at.x, 0.06, q.at.z); o.renderOrder = 3; this.pads.set(s, o); this.root.add(o); } }
    for (const p of FIRE) { const o = one((m) => { for (let i = 0; i < 6; i++) { const a = i * 1.05; m.wood.push(tone(rod(V(Math.cos(a) * 0.55, 0.05, Math.sin(a) * 0.55), V(Math.cos(a + 2.7) * 0.12, 0.5, Math.sin(a + 2.7) * 0.12), 0.055, 0.05, 8), 0x3b322a)); } }, 'fire'); o.position.copy(p); this.fires.push(o); }
    this.before = new DaylightLook(this.world); this.root.visible = false; this.world.root.add(this.root); this.world.root.add(this.late.group);
  }
  /** the hour of the day */ private hour(k: 'S2' | 'dusk' | 'dark' | 'dawn') { if (this.light === k || !this.light && k === 'S2') return; const film = this.film; if (k === 'S2') { film.set('S2'); setMood(film); } else { OUTDOORS.S6 = k === 'dusk' ? DUSK : k === 'dawn' ? DAWN : DARK; film.set('S6'); setMood(film); if (k === 'dark') film.sun.color.setRGB(0.62, 0.77, 1); film.all.intensity = k === 'dark' ? 0.55 : 0.75; } this.light = k; this.view.air = k === 'dark' ? 0.09 : k === 'dusk' || k === 'dawn' ? 0.8 : 1; this.view.lit(k === 'dark' ? [0.10, 0.13, 0.19] : k === 'dusk' || k === 'dawn' ? [0.8, 0.55, 0.38] : null); }
  update(dt: number) {
    const S = this.S, M = this.M, day = S.phase === 'p_mend', night = S.phase === 'p_night', on = day || night || S.phase === 'won' && this.light === 'dawn'; this.t += dt; this.root.visible = on; this.late.group.visible = night; this.before?.update(M.light, day);
    if (!on) { if (this.light && this.light !== 'S2') { this.hour('S2'); this.light = ''; this.done(); } return; }
    if (day) this.hour('dusk'); else if (night) this.hour(M.st === 'dawn' && M.t > 2 || M.st === 'end' ? 'dawn' : 'dark');
    if (M.late) { (this.late as unknown as { late: unknown }).late = M.late; this.late.update(dt); }
    for (const s of ['gate', 'tower', 'cannon'] as Work[]) if (M.lv[s] && !this.view.works[s]) this.view.build(s, !M.built.includes(s)); M.built.length = 0;
    /* the gate that gave way isn't there any more */ { const g = this.view.works.gate, up = M.up(); if (g) { g.visible = up; if (up !== this.gateWas) this.gateWas = up; } }
    for (const [n, o] of this.more) { const s = n.slice(0, -1) as Site; o.visible = (M.lv[s] ?? 0) >= Number(n.slice(-1)) && (s !== 'gate' || M.up()); }
    this.heaps.forEach((l, i) => l.forEach((o, k) => { o.visible = day && k < M.piles[i]; })); for (const o of this.store) { const u = o.userData as { k: 'wood'; i: number }; o.visible = S.loot[u.k] > u.i * 40 + 5; }
    for (const [s, o] of this.pads) { const c = SITES[s].lv[M.lv[s] ?? 0]; o.visible = day && !!c && S.loot.wood >= c.wood && S.loot.stone >= c.stone && S.loot.iron >= c.iron; o.scale.setScalar((s === 'bell' ? 0.7 : 1.9) * (1 + 0.05 * Math.sin(this.t * 4))); }
    this.bell.rotation.x = M.ring < 6 ? Math.sin(M.ring * 6.5) * 0.45 * Math.exp(-M.ring * 0.5) : 0;
    /* fires in iron baskets: they show who comes */ for (const p of FIRE) if (Math.random() < 0.55) this.view.puffs.add({ p: p.clone().add(V((Math.random() - 0.5) * 0.4, 0.35, (Math.random() - 0.5) * 0.4)), v: V(0.1, 1.5, 0.05), life: 0.7, size: 0.42, grow: 0.5, col: C(4.2, 1.7, 0.45), a: 0.9, kind: 1 });
  }
  /** he goes to another mission: its own light is already on its way */ leave() { if (!this.light) return; this.light = ''; this.view.air = 1; this.view.lit(null); this.done(); this.root.visible = false; }
  private done() { for (const o of this.more.values()) o.visible = false; }
}
