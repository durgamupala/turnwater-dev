import { lite } from './lite';
import * as THREE from 'three';
import type { Film } from '../inch/film';
import { OUTDOORS, type Outdoors } from '../inch/places/light';
import { Crowd } from '../next/crowd';
import { setMood } from './mood';
import type { Solid } from '../foot/solids';
import type { Sim } from './sim';
import { View } from './view';
import type { World } from './world';
/* MISSIONS 2 AND ON. Every mission lives in a folder of its own (m2/, m3/ ...) and knows nothing of the others. m0/ is the smallest whole one: copy it.
   Its place is built round x = AT, z = 0, far from the town; only one mission's place is there at a time, so all of them use the same spot.
   Its rules are Parts (part.ts), put into sim.parts under names that begin with p_ and the number: p_2_road. Open one with ?m=2. */
export const AT = 2000;
export interface Kit { S: Sim; /** the number of the mission: the later, the better the soldiers */ n?: number; view: View; world: World; film: Film; scene: THREE.Scene; /** the mission is won: what's written on the last page */ done(title: string, words: string): void }
export interface Stage { /** everything of this place that is drawn */ group: THREE.Group; /** each picture: draw what the rules say */ update(dt: number): void; /** how high the ground is there; left out: flat, 0 */ ground?(x: number, z: number): number; /** its own light, after setMood */ light?(film: Film): void; /** another mission comes: hands, guns and whatever else it borrowed go back as they were */ leave?(): void }
export interface Mission { n: number; name: string; /** who made what it borrows, when the licence asks for the name */ thanks?: string; /** its first part */ first: string; /** sky, sun and air; left out: the morning of mission 1 */ sky?: Outdoors; make(k: Kit): Promise<Stage> }
/** movements a mission brings along */ Crowd.extra.push('first/m2/ride.bin', 'first/m6/work.bin', 'first/m24/sit.bin', 'first/m29/bed.bin', 'first/m42/dance.bin', 'first/m56/hold.bin');
/** one line for each mission; numbers and names as in the list of missions */
/** those Raju's page offers, by their names in the list */ export const NAMES: Record<number, string> = { 2: 'The canyon road', 3: 'Nothing in your hands', 4: 'The Late', 5: 'Under the wells', 6: 'Harvest', 7: 'The quarry', 8: 'Forty chimneys', 9: 'Every noon', 10: 'The lit window', 11: 'Bread for the pass', 12: 'Three nights on the plain', 14: 'The inn on the salt road', 15: 'Iron under the hill', 16: 'Dig in', 17: 'The field of stoves', 18: 'Three hundred years ago', 19: 'The robber lord’s cellar', 20: 'The salt road', 21: 'The seven mills', 22: 'The floating market', 24: 'The drowned village', 25: 'The pass', 26: 'The island', 27: 'The robber queen', 28: 'The big drive', 29: 'White flags', 30: 'Our own wagon', 31: 'Under Dala', 32: 'Eight sets of footprints', 33: 'That evening again', 34: 'Two letters', 35: 'Two Mills bridge', 36: 'The best shot', 37: 'The false street', 38: 'The prison ship', 39: 'Bread for Dala', 40: 'The burning archive', 41: 'The giant', 42: 'The masked ball', 43: 'Landships at the hill', 44: 'The third door', 45: 'The well of names', 46: 'Both sides of the ring', 47: 'The night of the captains', 48: 'All of them', 49: 'The empty bed', 50: 'The first forty kilometres', 51: 'Four hundred sleeping', 52: 'Snowed in', 53: 'The mint', 54: 'Nine tunnels', 55: 'The city that can’t sleep', 56: 'Forty thousand names', 57: 'The glass gardens', 58: 'The strike' };
export const MISSIONS: Record<number, () => Promise<Mission>> = {
  0: () => import('./m0').then((m) => m.mission),
  3: () => import('./m3').then((m) => m.mission),
  4: () => import('./m4').then((m) => m.mission),
  5: () => import('./m5').then((m) => m.mission),
  2: () => import('./m2').then((m) => m.mission),
  6: () => import('./m6').then((m) => m.mission),
  7: () => import('./m7').then((m) => m.mission),
  8: () => import('./m8').then((m) => m.mission),
  9: () => import('./m9').then((m) => m.mission),
  10: () => import('./m10').then((m) => m.mission),
  11: () => import('./m11').then((m) => m.mission),
  12: () => import('./m12').then((m) => m.mission),
  14: () => import('./m14').then((m) => m.mission),
  15: () => import('./m15').then((m) => m.mission),
  16: () => import('./m16').then((m) => m.mission),
  17: () => import('./m17').then((m) => m.mission),
  18: () => import('./m18').then((m) => m.mission),
  25: () => import('./m25').then((m) => m.mission),
  28: () => import('./m28').then((m) => m.mission),
  32: () => import('./m32').then((m) => m.mission),
  35: () => import('./m35').then((m) => m.mission),
  42: () => import('./m42').then((m) => m.mission),
  46: () => import('./m46').then((m) => m.mission),
  47: () => import('./m47').then((m) => m.mission),
  49: () => import('./m49').then((m) => m.mission),
  39: () => import('./m39').then((m) => m.mission),
  40: () => import('./m40').then((m) => m.mission),
  45: () => import('./m45').then((m) => m.mission),
  50: () => import('./m50').then((m) => m.mission),
  54: () => import('./m54').then((m) => m.mission),
  57: () => import('./m57').then((m) => m.mission),
  19: () => import('./m19').then((m) => m.mission),
  20: () => import('./m20').then((m) => m.mission),
  24: () => import('./m24').then((m) => m.mission),
  21: () => import('./m21').then((m) => m.mission),
  22: () => import('./m22').then((m) => m.mission),
  26: () => import('./m26').then((m) => m.mission),
  29: () => import('./m29').then((m) => m.mission),
  36: () => import('./m36').then((m) => m.mission),
  38: () => import('./m38').then((m) => m.mission),
  43: () => import('./m43').then((m) => m.mission),
  48: () => import('./m48').then((m) => m.mission),
  53: () => import('./m53').then((m) => m.mission),
  27: () => import('./m27').then((m) => m.mission),
  30: () => import('./m30').then((m) => m.mission),
  31: () => import('./m31').then((m) => m.mission),
  34: () => import('./m34').then((m) => m.mission),
  33: () => import('./m33').then((m) => m.mission),
  37: () => import('./m37').then((m) => m.mission),
  41: () => import('./m41').then((m) => m.mission),
  51: () => import('./m51').then((m) => m.mission),
  55: () => import('./m55').then((m) => m.mission),
  59: () => import('./m59').then((m) => m.mission),
  52: () => import('./m52').then((m) => m.mission),
  56: () => import('./m56').then((m) => m.mission),
  58: () => import('./m58').then((m) => m.mission),
  44: () => import('./m44').then((m) => m.mission),
  61: () => import('./m61').then((m) => m.mission),
};
/** the open mission: put up, and gone to */
/** what a mission changes in the shared rules (its own ground, hedges, ways of walking, step) holds only while it is open: two missions stand on the same spot, and the canyon's cliffs must not stand in the field */
class Rules {
  private fn: [Record<string, unknown>, string, unknown, unknown, boolean][] = []; private hooks: Sim['hooks'] = []; private solid: Solid[] = []; private bodies: Sim['solids']['bodies'] = []; private a: [Record<string, unknown>, Map<string, unknown>][]; private h: Set<unknown>; private in = true;
  constructor(private S: Sim) { this.a = [S, S.solids].map((o) => [o as unknown as Record<string, unknown>, new Map(Object.entries(o).filter(([, v]) => typeof v === 'function'))]); this.h = new Set(S.hooks); }
  /** the mission is made: what is different now is its own */ made() { for (const [o, was] of this.a) for (const [k, v] of Object.entries(o)) if (typeof v === 'function' && was.get(k) !== v) this.fn.push([o, k, was.get(k), v, was.has(k)]); this.hooks = this.S.hooks.filter((h) => !this.h.has(h)); }
  off() { if (!this.in) return; this.in = false; const { S } = this, q = S.solids; for (const [o, k, was, , own] of this.fn) if (own) o[k] = was; else delete o[k]; S.hooks = S.hooks.filter((h) => !this.hooks.includes(h)); const far = (o: { x: number }) => o.x > 1100; this.solid = q.list.filter(far); for (const s of this.solid) q.remove(s); this.bodies = q.bodies.filter(far); q.bodies = q.bodies.filter((b) => !far(b)); }
  on() { if (this.in) return; this.in = true; const { S } = this, q = S.solids; for (const [o, k, , now] of this.fn) o[k] = now; S.hooks.push(...this.hooks); for (const s of this.solid) q.add(s); q.bodies.push(...this.bodies); }
}
/** the pictures and shapes of a place that nobody else uses leave the chip when he leaves; three.js brings them back by itself when he returns */
const pictures = (o: THREE.Object3D, T: Set<THREE.Texture>, G: Set<THREE.BufferGeometry>) => o.traverse((q) => { const m = q as THREE.Mesh; if (m.geometry) G.add(m.geometry); for (const a of m.material ? [m.material].flat() : []) { const look = (v: unknown) => { if ((v as THREE.Texture)?.isTexture) T.add(v as THREE.Texture); }; for (const v of Object.values(a)) look(v); const u = { ...(a as THREE.ShaderMaterial).uniforms, ...(a.userData?.u as object) } as Record<string, { value: unknown }>; for (const v of Object.values(u)) if (v) { look(v.value); if (Array.isArray(v.value)) v.value.forEach(look); } } });
const off = (stage: THREE.Object3D, scene: THREE.Scene) => { const T = new Set<THREE.Texture>(), G = new Set<THREE.BufferGeometry>(), t = new Set<THREE.Texture>(), g = new Set<THREE.BufferGeometry>(); pictures(stage, T, G); for (const c of scene.children) if (c !== stage) pictures(c, t, g); if (scene.environment) t.add(scene.environment); for (const x of T) if (!t.has(x) && !(x as THREE.Texture & { isRenderTargetTexture?: boolean }).isRenderTargetTexture) x.dispose(); for (const x of G) if (!g.has(x)) x.dispose(); };
const TOWN = new Set(['siege', 'town_life', 'shops']);
export class Open {
  private static now: Open | null = null; private split: { update(cam: THREE.Vector3): void } | null = null; /** every picture: lighter shapes far off, shadows together */ static tick(cam: THREE.Vector3) { Open.now?.split?.update(cam); } private rules!: Rules; stage!: Stage; private town: (() => void) | null = null; private mine: (() => void) | null = null; constructor(public mission: Mission, private k: Kit) {}
  /** what a mission may borrow from the town: how it stands now, to be put back later */ private keep() { const { world, view } = this.k, m = world.maxim, up = m.parent, p = m.position.clone(), q = m.quaternion.clone(), s = m.scale.clone(), f = [...world.fires], n = { ...View.NEST2 }, u = (view.puffs as unknown as { pools?: { m: THREE.ShaderMaterial }[] }).pools?.map((o) => (o.m.uniforms.uSunC?.value as THREE.Color | undefined)?.clone()); return () => { if (up) up.add(m); m.position.copy(p); m.quaternion.copy(q); m.scale.copy(s); world.fires.length = 0; world.fires.push(...f); Object.assign(View.NEST2, n); (view.puffs as unknown as { pools?: { m: THREE.ShaderMaterial }[] }).pools?.forEach((o, i) => { if (u?.[i]) (o.m.uniforms.uSunC.value as THREE.Color).copy(u[i]!); }); }; }
  async load() { const { S, scene } = this.k, w = Open.now; w?.rules.off(); this.rules = new Rules(S); this.town = this.keep(); this.stage = await this.mission.make(this.k); this.stage.group.visible = false; this.split = await lite(this.stage.group, { shade: !this.stage.group.getObjectByName('shade') && !new URLSearchParams(location.search).has('noshade2') }); scene.add(this.stage.group); const g = S.solids.ground.bind(S.solids), own = this.stage.ground; S.solids.ground = (x: number, z: number) => (x > AT / 2 + 100 ? (own ? own(x, z) : 0) : g(x, z)); this.rules.made(); this.rules.off(); this.mine = this.keep(); this.town(); w?.rules.on(); }
  /** back to the town, as if nothing had been */ leave() { const { S, world, film, scene } = this.k; S.part?.end?.(S); S.part = null; S.level = 0; this.stage.leave?.(); this.rules.off(); if (Open.now === this) Open.now = null; this.stage.group.visible = false; off(this.stage.group, scene); this.town?.(); world.root.visible = true; for (const c of scene.children) if (TOWN.has(c.name)) c.visible = true; film.set('S2'); setMood(film); S.you.god = 0; S.unseen = false; S.lead = null; S.busy = null; /* and as many cartridges as in the town */ S.pool = null; }
  enter() { const { S, world, film, scene } = this.k; this.mine?.(); this.rules.on(); Open.now = this; world.root.visible = false; for (const c of scene.children) if (TOWN.has(c.name)) c.visible = false; this.stage.group.visible = true;
    if (this.mission.sky) { OUTDOORS.S6 = this.mission.sky; film.set('S6'); } else film.set('S2'); setMood(film); this.stage.light?.(film);
    S.level = Math.min(1, Math.pow(Math.max(1, (this.k.n ?? 2) - 1) / 28, 0.6)); S.foes = []; S.pals = []; S.pool = null; S.close = 9; S.ladders.forEach((l) => { l.on = false; l.up = 0; }); S.nest.on = false; S.drop = null; S.guns = [false, false, false]; S.kills = S.back = S.downs = 0; Object.assign(S.you, { x: AT, y: 0, z: 0, gun: 'rifle', ammo: 10, god: 0 }); S.start(this.mission.first as Parameters<Sim['start']>[0]); }
}
