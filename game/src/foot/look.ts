/* A bare page to look at the baked pieces: walk_look.html?p=church,ground&cam=s,y,w,toS,toY,toW, &hour=10.5, &dusk = evening, &gone = the light without the bakery and the shut houses. Same frame as town.ts, with S0 = WC = Y = 0. */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { Baked } from './baked';
const q = new URLSearchParams(location.search), r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(+(q.get('fov') ?? 55), innerWidth / innerHeight, 0.05, 600);
r.setPixelRatio(+(q.get('dpr') ?? devicePixelRatio)); r.setSize(innerWidth, innerHeight); r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = +(q.get('ex') ?? 0.62); document.body.append(r.domElement);
const rad = Math.PI / 180, sun = new THREE.DirectionalLight(new THREE.Color(1, 0.87, 0.68), 9), dir = new THREE.Vector3(Math.cos(158 * rad) * Math.cos(33 * rad), Math.sin(33 * rad), -Math.sin(158 * rad) * Math.cos(33 * rad)); sun.position.copy(dir).multiplyScalar(80); scene.add(sun);
scene.background = new THREE.Color(0.62, 0.7, 0.85); { const e = new THREE.Scene(); e.background = new THREE.Color(0.7, 0.85, 1.1); scene.environment = new THREE.PMREMGenerator(r).fromScene(e).texture; }
const look = (a: number[]) => { cam.position.set(a[0], a[1], -a[2]); cam.lookAt(a[3], a[4], -a[5]); r.render(scene, cam); return { tris: r.info.render.triangles, calls: r.info.render.calls }; };
const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(r), b = new Baked(new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), kt, 'street/');
if (q.has('dusk')) { b.hour.sky.value.setRGB(0.22, 0.2, 0.3); b.hour.lamps.value = 1.1; b.hour.noon.value = 1; sun.intensity = 0; scene.background = new THREE.Color(0.12, 0.12, 0.2); scene.environmentIntensity = 0.12; }
void Promise.all((q.get('p') ?? 'church').split(',').map((n) => b.load(n).then(async (m) => { scene.add(m); if (n === 'church') { const h = b.hands(); h.set(+(q.get('hour') ?? 10)); scene.add(h.group); } if (q.has('gone') && ['far', 'back', 'ground', 'walls'].includes(n)) b.relight(n, await kt.loadAsync(`street/${n}_gone_light.ktx2`), (await (await fetch(`street/${n}_gone.json`)).json()).light); }))).then(() => { look((q.get('cam') ?? '58,2,0,76,5,0').split(',').map(Number)); Object.assign(window, { __look: look, __ready: true, THREE, scene }); });
