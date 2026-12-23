import * as THREE from 'three';
import { Body, Nav } from './body';
import { AIR, Cine, GRADE, hookAir, installAir, paintSky, Puffs, type SkyLook } from './cine';
import { DAWN } from './fields';
import { Garden } from './garden';
import { at, FLOOR, Home, type Use } from './home';
import { HouseSound } from './housesound';
import { indoorAll } from './indoor';
import { Hud, type Dot } from './livehud';
import { Rides } from './rides';
import { groundAt, land, STREET, TO_TRAIN, Tufts } from './place';
import { COMING, North } from './north';
import { Street } from './street';
import { HOME } from './town';
import { dawnToday, gathering, overnight } from './worldsave';
import type { Yard } from '../invent/yard';

/* A day at home, in first person: tap the floor to walk, tap a dot to use the thing, drag to look round.
   ?shot keeps the picture for photographs, ?manual lets a test drive the clock (window.__live). */
const q = new URLSearchParams(location.search), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
const hud = new Hud(), cine = new Cine(Number(q.get('dpr') ?? Math.min(devicePixelRatio, 1.6))), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, 0.03, 2600), snd = new HouseSound(), tl = new THREE.TextureLoader();
installAir(); scene.fog = new THREE.FogExp2(0xffffff, 0.001); scene.add(cam);
const sun = new THREE.DirectionalLight(0xffffff, 3), fill = new THREE.HemisphereLight(0xffffff, 0x665544, 0); sun.castShadow = true; sun.shadow.mapSize.setScalar(2048); sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.02; scene.add(sun, sun.target, fill);

// ---------- the light of the day ----------
interface Mood { dir: THREE.Vector3; sunC: THREE.Color; sunK: number; sky: Omit<SkyLook, 'sun'>; cool: THREE.Color; warm: THREE.Color; haze: number; env: number; inK: number; amb: THREE.Color; out: number; in: number; dusk: number }
const MOOD: Record<'morning' | 'evening', Mood> = {
  /* the sun comes up over the fields to the north, in at the kitchen window: the same sunrise the battle is fought under */
  morning: { dir: V(0.38, 0.25, 0.89).normalize(), sunC: C(1.0, 0.66, 0.40), sunK: 6.2, sky: DAWN.sky, cool: DAWN.cool, warm: DAWN.warm, haze: 0.0015, env: 0.85, inK: 2.2, amb: C(0.20, 0.18, 0.15), out: 1.0, in: 1.6, dusk: 0 },
  evening: { dir: V(0.80, 0.115, -0.46).normalize(), sunC: C(1.0, 0.46, 0.18), sunK: 4.2, sky: { zenith: C(0.030, 0.060, 0.17), mid: C(0.11, 0.13, 0.25), low: C(0.62, 0.32, 0.20), glow: C(1.5, 0.52, 0.16), disc: C(60, 24, 8), cloudLit: C(1.5, 0.60, 0.30), cloudDark: C(0.085, 0.085, 0.15), cover: 0.50, seed: 3.1, scale: 0.8, ground: C(0.055, 0.05, 0.045) }, cool: C(0.13, 0.14, 0.22), warm: C(0.75, 0.32, 0.13), haze: 0.0018, env: 0.75, inK: 1.5, amb: C(0.05, 0.042, 0.04), out: 1.6, in: 2.1, dusk: 1 },
};
let mood = MOOD.morning, skyTex: THREE.Texture | null = null; const lit = V();
function setMood(m: Mood, home: Home) {
  mood = m; const old = scene.environment, s = paintSky(cine.renderer, { sun: m.dir, ...m.sky }); scene.background = s.back; scene.environment = s.env; scene.environmentIntensity = m.env; skyTex?.dispose(); old?.dispose(); skyTex = s.back; cine.sun.copy(m.dir);
  AIR.uAirSun.value.copy(m.dir); AIR.uAirCool.value.copy(m.cool); AIR.uAirWarm.value.copy(m.warm); AIR.uAirD.value.set(m.haze, 0.02, 0, 9); sun.color.copy(m.sunC); sun.intensity = m.sunK; lit.copy(m.dir);
  home.dusk = m.dusk; { const g = gathering(); north.bring(m.dusk ? dawnToday().tomorrow : g.kind, g.day); } home.light((n) => { const up = m.sky.low.clone().lerp(m.sky.mid, 0.55), g = m.sky.ground!.clone().multiplyScalar(1.6), f = Math.max(0, n.dot(m.dir)); return up.multiplyScalar(0.62).add(g.multiplyScalar(0.38)).add(m.sky.glow.clone().multiplyScalar(f * 0.55)).multiplyScalar(m.inK * 1.5); }, 1, m.amb);
  cine.grade = GRADE({ exposure: 1, bloom: 0.42, threshold: 1.5, shafts: 0.25, shadow: C(0.95, 0.99, 1.05), light: C(1.03, 1.0, 0.96), sat: 1.08, contrast: 1.06, vignette: 0.22, grain: 0.02 });
}
// near you the shadows are fine; outside and riding they reach further
let shSize = 0, shN = 0; const shAt = V(1e9);
/** shadows are half of all the drawing, so they are only drawn again when something that throws one may have moved */
function shadows(p: THREE.Vector3, size: number, busy: boolean) { const sm = cine.renderer.shadowMap; sm.autoUpdate = false; shN++; const c = sun.shadow.camera; if (size !== shSize) { shSize = size; c.left = c.bottom = -size; c.right = c.top = size; c.near = 1; c.far = 160; c.updateProjectionMatrix(); sun.shadow.normalBias = size > 12 ? 0.05 : 0.018; } const tx = size * 2 / sun.shadow.mapSize.x, R = new THREE.Matrix4().lookAt(lit, V(), V(0, 1, 0)), x = V().setFromMatrixColumn(R, 0), y = V().setFromMatrixColumn(R, 1); const u = Math.round(p.dot(x) / tx) * tx, v = Math.round(p.dot(y) / tx) * tx, w = p.dot(lit); sun.target.position.set(0, 0, 0).addScaledVector(x, u).addScaledVector(y, v).addScaledVector(lit, w); sun.position.copy(sun.target.position).addScaledVector(lit, 70); const k = sun.position.x + sun.position.y * 1.7 + sun.position.z * 3.1 + size; if (k !== shAt.x || busy && shN % 2 === 0 || shN % 90 === 0) { shAt.x = k; sm.needsUpdate = true; } }

const nav = new Nav(HOME.x - 30, HOME.z - 27, HOME.x + 28, HOME.z + 26), me = new Body(cam, nav, snd), puffs = new Puffs(500, 600, C(0.5, 0.42, 0.34)); scene.add(puffs.group);
me.floor = Home.floorAt; me.indoors = Home.inside; const home = new Home(me, snd, puffs), garden = new Garden(), rides = new Rides(me, snd, puffs, hud), north = new North(puffs), street = new Street(rides, puffs); let expo = 1, acting = false, t = 0; const uses: Use[] = [];

// ---------- the day: breakfast, out, home at dusk, bed ----------
const horse = () => rides.all.find((r) => r.k.id === 'horse'), feed: Use = { id: 'feed', say: () => 'Feed the horse', p: () => horse()!.o.localToWorld(V(0, 1.5, 1.2)), get from() { return horse()!.beside(0.95, 1.5); }, near: 6, far: 30, on: () => home.day.apple === 1 && !rides.cur && me.mode === 'walk', run: async () => { const a = me.hand.children[0], h = horse()!; if (!a) return; h.mood = 9; me.look(h.o.localToWorld(V(0, 1.45, 1.3))); await me.wait(0.5); snd.play('neigh'); await me.ease(a, V(0.02, -0.12, -0.75), new THREE.Euler(), 0.7); snd.play('crunch'); await me.wait(0.8); a.visible = false; home.day.apple = 2; home.seen.fed = 1; hud.say('The horse trusts you now.', 3); } };
function next(): string | null { if (home.dusk > 0.5 && !rides.cur && !(home.day.eggs > 0 && home.day.eggs < 6)) return home.seat ? null : !heard ? 'news' : !looked ? 'look' : 'bed'; const n = home.next(); if (rides.cur) return goal ? 'goal' : null; if (quick && goal && !home.seat && home.day.eggs === 0) return 'horse'; if (n) return n; if (home.day.eggs > 0 && home.day.eggs < 6) return null; /* the eggs are still in the pan */ if (goal && !home.seat) return 'horse'; if (home.day.apple === 1) return 'feed'; if (home.seat) return null; if (home.day.eggs === 6 || tried.size) return ['car', 'train', 'plane', 'horse'].find((k) => !tried.has(k)) ?? 'bed'; return null; }
// ---------- joining it to the rest of the day (day.html): events out, one goal in ----------
export type DayEvent = 'out' | 'in' | 'arrive' | 'sleep' | 'wake'; const ears = new Map<DayEvent, Set<(x?: unknown) => void>>(); const tell = (e: DayEvent, x?: unknown) => ears.get(e)?.forEach((f) => f(x));
/** said once the first pictures are up, however long the phone took to get there */ const hello = (w: string, sec: number) => { let n = 3; const f = () => { if (n-- > 0) requestAnimationFrame(f); else hud.say(w, sec); }; f(); };
/** the train and the plane arrive after the house does: whatever today asks of them is done when they are here */
function waiting() { const T = rides.all.find((r) => r.k.id === 'train'); if (T && goal) T.take(goal.way === TO_TRAIN); }
 let quick = false, told: { news: string } | null = null; let goal: { say: string; p: THREE.Vector3; r: number; way: [number, number][] } | null = null, wasIn = true, on = true;
const goalUse: Use = { id: 'goal', say: () => goal!.say, p: () => goal!.p, near: 0, far: 600, on: () => !!goal && !!rides.cur, run: async () => { /* it only points the way */ } };
function joined() { const inn = Home.inside(me.feet.x, me.feet.z); if (inn !== wasIn && !acting) { wasIn = inn; tell(inn ? 'in' : 'out'); } if (goal) { const p = rides.cur ? rides.cur.o.position : me.feet; if (Math.hypot(p.x - goal.p.x, p.z - goal.p.z) < goal.r) { const by = rides.cur?.k.id ?? 'foot'; goal = null; tell('arrive', by); } } }
// ---------- the evening: the radio says what comes at dawn, and the window shows it ----------
let heard = false, looked = false; const evening = () => home.dusk > 0.5 && me.mode === 'walk' && !home.seat, coming = () => COMING[dawnToday().tomorrow] ?? COMING[1];
const news: Use[] = [
  { id: 'news', say: () => 'Hear the news', p: () => home.pt('radio', 0, 0.2, 0.12), from: home.stand(-4.62, -1.35), near: 2.2, on: () => evening() && !heard, run: async () => { heard = true; if (!home.on.radio) await uses.find((u) => u.id === 'radio')!.run(); snd.loop('radio', 0.25); hud.say(told?.news ?? coming().news, 7); if (told) looked = true; await me.wait(4.5); snd.loop('radio', 0.5); } },
  { id: 'look', say: () => 'Look outside', p: () => at(-2.2, 1.75, 4.2), from: home.stand(-2.2, 2.75), near: 2.2, on: () => evening() && heard && !looked, run: async () => { looked = true; me.look(V(-39, groundAt(-39, 338) + 5, 338)); hud.say(coming().short + '.', 5); await me.tw(1.6, (k) => { me.fov = -34 * k; fov(); }); await me.wait(2.6); await me.tw(0.8, (k) => { me.fov = -34 * (1 - k); fov(); }); me.look(null); } },
];
/** how the battle went, as firefight.ts left it */
const homeLine = () => { let r: string | null = null; try { r = localStorage.getItem('day.result'); } catch { /* private */ } return r === 'won' ? 'Home. You drove them off today.' : r === 'held' ? 'Home. The town held.' : r === 'lost' ? 'Home. They broke the line today. Rest, and be ready.' : 'Home. The fire is lit.'; };
const tried = new Set<string>(); let lateK = 0;
async function goHome() { if (acting) return; acting = true; await me.tw(0.5, (k) => hud.fade(k)); rides.reset(); home.seat = null; me.mode = 'walk'; me.stop(); me.feet.copy(at(-1.2, 0, -6.2)); me.feet.y = Home.floorAt(me.feet.x, me.feet.z); me.yaw = 0; me.pitch = -0.02; me.roll = 0; if (rides.far > 60 && home.dusk < 0.5) { setMood(MOOD.evening, home); home.on.fire = true; hud.say('Evening. Come in and rest.', 4); } await me.wait(0.25); await me.tw(0.7, (k) => hud.fade(1 - k)); acting = false; }
/** walked back on your own feet after a day out: dusk comes as you step in */
function late(dt: number) { if (rides.far > 60 && home.dusk < 0.5 && !acting && !rides.cur && Home.inside(me.feet.x, me.feet.z)) { lateK += dt; if (lateK > 0.4) { lateK = -1e9; acting = true; void (async () => { await me.tw(0.5, (k) => hud.fade(k)); setMood(MOOD.evening, home); await me.tw(0.9, (k) => hud.fade(1 - k)); hud.say('Evening.', 3); acting = false; })(); } } }

/** the day begins at the south window: the town, the clock, and whatever went up in the night */
function dawnView() { me.feet.copy(at(0.05, 0, -2.45)); me.eye.copy(me.feet).setY(FLOOR + me.eyeH); me.yaw = Math.atan2(-24 - me.feet.x, 168 - me.feet.z); me.pitch = 0.05; }
async function start() {
  me.feet.copy(at(-2.2, 0, 1.95)); me.feet.set(HOME.x - 0.75, FLOOR, HOME.z - 0.2); me.yaw = 0.0; me.eye.copy(me.feet).setY(FLOOR + me.eyeH);
  const g = land(tl), tufts = new Tufts(innerWidth < 700 ? 9000 : 16000); scene.add(g, tufts.mesh); await Promise.all([home.load(tl, (k) => hud.load(k * 0.8)), garden.load(tl, nav), rides.load(['horse'])]); scene.add(home.root, home.sub, garden.root, rides.root, north.root, street.root); void street.load().catch((e) => console.warn('nobody in the street', e)); rides.wall = (a, x, z, r) => garden.hit(a, x, z, r); me.blocked = (a, x, z) => !Home.inside(a.x, a.z) && garden.hit(a.clone().setY(a.y + 0.9), x, z, 0.45); setMood(MOOD[(q.get('mood') as 'morning') ?? 'morning'] ?? MOOD.morning, home);
  uses.push(...home.uses, ...rides.uses(), feed, goalUse, ...news); dawnView(); const hold = new THREE.Group(); hold.name = 'hold'; indoorAll(home.root);
  await cine.renderer.compileAsync(scene, cam).catch(() => { /* compiles as it draws */ }); snd.loop('fire', 0.2); snd.loop('birds', 0.7); snd.loop('wind', 0.1);
  { const rt = new THREE.WebGLRenderTarget(320, 448, { samples: 4, type: THREE.HalfFloatType }), c = new THREE.PerspectiveCamera(38, 320 / 448, 0.5, 2600); c.position.set(HOME.x - 25, FLOOR + 26, HOME.z + 60); c.lookAt(HOME.x + 24, FLOOR + 8, HOME.z - 60); shadows(V(HOME.x, FLOOR, HOME.z - 20), 60, true); cine.renderer.setRenderTarget(rt); cine.renderer.render(scene, c); cine.renderer.setRenderTarget(null); rt.texture.generateMipmaps = false; home.hang(rt.texture); }
  home.sleep = async () => { await me.tw(1.6, (k) => hud.fade(k)); home.on.radio = false; snd.loop('radio', 0); const made = overnight(); tell('sleep', made); garden.grow(); void street.grow(); heard = looked = false; home.morning(); home.on.fire = true; home.clock = 6 * 3600 + 42 * 60; home.day.slept++; rides.reset(); for (const r of rides.all) r.far = 0; tried.clear(); lateK = 0; setMood(MOOD.morning, home); await me.wait(1.2); snd.play('chime'); await me.tw(2.2, (k) => hud.fade(1 - k)); hud.say(made ? 'Overnight, your people built something new.' : 'Good morning.', 4); tell('wake', made); };
  tick(0.016); hud.load(1); (window as unknown as { __ready?: () => void }).__ready?.(); (window as unknown as { __ok: boolean }).__ok = true; if (!q.has('manual')) raf = requestAnimationFrame(loop);
  // the car, the train and the plane wait outside: they arrive while you make breakfast
  void rides.load(['car', 'train', 'plane']).then(() => { uses.push(...rides.uses().filter((u) => !uses.some((x) => x.id === u.id))); waiting(); (window as unknown as { __all: boolean }).__all = true; }).catch((e) => console.warn(e));
  if (!q.has('shot')) hud.say('Good morning. Breakfast?', 4); tufting = tufts;
  // what Veyra's people have invented lately, out on the lawn (?inventions, or ?inventions=folder/): fetched only when asked for, and never able to stop the day
  if (q.has('inventions')) void Promise.all([import('../invent/yard'), import('../invent/shelf')]).then(async ([Y, S]) => { yard = new Y.Yard(new S.Shelf(q.get('inventions') || undefined), me, snd, (w, n) => hud.say(w, n), groundAt); scene.add(yard.root); await yard.fill(LAWN, () => { uses.push(yard!.uses[yard!.uses.length - 1]); shAt.set(1e9, 0, 0); }); (window as unknown as { __inventions: unknown }).__inventions = { day: yard.shelf.day, known: yard.shelf.cards.length, left: yard.shelf.left, missed: yard.missed, out: yard.things.map((t) => t.c.id) }; }).catch((e) => console.warn('no inventions today:', e));
}
/** free grass to the left of the path, seen as you step out */
const LAWN = [[-4.4, -8.6], [-7.2, -8.4], [-9.6, -8.9]].map(([x, z]) => ({ x: HOME.x + x, z: HOME.z + z, turn: 0.35, room: 1.6, high: 3, from: [HOME.x + x + 0.45, HOME.z + z + 0.85] as [number, number] }));
let yard: Yard | null = null;
let tufting: Tufts | null = null, last = 0; let slow = 0, fast = 0; /** a phone that cannot keep up gets fewer pixels, never fewer frames */
function pace(ms: number) { if (document.hidden || ms > 400) return; if (ms > 26) { slow++; fast = 0; } else { slow = Math.max(0, slow - 0.5); fast++; } if (slow > 45 && cine.dpr > 0.8) { cine.dpr = Math.max(0.8, cine.dpr * 0.82); cine.fit(); slow = 0; if (cine.dpr < 1.05 && sun.shadow.mapSize.x > 1024) { sun.shadow.mapSize.setScalar(1024); sun.shadow.map?.dispose(); sun.shadow.map = null; } } }
let raf = 0; function loop(n: number) { pace(n - last); const dt = Math.min(0.05, (n - last) / 1000 || 0.016); last = n; tick(dt); raf = requestAnimationFrame(loop); }

const MORNING = new Set(['eggs', 'toast']); const scr = V(), fwd = V(); function dots() {
  const out: Dot[] = [], W = innerWidth, Hh = innerHeight, nx = acting ? null : next(); cam.getWorldDirection(fwd); const inside = Home.inside(me.eye.x, me.eye.z);
  if (!acting) for (const u of uses) { if (!u.on() || home.dusk > 0.5 && MORNING.has(u.id)) continue; const p = u.p(), big = u.id === nx, d = Math.hypot(p.x - me.eye.x, p.z - me.eye.z); const farOff = !!u.far && !inside && d < u.far && d > (u.near ?? 1.9); if (!big && !farOff && (d > (u.near ?? 1.9) * 1.6 || me.walking && d > 2.5)) continue; if (!big && Home.inside(p.x, p.z) !== inside) continue; scr.copy(p).project(cam); const front = p.clone().sub(me.eye).dot(fwd) > 0.05; let x = (scr.x * 0.5 + 0.5) * W, y = (0.5 - scr.y * 0.5) * Hh;
    const say = u.far && d > 22 ? `${u.say()} · ${Math.round(d / 5) * 5} m` : u.say(), hw = 30 + say.length * (big ? 4.8 : 4.1); if (big) { const m = hw + 8; if (!front) { const right = V().setFromMatrixColumn(cam.matrixWorld, 0).dot(p.clone().sub(me.eye)); x = right > 0 ? W - m : m; y = Hh * 0.5; } x = Math.max(m, Math.min(W - m, x)); y = Math.max(185, Math.min(Hh - 70, front ? y - 54 : y)); } else if (!front || x < 8 || x > W - 8 || y < 60 || y > Hh - 20) continue; else if (farOff || d < (u.near ?? 1.9)) x = Math.max(hw + 4, Math.min(W - hw - 4, x));
    out.push({ id: u.id, x, y, say, big, near: !big && (farOff || d < (u.near ?? 1.9)) }); }
  // dots never sit on top of each other: the bright one wins, then the nearest to the middle
  out.sort((a, b) => Number(b.big) - Number(a.big) || Math.hypot(a.x - W / 2, a.y - Hh / 2) - Math.hypot(b.x - W / 2, b.y - Hh / 2)); const keep: Dot[] = []; let named = 0; for (const d of out) { if (d.near && ++named > (nx ? 1 : 3)) d.near = false; const w = d.big ? 95 : d.near ? 70 : 16; if (keep.some((k) => Math.abs(k.x - d.x) < w + (k.big ? 95 : k.near ? 70 : 16) && Math.abs(k.y - d.y) < 44)) { if (d.near) { d.near = false; if (keep.some((k) => Math.abs(k.x - d.x) < 18 + (k.big ? 95 : k.near ? 70 : 16) && Math.abs(k.y - d.y) < 34)) continue; } else continue; } keep.push(d); } hud.draw(keep);
}
async function act(id: string) { if (acting) return; const u = uses.find((x) => x.id === id); if (!u || !u.on()) return; snd.wake(); acting = true; try { if (home.seat && home.seat !== 'table' && u.from && !['radio', 'fire', 'lamp'].includes(id)) await home.rise(); if (u.from && me.mode === 'walk') { me.look(u.p()); const ok = await me.go(...u.from), e = u.p(); if (!ok && !(u.far && Math.hypot(me.feet.x - e.x, me.feet.z - e.z) < 7)) return; } await u.run(); if (rides.cur) tried.add(id); /* a finished breakfast with somewhere to be: up you get */ if (goal && home.seat === 'table' && home.day.eggs === 6 && !home.next()) { await me.wait(0.6); await home.rise(); } } finally { acting = false; } }
hud.onHome = () => void goHome(); hud.onOff = () => { if (!acting) { acting = true; void rides.leave().finally(() => { acting = false; }); } }; hud.onDot = (id) => void act(id); hud.onMute = (m) => { snd.wake(); snd.mute(m); }; hud.onStand = () => { if (!acting) { acting = true; void home.rise().finally(() => { acting = false; }); } };

// ---------- touch ----------
let down: { x: number; y: number; t: number; moved: number; id: number } | null = null; const rayc = new THREE.Raycaster();
function floorHit(x: number, y: number): THREE.Vector3 | null { rayc.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), cam); const o = rayc.ray.origin, d = rayc.ray.direction, p = V(); let was = 0; for (let s = 0.3; s < 90; s *= 1.06) { p.copy(o).addScaledVector(d, s); if (p.y < Home.floorAt(p.x, p.z)) { let a = was, b = s; for (let i = 0; i < 8; i++) { const m = (a + b) / 2; p.copy(o).addScaledVector(d, m); if (p.y < Home.floorAt(p.x, p.z)) b = m; else a = m; } return p; } was = s; } return null; }
const mark = new THREE.Mesh(new THREE.RingGeometry(0.10, 0.135, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffd27a, transparent: true, depthWrite: false, fog: false })); mark.visible = false; scene.add(mark); let markT = 0;
const cv = cine.renderer.domElement; cv.addEventListener('pointerdown', (e) => { snd.wake(); down = { x: e.clientX, y: e.clientY, t: t, moved: 0, id: e.pointerId }; cv.setPointerCapture(e.pointerId); });
cv.addEventListener('pointermove', (e) => { if (!down || e.pointerId !== down.id) return; const dx = e.clientX - down.x, dy = e.clientY - down.y; down.moved += Math.hypot(dx, dy); down.x = e.clientX; down.y = e.clientY; if (down.moved > 7) { const k = 2.4 / Math.min(innerWidth, 700); if (rides.cur) rides.turn(dx * k, dy * k); else me.turn(dx * k, dy * k); } });
const up = (e: PointerEvent) => { if (!down || e.pointerId !== down.id) return; const d = down; down = null; if (d.moved > 7 || acting) return; if (me.mode !== 'walk') { return; } const p = floorHit(d.x, d.y); if (!p) return; me.look(null); void me.go(p.x, p.z); const to = me.dest; if (to) { mark.position.set(to[0], Home.floorAt(...to) + 0.03, to[1]); markT = 0.8; } }; cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', () => { down = null; });
const keys = new Set<string>(); addEventListener('keydown', (e) => { keys.add(e.code); snd.wake(); }); addEventListener('keyup', (e) => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
addEventListener('resize', () => { cam.aspect = innerWidth / innerHeight; fov(); }); function fov() { cam.fov = (cam.aspect < 0.8 ? 66 : 56) + me.fov; cam.updateProjectionMatrix(); } fov();

function tick(dt: number, draw = true) {
  t += dt; yard?.update(dt); const k = (a: string, b: string) => Number(keys.has(a) || keys.has(b)); me.key.x = acting ? 0 : k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft'); me.key.z = acting ? 0 : k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown'); { const K = (a: string, b: string) => keys.has(a) || keys.has(b), st = Number(hud.pad.r || K('KeyD', 'ArrowRight')) - Number(hud.pad.l || K('KeyA', 'ArrowLeft')); if (rides.cur) me.key.x = me.key.z = 0; rides.update(dt, st, hud.pad.go || K('KeyW', 'ArrowUp'), hud.pad.no || K('KeyS', 'ArrowDown'), !!down); if (rides.cur && keys.has('KeyE')) hud.onOff(); } late(dt); me.update(dt); joined(); home.update(dt, 1); garden.update(dt, me); north.update(dt, home.dusk, innerHeight * cine.dpr / Math.tan(cam.fov * Math.PI / 360) / 2); rides.way = goal ? goal.way : null; rides.gaze = goal ? goal.p : null; { const inn = Home.inside(me.eye.x, me.eye.z); street.update(dt, cam, innerHeight * cine.dpr, inn && home.dusk < 0.5 && home.day.eggs < 4, !goal || !rides.cur ? null : goal.way === TO_TRAIN ? 'train' : 'tower', (m, n) => hud.say(m, n)); } puffs.update(dt); tufting?.update(me.eye, t); tufting?.thin(Home.inside(me.eye.x, me.eye.z) ? 0.35 : rides.cur && rides.cur.air > 25 ? 0 : 1);
  const inn = Home.inside(me.eye.x, me.eye.z), want = inn ? mood.in : mood.out; expo += (want - expo) * Math.min(1, dt * 2.2); cine.grade.exposure = expo; fill.intensity = inn ? 0 : home.dusk ? 0.5 : 1.5; shadows(inn ? V(HOME.x, FLOOR + 1.2, HOME.z) : me.eye.clone().addScaledVector(me.dir().setY(0).normalize(), rides.cur ? 24 : 14), inn ? 9 : rides.cur?.air ? 70 : rides.cur ? 38 : 26, acting || !inn); snd.loop('wind', inn ? 0.10 : 0.55);
  if (markT > 0) { markT -= dt; mark.visible = markT > 0; (mark.material as THREE.MeshBasicMaterial).opacity = Math.min(1, markT * 2); mark.scale.setScalar(1.5 - 0.5 * Math.min(1, (0.8 - markT) * 4)); }
  hud.top(!!home.seat && home.seat !== 'bed' && !acting, !acting && !inn && (!!rides.cur || Math.hypot(me.eye.x - HOME.x, me.eye.z - HOME.z) > 22)); { const d = Math.hypot(me.eye.x - HOME.x, me.eye.z - HOME.z); home.indoorsSeen(d, inn); if (rides.cur && 'wheels legs'.includes(rides.cur.k.kind)) hud.back(rides.cur.v < 0.4); } if (draw) { dots(); cine.render(scene, cam); }
}
Object.assign(window, { __live: { /** hold pedals for s seconds: drive(3, 'go', 'l') */ drive: async (s: number, ...k: string[]) => { for (const x of ['l', 'r', 'go', 'no'] as const) hud.pad[x] = k.includes(x); for (let i = 0; i < s * 30; i++) { tick(1 / 30, false); if (i % 10 === 0) await null; } tick(1 / 30); const r = rides.cur; return r ? [r.k.id, r.o.position.toArray().map((v) => +v.toFixed(1)), +r.v.toFixed(1), +r.yaw.toFixed(2), +r.air.toFixed(1)] : null; }, rides, next, get acting() { return acting; }, /** do one thing from start to finish, or stop after s seconds to look */ do: async (id: string, s = 60) => { void act(id); let n = 0; const m = new MessageChannel(), turn = () => new Promise<void>((r) => { m.port1.onmessage = () => r(); m.port2.postMessage(0); }); await turn(); while (acting && n < s * 30) { tick(1 / 30, false); n++; await turn(); } tick(1 / 30); return [id, +(n / 30).toFixed(1), acting, next()]; }, me, home, garden, scene, cam, cine, tick, act, uses, hud, setMood: (m: 'morning' | 'evening') => setMood(MOOD[m], home), THREE, at, sun, /** run the clock without drawing */ run: (s: number) => { for (let i = 0; i < s * 30; i++) tick(1 / 30, false); }, seek: async (s: number) => { for (let i = 0; i < s * 30; i++) { tick(1 / 30, false); await null; await null; await null; await null; } } } });
void hookAir; 
/** The home as one part of a longer day. One canvas is shown at a time: hide() stops the drawing, the clock and the sound. */
export const day = {
  ready: null as unknown as Promise<void>,
  /** 'morning' stands you in the kitchen with a fresh day; 'evening' stands you on the path at dusk with the fire lit */
  show(o: { mode: 'morning' | 'evening'; /** the first words of it */ say?: string; /** what the radio says tonight, in place of the camp on the hills */ news?: string; /** breakfast is there but the day does not wait for it */ quick?: boolean }) {
    quick = !!o.quick; told = o.news ? { news: o.news } : null;
    rides.reset(); home.seat = null; me.stop(); me.look(null); me.mode = 'walk'; me.roll = 0; tried.clear(); lateK = 0; goal = null; for (const r of rides.all) r.far = 0; const am = o.mode === 'morning'; if (am) { home.morning(); dawnView(); void street.grow().then(() => { const w = o.say ?? street.news; if (w) hello(w, 6); }); } else { me.feet.copy(at(-2.75, 0, -0.55)); me.yaw = Math.atan2(-2.65, -1.55); me.pitch = -0.24; home.on.fire = true; hello(o.say ?? homeLine(), 5); }
    heard = looked = false; wasIn = true; garden.grow(); setMood(MOOD[o.mode], home); if (!acting) hud.fade(0); hud.root.style.display = cv.style.display = ''; snd.hold(false); if (!on) { on = true; last = performance.now(); if (!q.has('manual')) raf = requestAnimationFrame(loop); }
  },
  hide() { on = false; cancelAnimationFrame(raf); hud.pad = { l: false, r: false, go: false, no: false, up: false, dn: false }; hud.root.style.display = cv.style.display = 'none'; snd.hold(true); },
  /** breakfast was eaten this morning */
  get ate() { return home.day.eggs === 6; },
  /** a gold dot to ride to; 'arrive' is told once, with the ride's name, inside r metres */
  goal(say: string, x: number, z: number, r = 24, road: 'tower' | 'train' = 'tower') { goal = { say, p: V(x, groundAt(x, z) + (road === 'train' ? 4 : 9), z), r, way: road === 'train' ? TO_TRAIN : STREET }; waiting(); },
  on(e: DayEvent, f: (x?: unknown) => void) { if (!ears.has(e)) ears.set(e, new Set()); ears.get(e)!.add(f); return () => ears.get(e)!.delete(f); },
};
(window as unknown as { __live: Record<string, unknown> }).__live.day = day; day.ready = start(); day.ready.catch((e) => { console.error(e); hud.fail('The house did not load. Check your connection and try again.'); });
