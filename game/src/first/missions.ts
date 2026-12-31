import * as THREE from 'three';
import type { Film } from '../inch/film';
import { OUTDOORS, type Outdoors } from '../inch/places/light';
import { Crowd } from '../next/crowd';
import { setMood } from './mood';
import type { Sim } from './sim';
import { View } from './view';
import type { World } from './world';
/* MISSIONS 2 AND ON. Every mission lives in a folder of its own (m2/, m3/ ...) and knows nothing of the others. m0/ is the smallest whole one: copy it.
   Its place is built round x = AT, z = 0, far from the town; only one mission's place is there at a time, so all of them use the same spot.
   Its rules are Parts (part.ts), put into sim.parts under names that begin with p_ and the number: p_2_road. Open one with ?m=2. */
export const AT = 2000;
export interface Kit { S: Sim; view: View; world: World; film: Film; scene: THREE.Scene; /** the mission is won: what's written on the last page */ done(title: string, words: string): void }
export interface Stage { /** everything of this place that is drawn */ group: THREE.Group; /** each picture: draw what the rules say */ update(dt: number): void; /** how high the ground is there; left out: flat, 0 */ ground?(x: number, z: number): number; /** its own light, after setMood */ light?(film: Film): void }
export interface Mission { n: number; name: string; /** who made what it borrows, when the licence asks for the name */ thanks?: string; /** its first part */ first: string; /** sky, sun and air; left out: the morning of mission 1 */ sky?: Outdoors; make(k: Kit): Promise<Stage> }
/** movements a mission brings along */ Crowd.extra.push('first/m2/ride.bin', 'first/m6/work.bin');
/** one line for each mission; numbers and names as in the list of missions */
/** those Raju's page offers, by their names in the list */ export const NAMES: Record<number, string> = { 2: 'The canyon road', 5: 'Under the wells', 6: 'Harvest' };
export const MISSIONS: Record<number, () => Promise<Mission>> = {
  0: () => import('./m0').then((m) => m.mission),
  4: () => import('./m4').then((m) => m.mission),
  5: () => import('./m5').then((m) => m.mission),
  2: () => import('./m2').then((m) => m.mission),
  6: () => import('./m6').then((m) => m.mission),
};
/** the open mission: put up, and gone to */
const TOWN = new Set(['siege', 'town_life', 'shops']);
export class Open {
  stage!: Stage; private town: (() => void) | null = null; private mine: (() => void) | null = null; constructor(public mission: Mission, private k: Kit) {}
  /** what a mission may borrow from the town: how it stands now, to be put back later */ private keep() { const { world, view } = this.k, m = world.maxim, up = m.parent, p = m.position.clone(), q = m.quaternion.clone(), s = m.scale.clone(), f = [...world.fires], n = { ...View.NEST2 }, u = (view.puffs as unknown as { pools?: { m: THREE.ShaderMaterial }[] }).pools?.map((o) => (o.m.uniforms.uSunC?.value as THREE.Color | undefined)?.clone()); return () => { if (up) up.add(m); m.position.copy(p); m.quaternion.copy(q); m.scale.copy(s); world.fires.length = 0; world.fires.push(...f); Object.assign(View.NEST2, n); (view.puffs as unknown as { pools?: { m: THREE.ShaderMaterial }[] }).pools?.forEach((o, i) => { if (u?.[i]) (o.m.uniforms.uSunC.value as THREE.Color).copy(u[i]!); }); }; }
  async load() { const { S, scene } = this.k; this.town = this.keep(); this.stage = await this.mission.make(this.k); this.stage.group.visible = false; scene.add(this.stage.group); const g = S.solids.ground.bind(S.solids), own = this.stage.ground; S.solids.ground = (x: number, z: number) => (x > AT / 2 + 100 ? (own ? own(x, z) : 0) : g(x, z)); this.mine = this.keep(); this.town(); }
  /** back to the town, as if nothing had been */ leave() { const { S, world, film, scene } = this.k; S.part?.end?.(S); S.part = null; this.stage.group.visible = false; this.town?.(); world.root.visible = true; for (const c of scene.children) if (TOWN.has(c.name)) c.visible = true; film.set('S2'); setMood(film); S.you.god = 0; S.unseen = false; S.lead = null; S.busy = null; }
  enter() { const { S, world, film, scene } = this.k; this.mine?.(); world.root.visible = false; for (const c of scene.children) if (TOWN.has(c.name)) c.visible = false; this.stage.group.visible = true;
    if (this.mission.sky) { OUTDOORS.S6 = this.mission.sky; film.set('S6'); } else film.set('S2'); setMood(film); this.stage.light?.(film);
    S.foes = []; S.pals = []; S.pool = null; S.close = 9; S.ladders.forEach((l) => { l.on = false; l.up = 0; }); S.nest.on = false; S.drop = null; S.guns = [false, false, false]; S.kills = S.back = S.downs = 0; Object.assign(S.you, { x: AT, y: 0, z: 0, gun: 'rifle', ammo: 10, god: 0 }); S.start(this.mission.first as Parameters<Sim['start']>[0]); }
}
