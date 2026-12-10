import * as THREE from 'three';
import { plain } from './inventions';
import { makeAvalanche, onPath, pathAt, HALF, nearPath } from './avalanche';
import { makeGhostCity } from './ghost';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { makeValley, Tier } from './valley';
import { makePost } from './post';
import { makeOpening } from './opening';
import { loadFutures, makeStones, makeBuild, makeChase, makeFutureVillage, Future, SPOTS } from './moments';
import { makeHero, Blocker } from './hero';
import { makeActor, type Actor, type CastName } from './cast';
import { loadHome, foundHome, makeSettlement, growth } from './settle';
import { makeRocks, Boulder } from './rocks';
import { TimeCtl } from './powers';
import { Input } from './input';
import { Sound } from './sound';
import { gltf, asset } from './loader';
import { groundHeight, CAMP, ridge } from './terrain';

// Turnwater: The First Spark. The Walker arrives in Veyra's first valley, 6,000 years before the lights went out.
// Moment 1, Rockslide: the ridge above the camp comes down on Ama, the band's tinkerer. Freeze time, see where every
// stone will go, turn the ones that would kill her, and let time run.

// ---------- device tier ----------
const mobile = /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && innerWidth < 1000);
const q = new URLSearchParams(location.search);
const tier: Tier = (q.get('tier') as Tier) || (mobile ? 'mid' : 'high');

const canvas = document.getElementById('game') as HTMLCanvasElement;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, tier === 'high' ? 2 : 1.3));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.85;
renderer.shadowMap.enabled = true; renderer.localClippingEnabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const camera = new THREE.PerspectiveCamera(55, 1, 0.3, 3000);

const valley = makeValley(renderer, camera, tier);
const scene = valley.scene;
const post = makePost(renderer, scene, camera, tier === 'high');
function resize() {
  const w = innerWidth, h = innerHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = w < h ? 64 : 52; camera.updateProjectionMatrix();
  const s = renderer.getDrawingBufferSize(new THREE.Vector2()); post.setSize(s.x / renderer.getPixelRatio(), s.y / renderer.getPixelRatio());
}
addEventListener('resize', resize); resize();

const time = new TimeCtl();
const input = new Input();
const sound = new Sound();
const hero = makeHero(scene, 'woman');
hero.occluders.push(valley.camp);
(['freeze', 'echo', 'rewind'] as const).forEach((p) => input.setPower(p, false));
const rocks = makeRocks(scene);
time.track(hero.rew); time.track(rocks.rew);
rocks.onImpact = (k) => { sound.impact(k); shake = Math.max(shake, k * 0.5); };
// stones on the ridge face (steep ground) and a scree fan at its foot
const ridgeSlope = (x: number, z: number) => { const e = 0.6; return Math.hypot(ridge(x + e, z) - ridge(x - e, z), ridge(x, z + e) - ridge(x, z - e)) / (2 * e); };
// outcrops only on the steep face, above the scree, so they never hide the slide or Ama; small stones on the scree
rocks.scatter((x, z) => (x > 49 && !nearPath(x, z, HALF + 2.5) ? THREE.MathUtils.smoothstep(ridgeSlope(x, z), 0.45, 0.9) : 0), (x, z) => nearPath(x, z, HALF + 1.5) ? 0 : (x > 38 && x < 50 && Math.abs(z + 8) < 22 ? 0.3 : 0) + Math.min(0.5, ridgeSlope(x, z) * 0.4) * (x > 48 ? 1 : 0));

// ---------- UI ----------
const $ = (id: string) => document.getElementById(id)!;
const ui = { line: $('line'), sub: $('sub'), tap: $('tap'), card: $('card'), white: $('white'), obj: $('obj'), say: $('say'), hint: $('hint') };
let lineT = 0, sayT = 0, hintT = 0;
function line(a: string, b = '', secs = 3) { ui.line.textContent = a; ui.sub.textContent = b;
  // the subtitle always sits under the title, however many lines the title wraps to
  ui.sub.style.top = `${ui.line.offsetTop + ui.line.offsetHeight + 6}px`; ui.line.classList.add('on'); ui.sub.classList.toggle('on', !!b); lineT = secs; }
function say(who: string, text: string, secs = 3.2) { ui.say.innerHTML = `<b>${who}</b>${text}`; ui.say.classList.add('on'); sayT = secs; }
function hint(text: string, secs = 3) { ui.hint.textContent = text; ui.hint.classList.add('on'); hintT = secs; }
function objective(text: string) { ui.obj.textContent = text; ui.obj.classList.toggle('on', !!text); }

// ---------- people of this moment ----------
// Ama, the band's tinkerer: gathering flint at the foot of the scree.
const AMA_AT = new THREE.Vector3(41, 0, -9); AMA_AT.y = groundHeight(AMA_AT.x, AMA_AT.z);
type Npc = { root: THREE.Object3D; actor: Actor | null; pose: string };
function npc(name: CastName, at: THREE.Vector3, yaw: number): Npc {
  const n: Npc = { root: new THREE.Group(), actor: null, pose: 'idle' };
  n.root.position.copy(at); n.root.rotation.y = yaw; scene.add(n.root);
  makeActor(name).then((ac) => { n.actor = ac; n.root.add(ac.body); });
  return n;
}
function npcUpdate(n: Npc, dt: number) { if (!n.actor) return; n.actor.play(n.pose); n.actor.update(dt); }
const ama = npc('ama', AMA_AT, -Math.PI / 2); ama.pose = 'work';
// The Unturner: a hooded shape on the ridge, darker than the shadows around it.
const RIDGE_TOP = new THREE.Vector3(63, 0, -10); RIDGE_TOP.y = groundHeight(RIDGE_TOP.x, RIDGE_TOP.z);
const unt = npc('unturner', RIDGE_TOP, -Math.PI / 2);
unt.root.visible = false;
const untRing = new THREE.Mesh(new THREE.RingGeometry(0.4, 1.6, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x6b3cff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
scene.add(untRing);

// ---------- Echo / freeze overlay: where each stone will go ----------
const MAXP = 1600;
const ep = new Float32Array(MAXP * 3), ec = new Float32Array(MAXP * 3), ea = new Float32Array(MAXP);
const eg = new THREE.BufferGeometry(); eg.setAttribute('position', new THREE.BufferAttribute(ep, 3)); eg.setAttribute('color', new THREE.BufferAttribute(ec, 3)); eg.setAttribute('aA', new THREE.BufferAttribute(ea, 1));
const em = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, uniforms: { uS: { value: 300 } },
  vertexShader: 'attribute vec3 color; attribute float aA; varying vec3 vC; varying float vA; uniform float uS; void main(){ vC = color; vA = aA; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_PointSize = max(4.0, 0.7 * uS / -mv.z); gl_Position = projectionMatrix * mv; }',
  fragmentShader: 'varying vec3 vC; varying float vA; void main(){ float d = length(gl_PointCoord - 0.5); float core = smoothstep(0.5, 0.3, d); gl_FragColor = vec4(vC * (0.6 + 0.6 * smoothstep(0.3, 0.0, d)), core * vA); }' });
const echoPts = new THREE.Points(eg, em); echoPts.frustumCulled = false; echoPts.renderOrder = 5; scene.add(echoPts);
const ghostMat = new THREE.MeshBasicMaterial({ color: 0xff5a3a, transparent: true, opacity: 0.25, blending: THREE.AdditiveBlending, depthWrite: false, wireframe: true });
const ghosts: THREE.Mesh[] = [];
for (let i = 0; i < 12; i++) { const g = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 1), ghostMat); g.visible = false; scene.add(g); ghosts.push(g); }
// turn arrow
const arrow = new THREE.Mesh(new THREE.ShapeGeometry(new THREE.Shape([new THREE.Vector2(-0.35, 0), new THREE.Vector2(0.35, 0), new THREE.Vector2(0.35, 4), new THREE.Vector2(1, 4), new THREE.Vector2(0, 6), new THREE.Vector2(-1, 4), new THREE.Vector2(-0.35, 4)])).rotateX(-Math.PI / 2),
  new THREE.MeshBasicMaterial({ color: 0xffb04a, transparent: true, opacity: 0.85, depthWrite: false, depthTest: false }));
arrow.visible = false; arrow.renderOrder = 6; scene.add(arrow);
// selection ring under a frozen stone you can turn
const reach = new THREE.Mesh(new THREE.RingGeometry(0.9, 1.05, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffb04a, transparent: true, opacity: 0.0, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending }));
reach.renderOrder = 6; scene.add(reach);

// a soft column of light over the objective, seen from anywhere in the valley
const beacon = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.9, 60, 24, 1, true).translate(0, 30, 0), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { uA: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'varying vec2 vUv; uniform float uA; void main(){ float a = (1.0 - vUv.y) * (1.0 - vUv.y) * uA; gl_FragColor = vec4(vec3(1.0, 0.7, 0.3) * a, a); }' }));
beacon.frustumCulled = false; scene.add(beacon);
// the entry: the Walker falls out of the sky as a streak of light and lands in a shockwave
const trail = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.55, 14, 20, 1, true).translate(0, 7, 0), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { uA: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'varying vec2 vUv; uniform float uA; void main(){ float a = pow(1.0 - vUv.y, 2.2) * uA; gl_FragColor = vec4(vec3(0.55, 0.9, 1.0) * a, a * 0.8); }' }));
trail.frustumCulled = false; trail.visible = false; scene.add(trail);
const core = new THREE.Mesh(new THREE.SphereGeometry(0.9, 24, 16), new THREE.MeshBasicMaterial({ color: 0xdff6ff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
core.visible = false; scene.add(core);
const shock = new THREE.Mesh(new THREE.RingGeometry(0.85, 1, 96).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x9ff0ff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
const shock2 = new THREE.Mesh(new THREE.CircleGeometry(1, 64).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xfff1d0, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
shock.visible = shock2.visible = false; scene.add(shock, shock2);
const AVAL = q.has('aval'); // the Avalanche Run prototype (cut from the plan; kept behind ?aval)
const LAND = AVAL ? pathAt(0.012) : (() => { const v = new THREE.Vector3(26, 0, -20); v.y = groundHeight(v.x, v.z); return v; })();
const stoneMat = (() => { const t = new THREE.TextureLoader().load(asset('tex/rock_face_d.webp')); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; return new THREE.MeshStandardMaterial({ map: t, color: 0xb8aea2, roughness: 0.95 }); })();
const aval = makeAvalanche(scene, stoneMat);
aval.onLaunch = () => { hint('The ground is splitting! FREEZE the stone over the crack and run across it', 3.2); sound.crack(); shake = 0.7; };
// Tobi, Ama's son: gathering flint on the mountain when it lets go; he rides on the Walker's back for the run
const tobi: Npc = { root: new THREE.Group(), actor: null, pose: 'idle' }; scene.add(tobi.root); tobi.root.visible = false;
makeActor('ira', { scale: 0.6 }).then((ac) => { tobi.actor = ac; tobi.root.add(ac.body); });
const PEAK = pathAt(0.0).add(new THREE.Vector3(9, 0, -10)); PEAK.y = groundHeight(PEAK.x, PEAK.z);
let riding = false; const runCam = new THREE.Vector3();
function carry(on: boolean) {
  riding = on;
  if (on) { hero.root.add(tobi.root); tobi.root.position.set(0, 0.86, -0.26); tobi.root.rotation.set(0.15, 0, 0); tobi.pose = 'sit'; }
  else { scene.add(tobi.root); tobi.root.position.copy(hero.pos).add(new THREE.Vector3(1.2, 0, 0.6)); tobi.root.rotation.set(0, 0, 0); tobi.pose = 'idle'; }
}
const RUN_FAILS = new Set(['fell', 'crushed', 'buried']);
// ---------- Chapter 1, Root: Highward's ghost over the valley; save one of its roots ----------
const ghostAt = new THREE.Vector3(CAMP.x - 14, CAMP.y, CAMP.z - 100); // up the valley, on the skyline from the camp
const FIRE_AT = valley.fireSpots[0].clone(); const SHELTER_AT = new THREE.Vector3(valley.huts[0].x, groundHeight(valley.huts[0].x, valley.huts[0].z), valley.huts[0].z);
const ghost = makeGhostCity(scene, ghostAt, FIRE_AT, SHELTER_AT);
const R = { phase: 0, echoT: 0, reveal: 0, t: 0, pick: '' as '' | 'fire' | 'shelter' };
function startRoot() {
  go('root'); Object.assign(R, { phase: 0, echoT: 0, reveal: 0, t: 0, pick: '' });
  input.show(true); input.setPower('freeze', false); input.setPower('rewind', false); input.setPower('echo', true); input.btn.echo.classList.add('pulse');
  objective(''); hint('Hold ECHO to see across time', 99);
}
function rootTick(dt: number) {
  R.t += dt;
  if (R.phase === 0) { // learning to look across time
    if (time.mode === 'echo') R.echoT += dt;
    R.reveal += ((time.mode === 'echo' ? 0.9 : 0) - R.reveal) * Math.min(1, dt * 2.5);
    if (R.echoT > 1.1) { R.phase = 1; R.t = 0; input.btn.echo.classList.remove('pulse'); hintT = 0.01; sound.arrive(); line('Highward', '9,000 years from now, right here', 4.2); }
  } else if (R.phase === 1) { // it stays: the city their children's children will build
    R.reveal += (1 - R.reveal) * Math.min(1, dt * 1.5);
    if (R.t > 4.4) { R.phase = 2; R.t = 0; unt.root.visible = true; unt.root.position.copy(hero.pos).add(new THREE.Vector3(-7, 0, -9)); unt.root.position.y = groundHeight(unt.root.position.x, unt.root.position.z); unt.pose = 'cast'; untRing.position.copy(unt.root.position).setY(unt.root.position.y + 0.05); (untRing.material as THREE.MeshBasicMaterial).opacity = 0.9;
      say('The Unturner', 'Every city grows from a root. Cut the root, and the city never was.', 3.6); }
  } else if (R.phase === 2) { // he cuts: the middle of the city un-builds, top first
    unt.root.lookAt(hero.pos.x, unt.root.position.y, hero.pos.z);
    ghost.u.uCutOther.value = Math.min(1, ghost.u.uCutOther.value + dt * 0.28);
    if (Math.abs(R.t - 1.0) < dt) { sound.crack(); shake = 1.1; }
    if (R.t > 3.8) { R.phase = 3; R.t = 0; unt.pose = 'power'; objective('Save a root: run to the fire or the shelter'); hint('Two roots left. You can only hold one.', 3.4); say('The Unturner', 'Two left. Choose which one you lose.', 2.6); }
  } else if (R.phase === 3) { // the choice: reach the fire or the shelter
    const dF = Math.hypot(hero.pos.x - FIRE_AT.x, hero.pos.z - FIRE_AT.z), dS = Math.hypot(hero.pos.x - SHELTER_AT.x, hero.pos.z - SHELTER_AT.z);
    beacon.position.copy(dF < dS ? FIRE_AT : SHELTER_AT); (beacon.material as THREE.ShaderMaterial).uniforms.uA.value = 0.35;
    if (dF < 2.6 || dS < 3.6) {
      R.pick = dF < 2.6 ? 'fire' : 'shelter'; R.phase = 4; R.t = 0; localStorage.setItem('tw_root', R.pick); (beacon.material as THREE.ShaderMaterial).uniforms.uA.value = 0;
      objective(''); hero.setPose('power'); sound.freeze(); shake = 0.8;
      line(R.pick === 'fire' ? 'You held the root of Fire' : 'You held the root of Shelter', R.pick === 'fire' ? 'Highward will remember warmth before walls' : 'Highward will remember walls before warmth', 4);
    }
  } else if (R.phase === 4) { // the other root goes, and every tower that grew from it
    const lost = R.pick === 'fire' ? ghost.u.uCutShelter : ghost.u.uCutFire; lost.value = Math.min(1, lost.value + dt * 0.35);
    if (Math.abs(R.t - 0.6) < dt) { sound.crack(); shake = 1.2; }
    if (R.t > 2.6) { unt.root.visible = false; (untRing.material as THREE.MeshBasicMaterial).opacity = 0; hero.setPose(null); }
    if (R.t > 3.2) R.reveal += (0 - R.reveal) * Math.min(1, dt * 0.8);
    if (R.t > 6.2) { ghost.g.visible = false; R.reveal = 0; renderer.toneMappingExposure = 0.85; input.setPower('freeze', true); input.setPower('rewind', true); go('walk'); objective('Find Ama at the foot of the ridge'); }
  }
  ghost.update(dt, R.reveal);
  renderer.toneMappingExposure = 0.85 * (1 - 0.62 * R.reveal); // the vision pulls the light out of the day, so the city burns on the sky
}
function startRun(fromU = 0) {
  rocks.clear(); time.clearTrack(); time.track(hero.rew); time.reset(3); time.setFreeze(false); time.scale = 1;
  const p = pathAt(fromU), t = onPath(p.x, p.z).t; hero.place(p.x, p.z, Math.atan2(t.x, t.z)); hero.lock(false);
  aval.reset(fromU); if (!riding) carry(true); runCam.copy(pathAt(Math.min(1, fromU + 0.08))).setY(p.y + 2);
  go('run'); input.show(true); input.setPower('freeze', true); input.setPower('echo', false); input.setPower('rewind', true);
  objective('Get Tobi down to the camp');
  if (fromU === 0) hint('Steer with your thumb. FREEZE stops the mountain, not you.', 4.5);
}
const FALL = 2.6; // seconds from the clouds to the ground
const huts = valley.huts;
const blockers: Blocker[] = [...huts.map((h) => ({ x: h.x, z: h.z, r: 2.4 })), ...valley.fireSpots.map((f) => ({ x: f.x, z: f.z, r: 1.3 }))];
type Threat = { amaHit: boolean; hutHit: number; firstHitT: number };
function threats(paths: THREE.Vector3[][]): Threat {
  const t: Threat = { amaHit: false, hutHit: -1, firstHitT: 99 };
  paths.forEach((p, i) => { const r = rocks.list[i]?.r || 1; p.forEach((pt, k) => {
    if (Math.hypot(pt.x - AMA_AT.x, pt.z - AMA_AT.z) < r + 0.8) { t.amaHit = true; t.firstHitT = Math.min(t.firstHitT, k / 30); }
    huts.forEach((h, j) => { if (Math.hypot(pt.x - h.x, pt.z - h.z) < r + 2.0) { if (t.hutHit < 0) t.hutHit = j; t.firstHitT = Math.min(t.firstHitT, k / 30); } });
  }); });
  return t;
}
function drawPaths(paths: THREE.Vector3[][], amount: number) {
  let n = 0; ghosts.forEach((g) => (g.visible = false));
  paths.forEach((p, i) => {
    const b = rocks.list[i]; if (!b || !b.live) return;
    // where (if anywhere) this stone kills: the whole path turns red, and a ghost waits at the spot
    let hitK = -1;
    for (let k = 0; k < p.length && hitK < 0; k += 3) { const pt = p[k]; if (Math.hypot(pt.x - AMA_AT.x, pt.z - AMA_AT.z) < b.r + 0.8 || huts.some((h) => Math.hypot(pt.x - h.x, pt.z - h.z) < b.r + 2.0)) hitK = k; }
    const last = hitK >= 0 ? hitK : p.length;
    for (let k = 1; k < last && n < MAXP; k += 7) {
      const pt = p[k]; const fade = 1 - k / p.length;
      ep.set([pt.x, pt.y - b.r + 0.25, pt.z], n * 3);
      if (hitK >= 0) ec.set([1.0, 0.12, 0.06], n * 3); else ec.set([1.0, 0.62, 0.14], n * 3);
      ea[n] = amount * (0.4 + 0.6 * fade); n++;
    }
    const g = ghosts[i]; if (g && hitK >= 0) { g.position.copy(p[hitK]); g.scale.setScalar(b.r); g.visible = amount > 0.1; }
  });
  for (let i = n; i < MAXP; i++) ea[i] = 0;
  eg.attributes.position.needsUpdate = true; eg.attributes.color.needsUpdate = true; eg.attributes.aA.needsUpdate = true; eg.setDrawRange(0, n);
}

// ---------- the moment ----------
type Stage = 'home' | 'title' | 'opening' | 'arrive' | 'root' | 'top' | 'run' | 'runwon' | 'walk' | 'omen' | 'slide1' | 'between' | 'slide2' | 'fail' | 'won' | 'card' | 'stones' | 'build' | 'thief' | 'chase' | 'caught' | 'jump' | 'end';
let stage: Stage = 'title', st = 0;            // stage and seconds in it
let failReason = ''; let wave = 0; let turnsUsed = 0; let freezes = 0; let rewinds = 0; const t0 = performance.now();
let taught = { freeze: false, turn: false, rewind: false };
let combo = 0, saved = 0, slideStart = 0;
function pop(x: number, y: number, text: string, color: string) {
  const d = document.createElement('div'); d.className = 'pop'; d.textContent = text; d.style.cssText = `left:${x}px;top:${y}px;color:${color}`;
  document.body.appendChild(d); requestAnimationFrame(() => d.classList.add('go')); setTimeout(() => d.remove(), 1400);
}
const SCORE: Partial<Record<Stage, Parameters<Sound['music']>[0]>> = {
  title: 'title', opening: 'wonder', arrive: 'calm', root: 'wonder', top: 'tension', run: 'action', runwon: 'wonder', walk: 'calm', omen: 'tension', slide1: 'action', between: 'tension', slide2: 'action',
  home: 'calm', fail: 'silence', won: 'wonder', card: 'wonder', stones: 'calm', build: 'wonder', thief: 'tension', chase: 'action', caught: 'tension', jump: 'wonder', end: 'title',
};
function go(s: Stage) { stage = s; st = 0; const m = SCORE[s]; if (m) sound.music(m); }

const WAVES: [number, number, number, number, number, number][][] = [
  // x, z, radius, vx, vz, drop height: the first break, aimed by the ridge itself at the scree where Ama works
  [[60, -11, 1.3, -6, 0.8, 4], [62, -5, 1.0, -5, -1.4, 6], [59, -16, 1.1, -5, 2.2, 3], [64, -9, 0.8, -7, 0, 9]],
  // the second, bigger break: the whole face lets go
  [[61, -2, 1.5, -6, -1.6, 5], [63, -13, 1.2, -6, 1.2, 8], [58, -20, 1.0, -4, 3.0, 2], [60, -8, 1.7, -5, -0.2, 3], [64, -6, 0.9, -8, -0.6, 12]],
];
function startWave(i: number) {
  rocks.clear(); wave = i; time.clearTrack(); time.track(hero.rew); time.track(rocks.rew); time.reset(i === 0 ? 3 : Math.max(1, time.turns));
  for (const [x, z, r, vx, vz, h] of WAVES[i]) rocks.add(x, z, r, vx, vz, h);
  // the slide is aimed (by whoever started it): make sure the first stones would really reach Ama
  const hitsAma = (k: number) => rocks.predict(6)[k].some((pt) => Math.hypot(pt.x - AMA_AT.x, pt.z - AMA_AT.z) < rocks.list[k].r + 0.5);
  for (let k = 0; k < Math.min(2, rocks.list.length); k++) {
    const b = rocks.list[k]; if (hitsAma(k)) continue;
    const v0 = b.v.clone(); let done = false;
    for (let a = 0.05; a < 0.9 && !done; a += 0.05) for (const sgn of [1, -1]) { b.v.copy(v0).applyAxisAngle(new THREE.Vector3(0, 1, 0), a * sgn); if (hitsAma(k)) { done = true; break; } }
    if (!done) b.v.copy(v0);
  }
  sound.crack(); shake = 1; combo = 0; if (i === 0) slideStart = performance.now();
  valley.band.setMood('flee', AMA_AT, new THREE.Vector3(CAMP.x - 22, 0, CAMP.z + 4));
}

let shake = 0;
const ray = new THREE.Raycaster(); const ndc = new THREE.Vector2();
// a finger near a live stone while time is frozen grabs it (checked in screen space, generous for thumbs)
input.tapDown = (x, y) => {
  if (!((time.mode === 'freeze' || time.scale < 0.1) && (stage === 'slide1' || stage === 'slide2'))) return false;
  let best: Boulder | null = null, bd = 90;
  for (const b of rocks.list) { if (!b.live) continue; const v = b.p.clone().project(camera); const d = Math.hypot((v.x + 1) / 2 * innerWidth - x, (1 - v.y) / 2 * innerHeight - y); if (d < bd) { bd = d; best = b; } }
  if (!best) return false;
  if (!deadly(rocks.list.indexOf(best))) { const sc = (window as any).__tw.screen(best.p.x, best.p.y + best.r + 1, best.p.z); pop(sc[0], sc[1], 'SAFE', '#9ff0e6'); return true; }
  if (!autoTurn(best)) { const sc = (window as any).__tw.screen(best.p.x, best.p.y + best.r + 1, best.p.z); pop(sc[0], sc[1], 'STILL DEADLY', '#ff6a4a'); }
  return true;
};
input.grabTest = (x, y) => {
  if (time.mode !== 'freeze') return false;
  for (const b of rocks.list) { if (!b.live) continue; const v = b.p.clone().project(camera);
    if (Math.hypot((v.x + 1) / 2 * innerWidth - x, (1 - v.y) / 2 * innerHeight - y) < 70) return true; }
  return false;
};
let picked: Boulder | null = null; let pickedDrag: ReturnType<Input['activeDrag']> = null;
function screenRay(x: number, y: number) { ndc.set(x / innerWidth * 2 - 1, -(y / innerHeight) * 2 + 1); ray.setFromCamera(ndc, camera); return ray; }
function groundAt(x: number, y: number, h: number) { const r = screenRay(x, y); const t = (h - r.ray.origin.y) / r.ray.direction.y; return t > 0 ? r.ray.origin.clone().addScaledVector(r.ray.direction, t) : null; }
function deadly(idx: number) { const b = rocks.list[idx]; return rocks.predict(6)[idx].some((pt) => Math.hypot(pt.x - AMA_AT.x, pt.z - AMA_AT.z) < b.r + 0.8 || huts.some((h) => Math.hypot(pt.x - h.x, pt.z - h.z) < b.r + 2.0)); }
/** Try directions fanning out from the stone's own line; keep the first that harms no one. */
function autoTurn(b: Boulder) {
  const idx = rocks.list.indexOf(b); const save = [b.v.x, b.v.z, b.turned];
  const base = Math.atan2(b.v.x, b.v.z), away = Math.atan2(b.p.x - AMA_AT.x, b.p.z - AMA_AT.z);
  const tries = [away, base + 1.1, base - 1.1, base + 1.6, base - 1.6, base + 0.6, base - 0.6, base + 2.2, base - 2.2];
  for (const a of tries) {
    rocks.turn(b, new THREE.Vector3(Math.sin(a), 0, Math.cos(a)));
    if (!deadly(idx)) { b.turned = (save[2] as number) + 1; sound.turn(); turnsUsed++; taught.turn = true; combo++; saved++;
      const sc = (window as any).__tw.screen(b.p.x, b.p.y + b.r + 1, b.p.z); pop(sc[0], sc[1], combo > 1 ? `SAVED ×${combo === 13 ? 12 : combo}` : 'SAVED', '#9ff0e6'); return true; }
  }
  b.v.x = save[0] as number; b.v.z = save[1] as number; b.turned = save[2] as number; return false;
}
const REACH = 28; // generous: the first stones are still high on the ridge when the player first freezes

input.onPower = (p, down) => {
  sound.resume();
  if (p === 'freeze') {
    if (down) { if (time.mode !== 'freeze') { time.setFreeze(true); if ((time.mode as string) === 'freeze') { sound.freeze(); freezes++; taught.freeze = true; } } else { time.setFreeze(false); sound.unfreeze(); } }
  } else if (p === 'rewind') {
    if (down && stage === 'fail' && RUN_FAILS.has(failReason)) { sound.rewind(); rewinds++; ui.line.classList.remove('on'); ui.sub.classList.remove('on'); lineT = 0; failReason = ''; startRun(aval.S.checkpoint); return; }
    if (down) { if (time.startRewind()) { sound.rewind(); rewinds++; taught.rewind = true; if (stage === 'fail') { ui.line.classList.remove('on'); ui.sub.classList.remove('on'); lineT = 0; if (failReason === 'escaped') { go('chase'); st = 3; ui.line.classList.remove('on'); ui.sub.classList.remove('on'); lineT = 0; } else { go(wave === 0 ? 'slide1' : 'slide2'); st = 3; } } } }
    else time.stopRewind();
  } else if (p === 'echo') time.setEcho(down);
};
time.onEmpty = () => { sound.unfreeze(); hint('Time slips back. Let it build again.', 2); };

function begin() {
  sound.start(); sound.resume();
  ui.tap.classList.remove('on');
  // a direct way in to see what the chapter builds: ?to=400 goes straight to 400 years later
  if (q.get('to') === '400') { arrive(); loadFutures().then((f) => { futures = f; chosen = f.find((x) => x.need === 'roller') || f[0] || null; if (chosen) startJump(); }); return; }
  if (q.has('skip') || localStorage.getItem('tw_seen_open')) { arrive(); return; }
  if (!opening) showPlanet();
  go('opening'); input.show(false);
}
// the title sits over Veyra itself, turning in daylight; tapping starts the timelapse from the same shot
function showPlanet() {
  opening = makeOpening(); post.setView(opening.scene, opening.camera);
  renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 0.93; // as the planet pipeline's render
  const a = opening.camera; a.aspect = camera.aspect; a.updateProjectionMatrix();
}
let opening: ReturnType<typeof makeOpening> | null = null;
function arrive() {
  post.setView(scene, camera); opening = null; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.85; localStorage.setItem('tw_seen_open', '1');
  ui.white.style.transition = 'none'; ui.white.style.opacity = '1';
  hero.place(LAND.x, LAND.z, 0.9); go('arrive'); landed = false;
  trail.visible = core.visible = true; unt.root.visible = false; sound.unfreeze();
}
let landed = false;
ui.tap.addEventListener('pointerdown', (e) => { e.stopPropagation(); if (stage === 'title') begin(); });
addEventListener('pointerdown', () => { if (stage === 'opening' && st > 2.5) { lineT = 0.01; arrive(); } });
ui.card.addEventListener('pointerdown', () => { if (stage === 'end') location.href = location.pathname + '?go'; });

// ---------- loop ----------
let prev = performance.now(), clock = 0;
// keep it smooth on phones: lower the render resolution when frames run long, a little at a time
let slowT = 0, prMin = 0.75;
function adapt(dt: number) {
  if (q.has('fixedres')) return;
  slowT = dt > 0.026 ? slowT + dt : Math.max(0, slowT - dt * 0.5);
  if (slowT > 1.5 && renderer.getPixelRatio() > prMin) { renderer.setPixelRatio(Math.max(prMin, renderer.getPixelRatio() - 0.15)); resize(); slowT = 0; }
}
function tick(now: number) {
  const dt = Math.min(0.05, (now - prev) / 1000); prev = now; clock += dt;
  adapt(dt);
  const wdt = time.step(dt);
  st += dt;
  valley.focus.copy(hero.pos);
  valley.update(dt, wdt);
  valley.band.update(wdt);
  rocks.update(wdt);
  npcUpdate(ama, stage === 'fail' && failReason === 'ama' ? dt : wdt); npcUpdate(unt, dt); npcUpdate(tobi, dt);

  // ---- stage logic ----
  const mv = input.read();
  const look = input.look; input.look = 0; const lookP = input.lookPitch; input.lookPitch = 0;
  const amaD = Math.hypot(hero.pos.x - AMA_AT.x, hero.pos.z - AMA_AT.z);
  const live = rocks.list.filter((b) => b.live).length;
  let slide = 0;
  skipVisible();
  if (stage === 'title') {
    // slow drift over the valley behind the title
    if (!opening) showPlanet();
    opening!.update(dt, true);
    input.show(false);
  } else {
    let frame: THREE.Vector3 | null = null;
    if (stage === 'omen') frame = RIDGE_TOP;
    else if (stage === 'top') frame = st < 2.8 ? tobi.root.position : PEAK;
    else if (stage === 'root' && (R.phase === 1 || R.phase === 4)) frame = ghostAt.clone().setY(ghostAt.y + (R.phase === 1 ? 90 : 50));
    else if (stage === 'root' && R.phase === 2) frame = unt.root.position;
    else if (stage === 'build' || stage === 'thief' || (stage === 'fail' && failReason !== 'escaped')) frame = AMA_AT;
    else if (stage === 'chase' || stage === 'caught') frame = unt.root.position;
    else if ((stage === 'slide1' || stage === 'slide2') && rocks.list.some((b) => b.live)) {
      frame = new THREE.Vector3(); let n = 0; for (const b of rocks.list) if (b.live) { frame.add(b.p); n++; } frame.divideScalar(n).lerp(AMA_AT, 0.35);
    }
    if (stage === 'slide1' || stage === 'slide2') hero.setPose(time.mode === 'freeze' && Math.hypot(mv.x, mv.y) < 0.1 ? 'power' : null);
    if (stage === 'run') {
      const op = onPath(hero.pos.x, hero.pos.z); const fy = Math.atan2(op.t.x, op.t.z) + Math.PI; let d = fy - hero.camYaw.v; d = Math.atan2(Math.sin(d), Math.cos(d)); hero.camYaw.v += d * Math.min(1, dt * 3);
      const steer = -((window as any).__mv?.x ?? mv.x); const runMv = { x: THREE.MathUtils.clamp(steer, -1, 1) * 0.75, y: 1 }; // the camera faces her, so screen-left is her right
      hero.update(dt, runMv, [], camera, 0, 0, null, null);
      // the run is a corridor: torn ground and drops either side
      const op2 = onPath(hero.pos.x, hero.pos.z); if (Math.abs(op2.lat) > HALF) { const k = (Math.abs(op2.lat) - HALF) * Math.sign(op2.lat); hero.pos.x -= -op2.t.z * k; hero.pos.z -= op2.t.x * k; hero.pos.y = groundHeight(hero.pos.x, hero.pos.z); }
      hero.root.position.y = hero.pos.y + aval.lift(hero.pos);
      // the chase shot: the lens runs ahead of her, low, looking back up the mountain at her and what is coming
      { const op3 = onPath(hero.pos.x, hero.pos.z); const ah = pathAt(Math.min(1, op3.u + 8.5 / 110)); const sway = Math.sin(clock * 0.7) * 1.6;
        const cx = ah.x - op3.t.z * sway, cz = ah.z + op3.t.x * sway; const cy = Math.max(groundHeight(cx, cz) + 1.4, hero.pos.y - 1.0);
        runCam.lerp(new THREE.Vector3(cx, cy, cz), Math.min(1, dt * 5)); camera.position.copy(runCam);
        camera.lookAt(hero.pos.x - op3.t.x * 3, hero.pos.y + 1.6, hero.pos.z - op3.t.z * 3); }
    } else hero.update(dt, (window as any).__mv || mv, blockers, camera, look, lookP, stage === 'walk' || stage === 'arrive' ? AMA_AT : null, frame);
  }
  if (stage === 'opening' && opening) {
    const ot = opening.update(dt);
    if (ot < 7) { let y = String(opening.years()); if (y.includes('13')) y = String(+y - 10); ui.line.textContent = 'Veyra'; ui.sub.textContent = `Year ${Number(y).toLocaleString('en-GB')}`; ui.line.classList.add('on'); ui.sub.classList.add('on'); lineT = 99; }
    else if (ot < 7.1) { ui.sub.textContent = ''; ui.sub.classList.remove('on'); ui.line.textContent = 'Every light went out'; sound.crack(); }
    else if (ot > 8.6 && ot < 8.7) { ui.line.textContent = 'Someone turned it back'; }
    if (ot > opening.DUR) { lineT = 0.01; arrive(); }
  }
  // the white of the clouds clears frame by frame (a CSS fade could stall on iPhone and leave the world washed out)
  if (stage === 'arrive') { /* driven by the entry below */ } else if (stage === 'walk' && st < 1) ui.white.style.opacity = '0';
  else if (stage !== 'jump' && ui.white.style.opacity !== '0') { ui.white.style.transition = 'none'; ui.white.style.opacity = String(Math.max(0, +ui.white.style.opacity - dt * 2)); } // never left white (Skip can leave the arrival mid-fade)
  if (stage === 'arrive') {
    // 1) the fall: a streak of light out of the clouds, with two flashes of what is at stake (Ama, the figure on the ridge)
    if (st < FALL) {
      const k = st / FALL, e = k * k; const h = (1 - e) * 55;
      hero.root.position.y = LAND.y + h; hero.setGlow(1);
      trail.position.copy(hero.root.position).setY(hero.root.position.y + 0.6); (trail.material as THREE.ShaderMaterial).uniforms.uA.value = 0.9;
      core.position.copy(hero.root.position).setY(hero.root.position.y + 1); (core.material as THREE.MeshBasicMaterial).opacity = 0.35 + Math.random() * 0.1;
      const memA = st > 0.75 && st < 1.15, memB = st > 1.35 && st < 1.75;
      if (memA) { // memory: Ama at work, close and warm
        const a = AMA_AT; camera.position.set(a.x - 2.2, a.y + 1.5, a.z + 1.6); camera.lookAt(a.x, a.y + 1.1, a.z);
      } else if (memB) { // memory: someone on the ridge, watching
        unt.root.visible = true; unt.root.position.copy(RIDGE_TOP); unt.pose = 'arms'; unt.root.lookAt(AMA_AT.x, RIDGE_TOP.y, AMA_AT.z);
        untRing.position.copy(RIDGE_TOP).setY(RIDGE_TOP.y + 0.05); (untRing.material as THREE.MeshBasicMaterial).opacity = 0.8;
        camera.position.set(RIDGE_TOP.x - 9, RIDGE_TOP.y + 0.6, RIDGE_TOP.z + 3); camera.lookAt(RIDGE_TOP.x, RIDGE_TOP.y + 1.6, RIDGE_TOP.z);
      } else { // chase-cam on the falling light, looking down at the valley rushing up
        unt.root.visible = false; (untRing.material as THREE.MeshBasicMaterial).opacity = 0;
        const p = hero.root.position, m = 1 + (1 - e) * 1.2; camera.position.set(p.x - 7 * m, p.y + 2.5 * m, p.z + 9 * m); camera.lookAt(p.x + 1, p.y - 1.5 - (1 - e) * 9, p.z - 1);
      }
      // a white blink on each cut, like a memory catching
      const cut = [0.75, 1.15, 1.35, 1.75].reduce((m, c) => Math.min(m, Math.abs(st - c)), 9);
      ui.white.style.transition = 'none'; ui.white.style.opacity = String(Math.max(st < 0.5 ? 1 - st / 0.5 : 0, cut < 0.08 ? 0.85 * (1 - cut / 0.08) : 0));
      if (Math.abs(st - 0.75) < dt || Math.abs(st - 1.35) < dt) sound.turn();
    } else {
      // 2) impact: shockwave, flash, shake; she rises out of a crouch
      if (!landed) { landed = true; shake = 1.6; sound.crack(); sound.arrive(); trail.visible = core.visible = false; shock.visible = shock2.visible = true; shock.position.copy(LAND).setY(LAND.y + 0.08); shock2.position.copy(LAND).setY(LAND.y + 0.06); }
      const t2 = st - FALL;
      hero.setGlow(Math.max(0, 1 - t2 / 2.2)); hero.setPose(t2 < 1.1 ? 'brace' : null);
      shock.scale.setScalar(1 + t2 * 26); (shock.material as THREE.MeshBasicMaterial).opacity = Math.max(0, 0.7 - t2 / 1.4);
      shock2.scale.setScalar(1.2 + t2 * 4); (shock2.material as THREE.MeshBasicMaterial).opacity = Math.max(0, 0.35 - t2 * 0.8);
      ui.white.style.transition = 'none'; ui.white.style.opacity = String(Math.max(0, 0.7 - t2 * 4));
      if (t2 > 1.2) shock.visible = shock2.visible = false;
      // low hero angle, slowly circling as she stands
      if (t2 < 2.6) { const a = 2.2 + t2 * 0.35, r = 6.5 + t2 * 1.2; const cx = LAND.x + Math.sin(a) * r, cz = LAND.z + Math.cos(a) * r; camera.position.set(cx, Math.max(groundHeight(cx, cz) + 1.6, LAND.y + 1.4 + t2 * 0.4), cz); camera.lookAt(LAND.x, LAND.y + 1.1, LAND.z); }
      if (t2 > 0.6 && t2 < 0.7) line('Veyra', '6,000 years before the lights went out', 3.6);
    }
    if (st > FALL + 3.2 && !AVAL) { hero.setPose(null); startRoot(); }
    else if (st > FALL + 3.2) { hero.setPose(null); go('top'); tobi.root.visible = true; carry(false); tobi.root.position.copy(LAND).add(new THREE.Vector3(-3.2, 0, 2.4)); tobi.root.lookAt(LAND.x, tobi.root.position.y, LAND.z); tobi.pose = 'work'; }
  } else if (stage === 'root') rootTick(dt);
  else if (stage === 'top') {
    // the mountain: a boy gathering flint, a figure on the peak above, and the ground starting to move
    if (st > 0.3 && st < 0.4) { tobi.pose = 'talk'; say('Tobi', 'You fell out of the sky! Are you a star?', 2.6); }
    if (st > 2.8) { unt.root.visible = true; unt.root.position.copy(PEAK); unt.root.lookAt(LAND.x, PEAK.y, LAND.z); unt.pose = st > 3.6 ? 'power' : 'arms'; untRing.position.copy(PEAK).setY(PEAK.y + 0.05); (untRing.material as THREE.MeshBasicMaterial).opacity = 0.7; }
    if (st > 3.0 && st < 3.1) say('The Unturner', 'This valley was never meant to grow. Let it fall.', 2.6);
    if (st > 4.3 && st < 4.4) { sound.crack(); shake = 1.6; tobi.pose = 'brace'; line('The mountain is coming down', '', 2.2); }
    if (st > 5.0 && st < 5.1) { say('Tobi', 'My mother is down there!', 1.8); }
    if (st > 5.6) { unt.root.visible = false; (untRing.material as THREE.MeshBasicMaterial).opacity = 0; startRun(0); }
  } else if (stage === 'run') {
    const u = onPath(hero.pos.x, hero.pos.z).u;
    const r = aval.update(dt, wdt, hero.pos, u, time.mode === 'freeze', (x, z, rr, vx, vz) => { const b = rocks.add(x, z, rr, vx, vz, 0.6); b.v.y = 1.5; });
    for (const b of rocks.list) { if (!b.live) continue; if (b.p.y < hero.pos.y - 25) { b.live = false; b.mesh.visible = false; continue; }
      if (Math.hypot(b.p.x - hero.pos.x, b.p.z - hero.pos.z) < b.r + 0.45 && Math.abs(b.p.y - hero.pos.y - 0.9) < b.r + 0.9 && b.v.length() > 2 && wdt > 0) { failReason = 'crushed'; break; } }
    if (!failReason && r && r !== 'done') failReason = r;
    if (failReason) { go('fail'); sound.fail(); shake = 1; }
    else if (r === 'done') { go('runwon'); sound.win(); input.show(false); objective(''); aval.stop(); }
    if (u > 0.2 && u < 0.21 && !sayT) say('Tobi', 'Faster! It is right behind us!', 1.8);
  } else if (stage === 'runwon') {
    if (st < 0.1) { carry(false); tobi.pose = 'run'; line('Tobi is safe', 'The mountain stopped at the ridge', 3.2); }
    tobi.root.position.lerp(new THREE.Vector3(AMA_AT.x - 0.8, AMA_AT.y, AMA_AT.z + 0.4), Math.min(1, dt * 1.2)); tobi.root.lookAt(AMA_AT.x, tobi.root.position.y, AMA_AT.z);
    ama.pose = st < 2.2 ? 'talk' : 'yes'; ama.root.lookAt(tobi.root.position.x, ama.root.position.y, tobi.root.position.z);
    if (st > 1.6) tobi.pose = 'idle';
    if (st > 2.2 && st < 2.3) say('Ama', 'Tobi! You brought him down that? Through that?', 3);
    if (st > 5.4) { go('won'); }
  } else if (stage === 'walk') {
    ama.pose = amaD < 7 ? 'talk' : 'work'; // gathering flint until the Walker comes close
    beacon.position.copy(AMA_AT); (beacon.material as THREE.ShaderMaterial).uniforms.uA.value = Math.min(0.5, st * 0.3) * THREE.MathUtils.smoothstep(amaD, 8, 25);
    if (st > 40) { go('omen'); objective(''); } // the ridge does not wait forever
    if (amaD < 30 && st > 1 && !sayT) say('Ama', 'Flint here splits clean as ice. If the ridge would only give me more…', 3.6);
    if (amaD < 17) { go('omen'); objective(''); }
    if (stage !== 'walk') (beacon.material as THREE.ShaderMaterial).uniforms.uA.value = 0;
  } else if (stage === 'omen') {
    // the Unturner on the ridge
    unt.root.visible = st > 0.4 && st < 4.2; unt.pose = st > 1.6 ? 'power' : 'arms';
    unt.root.lookAt(AMA_AT.x, unt.root.position.y, AMA_AT.z);
    untRing.position.copy(RIDGE_TOP).setY(RIDGE_TOP.y + 0.05); (untRing.material as THREE.MeshBasicMaterial).opacity = st < 4.2 ? Math.min(1, st) * 0.6 : 0;
    if (st > 0.6 && st < 0.7) say('Ama', 'Who is that, up on the ridge?', 2.4);
    if (st > 2.6 && st < 2.7) { sound.crack(); shake = 0.6; }
    if (st > 4.0) { startWave(0); go('slide1'); }
  } else if (stage === 'slide1' || stage === 'slide2') {
    slide = Math.min(1, live / 3);
    ama.pose = 'brace';
    // teach Freeze: the first time, the world slows by itself until the player stops it
    if (!taught.freeze) {
      if (st > 1.2) { input.setPower('freeze', true); input.btn.freeze.classList.add('pulse'); time.scale = Math.min(time.scale, 0.015 + Math.max(0, 1 - (st - 1.2) * 1.5) * 0.985); hint('Tap FREEZE', 99); }
    } else input.btn.freeze.classList.remove('pulse');
    if (time.mode === 'freeze' && !taught.turn) hint('Red paths will kill. Tap a red stone to turn it.', 99);
    if (taught.turn && hintT > 50) hintT = 0.01;
    // collisions with Ama and the huts (only when the world runs)
    if (wdt > 0) for (const b of rocks.list) {
      if (!b.live) continue; const sp = b.v.length();
      // only a real hit counts: the stone has to reach her body, and she is thrown down by it (no crush hidden in dust)
      if (Math.hypot(b.p.x - AMA_AT.x, b.p.z - AMA_AT.z) < b.r + 0.3 && b.p.y - b.r < AMA_AT.y + 1.4 && sp > 1.5) { failReason = 'ama'; b.v.multiplyScalar(-0.12); b.v.y = 0; break; }
      for (const h of huts) if (Math.hypot(b.p.x - h.x, b.p.z - h.z) < b.r + 1.8 && sp > 2) { failReason = 'hut'; break; }
      if (failReason) break;
    }
    if (failReason) { go('fail'); sound.fail(); shake = 0.8; }
    else if (st > 3 && live === 0) {
      if (stage === 'slide1') { go('between'); say('Ama', 'The stones… they bent around me. You did that!', 3.4); }
      else { go('won'); sound.win(); }
    }
  } else if (stage === 'between') {
    ama.pose = st < 3.6 ? 'talk' : 'brace';
    if (st > 3.6 && st < 3.7) { sound.crack(); shake = 1; line('The whole face is going', '', 2); }
    if (st > 4.6) { startWave(1); go('slide2'); }
  } else if (stage === 'fail') {
    // the world holds on the moment of impact; Rewind is the way out
    // the impact plays out (she is knocked down) before time holds
    time.scale = failReason === 'ama' && st < 0.9 ? 0.25 : 0; if (failReason === 'ama') ama.pose = 'fall'; hero.lock(true); input.setPower('rewind', true, time.turns > 0); input.btn.rewind.classList.toggle('pulse', time.turns > 0);
    if (st < 0.1 && RUN_FAILS.has(failReason)) line(failReason === 'fell' ? 'The ground swallowed you both' : failReason === 'buried' ? 'The mountain caught you' : 'A boulder ran you down', 'Hold REWIND', 99);
    else if (st < 0.1) { line(failReason === 'ama' ? 'Ama is crushed' : failReason === 'escaped' ? 'He got away with her invention' : 'A hut is smashed, with a family inside', time.turns > 0 ? 'Hold REWIND' : 'No turns of time left. The moment starts again.', 99); }
    if (time.turns <= 0 && st > 2.6 && !RUN_FAILS.has(failReason)) { ui.line.classList.remove('on'); ui.sub.classList.remove('on'); if (failReason === 'escaped') { failReason = ''; startChase(); } else { failReason = ''; startWave(wave); go(wave === 0 ? 'slide1' : 'slide2'); } }
  } else if (stage === 'won') {
    ama.pose = st > 1 && st < 3.4 ? 'yes' : 'talk'; valley.band.setMood('cheer', AMA_AT);
    if (st < 0.1) say('Ama', 'You held the mountain in your hand.', 3.2);
    if (st > 3.4 && st < 3.5) say('Ama', 'Your hands were full of light. Teach me what you are.', 3.4);
    if (st > 7.4) { go('card'); showCard(); }
  } else if (stage === 'stones') stonesTick(dt);
  else if (stage === 'build') buildTick(dt);
  else if (stage === 'thief' || stage === 'chase') chaseTick(dt, wdt);
  else if (stage === 'caught') caughtTick(dt);
  else if (stage === 'jump') jumpTick(dt);
  else if (stage === 'home') homeTick(dt);

  if (stage !== 'fail') { hero.lock(stage === 'card' || stage === 'build' || stage === 'thief' || stage === 'caught' || stage === 'jump' || stage === 'end' || stage === 'omen'); input.btn.rewind.classList.remove('pulse'); if (failReason && stage !== 'won') failReason = ''; }
  if ((stage === 'slide1' || stage === 'slide2') && failReason === '') ui.line.classList.toggle('on', lineT > 0);
  if (stage === 'slide1' && st > 0.2 && st < 0.3) { input.setPower('rewind', taught.freeze, true); }
  if (stage === 'slide2' && st < 0.1) { input.setPower('rewind', true, true); }

  // ---- freeze tools: show the paths and let the Walker turn stones within reach ----
  const showPaths = Math.max(time.freeze, time.echo);
  if (showPaths > 0.02 && rocks.list.length) drawPaths(rocks.predict(6), showPaths); else drawPaths([], 0);
  let nearest: Boulder | null = null, nd = 1e9;
  for (const b of rocks.list) { if (!b.live) continue; const d = Math.hypot(b.p.x - hero.pos.x, b.p.z - hero.pos.z); if (d < nd) { nd = d; nearest = b; } }
  // the easy way: while time is stopped (or held for the lesson), TAP a stone and it turns itself to safety
  input.taps.length = 0;
  // a turn lands even if both thumbs lift together (Freeze ends in the same instant as the drag)
  if (time.mode === 'freeze' || (picked && pickedDrag?.done)) {
    const drag = input.activeDrag();
    if (drag && drag !== pickedDrag && time.mode === 'freeze') {
      // a new drag: did it start on a stone?
      pickedDrag = drag; picked = null;
      const r = screenRay(drag.x0, drag.y0); const hits = r.intersectObjects(rocks.list.filter((b) => b.live).map((b) => b.mesh));
      let best: Boulder | null = null;
      if (hits.length) { let o: THREE.Object3D | null = hits[0].object; while (o && !o.userData.boulder) o = o.parent; best = (o?.userData.boulder as Boulder) || null; }
      else { // forgiving: the stone nearest the touch on screen
        let bd = 70; for (const b of rocks.list) { if (!b.live) continue; const v = b.p.clone().project(camera); const sx = (v.x + 1) / 2 * innerWidth, sy = (1 - v.y) / 2 * innerHeight; const d = Math.hypot(sx - drag.x0, sy - drag.y0); if (d < bd) { bd = d; best = b; } } }
      if (best) { if (Math.hypot(best.p.x - hero.pos.x, best.p.z - hero.pos.z) <= REACH) { picked = best; input.lockLook = true; } else { hint('Too far. Run closer: the Walker must touch the moment.', 2.2); input.lockLook = true; } }
    }
    if (picked && pickedDrag) {
      const g = groundAt(pickedDrag.x, pickedDrag.y, picked.p.y);
      if (g) {
        const d = g.sub(picked.p).setY(0);
        if (d.length() > 0.8) {
          arrow.visible = true; arrow.position.set(picked.p.x, picked.p.y - picked.r + 0.3, picked.p.z); arrow.rotation.y = Math.atan2(d.x, d.z);
          // preview the turn while dragging
          if (pickedDrag.done) {
            const idx = rocks.list.indexOf(picked);
            rocks.turn(picked, d); sound.turn(); turnsUsed++; taught.turn = true;
            const pth = rocks.predict(6)[idx]; const kills = pth.some((pt) => Math.hypot(pt.x - AMA_AT.x, pt.z - AMA_AT.z) < picked!.r + 0.8 || huts.some((h) => Math.hypot(pt.x - h.x, pt.z - h.z) < picked!.r + 2.0));
            const sc = (window as any).__tw.screen(picked.p.x, picked.p.y + picked.r + 1, picked.p.z);
            if (!kills) { combo++; saved++; pop(sc[0], sc[1], combo > 1 ? `SAVED ×${combo === 13 ? 12 : combo}` : 'SAVED', '#9ff0e6'); } else { combo = 0; pop(sc[0], sc[1], 'STILL DEADLY', '#ff6a4a'); }
            picked = null; arrow.visible = false;
          }
        } else if (pickedDrag.done) { picked = null; arrow.visible = false; }
      }
    }
    if (!input.activeDrag()) { arrow.visible = false; picked = null; input.lockLook = false; }
  } else { arrow.visible = false; picked = null; }
  // reach ring under the nearest stone while frozen
  if (nearest && time.freeze > 0.3) {
    reach.position.set(nearest.p.x, groundHeight(nearest.p.x, nearest.p.z) + 0.1, nearest.p.z); reach.scale.setScalar(nearest.r * 1.4);
    (reach.material as THREE.MeshBasicMaterial).opacity = nd <= REACH ? 0.9 : 0.25;
  } else (reach.material as THREE.MeshBasicMaterial).opacity = 0;
  hero.setGlow(Math.max(stage === 'arrive' ? hero.root.scale.x * 0 : 0, time.freeze, time.rewind, time.echo));

  // ---- screen ----
  if (shake > 0) { camera.position.x += (Math.random() - 0.5) * shake * 0.35; camera.position.y += (Math.random() - 0.5) * shake * 0.25; shake = Math.max(0, shake - dt * 1.2); }
  post.u.uFreeze.value = time.freeze; post.u.uRewind.value = time.rewind; post.u.uEcho.value = time.echo;
  input.hud(time.energy, time.turns, time.mode === 'freeze');
  sound.update(time.scale, slide);
  if (lineT > 0 && lineT < 50) { lineT -= dt; if (lineT <= 0) { ui.line.classList.remove('on'); ui.sub.classList.remove('on'); } }
  if (sayT > 0) { sayT -= dt; if (sayT <= 0) { ui.say.classList.remove('on'); sayT = 0; } }
  if (hintT > 0 && hintT < 50) { hintT -= dt; if (hintT <= 0) ui.hint.classList.remove('on'); }
  if (hintT >= 50 && !(stage === 'slide1' || stage === 'slide2')) { hintT = 0; ui.hint.classList.remove('on'); }
  if (taught.freeze && ui.hint.textContent === 'Tap FREEZE') { hintT = 0; ui.hint.classList.remove('on'); }
  if (taught.turn && ui.hint.textContent?.startsWith('Red paths')) { hintT = 0; ui.hint.classList.remove('on'); }
  // review captures (tools/art capture scripts) can steer the lens; unused in play
  const cine = (window as any).__cine; if (cine) cine(camera, clock);
  post.render(clock);
  requestAnimationFrame(tick);
}

function card(k: string, title: string, stars: number, sub: string, stats: string, cont: string | null, onCont: () => void) {
  ui.card.querySelector('.k')!.textContent = k;
  ui.card.querySelector('.t')!.innerHTML = `${title}${stars ? `<div class="stars">${'★'.repeat(stars)}<span>${'★'.repeat(3 - stars)}</span></div>` : ''}`;
  ui.card.querySelector('.s')!.textContent = sub;
  ui.card.querySelector('.n')!.textContent = stats;
  const r = ui.card.querySelector('.r')! as HTMLElement;
  r.innerHTML = (cont ? `<button class="cta" id="cont">${cont}</button> ` : '') + '<button class="cta ghost" id="share">Challenge a friend</button>';
  r.querySelector('#cont')?.addEventListener('pointerdown', (e) => { e.stopPropagation(); ui.card.classList.remove('on'); onCont(); });
  r.querySelector('#share')!.addEventListener('pointerdown', async (e) => {
    e.stopPropagation();
    const total = moment1.stars + (moment2Stars || 0);
    const url = `${location.origin}${location.pathname}?beat=${moment1.stars}-${moment1.secs}`;
    const text = `I saved Ama with ${'★'.repeat(moment1.stars)}${total > moment1.stars ? ` and earned ${total} stars` : ''}. Beat my run in Turnwater.`;
    try { if (navigator.share) await navigator.share({ title: 'Turnwater', text, url }); else { await navigator.clipboard.writeText(`${text} ${url}`); pop(innerWidth / 2, innerHeight * 0.75, 'LINK COPIED', '#E8A33D'); } } catch { /* closed */ }
  });
  ui.card.classList.add('on'); input.show(false); objective('');
}
const moment1 = { stars: 1, secs: 0 }; let moment2Stars = 0;
function fmtTime(secs: number) { return `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, '0')}`.replace(/\b13\b/g, '12+1'); }
function showCard() {
  const secs = Math.round((performance.now() - slideStart) / 1000);
  const stars = 1 + (rewinds === 0 ? 1 : 0) + (freezes <= 3 ? 1 : 0);
  moment1.stars = stars; moment1.secs = secs;
  const fmt = (n: number) => (n === 13 ? '12+1' : String(n));
  const best = JSON.parse(localStorage.getItem('tw_best_m1') || 'null');
  if (!best || stars > best.stars || (stars === best.stars && secs < best.secs)) localStorage.setItem('tw_best_m1', JSON.stringify({ stars, secs }));
  const why = [rewinds === 0 ? '★ no rewinds' : '☆ use no rewinds', freezes <= 3 ? '★ three freezes or fewer' : '☆ three freezes or fewer'].join('  ·  ');
  card('VEYRA · YEAR 0 · MOMENT ONE', 'Ama lives', stars, 'Someone on the ridge wanted her dead before she could make anything. What will she invent, now that she lives?',
    `${fmt(saved)} saves  ·  ${fmtTime(secs)}  ·  ${why}`, 'Next: Two Stones', startStones);
}

// ---------- moment two: Two Stones ----------
let futures: Future[] = []; loadFutures().then((f) => (futures = f));
let stones: ReturnType<typeof makeStones> | null = null; let echoSeen = false; let m2Start = 0;
function startStones() {
  go('stones'); input.show(true); time.reset(3); rewinds = 0;
  rocks.list.forEach((b) => (b.live = false));
  valley.band.setMood('calm');
  ama.pose = 'idle'; ama.root.lookAt(hero.pos.x, ama.root.position.y, hero.pos.z);
  stones = makeStones(scene, futures); stones.show(); m2Start = performance.now();
  input.setPower('echo', true); input.setPower('freeze', false); input.setPower('rewind', false);
  say('Ama', 'You can see what is coming. Show me what we could become.', 3.6);
  objective('Hold ECHO to see the futures'); input.btn.echo.classList.add('pulse');
}
function stonesTick(dt: number) {
  if (!stones) return;
  if (time.echo > 0.5 && !echoSeen) { echoSeen = true; input.btn.echo.classList.remove('pulse'); objective('Bring Ama the two things for one future'); hint('Each future needs two things. Choose one, and the others fade.', 4); }
  const got = stones.update(clock, time.echo, hero.pos, camera);
  if (got) { pop(innerWidth / 2, innerHeight * 0.4, got.toUpperCase(), '#E8A33D'); sound.turn();
    if (stones.carried.length === 1) { const f = futures.find((x) => x.need === stones!.chosen)!; say('Ama', `To ${f.why}? Bring the other one.`, 3); }
    if (stones.carried.length === 2) objective('Take them to Ama'); }
  if (stones.carried.length === 2 && Math.hypot(hero.pos.x - AMA_AT.x, hero.pos.z - AMA_AT.z) < 2.6) startBuild();
  void dt;
}
let build: ReturnType<typeof makeBuild> | null = null; let chosen: Future | null = null;
function startBuild(pick?: Future) {
  chosen = pick || futures.find((x) => x.need === stones!.chosen) || null; if (!chosen) return;
  stones!.hide(); go('build'); objective(''); input.show(false);
  const w = chosen.snaps[0].works[0];
  const at = new THREE.Vector3(AMA_AT.x - 1.4, 0, AMA_AT.z + 1.6); at.y = groundHeight(at.x, at.z);
  build = makeBuild(scene, chosen.need, w.design, at, chosen.need === 'tower' ? 0.25 : 2.5);
  ama.pose = 'fix'; sound.arrive();
}
function buildTick(dt: number) {
  if (!build || !chosen) return;
  build.set(Math.min(1, st / 5));
  if (st < 0.1) say('Ama', 'Watch.', 1.6);
  if (st > 5 && st < 5.1) { const w = chosen.snaps[0].works[0]; sound.win(); ama.pose = 'yes';
    line(`"${chosen.their_word}"`, plain(w.said), 4.5); }
  if (st > 5.6 && st < 5.7) hint('Ama invented it from what you brought. The engine judged it with real physics.', 4);
  if (st > 9.6) startThief();
  void dt;
}

// ---------- moment three: the Unturner ----------
const chase = makeChase();
let us = 0, blinkT = 0, nextBlink = 0; const BLINK = 9;
const blinkMark = new THREE.Mesh(new THREE.RingGeometry(0.5, 1.4, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x8a5cff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
scene.add(blinkMark);
const unRew = { save: () => [us, blinkT], load: (s: unknown) => { const a = s as number[]; us = a[0]; blinkT = a[1]; } };
function startThief() {
  go('thief'); input.show(false);
  unt.root.visible = true; unt.root.position.copy(chase.at(0)); unt.pose = 'idle';
  untRing.position.copy(unt.root.position).setY(unt.root.position.y + 0.05); (untRing.material as THREE.MeshBasicMaterial).opacity = 0.7;
  sound.crack(); shake = 0.5;
}
function startChase() {
  // he blinks away the moment the chase starts: a 16 m head start, so catching him takes Freeze and a good line
  us = 16; blinkT = 0; nextBlink = 3.2; untRing.position.copy(unt.root.position); (untRing.material as THREE.MeshBasicMaterial).opacity = 0.9; sound.unfreeze();
  time.clearTrack(); time.track(hero.rew); time.track(unRew); time.reset(Math.max(1, time.turns));
  go('chase'); input.show(true); input.setPower('freeze', true); input.setPower('echo', true); input.setPower('rewind', true);
  objective('Catch the Unturner'); hint('He blinks ahead. ECHO shows where. FREEZE only slows him.', 4);
  if (build) build.obj.visible = false;
}
function chaseTick(dt: number, wdt: number) {
  if (stage === 'thief') {
    unt.root.lookAt(AMA_AT.x, unt.root.position.y, AMA_AT.z); unt.pose = st > 1.4 ? 'cast' : 'power';
    if (st > 0.3 && st < 0.4) say('The Unturner', 'Not this one. Not again.', 2.4);
    if (st > 2.2 && st < 2.3) { if (build) build.obj.visible = false; ama.pose = 'hit'; sound.rewind(); }
    if (st > 3.0) startChase();
    return;
  }
  // he is half outside time: Freeze slows him to a third, Echo still shows where he will reappear
  const myDt = time.mode === 'freeze' ? dt * 0.35 : time.mode === 'rewind' ? 0 : wdt;
  if (time.mode !== 'rewind') {
    us += 5.4 * myDt; blinkT += myDt;
    if (blinkT > nextBlink) { blinkT = 0; us += BLINK; sound.unfreeze(); untRing.position.copy(chase.at(us)); (untRing.material as THREE.MeshBasicMaterial).opacity = 0.8; }
  }
  const p = chase.at(us), ahead = chase.at(us + 1);
  unt.root.position.copy(p); unt.root.lookAt(ahead.x, p.y, ahead.z); unt.pose = 'run';
  (untRing.material as THREE.MeshBasicMaterial).opacity *= 0.94;
  // Echo: where he will blink to next
  const nb = chase.at(us + 5.4 * (nextBlink - blinkT) + BLINK);
  blinkMark.position.copy(nb).setY(nb.y + 0.08); (blinkMark.material as THREE.MeshBasicMaterial).opacity = Math.max(time.echo, 0.15) * 0.9;
  const d = Math.hypot(hero.pos.x - p.x, hero.pos.z - p.z);
  if (d < 2.0) { go('caught'); sound.win(); objective(''); input.show(false); hero.setPose('power'); return; }
  if (us >= chase.L - 0.5) { failReason = 'escaped'; go('fail'); sound.fail(); }
}
function caughtTick(dt: number) {
  unt.pose = st < 3.6 ? 'no' : 'power'; unt.root.lookAt(hero.pos.x, unt.root.position.y, hero.pos.z);
  if (st < 0.1) say('The Unturner', 'You cannot hold every moment, Walker. I have all of them.', 3.6);
  if (st > 3.8 && st < 3.9) { untRing.position.copy(unt.root.position); (untRing.material as THREE.MeshBasicMaterial).opacity = 1; sound.rewind(); }
  if (st > 4.2) unt.root.visible = false;
  if (st > 4.6 && st < 4.7) { hero.setPose(null); line('He dropped it', 'Ama’s invention is back in her hands.', 3); }
  if (st > 7.5) startJump();
  void dt;
}

// ---------- the jump: 400 years ----------
let village: THREE.Group | null = null;
function startJump() {
  go('jump'); blinkMark.visible = false; objective(''); input.show(false);
  if (chosen) village = makeFutureVillage(scene, chosen, valley.kit);
  line('400 years later', '', 5);
}
function jumpTick(dt: number) {
  if (village?.visible) village.userData.update?.(dt, clock);
  // the camera rises over the valley; the camp is replaced by what the choice grew into
  const k = Math.min(1, st / 6);
  if (st < 2.95) { camera.position.set(CAMP.x + 40 - k * 10, 12 + k * 30, CAMP.z + 40 - k * 5); camera.lookAt(CAMP.x, 2 + k * 3, CAMP.z); }
  else { // after the flash: down into the street of the village they became, gliding along it
    const t2 = Math.min(1, (st - 2.95) / 10), e = t2 * t2 * (3 - 2 * t2);
    camera.position.set(CAMP.x - 30 + e * 34, 9 - e * 4, CAMP.z + 3.5 - e * 1.5); camera.lookAt(CAMP.x + 4 + e * 24, 2.2, CAMP.z - 1);
  }
  ui.white.style.transition = 'none';
  const flash = st > 2.5 && st < 3.4 ? 1 - Math.abs(st - 2.95) / 0.45 : 0; ui.white.style.opacity = String(Math.max(0, flash));
  if (st > 2.95 && village && !village.visible) { village.visible = true; for (const c of valley.camp.children) c.visible = !!c.userData.keep; valley.band.setMood('calm'); } // the old camp is gone, 400 years on
  if (st > 7 && st < 7.1 && chosen) {
    const last = chosen.snaps[chosen.snaps.length - 1]; const w = last.works[0];
    line(`They call it "${chosen.their_word}"`, `${plain(w.said)}${last.verdict === 'possibly new' ? '. Nothing like it on Earth' : ''}`, 6);
  }
  if (st > 14) {
    go('end');
    const secs = Math.round((performance.now() - m2Start) / 1000);
    moment2Stars = 1 + (time.turns >= 2 ? 1 : 0) + (secs < 150 ? 1 : 0);
    const g = chosen!; const first = g.snaps[0], last = g.snaps[g.snaps.length - 1];
    card('VEYRA · CHAPTER ONE COMPLETE', 'The First Spark', moment2Stars,
      `${g.groups.map((x) => x[0].toUpperCase() + x.slice(1)).join(', ')} and their children kept improving the ${g.their_word} for 400 years. Choose a different future and Veyra grows differently. Era II opens 21 December.`,
      `Then: ${plain(first.works[0]?.said || '')}. Now: ${plain(last.works[0]?.said || '')}.`, 'See your people', () => { foundHome(chosen); location.href = location.pathname + '?home'; });
  }
  void dt;
}

// ---------- Skip: lets a reviewer (or a stuck player) move on to the next moment ----------
const skipBtn = document.createElement('button'); skipBtn.textContent = 'Skip ›';
skipBtn.style.cssText = 'position:fixed;top:calc(12px + env(safe-area-inset-top));right:12px;z-index:30;padding:8px 14px;border-radius:999px;border:1px solid rgba(244,241,234,.35);background:rgba(7,11,20,.45);color:#F4F1EA;font:600 13px system-ui,sans-serif;letter-spacing:.06em;display:none';
document.body.appendChild(skipBtn);
skipBtn.addEventListener('pointerdown', (e) => {
  e.stopPropagation(); e.preventDefault(); sound.resume();
  ui.line.classList.remove('on'); ui.sub.classList.remove('on'); lineT = 0; ui.hint.classList.remove('on'); hintT = 0;
  hero.lock(false); hero.setPose(null); time.setFreeze(false); time.scale = 1; failReason = '';
  trail.visible = core.visible = shock.visible = shock2.visible = false;
  if (stage === 'opening') { arrive(); return; }
  if (stage === 'arrive' && !AVAL) { hero.setPose(null); hero.place(LAND.x, LAND.z, 0.9); startRoot(); return; }
  if (stage === 'root') { ghost.g.visible = false; R.reveal = 0; renderer.toneMappingExposure = 0.85; unt.root.visible = false; (untRing.material as THREE.MeshBasicMaterial).opacity = 0; R.phase = 9; go('walk'); input.setPower('freeze', true); input.setPower('rewind', true); input.setPower('echo', true); objective('Find Ama at the foot of the ridge'); return; }
  if (stage === 'arrive' || stage === 'top' || stage === 'run' || (stage === 'fail' && RUN_FAILS.has(failReason))) { aval.stop(); rocks.clear(); unt.root.visible = false; failReason = ''; hero.place(AMA_AT.x - 3, AMA_AT.z + 2, -1.2); go('runwon'); return; }
  if (['walk', 'omen', 'slide1', 'between', 'slide2'].includes(stage) || (stage === 'fail' && wave >= 0 && !unt.root.visible)) {
    rocks.clear(); unt.root.visible = false; taught.freeze = taught.turn = true; go('won'); return; }
  if (stage === 'won' || stage === 'card') { ui.card.classList.remove('on'); startStones(); return; }
  if (stage === 'stones') { const f = futures.find((x) => x.need === 'roller') || futures[0]; if (f) { hero.place(AMA_AT.x - 2.2, AMA_AT.z + 0.6, Math.PI / 2); startBuild(f); } return; }
  if (stage === 'build') { startThief(); return; }
  if (stage === 'thief' || stage === 'chase' || stage === 'fail') { const p2 = unt.root.position; hero.place(p2.x - 1.5, p2.z, Math.PI / 2); go('caught'); objective(''); input.show(false); return; }
  if (stage === 'caught') { startJump(); return; }
  if (stage === 'jump') { st = 14.5; return; }
});
function skipVisible() { skipBtn.style.display = ['title', 'home', 'end'].includes(stage) ? 'none' : ''; }

// ---------- Your People: the band you saved, growing while you are away ----------
let settlement: ReturnType<typeof makeSettlement> | null = null; let homePanel: HTMLDivElement | null = null;
function enterHome() {
  const h = loadHome(); if (!h) return;
  h.visits++; localStorage.setItem('tw_home', JSON.stringify(h));
  ui.tap.classList.remove('on'); post.setView(scene, camera); opening = null; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.85; input.show(false); objective('');
  const f = futures.find((x) => x.need === h.invention) || null;
  settlement = makeSettlement(scene, h, f); valley.band.setMood('calm'); go('home');
  const G = settlement.G;
  const d = homePanel = document.createElement('div');
  d.style.cssText = 'position:fixed;left:0;right:0;bottom:calc(18px + env(safe-area-inset-bottom));margin:0 auto;width:min(92vw,520px);padding:16px 18px;border-radius:18px;background:rgba(7,11,20,.72);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);color:#F4F1EA;font:15px/1.45 system-ui,sans-serif;text-align:center;z-index:20';
  const next = G.nextMins ? `Someone new arrives in about ${G.nextMins} minutes.` : 'They are settled for now.';
  d.innerHTML = `<div style="font:700 11px system-ui;letter-spacing:.35em;color:#3FB8AF">YOUR PEOPLE</div>
    <div style="font:600 22px Georgia,serif;margin:6px 0 2px">Ama's band</div>
    <div style="color:#E8A33D">${G.pop} people · ${G.homes} longhouse${G.homes === 1 ? '' : 's'} · ${G.fields} field${G.fields === 1 ? '' : 's'}${h.word ? ` · the ${h.word} in daily use` : ''}</div>
    <div style="margin-top:8px;opacity:.85">They live and grow while you are away. ${next}</div>
    <div style="margin-top:14px;display:flex;gap:10px;justify-content:center"><button class="cta" id="h-play">Play the chapter</button><button class="cta ghost" id="h-share">Show a friend</button></div>`;
  document.body.appendChild(d);
  d.querySelector('#h-play')!.addEventListener('pointerdown', (e) => { e.stopPropagation(); location.href = location.pathname + '?go&skip'; });
  d.querySelector('#h-share')!.addEventListener('pointerdown', async (e) => { e.stopPropagation(); const text = `My people on Veyra: ${G.pop} and growing. Turnwater.`; try { if (navigator.share) await navigator.share({ title: 'Turnwater', text, url: location.origin + location.pathname }); else await navigator.clipboard.writeText(text); } catch { /* closed */ } });
}
function homeTick(dt: number) {
  settlement?.update(dt);
  const a = clock * 0.04; // a slow drone's-eye circle over the camp
  camera.position.set(CAMP.x + Math.sin(a) * 34, CAMP.y + 15, CAMP.z + Math.cos(a) * 34); camera.lookAt(CAMP.x, CAMP.y + 1, CAMP.z);
}

// a friend's challenge: show it on the title screen
const beat = q.get('beat')?.match(/^([1-3])-(\d{1,4})$/);
if (beat) { const s2 = +beat[2]; const d = document.createElement('div'); d.className = 'beat'; d.textContent = `A friend saved Ama with ${'★'.repeat(+beat[1])} in ${Math.floor(s2 / 60)}:${String(s2 % 60).padStart(2, '0')}. Beat it.`.replace(/\b13\b/g, '12+1'); ui.tap.appendChild(d); }

requestAnimationFrame((t) => { prev = t; tick(t); });
ui.tap.classList.add('on');
if (q.has('go')) begin();
else if (q.has('home') && loadHome()) loadFutures().then((f) => { futures = f; enterHome(); });
else if (loadHome()) { // returning players: their people are one tap away from the title
  const b = document.createElement('button'); b.className = 'cta ghost'; b.textContent = `Your People · ${growth(loadHome()!).pop}`;
  b.style.cssText = 'position:absolute;left:50%;top:calc(7vh + env(safe-area-inset-top));transform:translateX(-50%);pointer-events:auto;white-space:nowrap';
  b.addEventListener('pointerdown', (e) => { e.stopPropagation(); sound.start(); sound.resume(); loadFutures().then((f) => { futures = f; enterHome(); }); });
  ui.tap.appendChild(b);
}
// test hooks for automated play-throughs
(window as any).__tw = { aval, tobi, fx: { trail, core, shock, shock2 }, dbg: () => ({ picked: picked ? rocks.list.indexOf(picked) : -1, done: pickedDrag?.done, g: picked && pickedDrag ? groundAt(pickedDrag.x, pickedDrag.y, picked.p.y)?.sub(picked.p).setY(0).length() : null }), hero, rocks, time, valley, startWave, startStones, startBuild, startThief, startChase, startJump, get stones() { return stones; }, get futures() { return futures; }, SPOTS, chase, get us() { return us; }, WAVES, huts, get stage() { return stage; }, go, begin, AMA_AT, camera, input,
  screen: (x: number, y: number, z: number) => { const v = new THREE.Vector3(x, y, z).project(camera); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; } };
if ('serviceWorker' in navigator && import.meta.env.PROD) addEventListener('load', () => navigator.serviceWorker.register(import.meta.env.BASE_URL + 'sw.js', { scope: import.meta.env.BASE_URL }).catch(() => {}));
