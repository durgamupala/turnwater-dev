import * as THREE from 'three';
import { loadModel, getManifest, type Model } from '../assets';
import { loadSky, applySky, aimSun, Meter, Look, type Sky } from '../look';
import { url } from '../assets';
import { makeGround, groundAlbedo } from '../ground';

// The frozen hall: one frozen pipeline model at a time, lit and framed the way qa/prop_shot.py photographs it
// (the pipeline's captured sky + sun, scanned ground, metered exposure, eye ~12-20 deg above, object ~60% of frame). This is
// the in-game half of the render-match check (tools/game/match.mjs), and the owner-facing look at the frozen set.
//   ?view=hall&id=<item>[&time=late_afternoon][&ground=forest_ground_04][&elev=12][&yaw=35][&meter=0][&shot]

export async function makeHall(renderer: THREE.WebGLRenderer, look: Look) {
  const q = new URLSearchParams(location.search);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(54.4, innerWidth / innerHeight, 0.01, 500); // 35 mm on 36 mm film, as field shots (FIELD_LENS)
  const M0 = q.get('match'); const gname = q.get('ground') ?? (M0 ? 'leafy_grass' : 'forest_ground_04');
  const sky: Sky = await loadSky(renderer, url(''), q.get('time') ?? 'late_afternoon', q.has('nobounce') ? undefined : groundAlbedo(gname));
  applySky(scene, sky);
  // render-match (?match=<name>): the exact frame qa/prop_shot.py rendered (tools/game/match_cycles.py wrote its camera,
  // exposure and subject box): same camera, same fixed exposure, leafy_grass plane 2 mm under the subject, no metering
  const M = q.get('match') ? await (await fetch(url(`match/${q.get('match')}_cycles.json`))).json() : null;
  const maskOnly = q.has('mask');
  const ground = await makeGround(gname, M ? Math.max(...[0, 1, 2].map((i) => M.subject_hi_three[i] - M.subject_lo_three[i])) * 40 : 60)  // match: prop_shot's plane is 40x the subject;
  if (!maskOnly) scene.add(ground);
  const meter = new Meter(); if (q.get('meter') === '0' || M) meter.target = 0;
  if (M) {
    // the pipeline turns its sky and sun together by sky.json yaw_deg (camera framing); copy its sun, and turn the sky
    // so its circumsolar glow sits on that sun
    const d = new THREE.Vector3().fromArray(M.sun_dir_three).normalize(); sky.sunDir.copy(d);
    const lam = Math.atan2(d.z, d.x); const az = THREE.MathUtils.degToRad(sky.data.sun_azimuth_deg); const r = Math.atan2(-Math.sin(az), -Math.cos(az)) - lam; // glow sits where loadSky's sun points
    scene.environmentRotation.y = scene.backgroundRotation.y = r;
  }
  if (maskOnly) { scene.background = new THREE.Color(0); scene.environment = null; sky.sun.visible = false; }
  const man = await getManifest();
  const ids = Object.keys(man.items).sort();
  let cur: Model | null = null; let idx = Math.max(0, ids.indexOf(q.get('id') ?? ids[0]));
  const hud = document.getElementById('hud')!;
  let yaw = THREE.MathUtils.degToRad(Number(q.get('yaw') ?? 35)); const elev = THREE.MathUtils.degToRad(Number(q.get('elev') ?? 12));
  let dist = 3, target = new THREE.Vector3(); let elevV = elev, zoom = 1; const aim = new THREE.Vector3();
  // factory audit hook: __factoryView(yawDeg, elevDeg, zoom, [dx,dy,dz] offset from the model centre in m)
  (window as any).__factoryView = (y: number, e: number, z = 1, o: number[] = [0, 0, 0]) => { yaw = THREE.MathUtils.degToRad(y); elevV = THREE.MathUtils.degToRad(e); zoom = z; aim.fromArray(o); };
  const mixer = { m: null as THREE.AnimationMixer | null };
  async function show(i: number) {
    idx = (i + ids.length) % ids.length; const id = ids[idx];
    if (cur) scene.remove(cur.root);
    cur = await loadModel(id); const m = cur;
    m.root.position.y -= m.box.min.y; // stand on the ground
    // match: prop_shot never moves the subject (glTF root at the origin, as Blender imports it); its plane sits 2 mm
    // under the subject (match dumps from now on carry the plane's own height: SINK lifts it for backplate shots)
    if (M) { m.root.position.set(0, 0, 0); ground.position.y = M.ground_y_three ?? M.subject_lo_three[1] - 0.002; }
    if (q.has('grey')) { const gm = new THREE.MeshStandardMaterial({ color: new THREE.Color(...((q.get('grey') || '0.18,0.18,0.18').split(',').map(Number) as [number, number, number])), roughness: 0.8, metalness: 0 }); m.root.traverse((o) => { const me = o as THREE.Mesh; if (me.isMesh) me.material = gm; }); (ground as THREE.Mesh).material = gm; }
    const dbg = (q.get('mat') ?? '').split(','); if (dbg[0]) m.root.traverse((o) => { const mt = (o as THREE.Mesh).material as THREE.MeshPhysicalMaterial; if (!(o as THREE.Mesh).isMesh || !mt) return;
      if (dbg.includes('noao')) mt.aoMap = null; if (dbg.includes('nonrm')) mt.normalMap = null; if (dbg.includes('norough')) { mt.roughnessMap = null; mt.roughness = 0.8; }
      if (dbg.includes('nomap')) mt.map = null; mt.needsUpdate = true; console.log('MAT', mt.type, mt.roughness, mt.specularIntensity, mt.aoMapIntensity); });
    const ks = Number(q.get('kspec') ?? 1); if (ks !== 1) m.root.traverse((o) => { const me = o as THREE.Mesh; const mt = me.material as THREE.MeshPhysicalMaterial; if (me.isMesh && mt && 'specularIntensity' in mt) { mt.specularIntensity *= ks; mt.needsUpdate = true; } });
    if (maskOnly) m.root.traverse((o) => { const me = o as THREE.Mesh; if (me.isMesh) me.material = new THREE.MeshBasicMaterial({ color: 0xffffff }); });
    scene.add(m.root);
    const r = m.size.length() / 2; target.set((m.box.min.x + m.box.max.x) / 2, m.size.y / 2, (m.box.min.z + m.box.max.z) / 2);
    dist = r / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / 0.62 * 1.0;
    aimSun(sky, target, Math.max(r, 0.5)); look.aoRadius = Math.max(0.01, r * 0.35);
    mixer.m = null;
    if (m.gltf.animations.length) { mixer.m = new THREE.AnimationMixer(m.root); const clip = m.gltf.animations.find((a) => /idle|graze|stand/i.test(a.name)) ?? m.gltf.animations[0]; mixer.m.clipAction(clip).play(); }
    hud.textContent = q.has('shot') ? '' : `${m.item.status.toUpperCase()} · ${id.replace(/_/g, ' ')} · ${m.size.x.toFixed(2)} × ${m.size.y.toFixed(2)} × ${m.size.z.toFixed(2)} m   (tap sides to change)`;
    (window as any).__model = m; (window as any).__ready = id;
  }
  await show(idx);
  (window as any).__factoryShow = async (id: string) => { (window as any).__ready = null; await show(ids.indexOf(id)); first = true; return { size: m3(cur!.size), status: cur!.item.status }; };
  const m3 = (v: THREE.Vector3) => [v.x, v.y, v.z];
  addEventListener('pointerdown', (e) => { if (e.clientX < innerWidth * 0.25) show(idx - 1); else if (e.clientX > innerWidth * 0.75) show(idx + 1); });
  let drag: number | null = null;
  addEventListener('pointerdown', (e) => { drag = e.clientX; }); addEventListener('pointerup', () => { drag = null; });
  addEventListener('pointermove', (e) => { if (drag !== null) { yaw -= (e.clientX - drag) * 0.01; drag = e.clientX; } });
  (window as any).__cam = camera;
  let first = true;
  function update(dt: number) {
    mixer.m?.update(dt);
    if (M) {
      // Blender sensor fit AUTO: the 36 mm sensor (and the lens shift unit) spans the LARGER image side
      const S = Math.max(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight;
      camera.fov = 2 * THREE.MathUtils.radToDeg(Math.atan(Math.tan(THREE.MathUtils.degToRad(M.fov_deg_h) / 2) * innerHeight / S));
      camera.position.fromArray(M.cam_pos); camera.quaternion.fromArray(M.cam_quat_three);
      camera.setViewOffset(innerWidth, innerHeight, M.shift[0] * S, -M.shift[1] * S, innerWidth, innerHeight);
      camera.updateProjectionMatrix(); look.exposureEv = M.exposure; return;
    }
    camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
    const T = target.clone().add(aim), D = dist / zoom;
    if (camera.far < D * 3) { camera.far = D * 3; camera.updateProjectionMatrix(); } // big items (Highward island 375 m) fell past the far plane
    camera.position.set(T.x + Math.sin(yaw) * Math.cos(elevV) * D, T.y + Math.sin(elevV) * D, T.z + Math.cos(yaw) * Math.cos(elevV) * D);
    camera.lookAt(T);
    meter.update(renderer, look, scene, camera, sky.ev, dt, first); first = false;
  }
  return { scene, camera, update };
}
