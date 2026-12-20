import * as THREE from 'three';
import { makeRenderer, loadLut, Look } from './look';
import { url } from './assets';
import { makeOrbit } from './planet/orbit';
import { makeHall } from './views/hall';
import { makeHighward } from './views/highward';
import { makeWorld } from './views/world';
import { makeUnmake } from './views/unmake';

// Turnwater (fresh game build from 19 Dec: owner lifted the step-1 gate; the game is built from frozen pipeline output).
//   ?view=orbit           Veyra from orbit (?pshot=full|crescent|limb = the planet pipeline's own cameras)
//   ?view=hall&id=<item>  one frozen pipeline model, lit and framed like its pipeline photo
//   ?view=world          the era I valley on foot (?fly to fly)
//   ?view=unmake&chain=  an invention chain unmaking newest-first (Highward opening)
//   &shot                 keep the drawing buffer and hide text (render-match captures)

// Scenes the title screen offers (index.html): ?s=<id> expands to the view's own parameters before anything loads
const SCENES: Record<string, { q: string; name: string; tip: string }> = {
  highward: { q: 'view=highward', name: 'The Unmaking of Highward', tip: 'Walk the glass bridge. When things start to unmake, press and hold HOLD to stop the cut.' },
  ch1: { q: 'view=world&ch=1', name: 'Chapter 1 · Root', tip: 'Three places can still give fire. Hold time to pass what stands in your way.' },
  ch2: { q: 'view=world&ch=2&time=morning', name: 'Chapter 2 · The Silent Lesson', tip: 'When the long spark flies, HOLD. Drag moss, nest or shavings under where it will land, then let go.' },
  ch4: { q: 'view=world&ch=4', name: 'Chapter 4 · The Spark', tip: 'HOLD the bolt, tap where it should land, let go.' },
  valley: { q: 'view=world', name: 'The Valley', tip: 'Left thumb walks, right thumb looks. ECHO shows the roots of what this place becomes.' },
  orbit: { q: 'view=orbit', name: 'Veyra', tip: 'Drag to turn the planet.' },
};
const sid = new URLSearchParams(location.search).get('s');
if (sid && SCENES[sid]) { const m = new URLSearchParams(location.search); new URLSearchParams(SCENES[sid].q).forEach((v, k) => { if (!m.has(k)) m.set(k, v); }); history.replaceState(null, '', '?' + m.toString()); }
const q = new URLSearchParams(location.search);
const titleOnly = !q.get('view');   // the title screen: nothing heavy loads until a scene is chosen
// loading screen: bytes so far against this scene's measured total (ui/loadsize.json, written by tools/game/measure_load.mjs)
const $ = (id: string) => document.getElementById(id)!;
if (sid && SCENES[sid]) { $('ldName').textContent = SCENES[sid].name; $('ldTip').textContent = SCENES[sid].tip; }
let expect = 0, loaded = 0; fetch('ui/loadsize.json').then((r) => r.json()).then((m) => { expect = m[sid ?? ''] ?? 0; }).catch(() => {});
const paint = () => { const p = expect ? Math.min(99, Math.floor(loaded / expect * 100)) : 0; $('ldFill').style.width = p + '%'; $('ldPct').textContent = expect ? `${p}%  ·  ${(loaded / 1e6).toFixed(0)} / ${(expect / 1e6).toFixed(0)} MB` : `${(loaded / 1e6).toFixed(0)} MB`; };
const of = window.fetch; window.fetch = async (...a) => { const r = await of(...a);
  // count bytes as they arrive (a clone streams alongside the real body)
  try { const rd = r.clone().body?.getReader(); if (rd) (async () => { for (;;) { const { done, value } = await rd.read(); if (done) break; loaded += value.length; paint(); } })(); } catch { /* counted as zero */ }
  if (!r.ok) showErr(`${r.status} ${String(a[0]).split('/').pop()}`); return r; };
(window as any).__loaded = () => loaded;
function showErr(m: string) { const e = $('ldErr'); e.textContent += (e.textContent ? '\n' : '') + m; $('ld').classList.add('on'); if (!e.querySelector('a')) { const b = document.createElement('a'); b.href = location.href; b.textContent = '\nTap to retry'; e.append(b); } }
addEventListener('error', (e) => showErr(String(e.message))); addEventListener('unhandledrejection', (e) => showErr(String((e as PromiseRejectionEvent).reason?.message ?? (e as PromiseRejectionEvent).reason)));
const renderer = makeRenderer();
renderer.domElement.addEventListener('webglcontextlost', () => showErr('This device ran out of graphics memory. Close other tabs and try again.'));
document.body.prepend(renderer.domElement);
const fit = () => renderer.setSize(innerWidth, innerHeight);
fit(); addEventListener('resize', fit);

async function boot() {
  const view = q.get('view') ?? 'orbit';
  const look = new Look(renderer, await loadLut(url('')));
  let scene: THREE.Scene, camera: THREE.PerspectiveCamera, update: (dt: number) => void;
  if (view === 'hall') ({ scene, camera, update } = await makeHall(renderer, look));
  else if (view === 'unmake') ({ scene, camera, update } = await makeUnmake(renderer, look));
  else if (view === 'world') ({ scene, camera, update } = await makeWorld(renderer, look));
  else if (view === 'highward') ({ scene, camera, update } = await makeHighward(renderer, look));
  else {
    const o = makeOrbit(); scene = o.scene; camera = o.camera; update = (dt) => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); o.update(dt, true); };
    (window as any).__ready = 'orbit'; (window as any).__viewReady = 'orbit';
  }
  const clock = new THREE.Clock();
  // ?stats: frame time, draw calls and triangles for the whole frame (all Look passes), for phone budgets
  let frames = 0;
  const stats = q.has('stats') ? document.createElement('div') : null; let ft = 1 / 60;
  if (stats) { Object.assign(stats.style, { position: 'fixed', right: '8px', top: '8px', color: '#0f0', font: '12px monospace', background: 'rgba(0,0,0,.5)', padding: '4px', zIndex: '9' }); document.body.appendChild(stats); renderer.info.autoReset = false; }
  renderer.setAnimationLoop(() => {
    const dt = Math.min(clock.getDelta(), 0.1); ft += (dt - ft) * 0.05; if (stats) renderer.info.reset();
    update(dt); look.render(scene, camera);
    // captures wait for __ready: only once the view's own update loop has run a few frames (world/unmake finish loading
    // after they announce themselves; a shot taken before the loop showed effects on their first frame)
    if ((window as any).__viewReady && ++frames === 3) { (window as any).__ready = (window as any).__viewReady; (window as any).__loadedAtReady = loaded; if (!$('ldErr').textContent) { $('ldFill').style.width = '100%'; setTimeout(() => $('ld').classList.remove('on'), 250); } }
    if (stats) { const i = renderer.info; (window as any).__stats = { ms: ft * 1000, calls: i.render.calls, tris: i.render.triangles, geo: i.memory.geometries, tex: i.memory.textures };
      stats.textContent = `${(ft * 1000).toFixed(1)} ms  ${i.render.calls} calls  ${(i.render.triangles / 1e6).toFixed(2)} Mtri  ${i.memory.textures} tex`; }
  });
}
if (!titleOnly) boot().catch((e) => { showErr(String(e?.message ?? e)); console.error(e); });
else (window as any).__ready = 'title';
