/* One place by itself, for whoever builds or checks it: inch_place.html?scene=S2&p=street&cam=x,y,z,toX,toY,toZ&fov=60 (&boxes shows the hard edges). Not part of the game.
   Drives the same light and the same film grade as the page is meant to use (light.ts). window.__at([...cam]) moves and draws, __place is the place. */
import * as THREE from 'three';
import { Cine } from '../../next/cine';
import type { MakePlace, Place } from '../contract';
import { SCENES, type SceneId } from '../scenes';
import { thingsIn } from '../things';
import { outside, ready } from './outside';
import { probe } from './probe';
import { ground } from '../edges';
const q = new URLSearchParams(location.search), sc = (q.get('scene') ?? 'S2') as SceneId, cine = new Cine(Number(q.get('dpr') ?? 1)), gl = cine.renderer, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(Number(q.get('fov') ?? 60), innerWidth / innerHeight, 0.05, 1200);
ready(cine); scene.add(cam); let now = 0; const out = outside(cine, scene, sc);
const at = (c: number[]) => { cam.position.set(c[0], c[1], c[2]); cam.lookAt(c[3], c[4], c[5]); cam.updateMatrixWorld(); out.follow(cam); gl.shadowMap.needsUpdate = true; cine.render(scene, cam); return { tris: gl.info.render.triangles, calls: gl.info.render.calls, pictures: gl.info.memory.textures, shapes: gl.info.memory.geometries }; };
const all = import.meta.glob<{ make: MakePlace }>('./{street,yard,lane,bridge}.ts'), names = (q.get('p') ?? SCENES[sc].load.join(',')).split(',') as (typeof SCENES)[SceneId]['load'], places: Record<string, Place> = {};
void Promise.all(names.map(async (n) => { const p = await (await all[`./${n}.ts`]()).make({ THREE, renderer: gl, scene: sc, now: () => now }); places[n] = p; scene.add(p.root);
  if (q.has('boxes')) for (const t of thingsIn(n, sc)) { const g = new THREE.BoxGeometry(...t.size), o = new THREE.LineSegments(new THREE.EdgesGeometry(g), new THREE.LineBasicMaterial({ color: t.soft ? 0x3080ff : 0xff40ff, fog: false })); o.position.set(t.x, (t.y ?? 0) + t.size[1] / 2, t.z); o.rotation.y = t.turn ?? 0; scene.add(o); } })).then(() => { const c = (q.get('cam') ?? '14,1.6,2,60,2,0').split(',').map(Number); at(c); at(c); Object.assign(window, { __at: at, __place: places, __ready: true, __step: (dt: number) => { now += dt; for (const p of Object.values(places)) p.step?.(dt); }, THREE, __scene: scene, __cam: cam, __gl: gl }); }).catch((e) => { console.error(e); Object.assign(window, { __failed: String(e?.stack ?? e) }); });
Object.assign(window, { __probe: (p: keyof typeof places & ('street' | 'yard' | 'lane' | 'bridge'), scene: SceneId, from: [number, number][], box: [number, number, number, number]) => probe([places[p].root], thingsIn(p, scene), from, box, p === 'street' ? ground : () => 0) });
