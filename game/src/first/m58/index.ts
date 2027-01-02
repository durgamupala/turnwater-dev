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
import { Kardum } from './look_town';
import { rules, under } from './rules';
import { LIT, SKY } from './sky';
/* Mission 58, "The strike". plan.ts is the steel town as numbers, mass.ts the nine hundred on the square, state.ts what the scenes have in common (slabs, hammers, crane, iron, tram), one/two/three/four.ts the fourteen scenes, look_*.ts the picture. */
const TOWN = ['siege', 'town_life', 'shops'];
export const mission: Mission = { n: 58, name: 'The strike', first: 'p_58_square', sky: SKY.morning,
  async make(k: Kit) { orders(k.S, 58); const { S, view, world, film, scene } = k, { M, nav } = rules(S, k), C = new Kardum(M, world.stuff); await C.load(); const live = new LiveLook(M, k, C); await live.load(); const group = new THREE.Group(); group.add(C.group, live.group);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first; Object.assign(window, { m58: { M, nav, C, live, k } }); const at = new THREE.Vector3(); let inn = 0, sky = '', dark = -1, fires: unknown[] | null = null;
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_58_')) { first()?.set(S.you.yaw, S.you.pitch); M.turnTo = null; } }; const budget = view.crowd.budget;
    const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; fires = world.fires.splice(0); world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 } as never); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } if (!M.on) return; world.root.visible = false; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = false; f.cam.getWorldPosition(at); const w = dt * (S.dead ? 0.25 : S.slow); live.update(w, f.cam); C.update(w, at, live.hot()); inn += (C.inn - inn) * Math.min(1, dt * 4);
        if (M.sky !== sky) { sky = M.sky; dark = -1; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); C.uSun.value.copy(SKY[M.sky].dir); C.uBeam.value = { morning: 0.05, day: 0.06, noon: 0.06, eve: 0.07 }[M.sky]; film.sun.castShadow = true; } const d = inn > 0.5 ? 1 : 0; if (d !== dark) { dark = d; const l = LIT[M.sky]; view.lit(d ? [l[0] * 0.72, l[1] * 0.68, l[2] * 0.64] : l); } const q = SKY[M.sky]; EYE.value = 0.62; scene.environmentIntensity = q.env + (0.72 - q.env) * inn; film.cine.grade.exposure = q.eye * (1 + 0.28 * inn); view.air = 1 - 0.6 * inn; const n = S.pals.length + S.foes.length + (M.mass.n ? 30 : 0); view.crowd.budget = n > 40 ? 150000 : 190000; view.crowd.plain = n > 40 ? 22 : 1e9; },
      leave() { live.clear(); view.crowd.budget = budget; view.crowd.plain = 1e9; view.air = 1; view.lit(null); EYE.value = 1; if (fires) { world.fires.splice(0); world.fires.push(...(fires as never[])); fires = null; } } };
    lines(S, 'p_58_', 76); plain(S, 58); return lean(group, stage, () => first()?.cam, { skip: /live58|plain58|halo56|halo58|sky58/, film: { scene, sun: film.sun } } as never); } };
