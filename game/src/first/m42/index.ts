import { orders } from '../orders';
import * as THREE from 'three';
import { OUTDOORS, type Outdoors } from '../../inch/places/light';
import { H } from '../../next/size';
import { ready, seen } from '../cull';
import { lighten, shade } from '../light_shape';
import { NIGHT } from '../m28/look_vale';
import { GuestLook } from '../m32/look_guests';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { lines } from '../signs';
import { ease } from '../speed';
import { GLOW, INN } from './light';
import { GardenLook } from './look_garden';
import { HallLook } from './look_hall';
import { PeopleLook } from './look_people';
import { Band } from './music';
import { BAND, HZ, X } from './plan';
import { rules } from './rules';
/* Mission 42, "The masked ball". plan.ts is the house and its garden as numbers, ball.ts two hundred people who dance and stand about, state.ts what all parts share, one file for each group of parts, look_*.ts the picture, light.ts the candles, music.ts the band. */
const K = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** in the hall three chandeliers light people from above; the same night stands behind the windows */ const HALL: Outdoors = { ...NIGHT, dir: new THREE.Vector3(-0.24, 0.93, 0.27).normalize(), sun: { color: K(1, 0.82, 0.60), power: 2.7 }, env: 0.16 };
export const mission: Mission = { n: 42, name: 'The masked ball', first: 'p_42_coat', sky: NIGHT,
  async make(k: Kit): Promise<Stage> { orders(k.S, 42); const { S, view, world, film, scene } = k, R = rules(S, k), { M } = R, group = new THREE.Group(), guests = new GuestLook(), hall = new HallLook(M, world.stuff), garden = new GardenLook(M, hall, view), people = new PeopleLook(M, view, guests), band = new Band(view);
    lines(S, 'p_42_', 76); await ready(); await Promise.all([guests.load(view, ['first/m42/dance.bin']), hall.load(() => garden.load())]); guests.who = (i) => M.g.looks[i] ?? null; guests.edge = 34; people.make(); group.add(hall.group, garden.group, guests.group, people.group);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; hud?: { setFar(v: boolean): void }; set(y: number, p: number): void } }).first; Object.assign(window, { m42: { ...R, guests, hall, garden, people, band, k } });
    const start = S.start.bind(S); S.start = (p) => { const on = String(p).startsWith('p_42_'); if (on) first()?.hud?.setFar(false); start(p); if (on) { guests.clear(); first()?.set(S.you.yaw, S.you.pitch); M.turnTo = null; } };
    let steam = 0, sky = '', base = 0.7; const ears = new THREE.Color(0xffe6c8), night = new THREE.Color(0xe6ebf0); const stage: Stage = { group, ground: R.ground, light: () => { sky = ''; }, leave() { M.clear('terrace', 0, 0); guests.clear(); band.update(false, 0, 1, 0); view.air = 1; view.lit(null); film.all.color.copy(night); film.all.groundColor.set(0x8f8578); view.me.foe = view.me.foe?.folk ? null : view.me.foe; },
      update(dt) { const f = first(); if (!f) return; seen(hall.group); seen(garden.group); const w = dt * S.slow; if (M.turnTo !== null) { f.set(M.turnTo, S.you.pitch); M.turnTo = null; } const want = M.place === 'hall' ? 'hall' : 'night'; people.mine(); if (M.on && want !== sky) { sky = want; OUTDOORS.S6 = want === 'hall' ? HALL : NIGHT; film.set('S6'); setMood(film); film.sun.castShadow = true; film.sun.visible = true; base = want === 'hall' ? 1.9 : 0.7; if (want === 'hall') { film.all.color.copy(ears); film.all.groundColor.set(0xb08a62); AIRLESS(film); } else { film.all.color.copy(night); film.all.groundColor.set(0x8f8578); } view.air = want === 'hall' ? 0.5 : 0.25; INN.value = want === 'hall' ? 1 : 0; }
        if (M.on) { const inn = sky === 'hall', g = M.light; GLOW.value = g; film.all.intensity = inn ? base * (0.12 + 0.88 * g) : base; film.sun.intensity = inn ? 3.6 * (0.05 + 0.95 * g) : film.sun.userData.night ?? film.sun.intensity; if (!inn) { film.sun.userData.night ??= film.sun.intensity; const q = garden.glow; film.all.color.copy(night).add(q.clone().multiplyScalar(1.6)); film.all.intensity = base * (1 + 0.6 * (q.r + q.g + q.b)); } }
        if (M.on && S.phase === 'p_42_kitchen' && (steam -= w) < 0) { steam = 0.11; const r = Math.random; view.puffs.add({ p: new THREE.Vector3(X - 13.4 + 0.2 * r(), 1.24, 14.65 + 0.2 * r()), v: new THREE.Vector3((r() - 0.3) * 0.25, 0.55 + 0.3 * r(), -0.12 * r()), life: 3, size: 0.22, grow: 0.42, drag: 0.5, col: new THREE.Color(0.62, 0.54, 0.44), a: 0.085 } as never); } hall.update(w); guests.update(w, M.on ? M.g : null, f.cam, H(), ease.grass); const at = f.cam.position; garden.update(w, at, H()); people.update(w, at); const d = Math.hypot(S.you.x - X - BAND[1][0], S.you.z - BAND[1][1]), ins = Math.abs(S.you.z) < HZ; band.update(M.on && M.g.n > 0 && !M.g.hush && M.place !== 'garden', M.g.T, M.g.tempo, (ins ? 1 : 0.3) / (1 + (d / 14) ** 2)); } }; shade(group, scene, film.sun); await lighten(hall.group); await lighten(garden.group, { skip: /hedges42|trees42/ } as never); return stage; } };
/** a room has no haze of a battlefield */ function AIRLESS(film: { cine: { far: { set(a: number, b: number, c: number): void }; grade: { vignette: number } } }) { film.cine.far.set(60, 300, 0.1); const g = film.cine.grade as unknown as { contrast: number; vignette: number; exposure: number }; g.contrast = 1 + (g.contrast - 1) * 0.35; g.vignette = 0.22; g.exposure *= 1.12; }
