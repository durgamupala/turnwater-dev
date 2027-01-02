import { orders } from '../orders';
import { fewAll, ready, seen } from '../cull';
import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import type { Film } from '../../inch/film';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { BoatLook } from './look_boats';
import { DEEP, DeepLook } from './look_deep';
import { DAWN, EVENING, NIGHT, RiverLook } from './look_river';
import { rules } from './rules';
const SKY = { evening: EVENING, night: NIGHT, dawn: DAWN, deep: DEEP };
/* Mission 22, "The floating market": a town of boats where weapons are forbidden, until somebody cuts the ropes. Rules: boats, plan, crew, state, market, drift, roof, bar, iron, rules. Pictures: shapes, look_boats, look_river. */
export const mission: Mission = { n: 22, name: 'The floating market', first: 'p_22_gate', sky: EVENING, async make(k: Kit): Promise<Stage> { orders(k.S, 22); const { S, view, world, film } = k, R = rules(S, k), { M } = R, first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first; const river = new RiverLook(M, R.B, world.stuff), boats = new BoatLook(R, view, world.stuff, R.Q.shops), under = new DeepLook(R, view, world.stuff); await Promise.all([river.load(), boats.load(), under.load()]); const group = new THREE.Group(); group.add(river.group, boats.group, under.group); world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(2000, -14, 300), s: 0.2 }); Object.assign(window, { m22: { ...R, river, boats, under, k } });
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_22_') && M.turnTo === null) first()?.set(S.you.yaw, S.you.pitch); };
    let sky = ''; const budget = view.crowd.budget; await ready(); fewAll(group, { not: /reeds|weed|deep/ }); const stage: Stage = { group, ground: R.ground, light: (f: Film) => { sky = M.sky; if (OUTDOORS.S6 !== SKY[M.sky]) { OUTDOORS.S6 = SKY[M.sky]; f.set('S6'); setMood(f); } f.sun.castShadow = true; river.fresh(); }, leave() { view.crowd.budget = budget; view.crowd.close = 16; view.crowd.heroes = 14; boats.leave(); M.C.clear(); M.F.clear(); },
      update(dt) { const f = first(); if (!f) return; seen(group); const w = dt * S.slow; /* two hundred fight here: the far ones in their plain shape */ view.crowd.budget = S.phase === 'p_22_ropes' || S.phase === 'p_22_drift' ? 95000 : 160000; view.crowd.close = S.phase === 'p_22_drift' ? 5 : 16; view.crowd.heroes = S.phase === 'p_22_drift' ? 9 : 14; if (M.turnTo !== null) { f.set(M.turnTo, M.pitchTo); M.turnTo = null; M.pitchTo = 0; } if (S.phase.startsWith('p_22_') && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); river.fresh(); } boats.update(w, f.cam); river.update(w, f.cam, boats.glows); river.group.visible = M.sky !== 'deep'; under.update(w, f.cam, boats.glows, boats.points); } }; return stage; } };
