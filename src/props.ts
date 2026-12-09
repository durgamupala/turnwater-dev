import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

export type Diver = ReturnType<typeof makeDiver>;
// The diver is a modelled, rigged person (tools/art/diver.py): poses are clips blended by an AnimationMixer.
export function makeDiver() {
  const root = new THREE.Group();
  const body = new THREE.Group(); root.add(body);
  const flare = new THREE.PointLight(0x3fb8af, 6, 12, 1.6); flare.position.set(0, 1.3, 0.3); body.add(flare);
  const d = { root, body, flare, mixer: null as THREE.AnimationMixer | null, actions: {} as Record<string, THREE.AnimationAction>, current: '' };
  new GLTFLoader().load('/models/diver.glb', (g) => {
    g.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh) { (o as THREE.Mesh).frustumCulled = false; } });
    g.scene.rotation.y = Math.PI;                 // face along +z of her body group
    body.add(g.scene);
    d.mixer = new THREE.AnimationMixer(g.scene);
    for (const clip of g.animations) { const a = d.mixer.clipAction(clip); a.play(); a.weight = 0; d.actions[clip.name] = a; }
  });
  root.scale.setScalar(1.15);
  return d;
}

function useClip(d: Diver, name: string, dt: number) {
  for (const [n, a] of Object.entries(d.actions)) a.weight += ((n === name ? 1 : 0) - a.weight) * Math.min(1, dt * 6);
  d.mixer?.update(dt);
}

export function poseDiver(d: Diver, pose: 'fall' | 'ride' | 'sit', t: number, vel?: THREE.Vector2, dt = 1 / 60) {
  const b = d.body;
  if (pose === 'fall') {
    // Belly to earth, arched, slowly turning; a little buffeting from the storm air.
    b.rotation.set(-Math.PI / 2 + 0.12 + Math.sin(t * 2.3) * 0.05, t * 0.35, Math.sin(t * 1.7) * 0.12);
    useClip(d, 'fall', dt);
  } else if (pose === 'ride') {
    const yaw = vel && vel.lengthSq() > 0.5 ? Math.atan2(vel.x, vel.y) : b.rotation.y;
    b.rotation.set(Math.sin(t * 2.2) * 0.06, yaw, Math.sin(t * 1.9) * 0.1);
    useClip(d, 'ride', dt);
  } else {
    b.rotation.set(0, -0.6, 0);
    useClip(d, 'sit', dt);
  }
}

export function makeBoat() {
  // The rescue boat is a modelled asset (tools/art/lifeboat.py); its lantern light is added here.
  const root = new THREE.Group();
  const lamp = new THREE.PointLight(0xffb85c, 6, 30, 1.4); lamp.position.set(-1.6, 2.95, 0); root.add(lamp);
  new GLTFLoader().load('/models/lifeboat.glb', (g) => {
    g.scene.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (m && m.name === 'lamp') { m.emissiveIntensity = 6; } });
    g.scene.position.y = -0.35; root.add(g.scene);
  });
  const crew = new THREE.Group(); root.add(crew);
  return { root, lamp, crew };
}
