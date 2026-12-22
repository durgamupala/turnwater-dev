import { shake } from '../juice';
import * as THREE from 'three';
import { url } from '../assets';
import { Campfire } from '../world/campfire';
import { loadSky, applySky, aimSun, Meter, Look , fitFieldCamera } from '../look';
import { Terrain } from '../world/terrain';
import { Scatter, windTick } from '../world/scatter';
import { Grass, Litter } from '../world/grass';
import { Reeds } from '../world/reeds';
import { Camp, CAMP } from '../world/camp';
import { Tribe } from '../world/tribe';
import { Controls } from '../controls';
import { SunShadows } from '../world/shadows';
import { Water } from '../world/water';
import { Impostor } from '../world/impostor';
import { DayCycle, skyLook, SKY_LOOK } from '../world/daycycle';
import { SkyDome, loadDomeSky } from '../world/skydome';
import { TimePowers } from '../opening/uninvent';
import { ValleyEcho } from '../era1/valleyEcho';
import { RootChapter } from '../era1/root';
import { LessonChapter } from '../era1/lesson';
import { SparkChapter } from '../era1/spark';
import { FLASH_EV } from '../fx';
import { RippleChapter, rippleSites } from '../era1/ripple';
import { ForgettingChapter } from '../era1/forgetting';
import { FirstFiresChapter } from '../era1/firstFires';
import { StormChapter } from '../era1/storm';
import { GreenFireChapter } from '../era1/greenFire';
import { GliderChapter, e5Sun, E5_SUN, E5_SITE } from '../era5/glider';
import { widenRiver, RiverDist, e5Cover, e5TreeAt } from '../era5/valley';
import { HiddenIdea } from '../era4/hidden';
import { valleySound } from '../audio/scene';
import { FightChapter } from '../fight/fight';
import { valleyArena } from '../fight/arena';
import { dailyArena } from '../fight/dailyArena';
import { RaidArena } from '../fight/raidArena';
import { target as raidTarget } from '../fight/raids';
import { recorded } from '../fight/learn';
import { FIELD, type BattleArena } from '../fight/battleArena';
import { ultra, ULTRA_Q } from '../tier';

/** ?ch=b1: "The Night of Torches". The army is the band plus every Echo you have saved (&echoes=N tries it with N of ours) */
async function loadBattle(terrain: Terrain, phone: boolean): Promise<BattleArena> {
  const [B, C, R] = await Promise.all([import('../fight/battleArena'), import('../fight/crowdStandin'), import('../fight/raids')]); const q = new URLSearchParams(location.search);
  const lives = q.has('echoes') ? R.PRACTICE.flatMap((c) => c.guards.map((g) => g.life)).slice(0, Number(q.get('echoes'))) : R.raids().roster.map((e) => e.life);
  const V = 'david_d16i_lod0.glb', crowd = await C.StandInCrowd.load(B.crowdFiles(V), (x, z) => terrain.heightAt(x, z)).catch(() => C.StandInCrowd.load(B.crowdFiles('t_man4.glb'), (x, z) => terrain.heightAt(x, z)));
  return new B.BattleArena(terrain, crowd, lives, { cap: phone ? 60 : 90, opening: !q.has('noopen') });
}

// The era I valley: real landform, the pipeline's sky and sun, scanned ground. Walk it (stick / WASD) or fly (?fly).
//   ?view=world[&time=late_afternoon][&at=x,z][&look=yawDeg,pitchDeg][&h=1.65][&fly]
export async function makeWorld(renderer: THREE.WebGLRenderer, look: Look) {
  const q = new URLSearchParams(location.search);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(54.4, innerWidth / innerHeight, 0.1, 30000);
  // the valley floor below the light probe: meadow (leafy + sparse grass, ground.ts GROUND_ALBEDO mean)
  const storm = q.get('ch') === '4' || q.get('ch') === '7';   // ch4 plays in the green-black storm (sky pipeline storm_green), no day cycle
  const sky = await loadSky(renderer, url(''), q.get('time') ?? (storm ? 'storm_green' : 'late_afternoon'), q.has('nobounce') ? undefined : new THREE.Color(0.11, 0.108, 0.057));
  applySky(scene, sky);
  // ?ch=e5: the low sun swung round to the side of the flight line (sky, probe and sun turned together) so the hills get long shadows
  if (q.get('ch') === 'e5' && q.get('sunrot') !== 'off') e5Sun(sky, scene, Number(q.get('sunrot') ?? E5_SUN));
  // the day goes round unless a fixed ?time= is asked for
  const day = q.has('time') || storm ? null : await DayCycle.load(renderer, url(''), sky, new THREE.Color(0.11, 0.108, 0.057));
  // sky as seen (not as light): a camera exposed for sunlit grass burns a clear sky to white, so the backdrop is drawn
  // darker, like a photographer's graduated ND filter; lighting (scene.environment) is untouched. Fog follows the same filter.
  const skyK = Number(q.get('skyk') ?? 1);
  // the sky as seen: the high-resolution dome (world/skydome.ts) held per time of day (daycycle.ts SKY_LOOK); ?skyhdr = the old 256x128 HDR backdrop
  const dome = q.has('skyhdr') ? null : new SkyDome(); let fixedLook = skyLook(sky.time);
  if (dome) { scene.add(dome.mesh); dome.u.uGain.value = fixedLook.gain * skyK; dome.u.uDeck.value = fixedLook.deck; }
  if (!day) {   // a fixed ?time= (or the storm chapters): that sky's look, once
    if (q.has('nolook')) fixedLook = skyLook(''); sky.ev += fixedLook.bias;
    if (fixedLook.moon > sky.sun.intensity) { sky.sun.intensity = fixedLook.moon; sky.sun.color.setRGB(0.72, 0.84, 1.0); sky.sun.castShadow = true; }
    if (dome) { const ds = await loadDomeSky(url(''), sky.time, sky.backdrop as THREE.DataTexture); dome.set(ds, ds, 0, fixedLook.yaw ?? 0, fixedLook.yaw ?? 0); }
  } else if (dome) await day.useDome(dome, url(''));
  const skyLookNow = () => (day ? day.look : fixedLook);
  const syncSky = () => { scene.environment = sky.env; scene.background = dome ? null : sky.backdrop; scene.backgroundIntensity = skyK;
    if (dome) dome.u.uGain.value = skyLookNow().gain * skyK;
    (scene.fog as THREE.FogExp2 | null)?.color.copy(sky.horizon).multiplyScalar((q.has('fogk') ? Number(q.get('fogk')) : skyK) * (dome ? skyLookNow().gain : 1)); };
  // aerial perspective: distant land fades into the sky's own horizon radiance (clear temperate air)
  scene.fog = new THREE.FogExp2(sky.horizon.clone(), 1 / (q.get('ch') === 'e5' ? Number(q.get('fogd') ?? 5500) : 9000));   // e5 is seen from the air: thicker air gives the ridges depth
  // ?ch=e5 is seen from the air: a farmed floor (field tones, hedges), a river widened by time, far more trees (valley.ts)
  const e5v = q.get('ch') === 'e5' && q.get('e5v') !== '0';
  const terrain = await Terrain.load(q.get('region') ?? 'valley', { fields: e5v });
  if (e5v) widenRiver(terrain, Number(q.get('rivw') ?? 4));
  if (e5v) Impostor.lift.value = Number(q.get('implift') ?? 1.12);   // e5: far woods were dark lumps beside the sunlit full trees
  scene.add(terrain.group);
  const water = q.get('water') === '0' ? null : await Water.load(terrain, url(`regions/${q.get('region') ?? 'valley'}/`), { softEdge: q.get('ch') === 'e5' && q.get('softw') !== '0', aerial: q.get('ch') === 'e5' }); if (water) {
    scene.add(water.group);
    // bank radiance: meadow/woods albedo lit by sun + sky, half of it in its own shade
    const d = sky.data, sinEl = Math.sin(THREE.MathUtils.degToRad(Math.max(0, d.sun_elevation_deg)));
    water.bank.value.setRGB(...([0, 1, 2].map((c) => [0.07, 0.085, 0.04][c] * (d.sun_irradiance_rgb[c] * sinEl * 0.5 + d.sky_irradiance_rgb[c]) / Math.PI) as [number, number, number]));
  }
  // ?ch=3 (Ripple): its three places are kept clear like the camp, so the camps it grows there stand on open ground
  const r3 = q.get('ch') === '3' ? rippleSites(terrain) : null; const r3clear = r3 ? [r3.river, r3.plain, r3.high].map((p) => ({ x: p.x, z: p.z, r: 9 })) : [];
  const phone = matchMedia('(pointer: coarse)').matches; const vq = Number(q.get('q') ?? (phone ? 0.35 : ultra() ? ULTRA_Q : 1)); const lowQ = vq < 0.5;   // vegetation: phones 0.35, desktop 1, desktop 4K tier 1.5
  const trees = e5v ? { reach: Number(q.get('reach') ?? (lowQ ? 1400 : 2000)), k: 1.6, tile: 32, cover: e5Cover(terrain, new RiverDist(terrain), E5_SITE.C, E5_SITE.M) } : undefined;
  const scatter = q.get('scatter') === '0' ? null : await Scatter.load(terrain, { quality: vq, renderer: q.get('imp') === '0' ? undefined : renderer, trees });
  const b1q = q.get('ch') === 'b1';   // the battalion battle: open meadow, trodden where the lines meet
  const f1clear = b1q ? [{ x: FIELD.x, z: FIELD.z, r: FIELD.r }] : q.get('ch') === 'f1' ? [{ x: CAMP.x, z: CAMP.z, r: 17 }] : [];   // the Hollow Night is fought in a trodden firelit clearing: no tall grass or trunks in the over-the-shoulder camera
  if (scatter) { scatter.clear.push({ x: CAMP.x, z: CAMP.z, r: CAMP.clear }, ...r3clear, ...f1clear); scene.add(scatter.group); }
  const grass = q.get('blades') === '0' ? null : new Grass(terrain, vq); if (grass) { grass.clear.push({ x: CAMP.x, z: CAMP.z, r: CAMP.clear }, ...r3clear, ...f1clear.map((c) => ({ ...c, r: b1q ? c.r - 6 : 15 }))); grass.holes.push({ x: CAMP.x, z: CAMP.z, r: 1.0 }); /* the fire pit and its trodden, scorched ring */ scene.add(grass.mesh); }
  const litter = q.get('litter') === '0' ? null : await Litter.load(terrain, vq); if (litter) { litter.holes.push({ x: CAMP.x, z: CAMP.z, r: 1.0 }); scene.add(litter.mesh); }
  const reeds = q.get('reeds') === '0' || !water ? null : await Reeds.load(terrain, vq); if (reeds) scene.add(reeds.group);
  if (q.get('ch') === 'e4') for (const c of HiddenIdea.clears(terrain)) { scatter?.clear.push(c); grass?.clear.push(c); }   // era IV: the rail line's trampled verge
  const camp = q.get('camp') === '0' ? null : await Camp.load(terrain);
  // the camp fire (world/campfire.ts): lit in the free valley walk; cold in ch1/ch4 (fire is what was cut from their past);
  // in ch2 it is lit from the caught ember. Captures leave it out unless asked (&fire=1 lit; in ch2 &fire=catch waits for the catch).
  const fireCh = q.get('ch') ?? '', pit = camp?.models.find((m) => m.id === 'stone_fire_pit');
  /* CAMPFIRE_SHIPS: true once the lit fire passes its fresh close-up review; until then only ?fire=1 (or &fire=catch) shows it */
  const CAMPFIRE_SHIPS = false;
  const fireWanted = q.has('fire') ? q.get('fire') !== '0' : CAMPFIRE_SHIPS && !q.has('shot') && (fireCh === '' || fireCh === '2');
  const fire = pit && fireWanted ? Campfire.inPit(pit, [[1.3, 0], [-1.3, 0], [0, 1.3], [0, -1.3]].reduce((m, [dx, dz]) => m + terrain.heightAt(CAMP.x + dx, CAMP.z + dz) / 4, 0), Math.max(...[...Array(25)].map((_, k) => terrain.heightAt(CAMP.x + ((k % 5) - 2) * 0.28, CAMP.z + (Math.floor(k / 5) - 2) * 0.28))), (x, z) => terrain.heightAt(x, z)) : null;   // the ash must cover the highest ground inside the ring
  if (fire) { fire.set(fireCh === '2' && q.get('fire') !== '1' ? 0 : 1); scene.add(fire.group); (window as any).__fire = fire; }
  if (camp) { scene.add(camp.group); (window as any).__camp = camp; (window as any).__camera = camera; if (q.has('shot')) await camp.startRest(); }
  // the band stays out until it passes a phone-size eye check (?band shows it); Ama always comes
  const tribeH = q.get('tribe') === '0' ? null : Tribe.loadAfterReady(terrain, scene, { count: q.has('band') ? Number(q.get('band') || 31) : 0 });
  const ctl = new Controls(renderer.domElement);
  const at = q.get('at') === 'camp' ? [CAMP.x + 16, CAMP.z + 9] : (q.get('at') ?? `${CAMP.x + 16},${CAMP.z + 9}`).split(',').map(Number);
  const lk = (q.get('look') ?? '60,-6').split(',').map(Number);
  ctl.yaw = THREE.MathUtils.degToRad(lk[0]); ctl.pitch = THREE.MathUtils.degToRad(lk[1]);
  let eye = Number(q.get('h') ?? 1.65); const fly = q.has('fly');
  const pos = new THREE.Vector3(at[0], 0, at[1]); pos.y = terrain.heightAt(pos.x, pos.z) + eye;
  const meter = new Meter(); meter.cap = Number(q.get('mcap') ?? 0.5); let first = true; let sprintT = 0, sprintK = 0;
  (window as any).__meter = meter; (window as any).__look = look; (window as any).__sky = sky; (window as any).__dome = dome; (window as any).__skyLook = SKY_LOOK;
  if (/storm/.test(sky.time)) meter.target = 0.3;   // a storm reads dark: metering it to field grey made it an overcast noon
  terrain.update(pos); scatter?.update(pos); grass?.update(pos); litter?.update(pos); reeds?.update(pos);
  // cascaded sun shadows (?csm=0 = the old single fitted map)
  const shadows = q.get('csm') === '0' ? null : new SunShadows(scene, camera, sky, { far: phone ? 220 : ultra() ? 640 : 420, cascades: phone ? 3 : 4, size: phone ? 1024 : ultra() ? 4096 : 2048 });
  shadows?.register(scene); let reg = 0;
  const hud = document.getElementById('hud'); const hudClock = (c: string) => { if (hud) hud.textContent = c; };
  syncSky();
  (window as any).__viewReady = 'world'; (window as any).__day = day;
  (window as any).__terrain = terrain; (window as any).__scatter = scatter; (window as any).__renderer = renderer; (window as any).__scene = scene;
  // Hold (time power 1): world time stops while you still move. Space / H, or press the Hold button (touch)
  const powers = new TimePowers(); const holdBtn = document.createElement('button'); holdBtn.textContent = 'Hold';
  Object.assign(holdBtn.style, { position: 'fixed', right: '28px', bottom: '28px', width: '76px', height: '76px', borderRadius: '50%', border: '2px solid rgba(255,255,255,0.7)', background: 'rgba(20,30,40,0.35)', color: '#fff', font: '600 15px system-ui', zIndex: '5', touchAction: 'none' });
  const ch6q = q.get('ch') === '6'; const f1q = q.get('ch') === 'f1' || b1q;   // the Hollow Night fight has its own buttons (fight/fight.ts)   // chapter 6 is a strategy view: no Hold, no Echo, no walking
  if (!q.has('shot') && !r3 && !ch6q && !f1q) document.body.append(holdBtn);   // Ripple and First Fires have no Hold
  // only the finger that pressed Hold lets it go: a second finger tapping a pin or a target keeps time held
  let holdId = -1; holdBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); powers.holding = true; holdId = e.pointerId; try { navigator.vibrate?.(12); } catch { /* */ } });
  const letGo = (e: PointerEvent) => { if (holdId === -1 || e.pointerId === holdId) { powers.holding = false; holdId = -1; } };
  addEventListener('pointerup', letGo); addEventListener('pointercancel', letGo);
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
      const near = camp?.models.some((m) => { const mx = m.root.position.x - x, mz = m.root.position.z - z, d = Math.hypot(mx, mz) - Math.max(m.size.x, m.size.z) / 2;
        const da = Math.atan2(mz, mx) - ax; return d < (Math.abs(Math.atan2(Math.sin(da), Math.cos(da))) < 1.15 ? 3.2 : 1.0); }) ? 2 : 0;   // nothing (a tent's poles) poking into the lens at the screen edge
      const sc = off + near + (Math.hypot(x - CAMP.x, z - CAMP.z) > 6 ? 1 : 0); if (sc < bs) { bs = sc; best = an; } }   // all tinder inside the narrow upright view, standing inside the tent ring
    pos.set(C.x + Math.cos(best) * 2.6, 0, C.z + Math.sin(best) * 2.6); if (!q.has('h')) eye = 1.15; pos.y = terrain.heightAt(pos.x, pos.z) + eye;   // crouched at the work
    ctl.yaw = Math.atan2(-(C.x - pos.x), -(C.z - pos.z)) - (innerWidth > innerHeight ? 0.14 : 0); ctl.pitch = -Math.atan2(pos.y - C.y, 2.6); }   // landscape: a few degrees right keeps the hide stack out of the bottom-left corner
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
    for (let a = 0; a < 48; a++) for (let d = 20; d <= 56; d += 4) { const x = C.x + Math.cos(a / 48 * 6.283) * d, z = C.z + Math.sin(a / 48 * 6.283) * d;
      if (terrain.waterAt(x, z) > terrain.heightAt(x, z) - 0.05 || terrain.coverAt(x, z).woods > 0.1) continue;
      const ax = Math.atan2(C.z - z, C.x - x); let off = 0, w = 0;
      for (const p of T) { const dd = Math.atan2(p.z - z, p.x - x) - ax; off = Math.max(off, Math.abs(Math.atan2(Math.sin(dd), Math.cos(dd))));
        for (let k = 1; k < 10; k++) { const u = k / 10; w += terrain.coverAt(x + (p.x - x) * u, z + (p.z - z) * u).woods; } }
      const sc = Math.max(0, off - 0.26) * 6 + w * 2 + d * 0.02; if (sc < bs) { bs = sc; best = [x, z]; } }
    if (best) pos.set(best[0], terrain.heightAt(best[0], best[1]) + eye, best[1]);
    ctl.yaw = Math.atan2(-(C.x - pos.x), -(C.z - pos.z)); ctl.pitch = -Math.atan2(pos.y - C.y - 6, Math.hypot(C.x - pos.x, C.z - pos.z)); }
  if (ch4) { scene.add(ch4.group); (window as any).__ch4 = ch4; ch4.camera = camera; const rc = new THREE.Raycaster();
    renderer.domElement.addEventListener('pointerdown', (e) => { rc.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -e.clientY / innerHeight * 2 + 1), camera); ch4.pick(rc.ray); }); }
  // ?ch=5: chapter 5 "The Forgetting" (things fade from the camp; Hold slows the cut, tap to keep; last cut = keep blades or songs)
  const ch5 = q.get('ch') === '5' && camp ? await ForgettingChapter.load(terrain, powers, () => sky.ev, camp) : null;
  if (ch5 && !q.has('look') && !q.has('at')) { const st = ForgettingChapter.start(terrain); pos.set(st.pos.x, st.pos.y + eye, st.pos.z); ctl.yaw = st.yaw; ctl.pitch = st.pitch; }
  if (ch5) { scene.add(ch5.group); (window as any).__ch5 = ch5; ch5.camera = camera; const rc = new THREE.Raycaster();
    renderer.domElement.addEventListener('pointerdown', (e) => { rc.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -e.clientY / innerHeight * 2 + 1), camera); ch5.pick(rc.ray); }); }
  // ?ch=3: chapter "Ripple" (after the storm: set the stone at a place, watch fifty years, keep or rewind)
  const ch3 = r3 ? await RippleChapter.load(terrain, day, () => sky.ev) : null; let ch3Drive = !!ch3; const still = new THREE.Vector3(CAMP.x, 0, CAMP.z);
  if (ch3) { scene.add(ch3.group); (window as any).__ch3 = ch3; ch3.camera = camera; }
  // ?ch=6: chapter 6 "First Fires" (crane up to a strategy view; mark needs, the band builds; first snow tests the camp)
  const ch6 = ch6q ? await FirstFiresChapter.load(terrain, () => sky.ev, camp, scene.fog as THREE.FogExp2) : null;
  if (ch6) { scene.add(ch6.group); (window as any).__ch6 = ch6; ch6.camera = camera; const rc = new THREE.Raycaster(); const el = renderer.domElement;
    const ray = (x: number, y: number) => { rc.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, -y / innerHeight * 2 + 1), camera); return rc.ray; };
    el.addEventListener('pointerdown', (e) => ch6.down(e)); el.addEventListener('pointermove', (e) => ch6.move(e));
    el.addEventListener('pointerup', (e) => ch6.up(e, ray)); el.addEventListener('pointercancel', (e) => ch6.up(e, () => new THREE.Ray()));
    el.addEventListener('wheel', (e) => { e.preventDefault(); ch6.wheel(e.deltaY); }, { passive: false }); }
  // ?ch=7: chapter 7 "Weather of Ages" (storm wall; gusts throw camp things; Hold freezes rain and flight; tap to peg down)
  const ch7 = q.get('ch') === '7' && camp ? await StormChapter.load(terrain, powers, () => sky.ev, camp, scene.fog as THREE.FogExp2) : null;
  if (ch7 && !q.has('look') && !q.has('at')) { const st = ch7.start(); pos.set(st.pos.x, st.pos.y + eye, st.pos.z); ctl.yaw = st.yaw; ctl.pitch = st.pitch; }
  // ?ch=8: chapter "Green Fire" (Ama brings malachite to the hearth; Hold + tap sets charcoal, a clay bowl, a skin bellows where she finds them)
  const ch8 = q.get('ch') === '8' && camp ? await GreenFireChapter.load(terrain, powers, () => sky.ev, camp, tribeH) : null;
  if (ch8 && !q.has('look') && !q.has('at')) { const st = ch8.start(); pos.set(st.pos.x, st.pos.y + eye, st.pos.z); ctl.yaw = st.yaw; ctl.pitch = st.pitch; }
  if (ch8) meter.target = /night/.test(sky.time) ? 0.17 : 0.26;   // the fire is the light: metering night to field grey made it day
  if (b1q) meter.target = 0.2;   // the sun is down: torches and cold rims must still be the brightest things
  if (q.get('ch') === 'f1' && /night/.test(sky.time)) meter.target = 0.13;   // the Hollow Night: moonlight, the ember and their rims carry the fight
  if (ch8) { scene.add(ch8.group); (window as any).__ch8 = ch8; ch8.camera = camera; const rc = new THREE.Raycaster();
    renderer.domElement.addEventListener('pointerdown', (e) => { rc.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -e.clientY / innerHeight * 2 + 1), camera); ch8.tap(rc.ray); }); }
  if (ch7) { scene.add(ch7.group); (window as any).__ch7 = ch7; ch7.camera = camera; const rc = new THREE.Raycaster();
    renderer.domElement.addEventListener('pointerdown', (e) => { rc.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -e.clientY / innerHeight * 2 + 1), camera); ch7.pick(rc.ray); }); }
  // ?ch=e4: era IV "The Hidden Idea" (the cut runs down the new rail line; Hold, find the idea, hide it past or future)
  const e4 = q.get('ch') === 'e4' ? await HiddenIdea.load(terrain, powers, () => look.exposureEv) : null;
  if (e4) { scene.add(e4.group); (window as any).__e4 = e4; e4.camera = camera; const rc = new THREE.Raycaster();
    renderer.domElement.addEventListener('pointerdown', (e) => { rc.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -e.clientY / innerHeight * 2 + 1), camera); e4.pick(rc.ray); }); }
  // ?ch=e5: Era V "The Unbuilt Machine" (fly the inventor's glider; while it runs, src/era5/glider.ts owns the camera)
  const e5 = q.get('ch') === 'e5' ? await GliderChapter.load(terrain, powers, () => sky.ev, look, renderer.domElement) : null; if (e5) { scene.add(e5.group); (window as any).__e5 = e5; if (trees?.cover) e5.treeAt = e5TreeAt(trees.cover); }
  // ?ch=f1: Season 0 rift "The Hollow Night" (fight the Hollow for the band's fire: STRIKE, FREEZE, REWIND, time loops)
  // &raid: an Echo Raid on the camp named in the address (fight/raids.ts)
  const raidT = q.has('raid') ? raidTarget(q) : null; if (q.has('raid') && !raidT) throw new Error('This raid link is broken or incomplete. Ask for it again.');
  const f1 = f1q ? await FightChapter.load(b1q ? recorded(await loadBattle(terrain, phone)) : raidT ? new RaidArena(terrain, raidT.camp, camp?.models.map((m) => ({ x: m.root.position.x, z: m.root.position.z, r: Math.max(m.size.x, m.size.z) / 2 })), raidT.sentries) : recorded(q.has('daily') ? dailyArena(terrain) : valleyArena(terrain)), () => sky.ev) : null; if (f1) { scene.add(f1.group); f1.bind(pos, ctl, camera, scene); }
  if (f1) void import('../fight/fightfx').then((m) => m.attachFightFx(f1, scene));   // hit feel: impacts, ash, ice, hurt, snatch (fight/fightfx.ts)
  // Echo (time power 2): the valley's future and the roots of fire. Echo button / E (walking) / ?echo
  // The ghost models (tram, hulls, loco, cart, glider) load on the first ECHO tap, not with the valley (first load -60 MB)
  let echo: ValleyEcho | null = null, echoLoading = false; let echoK = q.has('echo') ? 1 : 0, echoOn = q.has('echo');
  const startEcho = async () => { if (echo || echoLoading || q.get('echo') === '0') return; echoLoading = true;
    try { const e = await ValleyEcho.load(terrain); scene.add(e.group); e.strength = echoK; (window as any).__echo = e; echo = e; } catch { /* no echo */ } echoLoading = false; };
  if (q.has('echo')) await startEcho();
  if (q.get('echo') !== '0') {
    const eb = document.createElement('button'); eb.textContent = 'ECHO'; Object.assign(eb.style, { position: 'fixed', right: '28px', bottom: '120px', width: '76px', height: '76px', borderRadius: '50%', border: '2px solid rgba(255,220,150,0.8)', background: 'rgba(40,30,10,0.35)', color: '#ffe9c0', font: '600 15px system-ui', zIndex: '5', touchAction: 'none' });
    if (!q.has('shot') && !r3 && !ch6q && !f1q) document.body.appendChild(eb);
    const toggle = () => { echoOn = !echoOn; if (echoOn && !echo) { eb.textContent = '…'; startEcho().then(() => { eb.textContent = 'ECHO'; }); } };
    eb.addEventListener('pointerdown', (e) => { e.stopPropagation(); toggle(); });
    addEventListener('keydown', (e) => { if (e.code === 'KeyE' && !fly) toggle(); }); }
  const sound = valleySound({ ch: q.get('ch') ?? '', storm, night: /night/.test(sky.time), fire: new THREE.Vector2(CAMP.x, CAMP.z), fireLevel: () => fire?.level ?? (ch8 ? Math.min(1, Math.max(0.3, (ch8.heat - 500) / 600)) : 0), waterAt: (x, z) => terrain.waterAt(x, z) - terrain.heightAt(x, z), woods: (x, z) => terrain.coverAt(x, z).woods });
  let fireFilm = false;
  // lightning weather (era1/root.ts, era1/spark.ts): the chapters give a storm cell's darkness over the strike (0-1) and
  // the return stroke's scene flash (0-1). The cell dims the sun, sky light, backdrop and fog and meters darker; the flash
  // lifts the whole frame's exposure (the stroke lights ground and sky alike). The meter never sees that lift (it meters
  // the scene at its own exposure), so a held flash is not metered out.
  // Restore-then-apply each frame, so the day cycle's (or the fixed sky's) own values stay the base.
  const wx = { on: false, sun: 0, env: 1, bg: 1, fog: new THREE.Color(), target: 0 };
  const weather = () => {
    const cell = ch1?.cell ?? 0, fl = Math.max(ch1?.flash01 ?? 0, ch4?.flash01 ?? 0), fog = scene.fog as THREE.FogExp2 | null;
    if (cell > 0.002) { wx.on = true; wx.sun = sky.sun.intensity; wx.env = scene.environmentIntensity; wx.bg = scene.backgroundIntensity; wx.target = meter.target; if (fog) wx.fog.copy(fog.color);
      sky.sun.intensity *= 1 - 0.93 * cell; scene.environmentIntensity *= 1 - 0.55 * cell; scene.backgroundIntensity *= 1 - 0.6 * cell; fog?.color.multiplyScalar(1 - 0.6 * cell); meter.target *= 1 - 0.35 * cell; }
    look.flash = FLASH_EV * fl; };
  const unweather = () => { if (!wx.on) return; wx.on = false; sky.sun.intensity = wx.sun; scene.environmentIntensity = wx.env; scene.backgroundIntensity = wx.bg; meter.target = wx.target; (scene.fog as THREE.FogExp2 | null)?.color.copy(wx.fog); };
  function update(dtReal: number) {
    unweather();
    powers.update(dtReal); f1?.update(dtReal); look.hold = 1 - powers.scale; const dt = dtReal * powers.scale * (f1 ? f1.scale : 1);
    if ((window as any).__ready) camp?.startRest(); fitFieldCamera(camera); if (ch8) { camera.fov *= 0.6; camera.updateProjectionMatrix(); }   // watching from the dark: a long lens keeps Ama at 14 m and still fills the frame
    camp?.update(dt); tribeH?.tribe?.update(dt, camera, terrain); water?.update(dt); if (water) water.air.value = THREE.MathUtils.smoothstep(camera.position.y - terrain.heightAt(camera.position.x, camera.position.z), 18, 70); windTick(dt);
    if (echo) { echoK += ((echoOn ? 1 : 0) - echoK) * Math.min(1, dtReal * 2.5); echo.strength = echoK; echo.update(dt); }
    if (day) { day.update(dt); syncSky(); meter.target = day.meterTarget; if (!q.has('shot')) hudClock(day.clock); }
    else if (dome) { dome.u.uGain.value = fixedLook.gain * skyK; dome.u.uDeck.value = fixedLook.deck; }
    // sprint: full stick (or Shift) held past 1 s ramps from a run (3.6 m/s) to a hard run (6.5 m/s) over 1.5 s, so the
    // first ch1 site (~450 m) is about a minute away, not five; the view widens up to 4 deg
    sprintT = ctl.run && !fly ? sprintT + dtReal : 0; const sprint = Math.min(1, Math.max(0, (sprintT - 1) / 1.5));
    sprintK += (sprint - sprintK) * Math.min(1, dtReal * 4); if (sprintK > 0.002) { camera.fov += 4 * sprintK; camera.updateProjectionMatrix(); }   // fitFieldCamera reset fov this frame
    const mv = ch6 ? { x: 0, y: 0, z: 0 } : ctl.move(dtReal, fly ? 40 : ctl.run ? 3.64 + 2.86 * sprint : 1.4); if (Math.abs(mv.x) + Math.abs(mv.y) < 1e-5) sprintT = 0;   // standing still ends the sprint
    const f = new THREE.Vector3(-Math.sin(ctl.yaw), 0, -Math.cos(ctl.yaw)), r = new THREE.Vector3(-f.z, 0, f.x);
    // wading: water slows you; past chest depth (1.1 m) the river stops you (no swimming yet)
    const wet = (x: number, z: number) => Math.max(0, terrain.waterAt(x, z) - terrain.heightAt(x, z));
    const dep0 = fly ? 0 : wet(pos.x, pos.z), slow = 1 / (1 + dep0 * 2.5);
    const nx = pos.x + (f.x * mv.y + r.x * mv.x) * slow, nz = pos.z + (f.z * mv.y + r.z * mv.x) * slow;
    if (fly || wet(nx, nz) < 1.1 || wet(nx, nz) < dep0) { pos.x = nx; pos.z = nz; }
    if (ch8) ch8.clamp(pos);
    if (fire) { if (!fireFilm && (window as any).__ready) { fireFilm = true; fire.loadFilm(url('fx/')); }
      if (ch2 && ch2.state === 'caught' && fire.level === 0) fire.set(1, 2.5);   // the caught ember lights the hearth
      fire.update(dt, look.exposureEv, camera, renderer.domElement.height * camera.projectionMatrix.elements[5] / 2, sky.ev); }
    ch1?.update(pos, dt, dtReal); ch2?.update(dt, dtReal); ch4?.update(dt, dtReal); ch5?.update(dt, dtReal); ch3?.update(dt, dtReal); e4?.update(dt, dtReal); if (e5) { e5.update(dt, dtReal); pos.x = e5.eye.x; pos.z = e5.eye.z; }
    weather();
    ch8?.update(dt, dtReal); ch7?.update(dt, dtReal); if (ch7 && ch7.lookT > 0 && ch7.lookAt) { const L = ch7.lookAt, want = Math.atan2(-(L.x - pos.x), -(L.z - pos.z)), d = Math.atan2(Math.sin(want - ctl.yaw), Math.cos(want - ctl.yaw)); ctl.yaw += d * Math.min(1, dtReal * 3.2); }
    if (ch5 && ch5.lookT > 0 && ch5.lookAt) { const L = ch5.lookAt, want = Math.atan2(-(L.x - pos.x), -(L.z - pos.z)), d = Math.atan2(Math.sin(want - ctl.yaw), Math.cos(want - ctl.yaw));
      ctl.yaw += d * Math.min(1, dtReal * 3.2); ctl.pitch += (-Math.atan2(pos.y - L.y, Math.hypot(L.x - pos.x, L.z - pos.z)) * 0.7 - ctl.pitch) * Math.min(1, dtReal * 3); }   // turn toward the new cut
    (window as any).__frames = ((window as any).__frames ?? 0) + 1;
    const lim = terrain.half - 30; pos.x = THREE.MathUtils.clamp(pos.x, -lim, lim); pos.z = THREE.MathUtils.clamp(pos.z, -lim, lim);
    const g = terrain.heightAt(pos.x, pos.z) + eye; pos.y = fly ? Math.max(g, pos.y + mv.z) : g;
    if (ch6) { ch6.update(dt, dtReal); pos.copy(ch6.frame(camera)); } else { camera.position.copy(pos); camera.rotation.set(ctl.pitch, ctl.yaw, 0, 'YXZ'); }   // First Fires flies its own strategy camera
    // Ripple flies its own camera; the world streams (terrain LOD, grass, trees) around it. Once a future is kept the
    // player stands in that new camp, facing its fire
    if (ch3 && ch3Drive) { if (ch3.drive(camera, dtReal)) { pos.x = camera.position.x; pos.z = camera.position.z; }
      else { ch3Drive = false; const S = ch3.sites[ch3.site ?? 'plain'], st = ch3.standPoint(new THREE.Vector2(camera.position.x, camera.position.z));
        pos.set(st.x, 0, st.y); pos.y = terrain.heightAt(pos.x, pos.z) + eye;   // on foot where the orbit was, 14 m out, facing the fire
        ctl.yaw = Math.atan2(-(S.x - pos.x), -(S.z - pos.z)); ctl.pitch = -0.12; camera.position.copy(pos); camera.rotation.set(ctl.pitch, ctl.yaw, 0, 'YXZ'); } }
    e5?.place(camera); f1?.place(camera); shake(camera, dtReal);
    if (!fly) sound.update(dtReal, camera, ch3Drive ? still : e5 ? e5.still : pos, day ? day.hour : null, powers.holding, echoOn);   // no footsteps while Ripple flies the camera
    terrain.update(pos); scatter?.update(pos); grass?.update(pos); litter?.update(pos); reeds?.update(pos); scatter?.light(sky);
    const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
    if (shadows) { if ((reg += dt) > 1) { reg = 0; shadows.register(scene); } camera.updateMatrixWorld(); shadows.update(); }
    else aimSun(sky, pos.clone().addScaledVector(fwd, 25), 45);
    // river mirror: trees, reeds and banks reflected (ground cover hidden in the mirror pass: it costs most and barely shows)
    // phones: the mirror pass only runs when river water lies ahead within ~100 m (it re-draws the world: ~5 M triangles
    // a frame at the camp, 45 m from a river you face away from), and leaves the camp out of the mirror
    const fwdW = new THREE.Vector3(-Math.sin(ctl.yaw), 0, -Math.cos(ctl.yaw));
    const wetAhead = !lowQ || [6, 14, 24, 36, 50, 66, 84, 100].some((d) => [-0.45, 0, 0.45].some((a) => { const c = Math.cos(a), s = Math.sin(a);
      const x = pos.x + (fwdW.x * c - fwdW.z * s) * d, z = pos.z + (fwdW.x * s + fwdW.z * c) * d; return terrain.waterAt(x, z) - terrain.heightAt(x, z) > 0.02; }));
    if (water && !wetAhead) water.refl.on.value = 0;   // no stale mirror on water that comes into view before the next pass
    if (water && !q.has('norefl') && wetAhead) { camera.updateMatrixWorld(); water.reflect(renderer, scene, camera, [grass?.mesh, litter?.mesh, ...(lowQ ? [camp?.group] : []), ...(scatter?.layers.filter((e) => !e.tree && !/shrub|fern|nettle/.test(e.L.name)).flatMap((e) => e.L.meshes.map((m) => m.im)) ?? []),
      // phones: near full-detail trees are left out of the river mirror (they were ~4 M triangles a frame in woods by the river)
      ...(lowQ ? scatter?.layers.filter((e) => e.tree).flatMap((e) => e.L.meshes.filter((m) => m.lod === 0).map((m) => m.im)) ?? [] : [])], phone ? 0.3 : 0.5); }
    meter.up = q.has('mup') ? Number(q.get('mup')) : skyLookNow().up;
    meter.update(renderer, look, scene, camera, sky.ev, dtReal, first); first = false;
  }
  return { scene, camera, update };
}
