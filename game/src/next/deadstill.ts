import * as THREE from 'three';
import { Cine } from './cine';
import { Stage } from './stage';
import { View } from './view';
import { Hud } from './hud';
import { Demo, DRAG, FIRE, TOUCH } from './demo';

const q = new URLSearchParams(location.search), cine = new Cine(Number(q.get('dpr') ?? Math.min(devicePixelRatio, 1.6)));
const st = new Stage(cine, Number(q.get('q') ?? 1)), cam = st.camera, view = new View(st, cine), hud = new Hud(cam); let demo: Demo;
const frame = (dtReal: number) => {
  view.aimCamera(dtReal); if (dtReal > 0) demo.step(dtReal);
  // the stroke: speed runs out of the train, through the car, up to the ship
  const s = demo.stroke, L = view.line; if (s > 0 && s < 2) { const a = demo.train.p.clone().add(new THREE.Vector3(0, 3, 6)), c = demo.car.p.clone().add(new THREE.Vector3(0, 0.9, 0)), e = demo.ship.p.clone(); L.set([a, a.clone().lerp(c, 0.5).add(new THREE.Vector3(0, 2.6, 2)), c.clone().setY(c.y + 1.2), c.clone().lerp(e, 0.33).add(new THREE.Vector3(-3, 7, 0)), c.clone().lerp(e, 0.7).add(new THREE.Vector3(-2, 6, 0)), e]); L.u.uK.value = Math.min(1, s * 1.15); L.u.uA.value = 1; L.u.uW.value = 1.5; } else { L.u.uA.value *= Math.exp(-dtReal * 16); if (L.u.uA.value < 0.02) L.mesh.visible = false; }
  view.frame(dtReal * demo.slow, dtReal, demo.m); cam.updateMatrixWorld();
  const T = demo.train.p.clone().add(new THREE.Vector3(0, 3, 6)), k = Math.min(1, s), aim = hud.at(demo.ship.p.clone().add(new THREE.Vector3(2, -1, 0))), m = new THREE.Vector2(200 + (aim.x - 200) * Math.min(1, k * 1.6), 470 + (aim.y - 470) * Math.min(1, k * 1.6));
  hud.draw({ t: demo.real, panes: view.panes, gate: 1, threats: demo.t < TOUCH ? [{ p: T, eta: TOUCH - demo.t, size: 30 }] : [], refill: s === 2 ? Math.min(1, (demo.t - FIRE) / 2) : 1, hint: demo.t > TOUCH - 1.1 && demo.t < TOUCH ? { p: T, text: 'TOUCH THE TRAIN' } : null, call: demo.t > FIRE + 1.5 ? 'AIRSHIP DOWN|1.1 t car at 648 km/h' : '',
    stroke: s > 0 && s < 2 ? { thumb: new THREE.Vector2(m.x + 20, m.y + 190), charge: 1 - k * 0.8, aim: m, src: { p: T, label: '101 km/h|90 t taken' }, to: s > 0.25 ? { p: demo.car.p.clone().setY(demo.car.p.y + 1), label: '648 km/h|1.1 t car' } : null, hot: s > 0.7 } : null });
};
void view.load().then(() => { demo = new Demo(view); (window as any).__d.demo = demo; (window as any).__ready = 1; if (!q.has('manual')) { let l = performance.now(); cine.renderer.setAnimationLoop((n) => { const dt = Math.min(0.05, (n - l) / 1000); l = n; frame(dt); if (demo.t > FIRE + 6) { for (const m of demo.m) m.id = -1; view.frame(0, 0, []); demo = new Demo(view); } cine.render(st.scene, cam); }); } });
(window as any).__d = { st, cine, cam, view, THREE, TOUCH, DRAG, FIRE, to: (t: number) => { while (demo.t < t) frame(1 / 30); }, draw: () => { cine.render(st.scene, cam); return cine.renderer.info.render; } };
