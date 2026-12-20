import * as THREE from 'three';
import { url } from '../assets';
import { loadSky, applySky, aimSun, Meter, Look } from '../look';
import { makeGround, groundAlbedo } from '../ground';
import { Unmaking, CHAINS, Echo, unmakeGlow } from '../opening/uninvent';

// Test stage for the Unmaking: one invention chain from frozen models on scanned ground under the pipeline sky.
//   ?view=unmake&chain=flight|phone|rail|kitchen   tap (or every ?every=3 s) cuts the thread
//   &freeze=<steps>,<t>   shots: run <steps> unmakings, then stop the next one at fraction t (0..1)
export async function makeUnmake(renderer: THREE.WebGLRenderer, look: Look) {
  const q = new URLSearchParams(location.search);
  const scene = new THREE.Scene(); const camera = new THREE.PerspectiveCamera(54.4, innerWidth / innerHeight, 0.05, 2000);
  const sky = await loadSky(renderer, url(''), q.get('time') ?? 'late_afternoon', groundAlbedo('leafy_grass')); applySky(scene, sky);
  scene.add(await makeGround('leafy_grass', 200));
  const chain = CHAINS[q.get('chain') ?? 'kitchen'] ?? CHAINS.kitchen;
  const un = await Unmaking.load(chain); scene.add(un.group);
  const meter = new Meter(); let first = true;
  let auto = Number(q.get('every') ?? 3), tAuto = 0;
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  // tap: with Echo open, touching a ghost Witnesses it; otherwise cut the thread
  addEventListener('pointerdown', (e) => {
    if (echoOn) { ndc.set(e.clientX / innerWidth * 2 - 1, -e.clientY / innerHeight * 2 + 1); ray.setFromCamera(ndc, camera); const i = echo.pick(ray); if (i >= 0) { echo.witness(i); return; } }
    un.unmake();
  });
  const fr = q.get('freeze')?.split(',').map(Number);
  if (fr) { auto = 0; for (let i = 0; i < fr[0]; i++) { un.unmake(); un.update(2.01); } if (fr[1] > 0) { un.unmake(); un.update(2 * fr[1]); } }
  // ?echo: show the invention's roots into the past (Echo power); swipe up / E toggles
  let echo = await Echo.load(un, un.step); scene.add(echo.group); let echoK = q.has('echo') ? 1 : 0, echoOn = q.has('echo'), echoStep = un.step;
  // ?witness=<i>[,t]: Witness ancestor i (shots: advanced t s)
  const wq = q.get('witness')?.split(',').map(Number); if (wq) { echo.witness(wq[0]); echo.update(wq[1] ?? 1.5); }
  const label = document.createElement('div'); label.style.cssText = 'position:fixed;left:0;right:0;bottom:12%;text-align:center;color:#ffe9c0;font:600 20px system-ui;letter-spacing:.08em;text-shadow:0 0 12px #c80;pointer-events:none;opacity:0;transition:opacity .4s';
  document.body.appendChild(label);
  addEventListener('keydown', (e) => { if (e.code === 'KeyE') echoOn = !echoOn; });
  let sy = 0; addEventListener('pointerdown', (e) => { sy = e.clientY; }); addEventListener('pointerup', (e) => { if (sy - e.clientY > 60) echoOn = !echoOn; });
  echo.strength = echoK;
  (window as any).__viewReady = 'unmake';
  function update(dt: number) {
    const sz = un.models.reduce((m, x) => Math.max(m, x.size.length()), 0.3);
    camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
    const d = sz / 2 / Math.tan(THREE.MathUtils.degToRad(27.2)) / 0.62 * (1 + echoK * 1.2), h = sz * 0.35;
    camera.position.set(Math.sin(0.6) * d, h + d * 0.2, Math.cos(0.6) * d); camera.lookAt(0, h * 0.8, 0);
    aimSun(sky, new THREE.Vector3(0, h, 0), sz); look.aoRadius = sz * 0.15;
    if (!fr) { un.update(dt); if (auto > 0 && (tAuto += dt) > auto) { tAuto = 0; if (!un.unmake() && un.done) { /* end of chain */ } } }
    if (un.step !== echoStep && !wq) { echoStep = un.step; scene.remove(echo.group); Echo.load(un, un.step).then((e) => { echo = e; scene.add(e.group); e.strength = echoK; }); }
    echoK += ((echoOn ? 1 : 0) - echoK) * Math.min(1, dt * 4); echo.strength = echoK; if (!wq) echo.update(dt);
    const w = echo.witnessing; label.textContent = w.replace(/^era\d_/, '').replace(/_/g, ' ').toUpperCase(); label.style.opacity = w ? '1' : '0';
    meter.update(renderer, look, scene, camera, sky.ev, dt, first); first = false; unmakeGlow.value = Math.pow(2, -look.exposureEv);
  }
  return { scene, camera, update };
}
