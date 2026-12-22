import { shake } from '../juice';
import * as THREE from 'three';
import { url } from '../assets';
import { loadSky, applySky, aimSun, Meter, Look , fitFieldCamera } from '../look';
import { Terrain } from '../world/terrain';
import { Scatter } from '../world/scatter';
import { Grass, Litter } from '../world/grass';
import { Reeds } from '../world/reeds';
import { Camp, CAMP } from '../world/camp';
import { Tribe } from '../world/tribe';
import { Controls } from '../controls';
import { SunShadows } from '../world/shadows';
import { Water } from '../world/water';
import { DayCycle } from '../world/daycycle';
import { TimePowers } from '../opening/uninvent';
import { ValleyEcho } from '../era1/valleyEcho';
import { RootChapter } from '../era1/root';
import { LessonChapter } from '../era1/lesson';
import { SparkChapter } from '../era1/spark';
import { LongRoad, planRoad } from '../era2/longRoad';
import { valleySound } from '../audio/scene';
import { makeSea } from '../world/sea';
import { farLand } from '../world/farland';
import { CoastChapter, COAST_CLEAR } from '../era3/coast';

// The era I valley: real landform, the pipeline's sky and sun, scanned ground. Walk it (stick / WASD) or fly (?fly).
//   ?view=world[&time=late_afternoon][&at=x,z][&look=yawDeg,pitchDeg][&h=1.65][&fly]
export async function makeWorld(renderer: THREE.WebGLRenderer, look: Look) {
  const q = new URLSearchParams(location.search);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(54.4, innerWidth / innerHeight, 0.1, 30000);
  // the valley floor below the light probe: meadow (leafy + sparse grass, ground.ts GROUND_ALBEDO mean)
  const storm = q.get('ch') === '4';   // ch4 plays in the green-black storm (sky pipeline storm_green), no day cycle
  const sky = await loadSky(renderer, url(''), q.get('time') ?? (storm ? 'storm_green' : 'late_afternoon'), q.has('nobounce') ? undefined : new THREE.Color(0.11, 0.108, 0.057));
  applySky(scene, sky);
  // the day goes round unless a fixed ?time= is asked for
  const day = q.has('time') || storm ? null : await DayCycle.load(renderer, url(''), sky, new THREE.Color(0.11, 0.108, 0.057));
  // sky as seen (not as light): a camera exposed for sunlit grass burns a clear sky to white, so the backdrop is drawn
  // darker, like a photographer's graduated ND filter; lighting (scene.environment) is untouched. Fog follows the same filter.
  const skyK = Number(q.get('skyk') ?? 1);
  const syncSky = () => { scene.environment = sky.env; scene.background = sky.backdrop; scene.backgroundIntensity = skyK; (scene.fog as THREE.FogExp2 | null)?.color.copy(sky.horizon).multiplyScalar(q.has('fogk') ? Number(q.get('fogk')) : skyK); };
  // aerial perspective: distant land fades into the sky's own horizon radiance (clear temperate air)
  scene.fog = new THREE.FogExp2(sky.horizon.clone(), 1 / 9000);
  const terrain = await Terrain.load(q.get('region') ?? 'valley');
  scene.add(terrain.group);
  const water = q.get('water') === '0' ? null : await Water.load(terrain, url(`regions/${q.get('region') ?? 'valley'}/`)); if (water) {
    scene.add(water.group);
    // bank radiance: meadow/woods albedo lit by sun + sky, half of it in its own shade
    const d = sky.data, sinEl = Math.sin(THREE.MathUtils.degToRad(Math.max(0, d.sun_elevation_deg)));
    water.bank.value.setRGB(...([0, 1, 2].map((c) => [0.07, 0.085, 0.04][c] * (d.sun_irradiance_rgb[c] * sinEl * 0.5 + d.sky_irradiance_rgb[c]) / Math.PI) as [number, number, number]));
  }
  // a coastal region (era III): the open sea as one plane out to the horizon, and the region's own land mirrored past its edges
  const sea = water && (terrain.info as any).sea ? makeSea(terrain, water) : null; if (sea && q.get('farland') !== '0') scene.add(farLand(terrain));
  const phone = matchMedia('(pointer: coarse)').matches; const lowQ = Number(q.get('q') ?? (phone ? 0.35 : 1)) < 0.5;
  const scatter = q.get('scatter') === '0' ? null : await Scatter.load(terrain, { quality: Number(q.get('q') ?? (phone ? 0.35 : 1)), renderer: q.get('imp') === '0' ? undefined : renderer });
  if (scatter) { scatter.clear.push({ x: CAMP.x, z: CAMP.z, r: CAMP.clear }); if (q.get('ch') === 'e3') scatter.clear.push(...COAST_CLEAR); scene.add(scatter.group); }
  const grass = q.get('blades') === '0' ? null : new Grass(terrain, Number(q.get('q') ?? (phone ? 0.35 : 1))); if (grass) { grass.clear.push({ x: CAMP.x, z: CAMP.z, r: CAMP.clear }); scene.add(grass.mesh); }
  // ?e2: era II chapter 1 "The Long Road" (src/era2/longRoad.ts); the ford and the root sites are kept clear of scatter
  if (q.has('e2')) day?.update(0);   // the sun where the chapter starts
  const e2plan = q.has('e2') ? planRoad(terrain, sky.sunDir) : null;
  if (e2plan) for (const p of e2plan.road) { scatter?.clear.push({ x: p.x, z: p.z, r: 4.5 }); grass?.clear.push({ x: p.x, z: p.z, r: 2.2 }); }
  if (e2plan) for (const p of [e2plan.ford, e2plan.boat, ...e2plan.roots.map((r) => r.pos)]) { scatter?.clear.push({ x: p.x, z: p.z, r: 9 }, { x: p.x, z: p.z, r: 7, bare: true }); grass?.clear.push({ x: p.x, z: p.z, r: 5 }); }
  const litter = q.get('litter') === '0' ? null : await Litter.load(terrain, Number(q.get('q') ?? (phone ? 0.35 : 1))); if (litter) scene.add(litter.mesh);
  const reeds = q.get('reeds') === '0' || !water || (terrain.info as any).sea ? null : await Reeds.load(terrain, Number(q.get('q') ?? (phone ? 0.35 : 1))); if (reeds) scene.add(reeds.group);
  // e2: the reeds stay along the bank (they hide the river sheet's straight cell edges behind the cart)
  if (litter && e2plan) for (const p of [e2plan.ford, e2plan.boat, ...e2plan.roots.map((r) => r.pos)]) litter.clear.push({ x: p.x, z: p.z, r: 12 });   // no sticker-leaf carpet at the story's places
  if (grass && e2plan) for (const p of [e2plan.boat, ...e2plan.roots.map((r) => r.pos)]) grass.clear.push({ x: p.x, z: p.z, r: 3.2, bare: true });   // no blades through the boats
  if (reeds && e2plan) { for (const r of e2plan.roots) reeds.clear.push({ x: r.pos.x, z: r.pos.z, r: 10 }); reeds.clear.push({ x: e2plan.boat.x, z: e2plan.boat.z, r: 6.5 }); }   // but not over the boats drawn up on the bank
  const camp = q.get('camp') === '0' ? null : await Camp.load(terrain); if (camp) { scene.add(camp.group); (window as any).__camp = camp; (window as any).__camera = camera; if (q.has('shot')) await camp.startRest(); }
  // the band stays out until it passes a phone-size eye check (?band shows it); Ama always comes
  const tribeH = q.get('tribe') === '0' ? null : Tribe.loadAfterReady(terrain, scene, { count: q.has('band') ? Number(q.get('band') || 31) : 0 });
  const ctl = new Controls(renderer.domElement);
  const at = q.get('at') === 'camp' ? [CAMP.x + 16, CAMP.z + 9] : (q.get('at') ?? `${CAMP.x + 16},${CAMP.z + 9}`).split(',').map(Number);
  const lk = (q.get('look') ?? '60,-6').split(',').map(Number);
  ctl.yaw = THREE.MathUtils.degToRad(lk[0]); ctl.pitch = THREE.MathUtils.degToRad(lk[1]);
  let eye = Number(q.get('h') ?? 1.65); const fly = q.has('fly');
  const pos = new THREE.Vector3(at[0], 0, at[1]); pos.y = terrain.heightAt(pos.x, pos.z) + eye;
  const meter = new Meter(); meter.cap = Number(q.get('mcap') ?? 0.5); let first = true; let sprintT = 0, sprintK = 0;
  if (/storm/.test(sky.time)) meter.target = 0.3;   // a storm reads dark: metering it to field grey made it an overcast noon
  terrain.update(pos); scatter?.update(pos); grass?.update(pos); litter?.update(pos); reeds?.update(pos);
  // cascaded sun shadows (?csm=0 = the old single fitted map)
  const shadows = q.get('csm') === '0' ? null : new SunShadows(scene, camera, sky, { far: phone ? 220 : 420, cascades: phone ? 3 : 4, size: phone ? 1024 : 2048 });
  shadows?.register(scene); let reg = 0;
  const hud = document.getElementById('hud'); const hudClock = (c: string) => { if (hud) hud.textContent = c; };
  syncSky();
  (window as any).__viewReady = 'world'; (window as any).__day = day;
  (window as any).__terrain = terrain; (window as any).__scatter = scatter; (window as any).__renderer = renderer; (window as any).__scene = scene;
  // Hold (time power 1): world time stops while you still move. Space / H, or press the Hold button (touch)
  const powers = new TimePowers(); const holdBtn = document.createElement('button'); holdBtn.textContent = 'Hold';
  Object.assign(holdBtn.style, { position: 'fixed', right: '28px', bottom: '28px', width: '76px', height: '76px', borderRadius: '50%', border: '2px solid rgba(255,255,255,0.7)', background: 'rgba(20,30,40,0.35)', color: '#fff', font: '600 15px system-ui', zIndex: '5', touchAction: 'none' });
  if (!q.has('shot')) document.body.append(holdBtn);
  holdBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); powers.holding = true; }); addEventListener('pointerup', () => { powers.holding = false; });
  addEventListener('keydown', (e) => { if (e.code === 'Space' || e.code === 'KeyH') powers.holding = true; }); addEventListener('keyup', (e) => { if (e.code === 'Space' || e.code === 'KeyH') powers.holding = false; });
  if (q.has('hold')) powers.holding = true;
  // ?ch=1: chapter 1 "Root" (the three fire sites, their hazards, Hold to pass)
  const ch1 = q.get('ch') === '1' ? await RootChapter.load(terrain, powers, () => sky.ev) : null; if (ch1) { scene.add(ch1.group); (window as any).__ch1 = ch1; ch1.camera = camera; }
  // ?ch=2: chapter 2 "The Silent Lesson", lesson one (Hold the long spark, drag tinder under it in frozen time)
  const ch2 = q.get('ch') === '2' ? await LessonChapter.load(terrain, powers, () => sky.ev) : null;
  if (ch2 && !q.has('look') && !q.has('at')) {   // open with the knapping place and all the tinder in frame, standing inside the camp ring
    const pts = [(ch2 as any).S as THREE.Vector3, ...ch2.tinder.map((t) => t.home)], C = pts.reduce((m, p) => m.add(p), new THREE.Vector3()).multiplyScalar(1 / pts.length);
    let best = 0, bs = 1e9; for (let k = 0; k < 32; k++) { const an = k / 32 * Math.PI * 2, x = C.x + Math.cos(an) * 2.6, z = C.z + Math.sin(an) * 2.6;
      const ax = Math.atan2(C.z - z, C.x - x); let off = 0; for (const p of pts) { const d = Math.atan2(p.z - z, p.x - x) - ax; off = Math.max(off, Math.abs(Math.atan2(Math.sin(d), Math.cos(d)))); }
      const sc = off + (Math.hypot(x - CAMP.x, z - CAMP.z) > 6 ? 1 : 0); if (sc < bs) { bs = sc; best = an; } }   // all tinder inside the narrow upright view, standing inside the tent ring
    pos.set(C.x + Math.cos(best) * 2.6, 0, C.z + Math.sin(best) * 2.6); if (!q.has('h')) eye = 1.15; pos.y = terrain.heightAt(pos.x, pos.z) + eye;   // crouched at the work
    ctl.yaw = Math.atan2(-(C.x - pos.x), -(C.z - pos.z)); ctl.pitch = -Math.atan2(pos.y - C.y, 2.6); }
  if (ch2) { scene.add(ch2.group); (window as any).__ch2 = ch2; const rc = new THREE.Raycaster();
    const ray = (e: PointerEvent) => { rc.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -e.clientY / innerHeight * 2 + 1), camera); return rc.ray; };
    addEventListener('pointerdown', (e) => { if (e.target === renderer.domElement && ch2.grabAt(ray(e))) e.stopImmediatePropagation(); }, true);   // a grabbed item keeps the look-drag off
    addEventListener('pointermove', (e) => { if (ch2.dragging) { ch2.dragTo(ray(e)); e.stopImmediatePropagation(); } }, true);
    addEventListener('pointerup', () => ch2.drop(), true); }
  // ?ch=4: chapter 4 "The Spark" (storm; Hold the bolt, tap where it lands)
  const ch4 = q.get('ch') === '4' ? await SparkChapter.load(terrain, powers, () => sky.ev) : null;
  // ch4 opens with all three targets (old tree, wood store, clay pit) inside the upright view, standing on open ground
  if (ch4 && !q.has('look') && !q.has('at')) { const T = ch4.targets.map((t) => t.pos), C = T.reduce((m, p) => m.add(p), new THREE.Vector3()).multiplyScalar(1 / T.length);
    let best: [number, number] | null = null, bs = 1e9;
    for (let a = 0; a < 48; a++) for (let d = 20; d <= 44; d += 4) { const x = C.x + Math.cos(a / 48 * 6.283) * d, z = C.z + Math.sin(a / 48 * 6.283) * d;
      if (terrain.waterAt(x, z) > terrain.heightAt(x, z) - 0.05 || terrain.coverAt(x, z).woods > 0.1) continue;
      const ax = Math.atan2(C.z - z, C.x - x); let off = 0, w = 0;
      for (const p of T) { const dd = Math.atan2(p.z - z, p.x - x) - ax; off = Math.max(off, Math.abs(Math.atan2(Math.sin(dd), Math.cos(dd))));
        for (let k = 1; k < 10; k++) { const u = k / 10; w += terrain.coverAt(x + (p.x - x) * u, z + (p.z - z) * u).woods; } }
      const sc = Math.max(0, off - 0.36) * 6 + w * 2 + d * 0.02; if (sc < bs) { bs = sc; best = [x, z]; } }
    if (best) pos.set(best[0], terrain.heightAt(best[0], best[1]) + eye, best[1]);
    ctl.yaw = Math.atan2(-(C.x - pos.x), -(C.z - pos.z)); ctl.pitch = -Math.atan2(pos.y - C.y - 6, Math.hypot(C.x - pos.x, C.z - pos.z)); }
  if (ch4) { scene.add(ch4.group); (window as any).__ch4 = ch4; ch4.camera = camera; const rc = new THREE.Raycaster();
    renderer.domElement.addEventListener('pointerdown', (e) => { rc.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -e.clientY / innerHeight * 2 + 1), camera); ch4.pick(rc.ray); }); }
  // ?ch=e3: era III opening "The Coast That Isn't Yet" (src/era3/coast.ts; coastal region, own Echo of the ship to come)
  const e3 = q.get('ch') === 'e3' ? await CoastChapter.load(terrain, powers, () => sky.ev, camera, renderer.domElement) : null; if (e3) { scene.add(e3.group); (window as any).__e3 = e3; e3.walker = pos; e3.ctl = ctl; }
  const e2 = e2plan ? await LongRoad.load(terrain, powers, () => sky.ev, e2plan) : null;
  // a story or end card is up: the game loop is paused, so a timer (not the loop) steps the chapter's HUD, Hold and clock out of its way
  let e2Card = false; if (e2plan) setInterval(() => { const c = !!document.querySelector('.fl'); if (c === e2Card) return; e2Card = c; holdBtn.style.display = c || e2?.restored ? 'none' : ''; const hc = document.getElementById('hud'); if (hc) hc.style.visibility = c ? 'hidden' : ''; if (e2) e2.cardUp = c; }, 150);
  if (e2) { scene.add(e2.group); (window as any).__e2 = e2; (window as any).__camp0 = CAMP; (window as any).__pos = pos; (window as any).__ctl = ctl; e2.camera = camera;
    e2.home = () => { const st = e2plan!.start, f = e2plan!.look; pos.set(st.x, terrain.heightAt(st.x, st.z) + eye, st.z); ctl.yaw = Math.atan2(-(f.x - pos.x), -(f.z - pos.z)); ctl.pitch = -Math.atan2(pos.y - f.y, Math.hypot(f.x - pos.x, f.z - pos.z)) + 0.04; /* the cart a little under mid-frame */ e2.atHome = true; };
    if (!q.has('at')) { pos.set(e2plan!.start.x, terrain.heightAt(e2plan!.start.x, e2plan!.start.z) + eye, e2plan!.start.z); }
    if (!q.has('look')) { const f = e2plan!.look; ctl.yaw = Math.atan2(-(f.x - pos.x), -(f.z - pos.z)); ctl.pitch = -Math.atan2(pos.y - f.y, Math.hypot(f.x - pos.x, f.z - pos.z)) + 0.04; /* the cart a little under mid-frame */ } }
  // Echo (time power 2): the valley's future and the roots of fire. Echo button / E (walking) / ?echo
  // The ghost models (tram, hulls, loco, cart, glider) load on the first ECHO tap, not with the valley (first load -60 MB)
  let echo: ValleyEcho | null = null, echoLoading = false; let echoK = q.has('echo') ? 1 : 0, echoOn = q.has('echo');
  const startEcho = async () => { if (echo || echoLoading || q.get('echo') === '0') return; echoLoading = true;
    try { const e = await ValleyEcho.load(terrain); scene.add(e.group); e.strength = echoK; (window as any).__echo = e; echo = e; } catch { /* no echo */ } echoLoading = false; };
  if (q.has('echo')) await startEcho();
  if (q.get('echo') !== '0') {
    const eb = document.createElement('button'); eb.textContent = 'ECHO'; Object.assign(eb.style, { position: 'fixed', right: '28px', bottom: '120px', width: '76px', height: '76px', borderRadius: '50%', border: '2px solid rgba(255,220,150,0.8)', background: 'rgba(40,30,10,0.35)', color: '#ffe9c0', font: '600 15px system-ui', zIndex: '5', touchAction: 'none' });
    if (!q.has('shot')) document.body.appendChild(eb);
    const toggle = () => { echoOn = !echoOn; if (echoOn && !echo) { eb.textContent = '…'; startEcho().then(() => { eb.textContent = 'ECHO'; }); } };
    eb.addEventListener('pointerdown', (e) => { e.stopPropagation(); toggle(); });
    addEventListener('keydown', (e) => { if (e.code === 'KeyE' && !fly) toggle(); }); }
  const sound = valleySound({ ch: q.get('ch') ?? '', storm, night: /night/.test(sky.time), fire: new THREE.Vector2(CAMP.x, CAMP.z), waterAt: (x, z) => terrain.waterAt(x, z) - terrain.heightAt(x, z), woods: (x, z) => terrain.coverAt(x, z).woods });
  function update(dtReal: number) {
    powers.update(dtReal); look.hold = 1 - powers.scale; const dt = dtReal * powers.scale;
    if ((window as any).__ready) camp?.startRest(); fitFieldCamera(camera); camp?.update(dt); tribeH?.tribe?.update(dt, camera, terrain); water?.update(dt);
    if (echo) { echoK += ((echoOn ? 1 : 0) - echoK) * Math.min(1, dtReal * 2.5); echo.strength = echoK; echo.update(dt); }
    if (sea) sea.horizon.value.copy(sky.horizon).multiplyScalar(skyK);
    if (day) { day.update(dt); syncSky(); meter.target = day.meterTarget; if (!q.has('shot')) hudClock(day.clock); }
    // sprint: full stick (or Shift) held past 1 s ramps from a run (3.6 m/s) to a hard run (6.5 m/s) over 1.5 s, so the
    // first ch1 site (~450 m) is about a minute away, not five; the view widens up to 4 deg
    sprintT = ctl.run && !fly ? sprintT + dtReal : 0; const sprint = Math.min(1, Math.max(0, (sprintT - 1) / 1.5));
    sprintK += (sprint - sprintK) * Math.min(1, dtReal * 4); if (sprintK > 0.002) { camera.fov += 4 * sprintK; camera.updateProjectionMatrix(); }   // fitFieldCamera reset fov this frame
    if (e2) { const k = e2.fovPush(dtReal); if (k) { camera.fov -= k; camera.updateProjectionMatrix(); } holdBtn.style.display = e2.restored || e2Card ? 'none' : '';
      const ev2 = e2.endView; if (ev2) { const snap = q.has('e2snap'), k = snap ? 1 : Math.min(1, dtReal * 1.6);   /* e2snap: shots take the settled framing (swiftshader runs a few frames a second) */ pos.x += (ev2.pos.x - pos.x) * k; pos.z += (ev2.pos.z - pos.z) * k; pos.y = terrain.heightAt(pos.x, pos.z) + eye;   // the ending's own shot
       const fc = ev2.look; const ty = Math.atan2(-(fc.x - pos.x), -(fc.z - pos.z)); let dy = ty - ctl.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); ctl.yaw += dy * (snap ? 1 : Math.min(1, dtReal * 3)); const tp = -Math.atan2(pos.y - fc.y, Math.hypot(fc.x - pos.x, fc.z - pos.z)); ctl.pitch += (tp - ctl.pitch) * (snap ? 1 : Math.min(1, dtReal * 3)); } }
    const mv = ctl.move(dtReal, fly ? 40 : ctl.run ? 3.64 + 2.86 * sprint : 1.4); if (Math.abs(mv.x) + Math.abs(mv.y) < 1e-5) sprintT = 0;   // standing still ends the sprint
    const f = new THREE.Vector3(-Math.sin(ctl.yaw), 0, -Math.cos(ctl.yaw)), r = new THREE.Vector3(-f.z, 0, f.x);
    // wading: water slows you; past chest depth (1.1 m) the river stops you (no swimming yet)
    const wet = (x: number, z: number) => Math.max(0, terrain.waterAt(x, z) - terrain.heightAt(x, z));
    const dep0 = fly ? 0 : wet(pos.x, pos.z), slow = 1 / (1 + dep0 * 2.5);
    const nx = pos.x + (f.x * mv.y + r.x * mv.x) * slow, nz = pos.z + (f.z * mv.y + r.z * mv.x) * slow;
    if (fly || wet(nx, nz) < 1.1 || wet(nx, nz) < dep0) { pos.x = nx; pos.z = nz; }
    ch1?.update(pos, dt, dtReal); e3?.update(pos, dt, dtReal); ch2?.update(dt, dtReal); ch4?.update(dt, dtReal); e2?.update(pos, dt, dtReal); (window as any).__frames = ((window as any).__frames ?? 0) + 1;
    const lim = terrain.half - 30; pos.x = THREE.MathUtils.clamp(pos.x, -lim, lim); pos.z = THREE.MathUtils.clamp(pos.z, -lim, lim);
    const g = terrain.heightAt(pos.x, pos.z) + eye; pos.y = fly ? Math.max(g, pos.y + mv.z) : g;
    camera.position.copy(pos);
    camera.rotation.set(ctl.pitch, ctl.yaw, 0, 'YXZ'); shake(camera, dtReal);
    if (!fly) sound.update(dtReal, camera, pos, day ? day.hour : null, powers.holding, echoOn);
    terrain.update(pos); scatter?.update(pos); grass?.update(pos); litter?.update(pos); reeds?.update(pos); scatter?.light(sky);
    const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
    if (shadows) { if ((reg += dt) > 1) { reg = 0; shadows.register(scene); } camera.updateMatrixWorld(); shadows.update(); }
    else aimSun(sky, pos.clone().addScaledVector(fwd, 25), 45);
    // river mirror: trees, reeds and banks reflected (ground cover hidden in the mirror pass: it costs most and barely shows)
    if (water && !q.has('norefl')) { camera.updateMatrixWorld(); water.reflect(renderer, scene, camera, [grass?.mesh, litter?.mesh, ...(scatter?.layers.filter((e) => !e.tree && !/shrub|fern|nettle/.test(e.L.name)).flatMap((e) => e.L.meshes.map((m) => m.im)) ?? []),
      // phones: near full-detail trees are left out of the river mirror (they were ~4 M triangles a frame in woods by the river)
      ...(lowQ ? scatter?.layers.filter((e) => e.tree).flatMap((e) => e.L.meshes.filter((m) => m.lod === 0).map((m) => m.im)) ?? [] : [])], phone ? (sea ? 0.5 : 0.3) : 0.5); }   // the open sea fills half the frame: at 0.3 its mirrored shore drew as pixel stairs
    meter.update(renderer, look, scene, camera, sky.ev, dtReal, first); first = false;
  }
  return { scene, camera, update };
}
