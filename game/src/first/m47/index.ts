import { orders } from '../orders';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { OUTDOORS } from '../../inch/places/light';
import { lean } from '../few';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { plain } from '../plain';
import { lines } from '../signs';
import { about, GLOW } from './glow';
import { LiveLook } from './look_live';
import { PlaceLook, SKY } from './look_place';
import { room } from './plan';
import { rules, under } from './rules';
/* Mission 47, "The night of the captains". plan.ts is Dala's fortress as numbers, state.ts what the scenes share (guards who may not be hurt, tricks, cranks, ropes), up/chase/five/out/word.ts the eleven scenes, glow.ts the firelight, look_*.ts the picture. */
export const mission: Mission = { n: 47, name: 'The night of the captains', first: 'p_47_hoist', sky: SKY.night,
  async make(k: Kit) { orders(k.S, 47); const { S, view, world, film } = k, { M, nav } = rules(S, k), l = new GLTFLoader(); l.setMeshoptDecoder(MeshoptDecoder); const L = new PlaceLook(M, world.stuff), live = new LiveLook(M, k, L); await L.load(l); await live.make(); const group = new THREE.Group(); group.add(L.group, live.group);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; Object.assign(window, { m47: { M, nav, L, live, k } }); let sky = '', inn = 0, warm = 0, t = 0, fires: unknown[] | null = null, base: { c: THREE.Color; g: THREE.Color; i: number } | null = null; const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_47_')) { first()?.set(S.you.yaw, S.you.pitch); M.turnTo = null; } };
    const night = new THREE.Color(0xc4d2ea), candle = new THREE.Color(0xffd2a6), dawn = new THREE.Color(0xe2e6ee), low = new THREE.Color(0x6a7486), wood = new THREE.Color(0x9a6a40);
    const budget = view.crowd.budget; const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; fires = world.fires.splice(0); world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 } as never); base ??= { c: film.all.color.clone(), g: film.all.groundColor.clone(), i: film.all.intensity }; }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } if (!M.on) return; t += dt; const c = f.cam.position, r = room(c.x, c.y, c.z); if (M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; view.air = sky === 'dawn' ? 0.7 : 0.3; view.lit(sky === 'dawn' ? [0.55, 0.52, 0.52] : sky === 'hall' ? [0.44, 0.30, 0.18] : [0.26, 0.28, 0.33]); }
      /* people get the firelight of the place where he stands */ const at = about(S.you.x, S.you.y, S.you.z); inn += ((r ? 1 : 0) - inn) * Math.min(1, dt * 4); warm += (Math.min(1.6, at) - warm) * Math.min(1, dt * 3); const day = sky === 'dawn'; film.all.color.copy(day ? dawn : night).lerp(candle, Math.min(1, Math.max(inn, day ? 0 : warm * 0.55))); film.all.groundColor.copy(low).lerp(wood, Math.max(inn, day ? 0 : Math.min(1, warm * 0.4))); film.all.intensity = day ? 0.85 : (0.55 + 0.75 * warm) * (1 - inn) + inn * (1.9 + 0.7 * Math.min(1.5, warm)); k.scene.environmentIntensity = SKY[M.sky].env * (1 - 0.6 * inn); GLOW.value = day ? 0.35 : 1;
      /* three hundred in the yard: the far ones in their plain shape */ view.crowd.budget = M.body.length > 90 ? 130000 : 200000; view.crowd.close = M.body.length > 90 ? 6.5 : 16; view.crowd.plain = M.body.length > 250 ? 32 : M.body.length > 90 ? 40 : 1e9; film.cine.grade.exposure = SKY[M.sky].eye; const w = dt * (S.dead ? 0.25 : S.slow); L.update(w, f.cam, M.sky, t); live.update(w, f.cam); }, leave() { live.clear(); view.crowd.budget = budget; view.crowd.close = 16; view.crowd.plain = 1e9; view.air = 1; view.lit(null); if (base) { film.all.color.copy(base.c); film.all.groundColor.copy(base.g); film.all.intensity = base.i; } if (fires) { world.fires.splice(0); world.fires.push(...(fires as never[])); fires = null; } } };
    lines(S, 'p_47_', 76); plain(S, 47); return lean(group, stage, () => first()?.cam, { skip: /live47|haze47|flakes47|panes47|river47/, film: { scene: k.scene, sun: film.sun } }); } };
