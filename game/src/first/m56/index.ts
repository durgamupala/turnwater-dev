import { orders } from '../orders';
import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { lean } from '../few';
import { EYE } from '../m44/stuff';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { plain } from '../plain';
import { lines } from '../signs';
import { LiveLook } from './look_live';
import { TownLook } from './look_town';
import { ROOMS, X } from './plan';
import { rules, under } from './rules';
import { LIT, SKY } from './sky';
/* Mission 56, "Forty thousand names". plan.ts is the quarter as numbers, names.ts who looks for whom, state.ts what the scenes have in common (pairs who hold hands, the returned, clocks, water, boat, fire), one/two/three.ts the fourteen scenes, look_*.ts the picture. */
const TOWN = ['siege', 'town_life', 'shops'];
export const mission: Mission = { n: 56, name: 'Forty thousand names', thanks: 'Movements of the Late: 100STYLE by Ian Mason, Sebastian Starke and Taku Komura, CC BY 4.0, changed for this game.', first: 'p_56_line', sky: SKY.grey,
  async make(k: Kit) { orders(k.S, 56); const { S, view, world, film, scene } = k, { M, nav } = rules(S, k), C = new TownLook(M, world.stuff); await C.load(); const live = new LiveLook(M, k, C); await live.load(); const group = new THREE.Group(); group.add(C.group, live.group);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first; Object.assign(window, { m56: { M, nav, C, live, k } }); const at = new THREE.Vector3(); let inn = 0, sky = '', fires: unknown[] | null = null;
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_56_')) { first()?.set(S.you.yaw, S.you.pitch); M.turnTo = null; } }; const budget = view.crowd.budget;
    const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; fires = world.fires.splice(0); world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 } as never); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } if (!M.on) return; world.root.visible = false; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = false;
        if (M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; view.lit(LIT[M.sky]); } f.cam.getWorldPosition(at); const room = ROOMS.some((r) => at.x - X > r.u0 - 0.2 && at.x - X < r.u1 + 0.2 && at.z > r.z0 - 0.2 && at.z < r.z1 + 0.3 && at.y > r.y - 0.2 && at.y < r.y + r.h + 0.2), q = SKY[M.sky], dark = /night|moon/.test(M.sky); inn += ((room ? 1 : 0) - inn) * Math.min(1, dt * 4); EYE.value = room ? (dark ? 0.38 : 0.8) : dark || M.lamps > 0.5 ? 0.6 : 0.3; scene.environmentIntensity = q.env + ((dark ? 0.6 : 0.85) - q.env) * inn; film.cine.grade.exposure = q.eye * (1 + 0.22 * inn); view.air = 1 - 0.75 * inn;
        const n = S.pals.length + S.foes.length; view.crowd.budget = n > 70 ? 150000 : 190000; view.crowd.plain = n > 70 ? 22 : 1e9; live.update(dt * (S.dead ? 0.25 : S.slow), f.cam); C.update(dt, at, live.burning()); },
      leave() { live.clear(); view.crowd.budget = budget; view.crowd.plain = 1e9; view.air = 1; view.lit(null); EYE.value = 1; if (fires) { world.fires.splice(0); world.fires.push(...(fires as never[])); fires = null; } } };
    lines(S, 'p_56_', 76); plain(S, 56); return lean(group, stage, () => first()?.cam, { skip: /live56|plain56|water56|halo56/, film: { scene, sun: film.sun } } as never); } };
