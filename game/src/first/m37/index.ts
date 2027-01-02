import { harder } from '../harder';
import { how } from '../how';
import { voices } from '../voices';
import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { lean } from '../few';
import { lite } from '../lite';
import { Thin } from '../m19/thin';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { plain } from '../plain';
import { told } from '../told';
import * as PL from './plan';
import { stalls } from '../stall';
import { LiveLook } from './look_live';
import { PlaceLook, SKY } from './look_place';
import { rules, under } from './rules';
/* Mission 37, "The false street". plan.ts is the valley and the plank street as numbers, state.ts what all parts share, in/mock/night/last.ts the twelve parts, look_place.ts the place, look_live.ts what moves. The last part plays in the real town. */
const TOWN = ['siege', 'town_life', 'shops'];
export const mission: Mission = { n: 37, name: 'The false street', first: 'p_37_road', sky: SKY.early,
  async make(k: Kit) { voices(k.view.snd); const { S, view, world, film, scene } = k, { M, nav } = rules(S, k), L = new PlaceLook(world.stuff, M); await L.load(); const live = new LiveLook(M, k, L); live.make(); const group = new THREE.Group(); group.add(L.group, live.group); stalls(L.group, world.stuff, S.solids, M.shops.list, 0.84, 1.0, -0.34, 2.25);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; m1: { town: { mend(): void } | null }; set(y: number, p: number): void } }).first; Object.assign(window, { m37: { M, nav, L, live, k } }); let sky = '', fires: unknown[] | null = null;
    const thin = new Thin(scene, 1 / 40, 1 / 9), street = await lite(world.root, { not: /crowd|hand/, seen: true, shade: true });
    const start = S.start.bind(S); S.start = (p) => { if (p === ('p_37_home' as never)) { world.mend(); first()?.m1.town?.mend(); } start(p); if (String(p).startsWith('p_37_')) first()?.set(S.you.yaw, S.you.pitch); };
    const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; view.air = 0.8; fires = world.fires.splice(0); world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 } as never); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } const town = M.on && M.place === 'town'; world.root.visible = town; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = town; L.group.visible = !town; if (M.on && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; view.lit(M.sky === 'night' ? [0.13, 0.15, 0.2] : null); } const w = dt * (S.dead ? 0.25 : S.slow); if (town) { thin.update(dt, f.cam.position); street.update(f.cam.position as never); } else thin.off(); L.update(w, f.cam); live.update(w, f.cam); },
      leave() { thin.off(); live.leave(); view.air = 1; view.lit(null); if (fires) { world.fires.splice(0); world.fires.push(...(fires as never[])); fires = null; } } };
    harder(S, 'p_37_', 1.3); plain(S, 37); how(S, 37); told(S, 37, PL.THINGS, PL.X, PL.height); return lean(stage.group, stage, () => first()?.cam, { skip: /front37|live37/, film: { scene, sun: film.sun }, many: { tents37: { far: 26 }, rocks: { far: 24 }, bushes37: { far: 22 }, carts: { far: 24 } } }); } };
