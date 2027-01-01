import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { Away } from '../away';
import { join } from '../few';
import { lighten, shade } from '../light_shape';
import { GOLD } from '../m11/look_town';
import { DAY, DUSK } from '../m18/look_village';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { H } from '../../next/size';
import { ease } from '../speed';
import { FairLook } from './look_fair';
import { GuestLook } from './look_guests';
import { YardLook } from './look_yard';
import { rules } from './rules';
/* Mission 32, "Eight sets of footprints". The street is mission 1's on a market day; the roofs and the wedding lie at x = 2000. plan.ts is the market as numbers, guests.ts the thousand people, state.ts what all parts share, one file for each group of parts, look_*.ts the picture. */
const TOWN = ['siege', 'town_life', 'shops'], SKY = { morning: DAY, noon: GOLD, late: GOLD, dusk: DUSK };
export const mission: Mission = { n: 32, name: 'Eight sets of footprints', first: 'p_32_flour', sky: DAY,
  async make(k: Kit) { const { S, view, world, film, scene } = k, R = rules(S, k), { M } = R, group = new THREE.Group(), guests = new GuestLook(), fair = new FairLook(world.stuff, M); await guests.load(view); guests.who = (i) => M.dress(i); fair.make(); const yard = new YardLook(world.stuff, M); await yard.make(world.houses); { /* boards, shop fronts and wheels of the street: one drawing for each stuff */ const l: THREE.Object3D[] = [], all = new THREE.Group(); all.name = 'fair_signs'; for (const c of scene.children) if (TOWN.includes(c.name)) { c.updateMatrixWorld(true); c.traverse((o) => { const m = o as THREE.Mesh; if (!/^(haze|shop_front_|shop_sign_)/.test(o.name) || !m.isMesh) return; const q = new THREE.Mesh(m.geometry, m.material); q.applyMatrix4(m.matrixWorld); q.receiveShadow = true; l.push(q); }); } join(l, all, 'fair_signs', 200, false); fair.group.add(all); } group.add(guests.group, fair.group, yard.group);
    const first = () => (window as never as { first?: { m1: { town: { mend(): void } | null }; cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; Object.assign(window, { m32: { ...R, guests, fair, yard, k } }); let sky = '';
    let on = false; const mend = () => { open(true); unseen.off(); world.mend(); first()?.m1.town?.mend(); for (const g of Object.values(view.works)) g!.removeFromParent(); view.works = {}; S.works = {}; S.postern.want = 0; world.standUp(false); if (on) unseen.on(); };
    const start = S.start.bind(S); S.start = (p) => { const on = String(p).startsWith('p_32_'); if (on && M.place !== 'street' || p === 'p_32_flour') mend(); start(p); if (on) { guests.clear(); first()?.set(S.you.yaw, S.you.pitch); } };
    /* the lane behind the houses lies in their shadow already */ scene.traverse((o) => { if (o.name === 'inch_lane') o.castShadow = false; });
    /* yards, the field, sandbags and what shells break in mission 1: not on a market day */ const unseen = new Away(scene, /^(haze|shop_front_.*|shop_sign_.*|cart_wheel_.*|yard_.*|thing_ground|foot_.*|wall_cut|inch_yard|bags.*|cover\d|east\d|debris|counter|oil_cart|stakes|lane_stakes.*|basket_far.*|handcart.*|cart)$/); Object.assign(window, { gone32: unseen }); /* from the wall one sees the field, from the street nobody does */ const beyond = new Away(scene, /^(field|back|turf.*|ruin_.*)$/); let wide = true; const open = (v: boolean) => { if (v === wide) return; wide = v; if (v) beyond.off(); else beyond.on(); };
    const stage: Stage = { group, light: () => { sky = ''; on = true; unseen.off(); unseen.on(); }, update(dt) { const f = first(); if (!f) return; open(!M.on || S.phase === ('p_32_last' as never)); const street = M.place === 'street'; world.root.visible = street; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = street; if (M.turnTo !== null) { f.set(M.turnTo, S.you.pitch); M.turnTo = null; } if (M.on && M.hour !== sky) { sky = M.hour; OUTDOORS.S6 = SKY[M.hour]; film.set('S6'); setMood(film); view.air = 0.9; view.lit(null); film.sun.castShadow = true; } fair.update(f.cam); yard.update(dt * S.slow, f.cam); guests.update(dt * S.slow, M.on ? M.g : null, f.cam, H(), ease.grass); }, leave() { on = false; open(true); unseen.off(); M.shut(); guests.clear(); view.air = 1; view.lit(null); world.mend(); first()?.m1.town?.mend(); } }; shade(group, scene, film.sun); await lighten(fair.group); await lighten(yard.group); await lighten(world.root); return stage; } };
