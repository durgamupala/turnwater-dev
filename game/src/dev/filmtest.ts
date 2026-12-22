// Fast test stand for film impostors: same renderer, sky, sun, view transform and camera post as the game, flat ground.
import * as THREE from 'three';
import { loadLut, loadSky, applySky, aimSun, Look, makeRenderer } from '../look';
import { url, loadModel } from '../assets';
import { FilmImpostor } from '../world/litimpostor';
const q = new URLSearchParams(location.search);
(async () => {
  const r = makeRenderer(); document.body.append(r.domElement); r.setSize(innerWidth, innerHeight);
  const look = new Look(r, await loadLut(url(''))); const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(54.4, innerWidth / innerHeight, 0.1, 3000);
  const sky = await loadSky(r, url(''), q.get('time') ?? 'late_afternoon', new THREE.Color(0.11, 0.108, 0.057)); applySky(scene, sky);
  const gt = await new THREE.TextureLoader().loadAsync(url('tex/ground.jpg')).catch(() => null); void gt;
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ color: new THREE.Color(0.09, 0.105, 0.045), roughness: 1 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
  FilmImpostor.useKtx(r); const ext = q.get('ext') ?? undefined;
  const films: Record<string, FilmImpostor> = {}; for (const n of (q.get('films') ?? 'goat_walk').split(',')) { films[n] = await FilmImpostor.load(n, 512, { ext, blend: q.get('fblend') === '1', steps: /_v\d$/.test(n) ? 0 : undefined }); films[n].light(sky); scene.add(films[n].mesh); }
  const g = q.has('mesh') ? await loadModel('wild_goat') : null; let mx: THREE.AnimationMixer | null = null;
  if (g) { scene.add(g.root); mx = new THREE.AnimationMixer(g.root); mx.clipAction(g.gltf.animations.find((a) => a.name === 'walk')!).play(); }
  sky.sun.shadow.mapSize.set(2048, 2048); look.exposureEv = sky.ev + Number(q.get('ev') ?? 0);
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), U = new THREE.Vector3(0, 1, 0);
  Object.assign(window as any, { THREE, films, sky, look, cam, scene, r,
    // put(list of [film, x, z, yaw, scale, frame])
    put(L: [string, number, number, number, number, number][]) { const n: Record<string, number> = {}; for (const [f, x, z, y, s, fr] of L) { const i = n[f] ?? 0; n[f] = i + 1; films[f].mesh.setMatrixAt(i, M.compose(new THREE.Vector3(x, 0, z), Q.setFromAxisAngle(U, y), new THREE.Vector3(s, s, s))); films[f].frame.setX(i, fr); }
      for (const f in films) { films[f].mesh.count = n[f] ?? 0; films[f].mesh.instanceMatrix.needsUpdate = true; films[f].frame.needsUpdate = true; } },
    goat(x: number, z: number, y: number, ph: number) { g!.root.position.set(x, 0, z); g!.root.rotation.y = y; mx!.setTime(ph * 0.95); },
    // view from azimuth a (rad), distance d, eye height h, looking at (0, ty, 0)
    shot(a: number, d: number, h = 1.65, ty = 0.8, fov = 54.4) { cam.fov = fov; cam.updateProjectionMatrix(); cam.position.set(Math.sin(a) * d, h, Math.cos(a) * d); cam.lookAt(0, ty, 0); aimSun(sky, new THREE.Vector3(), Math.max(6, d * 0.5)); scene.updateMatrixWorld(true); look.render(scene, cam); return [r.info.render.calls, r.info.render.triangles]; } });
  (window as any).__ready = 1; console.log('LAB sun', JSON.stringify(sky.sunDir));
})();
