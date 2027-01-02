import { harder } from '../harder';
import { how } from '../how';
import { voices } from '../voices';
import { plain, round } from '../plain';
import { told } from '../told';
import * as PL from './plan';
import { lean } from '../few';
import { through } from '../through';
import { stalls } from '../stall';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { OUTDOORS } from '../../inch/places/light';
import { HorseLook } from '../m2/look_horses';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { Live18 } from './look_live';
import { DAWN, DAY, DUSK, FOG, NIGHT, VillageLook } from './look_village';
import { height } from './plan';
import { rules } from './rules';
/* Mission 18, "Three hundred years ago". plan.ts is the street as numbers, state.ts what all parts share, blade.ts sword and shield, start/hut/dusk/siege/gap.ts the parts, look_*.ts the picture. */
const SKY = { fog: FOG, day: DAY, dusk: DUSK, night: NIGHT, dawn: DAWN }, LUM = { fog: 1.7, day: 1.5, dusk: 1.05, night: 0.22, dawn: 1.0 };
export const mission: Mission = { n: 18, name: 'Three hundred years ago', first: 'p_18_fog', sky: FOG,
  async make(k: Kit) { voices(k.view.snd); const { S, view, world, film } = k, { M, B, nav } = rules(S, k), group = new THREE.Group(), l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), village = new VillageLook(world.stuff), live = new Live18(M, B, k, village), horses = new HorseLook(M.H, S, world.stuff, view.snd as never), none = { g: new THREE.BoxGeometry(0.1, 0.1, 0.1), m: world.stuff.stone }; await Promise.all([village.load(l), horses.load(l, { rock_b: none, rock_c: none })]); await live.load(); stalls(group, world.stuff, S.solids, M.shops.list, 0.78, 1.0, -0.36, 2.2); group.add(village.group, horses.group, live.group);
    through(S, 'p_18_', () => M.H.fixed || M.broom || S.you.full); const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(2330, 6, 46), s: 0.2 }); Object.assign(window, { m18: { M, B, nav, village, live, k } });
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_18_')) first()?.set(S.you.yaw, S.you.pitch); }; let sky = 'fog', crack = 0, wind = 0;
    const light = () => { film.sun.castShadow = true; village.dark.value = LUM[M.sky]; };
    const stage: Stage = { group, ground: height, light: () => { sky = 'fog'; live.enter(); light(); }, update(dt) { const f = first(); if (!f) return; const c = f.cam; if (M.turnTo !== null) { f.set(M.turnTo, S.you.pitch); M.turnTo = null; } if (M.H.turn) { f.set(f.yaw + M.H.turn, f.pitch); M.H.turn = 0; } if (M.on && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); light(); } village.gap.value += (M.gap - village.gap.value) * Math.min(1, dt * 3); village.update(dt * S.slow, c); horses.update(dt * S.slow, c); live.update(dt * S.slow, c);
      crack -= dt; if (crack < 0) { crack = 1; const h = M.fires[0]; if (h) { const d = Math.hypot(h.x - c.position.x, h.z - c.position.z); if (d < 26) { crack = 13; view.snd.play('campfire', 1, 0.7, { d }); } } } wind -= dt; if (wind < 0) { wind = 7; view.snd.play('whoosh', 1, 0.14 + 0.2 * Math.max(0, 1 - (S.you.x - 1922) / 60), { rate: 0.4 + Math.random() * 0.15, gap: 0 }); } }, leave() { live.leave(); } }; harder(S, 'p_18_', 2.6); plain(S, 18); how(S, 18); told(S, 18, PL.THINGS, PL.X, PL.height); round(S, () => M.H.mine); return lean(stage.group, stage, () => first()?.cam, { film: { scene: k.scene, sun: k.film.sun }, many: { hedge: {}, trees: {} } }); } };
