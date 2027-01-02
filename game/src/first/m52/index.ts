import { orders } from '../orders';
import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { lean } from '../few';
import { EYE } from '../m44/stuff';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { plain } from '../plain';
import { lines } from '../signs';
import { CampLook } from './look_camp';
import { LandLook } from './look_land';
import { LiveLook } from './look_live';
import { rules, under } from './rules';
import { LIT, SKY } from './sky';
/* Mission 52, "Snowed in". plan.ts is the white plain and the ring as numbers, state.ts what the days have in common (carriages, the frozen, fires, wolves, the train that never stops), first/wolves/second/third.ts the thirteen scenes, look_*.ts the picture. */
const TOWN = ['siege', 'town_life', 'shops'];
export const mission: Mission = { n: 52, name: 'Snowed in', thanks: 'With thanks to Josué Boisvert (a cow that became our reindeer), Sketchfab, CC BY 4.0. Movements of the Late: 100STYLE by Ian Mason, Sebastian Starke and Taku Komura, CC BY 4.0. Both changed for this game.', first: 'p_52_rope', sky: SKY.storm,
  async make(k: Kit) { orders(k.S, 52); const { S, view, world, film, scene } = k, { M, nav } = rules(S, k), C = new CampLook(M, world.stuff), L = new LandLook(M); await C.load(); await L.load(C.mats); const live = new LiveLook(M, k, C, L); await live.load(); const group = new THREE.Group(); group.add(C.group, L.group, live.group);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first; Object.assign(window, { m52: { M, nav, C, L, live, k } }); const at = new THREE.Vector3(); let inn = 0, sky = '', fires: unknown[] | null = null;
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_52_')) { first()?.set(S.you.yaw, S.you.pitch); M.turnTo = null; } }; const budget = view.crowd.budget;
    const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; fires = world.fires.splice(0); world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 } as never); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } if (!M.on) return; world.root.visible = false; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = false;
        if (M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; view.lit(LIT[M.sky]); } f.cam.getWorldPosition(at); C.update(at); L.update(); inn += ((C.near >= 0 ? 1 : 0) - inn) * Math.min(1, dt * 4); const q = SKY[M.sky], dark = /night|moon/.test(M.sky); EYE.value = C.near >= 0 ? (M.lit[C.near] ? 1.0 : dark ? 0.35 : 0.6) : 0.9; scene.environmentIntensity = q.env + ((dark ? 0.7 : 0.9) - q.env) * inn; film.cine.grade.exposure = q.eye * (1 + 0.25 * inn); view.air = 0.35 - 0.2 * inn;
        const n = S.pals.length + S.foes.length; view.crowd.budget = n > 90 ? 150000 : 200000; view.crowd.plain = n > 90 ? 26 : 1e9; live.update(dt * (S.dead ? 0.25 : S.slow), f.cam); },
      leave() { live.clear(); view.crowd.budget = budget; view.crowd.plain = 1e9; view.air = 1; view.lit(null); EYE.value = 1; if (fires) { world.fires.splice(0); world.fires.push(...(fires as never[])); fires = null; } } };
    lines(S, 'p_52_', 76); plain(S, 52); return lean(group, stage, () => first()?.cam, { skip: /live52|plain52|beyond52/, film: { scene, sun: film.sun }, many: { birch52: { far: 34, cells: 14 }, fir52: { far: 40 } } } as never); } };
