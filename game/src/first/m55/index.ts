import * as THREE from 'three';
import { OUTDOORS, type Outdoors } from '../../inch/places/light';
import { lean } from '../few';
import { EYE } from '../m44/stuff';
import { tex } from '../m20/look_place';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { LateLook } from '../late/look_late';
import { SKY as S51 } from '../m51/look_out';
import { plain } from '../plain';
import { voices } from '../voices';
import { materials55 } from './look_kit';
import { CityLook } from './look_city';
import { OperaLook } from './look_opera';
import { LiveLook } from './look_live';
import { StoreLook } from './look_store';
import { SHOW } from './opera';
import { X } from './plan';
import { rules, under } from './rules';
/* Mission 55, "The city that can't sleep". plan.ts is every place as numbers, road.ts the way of the tram, state.ts what the night has in common (the Late, lifts, clock, water), store/top/tram/opera/dam.ts its twenty-two parts; look_kit.ts what things are made of and how light lies on them, look_goods.ts the things, look_store.ts the store, look_live.ts what moves. */
const TOWN = ['siege', 'town_life', 'shops'], K = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** the moon stands high, so that it comes down through the glass roof to the ground floor */ const NIGHT: Outdoors = { ...S51.night, dir: new THREE.Vector3(0.16, 0.93, 0.33).normalize(), sun: { color: K(0.62, 0.76, 1), power: 2.0 }, env: 0.62, eye: 1.2 }, STORE: Outdoors = { ...NIGHT, dir: new THREE.Vector3(0.05, 0.97, 0.12).normalize() }, SKY: Record<string, Outdoors> = { night: NIGHT, store: STORE, opera: NIGHT, morning: S51.grey };
export const mission: Mission = { n: 55, name: 'The city that can’t sleep', first: 'p_55_door', sky: SKY.night,
  async make(k: Kit) { const { S, view, world, film, scene } = k; voices(view.snd); const { M } = rules(S, k), group = new THREE.Group(); const late = new LateLook(view, M.late); group.add(late.group); const [mats, sn, snn] = await Promise.all([materials55(world.stuff), tex('first/m20/snow_d.webp'), tex('first/m20/snow_n.webp', false)]); const L = new StoreLook(mats); L.load([sn, snn]); const live = new LiveLook(M, k, L, mats); live.load(); const city = new CityLook(mats, L.ground, L.pane); city.load(); const opera = new OperaLook(M, k, mats); await opera.load(); group.add(opera.group, L.group, live.group, city.group);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first; Object.assign(window, { m55: { M, k, L, live, city, opera, EYE } });
    /* plain shapes for the places that have no picture yet */ const box = new THREE.BoxGeometry(1, 1, 1), mats0 = new Map<string, THREE.Material>(), all = S.solids.list.filter((s) => Math.abs(s.z) > 40 && /^(dam|parapet)55$|^wheel/.test(s.id ?? '')).map((s) => { const c = (s.id ?? '').replace(/_.*/, ''); let m = mats0.get(c); if (!m) mats0.set(c, (m = new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL((mats0.size * 0.37) % 1, 0.14, 0.42), roughness: 0.9 }))); const q = new THREE.Mesh(box, m); q.name = s.id ?? ''; group.add(q); return { s, q }; });
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_55_')) { if (M.turnTo) { first()?.set(...M.turnTo); M.turnTo = null; } else first()?.set(S.you.yaw, S.you.pitch); } }; let sky = '', inn = 1; const at = new THREE.Vector3(); let fires: unknown[] | null = null;
    const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; view.air = 0.3; fires = world.fires.splice(0); world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 } as never); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } world.root.visible = false; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = false; if (M.on && SKY[M.sky] && M.sky !== sky) { const same = sky && SKY[sky] === SKY[M.sky]; sky = M.sky; if (!same) { OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; } } f.cam.getWorldPosition(at);
        const u = at.x - X, show = opera.shown, store = show || Math.abs(u) < 20 && Math.abs(at.z) < 15 && at.y < 21.9; inn += ((store ? 1 : 0) - inn) * Math.min(1, dt * 4); EYE.value += ((show ? 0.42 + 0.75 * SHOW.stage + 0.5 * SHOW.house : 0.95 + 0.75 * M.power) - EYE.value) * Math.min(1, dt * 3); const env = SKY[M.sky]?.env ?? 0.6; scene.environmentIntensity = env + (0.62 * EYE.value - env) * inn; view.air = 0.3 - 0.12 * inn; L.globe.color.setRGB(0.25 + 2.6 * M.power, 0.25 + 2.1 * M.power, 0.26 + 1.3 * M.power); L.group.visible = Math.abs(at.z) < 60; L.look(u, at.y, at.z);
        for (const { s, q } of all) { q.visible = !s.off; q.position.set(s.x, (s.y0 + s.y1) / 2, s.z); q.scale.set(s.hx * 2, s.y1 - s.y0, s.hz * 2); q.rotation.y = s.turn ?? 0; } const w = dt * (S.dead ? 0.25 : S.slow); live.update(w, f.cam); city.update(w, M); opera.update(w, f.cam); if (opera.shown) opera.lights(live.lights); late.update(w); },
      leave() { live.leave(); opera.leave(); view.air = 1; EYE.value = 1; if (fires) { world.fires.splice(0); world.fires.push(...(fires as never[])); fires = null; } } };
    plain(S, 55); return lean(stage.group, stage, () => first()?.cam, { skip: /live55|city55|opera55|late/, film: { scene, sun: film.sun } }); } };
