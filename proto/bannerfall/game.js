// BANNERFALL prototype: one-thumb army brawler. Static, offline; three via import map, realistic crowd from crowd.js.
import * as THREE from 'three';
import { Crowd } from './crowd.js';
import { hgt, rand, fadeU, makeWorld, makeGround, makeScenery, makeFort, Particles, Storm, Cloth, bannerTexture, Sound } from './look.js';

const Q = new URLSearchParams(location.search);
const STEP = Q.has('step') ? Math.max(1, +Q.get('step') || 1) : 0; // debug: fixed 1/60 substeps per frame
const $ = (id) => document.getElementById(id);
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);

// ---------- constants ----------
const MAXU = 3000, MAXC = 700, VILL = -1, DEAD = -2, PLAYER = 0, NA = 8;
const PLAY_R = 72, MATCH = 90, FOG_AT = 60, FORT_R = 13, CHOICE_AT = 20;
const CELL = 2, GN = 90, GOFF = 90; // grid 180 m / 2 m
const DMG = 3.2, SEP = 0.7;
const NAMES = ['YOU', 'Brakk', 'Kaito_77', 'LunaRex', 'xXVeraXx', 'Mossy', 'TideBreaker', 'Nyx_9'];
const COLS = [0xe0a81c, 0xc0262e, 0x2a5fd0, 0x7a3fc8, 0x14a8a0, 0xd8508f, 0xe06a16, 0x30344c];
const CAMPS = [[-40, 28], [40, 28], [-38, -36], [38, -36]];
const CAMP_R = 7;
const DRESS = COLS.map((c) => ({ coat: c, gear: 0x2e241a }));

// ---------- world ----------
const W = await makeWorld(document.body);
const { renderer, scene } = W;
const camera = new THREE.PerspectiveCamera(46, innerWidth / innerHeight, 0.5, 900);
addEventListener('resize', () => { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); });
const groundU = makeGround(scene, CAMPS);
const okSpot = (x, z) => Math.hypot(x, z) > 24 && CAMPS.every(([cx, cz]) => Math.hypot(x - cx, z - cz) > 12) && !(Math.abs(x) < 14 && z > 22);
const fort = makeFort(scene);
const [crowd] = await Promise.all([Crowd.load('assets/army.bin', { max: MAXU + MAXC + 16, shadowFar: 60 }), makeScenery(scene, CAMPS, okSpot)]);
scene.add(crowd.group);
const dust = new Particles(scene, 1400), smoke = new Particles(scene, 700), storm = new Storm(scene), sound = new Sound();
const WIND = [-0.8, 0, 0.3];

// camps: ring decal, capture arc, a cloth flag that is raised when taken
const ringGeo = new THREE.RingGeometry(CAMP_R - 0.25, CAMP_R, 64).rotateX(-Math.PI / 2);
const teamTex = COLS.map((c, i) => bannerTexture(c, i)), plainTex = bannerTexture(0xd8d0bc, 7);
const poleGeo = new THREE.CylinderGeometry(0.06, 0.09, 1, 6).translate(0, 0.5, 0), poleMat = new THREE.MeshStandardMaterial({ color: 0x4a3220, roughness: 0.8 });
const goldMat = new THREE.MeshStandardMaterial({ color: 0xe8b440, metalness: 0.8, roughness: 0.35 });
const camps = CAMPS.map(([x, z]) => {
  const y = hgt(x, z);
  const ring = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.45, depthWrite: false }));
  const arc = new THREE.Mesh(new THREE.RingGeometry(CAMP_R - 0.1, CAMP_R + 1.1, 64, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85, depthWrite: false }));
  const pole = new THREE.Mesh(poleGeo, poleMat); pole.scale.set(1, 6, 1); pole.castShadow = true;
  ring.position.set(x, y + 0.15, z); arc.position.set(x, y + 0.2, z); pole.position.set(x, y, z); ring.renderOrder = arc.renderOrder = 2;
  const cloth = new Cloth(scene, 1.7, 1.1, 9, 6, plainTex); cloth.place(x, y + 2.2, z);
  scene.add(ring, arc, pole);
  return { x, z, y, owner: -1, cap: -1, capT: 0, spawnT: 0, pop: 1, sx: 0, sy: 0, ring, arc, cloth, shown: -2 };
});

// ---------- units (sim arrays; bodies live in the crowd) ----------
const ux = new Float32Array(MAXU), uz = new Float32Array(MAXU), uvx = new Float32Array(MAXU), uvz = new Float32Array(MAXU);
const uqx = new Float32Array(MAXU), uqz = new Float32Array(MAXU), uyaw = new Float32Array(MAXU), uhp = new Float32Array(MAXU), upop = new Float32Array(MAXU);
const ut = new Float32Array(MAXU), ufire = new Float32Array(MAXU), uflash = new Float32Array(MAXU), uthrow = new Float32Array(MAXU), ufight = new Float32Array(MAXU);
const ua = new Int8Array(MAXU), uhit = new Int8Array(MAXU), cid = new Int32Array(MAXU).fill(-1), ckind = new Int8Array(MAXU);
const cellHead = new Int32Array(GN * GN), cellNext = new Int32Array(MAXU), freeList = new Int32Array(MAXU);
let freeN = 0, hiN = 0, villN = 0;
// corpses: falling or thrown bodies that dissolve after a few seconds
const kc = { id: new Int32Array(MAXC).fill(-1), x: new Float32Array(MAXC), y: new Float32Array(MAXC), z: new Float32Array(MAXC), yaw: new Float32Array(MAXC), t: new Float32Array(MAXC), mode: new Int8Array(MAXC),
  vx: new Float32Array(MAXC), vy: new Float32Array(MAXC), vz: new Float32Array(MAXC), ax: new Float32Array(MAXC), az: new Float32Array(MAXC), ang: new Float32Array(MAXC), w: new Float32Array(MAXC) };
let kcNext = 0;

function spawnUnit(a, x, z) {
  let i;
  if (freeN > 0) i = freeList[--freeN]; else if (hiN < MAXU) i = hiN++; else return -1;
  ua[i] = a; ux[i] = x; uz[i] = z; uvx[i] = uvz[i] = 0; uhp[i] = 1; upop[i] = 1; uhit[i] = -1; ut[i] = Math.random() * 4; ufire[i] = 0; uthrow[i] = 0; ufight[i] = 0;
  uqx[i] = Math.random() - 0.5; uqz[i] = Math.random() - 0.5; uyaw[i] = rand(0, 6.28);
  if (a === VILL) villN++;
  return i;
}
// how: 0 vanish, 1 fall, 2 thrown away from (fx, fz)
function killUnit(i, how, fx, fz) {
  if (ua[i] === VILL) villN--;
  ua[i] = DEAD; freeList[freeN++] = i;
  const id = cid[i]; cid[i] = -1; if (id < 0) return;
  if (how === 0) { crowd.remove(id); return; }
  const k = kcNext; kcNext = (kcNext + 1) % MAXC; if (kc.id[k] >= 0) crowd.remove(kc.id[k]);
  kc.id[k] = id; kc.x[k] = ux[i]; kc.z[k] = uz[i]; kc.y[k] = hgt(ux[i], uz[i]); kc.yaw[k] = uyaw[i]; kc.t[k] = 0; kc.mode[k] = how;
  if (how === 2) {
    const dx = ux[i] - fx, dz = uz[i] - fz, l = Math.hypot(dx, dz) || 1, sp = rand(4, 9);
    kc.vx[k] = dx / l * sp; kc.vz[k] = dz / l * sp; kc.vy[k] = rand(5, 10); kc.y[k] += 1; kc.ax[k] = -dz / l; kc.az[k] = dx / l; kc.ang[k] = 0; kc.w[k] = rand(5, 11);
  }
}

// ---------- armies & banners ----------
const armies = [];
for (let a = 0; a < NA; a++) {
  const pole = new THREE.Mesh(poleGeo, poleMat); pole.castShadow = true;
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 8), goldMat); knob.castShadow = true;
  scene.add(pole, knob);
  const cloth = new Cloth(scene, 2.5, 1.65, 12, 8, teamTex[a]);
  const lb = document.createElement('div'); lb.className = 'lb' + (a === PLAYER ? ' me' : '');
  lb.style.background = '#' + new THREE.Color(COLS[a]).getHexString();
  $('labels').appendChild(lb);
  const arw = document.createElement('div'); arw.className = 'arw'; $('labels').appendChild(arw);
  armies.push({ id: a, name: NAMES[a], pole, knob, cloth, lb, arw, lbKey: -1, lbW: 60, rad: 1, sx: 0, sy: 0, leader: -1, lt: 0,
    x: 0, z: 0, hx: 0, hz: -1, mv: false, tx: 0, tz: 0, n: 0, alive: true, fall: 0, think: 0, lastHit: -1, weak: false, spd: 7, weapon: '', volT: 2, lean: 0 });
}
const ux3 = new THREE.Vector3(), up3 = new THREE.Vector3(0, 1, 0);

// ---------- state ----------
const G = { norender: Q.has('norender'), t: 0, started: false, over: false, paused: false, choice: 0, fogR: 999, place: 0, frames: 0, fps: 60, armies, camps, clashT: -9, log: [] };
window.G = G;
G.nearVill = (x, z) => { let bi = -1, bd = 1e9; for (let i = 0; i < hiN; i++) if (ua[i] === VILL) { const d = (ux[i] - x) ** 2 + (uz[i] - z) ** 2; if (d < bd) { bd = d; bi = i; } } return bi < 0 ? [0, 0] : [ux[bi], uz[bi]]; }; // test hook
let tickAcc = 0, tickT = 0, shake = 0;
const pairN = new Int32Array(64), pairX = new Float32Array(64), pairZ = new Float32Array(64), pairLast = new Float32Array(64), pairFx = new Float32Array(64);

function reset() {
  for (let i = 0; i < hiN; i++) if (cid[i] >= 0) { crowd.remove(cid[i]); cid[i] = -1; }
  for (let k = 0; k < MAXC; k++) if (kc.id[k] >= 0) { crowd.remove(kc.id[k]); kc.id[k] = -1; }
  ua.fill(DEAD); freeN = 0; hiN = 0; villN = 0; dust.clear(); smoke.clear(); campedByYou = false;
  pairLast.fill(-99); pairFx.fill(0);
  Object.assign(G, { t: 0, log: [], started: false, over: false, paused: false, choice: 0, fogR: 999, place: 0, clashT: -9 });
  tickAcc = 0; prevRank = 8;
  $('end').classList.remove('show'); $('hand').style.display = ''; $('feed').innerHTML = ''; $('horn').style.opacity = 0; $('choice').classList.remove('show'); $('wep').style.display = 'none';
  for (const c of camps) { c.owner = -1; c.cap = -1; c.capT = 0; c.spawnT = 0; c.pop = 1; }
  const spots = [[0, 48], [15, 27], [-55, 12], [52, -10], [-20, -55], [26, -56], [-50, -50], [58, 50]];
  for (const A of armies) {
    const [x, z] = spots[A.id];
    Object.assign(A, { x, z, hx: 0, hz: -1, mv: false, tx: x, tz: z, alive: true, fall: 0, think: Math.random() * 0.3, lastHit: -1, weak: A.id === 1, n: 0, weapon: '', volT: 2, lbKey: -1 });
    A.pole.visible = A.knob.visible = A.cloth.mesh.visible = true; A.lb.style.display = '';
    if (A.leader >= 0) crowd.remove(A.leader); A.leader = crowd.add('soldier', { ...DRESS[A.id], scale: 1.1 });
    A.cloth.s = 1; A.cloth.place(x, hgt(x, z) + 7, z);
    const n = A.id === PLAYER ? 5 : A.id === 1 ? 4 : 5 + (A.id % 3) * 2;
    for (let k = 0; k < n; k++) { const ang = k / n * 6.283; spawnUnit(A.id, x + Math.cos(ang) * 1.8, z + 1 + Math.sin(ang) * 1.8); }
    A.n = n;
  }
  for (let k = 0; k < 13; k++) spawnUnit(VILL, -7.8 + k * 1.3, 40 + (k % 2) * 0.7); // a line of villagers just ahead of you
  for (let k = 0; k < 18; k++) spawnUnit(VILL, rand(-12, 12), rand(22, 34));
  while (villN < 1150) spawnVillager(PLAY_R);
}
function spawnVillager(R) {
  for (let tries = 0; tries < 6; tries++) {
    const a = rand(0, 6.283), r = Math.sqrt(Math.random()) * R, x = Math.cos(a) * r, z = Math.sin(a) * r;
    let near = false;
    for (const A of armies) if (A.alive && Math.abs(A.x - x) + Math.abs(A.z - z) < 12) { near = true; break; }
    if (Math.hypot(x, z) < 13) near = true;
    if (!near) { const n = 3 + (Math.random() * 6 | 0); for (let k = 0; k < n; k++) spawnUnit(VILL, x + rand(-2.5, 2.5), z + rand(-2.5, 2.5)); return; }
  }
}

// ---------- input: floating stick ----------
const inp = { down: false, id: -1, sx: 0, sy: 0, dx: 0, dy: 0 };
const stickEl = $('stick'), knobEl = $('knob');
const cv = renderer.domElement;
cv.addEventListener('pointerdown', (e) => {
  sound.start();
  if (G.over || G.paused || inp.down) return;
  inp.down = true; inp.id = e.pointerId; inp.sx = e.clientX; inp.sy = e.clientY; inp.dx = inp.dy = 0;
  if (!G.started) { G.started = true; $('hand').style.display = 'none'; sound.on = true; }
  stickEl.style.display = 'block'; stickEl.style.left = e.clientX + 'px'; stickEl.style.top = e.clientY + 'px';
  knobEl.style.transform = 'translate(0px,0px)';
});
cv.addEventListener('pointermove', (e) => {
  if (!inp.down || e.pointerId !== inp.id) return;
  let dx = e.clientX - inp.sx, dy = e.clientY - inp.sy; const l = Math.hypot(dx, dy);
  if (l > 60) { inp.sx += dx * (1 - 60 / l); inp.sy += dy * (1 - 60 / l); dx *= 60 / l; dy *= 60 / l; // stick origin follows the thumb
    stickEl.style.left = inp.sx + 'px'; stickEl.style.top = inp.sy + 'px'; }
  inp.dx = dx; inp.dy = dy; knobEl.style.transform = `translate(${dx * 0.55}px,${dy * 0.55}px)`;
});
const release = () => { inp.down = false; inp.id = -1; stickEl.style.display = 'none'; };
const up = (e) => { if (e.pointerId === inp.id) release(); };
cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
$('again').addEventListener('click', () => { sound.start(); reset(); });
function pickWeapon(w) {
  if (G.choice !== 1) return;
  armies[PLAYER].weapon = w; G.choice = 2; G.paused = false; $('choice').classList.remove('show');
  $('wep').style.display = ''; $('wep').textContent = w === 'musket' ? 'MUSKETS' : 'PIKES'; sound.impact(0.3);
}
$('cMusket').addEventListener('click', () => pickWeapon('musket'));
$('cPike').addEventListener('click', () => pickWeapon('pike'));

// ---------- UI helpers ----------
const ORD = (n) => n + (n % 10 === 1 && n !== 11 ? 'st' : n % 10 === 2 && n !== 12 ? 'nd' : n % 10 === 3 && n !== 13 ? 'rd' : 'th');
const hex = (a) => '#' + new THREE.Color(COLS[a]).getHexString();
function feed(html) {
  const d = document.createElement('div'); d.innerHTML = html; const f = $('feed');
  f.prepend(d); while (f.children.length > 4) f.lastChild.remove(); setTimeout(() => d.remove(), 4100);
}
const ticks = [];
for (let i = 0; i < 10; i++) { const s = document.createElement('div'); s.className = 'tick'; $('labels').appendChild(s); ticks.push(s); }
let tickIdx = 0;
function showTick(n, x, y) {
  const s = ticks[tickIdx++ % ticks.length], A = armies[PLAYER];
  if (x === undefined) { x = A.sx + 26; y = A.sy - 30; }
  s.textContent = '+' + n; s.classList.remove('go'); void s.offsetWidth; s.classList.add('go');
  s.style.left = x + 'px'; s.style.top = y + 'px';
  const c = $('count'); c.classList.add('bump'); setTimeout(() => c.classList.remove('bump'), 120);
}

// ---------- AI (computer rivals) ----------
function nearestArmy(A, pred) {
  let best = null, bd = 1e9;
  for (const B of armies) { if (B === A || !B.alive || !pred(B)) continue; const d = Math.hypot(B.x - A.x, B.z - A.z); if (d < bd) { bd = d; best = B; } }
  G._d = bd; return best;
}
function think(A) {
  const my = A.n; A.mv = true;
  if (A.weak && G.t < 14) { const P = armies[PLAYER]; A.tx = P.x; A.tz = P.z; A.spd = 3.6; return; }
  A.spd = 6.1 * (1 - Math.min(0.4, my / 500));
  const dc = Math.hypot(A.x, A.z);
  if (G.fogR < 200 && dc > G.fogR * 0.65) { A.tx = 0; A.tz = 0; }
  const thr = nearestArmy(A, (B) => B.n > my * 1.3 + 3), td = G._d;
  if (thr && td < 16 + Math.sqrt(thr.n) * 1.6) { // flee, but bend toward centre so we don't pin on the rim
    const dx = A.x - thr.x, dz = A.z - thr.z, l = Math.hypot(dx, dz) || 1;
    A.tx = A.x + dx / l * 20 - A.x * 0.15; A.tz = A.z + dz / l * 20 - A.z * 0.15; return;
  }
  if (G.fogR < 200 && dc > G.fogR * 0.65) return;
  const prey = nearestArmy(A, (B) => (B.id === PLAYER ? B.n * 1.6 + 4 : B.n * 1.35 + 2) < my), pd = G._d; // go easier on the human
  if (prey && pd < 26) { A.tx = prey.x + (prey.mv ? prey.hx * 3 : 0); A.tz = prey.z + (prey.mv ? prey.hz * 3 : 0); return; }
  if (my >= 20) {
    let bc = null, bd = 60;
    for (const c of camps) { if (c.owner === A.id) continue; const d = Math.hypot(c.x - A.x, c.z - A.z); if (d < bd) { bd = d; bc = c; } }
    if (bc) { const ang = G.t * 0.8 + A.id; A.tx = bc.x + Math.cos(ang) * 2.5; A.tz = bc.z + Math.sin(ang) * 2.5; return; }
  }
  let bi = -1, bd = 1e9; // sample villagers, prefer close ones
  for (let k = 0; k < 40; k++) {
    const i = (Math.random() * hiN) | 0; if (ua[i] !== VILL) continue;
    const d = Math.hypot(ux[i] - A.x, uz[i] - A.z) + (Math.hypot(ux[i], uz[i]) > G.fogR * 0.8 ? 200 : 0);
    if (d < bd) { bd = d; bi = i; }
  }
  if (bi >= 0) { A.tx = ux[bi]; A.tz = uz[bi]; }
}

// ---------- effects hooks ----------
const ringPool = [];
for (let i = 0; i < 4; i++) { const m = new THREE.Mesh(new THREE.RingGeometry(0.7, 1, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xd8c09a, transparent: true, opacity: 0, depthWrite: false })); m.renderOrder = 3; m.userData.t = 9; scene.add(m); ringPool.push(m); }
let ringIdx = 0;
const camT = new THREE.Vector3(0, 0, 48);
function bigClash(x, z, a, b) {
  const y = hgt(x, z), m = ringPool[ringIdx++ % 4]; m.position.set(x, y + 0.35, z); m.userData.t = 0;
  for (let k = 0; k < 80; k++) { const an = rand(0, 6.283), s = rand(4, 13); dust.emit(x + Math.cos(an), y + 0.5, z + Math.sin(an), Math.cos(an) * s, rand(0.8, 3), Math.sin(an) * s, rand(1.8, 3.2), rand(3, 5.5), rand(1.6, 3), 0.66, 0.57, 0.44, 0.5, 2.2); }
  const d = Math.hypot(x - camT.x, z - camT.z), near = clamp(1 - d / 70, 0, 1);
  shake = Math.max(shake, 0.55 * near); sound.impact(near); G.clashT = G.t;
  if (G.snapClash && near > 0.6) { G.snapClash = false; G.snapAt = G.t + 0.22; } // test hook: freeze mid-impact
  const L = armies[a].n < armies[b].n ? a : b; // the losing edge is hurled back
  for (let i = 0; i < hiN; i++) if (ua[i] === L && Math.abs(ux[i] - x) + Math.abs(uz[i] - z) < 4.5) { uthrow[i] = G.t + 0.7; uhp[i] -= 0.45; }
}
function volley(A) {
  let T = null, bd = A.id === PLAYER ? 26 : 20;
  for (const B of armies) if (B !== A && B.alive) { const d = Math.hypot(B.x - A.x, B.z - A.z) - B.rad - A.rad; if (d < bd && d > 1.5) { bd = d; T = B; } }
  if (!T) return false;
  const p = Math.min(1, 30 / Math.max(1, A.n)); let shots = 0;
  for (let i = 0; i < hiN; i++) {
    if (ua[i] !== A.id || Math.random() > p) continue;
    const dx = T.x - ux[i], dz = T.z - uz[i], l = Math.hypot(dx, dz) || 1; uyaw[i] = Math.atan2(dx, dz); ufire[i] = 0.9 + Math.random() * 0.15; shots++;
    const y = hgt(ux[i], uz[i]) + 1.45;
    for (let k = 0; k < 2; k++) smoke.emit(ux[i] + dx / l * 0.9, y, uz[i] + dz / l * 0.9, dx / l * rand(1.5, 3), rand(0.1, 0.5), dz / l * rand(1.5, 3), rand(0.5, 0.9), rand(1.6, 2.6), rand(2.2, 3.4), 0.95, 0.94, 0.92, 0.55, 1.6);
  }
  let kills = Math.ceil(shots * (A.id === PLAYER ? 0.2 : 0.1)); const start = (Math.random() * hiN) | 0;
  for (let k = 0; k < hiN && kills > 0; k++) { const i = (start + k) % hiN; if (ua[i] === T.id && Math.abs(ux[i] - T.x) + Math.abs(uz[i] - T.z) < T.rad * 2 + 3) { T.lastHit = A.id; killUnit(i, 1); kills--; } }
  const d = Math.hypot(A.x - camT.x, A.z - camT.z); if (d < 70) sound.volley(shots);
  return true;
}

// ---------- simulation ----------
const cnt = new Int32Array(NA);
let campedByYou = false;
function step(dt) {
  if (G.over || G.paused) return;
  if (G.started) G.t += dt;
  const t = G.t;
  if (G.choice === 0 && G.started && (t >= CHOICE_AT || campedByYou)) { // one tap: muskets or pikes
    G.choice = 1; G.paused = true; release(); $('choice').classList.add('show');
    
    return;
  }
  G.fogR = t < FOG_AT ? 999 : Math.max(FORT_R, 110 - (110 - FORT_R) * Math.min(1, (t - FOG_AT) / (MATCH - FOG_AT - 4)));
  // banners
  for (const A of armies) {
    if (!A.alive) continue;
    if (A.id === PLAYER) {
      const l = Math.hypot(inp.dx, inp.dy);
      A.mv = inp.down && l > 8; A.spd = 7.6 * (1 - Math.min(0.25, A.n / 1000));
      if (A.mv) { A.hx = inp.dx / l; A.hz = inp.dy / l; }
    } else if (G.started) {
      if ((A.think -= dt) <= 0) { A.think = 0.3; think(A); }
      const dx = A.tx - A.x, dz = A.tz - A.z, l = Math.hypot(dx, dz);
      if (l > 1.2) { const k = Math.min(1, dt * 5); A.hx += (dx / l - A.hx) * k; A.hz += (dz / l - A.hz) * k; const hl = Math.hypot(A.hx, A.hz) || 1; A.hx /= hl; A.hz /= hl; }
      else A.mv = false;
    } else A.mv = false;
    if (A.mv) { A.x += A.hx * A.spd * dt; A.z += A.hz * A.spd * dt; }
    const r = Math.hypot(A.x, A.z); if (r > PLAY_R) { A.x *= PLAY_R / r; A.z *= PLAY_R / r; }
    if (A.id !== PLAYER && !A.weapon && t > CHOICE_AT + 6) A.weapon = Math.random() < 0.5 ? 'musket' : 'pike'; // rivals arm a little later
    if (A.weapon === 'musket' && G.started && (A.volT -= dt) <= 0) A.volT = volley(A) ? 2.4 : 0.4;
  }
  // grid
  cellHead.fill(-1);
  for (let i = 0; i < hiN; i++) {
    if (ua[i] === DEAD) continue;
    const c = clamp(((uz[i] + GOFF) / CELL) | 0, 0, GN - 1) * GN + clamp(((ux[i] + GOFF) / CELL) | 0, 0, GN - 1);
    cellNext[i] = cellHead[c]; cellHead[c] = i;
  }
  cnt.fill(0); pairN.fill(0); pairX.fill(0); pairZ.fill(0);
  const fogR2 = G.fogR * G.fogR;
  for (let i = 0; i < hiN; i++) {
    const a = ua[i]; if (a === DEAD) continue;
    if (upop[i] > 0) upop[i] = Math.max(0, upop[i] - dt * 2.5);
    if (ufire[i] > 0) ufire[i] -= dt;
    if (a === VILL) { // villagers mill about
      if (Math.random() < dt * 0.4) { const ang = rand(0, 6.28), s = Math.random() < 0.5 ? 0 : 0.8; uvx[i] = Math.cos(ang) * s; uvz[i] = Math.sin(ang) * s; }
      ux[i] += uvx[i] * dt; uz[i] += uvz[i] * dt;
      if (ux[i] * ux[i] + uz[i] * uz[i] > PLAY_R * PLAY_R) { uvx[i] = -ux[i] * 0.02; uvz[i] = -uz[i] * 0.02; }
      if (ux[i] * ux[i] + uz[i] * uz[i] > fogR2 && Math.random() < dt) killUnit(i, 1);
      continue;
    }
    const A = armies[a]; cnt[a]++;
    // formation target: column trailing the banner while moving, tight square when halted
    const n = Math.max(A.n, 1); let ox, oz;
    if (A.mv) {
      const u = uqx[i] * 2, v = uqz[i] * 2, R = 0.56 * Math.sqrt(n) + 0.8;
      const lx = u * Math.sqrt(1 - v * v / 2) * R, lz = v * Math.sqrt(1 - u * u / 2) * R + R * 0.75;
      ox = lx * -A.hz + lz * -A.hx; oz = lx * A.hx + lz * -A.hz;
    } else {
      const Sq = 0.7 * Math.sqrt(n) + 0.6, lx = uqx[i] * Sq, lz = uqz[i] * Sq;
      ox = lx * -A.hz - lz * A.hx; oz = lx * A.hx - lz * A.hz;
    }
    const tx = A.x + ox, tz = A.z + oz;
    const dx = tx - ux[i], dz = tz - uz[i], d = Math.hypot(dx, dz) || 1e-4;
    const max = A.spd * 1.5 + 2, sp = Math.min(max, d * 3.5);
    let vx = dx / d * sp, vz = dz / d * sp;
    // neighbours: separation, conversion, combat
    const cx = clamp(((ux[i] + GOFF) / CELL) | 0, 1, GN - 2), cz = clamp(((uz[i] + GOFF) / CELL) | 0, 1, GN - 2);
    let foe = -1, px = 0, pz = 0;
    for (let gz = cz - 1; gz <= cz + 1; gz++) for (let gx = cx - 1; gx <= cx + 1; gx++) {
      for (let j = cellHead[gz * GN + gx]; j >= 0; j = cellNext[j]) {
        if (j === i) continue; const b = ua[j]; if (b === DEAD) continue;
        const ex = ux[i] - ux[j], ez = uz[i] - uz[j], e2 = ex * ex + ez * ez;
        if (b === a) { if (e2 < SEP * SEP && e2 > 1e-6) { const e = Math.sqrt(e2), f = (SEP - e) / e; px += ex * f; pz += ez * f; } }
        else if (b === VILL) { if (e2 < (a === PLAYER ? 1.7 : 0.55)) { ua[j] = a; villN--; upop[j] = 1; uhp[j] = 1; uhit[j] = -1; if (a === PLAYER) { tickAcc++; sound.pop(); } } }
        else if (e2 < 1.2 && foe < 0) foe = j;
      }
    }
    ufight[i] = Math.max(0, ufight[i] - dt);
    if (foe >= 0) {
      const B = ua[foe], AB = armies[B]; let m = A.mv ? 1 : A.weapon === 'pike' ? 0.25 : 0.5;
      if (A.mv) { const fx = ux[foe] - A.x, fz = uz[foe] - A.z, fl = Math.hypot(fx, fz) || 1; if ((fx * A.hx + fz * A.hz) / fl < 0.3) m = 2; }
      if (AB.weapon === 'pike' && !AB.mv) m *= 1.5;
      uhp[i] -= dt * DMG * m; uhit[i] = B; vx *= 0.25; vz *= 0.25; ufight[i] = 0.4;
      uyaw[i] = Math.atan2(ux[foe] - ux[i], uz[foe] - uz[i]);
      const pi = a < B ? a * 8 + B : B * 8 + a; pairN[pi]++; pairX[pi] += ux[i]; pairZ[pi] += uz[i];
    }
    if (ux[i] * ux[i] + uz[i] * uz[i] > fogR2) uhp[i] -= dt * 0.15;
    vx += px * 6; vz += pz * 6;
    uvx[i] += (vx - uvx[i]) * Math.min(1, dt * 8); uvz[i] += (vz - uvz[i]) * Math.min(1, dt * 8);
    ux[i] += uvx[i] * dt; uz[i] += uvz[i] * dt;
    if (uhp[i] <= 0) {
      const B = uhit[i]; if (B >= 0) A.lastHit = B;
      const thrown = B >= 0 && foe >= 0 && (uthrow[i] > t || (armies[B].n > A.n * 1.2 && Math.random() < 0.3));
      killUnit(i, thrown ? 2 : 1, foe >= 0 ? ux[foe] : 0, foe >= 0 ? uz[foe] : 0); cnt[a]--;
    }
  }
  for (const A of armies) {
    A.n = cnt[A.id]; A.rad = 0.56 * Math.sqrt(Math.max(1, A.n)) + 1;
    if (A.alive && A.n === 0 && G.started) bannerFall(A);
  }
  // clashes: a shockwave when two armies first meet, dust and steel while they grind
  for (let p = 0; p < 64; p++) {
    if (!pairN[p]) continue; const x = pairX[p] / pairN[p], z = pairZ[p] / pairN[p];
    if (t - pairLast[p] > 1.6) bigClash(x, z, (p / 8) | 0, p % 8);
    else if ((pairFx[p] -= dt) <= 0) {
      pairFx[p] = 0.25; const y = hgt(x, z), k = Math.min(6, 1 + pairN[p] / 4);
      for (let q = 0; q < k; q++) dust.emit(x + rand(-2, 2), y + 0.4, z + rand(-2, 2), rand(-1.5, 1.5), rand(0.4, 1.2), rand(-1.5, 1.5), rand(1, 1.8), rand(1.5, 2.5), rand(1.2, 2), 0.6, 0.52, 0.4, 0.3);
      if (Math.hypot(x - camT.x, z - camT.z) < 50) sound.clatter(Math.min(1, pairN[p] / 10));
    }
    pairLast[p] = t;
  }
  // camps
  for (const c of camps) {
    let who = -1;
    for (const A of armies) if (A.alive && A.id !== c.owner && Math.hypot(A.x - c.x, A.z - c.z) < CAMP_R) { who = A.id; break; }
    if (who >= 0 && who === c.cap) {
      c.capT += dt;
      if (c.capT >= 3) { c.owner = who; c.cap = -1; c.capT = 0; c.pop = 0; if (who === PLAYER) { campedByYou = true; feed(`<span style="color:${hex(0)}">Camp taken!</span> +1 every 2s`); sound.impact(0.25); } }
    } else { c.cap = who; c.capT = 0; }
    if (c.owner >= 0 && armies[c.owner].alive && (c.spawnT += dt) >= 2) { c.spawnT = 0; spawnUnit(c.owner, c.x + rand(-1, 1), c.z + rand(-1, 1)); armies[c.owner].n++; if (c.owner === PLAYER) showTick(1, c.sx, c.sy - 40); }
  }
  // villagers respawn (before the fog closes in)
  if (G.started && t < FOG_AT + 8 && villN < 1000 && Math.random() < dt * 12) spawnVillager(Math.min(PLAY_R, G.fogR * 0.85));
  if (!G.started) return;
  let alive = 0; for (const A of armies) if (A.alive) alive++;
  if (!armies[PLAYER].alive || alive <= 1 || t >= MATCH) endMatch(alive);
}
function bannerFall(A) {
  A.alive = false; A.fall = 0.001; A.lb.style.display = 'none'; A.arw.style.display = 'none';
  if (A.leader >= 0) { crowd.remove(A.leader); A.leader = -1; }
  const K = A.lastHit >= 0 ? armies[A.lastHit] : null;
  G.log.push(G.t.toFixed(1) + ' ' + (K ? K.name : 'fog') + ' > ' + A.name);
  feed(K ? `<span style="color:${hex(K.id)}">${K.name}</span> ⚔ <span style="color:${hex(A.id)}">${A.name}</span>` : `<span style="color:${hex(A.id)}">${A.name}</span> lost in the fog`);
  if (A.id === PLAYER) G.place = armies.filter((B) => B.alive).length + 1;
  for (const c of camps) if (c.owner === A.id) c.owner = -1;
}
function endMatch(alive) {
  G.over = true; sound.on = false; sound.horn();
  const P = armies[PLAYER]; let lead = null;
  for (const A of armies) if (A.alive && A !== P && (!lead || A.n > lead.n)) lead = A;
  let place = G.place;
  if (P.alive) { place = 1; for (const A of armies) if (A.alive && A !== P && A.n > P.n) place++; }
  G.place = place;
  $('place').textContent = ORD(place); $('crownE').style.display = place === 1 ? '' : 'none';
  $('placeSub').textContent = P.alive ? `of 8 banners · ${P.n} soldiers` : 'your banner fell';
  $('miss').textContent = place === 1 ? (lead ? `Crowned! ${P.n - lead.n} ahead of ${lead.name}` : 'Last banner standing!')
    : `${Math.max(1, (lead ? lead.n : 0) - P.n + 1)} short of the crown`;
  $('horn').textContent = alive <= 1 ? 'LAST BANNER!' : 'HORN!'; $('horn').style.opacity = 1;
  release();
  setTimeout(() => { $('horn').style.opacity = 0; $('end').classList.add('show'); }, STEP ? 50 : 900);
}

// ---------- labels: hide ones overlapping a nearer label; red arrows for bigger armies closing in ----------
const ord = new Int8Array(NA), proj = new THREE.Vector3();
const pr = (A) => (A.id === PLAYER ? 1e9 : A.sy); // you first, then nearer (lower on screen) labels
function layoutLabels() {
  const P = armies[PLAYER], Wd = innerWidth, H = innerHeight;
  let m = 0;
  for (const A of armies) if (A.alive) { let j = m++; while (j > 0 && pr(armies[ord[j - 1]]) < pr(A)) { ord[j] = ord[j - 1]; j--; } ord[j] = A.id; }
  for (let k = 0; k < m; k++) {
    const A = armies[ord[k]]; let hide = false;
    for (let q = 0; q < k && !hide; q++) { const B = armies[ord[q]]; if (B.lb.style.visibility === 'hidden') continue; hide = Math.abs(A.sx - B.sx) < (A.lbW + B.lbW) / 2 && Math.abs(A.sy - B.sy) < 20; }
    A.lb.style.visibility = hide ? 'hidden' : 'visible';
  }
  for (const A of armies) {
    let show = false;
    if (A !== P && A.alive && P.alive && A.n > P.n && !G.over) {
      const dx = P.x - A.x, dz = P.z - A.z, d = Math.hypot(dx, dz), off = A.sx < 10 || A.sx > Wd - 10 || A.sy < 90 || A.sy > H - 20;
      if (off && d < 55 && A.mv && (A.hx * dx + A.hz * dz) / d > 0.5) {
        show = true;
        const cx = Wd / 2, cy = H / 2, ex = A.sx - cx, ey = A.sy - cy, k = Math.min((Wd / 2 - 22) / (Math.abs(ex) || 1e-3), (H / 2 - 70) / (Math.abs(ey) || 1e-3));
        A.arw.style.transform = `translate(${(cx + ex * k) | 0}px,${(cy + ey * k) | 0}px) rotate(${(Math.atan2(ey, ex) * 57.3 + 90) | 0}deg)`;
      }
    }
    A.arw.style.display = show ? 'block' : 'none';
  }
}

// ---------- render ----------
const S = crowd.stride;
let camD = 34, camY = 0, wind = 0, rankTxt = '', cntTxt = '', timTxt = '', prevRank = 8, dropTO = 0, dustAcc = 0;
function bodies(dt) {
  const P = armies[PLAYER];
  for (let i = 0; i < hiN; i++) {
    const a = ua[i]; if (a === DEAD) continue;
    const want = a === VILL ? 1 : 0;
    if (cid[i] < 0 || ckind[i] !== want) {
      if (cid[i] >= 0) crowd.remove(cid[i]);
      cid[i] = crowd.add(want ? 'civilian' : 'soldier', want ? {} : DRESS[a]); ckind[i] = want; uflash[i] = 0;
    }
    const vx = uvx[i], vz = uvz[i], sp = Math.sqrt(vx * vx + vz * vz), y = hgt(ux[i], uz[i]);
    if (sp > 0.25 && ufight[i] <= 0 && ufire[i] <= 0) { const wnt = Math.atan2(vx, vz); let d = wnt - uyaw[i]; d -= Math.round(d / 6.283) * 6.283; uyaw[i] += d * Math.min(1, dt * 8); }
    let clip, flash = 0;
    if (want) {
      const ddx = ux[i] - P.x, ddz = uz[i] - P.z, near = P.alive ? clamp(1 - (Math.sqrt(ddx * ddx + ddz * ddz) - P.rad) / 8, 0, 1) : 0;
      if (near > 0.3 && sp < 0.3) uyaw[i] = Math.atan2(-ddx, -ddz); // they turn to watch your banner
      flash = near * (0.1 + 0.08 * Math.sin(wind * 6 + i));
      clip = sp > 0.3 ? 'Walk' : 'Stand'; ut[i] += sp > 0.3 ? dt * sp / S.Walk : dt;
    } else {
      const A = armies[a];
      if (ufire[i] > 0) { clip = 'Fire'; ut[i] = 1 - ufire[i]; }
      else if (ufight[i] > 0 || sp > A.spd * 1.2) { clip = 'Charge'; ut[i] += dt * Math.max(2, sp) / S.Charge; }
      else if (sp > 0.5) { clip = 'March'; ut[i] += dt * sp / S.March; }
      else { clip = A.weapon === 'musket' && !A.mv ? 'Aim' : 'Ready'; ut[i] += dt; }
      flash = upop[i] * 0.7;
    }
    crowd.set(cid[i], ux[i], y, uz[i], uyaw[i], clip, ut[i]);
    if (Math.abs(flash - uflash[i]) > 0.03 || (flash === 0 && uflash[i] !== 0)) { crowd.fx(cid[i], { flash }); uflash[i] = flash; }
  }
  // corpses: fall, or fly and tumble, then dissolve
  for (let k = 0; k < MAXC; k++) {
    const id = kc.id[k]; if (id < 0) continue; kc.t[k] += dt; const tt = kc.t[k];
    if (kc.mode[k] === 2) {
      kc.vy[k] -= 16 * dt; kc.x[k] += kc.vx[k] * dt; kc.y[k] += kc.vy[k] * dt; kc.z[k] += kc.vz[k] * dt; kc.ang[k] += kc.w[k] * dt;
      const g = hgt(kc.x[k], kc.z[k]) + 0.3; if (kc.y[k] < g) { kc.y[k] = g; kc.vx[k] *= 0.4; kc.vz[k] *= 0.4; kc.vy[k] = Math.abs(kc.vy[k]) * 0.2; kc.w[k] *= 0.3; }
      const h = kc.ang[k] / 2, s = Math.sin(h); crowd.setFree(id, kc.x[k], kc.y[k], kc.z[k], kc.ax[k] * s, 0, kc.az[k] * s, Math.cos(h));
    } else crowd.set(id, kc.x[k], kc.y[k], kc.z[k], kc.yaw[k], 'Fall', tt);
    if (tt > 3.5) crowd.fx(id, { cut: (tt - 3.5) / 1.2 });
    if (tt > 4.7) { crowd.remove(id); kc.id[k] = -1; }
  }
}
function render(dt) {
  wind += dt;
  bodies(dt);
  // banners: leader, pole, simulated cloth
  for (const A of armies) {
    if (!A.alive && A.fall <= 0) continue;
    const y = hgt(A.x, A.z), sc = 1 + Math.min(1.1, Math.sqrt(A.n) / 14);
    let tx = 0, tz = 0, ty = 1;
    if (!A.alive) { A.fall += dt; const f = Math.min(1.45, A.fall * A.fall * 2.2); tx = Math.sin(f) * 0.8; tz = Math.sin(f) * 0.6; ty = Math.max(0.05, Math.cos(f)); if (A.fall > 3) { A.pole.visible = A.knob.visible = A.cloth.mesh.visible = false; A.fall = 0; continue; } }
    else { A.lean += ((A.mv ? 0.1 : 0) - A.lean) * Math.min(1, dt * 4); tx = A.hx * A.lean; tz = A.hz * A.lean; }
    ux3.set(tx, ty, tz).normalize();
    const H = 6.5 * sc, bx = A.x + 0.35, bz = A.z;
    A.pole.position.set(bx, y, bz); A.pole.quaternion.setFromUnitVectors(up3, ux3); A.pole.scale.set(sc, H, sc);
    A.knob.position.set(bx + ux3.x * H, y + ux3.y * H, bz + ux3.z * H);
    A.cloth.s += (sc - A.cloth.s) * Math.min(1, dt); A.cloth.step(Math.min(dt, 1 / 30), bx + ux3.x * (H - 0.15), y + ux3.y * (H - 0.15), bz + ux3.z * (H - 0.15), ux3.x, ux3.y, ux3.z, WIND);
    if (!A.alive) continue;
    if (A.leader >= 0) { A.lt += dt * (A.mv ? A.spd / S.March : 1); crowd.set(A.leader, A.x, y, A.z, Math.atan2(A.hx, A.hz), A.mv ? 'March' : 'Ready', A.lt); }
    // dust under marching feet
    if (A.mv && A.n > 3) { dustAcc += dt * Math.min(40, A.n * 0.5); while (dustAcc > 1) { dustAcc--; const an = rand(0, 6.283), r = Math.sqrt(Math.random()) * A.rad, x = A.x - A.hx * A.rad * 0.8 + Math.cos(an) * r, z = A.z - A.hz * A.rad * 0.8 + Math.sin(an) * r;
      dust.emit(x, hgt(x, z) + 0.25, z, rand(-0.4, 0.4) - A.hx, rand(0.2, 0.6), rand(-0.4, 0.4) - A.hz, rand(0.8, 1.4), rand(1.2, 2), rand(1.4, 2.4), 0.62, 0.55, 0.43, 0.2); } }
    proj.set(A.x, y + H + 1.4, A.z).project(camera);
    A.sx = (proj.x * 0.5 + 0.5) * innerWidth; A.sy = (-proj.y * 0.5 + 0.5) * innerHeight;
    const P0 = armies[PLAYER], cmp = A === P0 || !P0.alive ? '' : A.n < P0.n ? 'lo' : A.n > P0.n ? 'hi' : '';
    const key = A.n * 4 + (cmp === 'lo' ? 1 : cmp === 'hi' ? 2 : 0);
    if (key !== A.lbKey) { A.lbKey = key; A.lb.innerHTML = A === P0 ? 'YOU ' + A.n : `${A.name}<i>CPU</i><b class="${cmp}">${A.n}</b>`; A.lbW = A.lb.offsetWidth; }
    A.lb.style.transform = `translate(${(A.sx - A.lbW / 2) | 0}px,${(A.sy - 22) | 0}px)`;
  }
  layoutLabels();
  // camps
  for (const c of camps) {
    if (c.shown !== c.owner) { c.shown = c.owner; c.cloth.mesh.material.map = c.owner >= 0 ? teamTex[c.owner] : plainTex; c.cloth.mesh.material.needsUpdate = true; c.ring.material.color.setHex(c.owner >= 0 ? COLS[c.owner] : 0xffffff); }
    const pg = c.cap >= 0 ? c.capT / 3 : 0; c.arc.visible = pg > 0;
    if (pg > 0) { c.arc.geometry.setDrawRange(0, Math.ceil(pg * 64) * 6); c.arc.material.color.setHex(COLS[c.cap]); }
    if (c.pop < 1) c.pop = Math.min(1, c.pop + dt * 1.2);
    const top = c.owner >= 0 ? 2.4 + 3.4 * (1 - (1 - c.pop) ** 3) : 2.4; // the flag is run up the pole
    c.cloth.step(Math.min(dt, 1 / 30), c.x, c.y + top, c.z, 0, 1, 0, WIND);
    proj.set(c.x, c.y + 3, c.z).project(camera); c.sx = (proj.x * 0.5 + 0.5) * innerWidth; c.sy = (-proj.y * 0.5 + 0.5) * innerHeight;
  }
  for (const m of ringPool) { const u = m.userData; if (u.t < 0.8) { u.t += dt; const k = u.t / 0.8; m.scale.setScalar(1 + k * 15); m.material.opacity = 0.6 * (1 - k) * (1 - k); } else m.material.opacity = 0; }
  fort.crown.position.y = fort.y + Math.sin(wind * 1.6) * 0.3; fort.glow.position.y = fort.crown.position.y; fort.glow.material.opacity = 0.45 + 0.2 * Math.sin(wind * 2.2);
  // weather: the closing storm
  groundU.uFogR.value = G.fogR < 200 ? G.fogR : 999; storm.update(dt, G.fogR);
  const fogK = G.fogR < 200 ? clamp((110 - G.fogR) / 90, 0, 1) : 0;
  scene.fog.near = 120 - fogK * 70; scene.fog.far = 330 - fogK * 170; scene.fog.color.copy(W.horizon).multiplyScalar(0.9 - fogK * 0.35);
  dust.update(dt); smoke.update(dt);
  // camera: low and close behind your banner (or the leader once you fall), pulls back as the army grows
  const P = armies[PLAYER]; let F = P;
  if (!P.alive) for (const A of armies) if (A.alive && (F === P || A.n > F.n)) F = A;
  const want = 30 + Math.min(85, Math.sqrt(Math.max(F.n, 1)) * 3.3) + (G.fogR < 200 ? 6 : 0);
  camD += (want - camD) * Math.min(1, dt * 1.5);
  camT.x += (F.x - camT.x) * Math.min(1, dt * 4); camT.z += (F.z - camT.z) * Math.min(1, dt * 4); camY += (hgt(camT.x, camT.z) - camY) * Math.min(1, dt * 3);
  const pitch = (32 + Math.min(6, camD / 15)) * Math.PI / 180; shake *= Math.max(0, 1 - dt * 5);
  const sx = (Math.random() - 0.5) * shake, sy = (Math.random() - 0.5) * shake;
  camera.position.set(camT.x + sx, camY + Math.sin(pitch) * camD + sy, camT.z + Math.cos(pitch) * camD);
  camera.lookAt(camT.x + sx * 0.5, camY + 1, camT.z - camD * 0.16);
  W.aimSun(camT.x, camT.z - camD * 0.35, 18 + camD * 0.75);
  fadeU.uCam.value.copy(camera.position); fadeU.uFoc.value.set(F.x, hgt(F.x, F.z) + 1.5, F.z); fadeU.uR.value = 3.5 + camD * 0.09;
  crowd.update(camera, dt);
  // HUD
  sound.n = P.alive ? P.n : 0;
  if (tickAcc > 0 && (tickT += dt) > 0.15) { showTick(tickAcc); tickAcc = 0; tickT = 0; }
  let rank = 1; for (const A of armies) if (A.alive && A !== P && A.n > P.n) rank++;
  const r = P.alive ? ORD(rank) + ' / 8' : 'fallen', cs = '' + P.n, left = Math.max(0, Math.ceil(MATCH - G.t));
  const ts = ((left / 60) | 0) + ':' + String(left % 60).padStart(2, '0');
  if (r !== rankTxt) {
    $('rank').textContent = rankTxt = r;
    if (G.started && P.alive && rank > prevRank) { const el = $('rank'); el.classList.add('drop'); clearTimeout(dropTO); dropTO = setTimeout(() => el.classList.remove('drop'), 700); }
    prevRank = rank;
  }
  if (cs !== cntTxt) $('cn').textContent = cntTxt = cs;
  if (ts !== timTxt) { $('timer').textContent = timTxt = ts; $('timer').classList.toggle('hot', G.t >= FOG_AT); }
  renderer.render(scene, camera);
}

// ---------- loop ----------
let last = performance.now(), fpsAcc = 0, fpsN = 0;
function frame(now) {
  const real = Math.min(0.1, (now - last) / 1000); last = now;
  fpsAcc += real; fpsN++; if (fpsAcc > 1) { G.fps = fpsN / fpsAcc; fpsAcc = 0; fpsN = 0; $('fps').textContent = G.fps.toFixed(0) + ' fps'; }
  const t0 = performance.now();
  const frozen = G.freeze; // test hook: hold the world still for a screenshot
  if (frozen) {} else if (STEP) { for (let s = 0; s < STEP; s++) { if (G.snapAt > 0 && G.t >= G.snapAt) { G.freeze = true; G.snapAt = 0; break; } step(1 / 60); } }
  else step(Math.min(real, 1 / 30));
  G.simMs = performance.now() - t0;
  if (!G.norender || G.frames % 30 === 0) render((frozen ? 0 : STEP ? STEP / 60 : Math.min(real, 1 / 30)) * (G.norender ? 30 : 1)); // ?norender: sim only, for balance runs
  G.units = crowd.stats.drawn; G.frames++;
  requestAnimationFrame(frame);
}
reset();
$('loading').remove();
requestAnimationFrame(frame);
