import * as THREE from 'three';
import { makeRenderer, loadLut, Look } from './look';
import { url } from './assets';
import { makeOrbit } from './planet/orbit';
import { makeHall } from './views/hall';
import { makeWorld } from './views/world';
import { makeUnmake } from './views/unmake';

// Turnwater (fresh game build from 19 Dec: owner lifted the step-1 gate; the game is built from frozen pipeline output).
//   ?view=orbit           Veyra from orbit (?pshot=full|crescent|limb = the planet pipeline's own cameras)
//   ?view=hall&id=<item>  one frozen pipeline model, lit and framed like its pipeline photo
//   ?view=world          the era I valley on foot (?fly to fly)
//   ?view=unmake&chain=  an invention chain unmaking newest-first (Highward opening)
//   &shot                 keep the drawing buffer and hide text (render-match captures)

const q = new URLSearchParams(location.search);
const renderer = makeRenderer();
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
  else {
    const o = makeOrbit(); scene = o.scene; camera = o.camera; update = (dt) => { camera.aspect = innerWidth / innerHeight; o.update(dt, true); };
    (window as any).__ready = 'orbit';
  }
  const clock = new THREE.Clock();
  renderer.setAnimationLoop(() => { const dt = Math.min(clock.getDelta(), 0.1); update(dt); look.render(scene, camera); });
}
boot().catch((e) => { document.getElementById('hud')!.textContent = String(e?.message ?? e); console.error(e); });
