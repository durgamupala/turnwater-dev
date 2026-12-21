import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { url } from '../assets';
import { loadSky, applySky, Meter, type Look } from '../look';
import { Terrain } from '../world/terrain';
import { farLand } from '../world/farland';
import { TimePowers } from '../opening/uninvent';
import { kick, shake } from '../juice';
import { audio } from '../audio/audio';
import { buildPad, flatten, TABLE_TOP } from './pad';
import { Smoke, Flame } from './plume';
import { LaunchSound } from './sound';

// Era VII "Signal", opening chapter "First Orbit": the people of Veyra's first crewed launch, seen from the hardened
// blockhouse 300 m from the pad (owner's safety rule: >= 260 m) at dusk on the era I valley floor (the real region,
// flattened under the pad). Beats (sim time t, Hold stops it):
//   0-9 s   countdown; floods on the vehicle, vapour venting, swing arms retract     (story line, launch clock)
//   9 s     ignition (T-3): flame through the table, the ground cloud rolls out both ways, light floods the valley
//   12 s    liftoff (T0); the roar reaches the blockhouse 0.9 s after the light; the long lens tracks the climb
//   24 s    cut to tracking camera 2 (long-range lens on the vehicle, telemetry)
//   30 s    max-Q: engine three fails (flicker, green-rich flame, side fire, debris). HOLD freezes time (latched);
//           a pin marks the failing engine; the camera can be dragged round the vehicle; choose ABORT or FLY ON
//   ABORT   the escape tower pulls the capsule clear, the booster breaks up, the tower drops, the main canopy opens
//   FLY ON  engine three is shut down, the other four carry it; white-out; first orbit over Veyra's dawn terminator
// Ends with tw:complete { id: 'e7', outcome: 'abort' | 'orbit' }. Debug: window.__e7 (state, skip(t), hold(), choose(o)),
// ?e7t=<s> starts at sim time s, ?e7o=abort|orbit auto-chooses at the anomaly.
const PAD = new THREE.Vector3(1000, 0, 150);
const DIR = new THREE.Vector3(0.793, 0, 0.609).normalize();   // pad -> blockhouse: looking back down it faces the dusk glow
const SIDE = new THREE.Vector3(DIR.z, 0, -DIR.x);               // right of the view from the blockhouse
const T_IGN = 9, T_LIFT = 12, T_TRACK = 24, T_ANOM = 30;
const UP = new THREE.Vector3(0, 1, 0);

type Phase = 'count' | 'climb' | 'track' | 'anomaly' | 'abort' | 'flyon' | 'orbit' | 'end';

export async function makeSignal(renderer: THREE.WebGLRenderer, look: Look) {
  const q = new URLSearchParams(location.search); const shot = q.has('shot');
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, innerWidth / innerHeight, 0.5, 40000);
  const sky = await loadSky(renderer, url(''), q.get('time') ?? 'dusk', new THREE.Color(0.045, 0.045, 0.04));
  applySky(scene, sky);
  scene.fog = new THREE.FogExp2(sky.horizon.clone().multiplyScalar(0.8), 1 / 7000);
  const fogLow = sky.horizon.clone().multiplyScalar(0.8), fogHigh = sky.horizon.clone().multiplyScalar(0.8).multiply(new THREE.Color(0.42, 0.48, 0.66));
  const terrain = await Terrain.load('valley');
  // the pad stands on the flat valley floor; the region is levelled under the apron and the blockhouse
  const padY = terrain.heightAt(PAD.x, PAD.z) - 0.35; PAD.y = padY;
  flatten(terrain, PAD.x, PAD.z, 95, 190, padY);
  const BH = PAD.clone().addScaledVector(DIR, 300); const bhY = terrain.heightAt(BH.x, BH.z) - 0.2; flatten(terrain, BH.x, BH.z, 22, 60, bhY); BH.y = bhY;
  scene.add(terrain.group, farLand(terrain));
  const texL = new THREE.TextureLoader(); const pave = texL.load(url('tex/pbr/hw_pave_d.webp')); pave.colorSpace = THREE.SRGBColorSpace; pave.wrapS = pave.wrapT = THREE.RepeatWrapping; pave.anisotropy = 8;
  const pad = buildPad(terrain, PAD, Math.atan2(DIR.x, DIR.z), pave); scene.add(pad.group, pad.group.userData.far);
  // the blockhouse: a low concrete bunker you stand on, its far wall toward the pad
  { const bh = new THREE.Mesh(new THREE.BoxGeometry(24, 5.5, 13), new THREE.MeshStandardMaterial({ color: 0x6e6a64, roughness: 0.95 }));
    bh.position.copy(BH).add(new THREE.Vector3(0, 2.75 - 0.5, 0)); bh.rotation.y = Math.atan2(DIR.x, DIR.z); bh.receiveShadow = true; scene.add(bh); }

  // ---- the launcher (era7_crew_launcher, packed to public/era7: LOD0 only, 1k textures, meshopt) ----
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url('era7/launcher.glb'));
  gltf.scene.updateMatrixWorld(true); let src: THREE.Mesh | null = null; gltf.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh && !src) src = o as THREE.Mesh; });
  const srcMesh = src as unknown as THREE.Mesh; const base = srcMesh.geometry.clone();
  // the glb is quantized (int16 normalized positions): decode to floats before baking the node's 25.8x scale in
  for (const k of ['position', 'normal'] as const) { const a = base.getAttribute(k) as THREE.BufferAttribute; if (!a) continue; const f = new Float32Array(a.count * 3);
    for (let i = 0; i < a.count; i++) { f[i * 3] = a.getX(i); f[i * 3 + 1] = a.getY(i); f[i * 3 + 2] = a.getZ(i); } base.setAttribute(k, new THREE.BufferAttribute(f, 3)); }
  base.deleteAttribute('tangent'); base.applyMatrix4(srcMesh.matrixWorld); base.translate(-3.99, 0, 3.99);
  const mat = srcMesh.material as THREE.MeshStandardMaterial;
  // wear for the close shots (vehicle frame, metres up from the base plate): panel-to-panel tint and roughness scatter,
  // a frost band on the cold oxidiser tank, soot streaks up from the engine bay, and the plume's own warm rim light
  // raking the lower body. uRim is driven per frame from the engine level.
  const rimU = { value: 0 }, frostU = { value: 1 };
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uRim = rimU; sh.uniforms.uFrost = frostU;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOP = position;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vOP; uniform float uRim, uFrost;
float e7h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
      float az = atan(vOP.x, vOP.z), yb = vOP.y;
      float seg = e7h(vec2(floor(yb / 2.4), floor(az * 1.2732)));                 // panel ring x quarter
      diffuseColor.rgb *= 0.9 + 0.13 * seg;
      float st = e7h(vec2(floor(az * 26.0), 3.0)), st2 = e7h(vec2(floor(az * 61.0), 7.0));
      float soot = 1.0 - smoothstep(0.5, 5.0 + 9.0 * st * st, yb);               // engine-bay soot, streaking up unevenly
      float grime = (1.0 - smoothstep(2.0, 24.0, yb)) * (0.5 + 0.5 * st2) * 0.18; // fainter grime runs higher
      diffuseColor.rgb *= (1.0 - 0.78 * soot) * (1.0 - grime);
      diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1.05, 0.93, 0.8), soot * 0.6);
      float fr = smoothstep(14.0, 15.5, yb) * (1.0 - smoothstep(25.5, 27.5, yb)) * uFrost;   // frost on the LOX tank
      float fn = e7h(floor(vOP.xy * 9.0 + vOP.zz * 5.0));
      diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.86, 0.9, 0.95), fr * (0.45 + 0.25 * fn));`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
      roughnessFactor = clamp(roughnessFactor * (0.8 + 0.4 * seg) + 0.35 * soot + 0.3 * fr, 0.04, 1.0);`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      { vec3 V = normalize(vViewPosition); float fres = pow(1.0 - abs(dot(normalize(vNormal), V)), 3.0);
        totalEmissiveRadiance += vec3(1.0, 0.5, 0.2) * uRim * fres * (1.0 - smoothstep(0.0, 34.0, yb)) * (0.4 + 0.6 * (1.0 - soot)); }`);
  };
  mat.customProgramCacheKey = () => 'e7launcher';
  // cut it by triangle height: base plate (stays on the table), booster, capsule, escape tower
  const part = (lo: number, hi: number) => { const ix = base.index!, P = base.attributes.position; const out: number[] = [];
    for (let i = 0; i < ix.count; i += 3) { const a = ix.getX(i), b = ix.getX(i + 1), c = ix.getX(i + 2); const y = (P.getY(a) + P.getY(b) + P.getY(c)) / 3; if (y >= lo && y < hi) out.push(a, b, c); }
    const g = base.clone(); g.setIndex(out); g.computeBoundingSphere(); g.computeBoundingBox(); const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; return m; };
  const plate = part(-1, 1.08), booster = part(1.08, 43.95), capsule = part(43.95, 46.95), tower = part(46.95, 99);
  plate.position.y = TABLE_TOP; pad.group.add(plate);
  const rocket = new THREE.Group(); rocket.add(booster); scene.add(rocket);
  const capG = new THREE.Group(); capG.add(capsule);
  { const hs = new THREE.Mesh(new THREE.SphereGeometry(2.6, 40, 8, 0, Math.PI * 2, Math.PI * 0.62, Math.PI * 0.38), new THREE.MeshStandardMaterial({ color: 0x2e2620, roughness: 0.7, metalness: 0.1 }));   // ablative heat shield closing the cut base
    hs.position.y = 44.43; hs.scale.set(0.85, 0.45, 0.85); hs.castShadow = true; capG.add(hs); capsule.userData.shield = hs; } const towG = new THREE.Group(); towG.add(tower); capG.add(towG); rocket.add(capG);
  const base0 = PAD.clone().add(new THREE.Vector3(0, TABLE_TOP, 0));
  // flame and light at the nozzle plane (local y ~1.1)
  const flame = new Flame(1.7); flame.group.position.y = 1.15; rocket.add(flame.group);
  const plumeL = new THREE.PointLight(0xffa35c, 0, 0, 2); plumeL.position.y = -24; rocket.add(plumeL);
  const sideFire = new Flame(0.32); sideFire.group.position.set(2.0, 6, 0.6); sideFire.group.rotation.z = 1.9; rocket.add(sideFire.group); sideFire.group.scale.setScalar(0.35);
  const escFire = new Flame(0.22); escFire.group.position.set(0, 48.3, 0); escFire.group.scale.set(0.55, 0.4, 0.55); towG.add(escFire.group);
  const smoke = new Smoke(Number(q.get('puffs') ?? 640)); scene.add(smoke.mesh);
  // sparks + debris for the failure and the break-up
  const sparkN = 90, sparkG = new THREE.BufferGeometry(), sparkP = new Float32Array(sparkN * 3), sparkV: THREE.Vector3[] = [], sparkL = new Float32Array(sparkN);
  sparkG.setAttribute('position', new THREE.BufferAttribute(sparkP, 3)); sparkG.setAttribute('life', new THREE.BufferAttribute(sparkL, 1));
  for (let i = 0; i < sparkN; i++) sparkV.push(new THREE.Vector3());
  const sparkM = new THREE.ShaderMaterial({ uniforms: { uK: { value: 1 }, uPx: { value: 3 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: 'attribute float life; varying float vL; uniform float uPx; void main(){ vL = life; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = life > 0.0 ? uPx * (0.5 + life) : 0.0; }',
    fragmentShader: 'uniform float uK; varying float vL; void main(){ vec2 d = gl_PointCoord * 2.0 - 1.0; float r = dot(d, d); if (r > 1.0 || vL <= 0.0) discard; gl_FragColor = vec4(vec3(1.0, 0.62, 0.25) * uK * exp(-r * 3.0) * vL, 1.0); }' });
  const sparks = new THREE.Points(sparkG, sparkM); sparks.frustumCulled = false; scene.add(sparks);
  const debN = 18, debris = new THREE.InstancedMesh(new THREE.BoxGeometry(0.9, 0.06, 0.6), new THREE.MeshStandardMaterial({ color: 0x3a3836, roughness: 0.5, metalness: 0.7 }), debN);
  debris.frustumCulled = false; debris.count = 0; scene.add(debris); const debS = Array.from({ length: debN }, () => ({ p: new THREE.Vector3(), v: new THREE.Vector3(), r: new THREE.Euler(), w: new THREE.Vector3() }));
  const boomL = new THREE.PointLight(0xff8a3c, 0, 0, 2); scene.add(boomL);
  // the main canopy (orange and white gores) on its risers, folded until it opens
  const chute = new THREE.Group(); { const g = new THREE.SphereGeometry(1, 32, 10, 0, Math.PI * 2, 0, Math.PI * 0.42); const col: number[] = []; const P = g.attributes.position;
    for (let i = 0; i < P.count; i++) { const a = Math.atan2(P.getZ(i), P.getX(i)); const k = Math.floor((a + Math.PI) / (Math.PI * 2) * 16) % 2; const c = k ? [0.78, 0.22, 0.05] : [0.82, 0.8, 0.76]; col.push(...c); }
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); const cm = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, side: THREE.DoubleSide });
    // nylon is thin: from under the canopy the sky shines through it (a translucency term, scaled to the dusk sky)
    const skyE = (sky.data.sky_irradiance_rgb[0] + sky.data.sky_irradiance_rgb[1] + sky.data.sky_irradiance_rgb[2]) / 3;
    cm.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
totalEmissiveRadiance += diffuseColor.rgb * ${(skyE / Math.PI * 0.55).toFixed(3)} * (gl_FrontFacing ? 0.25 : 1.0);`); };
    const can = new THREE.Mesh(g, cm);
    can.scale.set(13, 8, 13); can.position.y = 30; chute.add(can); const lp: number[] = []; const rimY = 30 + 8 * Math.cos(Math.PI * 0.42), rimR = 13 * Math.sin(Math.PI * 0.42);
    for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2; lp.push(0, 0, 0, Math.cos(a) * rimR, rimY, Math.sin(a) * rimR); }
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(lp, 3)); chute.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ color: 0x8a8678 })));
    chute.position.y = 47; chute.visible = false; capG.add(chute); }

  // ---- UI (same idiom as the prologue: top-left objective, story line, Hold button, pin) ----
  const css = document.createElement('style'); css.textContent = `
.e7{position:fixed;pointer-events:none;z-index:5;color:#f4ecd8;font:600 14px system-ui;text-shadow:0 1px 4px #000}
.e7clock{left:calc(var(--sa-l,0px) + 18px);right:calc(var(--sa-r,0px) + 118px);bottom:calc(var(--sa-b,0px) + 22px);line-height:1.1}
.e7clock b{display:block;font:700 34px ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.04em;color:#fff3dc}
.e7clock span{font-size:10.5px;letter-spacing:.28em;opacity:.75}
.e7clock i{display:block;font:500 11.5px ui-monospace,Menlo,monospace;font-style:normal;margin-top:6px;opacity:.85;letter-spacing:.06em}
.e7hud{left:calc(var(--sa-l,0px) + 16px);top:calc(var(--sa-t,0px) + 14px);line-height:1.6;max-width:62vw}
.e7line{left:6%;right:6%;top:calc(var(--sa-t,0px) + 108px);text-align:center;color:#ffe9c0;font:600 17px system-ui;line-height:1.35;text-shadow:0 0 14px #000,0 1px 4px #000;opacity:0;transition:opacity .5s}
.e7pin{left:0;top:0;transform:translate(-50%,-100%);color:#ffd2a0;font:650 11.5px system-ui;letter-spacing:.14em;text-align:center;white-space:nowrap;display:none}
.e7pin:after{content:'';display:block;margin:5px auto 0;width:2px;height:22px;background:linear-gradient(#ffd2a0,rgba(255,210,160,0))}
.e7frame{inset:calc(var(--sa-t,0px) + 166px) calc(var(--sa-r,0px) + 14px) calc(var(--sa-b,0px) + 156px) calc(var(--sa-l,0px) + 14px);display:none;
  background:linear-gradient(#fff8,#fff8) 0 0/22px 2px no-repeat,linear-gradient(#fff8,#fff8) 0 0/2px 22px no-repeat,linear-gradient(#fff8,#fff8) 100% 0/22px 2px no-repeat,linear-gradient(#fff8,#fff8) 100% 0/2px 22px no-repeat,
  linear-gradient(#fff8,#fff8) 0 100%/22px 2px no-repeat,linear-gradient(#fff8,#fff8) 0 100%/2px 22px no-repeat,linear-gradient(#fff8,#fff8) 100% 100%/22px 2px no-repeat,linear-gradient(#fff8,#fff8) 100% 100%/2px 22px no-repeat}
.e7clock .cam{color:#ffd9b0}
.e7clock .cam:before{content:'';display:inline-block;width:7px;height:7px;border-radius:50%;background:#ff4a3a;margin-right:7px;vertical-align:1px;animation:e7rec 1s steps(2) infinite}
@keyframes e7rec{50%{opacity:.15}}
.e7hold{right:calc(var(--sa-r,0px) + 24px);bottom:calc(var(--sa-b,0px) + 26px);width:78px;height:78px;border-radius:50%;border:2px solid rgba(255,255,255,.75);background:rgba(20,30,40,.4);color:#fff;font:650 15px system-ui;pointer-events:auto;touch-action:none;display:none}
.e7hold.pulse{animation:e7p 0.9s ease-in-out infinite}@keyframes e7p{50%{box-shadow:0 0 0 12px rgba(255,190,120,.25);border-color:#ffcf96}}
.e7ch{left:calc(var(--sa-l,0px) + 16px);right:calc(var(--sa-r,0px) + 16px);bottom:calc(var(--sa-b,0px) + 22px);display:none;gap:10px;justify-content:center;pointer-events:auto}
.e7ch button{flex:1;max-width:330px;min-height:64px;border-radius:16px;border:1px solid rgba(255,236,200,.22);background:rgba(12,16,22,.72);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);color:#f6eedf;text-align:left;padding:10px 16px;font:500 12.5px system-ui;line-height:1.35}
.e7ch button b{display:block;font:700 15px system-ui;letter-spacing:.14em;margin-bottom:2px;color:#ffd9a6}
@media (orientation:landscape){.e7frame{display:none!important}.e7line{left:27%;right:27%;top:calc(var(--sa-t,0px) + 18px);font-size:16.5px}}
@media (orientation:portrait){.e7ch{flex-direction:column;align-items:stretch}.e7ch button{max-width:none}}
@media (orientation:landscape){.e7ch{justify-content:space-between}.e7ch button{max-width:280px}}
`; document.head.append(css);
  const el = (cls: string, tag = 'div') => { const e = document.createElement(tag); e.className = 'e7 ' + cls; if (!shot) document.body.append(e); return e; };
  const clock = el('e7clock'), hud = el('e7hud'), line = el('e7line'), pin = el('e7pin'), frame = el('e7frame'), holdBtn = el('e7hold', 'button'), choice = el('e7ch');
  frame.innerHTML = ''; holdBtn.textContent = 'Hold';
  choice.innerHTML = '<button data-o="abort"><b>ABORT</b>The tower pulls the capsule clear. The crew lives. No orbit.</button><button data-o="orbit"><b>FLY ON</b>Four engines might still carry them up. If not, nobody survives.</button>';
  let lineT = 0; const beat = (s: string, sec = 4) => { line.textContent = s; line.style.opacity = '1'; lineT = sec; };
  const said = new Set<string>(); const once = (k: string, s: string, sec = 4) => { if (said.has(k)) return; said.add(k); beat(s, sec); };

  // ---- state ----
  const powers = new TimePowers(); const meter = new Meter(); meter.cap = Number(q.get('mcap') ?? 0.6); meter.target = Number(q.get('mt') ?? 0.24);
  let t = 0, phase: Phase = 'count', latched = false, choiceT = -1, outcome: '' | 'abort' | 'orbit' = '', localT = 0, faded = false, first = true;
  const pos = base0.clone(), vel = new THREE.Vector3(), dirV = UP.clone(); let h = 0, held = 0;
  const capPos = new THREE.Vector3(), capVel = new THREE.Vector3(), towVel = new THREE.Vector3(); let capFree = false, towFree = false;
  let trailAcc = 0; let trackHold: THREE.Vector3 | null = null; let camCut = false; const lastNoz = new THREE.Vector3(); let haveNoz = false; let anomK = 0; let boomT = -1; let orbitEnd: { group: THREE.Group; update: (dt: number, c: THREE.PerspectiveCamera, l: Look) => void } | null = null;
  const sound = new LaunchSound(); let pipAt = -1;
  const dragO = { yaw: 0, pitch: 0, on: false, x: 0, y: 0 };
  const cv = renderer.domElement;
  cv.addEventListener('pointerdown', (e) => { dragO.on = true; dragO.x = e.clientX; dragO.y = e.clientY; });
  addEventListener('pointermove', (e) => { if (!dragO.on) return; const k = 3 / Math.max(innerWidth, innerHeight); dragO.yaw -= (e.clientX - dragO.x) * k * (latched ? 2.2 : 0.6); dragO.pitch += (e.clientY - dragO.y) * k * 0.6; dragO.x = e.clientX; dragO.y = e.clientY;
    dragO.pitch = THREE.MathUtils.clamp(dragO.pitch, -0.35, 0.35); if (!latched) dragO.yaw = THREE.MathUtils.clamp(dragO.yaw, -0.5, 0.5); });
  addEventListener('pointerup', () => { dragO.on = false; });
  const doHold = () => { if (phase !== 'anomaly' || latched) return; latched = true; powers.holding = true; holdBtn.classList.remove('pulse'); holdBtn.style.display = 'none'; choiceT = 0; audio.hold(true); beat('Time held. Drag to look round the booster.', 5); };
  holdBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); doHold(); });
  addEventListener('keydown', (e) => { if (e.code === 'Space' || e.code === 'KeyH') doHold(); if (choice.style.display === 'flex' && (e.code === 'KeyA' || e.code === 'KeyF')) choose(e.code === 'KeyA' ? 'abort' : 'orbit'); });
  const choose = (o: 'abort' | 'orbit') => { if (outcome) return; if (!latched) { latched = true; } outcome = o; choice.style.display = 'none'; clock.style.visibility = ''; pin.style.display = 'none'; powers.holding = false; audio.hold(false); dragO.yaw *= 0.3;
    phase = o === 'abort' ? 'abort' : 'flyon'; localT = 0; audio.ui('confirm');
    if (o === 'abort') beat('Abort. The escape tower fires.', 3); else beat('Engine three shut down. The other four burn longer to cover it.', 4.5); };
  choice.addEventListener('pointerdown', (e) => e.stopPropagation());
  choice.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => choose(b.dataset.o as 'abort' | 'orbit')));
  const drawHud = () => { const step = outcome ? 3 : latched ? 2 : phase === 'anomaly' ? 1 : t > T_LIFT ? 1 : 0; const key = String(step); if (hud.dataset.k === key) return; hud.dataset.k = key;
    const mk = (i: number, s: string) => `${step > i ? '\u25c6' : '\u25c7'} ${s}`;
    hud.innerHTML = `FIRST CREWED LAUNCH<br>` + [mk(0, 'watch the launch'), mk(1, 'HOLD when it goes wrong'), mk(2, 'abort, or fly on')].join('<br>'); };

  // ---- flight ----
  const accel = (tl: number) => 6 + 0.6 * tl;
  const pitchAt = (tl: number) => Math.min(0.42, Math.max(0, (tl - 7) * 0.022));
  const downrange = DIR.clone().negate();
  function fly(dt: number) {
    const tl = t - T_LIFT; if (tl <= 0) return; if (boomT >= 0) { vel.multiplyScalar(Math.exp(-dt * 0.08)); vel.y -= 9.8 * dt; pos.addScaledVector(vel, dt); return; } const th = pitchAt(tl); dirV.copy(UP).multiplyScalar(Math.cos(th)).addScaledVector(downrange, Math.sin(th)).normalize();
    const sp = vel.length() + accel(tl) * dt * (phase === 'flyon' && localT < 3 ? 0.8 : 1); vel.copy(dirV).multiplyScalar(sp); pos.addScaledVector(vel, dt); h = pos.y - base0.y;
  }
  const nozzle = (out: THREE.Vector3) => out.copy(pos).addScaledVector(dirV, 1.15);
  const engineAt = (out: THREE.Vector3) => rocket.localToWorld(out.set(1.7, 5.5, 1.2));

  function emitSmoke(dt: number) {
    const lp = pad.group;
    // vapour off the cold upper stage before ignition (drifts down, lit by the floods)
    if (q.has('vent') && t < T_LIFT + 1 && Math.random() < dt * 7) { const a = Math.random() * 6.28, y = [17, 31, 40][Math.floor(Math.random() * 3)]; smoke.emit({ p: base0.clone().add(new THREE.Vector3(Math.cos(a) * 2.2, y, Math.sin(a) * 2.2)), v: new THREE.Vector3(Math.cos(a) * 1.6 + 0.5, -1.2, Math.sin(a) * 1.6), s0: 1.2, s1: 8, life: 4.5, a: 0.08, alb: 0.75, rise: -0.4, drag: 0.5 }); }
    // the ground cloud: exhaust turned out both sides by the deflector, rolling across the apron
    const ign = t - T_IGN; if (ign > 0 && h < 120) { const rate = (h < 30 ? 30 : 30 * (1 - (h - 30) / 90)) * Math.min(1, ign * 2);
      const cnt = Math.floor(rate * dt + Math.random()); for (let n = 0; n < cnt; n++) { const s = Math.random() < 0.5 ? -1 : 1; const toV = Math.random() < 0.15;
        const lpos = toV ? new THREE.Vector3((Math.random() - 0.5) * 8, 2.5, 8) : new THREE.Vector3(s * 8, 2.5, (Math.random() - 0.5) * 6);
        const lv = toV ? new THREE.Vector3((Math.random() - 0.5) * 10, Math.random() * 4, 14 + Math.random() * 14) : new THREE.Vector3(s * (26 + Math.random() * 26), Math.random() * 7, (Math.random() - 0.5) * 22);
        smoke.emit({ p: lp.localToWorld(lpos), v: lv.applyQuaternion(lp.quaternion), s0: 9, s1: 40 + Math.random() * 26, life: 11 + Math.random() * 6, a: 0.62, alb: 0.5, heat: 1.0, cool: 0.9, drag: 0.42, rise: 0.9 + Math.random() * 0.6 }); } }
    // the trail: puffs along the path behind the flame, spaced by distance climbed
    if (h > 4 && !(phase === 'abort' && localT > 0.6)) { const nz = nozzle(new THREE.Vector3()); if (!haveNoz) { lastNoz.copy(nz); haveNoz = true; }
      const step = THREE.MathUtils.clamp(1.6 + h * 0.003, 1.6, 7);   // dense: the cards overlap into one column, never a string of beads trailAcc += nz.distanceTo(lastNoz);
      while (trailAcc > step) { trailAcc -= step; const k = trailAcc / Math.max(1e-3, nz.distanceTo(lastNoz)); const p = nz.clone().lerp(lastNoz, Math.min(1, k)).addScaledVector(dirV, -(30 + Math.min(40, h * 0.01))).add(new THREE.Vector3().randomDirection().multiplyScalar(3.5));
        smoke.emit({ p, v: dirV.clone().multiplyScalar(-14).add(new THREE.Vector3().randomDirection().multiplyScalar(4.5)), s0: 13 + Math.min(18, h * 0.008), s1: Math.min(80, 36 + h * 0.016), life: 14, a: 0.45, alb: 0.6, heat: 0.9, cool: 1.3, drag: 0.8, rise: 0.25 }); }
      lastNoz.copy(nz); }
    // the failing engine: dark smoke off the side
    if (anomK > 0.05 && Math.random() < dt * 14 * anomK) { const e = engineAt(new THREE.Vector3()); smoke.emit({ p: e, v: SIDE.clone().multiplyScalar(6).add(dirV.clone().multiplyScalar(-10)).add(new THREE.Vector3().randomDirection().multiplyScalar(3)), s0: 2.5, s1: 16, life: 6, a: 0.32, alb: 0.42, heat: 0.6, cool: 2.5, drag: 0.7, rise: 0.1 }); }
  }
  function burst(at: THREE.Vector3, n: number, speed: number, debN0 = 0) {
    for (let i = 0, k = 0; i < sparkN && k < n; i++) if (sparkL[i] <= 0) { sparkP.set([at.x, at.y, at.z], i * 3); sparkV[i].randomDirection().multiplyScalar(speed * (0.4 + Math.random())).addScaledVector(vel, 0.6); sparkL[i] = 1; k++; }
    for (let i = 0; i < debN0; i++) { const d = debS[(debris.count + i) % debN]; d.p.copy(at); d.v.randomDirection().multiplyScalar(speed * 0.4 * (0.5 + Math.random())).addScaledVector(vel, 0.7); d.w.set(Math.random() * 9, Math.random() * 9, Math.random() * 9); }
    debris.count = Math.min(debN, debris.count + debN0);
  }
  function stepFx(dt: number) {
    const P = sparkG.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < sparkN; i++) if (sparkL[i] > 0) { sparkV[i].y -= 9.8 * dt; sparkV[i].multiplyScalar(Math.exp(-dt * 0.8)); sparkP[i * 3] += sparkV[i].x * dt; sparkP[i * 3 + 1] += sparkV[i].y * dt; sparkP[i * 3 + 2] += sparkV[i].z * dt; sparkL[i] -= dt * 0.7; }
    P.needsUpdate = true; (sparkG.attributes.life as THREE.BufferAttribute).needsUpdate = true;
    const m = new THREE.Matrix4(), qq = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1);
    for (let i = 0; i < debris.count; i++) { const d = debS[i]; d.v.y -= 9.8 * dt; d.p.addScaledVector(d.v, dt); d.r.x += d.w.x * dt; d.r.y += d.w.y * dt; d.r.z += d.w.z * dt; m.compose(d.p, qq.setFromEuler(d.r), one); debris.setMatrixAt(i, m); }
    debris.instanceMatrix.needsUpdate = true;
  }

  // ---- camera ----
  const eye = BH.clone().add(new THREE.Vector3(0, 5.0 + 1.65, 0)).addScaledVector(DIR, -3);
  const vfov = (land: number) => { const a = innerWidth / innerHeight; return a >= 1 ? land : Math.min(62, land * Math.pow(a, -0.66)); };
  const aim = new THREE.Vector3(); const camAim = base0.clone().add(new THREE.Vector3(0, 24, 0)); let camAimInit = false;
  const tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3();
  function placeCamera(dt: number) {
    const a = innerWidth / innerHeight; camera.aspect = a;
    if (phase === 'count' || phase === 'climb') {
      const intro = THREE.MathUtils.smoothstep(t, 0, 5.5); const dist = pos.distanceTo(eye);
      camera.fov = vfov(THREE.MathUtils.lerp(40, 22, intro) * Math.pow(300 / Math.max(300, dist), 0.35));
      camera.position.copy(eye).addScaledVector(DIR, 40 * (1 - intro)).add(new THREE.Vector3(0, 8 * (1 - intro), 0));
      aim.copy(pos).addScaledVector(dirV, (h < 1 ? 23 : 12) + (a < 1 ? 34 * (1 - a) : 0)); if (!camAimInit) { camAim.copy(aim); camAimInit = true; }
      camAim.lerp(aim, 1 - Math.exp(-dt * (t > T_LIFT ? 2.2 : 4)));
      tmp.copy(camAim).sub(camera.position); const yaw = Math.atan2(-tmp.x, -tmp.z) + dragO.yaw, pitch = Math.atan2(tmp.y, Math.hypot(tmp.x, tmp.z)) + dragO.pitch;
      camera.rotation.set(pitch, yaw, 0, 'YXZ');
    } else if (phase === 'track' || phase === 'anomaly' || phase === 'flyon' || (phase === 'abort' && localT < 2.2)) {
      const ab = phase === 'abort'; camera.fov = vfov(ab ? (a >= 1 ? 36 : 30) + (a >= 1 ? 18 : 10) * THREE.MathUtils.smoothstep(localT, 0, 1.2) : (latched ? 30 : 24) + (a >= 1 ? 4 : 0));
      if (ab) { if (localT < 0.05 || !trackHold) trackHold = camera.position.clone(); camera.position.copy(trackHold); camera.up.copy(UP);
        camera.lookAt(tmp2.copy(pos).addScaledVector(UP, (a >= 1 ? 18 : 30) + (a >= 1 ? 40 : 50) * THREE.MathUtils.smoothstep(localT, 0.2, 2.0))); }
      else { const r = latched ? 150 : 210; const ang = dragO.yaw; const off = tmp.copy(DIR).multiplyScalar(Math.cos(ang) * r).addScaledVector(SIDE, Math.sin(ang) * r + 40 * Math.cos(ang)).add(new THREE.Vector3(0, (latched ? -40 : -95) + dragO.pitch * 120, 0));
        const c = tmp2.copy(pos).addScaledVector(dirV, (latched ? 14 : 8) + (a >= 1 ? 14 : 0)); camera.position.copy(c).add(off); camera.up.copy(UP); camera.lookAt(c); }
    } else if (phase === 'abort') {
      // chase from below: the capsule against the sky, the tower's motor burning out, then the canopy
      const cu = THREE.MathUtils.smoothstep(localT, 4.6, 7.0); camera.fov = vfov(THREE.MathUtils.lerp(34, 30, cu));
      const c = capG.localToWorld(new THREE.Vector3(0, 45.5 + 16 * cu, 0));
      const want = c.clone().addScaledVector(DIR, THREE.MathUtils.lerp(62, a >= 1 ? 118 : 70, cu)).addScaledVector(SIDE, 24).add(new THREE.Vector3(0, THREE.MathUtils.lerp(4, -34, cu), 0));
      if (!camCut) { camCut = true; camera.position.copy(want); } else camera.position.lerp(want, 1 - Math.exp(-dt * 3));
      camera.up.copy(UP); camera.lookAt(c);
    }
    camera.updateProjectionMatrix();
  }

  // ---- the loop ----
  const ev0 = sky.ev; let lastHudT = -1;
  function update(dtReal: number) {
    if (phase === 'orbit' || phase === 'end') { if (orbitEnd) orbitEnd.update(dtReal, camera, look); localT += dtReal;
      if (lineT > 0 && (lineT -= dtReal) <= 0) line.style.opacity = '0';
      if (localT > 1.5) once('o1', 'First orbit. Ninety minutes round the whole of Veyra.', 4.5);
      if (localT > 6.8) once('o2', 'Below, the lights of everyone whose physics built this.', 4.5);
      if (localT > 12.5 && phase === 'orbit') { phase = 'end'; dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e7', outcome: 'orbit' } })); }
      return; }
    powers.update(dtReal); look.hold = 1 - powers.scale;
    let dt = dtReal * powers.scale; if (phase === 'anomaly' && !latched) dt *= 0.35;   // the failure plays in slow motion until you Hold
    if (outcome) localT += dt;
    t += dt;
    // phases
    if (phase === 'count' && t >= T_LIFT) { phase = 'climb'; }
    if (phase === 'climb' && t >= T_TRACK) { phase = 'track'; once('track', 'Tracking camera two. Approaching maximum pressure.', 3.5); kick(0.15); }
    if (phase === 'track' && t >= T_ANOM) { phase = 'anomaly'; anomK = 1; kick(1, '#ffc58a'); burst(engineAt(new THREE.Vector3()), 50, 30, 8); void audio.sfx('boom', { gain: 0.8 }); void audio.sfx('lightning_crack', { gain: 0.5, rate: 0.6 });
      beat('Engine three is coming apart.', 3); holdBtn.style.display = 'block'; holdBtn.classList.add('pulse'); }
    if (phase === 'anomaly' && !latched && t > T_ANOM + 1.1) once('holdcall', 'HOLD. Stop time before you decide.', 5);
    if (phase === 'anomaly' && latched) { choiceT += dtReal; if (choiceT > 1.2 && !outcome && choice.style.display !== 'flex') { choice.style.display = 'flex'; clock.style.visibility = 'hidden'; } }
    if (phase === 'anomaly' && !latched && t > T_ANOM + 3.2) doHold();   // never let the moment slip past: it holds on its own
    const auto = q.get('e7o'); if (auto && phase === 'anomaly' && latched && choiceT > 1.5 && !outcome) choose(auto === 'abort' ? 'abort' : 'orbit');
    if (phase === 'anomaly' && latched) pinPlace(); else pin.style.display = 'none';
    // story
    if (t > 0.6) once('s1', 'Your people\u2019s first crewed launch. Three aboard.', 3.6);
    if (t > 4.6) once('s2', 'Every part of this rocket comes from your people\u2019s own physics.', 4.2);
    if (dt > 0) fly(dt);
    // the vehicle
    rocket.position.copy(pos); rocket.quaternion.setFromUnitVectors(UP, dirV);
    // swing arms retract (T-8 .. T-5)
    const sw = THREE.MathUtils.smoothstep(t, 3.5, 7.5); pad.arms[0].rotation.y = sw * 1.35; pad.arms[1].rotation.y = THREE.MathUtils.smoothstep(t, 2.0, 6.0) * 1.45;
    // engine level: start-up transient from T-3, full at liftoff
    const ign = THREE.MathUtils.clamp((t - T_IGN) / 1.6, 0, 1), on = t > T_IGN ? 0.25 + 0.75 * ign * ign : 0;
    const flick = phase === 'anomaly' ? 1 : phase === 'flyon' ? Math.max(0, 1 - localT / 2.2) : 0; const sick = phase === 'anomaly' ? 0.5 : flick * 0.5;
    if (phase === 'flyon') anomK = Math.max(0, 1 - localT / 1.4);
    const engOn = phase === 'abort' && localT > 0.55 ? 0 : on;
    const emitS = Math.pow(2, -ev0);   // scene radiance per display unit at the scene's own base exposure
    const emitD = Math.pow(2, -look.exposureEv);
    flame.set(engOn * 15 * emitS * (1 - 0.35 * flick * Math.random()), (0.7 + 0.3 * ign) * (1 + Math.min(0.8, h / 3000)), t, flick, sick);
    sideFire.set(anomK * 8 * emitS, 1, t, 1, 0.3); sideFire.group.visible = anomK > 0.02 && booster.visible;
    const escOn = phase === 'abort' && localT > 0 && localT < 3.0 ? 1 : 0; escFire.set(escOn * 22 * emitS, 1, t, 0.4, 0); escFire.group.visible = escOn > 0;
    const Ipl = engOn * 9e5 * (1 + 0.12 * Math.sin(t * 53) + 0.08 * Math.sin(t * 31)) * (1 - 0.4 * flick * Math.random());
    plumeL.intensity = Ipl; rimU.value = engOn * 0.35 * emitS * (1 + 0.1 * Math.sin(t * 47)); frostU.value = 1 - THREE.MathUtils.smoothstep(t, T_LIFT, T_ANOM);
    // floods: on through the climb, then they no longer matter (and cost nothing off)
    const floodOn = phase === 'count' || phase === 'climb' ? 1 : 0; pad.setLights(emitD, floodOn, t);
    { const hi = THREE.MathUtils.smoothstep(camera.position.y - base0.y, 250, 2500); const fg = scene.fog as THREE.FogExp2; fg.color.copy(fogLow).lerp(fogHigh, hi); fg.density = THREE.MathUtils.lerp(1 / 7000, 1 / 4200, hi); }
    // smoke light
    const U = smoke.u; nozzle(U.uLP.value).addScaledVector(dirV, -9); U.uLI.value = Ipl * 0.11 + boomL.intensity * 0.04;
    if (boomL.intensity > 0) U.uLP.value.lerp(boomL.position, Math.min(1, boomL.intensity / Math.max(1, Ipl + boomL.intensity)));
    U.uAmb.value.setRGB(sky.data.sky_irradiance_rgb[0] * 0.55, sky.data.sky_irradiance_rgb[1] * 0.55, sky.data.sky_irradiance_rgb[2] * 0.55);
    U.uPad.value.copy(PAD); U.uFlood.value = 9 * floodOn; U.uEmit.value = 3.0 * emitS; U.uFogC.value.copy((scene.fog as THREE.FogExp2).color); U.uFogD.value = (scene.fog as THREE.FogExp2).density;
    if (dt > 0) emitSmoke(dt);
    // abort: capsule and tower free-fly, the booster breaks up behind them, the canopy opens
    if (phase === 'abort') {
      if (!capFree) { capFree = true; vel.multiplyScalar(0.12); scene.attach(capG); capG.getWorldPosition(capPos); capVel.copy(vel); }   // the whole stack is co-moving: shed the common speed so the break-up stays in frame
      if (localT < 2.8) capVel.addScaledVector(dirV.clone().multiplyScalar(0.92).addScaledVector(DIR, 0.38).normalize(), 95 * dt);
      capVel.y -= 9.8 * dt; if (chute.visible) { const u = THREE.MathUtils.smoothstep(localT, 5.0, 6.4); capVel.multiplyScalar(Math.exp(-dt * (0.4 + 3 * u))); chute.scale.setScalar(0.08 + 0.92 * u); chute.children[0].scale.set(13 * (0.3 + 0.7 * u), 8, 13 * (0.3 + 0.7 * u)); }
      else capVel.multiplyScalar(Math.exp(-dt * 0.15));
      capPos.addScaledVector(capVel, dt); capG.position.copy(capPos);
      capG.quaternion.slerp(new THREE.Quaternion(), 1 - Math.exp(-dt * 0.8));
      // the escape motor's exhaust trail: a bright streak of smoke that draws the capsule's path away from the break-up
      if (dt > 0 && localT > 0.02 && localT < 3.0) { const n = Math.floor(dt * 130 + Math.random()); const tp = towG.localToWorld(new THREE.Vector3(0, 47.6, 0));
        for (let i = 0; i < n; i++) smoke.emit({ p: tp.clone().addScaledVector(capVel, -Math.random() * dt).add(new THREE.Vector3().randomDirection().multiplyScalar(0.8)), v: capVel.clone().multiplyScalar(0.15).add(new THREE.Vector3().randomDirection().multiplyScalar(2)), s0: 5, s1: 16 + Math.random() * 8, life: 7, a: 0.32, alb: 0.7, heat: 1.2, cool: 2.2, drag: 0.8, rise: 0.2 }); }
      if (localT > 3.4 && !towFree) { towFree = true; scene.attach(towG); towVel.copy(capVel).add(new THREE.Vector3(6, 14, -4)); }
      if (towFree) { towVel.y -= 9.8 * dt; towG.position.addScaledVector(towVel, dt); towG.rotation.z += dt * 0.6; }
      if (localT > 5.0 && !chute.visible) { chute.visible = true; chute.scale.setScalar(0.08); }
      if (localT > 0.55 && boomT < 0) { boomT = 0; const c = rocket.localToWorld(new THREE.Vector3(0, 22, 0)); boomL.position.copy(c); kick(1, '#ffd9a0'); burst(c, 90, 45, 18);
        void audio.sfx('boom', { gain: 1 }); void audio.sfx('thunder_close', { gain: 0.9 }); booster.visible = false; flame.group.visible = false;
        // one rolling volume, not a cluster: many big overlapping cards packed tight, slow spread, the hottest at the heart
        for (let i = 0; i < 120; i++) { const d = new THREE.Vector3().randomDirection(); const rr = Math.cbrt(Math.random()); const along = (Math.random() - 0.5) * 34;
          smoke.emit({ p: c.clone().addScaledVector(dirV, along).addScaledVector(d, 7 * rr), v: d.multiplyScalar(4 + 15 * rr * rr).addScaledVector(vel, 0.5), s0: 18 + Math.random() * 12, s1: 60 + Math.random() * 40, life: 10 + Math.random() * 5,
            a: 0.5, alb: 0.22, heat: 2.5 * (1 - 0.5 * rr) * (1 - 0.3 * Math.abs(along) / 17), cool: 0.45 + Math.random() * 0.35, drag: 0.9, rise: 0.5 }); }
        // sooty propellant smoke rolling round the outside: dark, slower, it gives the fire its depth and edge
        for (let i = 0; i < 45; i++) { const d = new THREE.Vector3().randomDirection(); const along = (Math.random() - 0.5) * 40;
          smoke.emit({ p: c.clone().addScaledVector(dirV, along).addScaledVector(d, 9 + Math.random() * 5), v: d.multiplyScalar(6 + Math.random() * 8).addScaledVector(vel, 0.5), s0: 22 + Math.random() * 10, s1: 70 + Math.random() * 40, life: 12 + Math.random() * 4,
            a: 0.3, alb: 0.13, heat: 0.5, cool: 1.2, drag: 0.9, rise: 0.4 }); } }
      if (boomT >= 0) { boomT += dt; boomL.intensity = 4e6 * Math.exp(-boomT * 1.6); }
      if (localT > 5.4) once('chute', 'Main canopy open. All three are alive.', 4);
      if (localT > 9.5 && !faded) { faded = true; finish('abort', ['The tower pulled them clear.', 'Three of your people came down alive.', 'Orbit will have to wait.']); }
    }
    if (phase === 'flyon') {
      if (localT > 6.2 && !faded) { faded = true; dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: ['Engine three stayed dark.', 'The other four burned longer.', 'Nine minutes later.'], ms: 600 } }));
        setTimeout(() => toOrbit(), 1500); }
    }
    if (dt > 0) stepFx(dt); sparkM.uniforms.uK.value = 6 * emitD; sparkM.uniforms.uPx.value = 2.5 * Math.min(2, devicePixelRatio);
    // sound: the roar arrives at the blockhouse 0.9 s after the light; on the tracking camera it is the camera's own mic
    const tSnd = phase === 'count' || phase === 'climb' ? t - 0.9 : t;
    const roar = tSnd > T_IGN ? Math.min(1, (tSnd - T_IGN) / 1.5) * (engOn > 0 ? 1 : 0) : 0;
    const dist = camera.position.distanceTo(pos); sound.set(roar * Math.min(1, 380 / Math.max(300, dist)) * (phase === 'abort' && localT > 0.55 ? 0 : 1), phase === 'climb' ? 0.4 : 0.7);
    if (tSnd > T_LIFT - 0.9 && tSnd < T_LIFT + 7 && !said.has('k1')) { said.add('k1'); kick(0.45); }
    if (t < T_IGN + 0.01 && t > 2) { const s = Math.ceil(T_LIFT - t); if (s !== pipAt && s <= 10) { pipAt = s; if (s >= 1) sound.pip(); } }
    if (phase === 'climb' && tSnd > T_LIFT + 1 && tSnd < T_LIFT + 6 && Math.random() < dtReal * 3) kick(0.22);
    // music: quiet theme under the count, silent through the burn
    if (t > 0 && !said.has('mus')) { said.add('mus'); void audio.music('theme', 0.35, 3); audio.bed('valley_night', 0.4); }
    if (t > T_IGN && !said.has('mus2')) { said.add('mus2'); void audio.music(null, 0, 2); }
    if (outcome && !said.has('mus3')) { said.add('mus3'); void audio.music('theme', 0.5, 4); }
    // ui
    if (lineT > 0 && (lineT -= dtReal) <= 0) line.style.opacity = '0';
    if (Math.abs(t - lastHudT) > 0.05 || dt === 0) { lastHudT = t; const T = t - T_LIFT, s = Math.abs(T);
      const ts = `T${T < 0 ? '\u2212' : '+'}${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
      const capH = capFree ? capG.localToWorld(tmp2.set(0, 45, 0)).y - base0.y : h, capV = capFree ? capVel.length() : vel.length();
      const telem = t > T_LIFT ? `ALT ${(capH * 3.6 / 1000).toFixed(1)} KM \u00b7 ${Math.round(capV * 1.7)} M/S${phase === 'anomaly' ? '<br><span style="color:#ff8a6a">ENG 3 PRESS LOW</span>' : t > T_ANOM - 6 && !outcome ? ' \u00b7 MAX-Q' : ''}` : t > T_IGN ? 'IGNITION' : t > 6 ? 'ARMS RETRACTED' : 'LAUNCH CLOCK';
      clock.innerHTML = `${frame.style.display === 'block' ? '<span class="cam">TRACKING CAMERA 2</span><br>' : ''}<span>${phase === 'abort' ? 'ABORT' : 'VEYRA \u00b7 CREW FLIGHT ONE'}</span><b>${ts}</b><i>${telem}</i>`; }
    frame.style.display = (phase === 'track' || phase === 'anomaly' || phase === 'flyon') && choice.style.display !== 'flex' ? 'block' : 'none';
    drawHud();
    placeCamera(dtReal); shake(camera, dtReal);
    terrain.update(new THREE.Vector3(camera.position.x, terrain.heightAt(camera.position.x, camera.position.z), camera.position.z));
    smoke.update(dt, camera, padY + 0.5);
    camera.updateMatrixWorld();
    if (phase === 'count' || phase === 'climb') { meter.target = phase === 'count' ? 0.24 : 0.1; meter.update(renderer, look, scene, camera, ev0, dtReal, first); }
    else { meter.offset += ((phase === 'abort' ? -1.4 : Number(q.get('trackev') ?? -2.9)) - meter.offset) * Math.min(1, dtReal * 1.5); look.exposureEv = ev0 + meter.offset; }   // the tracking camera's fixed exposure: the flame holds its colour against the dusk
    first = false;
  }
  function pinPlace() {
    const e = engineAt(new THREE.Vector3()); const p = e.project(camera);
    if (p.z > 1 || Math.abs(p.x) > 0.95 || Math.abs(p.y) > 0.95) { pin.style.display = 'none'; return; }
    pin.style.display = 'block'; pin.style.left = `${(p.x * 0.5 + 0.5) * innerWidth}px`; pin.style.top = `${(-p.y * 0.5 + 0.5) * innerHeight - 4}px`;
    pin.innerHTML = 'ENGINE 3<br><span style="font-size:10.5px;opacity:.8;letter-spacing:.08em">turbopump failing</span>';
  }
  function finish(o: 'abort' | 'orbit', lines: string[]) {
    dispatchEvent(new CustomEvent('tw:fade', { detail: { lines, ms: 900 } })); let fired = false;
    const go = () => { if (fired) return; fired = true; phase = 'end'; dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e7', outcome: o } })); };
    addEventListener('tw:faded', go, { once: true }); setTimeout(go, 9000);
  }
  async function toOrbit() {
    if (phase === 'orbit') return; const { makeOrbitEnd } = await import('./orbit_end');
    const cap = capsule.clone(); cap.position.y = -45.5;   // capsule only, its base ring at the group origin
    const holder = new THREE.Group(); holder.add(cap); const sh = (capsule.userData.shield as THREE.Mesh).clone(); sh.position.y -= 45.5; holder.add(sh);
    orbitEnd = makeOrbitEnd(holder);
    for (const c of [...scene.children]) scene.remove(c);
    scene.background = new THREE.Color(0, 0, 0); scene.environment = null; scene.fog = null; scene.add(orbitEnd.group);
    look.ao = 0; look.hold = 0; sound.stop(); audio.stopBeds(2);
    for (const e of [clock, hud, frame, holdBtn]) e.style.display = 'none';
    phase = 'orbit'; localT = 0; line.style.opacity = '0';
  }
  // start time (tests / captures): run the timeline forward in fixed steps
  const t0 = Number(q.get('e7t') ?? 0); if (t0 > 0) { while (t < t0) { update(1 / 30); if ((phase as Phase) === 'anomaly' && latched) break; } first = true; }
  (window as any).__e7 = { get phase() { return phase; }, get t() { return t; }, get h() { return h; }, get puffs() { return smoke.count; }, hold: doHold, choose, toOrbit, forceChoice: () => { choiceT = 2; }, oskip: (s: number) => { if (orbitEnd) { orbitEnd.update(s, camera, look); localT += s; } }, dbg: () => ({ pos: pos.toArray().map(Math.round), vel: vel.toArray().map(Math.round), cap: capG.localToWorld(new THREE.Vector3(0, 45, 0)).toArray().map(Math.round), capVel: capVel.toArray().map(Math.round), cam: camera.position.toArray().map(Math.round), localT, boomT, near: smoke.puffs.filter((p) => p.on && p.p.distanceTo(pos) < 300).length, sample: smoke.puffs.filter((p) => p.on && Math.abs(p.alb - 0.22) < 0.01).slice(0, 3).map((p) => [p.p.toArray().map(Math.round), +p.age.toFixed(2), +p.a.toFixed(2)]) }),
    skip(to: number) { while (t < to && phase !== 'orbit') { update(1 / 30); if (phase === 'anomaly' && !latched) break; } } };
  terrain.update(eye);
  (window as any).__viewReady = 'signal';
  return { scene, camera, update };
}
