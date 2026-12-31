import * as THREE from 'three';
import type { Film } from '../inch/film';
import { OUTDOORS, type Outdoors } from '../inch/places/light';
import { Crowd } from '../next/crowd';
import { setMood } from './mood';
import type { Sim } from './sim';
import type { View } from './view';
import type { World } from './world';
/* MISSIONS 2 AND ON. Every mission lives in a folder of its own (m2/, m3/ ...) and knows nothing of the others. m0/ is the smallest whole one: copy it.
   Its place is built round x = AT, z = 0, far from the town; only one mission's place is there at a time, so all of them use the same spot.
   Its rules are Parts (part.ts), put into sim.parts under names that begin with p_ and the number: p_2_road. Open one with ?m=2. */
export const AT = 2000;
export interface Kit { S: Sim; view: View; world: World; film: Film; scene: THREE.Scene; /** the mission is won: what's written on the last page */ done(title: string, words: string): void }
export interface Stage { /** everything of this place that is drawn */ group: THREE.Group; /** each picture: draw what the rules say */ update(dt: number): void; /** how high the ground is there; left out: flat, 0 */ ground?(x: number, z: number): number; /** its own light, after setMood */ light?(film: Film): void }
export interface Mission { n: number; name: string; /** its first part */ first: string; /** sky, sun and air; left out: the morning of mission 1 */ sky?: Outdoors; make(k: Kit): Promise<Stage> }
/** movements a mission brings along */ Crowd.extra.push('first/m2/ride.bin');
/** one line for each mission; numbers and names as in the list of missions */
export const MISSIONS: Record<number, () => Promise<Mission>> = {
  0: () => import('./m0').then((m) => m.mission),
  4: () => import('./m4').then((m) => m.mission),
  5: () => import('./m5').then((m) => m.mission),
  2: () => import('./m2').then((m) => m.mission),
};
/** the open mission: put up, and gone to */
export class Open {
  stage!: Stage; constructor(public mission: Mission, private k: Kit) {}
  async load() { const { S, scene } = this.k; this.stage = await this.mission.make(this.k); this.stage.group.visible = false; scene.add(this.stage.group); const g = S.solids.ground.bind(S.solids), own = this.stage.ground; S.solids.ground = (x: number, z: number) => (x > AT / 2 + 100 ? (own ? own(x, z) : 0) : g(x, z)); }
  enter() { const { S, world, film, scene } = this.k; world.root.visible = false; for (const c of scene.children) if (c.name === 'siege' || c.name === 'town_life') c.visible = false; this.stage.group.visible = true;
    if (this.mission.sky) { OUTDOORS.S6 = this.mission.sky; film.set('S6'); } else film.set('S2'); setMood(film); this.stage.light?.(film);
    S.foes = []; S.pals = []; S.pool = null; S.close = 9; S.ladders.forEach((l) => { l.on = false; l.up = 0; }); S.nest.on = false; S.drop = null; S.guns = [false, false, false]; S.kills = S.back = S.downs = 0; Object.assign(S.you, { x: AT, y: 0, z: 0, gun: 'rifle', ammo: 10, god: 0 }); S.start(this.mission.first as Parameters<Sim['start']>[0]); }
}
