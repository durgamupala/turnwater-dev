import * as THREE from 'three';
import { loadModel, url } from '../assets';
import { loadSky, applySky, Meter, Look, fitFieldCamera } from '../look';
import { Terrain } from '../world/terrain';
import { Water } from '../world/water';
import { farLand } from '../world/farland';
import { SunShadows } from '../world/shadows';
import { TimePowers } from '../opening/uninvent';
import { kick, shake } from '../juice';
import { audio } from '../audio/audio';
import { settings } from '../ui/settings';
import { City, type TowerSpot } from './city';
import { EngineSound } from './engineSound';
import { Forest } from './forest';

// ERA VI "JETFALL" — The Flight Nobody Flew (opening chapter, built 21 Dec).
// You fly the prototype jet your people designed (frozen era7_lightjet) low over the era I valley, now a riverside city
// (frozen e8_highward_tower instanced at two derived LODs, city.ts). Three natural markers teach the stick in seconds:
// the city's twin gate towers, the river bend flown low, the mooring mast across the river. On the way to the mast the
// lift hull moored there (frozen hw_lift_hull on hw_mooring_mast) tears free and sinks toward the city. HOLD stops the
// world (not you) on a short budget; reach the hull and choose: PUSH the jet past its limits to carry the hull over the
// river (jet lost, you eject) or BRING IT HOME (the hull goes into the river short of the city, the jet lives).
// Ends with tw:complete { id: 'e6', outcome: 'push' | 'home' }.
//   ?view=jetfall[&time=late_afternoon][&beat=0..5 start at a beat][&e6cam=x,y,z,tx,ty,tz debug camera]
// Debug/test hooks: window.__e6 { state, skip(beat), choose('push'|'home'), jet, hull }.

// the city frame: u along the river (downstream, SE), v across it (toward the river and the NE hills); C = city centre
const U = new THREE.Vector2(0.65, 0.76).normalize(), V = new THREE.Vector2(U.y, -U.x), C0 = new THREE.Vector2(800, 150);
const at = (a: number, s: number) => C0.clone().addScaledVector(U, a).addScaledVector(V, s);
const GATE = at(-300, -40), BEND = at(1000, 76), MAST = at(0, 640), START = at(-1250, -60);
const CRUISE = 74, BOOST = 135, G = 9.81;

function hash(a: number, b: number) { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); }

function citySpots(terrain: Terrain): TowerSpot[] {
  const out: TowerSpot[] = []; const yaw0 = Math.atan2(U.x, U.y);   // tower fronts square to the river
  // the twin gate: two tall towers either side of a 46 m gap, across the line of approach
  for (const sd of [-1, 1]) { const p = GATE.clone().addScaledVector(V, sd * 39); out.push({ x: p.x, z: p.y, yaw: yaw0, s: 1.1, n: 4 }); }
  for (let a = -150; a <= 380; a += 62) for (let s = -190; s <= 210; s += 58) {
    const j = hash(a, s), p = at(a + (hash(s, a) - 0.5) * 22, s + (j - 0.5) * 18);
    if (j < 0.22) continue;   // open blocks: squares and parks between towers
    let wet = false; for (const [dx, dz] of [[0, 0], [22, 0], [-22, 0], [0, 22], [0, -22], [16, 16], [-16, -16], [16, -16], [-16, 16]]) if (terrain.waterAt(p.x + dx, p.y + dz) > -Infinity) wet = true;
    if (wet) continue;
    const hs = [[0, 0], [20, 0], [-20, 0], [0, 20], [0, -20]].map(([dx, dz]) => terrain.heightAt(p.x + dx, p.y + dz)); if (Math.max(...hs) - Math.min(...hs) > 6) continue;
    const core = Math.exp(-((a - 120) ** 2) / (2 * 200 ** 2) - (s ** 2) / (2 * 170 ** 2));   // taller toward the centre
    out.push({ x: p.x, z: p.y, yaw: yaw0 + (hash(a + 3, s) < 0.5 ? 0 : Math.PI / 2), s: 1 + hash(a, s + 7) * 0.12, n: Math.max(1, Math.min(6, Math.round(1 + core * 4.2 + (hash(a + 9, s) - 0.5) * 2.2))) });
  }
  return out;
}

export async function makeJetfall(renderer: THREE.WebGLRenderer, look: Look) {
  const q = new URLSearchParams(location.search); const shot = q.has('shot');
  const phone = matchMedia('(pointer: coarse)').matches;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(54.4, innerWidth / innerHeight, 0.5, 40000);
  const sky = await loadSky(renderer, url(''), q.get('time') ?? 'late_afternoon', new THREE.Color(0.11, 0.108, 0.057));
  applySky(scene, sky);
  // light direction: every captured sky has its sun in the north-west (az 36), straight behind a flight down this valley
  // (flat, front-lit city, the palest part of the sky ahead). The sky, its light probe and the sun turn together about
  // the vertical so the low sun stands ahead and to the right of the opening line: warm sky ahead, towers side-lit.
  { const h0 = Math.atan2(sky.sunDir.x, sky.sunDir.z), f = Math.atan2(-U.x, -U.y) + Math.PI;   // f = azimuth of the flight line (three yaw sense)
    const want = Math.atan2(U.x, U.y) - THREE.MathUtils.degToRad(Number(q.get('e6sun') ?? 40)); void f;
    const th = want - h0; scene.backgroundRotation.set(0, th, 0); scene.environmentRotation.set(0, th, 0); sky.sunDir.applyAxisAngle(new THREE.Vector3(0, 1, 0), th); }
  scene.fog = new THREE.FogExp2(sky.horizon.clone(), 1 / 9000);
  const terrain = await Terrain.load('valley');
  // seen from 20 m up and more, the walker's 1 m ground mesh is wasted: each detail ring one step coarser (phones two)
  { const f = terrain.LEVELS[0] / 0.25; terrain.LEVELS = (phone ? [1, 4, 8, 16, 16] : [1, 2, 4, 8, 16]).map((l) => l * f); } scene.add(terrain.group); if (q.get('e6far') !== '0') { const far = farLand(terrain); const P = far.geometry.attributes.position as THREE.BufferAttribute, H = terrain.half - 60;
    // inside the region the coarse far land is only needed at its edge: low over the valley its 300 m facets cut up
    // through the concave valley floor (a flat pale slab in the meadow), so inside it drops well under the terrain
    for (let i = 0; i < P.count; i++) if (Math.abs(P.getX(i)) < H && Math.abs(P.getZ(i)) < H) P.setY(i, P.getY(i) - 400);
    P.needsUpdate = true; far.geometry.computeVertexNormals(); scene.add(far); }
  let water: Water | null = null; try { water = await Water.load(terrain, url('regions/valley/')); scene.add(water.group);
    const d = sky.data, sinEl = Math.sin(THREE.MathUtils.degToRad(Math.max(0, d.sun_elevation_deg)));
    water.bank.value.setRGB(...([0, 1, 2].map((c) => [0.07, 0.085, 0.04][c] * (d.sun_irradiance_rgb[c] * sinEl * 0.5 + d.sky_irradiance_rgb[c]) / Math.PI) as [number, number, number])); } catch { /* the valley reads without rivers */ }
  const groundAt = (x: number, z: number) => Math.max(terrain.heightAt(x, z), terrain.waterAt(x, z));

  // ---- the city
  const city = await City.load(terrain, citySpots(terrain), phone); scene.add(city.group);
  const forest = q.get('e6trees') === '0' ? null : await Forest.load(renderer, terrain, (x, z) => Math.hypot(x - MAST.x, z - MAST.y) < 60 || city.towers.some((t) => Math.hypot(x - t.x, z - t.z) < t.r + 8), phone);
  if (forest) { scene.add(forest.group); forest.light(sky); }

  const shadows = new SunShadows(scene, camera, sky, { far: phone ? 260 : 420, cascades: phone ? 2 : 3, size: phone ? 1024 : 2048 }); 
  // ---- the prototype: nose along the model's +x, so the wrapper turns it to three's forward (-z), centred on its bounds
  const jetM = await loadModel('era7_lightjet'); const jet = new THREE.Group(); const jetIn = jetM.root;
  const jc = jetM.box.getCenter(new THREE.Vector3());
  jetIn.position.set(-jc.x, -jc.y, -jc.z); const jetTurn = new THREE.Group(); jetTurn.rotation.y = Math.PI / 2; jetTurn.add(jetIn); jet.add(jetTurn); scene.add(jet);
  for (const [k, o] of Object.entries(jetM.movers)) if (/wheel/.test(k)) o.visible = false;   // gear up in flight
  jetIn.traverse((o) => { if (/wheel/.test(o.name)) o.visible = false; });
  const tailZ = (jetM.box.max.x - jetM.box.min.x) / 2;   // the tail, metres behind the centre (wrapper space +z)
  // exhaust glow: a soft additive sprite at the tail (display colour, so exposure never blows it out)
  const glowTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d')!; const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.25, 'rgba(255,200,140,0.55)'); r.addColorStop(1, 'rgba(255,120,40,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const glowMat = new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false });
  // two engines on the rear fuselage (nacelle exits measured on the frozen mesh: model x 1.7, z -6.7 +- 1.12, y 1.9)
  const glows = [-1, 1].map((sd) => { const g = new THREE.Sprite(glowMat); g.position.set(sd * 1.12 + (jc.z + 6.7) * 0, 1.9 - jc.y, (jc.x - 1.55)); jet.add(g); return g; }); void tailZ;

  // overheating engines (push ending): soft dark puffs streaming from both nacelles, growing and thinning as they trail
  const puffTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d')!; const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,255,255,0.9)'); r.addColorStop(0.5, 'rgba(255,255,255,0.45)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const puffs = Array.from({ length: 48 }, () => { const m = new THREE.SpriteMaterial({ map: puffTex, transparent: true, depthWrite: false, opacity: 0 }); const sp = new THREE.Sprite(m); sp.visible = false; scene.add(sp); return { sp, m, age: 99, v: new THREE.Vector3() }; });
  let puffI = 0, puffT = 0;
  function smoke(dt: number, rate: number) {
    const k = Math.pow(2, -look.exposureEv);
    if (rate > 0 && (puffT += dt) > 1 / rate) { puffT = 0; for (const g of glows) { const p = puffs[puffI++ % puffs.length]; p.age = 0; g.getWorldPosition(p.sp.position); p.v.copy(vel).multiplyScalar(0.25).add(new THREE.Vector3((Math.random() - 0.5) * 2, 1 + Math.random(), (Math.random() - 0.5) * 2)); p.sp.visible = true; } }
    for (const p of puffs) { if (p.age > 2.6) { p.sp.visible = false; continue; } p.age += dt; p.sp.position.addScaledVector(p.v, dt); p.sp.scale.setScalar(1.2 + p.age * 3.2);
      p.m.opacity = Math.max(0, 0.75 * (1 - p.age / 2.6)); p.m.color.setRGB(0.05 * k, 0.048 * k, 0.045 * k); }
  }
  // ---- the mooring mast and its lift hull, streamed after the first frame (they matter a minute in)
  const hullG = new THREE.Group(); scene.add(hullG); const mastG = new THREE.Group(); scene.add(mastG);
  const mastBase = new THREE.Vector3(MAST.x, Math.min(...[[0, 0], [-3.7, -3.7], [3.7, -3.7], [-3.7, 3.7], [3.7, 3.7]].map(([dx, dz]) => terrain.heightAt(MAST.x + dx, MAST.y + dz))) - 0.2, MAST.y);   // lowest leg on the ground, none floating
  const mastHead = mastBase.clone().add(new THREE.Vector3(0, 28.5, 0));
  const awayDir = new THREE.Vector3(-V.x, 0, -V.y);   // the moored hull streams downhill, toward the river and the city: the way it will fall
  const HULL_L = 57, HULL_H = 32;
  const hullHome = mastHead.clone().addScaledVector(awayDir, HULL_L / 2 + 1); hullHome.y = mastHead.y - 2;
  hullG.position.copy(hullHome); hullG.rotation.y = Math.atan2(-awayDir.z, awayDir.x);   // hull long axis (model x) along awayDir
  let hullReady = false, hullFailed = false; const cable = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 1, 6), new THREE.MeshStandardMaterial({ color: 0x222222, roughness: 0.5, metalness: 0.7 })); scene.add(cable);
  const streamIn = (async () => {
    if (!shot && !q.has('beat')) await new Promise<void>((r) => { const f = () => ((window as any).__ready ? r() : setTimeout(f, 200)); f(); });
    try { const m = await loadModel('hw_mooring_mast'); const c = m.box.getCenter(new THREE.Vector3()); m.root.position.set(-c.x, -m.box.min.y, -c.z); mastG.add(m.root); mastG.position.copy(mastBase); shadows.register(mastG); } catch { /* sky without a mast */ }
    try { const m = await loadModel('hw_lift_hull'); const c = m.box.getCenter(new THREE.Vector3()); m.root.position.set(-c.x, -c.y, -c.z); hullG.add(m.root); hullReady = true; shadows.register(hullG); } catch { hullFailed = true; /* no hull: the chapter still plays to its end */ }
  })();
  if (shot || q.has('beat')) await streamIn;

  // ---- light
  shadows.register(scene);
  const meter = new Meter(); meter.cap = 0.5; meter.target = Number(q.get('mt') ?? 0.36); let first = true;

  // ---- flight state
  const camPos = new THREE.Vector3(), camLook = new THREE.Vector3(); let camInit = false, introK = shot || q.has('beat') ? 1 : 0;
  const pos = new THREE.Vector3(START.x, 0, START.y); pos.y = groundAt(pos.x, pos.z) + 75;
  let yaw = Math.atan2(-(GATE.x - START.x), -(GATE.y - START.y)), pitch = 0, bank = 0, speed = CRUISE, spool = 0.55;
  const vel = new THREE.Vector3(); const fwd = () => new THREE.Vector3(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch));
  let auto: null | ((dt: number) => void) = null;   // scripted flight (endings)

  // ---- input: one floating stick anywhere off the buttons (touch or mouse drag), keys, Hold and Boost buttons
  const powers = new TimePowers(); const stick = { id: -1, x0: 0, y0: 0, x: 0, y: 0 }; const keys = new Set<string>(); let boostBtn = false;
  const ring = document.createElement('div'), knob = document.createElement('div');
  for (const [d, r] of [[ring, 58], [knob, 24]] as const) Object.assign(d.style, { position: 'fixed', width: `${r * 2}px`, height: `${r * 2}px`, marginLeft: `${-r}px`, marginTop: `${-r}px`, borderRadius: '50%', border: '2px solid rgba(255,255,255,0.55)', background: 'rgba(20,30,40,0.18)', pointerEvents: 'none', display: 'none', zIndex: '4' });
  const cv = renderer.domElement; cv.style.touchAction = 'none';
  cv.addEventListener('pointerdown', (e) => { if (stick.id !== -1) return; stick.id = e.pointerId; stick.x0 = stick.x = e.clientX; stick.y0 = stick.y = e.clientY; try { cv.setPointerCapture(e.pointerId); } catch { /* */ } });
  cv.addEventListener('pointermove', (e) => { if (e.pointerId === stick.id) { stick.x = e.clientX; stick.y = e.clientY; } });
  const up = (e: PointerEvent) => { if (e.pointerId === stick.id) stick.id = -1; }; cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  addEventListener('keydown', (e) => { keys.add(e.code); if ((e.code === 'Space' || e.code === 'KeyH') && !e.repeat) powers.holding = holdLeft > 0.05 && holdOn; });
  addEventListener('keyup', (e) => { keys.delete(e.code); if (e.code === 'Space' || e.code === 'KeyH') powers.holding = false; });
  const readStick = () => { let x = 0, y = 0;
    if (keys.has('KeyA') || keys.has('ArrowLeft')) x -= 1; if (keys.has('KeyD') || keys.has('ArrowRight')) x += 1;
    if (keys.has('KeyW') || keys.has('ArrowUp')) y += 1; if (keys.has('KeyS') || keys.has('ArrowDown')) y -= 1;
    const R = 58; const on = stick.id !== -1; ring.style.display = knob.style.display = on ? 'block' : 'none';
    if (on) { let dx = stick.x - stick.x0, dy = stick.y - stick.y0; const l = Math.hypot(dx, dy); if (l > R) { dx *= R / l; dy *= R / l; }
      Object.assign(ring.style, { left: `${stick.x0}px`, top: `${stick.y0}px` }); Object.assign(knob.style, { left: `${stick.x0 + dx}px`, top: `${stick.y0 + dy}px` });
      const k = (v: number) => { const a = Math.abs(v / R); return Math.sign(v) * Math.max(0, (a - 0.08) / 0.92); }; x += k(dx); y += -k(dy); }
    if (settings().invertY) y = -y;
    return { x: THREE.MathUtils.clamp(x, -1, 1), y: THREE.MathUtils.clamp(y, -1, 1) }; };

  // ---- HUD (DOM, display colours): objective top-left, story line, pin, Hold + Boost buttons, choice
  const css = document.createElement('style'); css.textContent = `
  .e6h{position:fixed;left:calc(var(--sa-l,0px) + 16px);top:calc(var(--sa-t,0px) + 14px);color:#f4ecd8;font:600 13.5px system-ui;text-shadow:0 1px 4px #000;pointer-events:none;z-index:5;line-height:1.6;max-width:calc(100vw - 90px)}
  .e6h b{font-weight:700;letter-spacing:.14em;font-size:11.5px;color:#e9c98f}
  .e6l{position:fixed;left:8%;right:8%;top:calc(var(--sa-t,0px) + 22%);text-align:center;color:#ffe9c0;font:600 18px/1.35 system-ui;text-shadow:0 0 14px #000,0 1px 4px #000;pointer-events:none;opacity:0;transition:opacity .5s;z-index:5}
  .e6p{position:fixed;left:0;top:0;transform:translate(-50%,-100%);color:#ffe9c0;font:600 12px system-ui;letter-spacing:.12em;text-shadow:0 0 8px #000;pointer-events:none;z-index:5;white-space:nowrap;text-align:center;display:none}
  .e6p i{display:block;width:10px;height:10px;margin:4px auto 0;border:2px solid #ffe9c0;transform:rotate(45deg);box-shadow:0 0 6px #000}
  .e6b{position:fixed;bottom:calc(var(--sa-b,0px) + 24px);width:78px;height:78px;border-radius:50%;border:2px solid rgba(255,255,255,.7);color:#fff;font:600 14px system-ui;z-index:5;touch-action:none;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;letter-spacing:.06em}
  .e6hold{right:calc(var(--sa-r,0px) + 22px);background:rgba(20,30,40,.35)}
  .e6boost{right:calc(var(--sa-r,0px) + 112px);width:64px;height:64px;bottom:calc(var(--sa-b,0px) + 30px);font-size:12px;background:rgba(40,25,10,.35);border-color:rgba(255,210,150,.75);color:#ffe9c0}
  .e6left .e6hold{right:auto;left:calc(var(--sa-l,0px) + 22px)} .e6left .e6boost{right:auto;left:calc(var(--sa-l,0px) + 112px)}
  .e6b.dim{opacity:.35} .e6b.pulse{animation:e6pulse 1s infinite} @keyframes e6pulse{50%{box-shadow:0 0 0 10px rgba(255,233,192,.25);border-color:#ffe9c0}}
  .e6c{position:fixed;left:0;right:0;bottom:calc(var(--sa-b,0px) + 22px);display:flex;gap:12px;justify-content:center;padding:0 calc(var(--sa-r,0px) + 16px) 0 calc(var(--sa-l,0px) + 16px);z-index:7;opacity:0;transition:opacity .4s;pointer-events:none}
  .e6c.on{opacity:1;pointer-events:auto}
  .e6c button{flex:1;max-width:260px;min-height:84px;border-radius:16px;border:1px solid rgba(255,236,200,.25);background:rgba(14,18,24,.72);color:#f3ead8;font:600 15px system-ui;padding:10px 12px;-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px)}
  .e6c button b{display:block;font-size:15px;letter-spacing:.12em;color:#ffe9c0;margin-bottom:4px} .e6c button span{font-size:12.5px;font-weight:500;color:#d9cfbd;line-height:1.3;display:block}
  .e6c button.push b{color:#ffb98a}
  .e6q{position:fixed;left:0;right:0;bottom:calc(var(--sa-b,0px) + 122px);text-align:center;color:#fff6e4;font:700 20px system-ui;text-shadow:0 0 14px #000,0 1px 4px #000;z-index:7;opacity:0;transition:opacity .4s;pointer-events:none}
  .e6q.on{opacity:1}
  @media (orientation:landscape) and (max-height:500px){.e6l{top:calc(var(--sa-t,0px) + 16px);left:calc(var(--sa-l,0px) + 240px);right:calc(var(--sa-r,0px) + 80px);font-size:17px} .e6q{bottom:calc(var(--sa-b,0px) + 112px)}}`;
  document.head.append(css);
  const el = (tag: string, cls: string, html = '') => { const e = document.createElement(tag); e.className = cls; e.innerHTML = html; return e; };
  const hud = el('div', 'e6h'), line = el('div', 'e6l'), pin = el('div', 'e6p'), holdB = el('button', 'e6b e6hold', 'HOLD'), boostB = el('button', 'e6b e6boost', 'BOOST');
  const choice = el('div', 'e6c', '<button class="home" data-o="home"><b>BRING IT HOME</b><span>Peel away. The hull falls in the river. The jet lives.</span></button><button class="push" data-o="push"><b>PUSH IT CLEAR</b><span>Past every limit. Save the hull. Lose the jet.</span></button>');
  const ask = el('div', 'e6q', 'You can reach it.');
  if (!shot) document.body.append(hud, line, pin, holdB, boostB, choice, ask, ring, knob);
  if (settings().leftHanded) document.body.classList.add('e6left');
  let holdId = -1; holdB.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); holdId = e.pointerId; if (holdOn && holdLeft > 0.05) powers.holding = true; });
  const holdUp = (e: PointerEvent) => { if (e.pointerId === holdId) { holdId = -1; powers.holding = false; } }; addEventListener('pointerup', holdUp); addEventListener('pointercancel', holdUp);
  boostB.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); boostB.setPointerCapture?.(e.pointerId); boostBtn = true; });
  boostB.addEventListener('pointerup', () => { boostBtn = false; }); boostB.addEventListener('pointercancel', () => { boostBtn = false; });
  choice.addEventListener('pointerdown', (e) => e.stopPropagation());
  choice.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => choose((b as HTMLElement).dataset.o as 'push' | 'home')));
  addEventListener('keydown', (e) => { if (state === 'choice') { if (e.code === 'Digit1' || e.code === 'KeyB') choose('home'); if (e.code === 'Digit2' || e.code === 'KeyP') choose('push'); } });
  let lineT = 0; const beat = (t: string, s = 4) => { line.textContent = t; line.style.opacity = '1'; lineT = s; };

  // ---- the chapter's beats
  type State = 'fly' | 'break' | 'choice' | 'push' | 'home' | 'done';
  let tM2 = -1; let state: State = 'fly', mk = 0, t = 0, wt = 0, tBreak = -1, holdOn = false, holdLeft = 6, heldEver = false, endT = 0, outcome: 'push' | 'home' | '' = '';
  const HOLD_MAX = 6;
  const MARKS = [
    { name: 'TWIN TOWERS', goal: 'thread the twin towers', p: () => new THREE.Vector3(GATE.x, (city.towers[0].top + city.towers[0].y) / 2, GATE.y) },
    { name: 'RIVER BEND', goal: 'skim the river bend, low', p: () => new THREE.Vector3(BEND.x, groundAt(BEND.x, BEND.y) + 12, BEND.y) },
    { name: 'MOORING MAST', goal: 'fly by the mooring mast', p: () => mastHead.clone() },
  ];
  let hudKey = '';
  const drawHud = () => { const key = `${mk}|${state}|${Math.round(holdLeft * 4)}`; if (key === hudKey) return; hudKey = key;
    if (state === 'fly') hud.innerHTML = '<b>JETFALL \u00b7 FIRST FLIGHT</b><br>' + MARKS.map((m, i) => `${mk > i ? '\u25c6' : '\u25c7'} ${m.goal}`).join('<br>');
    else if (state === 'break') hud.innerHTML = '<b>THE LIFT HULL IS FALLING</b><br>\u25c7 reach the hull before the city does<br>\u25c7 HOLD stops it, not for long';
    else if (state === 'choice') hud.innerHTML = '<b>THE LIFT HULL</b><br>\u25c7 choose';
    else hud.innerHTML = ''; };
  const sunLit = () => Math.pow(2, -look.exposureEv);

  // hull fall: from its mooring over the river toward the riverside towers; the last lift cells slow it to a crawl over
  // the water (it never reaches the towers while you are still coming). Push carries it back to the far bank.
  const FALL_T = 15; const hullV = new THREE.Vector3(); let hullU = 0, hullRoll = 0;
  const hover = (() => { const p = at(30, 268); return new THREE.Vector3(p.x, groundAt(p.x, p.y) + HULL_H * 0.5 + 18, p.y); })();
  const riverHit = (() => { const p = at(20, 285); return new THREE.Vector3(p.x, groundAt(p.x, p.y) + HULL_H * 0.18, p.y); })();
  const farBank = (() => { const p = at(-60, 470); return new THREE.Vector3(p.x, terrain.heightAt(p.x, p.y) + HULL_H * 0.5 - 1, p.y); })();
  const hullAt = (u: number) => { const e = u * u; const p = hullHome.clone().lerp(hover, e); p.y = THREE.MathUtils.lerp(hullHome.y, hover.y, Math.pow(u, 1.6));
    p.y = Math.max(p.y, clearAt(p.x, p.z)); return p; };
  // the hull's keel never cuts the hillside: highest ground under its 57 x 31 m footprint + a margin
  function clearAt(x: number, z: number) { let g = -Infinity; for (const [a, b] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) g = Math.max(g, groundAt(x + a * 28, z + b * 16)); return g + HULL_H * 0.5 + 3; }

  function startBreak() {
    if (state !== 'fly') return; state = 'break'; tBreak = t; holdOn = true; holdLeft = HOLD_MAX; cable.visible = false;
    kick(0.55); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'e6_break', x: mastHead.x, y: mastHead.y, z: mastHead.z } }));
    audio.at('boom', mastHead.x, mastHead.y, mastHead.z, { gain: 1, ref: 200, delay: true }); audio.drop(1.2); void audio.music('spark', 0.55, 2);
    beat('The lift hull has torn its mooring. It is coming down on the city.', 4.5); holdB.classList.add('pulse');
  }
  function choose(o: 'push' | 'home') {
    if (state !== 'choice') return; outcome = o; state = o; endT = 0; choice.classList.remove('on'); ask.classList.remove('on'); powers.holding = false; holdOn = false;
    holdB.style.display = boostB.style.display = 'none'; audio.ui('confirm');
    if (o === 'push') beat('Nose to the hull. Everything the engines have.', 3.5); else beat('Peel away. Let it fall short.', 3);
  }
  const skip = (b: number) => {   // test hook: jump to a beat (0 gate, 1 bend, 2 mast approach, 3 break, 4 choice)
    const put = (p: THREE.Vector2, toward: THREE.Vector2, alt: number) => { pos.set(p.x, 0, p.y); pos.y = groundAt(p.x, p.y) + alt; yaw = Math.atan2(-(toward.x - p.x), -(toward.y - p.y)); pitch = 0; bank = 0; };
    if (b >= 1) mk = Math.max(mk, 1); if (b >= 2) mk = Math.max(mk, 2);
    if (b === 0) put(at(-700, -45), GATE, 60); else if (b === 1) put(at(500, 60), BEND, 50); else if (b === 2) put(at(900, 560), MAST, 80);
    else if (b >= 3) { put(at(560, 640), MAST, 85); startBreak(); if (b >= 4) { wt = tBreak + FALL_T * 0.5; const h = hullAt(0.55); pos.set(h.x + 120, h.y + 10, h.z + 60); } }
    camInit = false; introK = 1; };
  (window as any).__e6 = { get state() { return state; }, get t() { return t; }, get endT() { return endT; }, get mk() { return mk; }, get outcome() { return outcome; }, skip, choose, jet, hullG, pos, powers, set bot(v: boolean) { bot = v; }, set freeze(v: boolean) { freeze = v; }, set camAt(v: number[] | null) { camAt = v; }, set bank(v: number) { bank = v; }, set yaw(v: number) { yaw = v; }, groundAt, get holdLeft() { return holdLeft; } };
  if (q.has('beat')) skip(Number(q.get('beat')));

  // ---- camera: chase behind and above, lagging the turn; portrait sits closer (the wide vertical lens shrinks the jet)
  const dbgCam = q.get('e6cam')?.split(',').map(Number);
  const sound = new EngineSound(); void audio.music('theme', 0.5, 3); audio.preload(['sfx/boom', 'sfx/splash', 'sfx/power_hold', 'sfx/power_release', 'music/spark']);

  function fly(dt: number, input: { x: number; y: number }, boosting: boolean) {
    // handling of this design: a canard delta that rolls quick and turns flat and tight (yaw from bank, 1.7x a
    // coordinated turn), auto-levels when you let go; auto throttle; the nose eases back to level flight
    const bankT = input.x * 1.15; bank += (bankT - bank) * Math.min(1, dt * (Math.abs(bankT) > Math.abs(bank) ? 3.2 : 2.2));
    const pT = input.y * 0.55; pitch += (pT - pitch) * Math.min(1, dt * (input.y ? 1.6 : 0.9));
    const vT = boosting ? BOOST : CRUISE; speed += (vT - speed) * Math.min(1, dt * (boosting ? 0.9 : 0.5)); spool += ((boosting ? 1 : 0.55) - spool) * Math.min(1, dt * 2);
    let yr = -G * Math.tan(bank) / Math.max(40, speed) * 1.7;
    // stay over the region: past 1.5 km from the centre the jet is turned gently home
    const r = Math.max(Math.abs(pos.x), Math.abs(pos.z)); if (r > 1650) { const want = Math.atan2(pos.x, pos.z); let d = want - yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); yr += d * Math.min(1, (r - 1650) / 250) * 0.9; }
    yaw += yr * dt;
    // terrain: look ahead along the path and climb over what is coming; never below 18 m
    const f = fwd(); let need = -Infinity;
    for (const k of [0, 0.6, 1.2, 2.0]) { const x = pos.x + f.x * speed * k, z = pos.z + f.z * speed * k; need = Math.max(need, groundAt(x, z) + 22 - f.y * speed * k); }
    if (pos.y < need + 25) pitch = Math.max(pitch, Math.min(0.5, (need + 25 - pos.y) / 60));
    const ceil = 620; if (pos.y > ceil) pitch = Math.min(pitch, -(pos.y - ceil) / 200);
    vel.copy(fwd()).multiplyScalar(speed); pos.addScaledVector(vel, dt);
    const floor = groundAt(pos.x, pos.z) + 18; if (pos.y < floor) { pos.y = floor; pitch = Math.max(pitch, 0.1); }
    if (city.pushOut(pos)) kick(0.15);
  }
  function placeJet(dt: number) {
    jet.position.copy(pos); jet.rotation.set(pitch, yaw, -bank, 'YXZ');
    const k = sunLit(); const b = Math.max(0, spool - 0.5) * 2 + (state === 'push' ? Math.min(1.5, endT * 0.25) : 0); glowMat.color.setRGB(1.0 * b * k * 2, 0.62 * b * k * 2, 0.36 * b * k * 2);
    for (const g of glows) { g.scale.setScalar(0.5 + Math.min(b, 1.6) * 0.35); g.visible = b > 0.02; } void dt;
  }
  function placeCamera(dt: number) {
    const portrait = innerHeight > innerWidth; const back = portrait ? 17 : 26, upm = portrait ? 4.2 : 6;
    const flat = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw));
    const want = pos.clone().addScaledVector(flat, -back).addScaledVector(fwd(), -4).add(new THREE.Vector3(0, upm, 0));
    const lookAt = pos.clone().addScaledVector(fwd(), 40).add(new THREE.Vector3(0, portrait ? 1 : 2.5, 0));
    if (!camInit) { camPos.copy(want); camLook.copy(lookAt); camInit = true; }
    const k = 1 - Math.exp(-dt * 5); camPos.lerp(want, k); camLook.lerp(lookAt, 1 - Math.exp(-dt * 8));
    // the chase never drops into the ground on a hard climb next to a hill
    camPos.y = Math.max(camPos.y, groundAt(camPos.x, camPos.z) + 4); city.pushOut(camPos);   // never inside a tower when the jet slides along one
    camera.position.copy(camPos);
    if (introK < 1) {   // opening: from beside the nose, swinging round behind the jet (wall-clock 4 s)
      introK = Math.min(1, introK + dt / 4); const e = introK * introK * (3 - 2 * introK);
      const side = pos.clone().addScaledVector(new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw)), 26).addScaledVector(flat, 22).add(new THREE.Vector3(0, 3, 0));
      camera.position.lerpVectors(side, camPos, e); camera.lookAt(pos.clone().lerp(camLook, e));
    } else camera.lookAt(camLook);
    camera.rotateZ(-bank * 0.22);
    fitFieldCamera(camera); camera.fov += (speed - CRUISE) / (BOOST - CRUISE) * 6; camera.updateProjectionMatrix();
    if (dbgCam) { camera.position.set(dbgCam[0], dbgCam[1], dbgCam[2]); camera.lookAt(dbgCam[3], dbgCam[4], dbgCam[5]); }
  }
  // the pin: world point -> screen, clamped to the edges with an arrow when off screen
  function drawPin(p: THREE.Vector3 | null, name: string) {
    if (!p || shot) { pin.style.display = 'none'; return; }
    const d = p.distanceTo(pos); const s = p.clone().project(camera); const behind = s.z > 1;
    let x = behind ? -s.x : s.x, y = behind ? -0.3 : s.y; const edge = behind || Math.abs(x) > 0.86 || Math.abs(y) > 0.8;
    if (behind && Math.abs(x) < 0.3) x = Math.sign(x || 1) * 0.86;
    x = THREE.MathUtils.clamp(x, -0.86, 0.86); y = THREE.MathUtils.clamp(y, -0.7, 0.72);
    const px = THREE.MathUtils.clamp((x * 0.5 + 0.5) * innerWidth, 70, innerWidth - 70); let py = (-y * 0.5 + 0.5) * innerHeight;
    // a target dead ahead sits behind the jet: lift the label clear of the jet's tail
    const js = pos.clone().project(camera), jx = (js.x * 0.5 + 0.5) * innerWidth, jy = (-js.y * 0.5 + 0.5) * innerHeight;
    if (!edge && Math.abs(px - jx) < 80 && py > jy - 60 && py < jy + 12) py = jy - 60;
    pin.style.display = 'block'; pin.style.left = `${px}px`; pin.style.top = `${py}px`;
    pin.innerHTML = `${edge && x < 0 ? '\u2039 ' : ''}${name}${edge && x > 0 ? ' \u203a' : ''}<br><span style="font-size:11px;opacity:.8">${Math.max(0, Math.round(d / 10) * 10)} m</span>${edge ? '' : '<i></i>'}`;
  }

  let finished = false, homeCam: THREE.Vector3 | null = null;
  function finish() { if (finished) return; finished = true; state = 'done'; sound.stop();
    const lines = outcome === 'push' ? ['The engines tore themselves apart.', 'You were thrown clear over the river.', 'The hull came down whole on the far bank.']
      : ['The hull went into the river, short of the city.', 'Its crew swam out.', 'You brought the prototype home.'];
    if (shot) { dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e6', outcome } })); return; }
    dispatchEvent(new CustomEvent('tw:fade', { detail: { lines, ms: 1400 } }));
    addEventListener('tw:faded', () => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e6', outcome } })), { once: true });
    (window as any).__e6done = outcome; }

  terrain.update(pos); city.update(pos);
  if (q.has('e6lite')) { city.group.visible = false; if (forest) forest.group.visible = false; }   // logic tests in software GL
  (window as any).__viewReady = 'jetfall'; (window as any).__scene = scene;
  // test pilot (?e6bot or __e6.bot = true): flies at the current pin like a player would, holds when the hull falls
  let bot = q.has('e6bot');
  function botInput() { const tg = state === 'break' ? hullG.position.clone() : MARKS[Math.min(mk, 2)].p(); if (state === 'fly' && mk === 1) tg.y = groundAt(tg.x, tg.z) + 30;
    let d = Math.atan2(-(tg.x - pos.x), -(tg.z - pos.z)) - yaw; d = Math.atan2(Math.sin(d), Math.cos(d));
    if (state === 'break' && holdLeft > 1 && pos.distanceTo(tg) > 350) powers.holding = true; else if (state === 'break') powers.holding = false;
    return { x: THREE.MathUtils.clamp(-d * 2.2, -1, 1), y: THREE.MathUtils.clamp((tg.y - pos.y) / 50, -1, 1) }; }
  let freeze = false, camAt: number[] | null = null; let pinOn = true; const dtFix = Number(q.get('e6dt') ?? 0);
  function update(dtReal: number) {
    const dtR = freeze ? 0 : dtFix || Math.min(dtReal, 0.05); t += dtR;
    // Hold: a short budget that refills slowly; only once the hull has broken loose (before that nothing needs stopping)
    if (powers.holding) { holdLeft = Math.max(0, holdLeft - dtR); heldEver = true; if (holdLeft <= 0) powers.holding = false; } else holdLeft = Math.min(HOLD_MAX, holdLeft + dtR * 0.2);
    powers.update(dtR); look.hold = 1 - powers.scale; const dtW = dtR * powers.scale; wt += dtW;
    holdB.classList.toggle('dim', !holdOn || holdLeft < 0.05); if (heldEver) holdB.classList.remove('pulse');
    const frac = holdLeft / HOLD_MAX; holdB.style.background = holdOn ? `conic-gradient(rgba(255,233,192,.55) ${frac * 360}deg, rgba(20,30,40,.35) 0)` : 'rgba(20,30,40,.35)';

    const input = state === 'fly' || state === 'break' ? (bot ? botInput() : readStick()) : { x: 0, y: 0 }; if (state !== 'fly' && state !== 'break') ring.style.display = knob.style.display = 'none';
    const boosting = (state === 'fly' || state === 'break') && (boostBtn || keys.has('ShiftLeft') || keys.has('ShiftRight'));
    if (auto) auto(dtR); else fly(dtR, input, boosting);

    // markers
    if (state === 'fly' && mk < 2) { const m = MARKS[mk].p(); const dh = Math.hypot(m.x - pos.x, m.z - pos.z);
      const passed = mk === 0 ? dh < 38 && pos.y < city.towers[0].top + 30 : dh < 140 && pos.y - groundAt(pos.x, pos.z) < 80;
      if (passed) { mk++; kick(0.3); audio.ui('confirm'); beat(mk === 1 ? 'Clean through. The city saw that. Now down the river, low.' : 'She loves it low. Bring her round to the mooring mast, across the river.', 4); } }
    if (state === 'fly' && mk === 2 && (hullReady || hullFailed)) { tM2 = tM2 < 0 ? t : tM2; const toM = mastHead.clone().sub(pos).setY(0); const d = toM.length(); toM.normalize();
      if ((d < 620 && toM.dot(new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw))) > 0.55) || d < 300 || t - tM2 > 30) startBreak(); }   // the mooring snaps as you come at it, the hull ahead
    if (state === 'fly' && t > 1.2 && t < 1.3 + dtR && mk === 0) beat('Nobody on Earth ever flew this shape. Your people drew it.', 4.5);
    if (state === 'fly' && t > 7 && t < 7 + dtR + 0.01 && mk === 0) beat(phone ? 'Lean your thumb and she banks and turns. Thread the twin towers.' : 'W A S D to fly, Shift to boost. Thread the twin towers.', 4.5);

    // the hull: bob at the mooring, then the fall (world time: Hold stops it)
    if (hullReady) {
      if (state === 'fly') { hullG.position.copy(hullHome).add(new THREE.Vector3(0, Math.sin(wt * 0.5) * 0.4, 0)); hullG.rotation.z = Math.sin(wt * 0.37) * 0.01; }
      else if (state === 'break' || state === 'choice') { const tt = wt - tBreak; hullU = Math.min(0.97, 1 - Math.exp(-tt / FALL_T * 1.6)); const p = hullAt(hullU);
        hullV.copy(p).sub(hullG.position).divideScalar(Math.max(1e-3, dtW || 1e-3)); hullG.position.copy(p); hullRoll = Math.min(0.12, hullU * 0.15); hullG.rotation.z = -hullRoll * 1.5 + Math.sin(wt * 0.7) * 0.01; hullG.rotation.x = hullRoll * 0.5; }
    }
    if (cable.visible) { const nose = hullG.position.clone().addScaledVector(awayDir, -HULL_L / 2 + 1); nose.y = mastHead.y + 1; const d = nose.clone().sub(mastHead); cable.scale.set(1, d.length(), 1); cable.position.copy(mastHead).addScaledVector(d, 0.5); cable.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); }
    if (state === 'break') {
      if (t - tBreak > 4.8 && !heldEver && lineT < 0.5) beat('HOLD stops the world. Not you. Not for long.', 3.5);
      if ((hullReady || hullFailed) && pos.distanceTo(hullG.position) < 150) { state = 'choice'; ask.classList.add('on'); choice.classList.add('on'); beat('', 0); holdB.style.display = boostB.style.display = 'none'; powers.holding = false;
        audio.ui('click');
        // the jet slows into a held formation beside the hull while you choose (world crawls)
        const side = new THREE.Vector3().subVectors(pos, hullG.position).setY(0).normalize(); const spot = hullG.position.clone().addScaledVector(side, 85); spot.y = Math.max(hullG.position.y + 14, groundAt(spot.x, spot.z) + 22);
        auto = (dt) => { pos.lerp(spot, 1 - Math.exp(-dt * 1.2)); const tg = Math.atan2(-(hullG.position.x - pos.x), -(hullG.position.z - pos.z)) + 0.5; let d = tg - yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); yaw += d * Math.min(1, dt * 1.5); bank += (-d * 0.8 - bank) * Math.min(1, dt * 2); pitch += (0 - pitch) * Math.min(1, dt * 2); speed += (60 - speed) * Math.min(1, dt); spool += (0.4 - spool) * Math.min(1, dt); };
      }
    }
    if (state === 'choice') { powers.scale = Math.min(powers.scale, 0.08); }
    if (state === 'push' || state === 'home') endT += dtR;
    if (state === 'push') {   // drive the hull back across the river onto the far bank; the engines overheat, then the white-out
      const k = Math.min(1, endT / 7), e = k * k * (3 - 2 * k); const hp = hullAt(hullU).lerp(farBank, e); hullG.position.copy(hp); hullG.rotation.x = hullRoll * (1 - e);
      const contact = hullG.position.clone().addScaledVector(new THREE.Vector3().subVectors(hullG.position, farBank).setY(0).normalize(), HULL_L * 0.42); contact.y = hullG.position.y - 4;
      auto = (dt) => { pos.lerp(contact, 1 - Math.exp(-dt * 2.2)); const tg = Math.atan2(-(farBank.x - pos.x), -(farBank.z - pos.z)); let d = tg - yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); yaw += d * Math.min(1, dt * 2); bank += (Math.sin(endT * 9) * 0.04 * endT - bank) * Math.min(1, dt * 4); pitch += (0.05 - pitch) * Math.min(1, dt * 2); spool = Math.min(1, spool + dt); speed = 40; };
      if (endT > 2.5 && endT < 2.5 + dtR + 0.001) beat('Past the limit. Hold it there.', 2.5);
      if (endT > 4.2 && endT < 4.2 + dtR + 0.001) { audio.at('boom', pos.x, pos.y, pos.z, { gain: 0.35, ref: 30 }); kick(0.5, '#ffb070'); }   // the first engine lets go
      kick(Math.min(0.6, endT * 0.08));
      if (endT > 7.2 && !finished) { kick(1, '#fff4e0'); audio.at('boom', pos.x, pos.y, pos.z, { gain: 1, ref: 40 }); finish(); }
    }
    if (state === 'home') {   // peel off and climb; the hull sinks into the river short of the towers
      const k = Math.min(1, endT / 5.5); const hp = hullAt(hullU).lerp(riverHit, k * k); hullG.position.copy(hp); hullG.rotation.x = hullRoll + k * 0.08;
      auto = (dt) => { bank += (-0.9 - bank) * Math.min(1, dt * 2); pitch += ((pos.y - groundAt(pos.x, pos.z) > 180 ? 0.02 : 0.3) - pitch) * Math.min(1, dt * 1.5); yaw += G * Math.tan(-bank) / 90 * 1.2 * dt; speed += (110 - speed) * Math.min(1, dt); spool += (0.85 - spool) * Math.min(1, dt); vel.copy(fwd()).multiplyScalar(speed); pos.addScaledVector(vel, dt); };
      if (k >= 1 && !finished) { kick(0.6, '#e8f0ff'); audio.at('splash', hp.x, hp.y, hp.z, { gain: 1, ref: 120 }); audio.at('boom', hp.x, hp.y, hp.z, { gain: 0.8, ref: 200, delay: true }); finish(); }
    }

    placeJet(dtR); smoke(dtR, state === 'push' && endT > 1.6 ? 6 + endT * 3 : 0);
    if (state === 'choice' || state === 'push' || state === 'home') {
      // framing for the choice and its outcome: over the jet's shoulder onto the hull; on 'home' the camera stays where
      // you peeled away and watches the hull go down while the jet climbs out of frame
      const hc = hullG.position.clone(); const away = pos.clone().sub(hc).setY(0).normalize();
      if (state !== 'home' || !homeCam) { const want = pos.clone().addScaledVector(away, 30).add(new THREE.Vector3(0, 9, 0)); want.y = Math.max(want.y, groundAt(want.x, want.z) + 6);
        camPos.lerp(want, 1 - Math.exp(-dtR * 3)); if (state === 'home' && endT > 0.6) homeCam = camPos.clone(); }
      else camPos.lerp(homeCam, 1 - Math.exp(-dtR * 2));
      const lookP = hc.clone().lerp(pos, state === 'home' ? 0.1 : 0.35); camLook.lerp(lookP, 1 - Math.exp(-dtR * 4));
      camera.position.copy(camPos); camera.lookAt(camLook); fitFieldCamera(camera);
    } else placeCamera(dtR);
    shake(camera, dtR);
    if (camAt) { camera.position.set(camAt[0], camAt[1], camAt[2]); camera.lookAt(camAt[3], camAt[4], camAt[5]); fitFieldCamera(camera); if (camAt[6]) { camera.fov = camAt[6]; camera.updateProjectionMatrix(); } }

    // pins
    pinOn = !shot && (state === 'fly' || state === 'break');
    if (!pinOn) drawPin(null, ''); else if (state === 'break') drawPin(hullG.position.clone().add(new THREE.Vector3(0, HULL_H * 0.55, 0)), 'LIFT HULL'); else drawPin(MARKS[Math.min(mk, 2)].p(), MARKS[Math.min(mk, 2)].name);
    if ((lineT -= dtR) < 0) line.style.opacity = '0';
    drawHud();

    sound.update(spool, state === 'done' ? 0 : 1);
    audio.bed('highward_wind', 0.35 + spool * 0.25); audio.hold(powers.holding);
    { const e = new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ'); Object.assign(audio.listener, { x: camera.position.x, y: camera.position.y, z: camera.position.z, yaw: e.y }); }
    water?.update(dtW);
    terrain.update(new THREE.Vector3(camera.position.x, terrain.heightAt(camera.position.x, camera.position.z), camera.position.z)); city.update(camera.position); forest?.update(camera.position);
    camera.updateMatrixWorld(); shadows.update();
    meter.update(renderer, look, scene, camera, sky.ev, dtR, first); first = false;
  }
  return { scene, camera, update };
}
