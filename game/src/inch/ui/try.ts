/* A small page to try part I without the rest: grey boxes from the list, the front page, all buttons, the line. Never part of the game. inch_ui.html[?scene=S2], window.__try for the checks */
import * as THREE from 'three';
import { Solids } from '../../foot/solids';
import { edges, ground } from '../edges';
import { SPOTS, WAYS } from '../map';
import { SCENES, type SceneId } from '../scenes';
import { thingsIn } from '../things';
import type { Show } from './buttons';
import { spots } from './spots';
import { front, Ui } from './index';
import { ALL, LANGS, lang, setLang, tr } from './words';
import * as saved from './save';
const renderer = new THREE.WebGLRenderer({ antialias: true }); renderer.setSize(innerWidth, innerHeight); renderer.setPixelRatio(Math.min(2, devicePixelRatio)); document.body.prepend(renderer.domElement); const cam = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, 0.05, 900);
let scene = new THREE.Scene(), solids = new Solids(), ui: Ui | null = null, held = false; const you = { x: 0, y: 0, z: 0 }, eye = new THREE.Vector3(); let yaw = 0;
const none = { glow: 0, held: false, send: false }, show: Show = { left: { ...none }, right: { ...none }, deed: null, deed2: null, stick: null, walk: true }, log: string[] = [];
function make(at: SceneId) {
  scene.clear(); scene.background = new THREE.Color(0xaeb9c4); scene.add(new THREE.HemisphereLight(0xffffff, 0x777a80, 2.2)); const sun = new THREE.DirectionalLight(0xfff1dd, 1.6); sun.position.set(-30, 40, 20); scene.add(sun); solids = new Solids(); solids.ground = ground;
  const G = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ color: 0x8b8880, roughness: 1 })); G.rotation.x = -Math.PI / 2; scene.add(G); const pave = new THREE.MeshStandardMaterial({ color: 0xa09c92, roughness: 1 }); for (const z of [6.3, -6.3]) { const p = new THREE.Mesh(new THREE.BoxGeometry(82, 0.12, 2.2), pave); p.position.set(32, 0.06, z); scene.add(p); }
  for (const p of SCENES[at].load) { const E = edges(solids, p, at); for (const t of thingsIn(p, at)) { if (t.id.includes('ceiling')) continue; const s = E.get(t.id), y = s?.y0 ?? t.y ?? 0, m = new THREE.Mesh(new THREE.BoxGeometry(...t.size), new THREE.MeshStandardMaterial({ color: t.kind === 'wall' ? 0xb9b0a2 : 0x8d7a63, roughness: 1 })); m.position.set(t.x, y + t.size[1] / 2, t.z); m.rotation.y = t.turn ?? 0; m.name = t.id; scene.add(m); } }
  const man = new THREE.Mesh(new THREE.CapsuleGeometry(0.2, 1.34, 6, 16), new THREE.MeshStandardMaterial({ color: 0x59636c, roughness: 1 })); man.name = 'you'; scene.add(man); const s = SPOTS[at].you!; place(s.x, s.z, s.yaw);
}
function place(x: number, z: number, y = yaw) { you.x = x; you.z = z; yaw = y; you.y = solids.floor(x, z, 0.4); }
function draw() { const m = scene.getObjectByName('you'); m?.position.set(you.x, you.y + 0.87, you.z); const s = Math.sin(yaw), c = Math.cos(yaw), rx = -c, rz = s; eye.set(you.x - s * 2.6 + rx * 0.55, you.y + 1.75, you.z - c * 2.6 + rz * 0.55); cam.position.copy(eye); cam.lookAt(you.x + s * 4 + rx * 0.45, you.y + 0.95, you.z + c * 4 + rz * 0.45); renderer.render(scene, cam); }
function start(at: SceneId) { make(at); if (!ui) ui = new Ui(scene, { hold: (on) => { held = on; }, start, send: (s) => log.push('send ' + s), deed: (d) => log.push('deed ' + d), whistled: () => log.push('whistle') }); scene.add(ui.way.root); ui.begin(at, solids); (globalThis as { __try?: object }).__try = api; }
function step(dt: number) { ui?.step(dt, show, { you, eye, yaw, half: Math.atan(Math.tan(cam.fov * Math.PI / 360) * cam.aspect), floor: (x, z) => solids.floor(x, z, you.y + 0.1) }); draw(); }
const api = { step, show, place, log, start, setLang, lang, tr, ALL, LANGS, front, saved, spots, WAYS, THREE, cam, you, get ui() { return ui; }, get held() { return held; }, get solids() { return solids; } };
(globalThis as { __front?: object }).__front = { front, setLang, tr, ALL, LANGS, saved };
addEventListener('resize', () => { renderer.setSize(innerWidth, innerHeight); cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); });
const manual = new URLSearchParams(location.search).has('manual');
void (async () => { let at = await front.choose(); if (!manual) for (let i = 1; i <= 20; i++) { await new Promise((y) => setTimeout(y, 250)); front.progress(i / 20); } start(at); draw(); await front.ready(); if (manual) return; let was = performance.now(); const go = (t: number) => { requestAnimationFrame(go); const dt = Math.min(0.05, (t - was) / 1000); was = t; if (!held) step(dt); }; requestAnimationFrame(go); })();
