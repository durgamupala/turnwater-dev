import * as THREE from 'three';
import { Hero } from '../../foot/hero';
import type { Solids } from '../../foot/solids';
import type { Kit } from '../contract';
import type { Spot } from '../map';
import { cuffs } from '../people/cuff';
import { human, type Human } from './human';
/* YOU: the finished figure of foot/hero.ts with all his clothes, moved like everybody else in An Inch by human.ts. The hero only dresses him: coat, hands with nails, eyes. */
export const YOU = { fits: 'inch/you_fits.bin', walks: 'man.bin' };
export async function dressed(solids: Solids, gl: THREE.WebGLRenderer) { const h = new Hero(solids); await h.load(undefined, undefined, gl); const root = h.bareBody(); { const s = root.getObjectByName('hero_lod0_1'), c = root.getObjectByName('coat2'); if (s && c) cuffs(s as THREE.SkinnedMesh, c as THREE.SkinnedMesh, (n) => h.bones[n]); } return { h, root }; }
/** Loaded once: free() at the end of a scene only takes him off the page; `you.enter(spot, solids)` begins the next scene with him. For good: `stays = false`, then free() */
export async function you(kit: Kit, solids: Solids, at: Spot, fits = YOU.fits): Promise<Human> {
  const { h, root } = await dressed(solids, kit.renderer), p = await human(kit, 'you', at, root, fits, YOU.walks); p.dress = (dt) => h.worn(dt, p.pos, p.yaw, p.body.mover ? Math.hypot(p.vel.x, p.vel.z) : 0); p.stays = true; p.entered = (s) => { if (s) h.solids = s; }; return p;
}
