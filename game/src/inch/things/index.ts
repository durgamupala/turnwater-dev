import type { PlaceId } from '../map';
import type { SceneId } from '../scenes';
import { air } from './air'; import { bridge } from './bridge'; import { kitchen } from './kitchen'; import { lane } from './lane'; import type { Thing, Things } from './list'; import { street } from './street'; import { yard } from './yard';
export const THINGS: Things = { kitchen, street, yard, lane, bridge, air };
export const thingsIn = (p: PlaceId, s: SceneId): Thing[] => (THINGS[p] ?? []).filter((t) => !t.in || t.in.includes(s));
export type { Thing, Things };
