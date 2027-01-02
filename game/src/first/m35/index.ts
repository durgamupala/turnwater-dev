import { orders } from '../orders';
import { worn } from '../cloth';
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OUTDOORS } from '../../inch/places/light';
import { H } from '../../next/size';
import { fewAll, ready, seen } from '../cull';
import { lighten, shade } from '../light_shape';
import { GOLD } from '../m11/look_town';
import { DAY } from '../m18/look_village';
import { DAWN, EVENING, NIGHT, RiverLook } from '../m22/look_river';
import type { Market } from '../m22/state';
import { GuestLook } from '../m32/look_guests';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { ease } from '../speed';
import { BridgeLook } from './look_bridge';
import { WaterLook } from './look_water';
import { X } from './plan';
import { rules } from './rules';
/* Mission 35, "Two Mills bridge": a thousand people, two towns, and one table. plan.ts is the place as numbers, throng.ts the two crowds (the guests of mission 32), state.ts what all parts share, one file for each group of parts, look_*.ts the picture; the river is mission 22's. */
const SKY = { morning: DAY, noon: GOLD, dusk: EVENING, night: NIGHT, dawn: DAWN };
/** yours in earth and ochre, Dala's in blue and grey: one sees from afar which half one is in */ const OURS = [0x8a6a44, 0xa37a45, 0x7c6a4c, 0x93502f, 0x6b6a3c, 0xb59a68, 0x6a4a34], THEIRS = [0x4d6076, 0x5c7188, 0x3d4b5e, 0x6f7d86, 0x4a5a60, 0x7d8fa0, 0x353f4c], LOW = [0x5b4a36, 0x3f3a34, 0x4c463c, 0x2f333c];
export const mission: Mission = { n: 35, name: 'Two Mills bridge', first: 'p_35_table', sky: DAY,
  async make(k: Kit): Promise<Stage> { orders(k.S, 35); const { S, view, world, film, scene } = k, loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), R = rules(S, k), { M } = R, group = new THREE.Group(), guests = new GuestLook(), bridge = new BridgeLook(M, world.stuff), water = new WaterLook(M, world.stuff, view); const fake = { S, way: 0, side: 0, fog: 0, get sky() { return M.sky === 'night' ? 'night' : M.sky === 'dusk' ? 'evening' : 'dawn'; } }, river = new RiverLook(fake as never as Market, { gates: [], s: 0, u: 0 }, world.stuff);
    await ready(); await Promise.all([guests.load(view, true), bridge.load(loader, world.houses), river.load()]); water.make(); guests.who = (i) => { const r = (n: number) => { const s = Math.sin((i * 7 + n) * 12.9898 + 4.1) * 43758.5453; return s - Math.floor(s); }, c = M.g.sd[i] ? THEIRS : OURS; return { kin: r(1) < 0.27 ? 0 : r(1) < 0.51 ? 1 : r(1) < 0.78 ? 2 : r(1) < 0.9 ? 3 : 4, coat: worn(c[Math.floor(r(2) * c.length)], r(5), r(6)), gear: worn(LOW[Math.floor(r(3) * LOW.length)], r(6), r(5)), scale: 0.93 + 0.11 * r(4) }; };
    { /* no farms, trees or reeds where the squares and the bridge are */ const q = new THREE.Matrix4(); river.group.traverse((o) => { if (o.name === 'farms' || (o as THREE.Points).isPoints) o.visible = false; if (o.name === 'bank') { /* the land lies under the paving, not over it */ const a = ((o as THREE.Mesh).geometry as THREE.BufferGeometry).getAttribute('position'); for (let i = 0; i < a.count; i++) if (Math.abs(a.getX(i)) < 48 && Math.abs(a.getZ(i)) < 136) a.setY(i, Math.min(a.getY(i), 2.45)); a.needsUpdate = true; return; } const m = o as THREE.InstancedMesh; if (!m.isInstancedMesh || !/^(reeds|trunks|crowns)$/.test(m.name)) return; let n = 0; for (let i = 0; i < m.count; i++) { m.getMatrixAt(i, q); const x = Math.abs(q.elements[12] - X), z = Math.abs(q.elements[14]); if (m.name === 'reeds' ? x < 27.5 : x < 47 && z < 136 || x < 140 && z > 86) continue; m.setMatrixAt(n++, q); } m.count = n; m.instanceMatrix.needsUpdate = true; }); }
    bridge.trees(river.group); group.add(river.group, guests.group, bridge.group, water.group); world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(X, -14, 300), s: 0.2 });
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; hud?: { setFar(v: boolean): void }; set(y: number, p: number): void } }).first; Object.assign(window, { m35: { ...R, guests, bridge, water, river, k } });
    const start = S.start.bind(S); S.start = (p) => { const on = String(p).startsWith('p_35_'); if (on) first()?.hud?.setFar(false); start(p); if (on) { guests.clear(); first()?.set(S.you.yaw, S.you.pitch); M.turnTo = null; } };
    let sky = ''; fewAll(river.group, { not: /reeds/ }); const stage: Stage = { group, ground: R.ground, light: () => { sky = ''; }, leave() { M.down(false); guests.clear(); view.air = 1; view.lit(null); },
      update(dt) { const f = first(); if (!f) return; seen(bridge.group); seen(river.group); const w = dt * S.slow; if (M.turnTo !== null) { f.set(M.turnTo, S.you.pitch); M.turnTo = null; } if (M.on && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); river.fresh(); film.sun.castShadow = true; view.air = M.sky === 'night' ? 0.25 : M.sky === 'dusk' ? 0.6 : 0.9; }
        const under = M.below; river.group.visible = !under; bridge.update(w, f.cam, view); water.update(w); if (!under) river.update(w, f.cam, [...water.lights, ...bridge.lights.filter((l) => l.k > 0.3)]); guests.update(w, M.on && !under ? M.g : null, f.cam, H(), ease.grass); film.sun.visible = !under; } }; shade(group, scene, film.sun); await lighten(bridge.above); return stage; } };
