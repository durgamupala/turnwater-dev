import { orders } from '../orders';
import { fewAll, ready, seen } from '../cull';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OUTDOORS } from '../../inch/places/light';
import type { Film } from '../../inch/film';
import { Look as PitLook } from '../m5/look';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { BuildLook } from './look_build';
import { DAWN, DAY, DUSK, HillLook, NIGHT } from './look_hill';
import { MineLook } from './look_mine';
import { rules } from './rules';
const SKY = { day: DAY, dusk: DUSK, night: NIGHT, dawn: DAWN };
/* Mission 16, "Dig in": a hill to build on, iron underneath it, five hundred men in the valley, and a pot of soup. Rules: hill, state, horde, hand, day, dark, tower, mine, soup, rules. Pictures: look_*.ts. */
export const mission: Mission = { n: 16, name: 'Dig in', first: 'p_16_dig', sky: DAY, async make(k: Kit): Promise<Stage> { orders(k.S, 16); const { S, view, world, film } = k, R = rules(S, k), { M, pit } = R, first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first, l = new GLTFLoader();
    const look = new HillLook(M, world.stuff), built = new BuildLook(R, view, world.stuff, look), deep = new PitLook(pit.W, S, view, world, k.scene), low = new MineLook(M, pit, view, world.stuff); await look.load(l); await built.load(l); const group = new THREE.Group(), up = new THREE.Group(); up.add(look.group, built.group); deep.group.visible = low.group.visible = false; group.add(up, deep.group, low.group);
    pit.W.roof = (x, z) => deep.earth.roof(x, z); pit.built = () => { deep.place(); low.place(); }; world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(2003, -12, 214), s: 0.2 }); Object.assign(window, { m16: { ...R, look, built, deep, low, k } });
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_16_')) first()?.set(S.you.yaw, S.you.pitch); };
    /** each sky has its own light; down below there are only lamps */ let sky = 'day', under = false; const light = (f: Film) => { under = S.you.z < 150 && pit.on; up.visible = !under; deep.group.visible = low.group.visible = under; if (under) { deep.light(f); return; } f.sun.castShadow = true; };
    await ready(); fewAll(group, { not: /grass|tuft|leaf/ }); const stage: Stage = { group, ground: R.ground, light: (f) => { sky = M.sky; if (OUTDOORS.S6 !== SKY[M.sky]) { OUTDOORS.S6 = SKY[M.sky]; f.set('S6'); setMood(f); } light(f); }, leave() { built.leave(); view.poles = null; if (pit.on) pit.free(); },
      update(dt) { const f = first(); if (!f) return; seen(group); const c = f.cam, w = dt * S.slow; if (M.turnTo !== null) { f.set(M.turnTo, M.pitchTo); M.turnTo = null; M.pitchTo = 0; } const now = S.you.z < 150 && pit.on; if (S.phase.startsWith('p_16_') && (M.sky !== sky || now !== under)) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); light(film); } if (under) { deep.update(dt); low.update(w, c); } else { (deep as unknown as { pick: THREE.Object3D }).pick.visible = false; look.update(w, c); built.update(w, c); } } }; return stage; } };
