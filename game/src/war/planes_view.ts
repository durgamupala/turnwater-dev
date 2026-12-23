import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { hookAir } from '../next/cine';
import { END, TOP, type Line } from './planes_rules';
/* What is drawn for the planes of day 5 besides people and smoke: the line on the stones, and the plane that follows it. */
const L = END - TOP, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
/** the strip on the ground. It fills from the far end as the time runs out, so you see how long you have */
export class Strip {
  mesh: THREE.Mesh; u = { uA: { value: 0 }, uB: { value: 0 }, uW: { value: .8 }, uFill: { value: 0 }, uZ: { value: TOP }, uT: { value: 0 }, uC: { value: new THREE.Color() }, uK: { value: 1 }, uEnd: { value: 1 } }; private col = new THREE.Color(1, .05, .02);
  constructor(scene: THREE.Scene) {
    const g = new THREE.PlaneGeometry(1, 1, 1, 40), m = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -40, side: THREE.DoubleSide,
      vertexShader: `uniform float uA, uB, uW; varying vec2 q; varying float vz; void main(){ float s = uv.y; float x = mix(uA, uB, s) + position.x * 2.0 * (uW + .16); vz = ${TOP.toFixed(1)} + s * ${L.toFixed(1)}; q = vec2(position.x * 2.0 * (uW + .16), s); gl_Position = projectionMatrix * viewMatrix * vec4(x, .07, vz, 1.0); }`,
      fragmentShader: `uniform float uW, uFill, uZ, uT, uK, uEnd; uniform vec3 uC; varying vec2 q; varying float vz; void main(){ float d = abs(q.x), rim = smoothstep(uW - .13, uW - .03, d) * (1.0 - smoothstep(uW + .02, uW + .12, d)), in_ = 1.0 - smoothstep(uW - .02, uW + .03, d);
        float c = fract((vz - d * .7) / 2.2 - uT * .9), ch = smoothstep(.0, .08, c) * (1.0 - smoothstep(.34, .42, c)); float full = 1.0 - smoothstep(uFill - .01, uFill + .01, q.y), head = exp(-pow((q.y - uFill) * 55.0, 2.0)) * step(.001, uFill);
        float a = in_ * (.17 + .13 * ch + .30 * full) + rim * .95 + in_ * head * .5; a *= smoothstep(uZ - .5, uZ + 1.2, vz) * smoothstep(uEnd + .6, uEnd - .6, vz) * smoothstep(0.0, .06, q.y); gl_FragColor = vec4(uC * (1.0 + rim * .8 + head * 2.0), min(1.0, a) * uK); }` });
    this.mesh = new THREE.Mesh(g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 2; this.mesh.visible = false; scene.add(this.mesh); }
  show(l: Line, state: 'bad' | 'good' | 'none', held: boolean, t: number, dt: number, end: number | null) { const u = this.u; this.mesh.visible = true; u.uA.value = l.a; u.uB.value = l.b; u.uW.value = l.w; u.uFill.value = Math.max(0, Math.min(1, 1 - l.t / l.of)); u.uZ.value = l.t > 0 ? TOP - 5 : l.z; u.uT.value = t; u.uEnd.value = end ?? 99; const blink = state === 'bad' ? .75 + .25 * Math.sin(t * 13) : 1;
    this.col.lerp(state === 'good' ? GOLD : RED, Math.min(1, dt * 14)); u.uC.value.copy(this.col).multiplyScalar((held ? 1.5 : 1.1) * blink); u.uK.value = 1; }
  hide() { this.mesh.visible = false; }
}
const RED = new THREE.Color(2.1, .10, .05), GOLD = new THREE.Color(2.0, 1.0, .12);

export class Aeroplane {
  at = new THREE.Group(); private body: THREE.Object3D; private prop?: THREE.Object3D; private disc: THREE.Mesh;
  static async load() { const g = await new GLTFLoader().loadAsync('war/plane.glb'); g.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; m.castShadow = m.receiveShadow = true; const s = m.material as THREE.MeshStandardMaterial; hookAir(s); }); return g.scene; }
  constructor(src: THREE.Object3D, scene: THREE.Scene, size: number) {
    const b = this.body = src.clone(true), box = new THREE.Box3().setFromObject(b), c = box.getCenter(V()); b.position.sub(c); const h = new THREE.Group(); h.add(b); h.rotation.y = -Math.PI / 2; this.at.add(h); b.traverse((o) => { if (/^prop(eller|$)/.test(o.name)) this.prop = o; });
    // Dovrin's red kite on the upper wing, both sides, and the blur of the propeller
    h.updateMatrixWorld(true); const ray = new THREE.Raycaster(), span = (box.max.z - box.min.z) / 2, k = new THREE.BufferGeometry(); k.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 0, 0, -.62, 1.35, 0, 0, 0, 0, .62], 3)); k.setIndex([0, 2, 1, 0, 3, 2]); k.computeVertexNormals(); const red = new THREE.MeshStandardMaterial({ color: 0xa81810, roughness: .8, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2 }); hookAir(red); for (const s of [-1, 1]) { const m = new THREE.Mesh(k, red); const at = h.localToWorld(V(WING.x, 9, s * span * .62)); ray.set(at, V(0, -1, 0)); const hit = ray.intersectObject(b, true)[0]; m.position.set(WING.x, (hit ? h.worldToLocal(hit.point).y : 1) + .03, s * span * .62); m.scale.setScalar(.62); h.add(m); }
    this.disc = new THREE.Mesh(new THREE.CircleGeometry(1.25, 24), new THREE.MeshBasicMaterial({ color: new THREE.Color(.5, .46, .4), transparent: true, opacity: .22, side: THREE.DoubleSide, depthWrite: false })); this.disc.rotation.y = Math.PI / 2; this.disc.position.set(box.max.x - c.x - .1, WING.prop, 0); h.add(this.disc); this.at.scale.setScalar(size); this.at.visible = false; scene.add(this.at); }
  spin(dt: number) { if (this.prop) this.prop.rotation.x += dt * 41; }
}
/** where the kite lies along the wing's depth, and the height of the propeller, from the middle of the plane */ export const WING = { x: 1.6, prop: 0 };
