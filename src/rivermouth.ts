import * as THREE from 'three';
import { Sea, N, SIZE } from './sim';
import { waterVert, waterFrag, skyVert, skyFrag } from './shaders';
import { makeGround, makeTrees, groundHeight, CAMP, RIVER, mulberry } from './terrain';
import { buildDesign, loadWorld, World } from './inventions';

// Year 0, the river mouth. Built as its own scene; main.ts hands over the renderer and camera after the time break.
export function makeRiverMouth(camera: THREE.PerspectiveCamera) {
  const scene = new THREE.Scene();
  const SUN = new THREE.Vector3(0.55, 0.16, 0.8).normalize();            // low evening sun over the sea
  const FOG = new THREE.Color(0.36, 0.37, 0.38);
  const shared = { uTime: { value: 0 }, uFlash: { value: 0 }, uRewind: { value: 0 } };
  scene.add(new THREE.HemisphereLight(0xb8c6d2, 0x3a3020, 1.7));
  const sunL = new THREE.DirectionalLight(0xffd2a0, 2.6); sunL.position.copy(SUN).multiplyScalar(120); scene.add(sunL);

  const sky = new THREE.Mesh(new THREE.SphereGeometry(1500, 32, 16), new THREE.ShaderMaterial({
    vertexShader: skyVert, fragmentShader: skyFrag, side: THREE.BackSide, depthWrite: false, uniforms: { ...shared, uSun: { value: SUN } } }));
  scene.add(sky);

  const ground = makeGround(SUN, FOG, camera.position); scene.add(ground);
  scene.add(makeTrees());

  // Water: one sheet at sea level; land rises through it. The player's simulated water sits over the river mouth.
  const sea = new Sea();
  const simData = new Uint16Array(N * N * 4);
  const simTex = new THREE.DataTexture(simData, N, N, THREE.RGBAFormat, THREE.HalfFloatType);
  simTex.magFilter = simTex.minFilter = THREE.LinearFilter; simTex.needsUpdate = true;
  const waterMat = new THREE.ShaderMaterial({ vertexShader: waterVert, fragmentShader: waterFrag, uniforms: {
    ...shared, uSim: { value: simTex }, uSize: { value: SIZE }, uStorm: { value: 0.32 }, uSun: { value: SUN }, uCam: { value: camera.position },
    uFogColor: { value: FOG }, uFogNear: { value: 80 }, uFogFar: { value: 600 } } });
  const water = new THREE.Mesh(new THREE.PlaneGeometry(900, 900, 260, 260).rotateX(-Math.PI / 2), waterMat);
  water.position.y = 0.1; scene.add(water);

  // The camp: round huts of poles and hides, drying racks, and fires.
  const camp = new THREE.Group(); scene.add(camp);
  const hideM = new THREE.MeshStandardMaterial({ color: 0x6b5641, roughness: 0.95 });
  const poleM = new THREE.MeshStandardMaterial({ color: 0x3a2b1d, roughness: 0.9 });
  const rnd = mulberry(11);
  const huts: THREE.Vector3[] = [];
  for (let i = 0; i < 7; i++) {
    const a = i / 7 * Math.PI * 2 + rnd() * 0.4, r = 9 + rnd() * 6;
    const x = CAMP.x + Math.cos(a) * r, z = CAMP.z + Math.sin(a) * r, y = groundHeight(x, z);
    const hut = new THREE.Group(); hut.position.set(x, y, z); hut.rotation.y = rnd() * 6;
    const s = 0.85 + rnd() * 0.4;
    const roof = new THREE.Mesh(new THREE.ConeGeometry(2.3 * s, 3.1 * s, 9, 1, true), hideM); roof.position.y = 1.5 * s; hut.add(roof);
    for (let k = 0; k < 5; k++) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.05, 1.3 * s, 5), poleM); const aa = k / 5 * 6.28; p.position.set(Math.cos(aa) * 0.32 * s, 3.25 * s, Math.sin(aa) * 0.32 * s); p.rotation.set(Math.sin(aa) * 0.3, 0, -Math.cos(aa) * 0.3); hut.add(p); }
    camp.add(hut); huts.push(hut.position.clone());
  }
  const fires: THREE.PointLight[] = [];
  for (let i = 0; i < 3; i++) {
    const a = i * 2.1 + 0.5, x = CAMP.x + Math.cos(a) * 4, z = CAMP.z + Math.sin(a) * 4, y = groundHeight(x, z);
    const f = new THREE.PointLight(0xff8a3a, 12, 22, 1.6); f.position.set(x, y + 0.8, z); scene.add(f); fires.push(f);
    const ember = new THREE.Mesh(new THREE.SphereGeometry(0.35, 10, 8), new THREE.MeshStandardMaterial({ color: 0x331a0a, emissive: 0xff6a20, emissiveIntensity: 3 }));
    ember.scale.y = 0.45; ember.position.set(x, y + 0.12, z); scene.add(ember);
  }

  // What the peoples of Veyra invented themselves (World Clock): set up in the camp, largest first.
  const works: { obj: THREE.Object3D; word: string; said: string; need: string; verdict: string | null }[] = [];
  let world: World | null = null;
  loadWorld().then((w) => {
    world = w; if (!w) return;
    const place = w.places.find((p) => p.id === 'forest_flats') || w.places[0];
    const spots: Record<string, [number, number, number]> = { tower: [CAMP.x - 14, CAMP.z - 10, 1], roller: [CAMP.x + 3.5, CAMP.z + 2.5, 3], vessel: [CAMP.x - 2.5, CAMP.z + 3.2, 3] };
    for (const p of place.peoples) {
      const best = p.works[0]; if (!best) continue;
      const [x, z, sc] = spots[p.need] || [CAMP.x, CAMP.z, 1];
      const o = buildDesign(best.design, sc); o.position.set(x, groundHeight(x, z) - 0.05, z); scene.add(o);
      works.push({ obj: o, word: p.their_word, said: best.said, need: p.need, verdict: p.verdict });
    }
  });

  let t = 0;
  const toH = THREE.DataUtils.toHalfFloat;
  function update(dt: number) {
    t += dt; shared.uTime.value = t;
    for (let i = 0; i < 2; i++) sea.step(1 / 30);
    for (let k = 0; k < N * N; k++) { simData[k * 4] = toH(sea.h[k]); simData[k * 4 + 1] = toH(sea.u[k]); simData[k * 4 + 2] = toH(sea.v[k]); }
    simTex.needsUpdate = true;
    fires.forEach((f, i) => (f.intensity = 10 + Math.sin(t * 9 + i * 3) * 2 + Math.sin(t * 23 + i) * 1.2));
    sky.position.copy(camera.position);
  }
  return { scene, update, sea, works, huts, get world() { return world; }, SUN, RIVER };
}
