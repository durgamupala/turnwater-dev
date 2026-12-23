import * as THREE from 'three';
import { airOn, type Puffs, rnd } from './cine';
import { Crowd } from './crowd';
import { flagCloth } from './fields';
import { box, cyl, gunGeo, join, part, solid } from './geo';
import { loadKit } from './kit';
import { groundAt, STREET, track } from './place';
import type { Rides } from './rides';
import { load as saved, type Site } from './worldsave';

/* The street between your door and the clock tower, with somebody in it: neighbours in the lane while you have breakfast, your men
   forming up in the square, and whatever your people built last night standing where you ride past it. People stay 17 m off or more. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
type Made = 'battery' | 'jets2' | 'armoured';
const MADE: Record<Made, { ride: string; home: string; look: THREE.Vector3 }> = {
  battery: { ride: 'Built last night: your own field guns.', home: 'Your people built field guns in the night. One stands in the lane.', look: V(-13, 1.2, 194) },
  jets2: { ride: 'Built last night: two biplanes.', home: 'Your people built two biplanes in the night. Look over the clock tower.', look: V(-24, 30, 168) },
  armoured: { ride: 'Built last night: the armoured train.', home: 'Your people plated a train in the night. It waits by the square.', look: V(1, 2.6, 196) },
};
const SEEN = 'day.seen', seen = (): string[] => { try { return JSON.parse(localStorage.getItem(SEEN) ?? '[]') as string[]; } catch { return []; } };

export class Street {
  root = new THREE.Group(); private crowd?: Crowd; private men: number[] = []; private town: { id: number; x: number; z: number; r: number; w: number; t: number }[] = []; private pass: { id: number; dx: number; dz: number; s: number }[] = []; private px = -58; private rest = 0; private t = 0;
  private has = new Set<Made>(); private fresh: Made | null = null; private told = false; private planes: { o: THREE.Object3D; prop?: THREE.Object3D; lag: number }[] = []; private cars: THREE.Object3D[] = []; private puffT = 0; private gazeT = 0;
  constructor(private rides: Rides, private puffs: Puffs) { }

  async load() {
    const c = this.crowd = await Crowd.load('next/army.bin', { near: { url: 'next/soldier.bin', map: 'next/soldier.webp' }, max: 110, shadowFar: 60, budget: 1.6e5 }); airOn(c.group); this.root.add(c.group);
    // sixty of your men, drawn up beside the line, looking north to where the fight will be
    for (let i = 0; i < 56; i++) { const id = c.add('soldier', { coat: [0x33508c, 0x2c467c, 0x3c5a98][i % 3], gear: 0x6a5238 }); this.men.push(id); }
    const coat = [0xc05a3c, 0x5f8fa8, 0xd8c8a8, 0xd09a4a, 0x8aa06a, 0x9a4a4a, 0x6a86b0]; for (let i = 0; i < 18; i++) this.town.push({ id: c.add('civilian', { coat: coat[i % 7], gear: 0x8a6a4a }), x: -24 + (i * 7.3) % 19, z: 216 + (i * 5.1) % 17, r: 1.5 + (i % 4), w: i % 3 ? 0 : 0.35, t: i * 1.7 });
    this.market(); for (let i = 0; i < 9; i++) this.town.push({ id: c.add('civilian', { coat: coat[(i * 3) % 7], gear: 0x8a6a4a }), x: -74.5 + i * 2.35, z: 181.6 + (i * 1.7) % 1.6, r: 1.6, w: i % 4 === 1 ? 0.3 : 0, t: i * 2.3 + 40 });
    for (const [dx, dz, s, k] of [[0, 0, 1.0, 0x5f7f9a], [-0.75, 0.15, 0.94, 0xb05a40], [-0.2, 0.75, 0.66, 0xd0a24a]]) this.pass.push({ id: c.add('civilian', { coat: k, gear: 0x7a5a3a, scale: s }), dx, dz, s: k });
    { const g = [part(cyl(0.06, 0.08, 7, 8), 0x4a3524, { p: [0, 3.5, 0] }), part(new THREE.SphereGeometry(0.13, 10, 8), 0xc9983e, { p: [0, 7.05, 0] })], y = groundAt(-7, 206.5), o = new THREE.Mesh(join(g), solid({ rough: 0.7, metal: 0.1, wear: 0.3 })); o.position.set(-7, y, 206.5); o.castShadow = true; const f = flagCloth(3.4, 2.1, 0); f.position.set(-7, y + 5.7, 206.5); airOn(o); airOn(f); this.root.add(o, f); }
    await this.grow();
  }
  /** a row of market stalls under striped cloth, straight ahead as you ride down the street */
  private market() {
    const g: THREE.BufferGeometry[] = [], cols = [[0xb8402c, 0xe9dfc8], [0x3f6f8c, 0xe9dfc8], [0x5f7f46, 0xe9dfc8], [0xc98a2a, 0xe9dfc8]], food = [0xa8301e, 0xd08a20, 0x6f8f3a, 0xd8c08a, 0x7a3a56];
    for (let k = 0; k < 4; k++) { const x = -73 + k * 5.4, z = 179, y = groundAt(x, z), P = (a: number, b: number, c: number): [number, number, number] => [x + a, y + b, z + c]; for (const a of [-1.7, 1.7]) for (const c of [-0.9, 0.9]) g.push(part(box(0.09, c > 0 ? 2.15 : 2.7, 0.09), 0x5a4028, { p: P(a, c > 0 ? 1.07 : 1.35, c) })); g.push(part(box(3.6, 0.07, 1.3), 0x8a6238, { p: P(0, 0.92, 0.3) }), part(box(3.6, 0.75, 0.05), 0x6f4c2c, { p: P(0, 0.5, 0.93) }));
      for (let i = 0; i < 9; i++) { const a = -1.8 + i * 0.45, col = cols[k][i % 2]; g.push(part(box(0.45, 0.04, 2.35), col, { p: P(a, 2.44, 0.05), r: [0.25, 0, 0] }), part(box(0.45, 0.26, 0.03), col, { p: P(a, 2.02, 1.2) })); }
      for (let i = 0; i < 5; i++) { const a = -1.4 + i * 0.7; g.push(part(box(0.6, 0.16, 0.8), 0x9a7446, { p: P(a, 1.03, 0.35), r: [0.18, 0, 0] })); for (let j = 0; j < 9; j++) g.push(part(new THREE.IcosahedronGeometry(0.105, 0), new THREE.Color(food[(i + k) % 5]).multiplyScalar(0.8 + (j % 3) * 0.2), { p: P(a - 0.19 + (j % 3) * 0.19, 1.17 - Math.floor(j / 3) * 0.045, 0.1 + Math.floor(j / 3) * 0.24), r: [j, k, i] })); } }
    const m = new THREE.Mesh(join(g), solid({ rough: 0.9, metal: 0, wear: 0.25 })); m.castShadow = m.receiveShadow = true; airOn(m); this.root.add(m);
  }
  /** set out what the save says was built; call each morning */
  async grow() {
    const b = saved().built.filter((k): k is Made & Site => k in MADE), old = seen(), nu = b.filter((k) => !old.includes(k)); this.fresh = nu[nu.length - 1] ?? null; this.told = false; this.px = -58; this.rest = 0;
    if (b.includes('battery') && !this.has.has('battery')) { this.has.add('battery'); const y = groundAt, steel = solid({ rough: 0.45, metal: 0.6, wear: 0.4 }), g = [[-13, 187, 0.05], [-13.4, 191.6, -0.04], [-13, 196.2, 0.03], [-13.3, 200.8, 0], [-49.4, 236.4, 0.55]].map(([x, z, a]) => gunGeo().scale(1.15, 1.15, 1.15).rotateY(a).translate(x, y(x, z) + 0.02, z)); for (const [x, z] of [[-14.9, 189], [-15.2, 193.6], [-15, 198.4], [-47.6, 235.2]]) g.push(part(box(0.9, 0.5, 0.6), 0x5a4630, { p: [x, y(x, z) + 0.25, z], r: [0, 0.3, 0] }), part(box(0.9, 0.5, 0.6), 0x6a5236, { p: [x + 0.1, y(x, z) + 0.75, z], r: [0, 0.1, 0] })); const m = new THREE.Mesh(join(g), steel); m.castShadow = m.receiveShadow = true; airOn(m); this.root.add(m); }
    if (b.includes('armoured') && !this.has.has('armoured')) { this.has.add('armoured'); const kit = await loadKit(); for (const n of ['gunwagon', 'gunwagon', 'wagon'] as const) { const m = new THREE.Mesh(kit[n].g, kit[n].mat()), o = new THREE.Group(); m.castShadow = m.receiveShadow = true; o.add(m); airOn(o); this.cars.push(o); this.root.add(o); } }
    if (b.includes('jets2')) this.has.add('jets2');
  }
  /** what to say as the day begins, if something new went up */
  get news() { return this.fresh ? MADE[this.fresh].home : null; }

  /** still = the player is at breakfast indoors, so the neighbours may walk by; road = where you are riding to */
  update(dt: number, cam: THREE.PerspectiveCamera, px: number, still: boolean, road: 'tower' | 'train' | null, say: (s: string, t: number) => void) {
    this.t += dt; const c = this.crowd, e = cam.position; if (!c) return;
    const near = Math.hypot(e.x + 30, e.z - 205) < 120; c.group.visible = near; const y = groundAt;
    this.men.forEach((id, i) => { const x = -8.6 + (i % 4) * 1.25, z = 181 + Math.floor(i / 4) * 1.75; c.set(id, x, y(x, z), z, (i * 7 % 5 - 2) * 0.03, 'Ready', this.t * 0.8 + i * 0.37); });
    for (const p of this.town) { if (p.w) { const a = this.t * p.w / p.r * 2 + p.t, x = p.x + Math.sin(a) * p.r, z = p.z + Math.cos(a) * p.r; c.set(p.id, x, y(x, z), z, a + Math.PI / 2, 'Walk', this.t * 1.0 + p.t); } else c.set(p.id, p.x, y(p.x, p.z), p.z, p.t >= 40 ? Math.PI : Math.atan2(-18 - p.x, 194 - p.z) + Math.sin(p.t) * 0.5, 'Stand', this.t + p.t); }
    // a family of three goes by outside, again and again, but only while you are busy at the stove
    if (this.rest > 0) { if (still) this.rest -= dt; if (this.rest <= 0) this.px = -76; } else if ((this.px += dt * 1.15) > -31) this.rest = 6; const out = this.rest > 0 || !still && Math.hypot(e.x - this.px, e.z - 240.6) < 16;
    for (const p of this.pass) { const x = this.px + p.dx, z = 240.6 + p.dz; c.set(p.id, x, out ? -60 : y(x, z), z, Math.PI / 2, 'Walk', this.t * (c.stride.Walk ? 1.15 / c.stride.Walk : 1) * (c.stride.Walk ? 1 : 1) + p.dx); }
    if (near) c.update(cam, dt, px);
    // the plated wagons stand behind the engine in the square, and go where it goes
    const tr = this.rides.all.find((r) => r.k.id === 'train'); if (this.cars.length) { if (tr && !tr.taken && tr.k.spot[0] === 0) { tr.k.spot = [22, 0, 0]; if (tr.parked) tr.home(); }   // at the platform, where the square can see it
      const s = tr ? tr.s : 0, a = V(), b = V(); this.cars.forEach((o, i) => { const m = s - 9.2 - i * 9.15; track(m + 3, a); track(m - 3, b); o.position.copy(a).add(b).multiplyScalar(0.5); o.position.y -= 0.02; o.rotation.set(-Math.atan2(a.y - b.y, 6), Math.atan2(a.x - b.x, a.z - b.z), 0, 'YXZ'); o.visible = !!tr; }); if (tr?.parked && near && (this.puffT -= dt) < 0) { this.puffT = 0.35; const q = track(s + 2.9); this.puffs.add({ p: V(q.x, q.y + 4.1, q.z), v: V(rnd(-0.3, 0.3), rnd(1.4, 2.2), rnd(-0.3, 0.3)), life: 4, size: 0.5, grow: 3.4, up: 0.5, drag: 0.6, col: new THREE.Color(0.5, 0.49, 0.48), a: 0.3 }); } }
    // two biplanes wheel round the clock tower
    if (this.has.has('jets2')) { if (!this.planes.length) { const r = this.rides.all.find((q) => q.k.id === 'plane'); if (r) for (const lag of [0, 0.42]) { const o = r.body.clone(true); o.position.set(0, 0, 0); o.traverse((x) => { x.castShadow = false; }); const w = new THREE.Group(); w.add(o); this.root.add(w); this.planes.push({ o: w, lag }); } }
      for (const p of this.planes) { const a = this.t * 0.36 - p.lag, R = 46 + p.lag * 14, x = -24 + Math.sin(a) * R, z = 168 + Math.cos(a) * R; p.o.position.set(x, 41 + Math.sin(a * 1.7) * 3 + p.lag * 12, z); p.o.rotation.set(0, a + Math.PI / 2, -0.42, 'YXZ'); p.o.visible = !this.rides.cur?.air; } }
    // the ride: once, as the square opens up, your head turns to the new thing and you are told what it is
    if (road && this.fresh && !this.told) { const h = this.rides.cur!.o.position, k = STREET[this.fresh === 'jets2' ? 78 : 90]; if (road === 'train' ? h.x > (this.fresh === 'armoured' ? -40 : -50) : Math.hypot(h.x - k[0], h.z - k[1]) < 5) { this.told = true; this.gazeT = 3.6; say(MADE[this.fresh].ride, 4.5); try { localStorage.setItem(SEEN, JSON.stringify([...new Set([...seen(), ...saved().built])])); } catch { /* private */ } } }
    if (road && this.gazeT <= 0 && !(this.fresh === 'jets2')) { const h = this.rides.cur!.o.position; if (h.x > -55 && h.z < 200) this.rides.gaze = V(-9, groundAt(-9, 194) + 1.6, 194); }   // then your men, drawn up and waiting
    if (this.gazeT > 0) { this.gazeT -= dt; if (this.fresh) { const g = road === 'train' && this.fresh !== 'jets2' ? this.fresh === 'armoured' ? V(1, 2.6, 250) : V(-49.4, 1.2, 236.4) : MADE[this.fresh].look; this.rides.gaze = V(g.x, groundAt(g.x, g.z) + g.y, g.z); } }
  }
}
