import { voices } from '../voices';
import { plain, round } from '../plain';
import { Unseen } from '../few';
import { lighten, shade } from '../light_shape';
import { through } from '../through';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { OUTDOORS, type Outdoors } from '../../inch/places/light';
import { DAY, DUSK, FOG } from '../m18/look_village';
import { Live18 } from '../m18/look_live';
import { HorseLook } from '../m2/look_horses';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { CellarLook, DEEP } from './look_cellar';
import { Things19 } from './look_things';
import { MOUTHS } from './plan';
import { rules } from './rules';
/* Mission 19, "The robber lord's cellar". The street is mission 1's; the cellars under it lie at x = 2000. plan.ts is the cellar as numbers, state.ts what all parts share, street/below/last.ts the eight parts, look_*.ts the picture. Horses, sword, shield and old clothes come from missions 2 and 18. */
const TOWN = ['siege', 'town_life', 'shops'], MIST: Outdoors = { ...FOG, dir: new THREE.Vector3(0.52, 0.42, 0.55).normalize(), air: { ...FOG.air, haze: (FOG.air?.haze ?? 0.01) * 0.55 } }, SKY = { fog: MIST, day: DAY, late: DUSK, deep: DEEP };
export const mission: Mission = { n: 19, name: 'The robber lord’s cellar', first: 'p_19_lane', sky: MIST,
  async make(k: Kit) { voices(k.view.snd); const { S, view, world, film, scene } = k, R = rules(S, k), { M, B } = R, group = new THREE.Group(), l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), cellar = new CellarLook(world.stuff, S.solids), things = new Things19(M, B, k, cellar), live = new Live18(M, B, k, null, (_o, dt, cam) => things.update(dt, cam)), horses = new HorseLook(M.H, S, world.stuff, view.snd as never), none = { g: new THREE.BoxGeometry(0.1, 0.1, 0.1), m: world.stuff.stone };
    await horses.load(l, { rock_b: none, rock_c: none }); await live.load(); cellar.load(); cellar.heaps(MOUTHS); things.load(live); group.add(cellar.group, horses.group, live.group, things.group); through(S, 'p_19_', () => M.H.fixed || S.you.full); const first = () => (window as never as { first?: { m1: { town: { mend(): void } | null }; cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; Object.assign(window, { m19: { ...R, cellar, things, live, k } }); let sky = '';
    const start = S.start.bind(S); S.start = (p) => { const on = String(p).startsWith('p_19_'); if (p === 'p_19_lane') { world.mend(); first()?.m1.town?.mend(); for (const g of Object.values(view.works)) g!.removeFromParent(); view.works = {}; S.works = {}; S.postern.want = 0; world.standUp(false); } start(p); if (on) first()?.set(S.you.yaw, S.you.pitch); };
    const light = () => { const deep = M.place === 'cellar'; film.sun.castShadow = !deep; view.air = deep ? 0.16 : M.hour === 'late' ? 0.7 : 0.9; view.lit(deep ? [0.42, 0.28, 0.16] : null); };
    /* yards behind the houses, the field, what shells break in mission 1: never seen from here */ const unseen = new Unseen(scene, /^(yard_(things|leaf|barn|store|kitchen|take|rooms)|thing_ground|ruin_|foot_|field$|back$)/, /^(wall_cut|inch_|debris|yard_stakes|stakes|far2|bags|shop_|door_leaf)/);
    const stage: Stage = { group, light: () => { sky = ''; unseen.on(); live.enter(); }, update(dt) { const f = first(); if (!f) return; const street = M.place === 'street'; world.root.visible = street; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = street; if (M.turnTo !== null) { f.set(M.turnTo, S.you.pitch); M.turnTo = null; } if (M.H.turn) { f.set(f.yaw + M.H.turn, f.pitch); M.H.turn = 0; } const want = street ? M.hour : 'deep'; if (M.on && want !== sky) { sky = want; OUTDOORS.S6 = SKY[want]; film.set('S6'); setMood(film); light(); } horses.update(dt * S.slow, f.cam); live.update(dt * S.slow, f.cam); }, leave() { unseen.off(); live.leave(); M.clean(); view.air = 1; view.lit(null); film.sun.castShadow = true; world.mend(); first()?.m1.town?.mend(); } }; shade(group, k.scene, k.film.sun); await lighten(group); await lighten(world.root); plain(S, 19); round(S, () => M.H.mine); return stage; } };
