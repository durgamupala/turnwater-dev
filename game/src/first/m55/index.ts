import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { LateLook } from '../late/look_late';
import { SKY } from '../m51/look_out';
import { plain } from '../plain';
import { voices } from '../voices';
import { rules, under } from './rules';
const TOWN = ['siege', 'town_life', 'shops'];
export const mission: Mission = { n: 55, name: 'The city that can’t sleep', first: 'p_55_door', sky: SKY.night,
  async make(k: Kit) { const { S, view, world, film, scene } = k; voices(view.snd); const { M } = rules(S, k), group = new THREE.Group(); const late = new LateLook(view, M.late); void late;
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first; Object.assign(window, { m55: { M, k } });
    /* plain shapes, until the pictures are there */ const box = new THREE.BoxGeometry(1, 1, 1), mats = new Map<string, THREE.Material>(), all = S.solids.list.filter((s) => /55$|^(apoth|gramo|counter|hydrant|dummy)/.test(s.id ?? '')).map((s) => { const c = (s.id ?? '').replace(/_.*/, ''); let m = mats.get(c); if (!m) mats.set(c, (m = new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL((mats.size * 0.37) % 1, 0.14, 0.42), roughness: 0.9 }))); const q = new THREE.Mesh(box, m); q.name = s.id ?? ''; group.add(q); return { s, q }; });
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_55_')) { if (M.turnTo) { first()?.set(...M.turnTo); M.turnTo = null; } else first()?.set(S.you.yaw, S.you.pitch); } }; let sky = '';
    const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; view.air = 0.3; }, update(dt) { void dt; const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } world.root.visible = false; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = false; if (sky !== 'x') { sky = 'x'; OUTDOORS.S6 = SKY.grey; film.set('S6'); setMood(film); } for (const { s, q } of all) { q.visible = !s.off; q.position.set(s.x, (s.y0 + s.y1) / 2, s.z); q.scale.set(s.hx * 2, s.y1 - s.y0, s.hz * 2); q.rotation.y = s.turn ?? 0; } late.update(dt); }, leave() { view.air = 1; } };
    plain(S, 55); return stage; } };
