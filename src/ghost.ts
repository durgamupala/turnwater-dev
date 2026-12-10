import * as THREE from 'three';
import { groundHeight } from './terrain';

// Chapter 1, Root. Echo across 9,000 years: the ghost of Highward, the sky-city these people's descendants will build,
// standing over the empty stone-age valley. Light-roots run from it down into the valley, to the first things everything
// else grew from (the fire, the shelter). When a root is cut, every tower that grew from it un-builds, top first.

const GHOST_VS = /* glsl */ `
varying vec3 vN; varying vec3 vW; varying float vH;
attribute float aRoot; varying float vRoot; uniform float uBase;
void main(){ vRoot = aRoot; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vH = w.y - uBase; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`;
const GHOST_FS = /* glsl */ `
varying vec3 vN; varying vec3 vW; varying float vH; varying float vRoot;
uniform float uA, uT, uGain, uCutFire, uCutShelter, uCutOther;
void main(){
  vec3 V = normalize(cameraPosition - vW);
  float rim = pow(1.0 - abs(dot(normalize(vN), V)), 2.2);
  // each tower belongs to a root (0 other, 1 fire, 2 shelter); a cut root un-builds its towers from the top down
  float cut = vRoot < 0.5 ? uCutOther : vRoot < 1.5 ? uCutFire : uCutShelter;
  float top = 330.0 * (1.0 - cut);
  if (vH > top) discard;
  float edge = smoothstep(top - 6.0, top, vH) * step(0.001, cut);
  float lines = step(0.92, fract(vH * 0.35)) * 0.5 + step(0.96, fract(vW.x * 0.25 + vW.z * 0.25)) * 0.3;
  float flick = 0.85 + 0.15 * sin(uT * 23.0 + vH * 0.7);
  vec3 c = mix(vec3(0.35, 0.85, 1.0), vec3(1.0, 0.78, 0.4), smoothstep(40.0, 200.0, vH));
  float a = (0.05 + rim * 0.7 + lines * 0.35) * flick * uA;
  c = mix(c, vec3(1.0, 0.35, 0.25), edge); a += edge * 0.5 * uA;
  a *= smoothstep(20.0, 60.0, distance(cameraPosition, vW)); // fade what is close to the lens: it is a vision, not a wall
  gl_FragColor = vec4(c * (0.6 + rim) * uGain, a); // HDR: it outshines the dimmed day
}`;

export function makeGhostCity(scene: THREE.Scene, centre: THREE.Vector3, fire: THREE.Vector3, shelter: THREE.Vector3) {
  const g = new THREE.Group(); scene.add(g); g.visible = false;
  const u = { uA: { value: 0 }, uT: { value: 0 }, uGain: { value: 3.5 }, uCutFire: { value: 0 }, uCutShelter: { value: 0 }, uCutOther: { value: 0 }, uBase: { value: centre.y } };
  const mat = new THREE.ShaderMaterial({ uniforms: u, vertexShader: GHOST_VS, fragmentShader: GHOST_FS, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const parts: THREE.BufferGeometry[] = [];
  const rnd = (() => { let a = 9000; return () => { a = (a * 1664525 + 1013904223) >>> 0; return a / 4294967296; }; })();
  const add = (geo: THREE.BufferGeometry, m: THREE.Matrix4, root: number) => { geo.applyMatrix4(m); const n = geo.attributes.position.count; geo.setAttribute('aRoot', new THREE.BufferAttribute(new Float32Array(n).fill(root), 1)); parts.push(geo.toNonIndexed()); };
  // towers: tapering spires in rings round the centre, taller toward the middle; west half grew from fire, east from shelter
  for (let i = 0; i < 46; i++) {
    const a = rnd() * Math.PI * 2, r = 6 + Math.pow(rnd(), 0.7) * 85; const x = centre.x + Math.cos(a) * r, z = centre.z + Math.sin(a) * r * 0.8;
    const h = 50 + (1 - r / 95) * 240 * (0.5 + rnd() * 0.6), w = 1.4 + rnd() * 2.8;
    const root = x < centre.x - 8 ? 1 : x > centre.x + 8 ? 2 : 0;
    const base = groundHeight(x, z) + 18 + rnd() * 30; // the city floats: Highward never touched the ground
    const sides = rnd() < 0.5 ? 6 : 4;
    add(new THREE.CylinderGeometry(w * 0.35, w, h, sides, 8, false), new THREE.Matrix4().makeTranslation(x, base + h / 2, z), root);
    if (rnd() < 0.6) add(new THREE.CylinderGeometry(w * 2.2, w * 2.4, 1.2, 24, 1), new THREE.Matrix4().makeTranslation(x, base + h * (0.35 + rnd() * 0.4), z), root); // ring decks
    add(new THREE.ConeGeometry(w * 1.6, 10, sides), new THREE.Matrix4().makeRotationX(Math.PI).setPosition(x, base - 5, z), root); // the inverted root-cone each floating spire hangs from
  }
  const merged = mergeGeos(parts); const city = new THREE.Mesh(merged, mat); city.frustumCulled = false; g.add(city);
  // the roots: light running from the city's belly down into the valley, to the fire and to the shelter
  const rootMat = (col: number) => new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(3), transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
  const mkRoot = (to: THREE.Vector3, col: number) => {
    const from = new THREE.Vector3(centre.x + (to.x - centre.x) * 0.4, centre.y + 60, centre.z + (to.z - centre.z) * 0.4);
    const mid = from.clone().lerp(to, 0.5).add(new THREE.Vector3(0, -8, 0));
    const curve = new THREE.CatmullRomCurve3([from, mid, to.clone().add(new THREE.Vector3(0, 0.3, 0))]);
    const m = new THREE.Mesh(new THREE.TubeGeometry(curve, 64, 0.55, 8, false), rootMat(col)); g.add(m);
    const halo = new THREE.Mesh(new THREE.TubeGeometry(curve, 64, 2.2, 8, false), rootMat(col)); g.add(halo);
    return { m, halo, to: to.clone(), cut: 0 };
  };
  const roots = { fire: mkRoot(fire, 0xffb35a), shelter: mkRoot(shelter, 0x7fe6ff) };
  function update(dt: number, reveal: number) {
    u.uT.value += dt; u.uA.value = reveal; g.visible = reveal > 0.01;
    for (const [k, r] of Object.entries(roots)) {
      const cut = k === 'fire' ? u.uCutFire.value : u.uCutShelter.value;
      const pulse = 0.6 + 0.4 * Math.sin(u.uT.value * 4 + (k === 'fire' ? 0 : 2));
      (r.m.material as THREE.MeshBasicMaterial).opacity = reveal * (1 - cut) * 0.95; (r.halo.material as THREE.MeshBasicMaterial).opacity = reveal * (1 - cut) * 0.3 * pulse;
    }
  }
  return { g, u, update, roots };
}

function mergeGeos(list: THREE.BufferGeometry[]) {
  let n = 0; for (const g of list) n += g.attributes.position.count;
  const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), root = new Float32Array(n); let o = 0;
  for (const g of list) { if (!g.attributes.normal) g.computeVertexNormals(); const c = g.attributes.position.count; pos.set(g.attributes.position.array as Float32Array, o * 3); nor.set(g.attributes.normal.array as Float32Array, o * 3); root.set(g.attributes.aRoot.array as Float32Array, o); o += c; }
  const out = new THREE.BufferGeometry(); out.setAttribute('position', new THREE.BufferAttribute(pos, 3)); out.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); out.setAttribute('aRoot', new THREE.BufferAttribute(root, 1)); return out;
}
export type GhostCity = ReturnType<typeof makeGhostCity>;
