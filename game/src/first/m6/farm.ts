import type { Gorge } from '../m2/gorge';
import { Road, type Horse } from '../m2/state';
import type { Foe, Sim } from '../sim';
import { height, type Field } from './field';
export { clamp, hyp, live, neighbour, said, SAMI, TEMIR, V, wrap } from '../m2/state';
/** the best shot of the riders; she lives, and she isn't on your side yet */ export const SALTANAT = { kin: 2, coat: 0x39414c, scale: 1.03 };
/** the threshing engine: where it is, how fast, how much steam */
export interface Engine { x: number; z: number; y: number; yaw: number; /** the box behind it looks that way */ tyaw: number; /** straw burns on it, 0..1 */ fire: number; v: number; /** 0..1 */ steam: number; roll: number; /** a white cloud right now, seconds */ puff: number; /** drags the plough */ plough: boolean; mine: boolean }
/** what the parts of mission 6 share, and what the pictures have to know. No pictures here */
export class Farm {
  /** horses move as in mission 2 */ H = new Road({ mid: () => 0, y: height } as unknown as Gorge); eng: Engine = { x: 1962, z: 0, y: 0, yaw: Math.PI / 2, tyaw: Math.PI / 2, fire: 0, v: 0, steam: 0.7, roll: 0, puff: 0, plough: false, mine: false };
  /** how hard it blows, 0..1 */ gust = 0.4; /** the evening after */ ember = 0; /** saved so far, 0..1 */ saved = 1; hurt = 0; /** what he took out of her camp */ took = { torches: false, horses: false, map: false }; plan = 0; share: '' | 'half' | 'each' | 'mine' = ''; seen = false; built = 0; /** men with a scythe in their hands, and how far their stroke is */ cutters: { f: Foe; ph: number }[] = [];
  /** the ricks: -1 hers, 1 ours; the flag's height follows */ own: [number, number, number] = [0, 0, 0]; flags = false; /** your last stroke, 0..1, and its beat */ stroke = 0; beat = -1; /** a short quiet before the next part */ shutT = 0; /** how sure somebody is that he saw you, 0..1 */ watched = 0; /** for the test player: how he would turn the wheel */ wheel: (() => number) | null = null; want = 0; wantGust = 0.95; /** the page turns his eyes there once */ turnTo: number | null = null; strokes = 0; /** our supply wagon: called where one can buy */ shop: (dt: number) => void = () => {}; fetched = 0; after = ''; near = false; sacks: { x: number; z: number; n: number } | null = null;
  /** wagons across the lane, 0 stands .. 1 lies beside it */ blocks: { x: number; z: number; k: number; side: number }[] = []; /** which side of the engine: + left */ side(p: { x: number; z: number }) { const e = this.eng; return (p.x - e.x) * Math.cos(e.yaw) - (p.z - e.z) * Math.sin(e.yaw); }
  constructor(public F: Field) {}
  clear(S: Sim) { S.foes = []; S.pals = []; S.bullets = []; S.shots = []; this.H.horses = []; this.H.wagons = []; this.H.mine = null; this.H.fixed = false; this.cutters = []; this.beat = -1; this.eng.mine = false; this.eng.plough = false; this.eng.fire = 0; }
  put(S: Sim, x: number, z: number, yaw: number) { Object.assign(S.you, { x, z, y: height(x, z), yaw, pitch: 0, gun: 'rifle', ammo: S.mag(), vy: 0, air: 0 }); }
}
export type { Horse };
