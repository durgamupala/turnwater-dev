import * as THREE from 'three';
import { Sea, N, SIZE } from './sim';
import { waterVert, waterFrag, skyVert, skyFrag, rainVert, rainFrag } from './shaders';
import { Audio } from './audio';
import { makeDiver, poseDiver, makeBoat } from './props';
import { makeRiverMouth } from './rivermouth';
import { makeFlood } from './flood';
import { asset } from './loader';
import { CAMP } from './terrain';

// ---------- Renderer, scene, camera ----------
const canvas = document.getElementById('game') as HTMLCanvasElement;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
const scene = new THREE.Scene();
const FOG = new THREE.Color(0.17, 0.18, 0.2);
scene.fog = new THREE.Fog(FOG, 70, 230);
const camera = new THREE.PerspectiveCamera(50, 1, 0.5, 2000);
function resize() {
  const w = window.innerWidth, h = window.innerHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h;
  camera.fov = w < h ? 62 : 48; camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

const SUN = new THREE.Vector3(-0.6, 0.12, -1).normalize();
const STORM = 1.0;
scene.add(new THREE.HemisphereLight(0x8fa6b8, 0x0b2a3c, 1.1));
const sunLight = new THREE.DirectionalLight(0xffc98a, 1.6); sunLight.position.copy(SUN).multiplyScalar(100); scene.add(sunLight);

// ---------- Sea ----------
const sea = new Sea();
const simData = new Uint16Array(N * N * 4);
const simTex = new THREE.DataTexture(simData, N, N, THREE.RGBAFormat, THREE.HalfFloatType);
simTex.magFilter = simTex.minFilter = THREE.LinearFilter; simTex.needsUpdate = true;
const shared = { uTime: { value: 0 }, uFlash: { value: 0 }, uRewind: { value: 0 } };
const waterMat = new THREE.ShaderMaterial({
  vertexShader: waterVert, fragmentShader: waterFrag,
  uniforms: {
    ...shared, uSim: { value: simTex }, uSize: { value: SIZE }, uStorm: { value: STORM },
    uSun: { value: SUN }, uCam: { value: camera.position }, uFogColor: { value: FOG }, uFogNear: { value: 60 }, uFogFar: { value: 420 },
  },
});
const near = new THREE.Mesh(new THREE.PlaneGeometry(SIZE, SIZE, 220, 220).rotateX(-Math.PI / 2), waterMat);
scene.add(near);
// Far sea: the same shader on a coarse ring so the horizon is water all round.
const farGeo = new THREE.RingGeometry(SIZE * 0.5 - 2, 1400, 96, 24).rotateX(-Math.PI / 2);
const far = new THREE.Mesh(farGeo, waterMat); scene.add(far);

const sky = new THREE.Mesh(new THREE.SphereGeometry(1500, 32, 16), new THREE.ShaderMaterial({
  vertexShader: skyVert, fragmentShader: skyFrag, side: THREE.BackSide, depthWrite: false,
  uniforms: { ...shared, uSun: { value: SUN } },
}));
scene.add(sky);

// Rain
const RAIN = 900;
const rp = new Float32Array(RAIN * 6), rs = new Float32Array(RAIN * 2), rt = new Float32Array(RAIN * 2);
for (let i = 0; i < RAIN; i++) {
  const x = (Math.random() - 0.5) * 140, y = Math.random() * 60, z = (Math.random() - 0.5) * 140, s = Math.random();
  rp.set([x, y, z, x, y, z], i * 6); rs.set([s, s], i * 2); rt.set([0, 1], i * 2);
}
const rainGeo = new THREE.BufferGeometry();
rainGeo.setAttribute('position', new THREE.BufferAttribute(rp, 3));
rainGeo.setAttribute('aSeed', new THREE.BufferAttribute(rs, 1));
rainGeo.setAttribute('aTop', new THREE.BufferAttribute(rt, 1));
const rainMat = new THREE.ShaderMaterial({ vertexShader: rainVert, fragmentShader: rainFrag, transparent: true, depthWrite: false, uniforms: { ...shared, uCenter: { value: new THREE.Vector3() } } });
const rain = new THREE.LineSegments(rainGeo, rainMat); rain.frustumCulled = false; scene.add(rain);

// ---------- Props ----------
const diver = makeDiver(); scene.add(diver.root);
const boat = makeBoat(); scene.add(boat.root);
const BOAT = new THREE.Vector3(-34, 0, -30);

const ring = new THREE.Mesh(new THREE.RingGeometry(3.2, 3.9, 64).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xe8a33d, transparent: true, opacity: 0.8, depthWrite: false }));
scene.add(ring);
const goalRing = new THREE.Mesh(new THREE.RingGeometry(5.2, 5.8, 64).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x3fb8af, transparent: true, opacity: 0, depthWrite: false }));
scene.add(goalRing);

// The tally stone: river rock with cut marks, glowing from inside the cuts.
const stone = new THREE.Mesh(new THREE.DodecahedronGeometry(0.32, 1), new THREE.MeshStandardMaterial({ color: 0x8a8378, roughness: 0.85, emissive: 0xe8a33d, emissiveIntensity: 0.35 }));
stone.scale.set(1.25, 0.8, 1); stone.visible = false; scene.add(stone);
const stoneLight = new THREE.PointLight(0xffb45a, 0, 26, 1.5); stone.add(stoneLight);

// The glowing trail that follows the player's finger on the water.
const TRAIL = 40;
const trailPts: THREE.Vector3[] = [];
const trailGeo = new THREE.BufferGeometry(); trailGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(TRAIL * 3), 3));
const trail = new THREE.Line(trailGeo, new THREE.LineBasicMaterial({ color: 0xffc46b, transparent: true, opacity: 0.95 }));
trail.frustumCulled = false; scene.add(trail);

// Embers trailing the falling diver so she reads against the storm at any distance.
const EMB = 60, embPos = new Float32Array(EMB * 3);
const embGeo = new THREE.BufferGeometry(); embGeo.setAttribute('position', new THREE.BufferAttribute(embPos, 3));
const embers = new THREE.Points(embGeo, new THREE.PointsMaterial({ map: dotTex(), color: 0x7fe3da, size: 0.22, transparent: true, opacity: 0.85, depthWrite: false, blending: THREE.AdditiveBlending }));
embers.frustumCulled = false; scene.add(embers);
let embI = 0;

// ---------- UI ----------
const ui = {
  line: document.getElementById('line')!, sub: document.getElementById('sub')!, card: document.getElementById('card')!,
  tap: document.getElementById('tap')!, white: document.getElementById('white')!,
};
let lineTimer = 0;
function say(text: string, sub = '', hold = 3.2) { ui.line.textContent = text; ui.sub.textContent = sub; ui.line.classList.add('on'); ui.sub.classList.toggle('on', !!sub); lineTimer = hold; }

// ---------- Game state ----------
type Phase = 'title' | 'fall' | 'ride' | 'rescued' | 'rewind';
let phase: Phase = 'title';
const START = new THREE.Vector3(20, 70, 24);
const LAND = new THREE.Vector3(14, 0, 14);
const FALL_TIME = 7.0;
let fallT = 0, rideV = new THREE.Vector2(), misses = 0, rescuedT = 0;
const tape: { t: number; sea: Float32Array[] }[] = [];
let rewindFrom = 0, rewindTo = 0, rewindClock = 0;
let flash = 0, nextFlash = 3, beat = 0, flashWhite = 0;
const audio = new Audio();

function diverFallPos(t: number, out: THREE.Vector3) {
  const k = Math.min(1, t / FALL_TIME);
  out.lerpVectors(START, LAND, k);
  out.y = START.y * (1 - k * k);
  return out;
}

let preloaded = false;
function begin() {
  // warm the cache with Year 0 while the player is busy at sea, so the time break lands with no wait
  if (!preloaded) { preloaded = true; for (const f of ['people_man', 'people_woman', 'people_elder', 'camp', 'trees']) fetch(asset(`models/${f}.glb`)).catch(() => {}); fetch(asset('world/world.json')).catch(() => {}); }
  phase = 'fall'; fallT = 0; tape.length = 0;
  ui.tap.classList.remove('on'); ui.card.classList.remove('on');
  audio.start();
  say('She jumped into the storm.', 'Raise the water under the ring to catch her.', 4.5);
}

// ---------- Input: bending water ----------
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
let last: THREE.Vector3 | null = null, lastMs = 0, dragging = false;
function seaPoint(e: PointerEvent) {
  ndc.set((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const p = new THREE.Vector3();
  return ray.ray.intersectPlane(plane, p) ? p : null;
}
canvas.addEventListener('pointerdown', (e) => {
  audio.resume();
  if (flood) {
    if (flood.phase === 'done' && ui.card.classList.contains('on')) { location.href = location.pathname; return; }
    flood.down(seaPoint(e)); dragging = true; canvas.setPointerCapture(e.pointerId); return;
  }
  if (phase === 'title') { begin(); return; }
  if (phase === 'rescued' && beat >= 5 && rescuedT > 12) { startEra1(); return; }
  dragging = true; last = seaPoint(e); lastMs = performance.now(); trailPts.length = 0;
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointermove', (e) => {
  if (flood) { if (dragging) { const p = seaPoint(e); flood.move(p); if (p) { trailPts.push(p.clone()); if (trailPts.length > TRAIL) trailPts.shift(); } } return; }
  if (!dragging || phase === 'rewind') return;
  const p = seaPoint(e); if (!p || !last) { last = p; return; }
  const now = performance.now(), dt = Math.max(8, now - lastMs) / 1000;
  const d = p.distanceTo(last);
  if (d < 0.6) return;
  const power = Math.min(1, (d / dt) / 60) * 0.85 + 0.15;
  sea.bend(last.x, last.z, p.x, p.z, power);
  audio.swish(power);
  trailPts.push(p.clone()); if (trailPts.length > TRAIL) trailPts.shift();
  last = p; lastMs = now;
});
const up = () => { dragging = false; last = null; flood?.up(); };
canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);

function restart() {
  timeScale = 1; shared.uRewind.value = 0; stone.visible = false; ui.card.classList.remove('on');
  sea.h.fill(0); sea.hp.fill(0); sea.u.fill(0); sea.v.fill(0);
  misses = 0; begin();
}

// ---------- Main loop ----------
const camPos = new THREE.Vector3(30, 70, 80), camLook = new THREE.Vector3(10, 30, 10);
const tmp = new THREE.Vector3();
let acc = 0, prev = performance.now(), time = 0, wt = 0, timeScale = 1;   // wt: the world's own clock, which the stone can stop and turn back
const SIM_DT = 1 / 30;

function uploadSim() {
  const h = sea.h, u = sea.u, v = sea.v, toH = THREE.DataUtils.toHalfFloat;
  for (let k = 0; k < N * N; k++) { simData[k * 4] = toH(h[k]); simData[k * 4 + 1] = toH(u[k]); simData[k * 4 + 2] = toH(v[k]); }
  simTex.needsUpdate = true;
}

let era1: ReturnType<typeof makeRiverMouth> | null = null;
let flood: ReturnType<typeof makeFlood> | null = null;
const q = new URLSearchParams(location.search);
const orbit = q.get('orbit') === '1';
function startEra1() {
  era1 = makeRiverMouth(camera); ui.tap.classList.remove('on'); ui.card.classList.remove('on');
  flashWhite = 1; timeScale = 1; shared.uRewind.value = 0;
  if (orbit) return;
  audio.start(); audio.year0();
  flood = makeFlood(era1, camera, {
    say, audio,
    sfx: (k, p) => { if (k === 'swish') audio.swish(p ?? 0.5); else (audio as any)[k]?.(p ?? 1); },
    end: (st) => {
      // never show the number 13 (the owner's rule): nudge the time by a second if it would
      let secs = Math.round(st.secs), clock = '';
      for (;;) { clock = `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, '0')}`; if (!clock.includes('13')) break; secs++; }
      const tally = `${st.waves} ${st.waves === 1 ? "wave" : "waves"} turned · ${st.rewinds === 0 ? 'no rewinds' : st.rewinds === 1 ? '1 rewind' : (String(st.rewinds).includes('13') ? 'many' : st.rewinds) + ' rewinds'} · ${clock}`;
      ui.card.innerHTML = `<div class="k">VEYRA · YEAR 0</div><div class="t">The river held.</div><div class="s">The river people saw water turn back. Tomorrow they start to build something of their own: Veyra keeps growing while you are away.</div><div class="n">${tally}</div><div class="r">CHAPTER ONE COMPLETE · TAP TO PLAY AGAIN</div>`;
      setTimeout(() => ui.card.classList.add('on'), 2500);
    },
  });
}
if (q.get('era') === '1') startEra1();

function tick(now: number) {
  const dt = Math.min(0.05, (now - prev) / 1000); prev = now; time += dt; wt += dt * timeScale;
  if (era1 && flood) {
    era1.update(dt); flood.update(dt); flood.cameraUpdate(dt, time);
    if (flashWhite > 0) { flashWhite = Math.max(0, flashWhite - dt * 0.6); ui.white.style.opacity = String(flashWhite); }
    if (lineTimer > 0) { lineTimer -= dt; if (lineTimer <= 0) { ui.line.classList.remove('on'); ui.sub.classList.remove('on'); } }
    audio.mute = false; audio.update(0.35, 0);
    renderer.render(era1.scene, camera); requestAnimationFrame(tick); return;
  }
  if (era1) {
    era1.update(dt);
    const a = time * 0.04 + Number(q.get('yaw') || 0.6), r = Number(q.get('r') || 60);
    const tx = CAMP.x + Number(q.get('tx') || 0), tz = CAMP.z + Number(q.get('tz') || 0), ty = Number(q.get('ty') || 2);
    camera.position.set(tx + Math.sin(a) * r, ty + Number(q.get('h') || 20), tz + Math.cos(a) * r);
    camera.lookAt(tx, ty, tz);
    renderer.render(era1.scene, camera); requestAnimationFrame(tick); return;
  }
  (window as any).__tw = { phase, fallT, misses, sea, h: sea.height(LAND.x, LAND.z), dv: diver.root.position.toArray().map(Math.round), cam: camera.position.toArray().map(Math.round), look: camLook.toArray().map(Math.round) };

  if (phase === 'rewind') {
    // Time runs backwards: the sea and the diver return to a moment before the miss.
    rewindClock += dt;
    const k = Math.min(1, rewindClock / 1.4), t = rewindFrom + (rewindTo - rewindFrom) * (1 - Math.pow(1 - k, 2));
    fallT = t;
    let best = tape[0]; for (const s of tape) if (Math.abs(s.t - t) < Math.abs(best.t - t)) best = s;
    if (best) sea.restore(best.sea);
    shared.uRewind.value = Math.sin(k * Math.PI) * 0.9 + (k < 1 ? 0.1 : 0);
    if (k >= 1) { phase = 'fall'; shared.uRewind.value = 0; while (tape.length && tape[tape.length - 1].t > t) tape.pop(); say('Again.', misses > 1 ? 'Swipe back and forth under the ring: the water rises with every pass.' : 'Raise the water just before she lands.', 3); }
  } else {
    acc += dt * Math.max(0, timeScale);
    while (acc >= SIM_DT) { sea.step(SIM_DT); acc -= SIM_DT; }
  }
  if (phase !== 'rewind') uploadSim(); else uploadSim();

  // Lightning now and then.
  nextFlash -= dt;
  if (nextFlash <= 0 && phase !== 'title') { flash = 1; nextFlash = 4 + Math.random() * 6; audio.thunder(0.6 + Math.random() * 0.4); }
  flash = Math.max(0, flash - dt * 3.5);
  shared.uFlash.value = flash * (0.6 + 0.4 * Math.sin(time * 60));
  shared.uTime.value = wt;

  // Phases
  if (phase === 'fall') {
    fallT += dt;
    if (fallT % 0.2 < dt) tape.push({ t: fallT, sea: sea.snapshot() });
    diverFallPos(fallT, diver.root.position);
    poseDiver(diver, 'fall', time, undefined, dt);
    const dp = diver.root.position;
    embPos.set([dp.x + (Math.random() - 0.5) * 0.8, dp.y + 2 + Math.random() * 1.5, dp.z + (Math.random() - 0.5) * 0.8], (embI++ % EMB) * 3);
    embGeo.attributes.position.needsUpdate = true;
    const hb = sea.height(LAND.x, LAND.z);
    ring.position.set(LAND.x, hb + 0.3, LAND.z);
    const s = 1 + 0.12 * Math.sin(time * 6) - 0.4 * Math.min(1, fallT / FALL_TIME);
    ring.scale.setScalar(s);
    (ring.material as THREE.MeshBasicMaterial).opacity = 0.55 + 0.4 * Math.sin(time * 6) ** 2;
    if (fallT >= FALL_TIME) {
      if (hb > 0.85) {
        phase = 'ride'; rideV.set(0, 0); audio.catch(); navigator.vibrate?.(60);
        sea.splash(LAND.x, LAND.z, 0.4);
        say('Caught.', 'Now lead the current. Swipe to carry her to the lifeboat.', 4);
      } else {
        misses++; audio.miss(); sea.splash(LAND.x, LAND.z, 1.4);
        phase = 'rewind'; rewindClock = 0; rewindFrom = fallT; rewindTo = Math.max(0, FALL_TIME - 3.2);
        say('Too flat. She went under.', '', 1.6);
      }
    }
  } else if (phase === 'ride') {
    const p = diver.root.position;
    const [cu, cv] = sea.current(p.x, p.z); const [sx, sz] = sea.slope(p.x, p.z);
    rideV.x += (cu * 2.6 - sx * 3 - rideV.x) * Math.min(1, dt * 2.5);
    rideV.y += (cv * 2.6 - sz * 3 - rideV.y) * Math.min(1, dt * 2.5);
    p.x += rideV.x * dt; p.z += rideV.y * dt;
    p.x = THREE.MathUtils.clamp(p.x, -70, 70); p.z = THREE.MathUtils.clamp(p.z, -70, 70);
    p.y = sea.height(p.x, p.z) + swellAt(p.x, p.z, wt) + 0.2;
    poseDiver(diver, 'ride', time, rideV, dt);
    (ring.material as THREE.MeshBasicMaterial).opacity *= 0.9;
    (goalRing.material as THREE.MeshBasicMaterial).opacity = 0.5 + 0.35 * Math.sin(time * 4);
    if (p.distanceTo(tmp.set(BOAT.x, p.y, BOAT.z)) < 6.5) {
      phase = 'rescued'; rescuedT = 0; beat = 0; audio.catch(); navigator.vibrate?.([40, 60, 40]);
      say('', '', 0);
    }
  } else if (phase === 'rescued') {
    rescuedT += dt;
    diver.root.position.lerp(tmp.set(BOAT.x + 1.2, boat.root.position.y + 1.0, BOAT.z), Math.min(1, dt * 3));
    poseDiver(diver, 'sit', time, undefined, dt);
    (goalRing.material as THREE.MeshBasicMaterial).opacity *= 0.95;
    stone.visible = rescuedT > 2.6;
    stone.position.set(BOAT.x + 0.6, boat.root.position.y + 2.0 + Math.min(1, Math.max(0, rescuedT - 2.6)) * 0.8, BOAT.z + 0.6);
    stone.rotation.y += dt * (rescuedT > 5 ? 3 : 0.6);
    stoneLight.intensity = rescuedT > 2.6 ? 6 + Math.sin(time * 7) * 2 + Math.max(0, rescuedT - 4.6) * 20 : 0;
    if (rescuedT > 1.2 && beat === 0) { beat = 1; say('She made it.', 'Iria Calde, rescue diver. She never lets go of the case.', 2.4); }
    if (rescuedT > 3.0 && beat === 1) { beat = 2; say('A stone, cut with tally marks.', 'Older than any city on Veyra.', 2.2); audio.stone(); }
    if (rescuedT > 5.2 && beat === 2) { beat = 3; timeScale = 0; say('The rain stops in the air.', '', 1.8); audio.freeze(); }
    if (rescuedT > 7.0 && beat === 3) { beat = 4; timeScale = -9; audio.reverse(); }
    if (beat >= 4) shared.uRewind.value = Math.min(1, (rescuedT - 7) * 0.8);
    if (rescuedT > 9.6 && beat === 4) { beat = 5; timeScale = 0; flashWhite = 1; ui.card.classList.add('on'); audio.rescue(); }
  } else if (phase === 'title') {
    diver.root.position.set(0, -50, 0);
    (ring.material as THREE.MeshBasicMaterial).opacity = 0; (goalRing.material as THREE.MeshBasicMaterial).opacity = 0;
  }

  // Boat bobs on the real water.
  embers.visible = phase === 'fall';
  boat.root.position.set(BOAT.x, sea.height(BOAT.x, BOAT.z) + swellAt(BOAT.x, BOAT.z, wt) + 0.1, BOAT.z);
  boat.root.rotation.z = Math.sin(wt * 1.3) * 0.08; boat.root.rotation.x = Math.sin(wt * 0.9 + 1) * 0.06;
  boat.lamp.intensity = 6 + Math.sin(time * 9) * 0.8;
  goalRing.position.set(BOAT.x, boat.root.position.y + 0.2, BOAT.z);

  // Finger trail fades from its tail.
  if (!dragging && trailPts.length) trailPts.shift();
  const ta = trailGeo.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < TRAIL; i++) {
    const q = trailPts[Math.min(i, trailPts.length - 1)];
    if (q) ta.setXYZ(i, q.x, sea.height(q.x, q.z) + swellAt(q.x, q.z, wt) + 0.5, q.z); else ta.setXYZ(i, 0, -100, 0);
  }
  ta.needsUpdate = true; trailGeo.setDrawRange(0, Math.max(0, trailPts.length));

  // Camera: wide and high during the fall, closer and following during the ride.
  let want: THREE.Vector3, look: THREE.Vector3;
  if (phase === 'title') { want = tmp.set(Math.sin(time * 0.05) * 60, 16, 70 + Math.cos(time * 0.05) * 10).clone(); look = new THREE.Vector3(0, 6, 0); }
  else if (phase === 'fall' || phase === 'rewind') {
    // Frame the falling diver and the ring together: diver near the top, ring in the lower third.
    // Close on the diver high up, then pull out so the diver and the ring share the frame as she nears the sea.
    const d = diver.root.position, f = THREE.MathUtils.smoothstep(d.y, 18, 60);
    const mid = new THREE.Vector3((d.x + LAND.x) / 2, d.y * 0.45, (d.z + LAND.z) / 2);
    look = mid.clone().lerp(d, f);
    const dist = THREE.MathUtils.lerp(Math.max(30, d.y * 1.05), 14, f);
    want = look.clone().add(new THREE.Vector3(0.25, 0.42 - 0.3 * f, 1).normalize().multiplyScalar(dist));
  } else {
    const d = diver.root.position;
    // Chase view: low behind her, looking past her towards the lifeboat so the goal sits on the horizon ahead.
    const toBoat = new THREE.Vector3(BOAT.x - d.x, 0, BOAT.z - d.z); const gap = toBoat.length(); toBoat.normalize();
    look = new THREE.Vector3(d.x, 0, d.z).addScaledVector(toBoat, Math.min(gap * 0.5, 14));
    want = new THREE.Vector3(d.x, 0, d.z).addScaledVector(toBoat, -13).setY(9.5);
  }
  camPos.lerp(want, Math.min(1, dt * 1.6)); camLook.lerp(look, Math.min(1, dt * 2.2));
  camera.position.copy(camPos).add(tmp.set(Math.sin(time * 0.7) * 0.3, Math.sin(time * 0.9) * 0.25, 0));
  camera.lookAt(camLook);
  rainMat.uniforms.uCenter.value.set(camLook.x, 0, camLook.z);
  sky.position.copy(camera.position);

  if (flashWhite > 0) { flashWhite = Math.max(0, flashWhite - dt * 0.5); ui.white.style.opacity = String(flashWhite); }
  if (lineTimer > 0) { lineTimer -= dt; if (lineTimer <= 0) { ui.line.classList.remove('on'); ui.sub.classList.remove('on'); } }
  audio.mute = timeScale <= 0 || beat >= 5; audio.update(phase === 'title' ? 0.3 : 1, flash);
  renderer.render(scene, camera);
  requestAnimationFrame(tick);
}

// The swell drawn by the water shader, repeated here so things float on it (same four waves, height only).
function swellAt(x: number, z: number, t: number) {
  // Height of the storm swell drawn by the water shader (same waves), so boats and people ride the sea they sit on.
  const W: [number, number, number, number][] = [[1, 0.22, 1.3, 62], [0.86, 0.5, 0.85, 41], [0.95, -0.3, 0.6, 29], [0.55, 0.83, 0.42, 19], [1, 0.65, 0.26, 12.5], [0.7, -0.7, 0.17, 8.3], [0.2, 1, 0.1, 5.4], [-0.4, 0.9, 0.06, 3.3]];
  let y = 0;
  for (const [dx, dz, amp, wl] of W) { const l = Math.hypot(dx, dz), k = 6.2831853 / wl, c = Math.sqrt(9.81 / k); y += amp * STORM * Math.sin(k * ((dx / l) * x + (dz / l) * z - c * t)); }
  return y;
}

requestAnimationFrame((t) => { prev = t; tick(t); });
if (!era1) ui.tap.classList.add('on');
(window as any).__era1 = startEra1;
(window as any).__twBegin = begin;
// For automated play-throughs and the review video: where a world point lands on screen (CSS pixels).
(window as any).__screen = (x: number, y: number, z: number) => { const v = new THREE.Vector3(x, y, z).project(camera); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; };
(window as any).__where = () => ({ land: [LAND.x, LAND.z], boat: [BOAT.x, BOAT.z], diver: diver.root.position.toArray(), phase });

function dotTex() {
  const c = document.createElement('canvas'); c.width = c.height = 32; const g = c.getContext('2d')!;
  const r = g.createRadialGradient(16, 16, 0, 16, 16, 16); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 32, 32); return new THREE.CanvasTexture(c);
}
// Offline: the service worker (written at build) keeps the whole game on the device after the first visit.
if ('serviceWorker' in navigator && import.meta.env.PROD) addEventListener('load', () => navigator.serviceWorker.register(import.meta.env.BASE_URL + 'sw.js', { scope: import.meta.env.BASE_URL }).catch(() => {}));
