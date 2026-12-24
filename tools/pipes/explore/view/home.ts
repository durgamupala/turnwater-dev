import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
/* the player's kitchen pieces side by side, new (front row names as given) in plain window light */
(async () => {
  const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setPixelRatio(devicePixelRatio); r.setSize(innerWidth, innerHeight); document.body.append(r.domElement); r.toneMapping = THREE.ACESFilmicToneMapping; r.shadowMap.enabled = true;
  const s = new THREE.Scene(), cam = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, .05, 50); s.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture; s.environmentIntensity = .45; s.background = new THREE.Color(.35, .33, .3);
  const sun = new THREE.DirectionalLight(0xffe4c0, 3); sun.position.set(-3, 4, 5); sun.castShadow = true; sun.shadow.mapSize.setScalar(2048); sun.shadow.normalBias = .01; const k = sun.shadow.camera; k.left = k.bottom = -4; k.right = k.top = 4; s.add(sun);
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(20, 20), new THREE.MeshStandardMaterial({ color: 0x8a7258, roughness: .9 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; s.add(fl);
  const N: Record<string, THREE.Object3D> = {}; const L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder); for (const [f, x, y, z] of [['kitchen_dresser', -1.6, 0, 0], ['sink_unit', 0, 0, 0], ['dining_table', 1.6, 0, .2], ['stove_pan', 1.6, .75, .1]] as const) { const g = (await L.loadAsync('hsm/' + f + '.glb')).scene; g.position.set(x, y, z); g.traverse((o) => { N[o.name] = o; const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = !/glass/.test(m.name); m.receiveShadow = true; } }); s.add(g); }
  if (N.sink_unit_water) N.sink_unit_water.visible = false;
  (window as any).shot = (v: number[], o: any = {}) => { for (const n of ['kitchen_dresser_door_l', 'sink_unit_door_left', 'kitchen_dresser_drawer1']) { const d = N[n], t = JSON.parse(d.userData.tw); d.userData.p ??= d.position.clone(); if (t.joint === 'hinge') d.rotation.y = o.open ? t.open_deg * Math.PI / 180 : 0; else d.position.z = d.userData.p.z + (o.open ? .2 : 0); } cam.position.set(v[0], v[1], v[2]); cam.lookAt(v[3], v[4], v[5]); cam.fov = v[6] ?? 45; cam.updateProjectionMatrix(); r.render(s, cam); return { calls: r.info.render.calls, tris: r.info.render.triangles }; }; (window as any).names = Object.keys(N); (window as any).ready = 1;
})().catch((e) => { (window as any).ready = String(e.stack || e); });
