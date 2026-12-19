import * as THREE from 'three';
import { loadModel, getManifest, type Model } from '../assets';
import { loadSky, applySky, aimSun, Meter, type Sky } from '../look';
import { url } from '../assets';
import { makeGround } from '../ground';

// The frozen hall: one frozen pipeline model at a time, lit and framed the way qa/prop_shot.py photographs it
// (the pipeline's captured sky + sun, scanned ground, metered exposure, eye ~12-20 deg above, object ~60% of frame). This is
// the in-game half of the render-match check (tools/game/match.mjs), and the owner-facing look at the frozen set.
//   ?view=hall&id=<item>[&time=late_afternoon][&ground=forest_ground_04][&elev=12][&yaw=35][&meter=0][&shot]

export async function makeHall(renderer: THREE.WebGLRenderer) {
  const q = new URLSearchParams(location.search);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(54.4, innerWidth / innerHeight, 0.01, 500); // 35 mm on 36 mm film, as field shots (FIELD_LENS)
  const sky: Sky = await loadSky(renderer, url(''), q.get('time') ?? 'late_afternoon');
  applySky(scene, sky);
  // the pipeline's ground: a Poly Haven scan, the same one its field shots stand things on
  scene.add(await makeGround(q.get('ground') ?? 'forest_ground_04', 60));
  const meter = new Meter(); if (q.get('meter') === '0') meter.target = 0;
  const man = await getManifest();
  const ids = Object.keys(man.items).sort();
  let cur: Model | null = null; let idx = Math.max(0, ids.indexOf(q.get('id') ?? ids[0]));
  const hud = document.getElementById('hud')!;
  let yaw = THREE.MathUtils.degToRad(Number(q.get('yaw') ?? 35)); const elev = THREE.MathUtils.degToRad(Number(q.get('elev') ?? 12));
  let dist = 3, target = new THREE.Vector3();
  const mixer = { m: null as THREE.AnimationMixer | null };
  async function show(i: number) {
    idx = (i + ids.length) % ids.length; const id = ids[idx];
    if (cur) scene.remove(cur.root);
    cur = await loadModel(id); const m = cur;
    m.root.position.y -= m.box.min.y; // stand on the ground
    scene.add(m.root);
    const r = m.size.length() / 2; target.set((m.box.min.x + m.box.max.x) / 2, m.size.y / 2, (m.box.min.z + m.box.max.z) / 2);
    dist = r / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / 0.62 * 1.0;
    aimSun(sky, target, Math.max(r, 0.5));
    mixer.m = null;
    if (m.gltf.animations.length) { mixer.m = new THREE.AnimationMixer(m.root); const clip = m.gltf.animations.find((a) => /idle|graze|stand/i.test(a.name)) ?? m.gltf.animations[0]; mixer.m.clipAction(clip).play(); }
    hud.textContent = q.has('shot') ? '' : `${m.item.status.toUpperCase()} · ${id.replace(/_/g, ' ')} · ${m.size.x.toFixed(2)} × ${m.size.y.toFixed(2)} × ${m.size.z.toFixed(2)} m   (tap sides to change)`;
    (window as any).__ready = id;
  }
  await show(idx);
  addEventListener('pointerdown', (e) => { if (e.clientX < innerWidth * 0.25) show(idx - 1); else if (e.clientX > innerWidth * 0.75) show(idx + 1); });
  let drag: number | null = null;
  addEventListener('pointerdown', (e) => { drag = e.clientX; }); addEventListener('pointerup', () => { drag = null; });
  addEventListener('pointermove', (e) => { if (drag !== null) { yaw -= (e.clientX - drag) * 0.01; drag = e.clientX; } });
  let first = true;
  function update(dt: number) {
    mixer.m?.update(dt);
    camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
    camera.position.set(target.x + Math.sin(yaw) * Math.cos(elev) * dist, target.y + Math.sin(elev) * dist, target.z + Math.cos(yaw) * Math.cos(elev) * dist);
    camera.lookAt(target);
    meter.update(renderer, scene, camera, sky.ev, dt, first); first = false;
  }
  return { scene, camera, update };
}
