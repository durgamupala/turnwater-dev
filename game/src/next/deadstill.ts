import * as THREE from 'three';
import { Cine } from './cine';
import { Stage } from './stage';
import { View } from './view';
import { Demo, DRAG, FIRE, TOUCH } from './demo';

const q = new URLSearchParams(location.search), cine = new Cine(Number(q.get('dpr') ?? Math.min(devicePixelRatio, 1.6)));
const st = new Stage(cine, Number(q.get('q') ?? 1)), cam = st.camera, view = new View(st, cine); let demo: Demo;
const frame = (dtReal: number) => {
  cam.position.copy(st.home); cam.lookAt(st.at); if (dtReal > 0) demo.step(dtReal);
  // the stroke: speed runs out of the train, through the car, up to the ship
  const s = demo.stroke, L = view.line; if (s > 0 && s < 2) { const a = demo.train.p.clone().add(new THREE.Vector3(0, 3, 6)), c = demo.car.p.clone().add(new THREE.Vector3(0, 0.9, 0)), e = demo.ship.p.clone(); L.set([a, a.clone().lerp(c, 0.5).add(new THREE.Vector3(0, 2.6, 2)), c, c.clone().lerp(e, 0.33).add(new THREE.Vector3(-3, 7, 0)), c.clone().lerp(e, 0.7).add(new THREE.Vector3(-2, 6, 0)), e]); L.u.uK.value = Math.min(1, s * 1.15); L.u.uA.value = 1; L.u.uW.value = 1.5; } else { L.u.uA.value *= Math.exp(-dtReal * 16); if (L.u.uA.value < 0.02) L.mesh.visible = false; }
  view.frame(dtReal * demo.slow, dtReal, demo.m);
};
void view.load().then(() => { demo = new Demo(view); (window as any).__d.demo = demo; (window as any).__ready = 1; if (!q.has('manual')) { let l = performance.now(); cine.renderer.setAnimationLoop((n) => { const dt = Math.min(0.05, (n - l) / 1000); l = n; frame(dt); if (demo.t > FIRE + 6) { for (const m of demo.m) m.id = -1; view.frame(0, 0, []); demo = new Demo(view); } cine.render(st.scene, cam); }); } });
(window as any).__d = { st, cine, cam, view, THREE, TOUCH, DRAG, FIRE, to: (t: number) => { while (demo.t < t) frame(1 / 30); }, draw: () => { cine.render(st.scene, cam); return cine.renderer.info.render; } };
