// BANNERFALL prototype: one-thumb army brawler. Static, offline, three.js via import map.
import * as THREE from 'three';

const Q = new URLSearchParams(location.search);
const STEP = Q.has('step') ? Math.max(1, +Q.get('step') || 1) : 0; // debug: fixed 1/60 substeps per frame
const $ = (id) => document.getElementById(id);
const rand = (a, b) => a + Math.random() * (b - a);
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);

// ---------- constants ----------
const MAXU = 3200, VILL = -1, DEAD = -2, PLAYER = 0, NA = 8;
const WORLD = 80, PLAY_R = 72, MATCH = 90, FOG_AT = 60, FORT_R = 13;
const CELL = 2, GN = 90, GOFF = 90; // grid 180 m / 2 m
const DMG = 3.2, SEP = 0.62;
const NAMES = ['YOU', 'Brakk', 'Kaito_77', 'LunaRex', 'xXVeraXx', 'Mossy', 'TideBreaker', 'Nyx_9'];
const COLS = [0xffc21a, 0xe8343a, 0x2f7bff, 0x9b4dff, 0x14c9c0, 0xff5fb0, 0xff7a1a, 0x34385a];
const CAMPS = [[-40, 28], [40, 28], [-38, -36], [38, -36]];
const CAMP_R = 7;

// ---------- renderer / scene ----------
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf6dfae);
scene.fog = new THREE.Fog(0xf6dfae, 120, 260);
const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 1, 600);
scene.add(new THREE.HemisphereLight(0xfff4e0, 0x8a6a40, 1.5));
const sun = new THREE.DirectionalLight(0xffe6c0, 2.2);
sun.position.set(-40, 80, 30);
scene.add(sun);
addEventListener('resize', () => {
  renderer.setSize(innerWidth, innerHeight);
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
});

// ---------- terrain ----------
function hgt(x, z) {
  const r = Math.sqrt(x * x + z * z);
  let h = r < 20 ? 3.6 * (0.5 + 0.5 * Math.cos(Math.PI * r / 20)) : 0;
  h += 0.35 * Math.sin(x * 0.13 + 1.3) * Math.cos(z * 0.11 - 0.7);
  if (r > 74) h += Math.min(9, (r - 74) * 1.6) * (0.8 + 0.4 * Math.sin(Math.atan2(z, x) * 7));
  return h;
}
const C3 = (hex) => new THREE.Color(hex);
const SAND = C3(0xf0cf8c), SAND2 = C3(0xe4b874), GRASS = C3(0x86c94e), GRASS2 = C3(0x62b043), ROCK = C3(0xc79b6c), ROCK2 = C3(0xa97c55);
{
  const g = new THREE.PlaneGeometry(WORLD * 2 + 20, WORLD * 2 + 20, 70, 70).rotateX(-Math.PI / 2).toNonIndexed();
  const p = g.attributes.position.array, col = new Float32Array(p.length), c = new THREE.Color();
  for (let i = 0; i < p.length; i += 3) p[i + 1] = hgt(p[i], p[i + 2]) + (Math.sin(p[i] * 3.1 + p[i + 2] * 1.7) * 0.12);
  for (let i = 0; i < p.length; i += 9) {
    const cx = (p[i] + p[i + 3] + p[i + 6]) / 3, cz = (p[i + 2] + p[i + 5] + p[i + 8]) / 3, r = Math.hypot(cx, cz);
    const n = Math.sin(cx * 0.09) * Math.cos(cz * 0.08) + 0.5 * Math.sin(cx * 0.23 + cz * 0.17);
    const v = (Math.sin(cx * 7.1 + cz * 3.3) * 0.5 + 0.5);
    if (r > 75) c.copy(v > 0.5 ? ROCK : ROCK2);
    else if (r < 17 || n > 0.25) c.copy(v > 0.5 ? GRASS : GRASS2);
    else c.copy(v > 0.5 ? SAND : SAND2);
    for (let k = 0; k < 3; k++) { col[i + k * 3] = c.r; col[i + k * 3 + 1] = c.g; col[i + k * 3 + 2] = c.b; }
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.computeVertexNormals();
  scene.add(new THREE.Mesh(g, new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true })));
  const base = new THREE.Mesh(new THREE.BoxGeometry(WORLD * 2 + 20, 14, WORLD * 2 + 20), new THREE.MeshLambertMaterial({ color: 0x8a5a36 }));
  base.position.y = -8.4; scene.add(base);
}

// ---------- geometry helpers ----------
function merge(parts) { // [geometry, hexColor, x, y, z]
  const pos = [], nor = [], col = [], c = new THREE.Color();
  for (const [g0, hex, x, y, z] of parts) {
    const g = (g0.index ? g0.toNonIndexed() : g0).translate(x, y, z);
    g.computeVertexNormals(); c.set(hex);
    const p = g.attributes.position.array, n = g.attributes.normal.array;
    for (let i = 0; i < p.length; i++) { pos.push(p[i]); nor.push(n[i]); }
    for (let i = 0; i < p.length / 3; i++) col.push(c.r, c.g, c.b);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  return g;
}
const blobTex = (() => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 64;
  const x = cv.getContext('2d'), gr = x.createRadialGradient(32, 32, 2, 32, 32, 31);
  gr.addColorStop(0, 'rgba(60,30,10,0.75)'); gr.addColorStop(1, 'rgba(60,30,10,0)');
  x.fillStyle = gr; x.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(cv);
})();
const blobMat = new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false });
const blobGeo = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);

// ---------- scenery: trees, rocks, fort, camps ----------
function scatter(geo, mat, n, place) {
  const m = new THREE.InstancedMesh(geo, mat, n), sh = new THREE.InstancedMesh(blobGeo, blobMat, n);
  const o = new THREE.Object3D();
  for (let i = 0; i < n; i++) {
    const [x, z, s] = place(i);
    o.position.set(x, hgt(x, z) - 0.1, z); o.rotation.set(0, rand(0, 6.28), 0); o.scale.setScalar(s); o.updateMatrix();
    m.setMatrixAt(i, o.matrix);
    o.position.y += 0.15; o.rotation.set(0, 0, 0); o.scale.setScalar(s * 2.6); o.updateMatrix(); sh.setMatrixAt(i, o.matrix);
  }
  scene.add(m, sh);
}
const okSpot = (x, z) => Math.hypot(x, z) > 21 && CAMPS.every(([cx, cz]) => Math.hypot(x - cx, z - cz) > 11) && !(Math.abs(x) < 12 && z > 30);
function spot(rmin, rmax) { for (;;) { const a = rand(0, 6.283), r = rand(rmin, rmax), x = Math.cos(a) * r, z = Math.sin(a) * r; if (rmin > 70 || okSpot(x, z)) return [x, z]; } }
const treeGeo = merge([[new THREE.CylinderGeometry(0.18, 0.25, 1.2, 5), 0x7a4a2a, 0, 0.6, 0], [new THREE.ConeGeometry(1.1, 2.0, 6), 0x3f9c3a, 0, 1.9, 0], [new THREE.ConeGeometry(0.8, 1.5, 6), 0x5cbf45, 0, 2.7, 0]]);
const vcMat = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true });
scatter(treeGeo, vcMat, 150, (i) => { const [x, z] = i < 110 ? spot(22, 70) : spot(74, 84); return [x, z, rand(0.8, 1.5)]; });
const rockGeo = merge([[new THREE.DodecahedronGeometry(1, 0), 0xc9a27a, 0, 0.4, 0]]);
scatter(rockGeo, vcMat, 46, (i) => { const [x, z] = i < 22 ? spot(24, 70) : spot(73, 82); return [x, z, i < 22 ? rand(0.5, 1.2) : rand(1.5, 3.2)]; });
{ // hill fort
  const stone = 0xd8bf92, parts = [];
  for (let i = 0; i < 10; i++) {
    if (i === 2 || i === 7) continue;
    const a = i / 10 * 6.283, x = Math.cos(a) * 9, z = Math.sin(a) * 9;
    const w = new THREE.BoxGeometry(1.2, 1.6, 5.4).rotateY(-a); parts.push([w, stone, x, hgt(x, z) + 0.6, z]);
    parts.push([new THREE.BoxGeometry(1.8, 2.6, 1.8), 0xc8ab7c, Math.cos(a + 0.31) * 9, hgt(x, z) + 1, Math.sin(a + 0.31) * 9]);
  }
  parts.push([new THREE.CylinderGeometry(1.8, 2.1, 4.5, 8), stone, 0, 5.4, 0], [new THREE.ConeGeometry(2.5, 2.2, 8), 0xd0573a, 0, 8.7, 0]);
  scene.add(new THREE.Mesh(merge(parts), vcMat));
}
const ringGeo = new THREE.RingGeometry(CAMP_R - 0.5, CAMP_R, 48).rotateX(-Math.PI / 2);
const progGeo = () => new THREE.RingGeometry(CAMP_R - 0.15, CAMP_R + 0.9, 64, 1).rotateX(-Math.PI / 2);
const tentGeo = merge([[new THREE.ConeGeometry(2.2, 2.6, 6), 0xf4e6c8, 0, 1.3, 0], [new THREE.CylinderGeometry(0.07, 0.07, 4.5, 4), 0x6a4a2a, 0, 2.25, 0]]);
const camps = CAMPS.map(([x, z]) => {
  const y = hgt(x, z) + 0.12;
  const ring = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85, depthWrite: false }));
  const disc = new THREE.Mesh(progGeo(), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.9, depthWrite: false }));
  const tent = new THREE.Mesh(tentGeo, vcMat);
  const flag = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 0.9).translate(0.7, 0, 0), new THREE.MeshLambertMaterial({ color: 0xffffff, side: THREE.DoubleSide }));
  ring.position.set(x, y, z); disc.position.set(x, y + 0.05, z); tent.position.set(x, y - 0.1, z); flag.position.set(x, y + 4.0, z);
  scene.add(ring, disc, tent, flag);
  return { x, z, y, owner: -1, cap: -1, capT: 0, spawnT: 0, pop: 0, sx: 0, sy: 0, ring, disc, flag };
});
const glowMat = new THREE.MeshBasicMaterial({ color: 0xffc83a, transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false });
const fortGlow = new THREE.Mesh(new THREE.RingGeometry(9.5, 12.5, 64).rotateX(-Math.PI / 2), glowMat);
fortGlow.position.y = hgt(0, 11) + 0.25; scene.add(fortGlow);
const beam = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 2.6, 30, 24, 1, true), new THREE.MeshBasicMaterial({ color: 0xffd34a, transparent: true, opacity: 0.12, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
beam.position.y = 15; scene.add(beam);
// fog ring
const fogWall = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 14, 72, 1, true), new THREE.MeshBasicMaterial({ color: 0x7d5fb0, transparent: true, opacity: 0.32, side: THREE.DoubleSide, depthWrite: false }));
const fogFloor = new THREE.Mesh(new THREE.RingGeometry(1, 4, 72).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x4a3470, transparent: true, opacity: 0.45, depthWrite: false }));
scene.add(fogWall, fogFloor);

// ---------- units (soldiers + villagers) ----------
const unitGeo = merge([
  [new THREE.CylinderGeometry(0.17, 0.25, 0.6, 6), 0xffffff, 0, 0.3, 0],
  [new THREE.IcosahedronGeometry(0.16, 0), 0xffe9d0, 0, 0.78, 0],
  [new THREE.BoxGeometry(0.05, 1.5, 0.05), 0x5a4030, 0.26, 0.72, 0.05],
  [new THREE.ConeGeometry(0.07, 0.22, 4), 0xeeeeee, 0.26, 1.56, 0.05],
]);
const villGeo = merge([
  [new THREE.CylinderGeometry(0.17, 0.27, 0.6, 6), 0xffffff, 0, 0.3, 0],
  [new THREE.IcosahedronGeometry(0.16, 0), 0xffe9d0, 0, 0.78, 0],
  [new THREE.ConeGeometry(0.3, 0.16, 6), 0xf2d27a, 0, 0.95, 0],
]);
function dynMesh(geo) {
  const m = new THREE.InstancedMesh(geo, new THREE.MeshLambertMaterial({ vertexColors: true }), MAXU);
  m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(MAXU * 3), 3);
  m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.instanceColor.setUsage(THREE.DynamicDrawUsage); m.frustumCulled = false;
  return m;
}
const unitMesh = dynMesh(unitGeo), villMesh = dynMesh(villGeo);
const shadowMesh = new THREE.InstancedMesh(blobGeo, blobMat, MAXU);
shadowMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
shadowMesh.frustumCulled = false;
scene.add(shadowMesh, unitMesh, villMesh);
const SM = shadowMesh.instanceMatrix.array, MM = [unitMesh.instanceMatrix.array, villMesh.instanceMatrix.array], MC = [unitMesh.instanceColor.array, villMesh.instanceColor.array];

const ux = new Float32Array(MAXU), uz = new Float32Array(MAXU), uvx = new Float32Array(MAXU), uvz = new Float32Array(MAXU);
const uqx = new Float32Array(MAXU), uqz = new Float32Array(MAXU), uyaw = new Float32Array(MAXU), uhp = new Float32Array(MAXU), upop = new Float32Array(MAXU);
const ua = new Int8Array(MAXU), uhit = new Int8Array(MAXU), cellHead = new Int32Array(GN * GN), cellNext = new Int32Array(MAXU), freeList = new Int32Array(MAXU);
let freeN = 0, hiN = 0, villN = 0;
const teamRGB = COLS.map((h) => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; });
const VILL_RGB = [0.88, 0.88, 0.85];

function spawnUnit(a, x, z) {
  let i;
  if (freeN > 0) i = freeList[--freeN]; else if (hiN < MAXU) i = hiN++; else return -1;
  ua[i] = a; ux[i] = x; uz[i] = z; uvx[i] = uvz[i] = 0; uhp[i] = 1; upop[i] = 1; uhit[i] = -1;
  uqx[i] = Math.random() - 0.5; uqz[i] = Math.random() - 0.5; uyaw[i] = rand(0, 6.28);
  if (a === VILL) villN++;
  return i;
}
function killUnit(i) { if (ua[i] === VILL) villN--; ua[i] = DEAD; freeList[freeN++] = i; }

// ---------- armies & banners ----------
const clothGeoBase = new THREE.PlaneGeometry(2.6, 1.7, 10, 5).translate(1.3, 0, 0);
const poleGeo = new THREE.CylinderGeometry(0.08, 0.1, 6, 5).translate(0, 3, 0);
const leaderGeo = unitGeo.clone().scale(1.6, 1.6, 1.6);
const armies = [];
for (let a = 0; a < NA; a++) {
  const grp = new THREE.Group(), tilt = new THREE.Group();
  const cloth = new THREE.Mesh(clothGeoBase.clone(), new THREE.MeshLambertMaterial({ color: COLS[a], side: THREE.DoubleSide }));
  cloth.position.set(0.08, 5.0, 0);
  const pole = new THREE.Mesh(poleGeo, new THREE.MeshLambertMaterial({ color: 0x5a3a22 }));
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.22, 8, 6), new THREE.MeshLambertMaterial({ color: 0xffe9a0 }));
  knob.position.y = 6.05;
  const leader = new THREE.Mesh(leaderGeo, new THREE.MeshLambertMaterial({ vertexColors: true, color: COLS[a] }));
  const shadow = new THREE.Mesh(blobGeo, blobMat); shadow.scale.setScalar(2.2); shadow.position.y = 0.12;
  tilt.add(pole, cloth, knob); grp.add(tilt, leader, shadow); scene.add(grp);
  const lb = document.createElement('div'); lb.className = 'lb' + (a === PLAYER ? ' me' : '');
  lb.style.background = '#' + new THREE.Color(COLS[a]).getHexString(); if (a === 7) lb.style.color = '#fff';
  $('labels').appendChild(lb);
  const arw = document.createElement('div'); arw.className = 'arw'; $('labels').appendChild(arw);
  armies.push({ id: a, name: NAMES[a], grp, tilt, cloth, base: clothGeoBase.attributes.position.array, lb, lbKey: -1, lbW: 60, rad: 1, sx: 0, sy: 0,
    arw, x: 0, z: 0, hx: 0, hz: -1, mv: false, tx: 0, tz: 0, n: 0, alive: true, fall: 0, think: 0, lastHit: -1, weak: false, spd: 7 });
}

// ---------- state ----------
const G = { t: 0, started: false, over: false, fogR: 999, place: 0, deadT: 0, frames: 0, fps: 60, armies, camps };
window.G = G;
G.nearVill = (x, z) => { let bi = -1, bd = 1e9; for (let i = 0; i < hiN; i++) if (ua[i] === VILL) { const d = (ux[i] - x) ** 2 + (uz[i] - z) ** 2; if (d < bd) { bd = d; bi = i; } } return bi < 0 ? [0, 0] : [ux[bi], uz[bi]]; }; // test hook
let tickAcc = 0, tickT = 0, hornShown = false;

function reset() {
  ua.fill(DEAD); freeN = 0; hiN = 0; villN = 0;
  G.t = 0; G.log = []; G.started = false; G.over = false; G.fogR = 999; hornShown = false; tickAcc = 0;
  $('end').classList.remove('show'); $('hand').style.display = ''; $('feed').innerHTML = ''; $('horn').style.opacity = 0;
  for (const c of camps) { c.owner = -1; c.cap = -1; c.capT = 0; c.spawnT = 0; c.pop = 0; }
  const spots = [[0, 48], [15, 27], [-55, 12], [52, -10], [-20, -55], [26, -56], [-50, -50], [58, 50]];
  for (const A of armies) {
    const [x, z] = spots[A.id];
    Object.assign(A, { x, z, hx: 0, hz: -1, mv: false, tx: x, tz: z, alive: true, fall: 0, think: Math.random() * 0.3, lastHit: -1, weak: A.id === 1, n: 0 });
    A.grp.visible = true; A.tilt.rotation.set(0, 0, 0); A.lb.style.display = ''; A.lbKey = -1;
    const n = A.id === PLAYER ? 5 : A.id === 1 ? 4 : 5 + (A.id % 3) * 2;
    for (let k = 0; k < n; k++) { const ang = k / n * 6.283; spawnUnit(A.id, x + Math.cos(ang) * 1.6, z + Math.sin(ang) * 1.6); }
    A.n = n;
  }
  for (let k = 0; k < 13; k++) spawnUnit(VILL, -7.2 + k * 1.2, 40 + (k % 2) * 0.6); // line just ahead of you
  for (let k = 0; k < 18; k++) spawnUnit(VILL, rand(-12, 12), rand(22, 34));
  while (villN < 1300) spawnVillager(PLAY_R);
}
function spawnVillager(R) {
  for (let tries = 0; tries < 6; tries++) {
    const a = rand(0, 6.283), r = Math.sqrt(Math.random()) * R, x = Math.cos(a) * r, z = Math.sin(a) * r;
    let near = false;
    for (const A of armies) if (A.alive && Math.abs(A.x - x) + Math.abs(A.z - z) < 10) { near = true; break; }
    if (!near) { const n = 3 + (Math.random() * 6 | 0); for (let k = 0; k < n; k++) spawnUnit(VILL, x + rand(-2.5, 2.5), z + rand(-2.5, 2.5)); return; }
  }
}

// ---------- input: floating stick ----------
const inp = { down: false, id: -1, sx: 0, sy: 0, dx: 0, dy: 0 };
const stickEl = $('stick'), knobEl = $('knob');
const cv = renderer.domElement;
cv.addEventListener('pointerdown', (e) => {
  if (G.over || inp.down) return;
  inp.down = true; inp.id = e.pointerId; inp.sx = e.clientX; inp.sy = e.clientY; inp.dx = inp.dy = 0;
  if (!G.started) { G.started = true; $('hand').style.display = 'none'; }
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
const up = (e) => { if (e.pointerId !== inp.id) return; inp.down = false; inp.id = -1; stickEl.style.display = 'none'; };
cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
$('again').addEventListener('click', () => reset());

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

// ---------- AI ----------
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
  if (thr && td < 16 + Math.sqrt(thr.n) * 1.6) { // flee, but bend toward centre so we don't pin on cliffs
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
  let bi = -1, bd = 1e9; // sample villagers, prefer close clusters
  for (let k = 0; k < 40; k++) {
    const i = (Math.random() * hiN) | 0; if (ua[i] !== VILL) continue;
    const d = Math.hypot(ux[i] - A.x, uz[i] - A.z) + (Math.hypot(ux[i], uz[i]) > G.fogR * 0.8 ? 200 : 0);
    if (d < bd) { bd = d; bi = i; }
  }
  if (bi >= 0) { A.tx = ux[bi]; A.tz = uz[bi]; }
}

// ---------- simulation ----------
const cnt = new Int32Array(NA);
function step(dt) {
  if (G.over) return;
  if (G.started) G.t += dt;
  const t = G.t;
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
  }
  // grid
  cellHead.fill(-1);
  for (let i = 0; i < hiN; i++) {
    if (ua[i] === DEAD) continue;
    const c = clamp(((uz[i] + GOFF) / CELL) | 0, 0, GN - 1) * GN + clamp(((ux[i] + GOFF) / CELL) | 0, 0, GN - 1);
    cellNext[i] = cellHead[c]; cellHead[c] = i;
  }
  cnt.fill(0);
  const fogR2 = G.fogR * G.fogR;
  for (let i = 0; i < hiN; i++) {
    const a = ua[i]; if (a === DEAD) continue;
    if (upop[i] > 0) upop[i] = Math.max(0, upop[i] - dt * 3);
    if (a === VILL) { // villagers mill about
      if (Math.random() < dt * 0.5) { const ang = rand(0, 6.28), s = Math.random() < 0.4 ? 0 : 0.9; uvx[i] = Math.cos(ang) * s; uvz[i] = Math.sin(ang) * s; }
      ux[i] += uvx[i] * dt; uz[i] += uvz[i] * dt;
      if (ux[i] * ux[i] + uz[i] * uz[i] > PLAY_R * PLAY_R) { uvx[i] = -ux[i] * 0.02; uvz[i] = -uz[i] * 0.02; }
      if (ux[i] * ux[i] + uz[i] * uz[i] > fogR2 && Math.random() < dt) killUnit(i);
      continue;
    }
    const A = armies[a]; cnt[a]++;
    // formation target: blob trailing the banner while moving, tight spear square when halted
    const n = Math.max(A.n, 1); let ox, oz;
    if (A.mv) {
      const u = uqx[i] * 2, v = uqz[i] * 2, R = 0.5 * Math.sqrt(n) + 0.8;
      const lx = u * Math.sqrt(1 - v * v / 2) * R, lz = v * Math.sqrt(1 - u * u / 2) * R + R * 0.75;
      ox = lx * -A.hz + lz * -A.hx; oz = lx * A.hx + lz * -A.hz;
    } else {
      const S = 0.62 * Math.sqrt(n) + 0.6, lx = uqx[i] * S, lz = uqz[i] * S;
      ox = lx * -A.hz - lz * A.hx; oz = lx * A.hx - lz * A.hz;
    }
    const tx = A.x + ox, tz = A.z + oz;
    let dx = tx - ux[i], dz = tz - uz[i]; const d = Math.hypot(dx, dz) || 1e-4;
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
        else if (b === VILL) { if (e2 < (a === PLAYER ? 1.7 : 0.55)) { ua[j] = a; villN--; upop[j] = 1; uhp[j] = 1; uhit[j] = -1; if (a === PLAYER) tickAcc++; } }
        else if (e2 < 1.1 && foe < 0) foe = j;
      }
    }
    if (foe >= 0) {
      const B = ua[foe]; let m = A.mv ? 1 : 0.5;
      if (A.mv) { const fx = ux[foe] - A.x, fz = uz[foe] - A.z, fl = Math.hypot(fx, fz) || 1; if ((fx * A.hx + fz * A.hz) / fl < 0.3) m = 2; }
      uhp[i] -= dt * DMG * m; uhit[i] = B; vx *= 0.25; vz *= 0.25;
    }
    if (ux[i] * ux[i] + uz[i] * uz[i] > fogR2) uhp[i] -= dt * 0.15;
    vx += px * 6; vz += pz * 6;
    uvx[i] += (vx - uvx[i]) * Math.min(1, dt * 8); uvz[i] += (vz - uvz[i]) * Math.min(1, dt * 8);
    ux[i] += uvx[i] * dt; uz[i] += uvz[i] * dt;
    if (uhp[i] <= 0) { if (uhit[i] >= 0) A.lastHit = uhit[i]; killUnit(i); cnt[a]--; }
  }
  for (const A of armies) {
    A.n = cnt[A.id]; A.rad = 0.5 * Math.sqrt(Math.max(1, A.n)) + 1;
    if (A.alive && A.n === 0 && G.started) bannerFall(A);
  }
  // camps
  for (const c of camps) {
    let who = -1;
    for (const A of armies) if (A.alive && A.id !== c.owner && Math.hypot(A.x - c.x, A.z - c.z) < CAMP_R) { who = A.id; break; }
    if (who >= 0 && who === c.cap) { c.capT += dt; if (c.capT >= 3) { c.owner = who; c.cap = -1; c.capT = 0; c.pop = 0.001; if (who === PLAYER) feed(`<span style="color:${hex(0)}">Camp taken!</span> +1 every 2s`); } }
    else { c.cap = who; c.capT = 0; }
    if (c.owner >= 0 && armies[c.owner].alive && (c.spawnT += dt) >= 2) { c.spawnT = 0; spawnUnit(c.owner, c.x + rand(-1, 1), c.z + rand(-1, 1)); armies[c.owner].n++; if (c.owner === PLAYER) showTick(1, c.sx, c.sy - 40); }
  }
  // villagers respawn (before the fog closes in)
  if (G.started && t < FOG_AT + 8 && villN < 1100 && Math.random() < dt * 12) spawnVillager(Math.min(PLAY_R, G.fogR * 0.85));
  // end conditions
  if (!G.started) return;
  let alive = 0; for (const A of armies) if (A.alive) alive++;
  if (!armies[PLAYER].alive || alive <= 1 || t >= MATCH) endMatch(alive);
}
function bannerFall(A) {
  A.alive = false; A.fall = 0.001; A.lb.style.display = 'none';
  const K = A.lastHit >= 0 ? armies[A.lastHit] : null;
  G.log.push(G.t.toFixed(1) + ' ' + (K ? K.name : 'fog') + ' > ' + A.name);
  feed(K ? `<span style="color:${hex(K.id)}">${K.name}</span> ⚔ <span style="color:${hex(A.id)}">${A.name}</span>` : `<span style="color:${hex(A.id)}">${A.name}</span> lost in the fog`);
  if (A.id === PLAYER) G.place = armies.filter((B) => B.alive).length + 1;
  for (const c of camps) if (c.owner === A.id) c.owner = -1;
}
function endMatch(alive) {
  G.over = true;
  const P = armies[PLAYER]; let lead = null;
  for (const A of armies) if (A.alive && A !== P && (!lead || A.n > lead.n)) lead = A;
  let place = G.place;
  if (P.alive) { place = 1; for (const A of armies) if (A.alive && A !== P && A.n > P.n) place++; }
  G.place = place;
  $('place').textContent = place === 1 ? '👑 1st' : ORD(place);
  $('placeSub').textContent = P.alive ? `of 8 banners · ${P.n} soldiers` : 'your banner fell';
  $('miss').textContent = place === 1 ? (lead ? `Crowned! ${P.n - lead.n} ahead of ${lead.name}` : 'Last banner standing!')
    : `${Math.max(1, (lead ? lead.n : 0) - P.n + 1)} short of the crown`;
  $('horn').textContent = alive <= 1 ? 'LAST BANNER!' : 'HORN!'; $('horn').style.opacity = 1;
  inp.down = false; stickEl.style.display = 'none';
  setTimeout(() => { $('horn').style.opacity = 0; $('end').classList.add('show'); }, STEP ? 50 : 900);
}

// ---------- labels: hide ones overlapping a nearer label; red arrows for bigger armies closing in ----------
const crownEl = $('crown'), ord = new Int8Array(NA);
const pr = (A) => (A.id === PLAYER ? 1e9 : A.sy); // you first, then nearer (lower on screen) labels
function layoutLabels() {
  const P = armies[PLAYER], W = innerWidth, H = innerHeight;
  let m = 0;
  for (const A of armies) if (A.alive) { let j = m++; while (j > 0 && pr(armies[ord[j - 1]]) < pr(A)) { ord[j] = ord[j - 1]; j--; } ord[j] = A.id; }
  for (let k = 0; k < m; k++) {
    const A = armies[ord[k]]; let hide = false;
    for (let q = 0; q < k && !hide; q++) {
      const B = armies[ord[q]]; if (B.lb.style.visibility === 'hidden') continue;
      hide = Math.abs(A.sx - B.sx) < (A.lbW + B.lbW) / 2 && Math.abs(A.sy - B.sy) < 20;
    }
    A.lb.style.visibility = hide ? 'hidden' : 'visible';
  }
  for (const A of armies) {
    let show = false;
    if (A !== P && A.alive && P.alive && A.n > P.n && !G.over) {
      const dx = P.x - A.x, dz = P.z - A.z, d = Math.hypot(dx, dz);
      const off = A.sx < 10 || A.sx > W - 10 || A.sy < 90 || A.sy > H - 20;
      if (off && d < 55 && A.mv && (A.hx * dx + A.hz * dz) / d > 0.5) {
        show = true;
        const cx = W / 2, cy = H / 2, ex = A.sx - cx, ey = A.sy - cy, k = Math.min((W / 2 - 22) / (Math.abs(ex) || 1e-3), (H / 2 - 70) / (Math.abs(ey) || 1e-3));
        A.arw.style.transform = `translate(${(cx + ex * k) | 0}px,${(cy + ey * k) | 0}px) rotate(${(Math.atan2(ey, ex) * 57.3 + 90) | 0}deg)`;
      }
    }
    A.arw.style.display = show ? 'block' : 'none';
  }
}

// ---------- render ----------
const camT = new THREE.Vector3(0, 0, 48), proj = new THREE.Vector3(), PITCH = 55 * Math.PI / 180;
let prevRank = 8, dropTO = 0, camD = 60, wind = 0, rankTxt = '', cntTxt = '', timTxt = '';
function render(dt) {
  wind += dt;
  // instances
  let k = 0, ks = 0, kv = 0;
  for (let i = 0; i < hiN; i++) {
    const a = ua[i]; if (a === DEAD) continue;
    const isV = a === VILL ? 1 : 0, UM = MM[isV], UC = MC[isV], o = (isV ? kv : ks) * 16, oc = (isV ? kv++ : ks++) * 3, so = k * 16;
    const vx = uvx[i], vz = uvz[i];
    if (vx * vx + vz * vz > 0.05) { const want = Math.atan2(vx, vz); let d = want - uyaw[i]; d -= Math.round(d / 6.283) * 6.283; uyaw[i] += d * Math.min(1, dt * 10); }
    const s = 1 + upop[i] * 0.9 * Math.sin(upop[i] * 3.1), c = Math.cos(uyaw[i]) * s, sn = Math.sin(uyaw[i]) * s;
    let y = hgt(ux[i], uz[i]), bob = (vx * vx + vz * vz > 1) ? Math.abs(Math.sin(wind * 14 + i)) * 0.08 : 0, glow = 0;
    if (isV) { // "join me" hop, stronger and glowing when your banner is near
      const P = armies[PLAYER], ddx = ux[i] - P.x, ddz = uz[i] - P.z, near = P.alive ? clamp(1 - (Math.sqrt(ddx * ddx + ddz * ddz) - P.rad) / 7, 0, 1) : 0;
      glow = near; bob = Math.max(0, Math.sin(wind * (4 + near * 4) + i * 1.7)) * (0.12 + near * 0.3);
    }
    UM[o] = c; UM[o + 1] = 0; UM[o + 2] = -sn; UM[o + 3] = 0; UM[o + 4] = 0; UM[o + 5] = s; UM[o + 6] = 0; UM[o + 7] = 0;
    UM[o + 8] = sn; UM[o + 9] = 0; UM[o + 10] = c; UM[o + 11] = 0; UM[o + 12] = ux[i]; UM[o + 13] = y + bob; UM[o + 14] = uz[i]; UM[o + 15] = 1;
    SM[so] = 0.9; SM[so + 1] = SM[so + 2] = SM[so + 3] = SM[so + 4] = 0; SM[so + 5] = 1; SM[so + 6] = SM[so + 7] = SM[so + 8] = SM[so + 9] = 0; SM[so + 10] = 0.9;
    SM[so + 11] = 0; SM[so + 12] = ux[i]; SM[so + 13] = y + 0.06; SM[so + 14] = uz[i]; SM[so + 15] = 1;
    const rgb = a === VILL ? VILL_RGB : teamRGB[a], f = 1 + upop[i] * 0.8;
    if (isV) { const g = 1 + glow * (0.45 + 0.2 * Math.sin(wind * 8)); UC[oc] = rgb[0] * g; UC[oc + 1] = rgb[1] * g; UC[oc + 2] = rgb[2] * g * (1 - glow * 0.2); }
    else { UC[oc] = Math.min(1, rgb[0] * f); UC[oc + 1] = Math.min(1, rgb[1] * f); UC[oc + 2] = Math.min(1, rgb[2] * f); }
    k++;
  }
  shadowMesh.count = k; unitMesh.count = ks; villMesh.count = kv; G.units = k;
  shadowMesh.instanceMatrix.needsUpdate = true;
  unitMesh.instanceMatrix.needsUpdate = unitMesh.instanceColor.needsUpdate = villMesh.instanceMatrix.needsUpdate = villMesh.instanceColor.needsUpdate = true;
  // banners
  for (const A of armies) {
    if (!A.alive) {
      if (A.fall > 0) { A.fall += dt; A.tilt.rotation.z = -Math.min(1.5, A.fall * A.fall * 2.5); if (A.fall > 2.2) { A.grp.visible = false; A.fall = 0; } }
      continue;
    }
    const y = hgt(A.x, A.z), sc = 1 + Math.min(1.6, Math.sqrt(A.n) / 12);
    A.grp.position.set(A.x, y, A.z); A.tilt.scale.setScalar(sc);
    A.tilt.rotation.x = A.mv ? A.hz * 0.12 : 0; A.tilt.rotation.z = A.mv ? -A.hx * 0.12 : 0;
    A.grp.children[1].rotation.y = Math.atan2(A.hx, A.hz);
    const p = A.cloth.geometry.attributes.position, arr = p.array, base = A.base, ph = wind * (A.mv ? 9 : 5) + A.id;
    for (let v = 0; v < arr.length; v += 3) { const x = base[v]; arr[v + 2] = Math.sin(x * 2.4 - ph) * 0.22 * x + Math.sin(base[v + 1] * 3 + ph * 0.7) * 0.05 * x; arr[v + 1] = base[v + 1] - x * x * 0.03; }
    p.needsUpdate = true; A.cloth.geometry.computeVertexNormals();
    proj.set(A.x, y + 6.6 * sc, A.z).project(camera);
    A.sx = (proj.x * 0.5 + 0.5) * innerWidth; A.sy = (-proj.y * 0.5 + 0.5) * innerHeight;
    const P0 = armies[PLAYER], cmp = A === P0 || !P0.alive ? '' : A.n < P0.n ? 'lo' : A.n > P0.n ? 'hi' : '';
    const key = A.n * 4 + (cmp === 'lo' ? 1 : cmp === 'hi' ? 2 : 0);
    if (key !== A.lbKey) { A.lbKey = key; A.lb.innerHTML = A === P0 ? 'YOU ' + A.n : A.name + `<b class="${cmp}">${A.n}</b>`; A.lbW = A.lb.offsetWidth; }
    A.lb.style.transform = `translate(${(A.sx - A.lbW / 2) | 0}px,${(A.sy - 22) | 0}px)`;
  }
  layoutLabels();
  // camps
  for (const c of camps) {
    c.ring.material.color.setHex(c.owner >= 0 ? COLS[c.owner] : 0xffffff);
    c.flag.material.color.setHex(c.owner >= 0 ? COLS[c.owner] : 0xeeeeee);
    c.flag.rotation.y = Math.sin(wind * 3 + c.x) * 0.3;
    const pr = c.cap >= 0 ? c.capT / 3 : 0; c.disc.visible = pr > 0;
    if (pr > 0) { c.disc.geometry.setDrawRange(0, Math.ceil(pr * 64) * 6); c.disc.material.color.setHex(COLS[c.cap]); }
    if (c.pop > 0) c.pop = Math.min(1, c.pop + dt * 2.2);
    const ps = c.owner < 0 ? 0.001 : c.pop >= 1 ? 1 : 1 + Math.sin(c.pop * Math.PI) * 0.8;
    c.flag.scale.set(ps * 1.6, ps * 1.6, 1); c.flag.position.y = c.y + 4.0 + (c.pop < 1 && c.owner >= 0 ? (1 - c.pop) * 2 : 0);
    proj.set(c.x, c.y + 3, c.z).project(camera); c.sx = (proj.x * 0.5 + 0.5) * innerWidth; c.sy = (-proj.y * 0.5 + 0.5) * innerHeight;
  }
  glowMat.opacity = 0.28 + 0.14 * Math.sin(wind * 2.2);
  proj.set(0, 12, 0).project(camera); crownEl.style.transform = `translate(${((proj.x * 0.5 + 0.5) * innerWidth) | 0}px,${((-proj.y * 0.5 + 0.5) * innerHeight) | 0}px)`;
  // fog
  const fr = G.fogR < 200 ? G.fogR : 0; fogWall.visible = fogFloor.visible = fr > 0;
  if (fr) { fogWall.scale.set(fr, 1, fr); fogWall.position.y = 3; fogFloor.scale.setScalar(fr); fogFloor.position.y = 1.0; }
  // camera: follow your banner (or the leader once you fall), zoom out as the army grows
  const P = armies[PLAYER]; let F = P;
  if (!P.alive) for (const A of armies) if (A.alive && (F === P || A.n > F.n)) F = A;
  const want = 52 + Math.min(95, Math.sqrt(Math.max(F.n, 1)) * 4.2) + (G.fogR < 200 ? 8 : 0);
  camD += (want - camD) * Math.min(1, dt * 1.5);
  camT.x += (F.x - camT.x) * Math.min(1, dt * 4); camT.z += (F.z - camT.z) * Math.min(1, dt * 4);
  camera.position.set(camT.x, camT.y + Math.sin(PITCH) * camD, camT.z + Math.cos(PITCH) * camD);
  camera.lookAt(camT.x, camT.y, camT.z - camD * 0.08);
  // HUD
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
  fpsAcc += real; fpsN++; if (fpsAcc > 1) { G.fps = fpsN / fpsAcc; fpsAcc = 0; fpsN = 0; }
  const t0 = performance.now();
  if (STEP) for (let s = 0; s < STEP; s++) step(1 / 60);
  else step(Math.min(real, 1 / 30));
  G.simMs = performance.now() - t0;
  render(STEP ? STEP / 60 : Math.min(real, 1 / 30));
  G.frames++;
  requestAnimationFrame(frame);
}
reset();
requestAnimationFrame(frame);
