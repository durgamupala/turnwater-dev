import * as THREE from 'three';
import { makeRenderer, loadLut, Look } from './look';
import { url } from './assets';
import { makeOrbit } from './planet/orbit';
import { makeHall } from './views/hall';
import { makeHighward } from './views/highward';
import { makeWorld } from './views/world';
import { makeTimeline } from './views/timeline';
import { makeUnmake } from './views/unmake';
import { ui } from './ui/shell';
import { ultra, ultraDpr } from './tier';

// Turnwater (fresh game build from 19 Dec: owner lifted the step-1 gate; the game is built from frozen pipeline output).
//   ?view=orbit           Veyra from orbit (?pshot=full|crescent|limb = the planet pipeline's own cameras)
//   ?view=hall&id=<item>  one frozen pipeline model, lit and framed like its pipeline photo
//   ?view=world          the era I valley on foot (?fly to fly)
//   ?view=unmake&chain=  an invention chain unmaking newest-first (Highward opening)
//   &shot                 keep the drawing buffer and hide text (render-match captures)

// Front end (title, chapter select, loading %, settings, pause, hints, errors) lives in src/ui/shell.ts, which index.html
// loads first: it has already expanded ?s=<scene> into the view's parameters by the time this module runs.
const q = new URLSearchParams(location.search);
const titleOnly = !q.get('view');   // the title screen: nothing heavy loads until a scene is chosen
let renderer: THREE.WebGLRenderer;
function makeCanvas() {
  renderer = makeRenderer(); ui.applyGraphics(renderer); (window as any).__tier = () => ({ ultra: ultra(), dpr: renderer.getPixelRatio(), buffer: renderer.getDrawingBufferSize(new THREE.Vector2()).toArray() });
  renderer.domElement.addEventListener('webglcontextlost', (e) => { e.preventDefault(); ui.fail('gpu', 'WebGL context lost'); });
  document.body.prepend(renderer.domElement);
  const fit = () => { if (ultra()) renderer.setPixelRatio(ultraDpr()); renderer.setSize(innerWidth, innerHeight); };   // 4K tier: density follows the window size
  fit(); addEventListener('resize', fit);
}

async function boot() {
  makeCanvas();
  const view = q.get('view') ?? 'orbit';
  const look = new Look(renderer, await loadLut(url('')));
  let scene: THREE.Scene, camera: THREE.PerspectiveCamera, update: (dt: number) => void;
  if (view === 'hall') ({ scene, camera, update } = await makeHall(renderer, look));
  else if (view === 'unmake') ({ scene, camera, update } = await makeUnmake(renderer, look));
  else if (view === 'world') ({ scene, camera, update } = await makeWorld(renderer, look));
  else if (view === 'highward') ({ scene, camera, update } = await makeHighward(renderer, look));
  else if (view === 'crowd') ({ scene, camera, update } = await (await import('./dev/crowdyard')).makeCrowdYard(renderer, look));   // dev: the crowd tech on its own (fight/crowd.ts)
  else if (view === 'timeline') { ({ scene, camera, update } = makeTimeline(renderer, look)); (window as any).__viewReady = 'timeline'; }
  else {
    const o = makeOrbit(); scene = o.scene; camera = o.camera; update = (dt) => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); o.update(dt, true); };
    (window as any).__ready = 'orbit';
    void import('./audio/audio').then(({ audio }) => audio.music('theme', 0.7)); (window as any).__viewReady = 'orbit';
  }
  (window as any).__frame = { update: (dt: number) => update(dt), render: () => look.render(scene, camera) };   // tests set __manual and step the scene themselves
  const clock = new THREE.Clock();
  // ?stats: frame time, draw calls and triangles for the whole frame (all Look passes), for phone budgets
  let frames = 0;
  const stats = q.has('stats') ? document.createElement('div') : null; let ft = 1 / 60;
  if (stats) { Object.assign(stats.style, { position: 'fixed', right: '8px', top: '8px', color: '#0f0', font: '12px monospace', background: 'rgba(0,0,0,.5)', padding: '4px', zIndex: '9' }); document.body.appendChild(stats); renderer.info.autoReset = false; }
  (window as any).__step = (dt: number, n = 1) => { for (let i = 0; i < n; i++) update(dt); look.render(scene, camera); };   // tests: pause (__ui.paused), then move time on by hand and draw one frame
  renderer.setAnimationLoop(() => {
    const dt = Math.min(clock.getDelta(), 0.1); if (ui.paused || (window as any).__manual) return;   // pause menu: the last frame stays on screen
    ft += (dt - ft) * 0.05; if (stats) renderer.info.reset();
    update(dt); look.render(scene, camera);
    // captures wait for __ready: only once the view's own update loop has run a few frames (world/unmake finish loading
    // after they announce themselves; a shot taken before the loop showed effects on their first frame)
    if ((window as any).__viewReady && ++frames === 3) { (window as any).__ready = (window as any).__viewReady; (window as any).__loadedAtReady = (window as any).__loaded(); ui.ready(); }
    if (stats) { const i = renderer.info; (window as any).__stats = { ms: ft * 1000, calls: i.render.calls, tris: i.render.triangles, geo: i.memory.geometries, tex: i.memory.textures };
      stats.textContent = `${(ft * 1000).toFixed(1)} ms  ${i.render.calls} calls  ${(i.render.triangles / 1e6).toFixed(2)} Mtri  ${i.memory.textures} tex`; }
  });
}
if (!titleOnly) { if (ui.noWebGL()) ui.fail('webgl', 'no WebGL 2 context'); else boot().catch((e) => ui.fail(/fetch|network|load/i.test(String(e?.message)) ? 'load' : 'boot', e)); }
else (window as any).__ready = 'title';
