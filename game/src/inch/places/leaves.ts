import * as THREE from 'three';
import { DOORS, FACE, TURN, leaf, room, type Door } from '../things/doors';
import { own } from './cut';
import { carve, type Block } from './knife';
import { build, inner, place, RoomStuff, type Stock } from './rooms';
import type { Walls } from './walls';
/* The street's sixteen front doors: cut out of the baked houses, hung on hinges, with a room behind each. A room is made when you come near, a few points a picture, and drawn only while its door is ajar or its glass is close. */
const PANE = 18.5, NEAR = 7.5, SOON = 16;
interface Hung { o: Door; group: THREE.Group; pivots: [THREE.Group, number][]; /** the drawn shop behind the glass, for far off */ painted: THREE.Mesh | null; glass: THREE.Mesh | null; backs: THREE.Mesh[]; room: THREE.Mesh | null; make: Generator<void, THREE.Mesh> | null; k: { value: number }; far: number }
export class Leaves {
  /** where the eye was last drawn from */ readonly eye = new THREE.Vector3(1e6, 0, 0);
  private hung = new Map<string, Hung>(); readonly root = new THREE.Group(); private S!: RoomStuff; private got = new Map<string, (THREE.Mesh | null)[]>();
  constructor(private W: Walls) { this.root.name = 'doors'; }
  /** before a piece of the street is parted into houses */ readonly first = (m: THREE.Mesh) => { m.updateMatrixWorld(true); m.geometry.computeBoundingBox(); const all = DOORS.flatMap((o) => this.blocks(o)), { parts: l, lists } = carve(m, all.map((a) => a.b)); let i = 0; for (const o of DOORS) for (const a of this.blocks(o)) { const q = l[i++]; if (!q) continue; if (a.n === 'gone') { q.geometry.dispose(); continue; } const k = o.id + ':' + a.n, was = this.got.get(k) ?? []; was.push(q); this.got.set(k, was); }
    /* all shut leaves of a piece are one draw; a leaf stands by itself only while you are near it or it is ajar */ i = 0; const from: number[] = [], where: [string, number, number][] = []; for (const o of DOORS) for (const a of this.blocks(o)) { const l_ = lists[i++]; if (a.n === 'gone' || !l_.length) continue; where.push([o.id, from.length, l_.length]); for (const x of l_) from.push(x); } if (!from.length) return; const g = own(m.geometry, from), q = new THREE.Mesh(g, m.material); q.applyMatrix4(m.matrixWorld); g.computeBoundingSphere(); q.name = 'doors_shut'; q.receiveShadow = true; this.root.add(q); this.shut.push({ g, all: g.index!.array.slice() as Uint16Array, where }); };
  private shut: { g: THREE.BufferGeometry; all: Uint16Array | Uint32Array; where: [string, number, number][] }[] = []; private alone = '-';
  /** which leaves stand by themselves now */ private sort() { const l = [...this.hung.values()].filter((h) => h.group.visible).map((h) => h.o.id).join(); if (l === this.alone) return; this.alone = l; for (const s of this.shut) { const I = s.g.index!; let n = 0; for (const [id, f, c] of s.where) if (!this.hung.get(id)?.group.visible) for (let i = f; i < f + c; i++) I.array[n++] = s.all[i]; s.g.setDrawRange(0, n); I.needsUpdate = true; } }
  private blocks(o: Door): { n: string; b: Block }[] {
    const l = leaf(o), B = (n: string, u0: number, u1: number, v0: number, v1: number, d0: number, d1: number) => { const a = o.side * (FACE + o.back + d0), b = o.side * (FACE + o.back + d1); return { n, b: { lo: [o.x + u0, v0, Math.min(a, b)], hi: [o.x + u1, v1, Math.max(a, b)] } }; }, r = room(o), /* a dark board stood behind every door: the room is there now */ gone = B('gone', r.u0 - 0.05, r.u1 + 0.05, r.v0 - 0.3, r.v1 + 0.02, l.d + 0.005, r.d1 + 0.02);
    if (o.shop) return [gone, B('l', -l.half, -0.335, l.lo, l.hi, 0.84, l.d + 0.005), B('r', 0.335, l.half, l.lo, l.hi, 0.84, l.d + 0.005), B('low', -0.335, 0.335, l.lo, 1.07, 0.84, l.d + 0.005), B('top', -0.335, 0.335, 2.25, l.hi, 0.84, l.d + 0.005), B('pane', -0.335, 0.335, 1.07, 2.25, 0.84, l.d + 0.005)];
    return o.two ? [gone, B('l', -l.half, 0, l.lo, l.hi, l.d - 0.2, l.d + 0.005), B('r', 0, l.half, l.lo, l.hi, l.d - 0.2, l.d + 0.005)] : [gone, B('l', -l.half, l.half, l.lo, l.hi, l.d - 0.2, l.d + 0.005)];
  }
  done(stock: Stock, goods: THREE.Texture, sky: { value: THREE.Color }) {
    this.S = new RoomStuff(stock, goods, sky); this.W.keep(this.S.mat); this.W.keep(this.S.glass);
    for (const o of DOORS) { const l = leaf(o), group = new THREE.Group(), k = { value: 0 }, h: Hung = { o, group, pivots: [], painted: null, glass: null, backs: [], room: null, make: null, k, far: 1e9 }; group.name = o.id; this.root.add(group);
      for (const [n, s] of o.two ? [['l', -1], ['r', 1]] as const : [['', -1]] as const) { const p = new THREE.Group(), x = o.x + s * l.half, z = o.side * (FACE + o.back + l.d); p.position.set(x, 0, z); group.add(p); h.pivots.push([p, s * o.side * TURN]); const hang = (m: THREE.Mesh) => { m.updateMatrix(); m.matrix.premultiply(new THREE.Matrix4().makeTranslation(-x, 0, -z)); m.matrix.decompose(m.position, m.quaternion, m.scale); p.add(m); };
        for (const [key, ms] of this.got) { const [id, part] = key.split(':'); if (id !== o.id || n && part !== n) continue; for (const m of ms as THREE.Mesh[]) { m.name = `${o.id}_leaf`; m.receiveShadow = true; m.castShadow = false; if (part !== 'pane') { hang(m); continue; } /* the glass with its painted shop is one thing, what lies behind it is not needed */ const g = m.geometry, L = g.getAttribute('_layer'), I = g.index!, keep: number[] = []; for (let i = 0; i < I.count; i += 3) if (L.getX(I.getX(i)) > PANE) keep.push(I.getX(i), I.getX(i + 1), I.getX(i + 2)); if (!keep.length) continue; m.geometry = own(g, keep); m.geometry.computeBoundingSphere(); g.dispose(); hang(m); h.painted = m; } }
        const b = inner(o, this.S, n === 'r' ? 0.004 : -l.half, n === 'l' ? -0.004 : l.half, k); b.applyMatrix4(place(o)); hang(b); h.backs.push(b); if (o.shop) { const q = new THREE.Mesh(this.W.keep(new THREE.PlaneGeometry(0.67, 1.18)), this.S.glass); q.position.set(o.x, 1.66, z - o.side * 0.03); q.visible = false; q.name = o.id + '_glass'; hang(q); h.glass = q; }
      }
      this.hung.set(o.id, h); this.see(h); }
    this.got.clear(); /* how far the eye is, known when the shut leaves are drawn (always: they are not left out when they lie behind it) */ for (const q of this.root.children) if (q.name === 'doors_shut') { q.frustumCulled = false; q.onBeforeRender = (_r, _s, cam) => { this.eye.setFromMatrixPosition(cam.matrixWorld); }; } this.sort();
  }
  private finish(h: Hung) { while (!this.work(h)); }
  /** one bit of work on a room; true when it stands */ private work(h: Hung): boolean { if (h.room) return true; const r = (h.make ??= build(h.o, this.S, h.k)).next(); if (!r.done) return false; const m = h.room = r.value; m.applyMatrix4(place(h.o)); m.updateMatrixWorld(true); this.root.add(m); this.see(h); return true; }
  private see(h: Hung) { const l = leaf(h.o); h.far = Math.hypot(this.eye.x - h.o.x, this.eye.z - h.o.side * (FACE + h.o.back + l.d)); h.group.visible = h.k.value > 0.001 || h.far < NEAR; const open = h.k.value > 0.001, near = !!h.glass && h.far < NEAR && !!h.room; if (h.room) h.room.visible = open || near; if (h.glass) h.glass.visible = open || near; if (h.painted) h.painted.visible = !(open || near); for (const b of h.backs) b.visible = open || near; }
  has(id: string) { return this.hung.has(id); }
  set(id: string, k: number) { const h = this.hung.get(id)!; k = Math.min(1, Math.max(0, k)); if (k > 0) this.finish(h); h.k.value = k; const s = k * k * (3 - 2 * k); for (const [p, t] of h.pivots) p.rotation.y = t * s; this.see(h); this.sort(); }
  /** the nearest unfinished room gets a little further */ step() { let n: Hung | null = null; for (const h of this.hung.values()) { this.see(h); if (!h.room && h.far < SOON && (!n || h.far < n.far)) n = h; } if (n) this.work(n); this.sort(); }
  /** for the pictures and checks: every room at once */ all() { for (const h of this.hung.values()) this.finish(h); }
}
