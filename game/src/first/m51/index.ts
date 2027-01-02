import { voices } from '../voices';
import { how } from '../how';
import { told } from '../told';
import * as PL from './plan';
import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { lean } from '../few';
import { EYE } from '../m44/stuff';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { plain } from '../plain';
import { LiveLook } from './look_live';
import { OutLook, SKY } from './look_out';
import { TrainLook } from './look_train';
import { C, carOf, CARS, X } from './plan';
import { rules, under } from './rules';
/* Mission 51, "Four hundred sleeping". plan.ts is the train as numbers, state.ts what the night has in common (noise, things that rattle, legs, doors, quiet guns), station/sleep/bag/wake/front/edge.ts its twenty-two parts, look_train.ts and look_things.ts the carriages, look_out.ts what goes past them, look_live.ts what moves. */
const TOWN = ['siege', 'town_life', 'shops'];
export const mission: Mission = { n: 51, name: 'Four hundred sleeping', first: 'p_51_platform', sky: SKY.night,
  async make(k: Kit) { const { S, view, world, film, scene } = k, { M, nav } = rules(S, k), L = new TrainLook(world.stuff), O = new OutLook(M); await L.load(); await O.load(L.mats, world.stuff); const live = new LiveLook(M, k, L, O); await live.load(); const group = new THREE.Group(); group.add(L.group, O.group, live.group);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first; Object.assign(window, { m51: { M, nav, L, O, live, k } }); const at = new THREE.Vector3(); let inn = 1, sky = '', fires: unknown[] | null = null;
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_51_')) { if (M.turnTo) { first()?.set(...M.turnTo); M.turnTo = null; } else first()?.set(S.you.yaw, S.you.pitch); } };
    const snd = view.snd as unknown as { ride?(k: number): void }; voices(view.snd);
    const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; view.air = 0.3; fires = world.fires.splice(0); world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 } as never); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } world.root.visible = false; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = false; if (M.on && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; } f.cam.getWorldPosition(at); const u = at.x - X, inside = Math.abs(at.z) < 1.5 && at.y > -0.3 && at.y < 2.7 && u > -117 && u < 117, car = CARS[carOf(u)].k; inn += ((inside ? 1 : 0) - inn) * Math.min(1, dt * 4); /* how bright it is inside: lamps at night; the white carriage by its own light; morning through the windows */ const e = car === 'pale' ? 0.2 + 0.5 * M.white : M.sky === 'night' ? 1.0 : M.sky === 'grey' ? 1.15 : 1.5; EYE.value += (e * (M.tunnel > 0.5 ? 0.72 : 1) * (M.lampOut && car === 'cards' ? 0.4 : 1) - EYE.value) * Math.min(1, dt * 4); const env = SKY[M.sky].env; scene.environmentIntensity = env + (Math.min(1.3, (car === 'pale' ? 1.25 : M.sky === 'night' ? 0.9 : 1.0) * EYE.value) - env) * inn; view.air = 0.3 - 0.2 * inn; snd.ride?.(M.on ? Math.min(1, M.v / 20) * (1 + 0.5 * M.tunnel) : 0); const w = dt * (S.dead ? 0.25 : S.slow); O.update(w, f.cam); live.update(w, f.cam); },
      leave() { live.leave(); snd.ride?.(0); view.air = 1; view.lit(null); EYE.value = 1; if (fires) { world.fires.splice(0); world.fires.push(...(fires as never[])); fires = null; } } };
    plain(S, 51); how(S, 51); told(S, 51, PL.THINGS, PL.X, () => 0); void C; return lean(stage.group, stage, () => first()?.cam, { skip: /live51|outside51/, film: { scene, sun: film.sun } }); } };
