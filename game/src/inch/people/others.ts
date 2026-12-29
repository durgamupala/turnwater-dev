import { coarseShadow } from './shade';
import { join } from './join';
import type { Kit } from '../contract';
import type { Solids } from '../../foot/solids';
import type { Spot, Who } from '../map';
import type { Human } from '../moves/human';
import { adam } from './adam';
import { maia } from './maia';
import { dressed, make } from './stand_in';
import { isSoldier } from '../town/soldier';
import { soldier, type Soldier } from '../town/soldiers';
/* The finished figures round you. Each is loaded once and goes along from scene to scene, as you do. */
const kept = new Map<Who, Promise<Human>>();
/** Maia's own figure waits for Raju's yes (29 Dec): only with &maia */ const ownMaia = () => new URLSearchParams(location.search).has('maia');
export const finished = (w: Who) => w === 'adam' || dressed(w) || isSoldier(w);
export async function other(kit: Kit, who: Who, at: Spot, floor: number, solids: Solids): Promise<Human | Soldier> {
  /* Halden's five: light figures that play their rehearsed piece (town/soldiers.ts) */ if (isSoldier(who)) return soldier(kit, who, at, floor, solids);
  let p = kept.get(who); if (!p) { p = (who === 'adam' ? adam(kit, at) : who === 'maia' && ownMaia() ? maia(kit, at) : make(kit, who, at)).then((h) => { (h as Human).stays = true; h.root.updateMatrixWorld(true); join(h.root); coarseShadow(h.root); return h as Human; }); p.catch(() => kept.delete(who)); kept.set(who, p); }
  const h = await p; h.root.visible = true; h.floor = floor; h.pos.y = floor; h.enter(at, solids); h.pos.y = floor; for (let i = 0; i < 4; i++) h.step(1 / 30); return h;
}
