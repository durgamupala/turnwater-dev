import * as THREE from 'three';
import { skin } from '../places/skin';
import type { Deed, Move, Use } from '../contract';
import type { Fingers, Game, Scene } from '../game';
import { greyPerson, type Grey } from '../grey';
import type { Flyer, V3 } from '../hands';
import type { PlaceId, Who } from '../map';
import { alive } from '../moves/things';
import { made29 } from './folk29';
import type { Thing } from '../things/list';
/* What the scenes from S29 on are built with: a stage of solid things that brings its own edges, people, and a script that runs beat by beat.
   Everything a stage draws goes through `box`, so that a thing and its hard edge can never be two different sizes. */
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const TONE = { wall: 0xb6b0a4, dark: 0x4d4a46, wood: 0x8a6b4c, floor: 0x77695a, stone: 0x8e8c86, iron: 0x3c4045, cloth: 0xc9c2b2, white: 0xdcdad3, grass: 0x6a7355, roof: 0x5a4c44, snow: 0xd5dadd, sand: 0xbfae8c, water: 0x3f5a66, lamp: 0xffcf8f, brass: 0x9a7b43, blue: 0x5a7290, black: 0x22201f } as const;
export interface More { y?: number; turn?: number; /** nobody bumps into it */ soft?: boolean; round?: boolean; thin?: boolean; kind?: Thing['kind']; glow?: number; clear?: number; use?: Deed[]; step?: false; of?: string }
/** what somebody looks like until his own figure is there */
export interface Looks { tall?: number; coat?: number; skin?: number; hair?: number }
export const LOOKS: Record<string, Looks> = {
  x_general: { tall: 1.86, coat: 0x4a3b2f, skin: 0xc69a80, hair: 0x9a968f }, x_nora: { tall: 1.28, coat: 0x8b95a5, skin: 0x7c543c, hair: 0x2a201b }, x_doctor: { tall: 1.76, coat: 0xe2e0d8, skin: 0x5a3b2a, hair: 0x4a4644 }, x_victor: { tall: 1.74, coat: 0x3f4247, skin: 0xb98d6c, hair: 0x8d8a86 },
  x_rosa: { tall: 1.66, coat: 0x4f5a66, skin: 0xa8765a, hair: 0x4a4644 }, x_cook: { tall: 1.6, coat: 0x86705a, skin: 0xc79f7c, hair: 0xa9a6a0 }, x_nurse: { tall: 1.7, coat: 0xe4e2da, skin: 0xb98a64, hair: 0x1f1b19 }, x_mother: { tall: 1.64, coat: 0x2f2d31, skin: 0xd1a88f, hair: 0x5c5049 },
  x_cards1: { tall: 1.7, coat: 0xb9c4c6, skin: 0x8a5d42, hair: 0xb0aeaa }, x_cards2: { tall: 1.78, coat: 0xb9c4c6, skin: 0xd8b09a, hair: 0xd6d3cc }, x_leg: { tall: 1.72, coat: 0xb9c4c6, skin: 0xc49b80, hair: 0xbab7b0 }, x_boots1: { tall: 1.77, coat: 0x6d7464, skin: 0xc49a7c, hair: 0x5a4634 }, x_boots2: { tall: 1.72, coat: 0x6d7464, skin: 0xb98a6a, hair: 0x6f6a64 }, x_gunboy: { tall: 1.72, coat: 0x77806a, skin: 0x5e3d2b, hair: 0x1d1917 },
};
export class Stage {
  /** where your own hands go when they hold nothing that flies: the page takes them from here, a reach set on `you` is lost */ own: Record<'left' | 'right', THREE.Vector3 | null> = { left: null, right: null };
  root = new THREE.Group(); list: Thing[] = []; private mats = new Map<string, THREE.MeshStandardMaterial>(); private geos: THREE.BufferGeometry[] = []; private solid = new Map<string, ReturnType<Game['solids']['add']>>(); private want = new Map<string, number>(); private stood = new Map<string, number>(); private body = new Map<string, { x: number; z: number; r: number }>(); lights: THREE.Light[] = []; private n = 0;
  constructor(public g: Game, name = 'x_late') { this.root.name = name; g.world.add(this.root); const off = skin(g.gl, this.root); g.places.set(name as PlaceId, { root: this.root, free: () => { off(); for (const q of this.geos) q.dispose(); for (const m of this.mats.values()) m.dispose(); } }); }
  mat(c: number, glow = 0, clear = 1) { const k = `${c} ${glow} ${clear}`; let m = this.mats.get(k); if (!m) this.mats.set(k, m = new THREE.MeshStandardMaterial({ color: c, roughness: c === TONE.iron ? 0.55 : 0.9, metalness: c === TONE.iron ? 0.4 : 0, emissive: glow ? c : 0, emissiveIntensity: glow, transparent: clear < 1, opacity: clear })); return m; }
  /** middle of its foot; size wide (x), high, deep (z) */
  box(id: string, x: number, z: number, w: number, h: number, d: number, c: number, o: More = {}): THREE.Mesh {
    const y = o.y ?? this.g.solids.ground(x, z), g = o.round ? new THREE.CylinderGeometry(w / 2, w / 2, h, 20) : new THREE.BoxGeometry(w, h, d); this.geos.push(g); const m = new THREE.Mesh(g, this.mat(c, o.glow, o.clear)); m.name = id; m.position.set(x, y + h / 2, z); m.rotation.y = o.turn ?? 0; m.castShadow = !o.glow && !o.clear; m.receiveShadow = true; this.root.add(m);
    this.list.push({ id, x, z, y, size: [w, h, d], kind: o.kind ?? 'heavy', turn: o.turn, soft: o.soft, round: o.round, thin: o.thin, use: o.use, step: o.step, of: o.of });
    if (!o.soft) this.solid.set(id, this.g.solids.add({ id, x, z, turn: o.turn ?? 0, hx: w / 2, hz: d / 2, y0: y, y1: y + (o.step === false ? Math.max(0.45, h) : h), thin: o.thin, round: o.round ? w / 2 : undefined, small: o.kind === 'loose' })); return m;
  }
  /** a wall from x0..x1, z0..z1, y0..y1 */ wall(id: string, x0: number, x1: number, z0: number, z1: number, y0: number, y1: number, c: number = TONE.wall, o: More = {}) { return this.box(id, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0, c, { y: y0, kind: 'wall', ...o }); }
  /** any shape that only looks: what it stands on or hangs from has the edge */ mesh(id: string, g: THREE.BufferGeometry, c: number, at: V3, o: { glow?: number; clear?: number; shade?: boolean } = {}) { this.geos.push(g); const m = new THREE.Mesh(g, this.mat(c, o.glow, o.clear)); m.name = id; m.position.set(at.x, at.y, at.z); m.castShadow = o.shade ?? !(o.glow || o.clear); m.receiveShadow = true; this.root.add(m); return m; }
  find(id: string) { return this.root.getObjectByName(id); }
  /** it is gone, or back: to look at and to touch */ show(id: string, on: boolean) { const o = this.find(id), s = this.solid.get(id); if (o) o.visible = on; if (s) s.off = !on; }
  /** where its edge is, after it was moved */ settle(id: string) { const o = this.find(id), s = this.solid.get(id); if (!o || !s) return; this.g.solids.remove(s); s.x = o.position.x; s.z = o.position.z; const h = s.y1 - s.y0; s.y0 = o.position.y - h / 2; s.y1 = s.y0 + h; s.turn = o.rotation.y; this.g.solids.add(s); }
  lamp(at: V3, power = 14, far = 11, c = 0xffc987) { const l = new THREE.PointLight(c, power, far, 1.7); l.position.set(at.x, at.y, at.z); this.root.add(l); this.lights.push(l); return l; }
  /** the ground as it is walked on: a sheet over x0..x1, z0..z1 that follows solids.ground */ ground(x0: number, x1: number, z0: number, z1: number, c: number, step = 2, name = 'ground') { const nx = Math.max(1, Math.round((x1 - x0) / step)), nz = Math.max(1, Math.round((z1 - z0) / step)), g = new THREE.PlaneGeometry(x1 - x0, z1 - z0, nx, nz); g.rotateX(-Math.PI / 2); g.translate((x0 + x1) / 2, 0, (z0 + z1) / 2); const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, this.g.solids.ground(p.getX(i), p.getZ(i)) - 0.004); g.computeVertexNormals(); return this.mesh(name, g, c, V(), { shade: false }); }
  /** somebody of this scene. Whoever the page has brought already (Maia, Adam, Jonas) is only put there */
  who(who: string, x: number, z: number, yaw: number, move: Move = 'stand', looks: Looks = LOOKS[who] ?? {}): Grey {
    const g = this.g, w = who as Who, y = g.solids.floor(x, z, g.solids.ground(x, z) + 0.2); let p = g.people.get(w); if (!p) { const real = made29(who, x, y, z, yaw, looks); p = real ?? greyPerson(w, { x, z, yaw }, y) as Grey; if (!real) { const s = (looks.tall ?? 1.7) / p.height; p.root.scale.setScalar(s); (p as { height: number }).height *= s; p.root.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (!m?.color) return; const c = m.userData.was ??= m.color.getHex(); if (c === 0xa8795a) m.color.set(looks.skin ?? 0xa8795a); else if (c === 0x3b3a3a) m.color.set(looks.hair ?? 0x3b3a3a); else m.color.set(looks.coat ?? 0x7d7a74); }); } g.people.set(w, p); g.world.add(p.root); const b = { x, z, r: this.want.get(who) ?? 0.24 }, q = p; Object.defineProperties(b, { x: { get: () => q.pos.x }, z: { get: () => q.pos.z } }); this.body.set(who, b); g.solids.bodies.push(b as Game['solids']['bodies'][0]); }
    this.put(who, x, z, yaw); p.move(move); return p;
  }
  /** set down at once, standing */ put(who: string, x: number, z: number, yaw: number) { const p = this.g.people.get(who as Who)!, y = this.g.solids.floor(x, z, this.g.solids.ground(x, z) + 0.2), h = alive(p); p.pos.set(x, y, z); p.yaw = yaw; if (h) { h.place(x, z, yaw); p.pos.y = y; } if (who === 'you') { this.g.eye.yaw = yaw; this.g.eye.snap(); } }
  /** goes along with something carried: set where it is, walking all the while */ put2(who: string, x: number, z: number, yaw: number, _on = true) { const p = this.p(who); if (!p) return; p.pos.set(x, this.g.solids.ground(x, z), z); p.yaw += Math.atan2(Math.sin(yaw - p.yaw), Math.cos(yaw - p.yaw)) * 0.12; }
  /** how much room he takes; below 0 none: he sits or lies */ room(who: string, r: number) { const b = this.body.get(who); this.want.set(who, r); if (b) b.r = r; else this.g.room(who as Who, r); }
  /** walks there round what stands in the way; true when there */ go(who: string, x: number, z: number, speed: number, dt: number, near = 0.15) { const b = this.body.get(who), r = b?.r ?? 0; if (b) b.r = -9; const q = this.p(who).pos, x0 = q.x, z0 = q.z, there = this.g.go(who as Who, x, z, speed, dt, near); if (b) b.r = r; /* somebody stands in his way for 3 s: the story does not wait for ever */ const s = Math.hypot(q.x - x0, q.z - z0) < speed * dt * 0.15 ? (this.stood.get(who) ?? 0) + dt : 0; this.stood.set(who, there ? 0 : s); return there || s > 3; }
  p(who: string) { return this.g.people.get(who as Who)!; }
  /** turns to look the way of a point, not at once */ face(who: string, to: V3, dt: number) { const p = this.p(who), e = Math.atan2(to.x - p.pos.x, to.z - p.pos.z) - p.yaw, d = Math.atan2(Math.sin(e), Math.cos(e)); p.yaw += Math.max(-4 * dt, Math.min(4 * dt, d)); }
  /** everybody's eyes on this point */ eyes(at: V3 | null, ...who: string[]) { for (const w of who) this.p(w)?.look(at ? V(at.x, at.y, at.z) : null); }
  uid(s: string) { return `${s}_${++this.n}`; }
}
/** one step of the story. It ends when `until` says so; while it lasts its uses are offered and `tick` runs */
export interface Beat { /** null takes the line away, undefined leaves it */ goal?: string | null; until: (t: number) => boolean; uses?: Use[]; /** where you are to go: the view turns there if nobody touches the glass */ to?: { x: number; z: number }; tick?: (dt: number, t: number) => void; /** the two fingers of a robot */ robot?: (r: Fingers, t: number, dt: number) => void }
export type Script = Generator<Beat, void, void>;
export const far = (a: { x: number; z: number }, b: { x: number; z: number }) => Math.hypot(a.x - b.x, a.z - b.z);
/** would the page offer this button from where he stands (page.ts, `use`)? The robot may press only what a finger could */
export const offered = (g: Game, u: Use) => { const d = far(u.at, g.you.pos), R = u.reach ?? 1.5, w = Math.atan2(u.at.x - g.you.pos.x, u.at.z - g.you.pos.z) - g.eye.yaw, off = Math.abs(Math.atan2(Math.sin(w), Math.cos(w))); return u.on() && d <= R && (R >= 9 || d <= 0.6 || off <= 1.25) && d + off * 0.6 + (R >= 9 ? 2 : 0) < 9; };
export function play(g: Game, st: Stage, script: Script, more: { every?: (dt: number) => void; free?: () => void } = {}): Scene & { next?: string } {
  let b: Beat | null = null, t = 0; const nextBeat = () => { const n = script.next(); t = 0; b = n.done ? null : n.value; if (b && b.goal !== undefined) g.goal = b.goal; if (n.done) S.over = true; };
  st.own.left = st.own.right = null; const S: Scene & { next?: string; readonly beat: Beat | null } = { over: false, hands: st.own, get beat() { return b; }, step: (dt) => { if (S.over) return; if (!b) nextBeat(); t += dt; /* nobody touches the glass for a while: the view turns by itself to what can be done, so that nobody searches for it */ { const u = b?.uses?.find((q) => q.on()), q = u && !g.led ? u.at : b?.to; if (q && !g.thumbs.fingers.length && g.thumbs.idle > 2.5 && t > 2.5) { const e = Math.atan2(q.x - g.you.pos.x, q.z - g.you.pos.z) - g.eye.yaw, w = Math.atan2(Math.sin(e), Math.cos(e)); if (Math.abs(w) > 0.12) g.eye.yaw += Math.max(-1, Math.min(1, w * 2)) * 0.9 * dt; } } b?.tick?.(dt, t); more.every?.(dt); for (let i = 0; i < 6 && b && b.until(t); i++) nextBeat(); },
    uses: () => b?.uses ?? [], things: () => st.list,
    robot: (dt, r) => { if (!b) return; if (b.robot) { b.robot(r, t, dt); return; } const u = b.uses?.find((q) => q.on()); if (!u) return; /* only what the page would really offer (page.ts, `use`) */ const d = far(u.at, g.you.pos), R = u.reach ?? 1.5, w = Math.atan2(u.at.x - g.you.pos.x, u.at.z - g.you.pos.z), off = Math.atan2(Math.sin(w - g.eye.yaw), Math.cos(w - g.eye.yaw)); if (d <= (g.still ? R : R * 0.8)) { if (r.down('left')) r.lift('left'); if (R < 9 && d > 0.6 && Math.abs(off) > 1.2) r.turn(w); else if (t > 0.6 && offered(g, u)) u.act(); } else if (!g.still) r.to(u.at.x, u.at.z, 0.4); }, free: more.free };
  return S;
}
/** the beats that come again and again */
export function beats(g: Game, st: Stage) {
  const near = (x: number, z: number, r: number) => Math.hypot(g.you.pos.x - x, g.you.pos.z - z) < r;
  return {
    near,
    /** they say this; it goes on when they have said it */ say: (...l: string[]): Beat => { g.talk(...l); return { until: () => g.quiet, robot: () => undefined }; },
    /** time passes */ wait: (s: number, tick?: Beat['tick']): Beat => ({ until: (t) => t >= s, tick, robot: () => undefined }),
    /** walk there */ walk: (goal: string | null, x: number, z: number, r = 1.4, tick?: Beat['tick'], via: [number, number][] = []): Beat => { let i = 0, seen = 0; const W: [number, number][] = [...via, [x, z]]; return { goal, until: () => near(x, z, r), tick, get to() { while (seen < W.length - 1 && near(W[seen][0], W[seen][1], 0.7)) seen++; return { x: W[seen][0], z: W[seen][1] }; }, robot: (f) => { if (i < W.length - 1 && f.to(W[i][0], W[i][1], 0.6)) i++; if (i >= W.length - 1) f.to(x, z, r * 0.6); } }; },
    /** one thing to do, with the one button */ act: (goal: string | null | undefined, id: string, deed: Deed, at: V3, f: () => void, reach = 1.6, tick?: Beat['tick'], ready: () => boolean = () => true): Beat => { let done = false; return { goal, until: () => done, tick, uses: [{ id, deed, at: V(at.x, at.y, at.z), reach, on: () => !done && ready(), act: () => { if (done) return; done = true; f(); } }] }; },
    /** black, then `f`, then light again */ cut: function* (f: () => void, s = 0.8): Script { yield { until: () => g.dark >= 1, tick: (dt) => { g.dark = Math.min(1, g.dark + dt / s); }, robot: () => undefined }; f(); yield { until: (t) => t > 0.3, robot: () => undefined }; yield { until: () => g.dark <= 0, tick: (dt) => { g.dark = Math.max(0, g.dark - dt / s); }, robot: () => undefined }; },
    light: (s = 1): Beat => ({ until: () => g.dark <= 0, tick: (dt) => { g.dark = Math.max(0, g.dark - dt / s); }, robot: () => undefined }), dark: (s = 1): Beat => ({ until: () => g.dark >= 1, tick: (dt) => { g.dark = Math.min(1, g.dark + dt / s); }, robot: () => undefined }),
  };
}
/** something his power holds that stays where it is when he lets go, until he takes it again: a floor, a splinter, a falling wall */
export class Grip {
  f: Flyer; /** s his hand has been open since it last held */ open = 0; /** has he ever had it */ had = false; constructor(private g: Game, public id: string, side: 'left' | 'right', public at: () => V3) { this.f = g.h.add(id, at(), { x: 0, y: 0, z: 0 }, 'story', { g: 0, hang: 0, side, r: 0.05 }); }
  get held() { return this.f.state === 'held'; }
  step(dt: number) { const f = this.f; if (this.held) { this.open = 0; this.had = true; } else { this.open += dt; if (f.state !== 'fly' || f.hang === undefined || f.by === 'you') { f.state = 'fly'; f.hang = 0; f.by = 'story'; f.done = false; } f.v = { x: 0, y: 0, z: 0 }; } const p = this.at(); f.p.x = p.x; f.p.y = p.y; f.p.z = p.z; f.t = Math.min(f.t, 5); }
  /** the story closes the hand itself */ take(side: 'left' | 'right') { if (!this.held) { if (!this.g.thumbs.fingers.some((q) => q.side === side)) this.g.h.hand[side].finger = -1; this.g.h.close(side, this.f); const q = this.g.thumbs.fingers.find((o) => o.side === side); if (q) this.g.h.hand[side].finger = q.id; } }
  end() { this.g.h.drop(this.f); }
}
/** a point before his chest, a little to one side: +1 right */
export const before = (g: Game, side = 0, ahead = 1.1, up = 1.25) => (): V3 => { const y = g.eye.yaw, p = g.you.pos; return { x: p.x + Math.sin(y) * ahead - Math.cos(y) * side, y: p.y + up, z: p.z + Math.cos(y) * ahead + Math.sin(y) * side }; };
export type { Deed, Fingers, Flyer, Game, Grey, Scene, Use, V3 };
