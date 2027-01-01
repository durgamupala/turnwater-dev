import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OUTDOORS, type Outdoors } from '../../inch/places/light';
import { latch, tidy } from '../around';
import { seen } from '../cull';
import { LateLook } from '../late/look_late';
import { lite } from '../lite';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { near } from '../near';
import { plain } from '../plain';
import { stalls } from '../stall';
import { Thin } from '../m19/thin';
import type { Siege } from '../wall';
import type { Town } from '../town';
import { HillLook, SKIES as HILL } from '../m43/look_hill';
import { PlayLook as HillPlay } from '../m43/look_play';
import { ShipLook as Landships } from '../m43/look_ship';
import { ground as hillGround } from '../m43/plan';
import { PlayLook as RiverPlay, SKIES as RIVER } from '../m38/look_play';
import { ShipLook as PrisonShip } from '../m38/look_ship';
import { ground as shipGround } from '../m38/plan';
import { MORNING } from '../m10/sky';
import { CHAT } from './chat';
import { LiveLook } from './look_live';
import { MassLook } from './look_mass';
import { RamLook } from './look_ram'; import { RoomLook } from './look_rooms';
import { GirlLook } from './look_girl';
import { BoardLook, StormLook } from './look_storm';
import { HX, HH } from './places';
import { rules } from './rules';
import type { Sky } from './war';
/* Mission 48, All of them. It borrows the town of mission 1, the hill of 43 and the old ship of 38, and brings two houses of its own. places.ts the houses as numbers, war.ts what all parts share, town/house/fronts/storm/dala.ts the eleven parts, mass.ts two thousand people, look_*.ts the pictures. */
const K = (r: number, g: number, b: number) => new THREE.Color(r, g, b), D = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).normalize();
const day = HILL.morning, frost: Outdoors = { ...MORNING, air: { ...MORNING.air, haze: 0.0016, from: 40 } }, smoke: Outdoors = { ...day }, storm: Outdoors = { ...HILL.noon, dir: D(0.30, 0.84, 0.34), sun: { color: K(0.94, 0.95, 0.92), power: 2.2 }, env: 1.0, eye: 1.18, sky: { ...HILL.noon.sky, zenith: K(0.36, 0.41, 0.44), mid: K(0.27, 0.31, 0.34), low: K(0.23, 0.25, 0.265), glow: K(0.5, 0.52, 0.5), cloudLit: K(0.50, 0.52, 0.52), cloudDark: K(0.16, 0.18, 0.20), cover: 0.95, seed: 6.1 }, air: { cool: K(0.24, 0.265, 0.285), warm: K(0.30, 0.31, 0.31), haze: 0.0055, from: 12 } }, after: Outdoors = { ...HILL.low }, dark: Outdoors = { ...HILL.night }, fire: Outdoors = { ...HILL.night, sky: { ...HILL.night.sky, low: K(0.20, 0.085, 0.04), mid: K(0.07, 0.045, 0.045) }, air: { cool: K(0.07, 0.05, 0.045), warm: K(0.22, 0.10, 0.05), haze: 0.012, from: 6 } }, grey: Outdoors = { ...HILL.fog };
export const SKIES: Record<Sky, Outdoors> = { dawn: MORNING, frost, smoke, storm, after, dark, fire, grey };
const TOWN = ['siege', 'town_life', 'shops'];
export const mission: Mission = { n: 48, name: 'All of them', thanks: 'Movements of the Late: 100STYLE by Ian Mason, CC BY 4.0, changed for this game.', first: 'p_48_name', sky: MORNING,
  async make(k: Kit) { const { S, world, film, view, scene } = k, first = () => (window as never as { first?: { m1: { town: Town | null; siege: Siege | null }; cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first, { M, shops } = rules(S, k, () => first()?.m1.siege ?? null), group = new THREE.Group(); group.name = 'm48';
    const hill = new HillLook(world.stuff), ship = new PrisonShip(world.stuff), mass = new MassLook(M); await Promise.all([hill.load(), ship.load(), mass.load()]); const tanks = new Landships(M.H, hill.stock), hplay = new HillPlay(k, M.H, hill.stock), river = new RiverPlay(k, M.T, ship); tanks.load(); hplay.load(); await river.load(); const rooms = new RoomLook(M, hill.stock), rain = new StormLook(M), deck = new BoardLook(M, hill.stock), live = new LiveLook(k, M, hill.stock), lates = new LateLook(view, M.late); rooms.load(); live.load(); const ram = new RamLook(M, hill.stock); ram.load(); const girl = new GirlLook(M); await girl.load(rooms.cloth); const onHill = new THREE.Group(), onRiver = new THREE.Group(), inTown = new THREE.Group(); onHill.add(hill.group, tanks.group, hplay.group, rain.group, deck.group); onRiver.add(ship.group, river.group); stalls(inTown, world.stuff, S.solids, shops, 0.84, 1.15, -0.34, 2.25); group.add(onHill, onRiver, inTown, mass.group, ram.group, rooms.group, girl.group); void GLTFLoader; (window as never as { m48: unknown }).m48 = { M, hill, ship, mass, rooms, live, rain, lates, girl };
    let sky: Sky | '' = '', turned = false; const start = S.start.bind(S); S.start = (p) => { const on = String(p).startsWith('p_48_'); if (on && p === 'p_48_name') { world.mend(); first()?.m1.town?.mend(); for (const g of Object.values(view.works)) g!.removeFromParent(); view.works = {}; S.works = {}; world.standUp(false); } start(p); if (on) { if (M.place === 'ship') river.reset(); turned = false; look(); } }; const look = () => { const f = first(); if (!f || !M.turnTo) return; f.set(M.turnTo[0], M.turnTo[1]); M.turnTo = null; turned = true; }; void turned;
    const lh = await lite(hill.still, { shade: true }), ls = await lite(ship.group, { shade: true }); near(S, 'p_48_', CHAT, ['p_48_wall', 'p_48_house', 'p_48_river', 'p_48_hill', 'p_48_sky', 'p_48_back', 'p_48_dala', 'p_48_down', 'p_48_bed']); tidy(S, 'p_48_', (f) => f.side === 0 && f.own === 'sat', false); plain(S, 48);
    let nth = 0; const shut = ['Not out there. What you’re looking after is in here.', 'Barred. The bar’s as old as the house.', 'Shut. They’ll open it soon enough.']; latch(S, 'p_48_', () => (M.place !== 'home' ? [] : [{ x: HX - 1.05, y: 0, z: 4.0, r: 1.5, s: M.leaves.leaf_door.open ? '' : 'OPEN', go: () => S.say(shut[nth++ % 3]) }, { x: HX - 5.0, y: 0, z: -0.1, r: 1.5, s: M.leaves.leaf_back.open ? '' : 'OPEN', go: () => S.say(shut[nth++ % 3]) }]));
    const light = (s: Sky) => { film.sun.castShadow = s !== 'dark' && s !== 'fire' && s !== 'grey'; view.air = s === 'dark' || s === 'grey' ? 0.15 : s === 'fire' ? 0.35 : s === 'storm' ? 0.5 : s === 'dawn' || s === 'frost' ? 0.3 : 0.8; view.lit(s === 'dawn' || s === 'frost' ? [0.75, 0.6, 0.48] : null); if (M.place === 'hill') hplay.light(film, M.H.sky); if (M.place === 'ship') river.light(film, 'day'); const g = film.cine.grade; if (s === 'dark') { film.all.intensity = 0.5; g.bloom = 0.35; g.shafts = 0; } else if (s === 'fire') { film.all.intensity = 0.34; g.shafts = 0; g.bloom = 0.6; } else if (s === 'grey') { film.all.intensity = 0.95; g.shafts = 0; } else if (s === 'storm') { film.all.intensity = 0.8; g.shafts = 0; } };
    const thin = new Thin(scene, 1 / 40, 1 / 9), inside: THREE.Object3D[] = []; scene.traverse((o) => { if (/^(photo_glass|house_glass|door_glass|door_leaf|photo_front|thing_ground|yard_rooms|shop_|deep|near$)/.test(o.name) && o.visible) inside.push(o); }); const flat: THREE.Object3D[] = []; scene.traverse((o) => { if (/^shop_(front|sign)_/.test(o.name) && o.castShadow) { o.castShadow = false; flat.push(o); } }); let hid = false, thinned = false; const hide = (v: boolean) => { if (v !== hid) { hid = v; for (const o of inside) o.visible = !v; } };
    let lt: Awaited<ReturnType<typeof lite>> | null = null; const stage: Stage = { group, ground: (x, z) => (M.place === 'hill' ? hillGround(x, z) : M.place === 'ship' ? shipGround(x, z) : 0), light: () => { sky = ''; seen(hill.group); for (const o of flat) o.castShadow = false; },
      leave() { for (const o of flat) o.castShadow = true; hide(false); thin.off(); hplay.leave(); river.leave(); live.leave(); view.air = 1; view.lit(null); film.sun.castShadow = true; M.late.clear(); M.mass.clear(); M.go('town'); S.postern.want = 0; const i = view.looks.indexOf(lates as never); if (i >= 0) view.looks.splice(i, 1); world.mend(); first()?.m1.town?.mend(); },
      update(dt) { const f = first(); if (!f) return; if (!view.looks.includes(lates as never)) view.looks.push(lates as never); look(); M.H.turnTo = null; M.T.turnTo = null; const p = M.place, town = p === 'town', w = dt * S.slow, c = f.cam; world.root.visible = town; const away = M.on && town && c.position.x < -10; hide(away); for (const o of scene.children) if (TOWN.includes(o.name)) o.visible = town && !(away && o.name !== 'siege'); onHill.visible = p === 'hill'; onRiver.visible = p === 'ship'; inTown.visible = town; if (!M.on) return; if (town && M.gate && !world.gateSolid.off) { world.blow(); world.gateSolid.off = true; }
        if (M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKIES[M.sky]; film.set('S6'); setMood(film); light(M.sky); } mass.update(w, c); ram.update(); rooms.update(w, c); girl.update(w, c); live.update(); if (p === 'hill') { hill.group.visible = true; hill.update(w, M.H.works); tanks.update(w, c); hplay.update(w, c); rain.update(w, c); deck.update(); lh.update(c.position); } if (p === 'ship') { river.update(w, c); ls.update(c.position); } if (town) { thinned = true; thin.update(dt, c.position, 1); lt?.update(c.position); } else if (thinned) { thinned = false; thin.off(); } } };
    lt = await lite(world.root, { not: /crowd|hand/, seen: true, shade: true }); void HH; return stage; } };
