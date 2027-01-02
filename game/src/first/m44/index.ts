import { harder } from '../harder';
import { how } from '../how';
import { voices } from '../voices';
import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { lean } from '../few';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { plain } from '../plain';
import { told } from '../told';
import * as PL from './plan';
import { LiveLook } from './look_live';
import { EYE, roomOf } from './stuff';
import { X } from './plan';
import { PlaceLook, SKY } from './look_place';
import { rules, under } from './rules';
/* Mission 44, "The third door". plan.ts is the square and its houses as numbers, state.ts what all parts share, out/in/up/last.ts the twelve parts, look_place.ts what stands, look_live.ts what moves. */
const TOWN = ['siege', 'town_life', 'shops'];
export const mission: Mission = { n: 44, name: 'The third door', first: 'p_44_noon', sky: SKY.noon,
  async make(k: Kit) { voices(k.view.snd); const { S, view, world, film, scene } = k, { M, nav } = rules(S, k), L = new PlaceLook(world.stuff, M); await L.load(); const live = new LiveLook(M, k, L); live.make(); const group = new THREE.Group(); group.add(L.group, live.group);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first; Object.assign(window, { m44: { M, nav, L, live, k } }); const at = new THREE.Vector3(); let inn = 0, sky = '', fires: unknown[] | null = null;
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_44_')) { if (M.turnTo) { first()?.set(...M.turnTo); M.turnTo = null; } else first()?.set(S.you.yaw, S.you.pitch); } };
    const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; view.air = 0.35; fires = world.fires.splice(0); world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 } as never); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } world.root.visible = false; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = false; if (M.on && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; } f.cam.getWorldPosition(at); inn += ((roomOf(at.x - X, at.y, at.z) ? 1 : 0) - inn) * Math.min(1, dt * 3.5); EYE.value = 1 + 1.5 * inn; scene.environmentIntensity = SKY[M.sky].env * EYE.value; view.air = 0.35 - 0.2 * inn; const w = dt * (S.dead ? 0.25 : S.slow); L.update(w, f.cam); live.update(w, f.cam); },
      leave() { live.leave(); view.air = 1; view.lit(null); if (fires) { world.fires.splice(0); world.fires.push(...(fires as never[])); fires = null; } } };
    harder(S, 'p_44_', 1.25); plain(S, 44); how(S, 44); told(S, 44, PL.THINGS, PL.X, PL.ground); return lean(stage.group, stage, () => first()?.cam, { skip: /live44/, film: { scene, sun: film.sun } }); } };
