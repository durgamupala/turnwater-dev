import * as THREE from 'three';
import { Body, Nav } from './body';
import { AIR, Cine, GRADE, hookAir, installAir, paintSky, Puffs, type SkyLook } from './cine';
import { Garden } from './garden';
import { at, FLOOR, Home, type Use } from './home';
import { HouseSound } from './housesound';
import { indoorAll } from './indoor';
import { Hud, type Dot } from './livehud';
import { groundAt, land, Tufts } from './place';
import { HOME } from './town';
import { overnight } from './worldsave';

/* A day at home, in first person: tap the floor to walk, tap a dot to use the thing, drag to look round.
   ?shot keeps the picture for photographs, ?manual lets a test drive the clock (window.__live). */
const q = new URLSearchParams(location.search), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
const hud = new Hud(), cine = new Cine(Number(q.get('dpr') ?? Math.min(devicePixelRatio, 1.6))), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, 0.03, 2600), snd = new HouseSound(), tl = new THREE.TextureLoader();
installAir(); scene.fog = new THREE.FogExp2(0xffffff, 0.001); scene.add(cam);
const sun = new THREE.DirectionalLight(0xffffff, 3), fill = new THREE.HemisphereLight(0xffffff, 0x665544, 0); sun.castShadow = true; sun.shadow.mapSize.setScalar(2048); sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.02; scene.add(sun, sun.target, fill);

// ---------- the light of the day ----------
interface Mood { dir: THREE.Vector3; sunC: THREE.Color; sunK: number; sky: Omit<SkyLook, 'sun'>; cool: THREE.Color; warm: THREE.Color; haze: number; env: number; inK: number; amb: THREE.Color; out: number; in: number; dusk: number }
const MOOD: Record<'morning' | 'evening', Mood> = {
  morning: { dir: V(-0.50, 0.42, -0.76).normalize(), sunC: C(1.0, 0.80, 0.56), sunK: 6.2, sky: { zenith: C(0.10, 0.23, 0.50), mid: C(0.26, 0.44, 0.68), low: C(0.72, 0.74, 0.72), glow: C(1.1, 0.72, 0.38), disc: C(70, 52, 32), cloudLit: C(1.5, 1.22, 0.95), cloudDark: C(0.34, 0.40, 0.50), cover: 0.50, seed: 7.7, scale: 0.8, ground: C(0.16, 0.17, 0.11) }, cool: C(0.36, 0.47, 0.58), warm: C(0.70, 0.46, 0.25), haze: 0.0016, env: 0.85, inK: 1.9, amb: C(0.20, 0.19, 0.165), out: 0.80, in: 1.5, dusk: 0 },
  evening: { dir: V(0.80, 0.115, -0.46).normalize(), sunC: C(1.0, 0.46, 0.18), sunK: 4.2, sky: { zenith: C(0.030, 0.060, 0.17), mid: C(0.11, 0.13, 0.25), low: C(0.62, 0.32, 0.20), glow: C(1.5, 0.52, 0.16), disc: C(60, 24, 8), cloudLit: C(1.5, 0.60, 0.30), cloudDark: C(0.085, 0.085, 0.15), cover: 0.50, seed: 3.1, scale: 0.8, ground: C(0.055, 0.05, 0.045) }, cool: C(0.13, 0.14, 0.22), warm: C(0.75, 0.32, 0.13), haze: 0.0018, env: 0.75, inK: 1.5, amb: C(0.05, 0.042, 0.04), out: 1.25, in: 2.1, dusk: 1 },
};
let mood = MOOD.morning, skyTex: THREE.Texture | null = null; const lit = V();
function setMood(m: Mood, home: Home) {
  mood = m; const old = scene.environment, s = paintSky(cine.renderer, { sun: m.dir, ...m.sky }); scene.background = s.back; scene.environment = s.env; scene.environmentIntensity = m.env; skyTex?.dispose(); old?.dispose(); skyTex = s.back; cine.sun.copy(m.dir);
  AIR.uAirSun.value.copy(m.dir); AIR.uAirCool.value.copy(m.cool); AIR.uAirWarm.value.copy(m.warm); AIR.uAirD.value.set(m.haze, 0.02, 0, 9); sun.color.copy(m.sunC); sun.intensity = m.sunK; lit.copy(m.dir);
  home.dusk = m.dusk; home.light((n) => { const up = m.sky.low.clone().lerp(m.sky.mid, 0.55), g = m.sky.ground!.clone().multiplyScalar(1.6), f = Math.max(0, n.dot(m.dir)); return up.multiplyScalar(0.62).add(g.multiplyScalar(0.38)).add(m.sky.glow.clone().multiplyScalar(f * 0.55)).multiplyScalar(m.inK * 1.5); }, 1, m.amb);
  cine.grade = GRADE({ exposure: 1, bloom: 0.42, threshold: 1.5, shafts: 0.25, shadow: C(0.95, 0.99, 1.05), light: C(1.03, 1.0, 0.96), sat: 1.08, contrast: 1.06, vignette: 0.22, grain: 0.02 });
}
// near you the shadows are fine; outside and riding they reach further
let shSize = 0; function shadows(p: THREE.Vector3, size: number) { const c = sun.shadow.camera; if (size !== shSize) { shSize = size; c.left = c.bottom = -size; c.right = c.top = size; c.near = 1; c.far = 160; c.updateProjectionMatrix(); sun.shadow.normalBias = size > 12 ? 0.05 : 0.018; } const tx = size * 2 / sun.shadow.mapSize.x, R = new THREE.Matrix4().lookAt(lit, V(), V(0, 1, 0)), x = V().setFromMatrixColumn(R, 0), y = V().setFromMatrixColumn(R, 1); const u = Math.round(p.dot(x) / tx) * tx, v = Math.round(p.dot(y) / tx) * tx, w = p.dot(lit); sun.target.position.set(0, 0, 0).addScaledVector(x, u).addScaledVector(y, v).addScaledVector(lit, w); sun.position.copy(sun.target.position).addScaledVector(lit, 70); }

const nav = new Nav(HOME.x - 30, HOME.z - 27, HOME.x + 28, HOME.z + 26), me = new Body(cam, nav, snd), puffs = new Puffs(500, 600, C(0.5, 0.42, 0.34)); scene.add(puffs.group);
me.floor = Home.floorAt; me.indoors = Home.inside; const home = new Home(me, snd, puffs), garden = new Garden(); let expo = 1, acting = false, t = 0; const uses: Use[] = [];

async function start() {
  me.feet.copy(at(-2.2, 0, 1.95)); me.feet.set(HOME.x - 0.75, FLOOR, HOME.z - 0.2); me.yaw = 0.0; me.eye.copy(me.feet).setY(FLOOR + me.eyeH);
  const g = land(tl), tufts = new Tufts(innerWidth < 700 ? 9000 : 16000); scene.add(g, tufts.mesh); await Promise.all([home.load(tl, (k) => hud.load(k * 0.8)), garden.load(tl, nav)]); scene.add(home.root, home.sub, garden.root); setMood(MOOD[(q.get('mood') as 'morning') ?? 'morning'] ?? MOOD.morning, home);
  uses.push(...home.uses, ...garden.uses(me, home, snd)); me.yaw = Math.atan2(HOME.x - 2.6 - me.feet.x, HOME.z + 3.9 - me.feet.z); me.pitch = -0.14; const hold = new THREE.Group(); hold.name = 'hold'; indoorAll(home.root);
  await cine.renderer.compileAsync(scene, cam).catch(() => { /* compiles as it draws */ }); snd.loop('fire', 0.2); snd.loop('birds', 0.7); snd.loop('wind', 0.1);
  { const rt = new THREE.WebGLRenderTarget(320, 448, { samples: 4, type: THREE.HalfFloatType }), c = new THREE.PerspectiveCamera(38, 320 / 448, 0.5, 2600); c.position.set(HOME.x - 25, FLOOR + 26, HOME.z + 60); c.lookAt(HOME.x + 24, FLOOR + 8, HOME.z - 60); shadows(V(HOME.x, FLOOR, HOME.z - 20), 60); cine.renderer.setRenderTarget(rt); cine.renderer.render(scene, c); cine.renderer.setRenderTarget(null); rt.texture.generateMipmaps = false; home.hang(rt.texture); }
  home.sleep = async () => { await me.tw(1.6, (k) => hud.fade(k)); home.on.radio = false; snd.loop('radio', 0); const made = overnight(); home.morning(); home.on.fire = true; home.clock = 6 * 3600 + 42 * 60; home.day.slept++; setMood(MOOD.morning, home); await me.wait(1.2); snd.play('chime'); await me.tw(2.2, (k) => hud.fade(1 - k)); hud.say(made ? 'Overnight, your people built something new.' : 'Good morning.', 4); };
  tick(0.016); hud.load(1); (window as unknown as { __ready?: () => void }).__ready?.(); (window as unknown as { __ok: boolean }).__ok = true; if (!q.has('manual')) requestAnimationFrame(loop);
  if (!q.has('shot')) hud.say('Good morning. Breakfast?', 4); tufting = tufts;
}
let tufting: Tufts | null = null, last = 0; function loop(n: number) { const dt = Math.min(0.05, (n - last) / 1000 || 0.016); last = n; tick(dt); requestAnimationFrame(loop); }

const scr = V(), fwd = V(); function dots() {
  const out: Dot[] = [], W = innerWidth, Hh = innerHeight, next = acting ? null : (home.next() ?? garden.next(home)); cam.getWorldDirection(fwd); const inside = Home.inside(me.eye.x, me.eye.z);
  if (!acting) for (const u of uses) { if (!u.on()) continue; const p = u.p(), big = u.id === next, d = Math.hypot(p.x - me.eye.x, p.z - me.eye.z); if (!big && (d > (u.near ?? 1.9) * 1.6 || me.walking && d > 2.5)) continue; if (!big && Home.inside(p.x, p.z) !== inside) continue; scr.copy(p).project(cam); const front = p.clone().sub(me.eye).dot(fwd) > 0.05; let x = (scr.x * 0.5 + 0.5) * W, y = (0.5 - scr.y * 0.5) * Hh;
    const say = u.say(), hw = 30 + say.length * (big ? 4.8 : 4.1); if (big) { const m = hw + 8; if (!front) { const right = V().setFromMatrixColumn(cam.matrixWorld, 0).dot(p.clone().sub(me.eye)); x = right > 0 ? W - m : m; y = Hh * 0.5; } x = Math.max(m, Math.min(W - m, x)); y = Math.max(130, Math.min(Hh - 70, front ? y - 54 : y)); } else if (!front || x < 8 || x > W - 8 || y < 60 || y > Hh - 20) continue; else if (d < (u.near ?? 1.9)) x = Math.max(hw + 4, Math.min(W - hw - 4, x));
    out.push({ id: u.id, x, y, say, big, near: !big && d < (u.near ?? 1.9) }); }
  // dots never sit on top of each other: the bright one wins, then the nearest to the middle
  out.sort((a, b) => Number(b.big) - Number(a.big) || Math.hypot(a.x - W / 2, a.y - Hh / 2) - Math.hypot(b.x - W / 2, b.y - Hh / 2)); const keep: Dot[] = []; let named = 0; for (const d of out) { if (d.near && ++named > (next ? 1 : 3)) d.near = false; const w = d.big ? 95 : d.near ? 70 : 16; if (keep.some((k) => Math.abs(k.x - d.x) < w + (k.big ? 95 : k.near ? 70 : 16) && Math.abs(k.y - d.y) < 44)) { if (d.near) { d.near = false; if (keep.some((k) => Math.abs(k.x - d.x) < 18 + (k.big ? 95 : k.near ? 70 : 16) && Math.abs(k.y - d.y) < 34)) continue; } else continue; } keep.push(d); } hud.draw(keep);
}
async function act(id: string) { if (acting) return; const u = uses.find((x) => x.id === id); if (!u || !u.on()) return; snd.wake(); acting = true; try { if (home.seat && home.seat !== 'table' && u.from && !['radio', 'fire', 'lamp'].includes(id)) await home.rise(); if (u.from && me.mode === 'walk') { me.look(u.p()); const ok = await me.go(...u.from); if (!ok) return; } await u.run(); } finally { acting = false; } }
hud.onDot = (id) => void act(id); hud.onMute = (m) => { snd.wake(); snd.mute(m); }; hud.onStand = () => { if (!acting) { acting = true; void home.rise().finally(() => { acting = false; }); } };

// ---------- touch ----------
let down: { x: number; y: number; t: number; moved: number; id: number } | null = null; const rayc = new THREE.Raycaster();
function floorHit(x: number, y: number): THREE.Vector3 | null { rayc.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), cam); const o = rayc.ray.origin, d = rayc.ray.direction, p = V(); let was = 0; for (let s = 0.3; s < 90; s *= 1.06) { p.copy(o).addScaledVector(d, s); if (p.y < Home.floorAt(p.x, p.z)) { let a = was, b = s; for (let i = 0; i < 8; i++) { const m = (a + b) / 2; p.copy(o).addScaledVector(d, m); if (p.y < Home.floorAt(p.x, p.z)) b = m; else a = m; } return p; } was = s; } return null; }
const mark = new THREE.Mesh(new THREE.RingGeometry(0.10, 0.135, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffd27a, transparent: true, depthWrite: false, fog: false })); mark.visible = false; scene.add(mark); let markT = 0;
const cv = cine.renderer.domElement; cv.addEventListener('pointerdown', (e) => { snd.wake(); down = { x: e.clientX, y: e.clientY, t: t, moved: 0, id: e.pointerId }; cv.setPointerCapture(e.pointerId); });
cv.addEventListener('pointermove', (e) => { if (!down || e.pointerId !== down.id) return; const dx = e.clientX - down.x, dy = e.clientY - down.y; down.moved += Math.hypot(dx, dy); down.x = e.clientX; down.y = e.clientY; if (down.moved > 7) { const k = 2.4 / Math.min(innerWidth, 700); me.turn(dx * k, dy * k); } });
const up = (e: PointerEvent) => { if (!down || e.pointerId !== down.id) return; const d = down; down = null; if (d.moved > 7 || acting) return; if (me.mode !== 'walk') { return; } const p = floorHit(d.x, d.y); if (!p) return; me.look(null); void me.go(p.x, p.z); const to = me.dest; if (to) { mark.position.set(to[0], Home.floorAt(...to) + 0.03, to[1]); markT = 0.8; } }; cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', () => { down = null; });
const keys = new Set<string>(); addEventListener('keydown', (e) => { keys.add(e.code); snd.wake(); }); addEventListener('keyup', (e) => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
addEventListener('resize', () => { cam.aspect = innerWidth / innerHeight; fov(); }); function fov() { cam.fov = (cam.aspect < 0.8 ? 66 : 56) + me.fov; cam.updateProjectionMatrix(); } fov();

function tick(dt: number, draw = true) {
  t += dt; const k = (a: string, b: string) => Number(keys.has(a) || keys.has(b)); me.key.x = acting ? 0 : k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft'); me.key.z = acting ? 0 : k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown'); me.update(dt); home.update(dt, 1); garden.update(dt, me); puffs.update(dt); tufting?.update(me.eye, t);
  const inn = Home.inside(me.eye.x, me.eye.z), want = inn ? mood.in : mood.out; expo += (want - expo) * Math.min(1, dt * 2.2); cine.grade.exposure = expo; shadows(me.eye.clone().addScaledVector(me.dir().setY(0).normalize(), inn ? 1.5 : 14), inn ? 8 : 26); snd.loop('wind', inn ? 0.10 : 0.55);
  if (markT > 0) { markT -= dt; mark.visible = markT > 0; (mark.material as THREE.MeshBasicMaterial).opacity = Math.min(1, markT * 2); mark.scale.setScalar(1.5 - 0.5 * Math.min(1, (0.8 - markT) * 4)); }
  hud.top(!!home.seat && home.seat !== 'bed' && !acting, false); if (draw) { dots(); cine.render(scene, cam); }
}
Object.assign(window, { __live: { get acting() { return acting; }, /** do one thing from start to finish, or stop after s seconds to look */ do: async (id: string, s = 60) => { void act(id); let n = 0; const m = new MessageChannel(), turn = () => new Promise<void>((r) => { m.port1.onmessage = () => r(); m.port2.postMessage(0); }); await turn(); while (acting && n < s * 30) { tick(1 / 30, false); n++; await turn(); } tick(1 / 30); return [id, +(n / 30).toFixed(1), acting, home.next()]; }, me, home, garden, scene, cam, cine, tick, act, uses, hud, setMood: (m: 'morning' | 'evening') => setMood(MOOD[m], home), THREE, at, sun, /** run the clock without drawing */ run: (s: number) => { for (let i = 0; i < s * 30; i++) tick(1 / 30, false); }, seek: async (s: number) => { for (let i = 0; i < s * 30; i++) { tick(1 / 30, false); await null; await null; await null; await null; } } } });
void hookAir; void groundAt; start().catch((e) => { console.error(e); hud.fail('The house did not load. Check your connection and try again.'); });
