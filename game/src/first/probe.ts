import * as THREE from 'three';
import { lying } from '../foot/late';
import { Film } from '../inch/film';
import { Crowd, MEN_FILM, NEIGHBOURS } from '../next/crowd';
import { World, land } from './world';
const q = new URLSearchParams(location.search), scene = new THREE.Scene(), film = new Film(scene, Number(q.get('dpr') ?? 1)), cam = new THREE.PerspectiveCamera(66, innerWidth / innerHeight, 0.05, 1500); scene.add(cam); film.set('S2'); film.all.intensity = 0.7;
(async () => { const t0 = performance.now(), world = new World(); await world.load(film.gl, () => {}); scene.add(world.root); if (q.has('yard')) for (const k of ['inch_yard', 'inch_workshop']) { const m = await world.walls.piece(k); if (k === 'inch_workshop') ((m.material as THREE.Material).userData.u as Record<string, THREE.IUniform>).uScale.value *= 2; scene.add(m); }
  const crowd = await Crowd.load('next/army.bin', { max: 700, near: MEN_FILM, suit: true, shadowFar: 40, folk: NEIGHBOURS, more: ['next/late_moves.bin'] }); scene.add(crowd.group);
  Object.assign(window, { world, land, crowd, scene, cam, film, THREE, lying, ms: performance.now() - t0, shot: (c: number[]) => { cam.fov = c[6] ?? 66; cam.updateProjectionMatrix(); cam.position.set(c[0], c[1], c[2]); cam.lookAt(c[3], c[4], c[5]); cam.updateMatrixWorld(); film.gl.shadowMap.needsUpdate = true; crowd.update(cam, 0.03, innerHeight); film.draw(cam, new THREE.Vector3(c[0], 0, c[2])); const i = film.gl.info; return [i.render.triangles, i.render.calls, i.memory.textures]; }, ready: true });
})().catch((e) => Object.assign(window, { failed: String(e?.stack ?? e) }));
