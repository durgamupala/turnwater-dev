import * as THREE from 'three';

// Stylised figures: clean shapes, strong colour, readable at phone size from a high camera.
const suit = new THREE.MeshStandardMaterial({ color: 0xf0a640, roughness: 0.5, metalness: 0.0, emissive: 0x6a3a0c, emissiveIntensity: 0.9 });
const dark = new THREE.MeshStandardMaterial({ color: 0x13212b, roughness: 0.7 });
const glow = new THREE.MeshStandardMaterial({ color: 0x3fb8af, emissive: 0x3fb8af, emissiveIntensity: 2.2, roughness: 0.3 });
const skin = new THREE.MeshStandardMaterial({ color: 0x8a5a3c, roughness: 0.6 });

function limb(len: number, r: number, mat: THREE.Material) {
  const pivot = new THREE.Group();
  const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 4, 10), mat);
  m.position.y = -len / 2 - r * 0.5; pivot.add(m);
  return pivot;
}

export type Diver = ReturnType<typeof makeDiver>;
export function makeDiver() {
  const root = new THREE.Group();
  const body = new THREE.Group(); root.add(body);
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.42, 0.85, 4, 12), suit); torso.position.y = 1.25; body.add(torso);
  const stripe = new THREE.Mesh(new THREE.TorusGeometry(0.43, 0.04, 6, 24), glow); stripe.rotation.x = Math.PI / 2; stripe.position.y = 1.05; body.add(stripe);
  const pack = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.7, 0.28), dark); pack.position.set(0, 1.35, -0.38); body.add(pack);
  const head = new THREE.Group(); head.position.y = 2.05; body.add(head);
  head.add(new THREE.Mesh(new THREE.SphereGeometry(0.3, 20, 14), skin));
  const helmet = new THREE.Mesh(new THREE.SphereGeometry(0.34, 20, 14, 0, Math.PI * 2, 0, Math.PI * 0.62), dark); helmet.rotation.x = -0.35; head.add(helmet);
  const visor = new THREE.Mesh(new THREE.SphereGeometry(0.31, 20, 10, -0.9, 1.8, 1.2, 0.5), glow); visor.rotation.y = Math.PI / 2; head.add(visor);
  const armL = limb(0.75, 0.13, suit), armR = limb(0.75, 0.13, suit);
  armL.position.set(0.5, 1.6, 0); armR.position.set(-0.5, 1.6, 0); body.add(armL, armR);
  const legL = limb(0.85, 0.16, suit), legR = limb(0.85, 0.16, suit);
  legL.position.set(0.2, 0.75, 0); legR.position.set(-0.2, 0.75, 0); body.add(legL, legR);
  const flare = new THREE.PointLight(0x3fb8af, 8, 14, 1.6); flare.position.set(0, 1.4, -0.6); body.add(flare);
  root.scale.setScalar(2.0);
  return { root, body, head, armL, armR, legL, legR, flare };
}

export function poseDiver(d: Diver, pose: 'fall' | 'ride' | 'sit', t: number, vel?: THREE.Vector2) {
  const b = d.body;
  if (pose === 'fall') {
    b.rotation.set(-Math.PI / 2 + 0.25, t * 0.4, Math.sin(t * 1.7) * 0.15);
    d.armL.rotation.set(0, 0, 2.1 + Math.sin(t * 7) * 0.12); d.armR.rotation.set(0, 0, -2.1 - Math.sin(t * 7 + 1) * 0.12);
    d.legL.rotation.set(0, 0, 0.45 + Math.sin(t * 6) * 0.08); d.legR.rotation.set(0, 0, -0.45 - Math.sin(t * 6 + 2) * 0.08);
  } else if (pose === 'ride') {
    const yaw = vel && vel.lengthSq() > 0.5 ? Math.atan2(vel.x, vel.y) : b.rotation.y;
    b.rotation.set(0.25, yaw, Math.sin(t * 2.2) * 0.12);
    d.armL.rotation.set(-0.3, 0, 1.25 + Math.sin(t * 3) * 0.1); d.armR.rotation.set(0.3, 0, -1.1 - Math.sin(t * 3 + 1) * 0.1);
    d.legL.rotation.set(-0.7, 0, 0.12); d.legR.rotation.set(0.45, 0, -0.12);
  } else {
    b.rotation.set(0, -0.6, 0);
    d.armL.rotation.set(-0.4, 0, 0.3); d.armR.rotation.set(-1.8 + Math.sin(t * 3) * 0.4, 0, -0.4);
    d.legL.rotation.set(-1.4, 0, 0.1); d.legR.rotation.set(-1.4, 0, -0.1);
  }
}

export function makeBoat() {
  const root = new THREE.Group();
  const hullMat = new THREE.MeshStandardMaterial({ color: 0xf4f1ea, roughness: 0.45 });
  const band = new THREE.MeshStandardMaterial({ color: 0xe8a33d, roughness: 0.5 });
  const hull = new THREE.Mesh(new THREE.CylinderGeometry(1.9, 1.1, 7.5, 24, 1, false, 0, Math.PI), hullMat);
  hull.rotation.set(0, 0, Math.PI / 2); hull.rotation.order = 'ZYX'; hull.scale.set(1, 1, 0.62); hull.rotation.x = -Math.PI / 2;
  hull.position.y = 0.4; root.add(hull);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(1, 0.12, 8, 40), band); rim.scale.set(3.75, 1.15, 1); rim.rotation.x = Math.PI / 2; rim.position.y = 0.45; root.add(rim);
  const canopy = new THREE.Mesh(new THREE.CylinderGeometry(1.0, 1.0, 2.6, 18, 1, true, 0, Math.PI), new THREE.MeshStandardMaterial({ color: 0x0b2a3c, roughness: 0.6, side: THREE.DoubleSide }));
  canopy.rotation.z = Math.PI / 2; canopy.position.set(1.6, 0.5, 0); canopy.rotation.y = Math.PI / 2; root.add(canopy);
  const post = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 2.4, 8), new THREE.MeshStandardMaterial({ color: 0x222222 })); post.position.set(-2.6, 1.6, 0); root.add(post);
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.22, 14, 10), new THREE.MeshStandardMaterial({ color: 0xffc46b, emissive: 0xffb040, emissiveIntensity: 4 })); bulb.position.set(-2.6, 2.85, 0); root.add(bulb);
  const lamp = new THREE.PointLight(0xffb85c, 6, 30, 1.4); lamp.position.copy(bulb.position); root.add(lamp);
  // A crew member waving, so the goal reads as people, not an object.
  const crew = new THREE.Group(); crew.position.set(-0.6, 0.6, 0.5); root.add(crew);
  const cm = new THREE.MeshStandardMaterial({ color: 0x3fb8af, roughness: 0.6 });
  const ct = new THREE.Mesh(new THREE.CapsuleGeometry(0.32, 0.6, 4, 10), cm); ct.position.y = 0.7; crew.add(ct);
  const ch = new THREE.Mesh(new THREE.SphereGeometry(0.24, 14, 10), skin); ch.position.y = 1.35; crew.add(ch);
  root.scale.setScalar(1.7);
  return { root, lamp, crew };
}
