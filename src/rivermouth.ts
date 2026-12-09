import * as THREE from 'three';
import { gltf, asset } from './loader';
import { Sea, N, SIZE } from './sim';
import { waterVert, waterFrag, skyVert, skyFrag } from './shaders';
import { makeGround, makeTrees, groundHeight, CAMP, RIVER, mulberry } from './terrain';
import { buildDesign, loadWorld, World } from './inventions';
import { makePeople } from './people';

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

  // The camp: hide huts on pole frames, hearths, drying racks (tools/art/camp.py), and live fires.
  const camp = new THREE.Group(); scene.add(camp);
  const rnd = mulberry(11);
  const huts: THREE.Vector3[] = [];
  const hutSpots: [number, number, number, number][] = [];
  for (let i = 0; i < 7; i++) {
    const a = i / 7 * Math.PI * 2 + rnd() * 0.4, r = 9 + rnd() * 6;
    const x = CAMP.x + Math.cos(a) * r, z = CAMP.z + Math.sin(a) * r;
    hutSpots.push([x, z, a + Math.PI + (rnd() - 0.5) * 0.6, 0.85 + rnd() * 0.3]); huts.push(new THREE.Vector3(x, groundHeight(x, z), z));
  }
  const fireSpots: THREE.Vector3[] = [];
  for (let i = 0; i < 3; i++) { const a = i * 2.1 + 0.5, x = CAMP.x + Math.cos(a) * 4, z = CAMP.z + Math.sin(a) * 4; fireSpots.push(new THREE.Vector3(x, groundHeight(x, z), z)); }
  gltf().load(asset('models/camp.glb'), (gl) => {
    const get = (n: string) => gl.scene.getObjectByName(n)!;
    const put = (src: THREE.Object3D, x: number, z: number, rot: number, s: number) => {
      // keep the node's own (dequantising) scale and offset; only drop its layout slot along x (camp.py lays the kit out at whole metres)
      const o = new THREE.Group(); const inner = src.clone(); inner.position.x -= Math.round(inner.position.x); o.add(inner);
      o.position.set(x, groundHeight(x, z) - 0.04, z); o.rotation.y = rot; o.scale.setScalar(s);
      o.traverse((m) => { if ((m as THREE.Mesh).isMesh) { const mm = m as THREE.Mesh; mm.castShadow = mm.receiveShadow = true; (mm.material as THREE.MeshStandardMaterial).side = THREE.DoubleSide; } });
      camp.add(o);
    };
    hutSpots.forEach(([x, z, r, s], i) => put(get(i % 2 ? 'hut_b' : 'hut_a'), x, z, r - Math.PI / 2, s));
    fireSpots.forEach((f) => put(get('hearth'), f.x, f.z, 0, 1));
    put(get('rack'), CAMP.x + 6, CAMP.z - 3, 0.7, 1); put(get('rack'), CAMP.x - 7, CAMP.z + 1.5, 2.2, 1);
  });
  const fires: THREE.PointLight[] = [];
  const flameMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: shared.uTime },
    vertexShader: `varying vec2 vUv; attribute float aSeed; varying float vSeed; void main(){ vUv = uv; vSeed = aSeed;
      vec4 mv = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); mv.xy += position.xy; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec2 vUv; varying float vSeed; uniform float uTime;
      float h(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
      float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
      void main(){ vec2 p = vUv - vec2(0.5, 0.0); float t = uTime * 2.6 + vSeed * 10.0;
        float turb = n(vec2(p.x * 6.0, vUv.y * 4.0 - t)) * 0.6 + n(vec2(p.x * 12.0, vUv.y * 9.0 - t * 1.7)) * 0.4;
        float w = (0.34 - vUv.y * 0.3) * (0.7 + turb * 0.6); float body = smoothstep(w, w * 0.3, abs(p.x + (turb - 0.5) * 0.18 * vUv.y));
        body *= smoothstep(1.0, 0.25, vUv.y + turb * 0.35) * smoothstep(0.0, 0.08, vUv.y);
        vec3 col = mix(vec3(1.0, 0.32, 0.05), vec3(1.0, 0.82, 0.45), smoothstep(0.2, 0.9, body)); gl_FragColor = vec4(col * body * 1.6, body); }` });
  for (const [i, fp] of fireSpots.entries()) {
    const f = new THREE.PointLight(0xff8a3a, 12, 22, 1.6); f.position.set(fp.x, fp.y + 0.8, fp.z); scene.add(f); fires.push(f);
    for (let k = 0; k < 3; k++) {
      const g = new THREE.PlaneGeometry(0.9 - k * 0.2, 1.5 - k * 0.3).translate(0, (1.5 - k * 0.3) / 2, 0);
      g.setAttribute('aSeed', new THREE.Float32BufferAttribute(new Array(4).fill(i * 3 + k * 0.37), 1));
      const fl = new THREE.Mesh(g, flameMat); fl.position.set(fp.x + (k - 1) * 0.12, fp.y + 0.02, fp.z); fl.frustumCulled = false; scene.add(fl);
    }
  }

  const band = makePeople(scene, fireSpots, 12);

  // What the peoples of Veyra invented themselves (World Clock): set up in the camp, largest first.
  const works: { obj: THREE.Object3D; word: string; said: string; need: string; verdict: string | null }[] = [];
  let world: World | null = null;
  loadWorld().then((w) => {
    world = w; if (!w) return;
    const place = w.places.find((p) => p.id === 'forest_flats') || w.places[0];
    const spots: Record<string, [number, number, number]> = { tower: [CAMP.x + 13, CAMP.z + 9, 1], roller: [CAMP.x + 3.5, CAMP.z + 2.5, 1.5], vessel: [CAMP.x - 2.5, CAMP.z + 3.2, 1.5] };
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
    fires.forEach((f, i) => {
      f.intensity = 10 + Math.sin(t * 9 + i * 3) * 2 + Math.sin(t * 23 + i) * 1.2;
      const u = ((ground.material as THREE.ShaderMaterial).uniforms.uFires.value as THREE.Vector4[])[i];
      u.set(f.position.x, f.position.y, f.position.z, f.intensity * 0.35);
    });
    band.update(dt);
    sky.position.copy(camera.position);
  }
  return { scene, update, sea, works, huts, band, shared, setFlood: (l: number) => { water.position.y = 0.1 + l; }, get world() { return world; }, SUN, RIVER };
}
