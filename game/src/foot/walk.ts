import * as THREE from 'three';
import { Steps, type Ground } from '../audio/steps';
import { Body, Nav, wrap } from '../next/body';
import { AIR, airOn, Cine, GRADE, installAir, paintSky, Puffs, type SkyLook } from '../next/cine';
import { FLOOR, Home, type Use } from '../next/home';
import { DOOR, OUT } from '../next/house';
import { HouseSound } from '../next/housesound';
import { indoorAll } from '../next/indoor';
import { Hud, type Dot } from '../next/livehud';
import { HOME } from '../next/town';
import { Eye } from './eye';
import { Fight } from './fight';
import { Folk } from './folk';
import { Hero, PACE } from './hero';
import { Solids } from './solids';
import { Stick } from './stick';
import { HALF, LANES, LEN, S0, Town, wx, wz } from './town';

/* Hearthlow on foot: you, seen over the shoulder, free to go where you like. Near a thing you can use, one button says what it does;
   using it moves the picture into your own eyes, where the home's own handwork (home.ts) plays, and then back out.
   ?manual lets a test drive the clock (window.__foot), ?shot keeps the picture for photographs, ?fps shows the speed. */
const q = new URLSearchParams(location.search), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
const hud = new Hud(), cine = new Cine(Number(q.get('dpr') ?? Math.min(devicePixelRatio, 1.6))), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(66, innerWidth / innerHeight, 0.05, 1200), snd = new HouseSound(), tl = new THREE.TextureLoader();
installAir(); scene.fog = new THREE.FogExp2(0xffffff, 0.001); scene.add(cam);
const sun = new THREE.DirectionalLight(0xffffff, 3), fill = new THREE.HemisphereLight(0xffffff, 0x665544, 0); sun.castShadow = true; sun.shadow.mapSize.setScalar(2048); sun.shadow.bias = -0.0003; scene.add(sun, sun.target, fill);

// ---------- light: the same low sun the painted street is lit by (38 degrees off the road, 24 up) ----------
interface Mood { dir: THREE.Vector3; sunC: THREE.Color; sunK: number; sky: Omit<SkyLook, 'sun'>; cool: THREE.Color; warm: THREE.Color; haze: number; env: number; inK: number; amb: THREE.Color; out: number; in: number; dusk: number }
const rad = Math.PI / 180, toSun = (az: number, el: number) => V(Math.cos(az * rad) * Math.cos(el * rad), Math.sin(el * rad), -Math.sin(az * rad) * Math.cos(el * rad));
const MOOD: Record<'morning' | 'evening', Mood> = {
  morning: { dir: toSun(38, 27), sunC: C(1.0, 0.74, 0.48), sunK: 6.4, sky: { zenith: C(0.10, 0.20, 0.42), mid: C(0.30, 0.42, 0.58), low: C(0.86, 0.74, 0.60), glow: C(1.5, 0.92, 0.46), disc: C(70, 44, 22), cloudLit: C(1.5, 1.12, 0.78), cloudDark: C(0.34, 0.36, 0.42), cover: 0.46, seed: 5.4, scale: 0.9, ground: C(0.16, 0.14, 0.12) }, cool: C(0.36, 0.43, 0.54), warm: C(1.35, 0.86, 0.50), haze: 0.0032, env: 0.95, inK: 1.9, amb: C(0.20, 0.18, 0.15), out: 0.92, in: 1.55, dusk: 0 },
  evening: { dir: toSun(62, 7), sunC: C(1.0, 0.46, 0.18), sunK: 3.6, sky: { zenith: C(0.030, 0.060, 0.17), mid: C(0.11, 0.13, 0.25), low: C(0.62, 0.32, 0.20), glow: C(1.5, 0.52, 0.16), disc: C(60, 24, 8), cloudLit: C(1.5, 0.60, 0.30), cloudDark: C(0.085, 0.085, 0.15), cover: 0.50, seed: 3.1, scale: 0.8, ground: C(0.055, 0.05, 0.045) }, cool: C(0.13, 0.14, 0.22), warm: C(0.75, 0.32, 0.13), haze: 0.003, env: 0.75, inK: 1.5, amb: C(0.05, 0.042, 0.04), out: 1.6, in: 2.1, dusk: 1 },
};
let mood = MOOD.morning, skyTex: THREE.Texture | null = null; const lit = V();
function setMood(m: Mood) { mood = m; const old = scene.environment, s = paintSky(cine.renderer, { sun: m.dir, ...m.sky }); scene.background = s.back; scene.environment = s.env; scene.environmentIntensity = m.env; skyTex?.dispose(); old?.dispose(); skyTex = s.back; cine.sun.copy(m.dir); AIR.uAirSun.value.copy(m.dir); AIR.uAirCool.value.copy(m.cool); AIR.uAirWarm.value.copy(m.warm); AIR.uAirD.value.set(m.haze, 0.02, 0, 9); sun.color.copy(m.sunC); sun.intensity = m.sunK; lit.copy(m.dir); home.dusk = m.dusk;
  home.light((n) => { const up = m.sky.low.clone().lerp(m.sky.mid, 0.55), g = m.sky.ground!.clone().multiplyScalar(1.6), f = Math.max(0, n.dot(m.dir)); return up.multiplyScalar(0.62).add(g.multiplyScalar(0.38)).add(m.sky.glow.clone().multiplyScalar(f * 0.55)).multiplyScalar(m.inK * 1.5); }, 1, m.amb); cine.grade = GRADE({ exposure: 1, bloom: 0.4, threshold: 1.5, shafts: 0.28, shadow: C(0.95, 0.99, 1.05), light: C(1.03, 1.0, 0.96), sat: 1.06, contrast: 1.07, vignette: 0.24, grain: 0.02 }); }
let shSize = 0, shN = 0; function shadows(p: THREE.Vector3, size: number) { const sm = cine.renderer.shadowMap; sm.autoUpdate = false; shN++; const c = sun.shadow.camera; if (size !== shSize) { shSize = size; c.left = c.bottom = -size; c.right = c.top = size; c.near = 1; c.far = 190; c.updateProjectionMatrix(); sun.shadow.normalBias = size > 12 ? 0.04 : 0.018; } const tx = size * 2 / sun.shadow.mapSize.x, R = new THREE.Matrix4().lookAt(lit, V(), V(0, 1, 0)), x = V().setFromMatrixColumn(R, 0), y = V().setFromMatrixColumn(R, 1), u = Math.round(p.dot(x) / tx) * tx, v = Math.round(p.dot(y) / tx) * tx, w = p.dot(lit); sun.target.position.set(0, 0, 0).addScaledVector(x, u).addScaledVector(y, v).addScaledVector(lit, w); sun.position.copy(sun.target.position).addScaledVector(lit, 90); if (shN % 2 === 0) sm.needsUpdate = true; }

// ---------- one list of solid things for you, the furniture and the street ----------
const solids = new Solids();
/** the home puts its furniture into a walking grid; the same boxes go into the solids */
class Grid extends Nav { quiet = false; override rect(cx: number, cz: number, w: number, d: number, r = 0, pad = 0.2, v = 1) { super.rect(cx, cz, w, d, r, pad, v); if (this.quiet || v < 0) return; const wall = Math.min(w, d) <= 0.31 && Math.max(w, d) > 0.4, tall = wall || (w > 1.2 && w < 1.4 && d === 1.2); solids.add({ x: cx, z: cz, turn: r, hx: w / 2, hz: d / 2, y0: FLOOR - (wall ? 1 : 0), y1: FLOOR + (tall ? 3.4 : w < 0.6 && d < 0.6 ? 0.95 : 0.9), thin: !tall }); } }
const nav = new Grid(HOME.x - 9, HOME.z - 7, HOME.x + 9, HOME.z + 7), me = new Body(cam, nav, snd), puffs = new Puffs(400, 400, C(0.5, 0.42, 0.34)); scene.add(puffs.group);
me.floor = (x, z) => solids.ground(x, z); me.indoors = Home.inside; const home = new Home(me, snd, puffs), town = new Town(solids), stick = new Stick(cine.renderer.domElement), eye = new Eye(cam, solids), hero = new Hero(solids), steps = new Steps(), folk = new Folk(), fight = new Fight({ scene, cam, el: cine.renderer.domElement, solids, hero, eye, stick }); scene.add(hero.o);
/** what you carry: in front of your eyes when you look through them, in front of your chest when you are seen */
const chest = new THREE.Group(); chest.position.set(0.04, 1.5, 0.02); chest.rotation.y = Math.PI; hero.o.add(chest);
let t = 0, expo = 1, acting = false, /** 0 behind you, 1 in your own eyes */ inn = 0, uses: Use[] = [], heard = false;
const inside = () => Home.inside(hero.pos.x, hero.pos.z), evening = () => home.dusk > 0.5;

// ---------- using things: into your eyes, do it, and out again ----------
const camP = V(), camQ = new THREE.Quaternion(), eyeP = V(), eyeQ = new THREE.Quaternion(); const first = () => acting || !!home.seat || me.mode !== 'walk';
async function act(id: string) { const u = uses.find((x) => x.id === id); if (acting || !u || !u.on()) return; snd.wake(); const fresh = !first(); acting = true; stick.free(); if (fresh) { me.stop(); me.feet.copy(hero.pos); me.yaw = hero.yaw; me.pitch = -0.15; me.speed = 0; me.eye.copy(me.feet).y += me.eyeH; } try { if (home.seat && home.seat !== 'table' && u.from && !['radio', 'fire', 'lamp'].includes(id)) await home.rise(); if (u.from && me.mode === 'walk') { me.look(u.p()); if (!await me.go(...u.from)) return; } await u.run(); } finally { acting = false; me.look(null); if (!first()) { hero.pos.copy(me.feet); hero.yaw = me.yaw; hero.speed = 0; eye.yaw = me.yaw; eye.pitch = -0.1; eye.snap(); } } }
hud.onDot = (id) => void act(id); hud.onStand = () => { if (!acting) { acting = true; void home.rise().finally(() => { acting = false; hero.pos.copy(me.feet); hero.yaw = me.yaw; eye.yaw = me.yaw; eye.snap(); }); } }; hud.onMute = (m) => { wake(); snd.mute(m); steps.muted = m; };
let ac: AudioContext | null = null; function wake() { snd.wake(); if (ac) { if (ac.state !== 'running') void ac.resume(); return; } const A = window.AudioContext; if (!A) return; ac = new A(); void steps.build(ac, ac.destination, { grounds: ['cobble', 'stone', 'boards', 'dirt'] as Ground[] }); }
cine.renderer.domElement.addEventListener('pointerdown', wake); addEventListener('keydown', (e) => { wake(); if (e.code === 'KeyE' && offered) void act(offered); });
const news: Use = { id: 'news', say: () => 'Hear the news', p: () => home.pt('radio', 0, 0.2, 0.12), from: home.stand(-4.62, -1.35), near: 2.2, on: () => evening() && !heard, run: async () => { heard = true; if (!home.on.radio) await uses.find((u) => u.id === 'radio')!.run(); await me.wait(3); } };

/** the one thing the button offers: near, in reach of your hands and in front of you */
let offered: string | null = null; const scr = V(), fwd = V();
function offer(): Dot[] {
  if (acting || fight.on) { offered = null; btn.classList.remove('on'); return []; } const W = innerWidth, H = innerHeight, one = first(), at = one ? me.eye : hero.pos, nx = home.next(), out: Dot[] = []; cam.getWorldDirection(fwd); let best: Use | null = null, bs = 1e9;
  const room = inside(); for (const u of uses) { if (!u.on() || evening() && (u.id === 'eggs' || u.id === 'toast')) continue; const p = u.p(); if (Home.inside(p.x, p.z) !== room) continue; const d = Math.hypot(p.x - at.x, p.z - at.z), reach = one ? 2.4 : Math.min(2.1, u.near ?? 1.9); if (d > reach * 1.9) continue; const a = Math.abs(wrap(Math.atan2(p.x - at.x, p.z - at.z) - Math.atan2(fwd.x, fwd.z))); scr.copy(p).project(cam); const seen = scr.z < 1 && Math.abs(scr.x) < 0.98 && Math.abs(scr.y) < 0.98; const s = d + a * 0.9 - (u.id === nx ? 1.7 : 0); if (d < reach && s < bs && (seen || d < 1)) { bs = s; best = u; } if (seen) out.push({ id: u.id, x: (scr.x * 0.5 + 0.5) * W, y: (0.5 - scr.y * 0.5) * H, say: u.say(), big: false, near: false }); }
  offered = best ? (best as Use).id : null; if (best) { const u = best as Use, i = out.findIndex((d) => d.id === u.id); if (i >= 0) out.splice(i, 1); btn.textContent = u.say(); } btn.classList.toggle('on', !!best); return out.filter((d, i) => out.findIndex((e) => Math.hypot(e.x - d.x, e.y - d.y) < 30) === i);
}
const css = document.createElement('style'); css.textContent = `.use{position:fixed;right:calc(env(safe-area-inset-right) + 18px);bottom:calc(env(safe-area-inset-bottom) + 84px);min-width:104px;height:58px;padding:0 24px;border:0;border-radius:30px;background:#f4b63f;color:#1b1305;font:700 17px/1 system-ui,-apple-system,"Segoe UI",sans-serif;box-shadow:0 3px 16px rgba(0,0,0,.42);opacity:0;transform:scale(.9);pointer-events:none;transition:opacity .14s,transform .14s;z-index:21;-webkit-tap-highlight-color:transparent;touch-action:manipulation}.use.on{opacity:1;transform:none;pointer-events:auto}.use:active{transform:scale(.95)}.lv .d{pointer-events:none}.lv .d button{pointer-events:none}.fps{position:fixed;left:10px;top:calc(env(safe-area-inset-top) + 8px);font:600 12px/1.35 ui-monospace,monospace;color:#fff;text-shadow:0 1px 3px #000;white-space:pre;z-index:30}`; document.head.append(css);
const btn = document.createElement('button'); btn.className = 'use'; btn.onclick = () => { if (offered) void act(offered); }; document.body.append(btn);

function step(dt: number, draw = true) {
  t += dt; const s = stick.read(dt), one = first(), room = inside(); let pace = 0;
  if (one) { if (s.lx || s.ly) me.turn(-s.lx * 2.4 / Math.min(innerWidth, 700), -s.ly * 2.4 / Math.min(innerWidth, 700)); }
  else if (fight.on) fight.move(dt, s); else { eye.look(s.lx, s.ly); const L = Math.min(1, Math.hypot(s.x, s.y)); if (L > 0) { const y = eye.yaw, sn = Math.sin(y), cs = Math.cos(y), dx = (sn * s.y - cs * s.x) / L, dz = (cs * s.y + sn * s.x) / L; pace = room ? 0.7 + 1.0 * L : s.run ? PACE.run : L < 0.55 ? 0.7 + L * 1.6 : PACE.walk + (L - 0.55) / 0.45 * (PACE.jog - PACE.walk); hero.walk(dt, dx, dz, pace); } else hero.walk(dt, 0, 0, 0); }
  if (ac && !one) steps.walk(dt, hero.speed, under());
  // the body that uses things keeps its own clock; outside a scene it only stands where you are, for the doors and the fire
  if (one) { me.update(dt); eyeP.copy(cam.position); eyeQ.copy(cam.quaternion); } else { me.feet.copy(hero.pos); me.yaw = eye.yaw; me.pitch = eye.pitch; me.eye.copy(hero.pos).y += me.eyeH; me.mode = 'walk'; }
  const want = one ? 1 : 0; inn += Math.sign(want - inn) * Math.min(Math.abs(want - inn), dt / 0.42);
  if (!one || inn < 1) { if (one) { /* leaving: the last picture from behind stays the start */ cam.position.copy(camP); cam.quaternion.copy(camQ); } else { const dx = hero.pos.x - HOME.x - DOOR.x, dz = Math.abs(hero.pos.z - HOME.z + OUT.z - 0.1); /* through the front door straight behind you */ if (Math.abs(dx) < 0.9 && dz < 2.2) eye.wantSide = 0.06; eye.update(dt, hero.pos, stick.idle, hero.yaw, hero.speed, room); camP.copy(cam.position); camQ.copy(cam.quaternion); } if (inn > 0) { const k = inn * inn * (3 - 2 * inn); cam.position.lerpVectors(camP, eyeP, k); cam.quaternion.slerpQuaternions(camQ, eyeQ, k); cam.updateMatrixWorld(); } } hero.hide(inn > 0.55 || !one && eye.far < 0.62);
  { const by = inn > 0.55 ? cam : chest; if (me.hand.parent !== by) by.add(me.hand); }
  if (one) { const f = (cam.aspect < 0.8 ? 66 : 56) + me.fov; if (Math.abs(cam.fov - f) > 0.05) { cam.fov += (f - cam.fov) * Math.min(1, dt * 6); cam.updateProjectionMatrix(); } }
  home.update(dt, 1); if (folk.crowd) folk.crowd.group.visible = !fight.on; if (folk.crowd && !fight.on) folk.update(dt, cam, innerHeight * cine.dpr, hero.pos, solids); puffs.update(dt); home.indoorsSeen(Math.hypot(cam.position.x - HOME.x, cam.position.z - HOME.z), room);
  const w = room ? mood.in : mood.out; expo += (w - expo) * Math.min(1, dt * 2.2); cine.grade.exposure = expo; fill.intensity = room ? 0 : home.dusk ? 0.5 : 1.2; snd.loop('wind', room ? 0.08 : 0.35); shadows(room ? V(HOME.x, FLOOR + 1.2, HOME.z) : hero.pos.clone().addScaledVector(V(Math.sin(eye.yaw), 0, Math.cos(eye.yaw)), 28), room ? 9 : 44);
  hud.top(!!home.seat && home.seat !== 'bed' && !acting, false); if (draw) { hud.draw(offer()); if (fight.on) fight.draw(dt); cine.render(scene, cam); }
}
/** what is under your shoes, for the sound of the step */
function under(): Ground { const S = hero.pos.x - S0, w = wz(0) - hero.pos.z, a = Math.abs(w); return inside() ? 'boards' : a > HALF - 1.5 && a < HALF + 1 && S > -9 && S < LEN && !(w > 0 && LANES.cut.some(([p, r]) => S > p && S < r)) ? 'stone' : a < HALF || w > 0 && (w < LANES.back[0] || w < LANES.back[1] && S > LANES.s0 && S < LANES.s1) ? 'cobble' : 'dirt'; }

// ---------- a phone that cannot keep up gets fewer pixels, never fewer frames ----------
let raf = 0, last = 0, slow = 0; const ms: number[] = []; const fps = q.has('fps') ? document.body.appendChild(Object.assign(document.createElement('div'), { className: 'fps' })) : null; let fT = 0;
function pacing(m: number) { if (document.hidden || m > 400) return; ms.push(m); if (ms.length > 90) ms.shift(); slow = m > 21 ? slow + 1 : Math.max(0, slow - 0.6); if (slow > 45 && cine.dpr > 0.85) { cine.dpr = Math.max(0.85, cine.dpr * 0.86); cine.fit(); slow = 0; if (cine.dpr < 1.15 && sun.shadow.mapSize.x > 1024) { sun.shadow.mapSize.setScalar(1024); sun.shadow.map?.dispose(); sun.shadow.map = null; } } if (fps && (fT += m) > 500) { fT = 0; const o = [...ms].sort((a, b) => a - b), i = cine.renderer.info.render; fps.textContent = `${Math.round(1000 / o[o.length >> 1])} fps  slowest ${Math.round(1000 / o[Math.floor(o.length * 0.98)])}\nsharp ${cine.dpr.toFixed(2)}  ${(i.triangles / 1000) | 0}k tris  ${i.calls} draws`; } }
function loop(n: number) { pacing(n - last); const dt = Math.min(0.05, (n - last) / 1000 || 0.016); last = n; step(dt); raf = requestAnimationFrame(loop); }
addEventListener('resize', () => { cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); });

async function start() {
  await Promise.all([home.load(tl, (k) => hud.load(k * 0.45)), town.load(tl, (k) => hud.load(0.45 + k * 0.4)), hero.load(q.get('hero') ?? 'foot/hero.glb'), folk.load(solids)]); airOn(hero.o); scene.add(home.root, home.sub, town.root, folk.crowd.group); indoorAll(home.root); setMood(MOOD[(q.get('mood') as 'morning') ?? 'morning'] ?? MOOD.morning); uses = [...home.uses.filter((u) => !u.far), news];
  home.sleep = async () => { await me.tw(1.4, (k) => hud.fade(k)); home.on.radio = false; snd.loop('radio', 0); heard = false; home.morning(); home.on.fire = true; home.clock = 6 * 3600 + 42 * 60; home.day.slept++; setMood(MOOD.morning); await me.wait(1); await me.tw(2, (k) => hud.fade(1 - k)); hud.say('Good morning.', 4); };
  place(...home.stand(-2.2, -0.35), 0); await cine.renderer.compileAsync(scene, cam).catch(() => { /* compiles as it draws */ }); snd.loop('fire', 0.2); step(0.016); hud.load(1); (window as unknown as { __ok: boolean }).__ok = true; if (!q.has('manual')) raf = requestAnimationFrame((n) => { last = n; loop(n); }); void raf; if (q.has('fight')) { place(wx(16.4), wz(-4.6), Math.PI / 2); await shoot(); }
}
/** stand here, facing this way */
function place(x: number, z: number, yaw: number) { hero.pos.set(x, solids.floor(x, z, FLOOR + 0.3), z); hero.yaw = eye.yaw = yaw; hero.speed = 0; eye.pitch = -0.1; eye.snap(); }
/** the men have come up the street: the neighbours are indoors and the shooting starts where you stand */
async function shoot(o: Parameters<Fight['start']>[0] = {}) { await fight.load(); for (const f of folk.all) f.body.r = -9; fight.start(o); }
Object.assign(window, { __foot: { fight, shoot, step, place, act, hero, eye, stick, solids, town, folk, home, me, scene, cam, cine, sun, MOOD, setMood: (k: 'morning') => setMood(MOOD[k]), wx, wz, get offered() { return offered; }, get acting() { return acting; }, info: () => ({ tris: cine.renderer.info.render.triangles, calls: cine.renderer.info.render.calls }), THREE } });
start().catch((e) => { console.error(e); hud.fail('The town did not load. Check your connection and try again.'); });
