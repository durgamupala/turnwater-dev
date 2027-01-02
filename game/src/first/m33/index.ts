import { voices } from '../voices';
import { how } from '../how';
import { told } from '../told';
import * as PL from './plan';
import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { lite } from '../lite';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { plain } from '../plain';
import { through } from '../through';
import type { Town } from '../town';
import { Thin } from '../m19/thin';
import { Look33 } from './look';
import { rules } from './rules';
import { BURNING, STORM } from './sky';
import { MORNING } from '../m10/sky';
/* Mission 33, "That evening again". It plays in the town of mission 1 and the field before it, at night, and for a moment in a street at x = 2000. plan.ts is the evening as numbers, state.ts what all parts share, first/fight/twice/coat/old/home.ts the twelve parts, look.ts the picture. */
const TOWN = ['siege', 'town_life', 'shops'], SKY = { storm: STORM, city: BURNING, dawn: MORNING };
export const mission: Mission = { n: 33, name: 'That evening again', first: 'p_33_goose', sky: STORM,
  async make(k: Kit) { voices(k.view.snd); const { S, view, world, film, scene } = k, { M, nav, walls } = rules(S, k), look = new Look33(M, k); look.make(); void walls; through(S, 'p_33_', () => M.load); const first = () => (window as never as { first?: { m1: { town: Town | null }; cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; Object.assign(window, { m33: { M, nav, look, k } }); let sky = '';
    const start = S.start.bind(S); S.start = (p) => { const on = String(p).startsWith('p_33_'); if (on) { M.town = first()?.m1.town ?? null; if (p === 'p_33_goose') { world.mend(); M.town?.mend(); for (const g of Object.values(view.works)) g!.removeFromParent(); view.works = {}; S.works = {}; world.standUp(false); } } start(p); if (on) { if (M.turnTo) { first()?.set(M.turnTo[0], M.turnTo[1]); M.turnTo = null; } else first()?.set(S.you.yaw, S.you.pitch); } };
    const light = () => { const s = M.sky; film.sun.castShadow = s !== 'city'; view.air = s === 'storm' ? 0.13 : s === 'city' ? 0.4 : 0.35; view.lit(s === 'storm' ? [0.12, 0.15, 0.21] : s === 'city' ? [0.6, 0.3, 0.14] : [0.8, 0.55, 0.38]); };
    const thin = new Thin(scene, 1 / 40, 1 / 9); /* what stands in the street can't be seen from out in the field */ const inside: THREE.Object3D[] = []; scene.traverse((o) => { if (/^(photo_glass|house_glass|door_glass|door_leaf|photo_front|thing_ground|yard_rooms|shop_|deep|near$)/.test(o.name) && o.visible) inside.push(o); }); const flat: THREE.Object3D[] = []; scene.traverse((o) => { if (/^shop_(front|sign)_/.test(o.name) && o.castShadow) { o.castShadow = false; flat.push(o); } }); let hid = false; const hide = (v: boolean) => { if (v !== hid) { hid = v; for (const o of inside) o.visible = !v; } }; let base = 0.5, env = 1; const stage: Stage = { group: look.group, light: () => { sky = ''; for (const o of flat) o.castShadow = false; }, update(dt) { const f = first(); if (!f) return; const street = M.place === 'street'; world.root.visible = street; const away = M.on && street && f.cam.position.x < -26; hide(away); for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = street && !(away && c.name !== 'siege'); if (M.turnTo) { f.set(M.turnTo[0], M.turnTo[1]); M.turnTo = null; } if (M.on && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); light(); base = film.all.intensity; env = scene.environmentIntensity; } look.update(dt * S.slow, f.cam); thin.update(dt, f.cam.position, 1 + 6 * S.you.glass); const l = M.sky === 'storm' ? look.lit : 0; film.all.intensity = base + 2.2 * l; scene.environmentIntensity = env * (1 + 3.2 * l); },
      leave() { for (const o of flat) o.castShadow = true; hide(false); thin.off(); film.all.intensity = base; scene.environmentIntensity = env; view.air = 1; view.lit(null); film.sun.castShadow = true; M.clean(); S.postern.want = 0; world.mend(); M.town?.mend(); } };
    const town = await lite(world.root, { not: /crowd|hand/, seen: true, shade: true }), up = stage.update; stage.update = (dt) => { up(dt); const c = first()?.cam; if (c && M.place === 'street') town.update(c.position as never); }; plain(S, 33); how(S, 33); told(S, 33, PL.COVERS.map((c) => ({ ...c, u: undefined })), 0, () => 0); return stage; } };
