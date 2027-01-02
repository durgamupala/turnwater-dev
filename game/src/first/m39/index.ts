import { orders } from '../orders';
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OUTDOORS } from '../../inch/places/light';
import { H } from '../../next/size';
import { ready, seen } from '../cull';
import { lighten, shade } from '../light_shape';
import { GOLD } from '../m11/look_town';
import { DAWN, DAY, DUSK, NIGHT, NOON } from '../m28/look_vale';
import { GuestLook } from '../m32/look_guests';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { ease } from '../speed';
import { who } from './folk';
import { LandLook } from './look_land';
import { TruckLook } from './look_trucks';
import { X } from './plan';
import { rules } from './rules';
/* Mission 39, "Bread for Dala": forty trucks that obey a raised hand, through two fronts, into a starving town. plan.ts is the place as numbers, convoy.ts the trucks, state.ts what all parts share, one file for each group of parts, look_*.ts the picture. */
const SKY = { night: NIGHT, dawn: DAWN, morning: DAY, noon: NOON, gold: GOLD, dusk: DUSK };
export const mission: Mission = { n: 39, name: 'Bread for Dala', first: 'p_39_yard', sky: NIGHT,
  async make(k: Kit): Promise<Stage> { orders(k.S, 39); const { S, view, world, film, scene } = k, loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), R = rules(S, k), { M } = R, group = new THREE.Group(), guests = new GuestLook(), trucks = new TruckLook(M, world.stuff, view), land = new LandLook(M, world.stuff);
    await ready(); await Promise.all([guests.load(view, true), trucks.load(loader), land.load(loader, world.houses, trucks.body)]); guests.who = who;
    group.add(land.group, guests.group, trucks.group); world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(X, -14, 900), s: 0.2 });
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; hud?: { setFar(v: boolean): void }; set(y: number, p: number): void } }).first; Object.assign(window, { m39: { ...R, guests, land, trucks, k } });
    const start = S.start.bind(S); S.start = (p) => { const on = String(p).startsWith('p_39_'); if (on) first()?.hud?.setFar(false); start(p); if (on) { guests.clear(); first()?.set(S.you.yaw, S.you.pitch); M.turnTo = null; } };
    let sky = ''; const stage: Stage = { group, ground: R.ground, light: () => { sky = ''; }, leave() { M.clear('morning'); guests.clear(); view.air = 1; view.lit(null); },
      update(dt) { const f = first(); if (!f) return; seen(land.group); seen(trucks.group); const w = dt * S.slow; if (M.turnTo !== null) { f.set(M.turnTo, S.you.pitch); M.turnTo = null; } if (M.on && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; film.sun.visible = true; view.air = M.sky === 'night' ? 0.25 : M.sky === 'dusk' ? 0.6 : 0.9; }
        land.update(w); trucks.update(w, f.cam); guests.update(w, M.on ? M.g : null, f.cam, H(), ease.grass); } }; shade(group, scene, film.sun); await lighten(land.group); return stage; } };
