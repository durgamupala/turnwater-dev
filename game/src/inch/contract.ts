import type * as THREE from 'three';
import type { Deed } from './deeds';
import type { PlaceId, Spot, Who } from './map';
import type { SceneId } from './scenes';
import type { Solids } from '../foot/solids';
/* What a part hands to the page. The page (inch.html, page.ts) belongs to the lead alone; every other part is one of these and is named in parts.ts. */

/** what a part gets */
export interface Kit { THREE: typeof THREE; renderer: THREE.WebGLRenderer; scene: SceneId; /** the clock of the game, s. Never use the real clock: slow time and the checks both turn this one */ now: () => number }

/** A place: kitchen, street, yard, lane, bridge, air. One file game/src/inch/places/<name>.ts with `export const make: MakePlace` */
export interface Place {
  /** everything it draws, in map metres. Each thing of the list carries its id as .name */ root: THREE.Object3D;
  /** moving things by id: 0 shut, 1 open. The hard edge of a `move` thing goes away while it is open */ open?: (id: string, k: number) => void;
  /** each step, dt in game seconds */ step?: (dt: number) => void;
  /** throws away every picture and shape it made. The page counts what is left */ free: () => void;
}
export type MakePlace = (kit: Kit) => Promise<Place>;

/** the moves scenes ask for by name. A person who has not got one stands or walks */
export type Move = 'stand' | 'walk' | 'run' | 'cut' | 'throw' | 'catch' | 'miss' | 'fall' | 'stir' | 'sit' | 'kneel' | 'plank' | 'aim' | 'lie' | 'carry' | 'hold1' | 'hold2' | 'laugh' | 'point' | 'give' | /** S1: Maia lies under the table and looks out */ 'under';
/** A person. One file game/src/inch/people/<name>.ts with `export const make: MakePerson`. Until then a grey one of the same height stands there */
export interface Person {
  who: Who; root: THREE.Object3D; /** feet, map metres */ pos: THREE.Vector3; yaw: number; /** m, floor to crown */ height: number;
  move: (m: Move, o?: { once?: boolean; speed?: number }) => void;
  /** where the eyes and then the head go; null = where they like */ look: (at: THREE.Vector3 | null) => void;
  /** the mouth moves for this long, s; `loud` is asked each step, 0..1 */ talk: (seconds: number, loud: () => number) => void;
  /** the middle of a hand, map metres */ hand: (side: 'left' | 'right') => THREE.Vector3;
  /** what is in the hands now: fingers close on the thing itself */ holds: (o: THREE.Object3D | null, side: 'left' | 'right' | 'both') => void; held: THREE.Object3D[];
  step: (dt: number) => void; free: () => void;
}
export type MakePerson = (kit: Kit, who: Who, at: Spot) => Promise<Person>;

/** Talk and sound, one file game/src/inch/sound/index.ts. A line is named scene.speaker.number, S3.theo.1; what is said stands in lines.ts */
export interface Sound {
  /** says it in the chosen language; gives back how long it lasts, s (also with the sound off) */ say: (line: string, from: () => THREE.Vector3) => number; loud: (who: Who) => number; hush: (who?: Who) => void;
  /** one sound at a place */ play: (name: string, at?: THREE.Vector3, volume?: number) => void;
  /** a sound that lasts: kettle, bell, hum, breath. volume 0 ends it */ keep: (name: string, volume: number, at?: THREE.Vector3) => void;
  /** 0 = the world is silent but for your own breath (S5), 1 = as usual */ world: (k: number) => void; /** the ears are here */ listen: (cam: THREE.Camera) => void; free: () => void;
}

/** something you can do now */
export interface Use { id: string; deed: Deed; at: THREE.Vector3; /** from how far, m */ reach?: number; root?: THREE.Object3D; on: () => boolean; act: () => void }
export type { Deed, PlaceId, SceneId, Solids, Who };
