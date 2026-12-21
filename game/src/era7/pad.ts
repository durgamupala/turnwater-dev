import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Terrain } from '../world/terrain';

// Era VII launch complex, built game-side (no frozen pad models exist): a concrete apron, a launch table on four legs
// over a flame deflector, a lattice service tower with two swing arms (crew arm with its white room at capsule level),
// floodlight masts aimed at the vehicle, sodium road lamps out to the blockhouse and a far town on the horizon.
// Everything sits in the pad frame: origin = launcher axis on the ground, +z toward the blockhouse, +x to its right.
export const TABLE_TOP = 8.5;        // launch table deck top (m above the apron); the launcher's own base plate sits here
export const TOWER_X = -12.5;        // service tower centre (pad frame)

const box = (w: number, h: number, d: number, x: number, y: number, z: number, rx = 0, ry = 0, rz = 0) => {
  const g = new THREE.BoxGeometry(w, h, d); g.rotateX(rx); g.rotateY(ry); g.rotateZ(rz); g.translate(x, y, z); return g; };

/** world-planar concrete: the paving scan, tinted, in world metres (no per-face stretching on boxes of any size) */
function concrete(tex: THREE.Texture, tint: number, scale: number) {
  const m = new THREE.MeshStandardMaterial({ color: tint, roughness: 0.92, metalness: 0 });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.tCon = { value: tex }; sh.uniforms.uSc = { value: 1 / scale };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp; varying vec3 vWn;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWp = (modelMatrix * vec4(transformed, 1.0)).xyz; vWn = normalize(mat3(modelMatrix) * objectNormal);');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp; varying vec3 vWn; uniform sampler2D tCon; uniform float uSc;')
      .replace('#include <map_fragment>', `vec3 bw = pow(abs(vWn), vec3(4.0)); bw /= (bw.x + bw.y + bw.z);
        vec3 cc = texture2D(tCon, vWp.zy * uSc).rgb * bw.x + texture2D(tCon, vWp.xz * uSc).rgb * bw.y + texture2D(tCon, vWp.xy * uSc).rgb * bw.z;
        diffuseColor.rgb *= cc / 0.21;`);
  };
  m.customProgramCacheKey = () => 'e7con' + scale; return m;
}

export interface Pad {
  /** sky bounce added to the dark field round the pad (scene radiance) */
  fill: THREE.Color;
  group: THREE.Group; arms: THREE.Group[]; floods: THREE.SpotLight[]; glows: THREE.Mesh[]; beams: THREE.Mesh[];
  /** emissive scale: radiance per display unit (2^-EV) and the floods' on-level 0..1 */
  setLights(emit: number, on: number, t: number): void;
}

/** soft round glow (additive, camera-facing): the lamp heads, beacons and far lights; radiance set per frame */
export function glowMaterial(color: THREE.Color, soft = 2.2) {
  return new THREE.ShaderMaterial({ uniforms: { uC: { value: color.clone() }, uK: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv * 2.0 - 1.0; vec4 mv = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); float s = length(modelMatrix[0].xyz);
      mv.xy += position.xy * s; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform vec3 uC; uniform float uK; varying vec2 vUv; void main(){ float r2 = dot(vUv, vUv); if (r2 > 1.0) discard;
      float g = exp(-r2 * ${(soft * 4).toFixed(1)}) + 0.25 * exp(-r2 * ${soft.toFixed(1)}) * (1.0 - r2); gl_FragColor = vec4(uC * g * uK, 1.0); }` });
}
const quad = new THREE.PlaneGeometry(1, 1);

export function buildPad(terrain: Terrain, at: THREE.Vector3, yaw: number, tex: THREE.Texture): Pad {
  const groundU = { uL: { value: [] as THREE.Vector4[] }, uLC: { value: [] as THREE.Vector3[] }, uOn: { value: [1, 1] }, uK: { value: 1 }, uRoadX: { value: 0 }, uRoadW: { value: 0 }, uFill: { value: new THREE.Color(0.0, 0.0, 0.0) } };
  const group = new THREE.Group(); group.position.copy(at); group.rotation.y = yaw; group.updateMatrixWorld(true);
  const con = concrete(tex, 0x9a968e, 3.0), conDark = concrete(tex, 0x605c56, 3.0);
  // apron: a slab a little over the flattened ground, bevelled so its edge never floats or sinks into the relief
  const apron = new THREE.Mesh(new THREE.CylinderGeometry(78, 81, 1.2, 96, 1), con); apron.position.y = -0.1; apron.receiveShadow = true; group.add(apron);
  // scorched centre (dark disc just above the slab) under the table
  const scorch = new THREE.Mesh(new THREE.CircleGeometry(26, 48), new THREE.MeshStandardMaterial({ color: 0x1b1a18, roughness: 1, transparent: true, opacity: 0.75, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
  scorch.rotation.x = -Math.PI / 2; scorch.position.y = 0.505; scorch.receiveShadow = true; group.add(scorch);
  // launch table: four legs, a deck with a square hole over the flame deflector
  const T = TABLE_TOP, legs: THREE.BufferGeometry[] = [];
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) legs.push(box(2.6, T - 1.5, 2.6, sx * 6.4, 0.5 + (T - 1.5) / 2, sz * 6.4));
  legs.push(box(17, 1.5, 5.5, 0, T - 0.75, 5.75), box(17, 1.5, 5.5, 0, T - 0.75, -5.75), box(5.75, 1.5, 6, 5.625, T - 0.75, 0), box(5.75, 1.5, 6, -5.625, T - 0.75, 0));
  const table = new THREE.Mesh(mergeGeometries(legs), con); table.castShadow = table.receiveShadow = true; group.add(table);
  // flame deflector: a steel wedge under the hole that turns the exhaust out to both sides (+-x: across the view)
  const defl = new THREE.Mesh(mergeGeometries([box(9, 0.6, 7, -2.4, 2.0, 0, 0, 0, 0.62), box(9, 0.6, 7, 2.4, 2.0, 0, 0, 0, -0.62)]), new THREE.MeshStandardMaterial({ color: 0x2a2724, roughness: 0.55, metalness: 0.6 }));
  defl.castShadow = defl.receiveShadow = true; group.add(defl);

  // lattice service tower: 5 m square, 64 m, rust-red steel; X-braced bays every 3.5 m
  const H = 64, W = 5, bay = 3.5, tg: THREE.BufferGeometry[] = [];
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) tg.push(box(0.45, H, 0.45, TOWER_X + sx * W / 2, 0.5 + H / 2, sz * W / 2));
  const diag = Math.hypot(W, bay), ang = Math.atan2(bay, W);
  for (let y = 0.5; y < H; y += bay) {
    for (const sz of [-1, 1]) tg.push(box(W, 0.28, 0.28, TOWER_X, y, sz * W / 2));
    for (const sx of [-1, 1]) tg.push(box(0.28, 0.28, W, TOWER_X + sx * W / 2, y, 0));
    if (y + bay > H) break;
    for (const sz of [-1, 1]) for (const s of [-1, 1]) tg.push(box(diag, 0.16, 0.16, TOWER_X, y + bay / 2, sz * W / 2, 0, 0, s * ang));
    for (const sx of [-1, 1]) for (const s of [-1, 1]) tg.push(box(0.16, 0.16, diag, TOWER_X + sx * W / 2, y + bay / 2, 0, s * ang, 0, 0));
  }
  tg.push(box(W + 1.2, 0.5, W + 1.2, TOWER_X, H + 0.75, 0), box(0.35, 14, 0.35, TOWER_X, H + 8, 0));   // roof and lightning mast
  for (const y of [21, 45.5]) tg.push(box(W + 2.4, 0.3, W + 2.4, TOWER_X, y - 1.3, 0));   // work platforms at the arm levels
  const steel = new THREE.MeshStandardMaterial({ color: 0x6b1d12, roughness: 0.62, metalness: 0.35 });
  const tower = new THREE.Mesh(mergeGeometries(tg), steel); tower.castShadow = tower.receiveShadow = true; group.add(tower);
  // swing arms (pivot on the tower's rocket-side face): the lower umbilical arm and the crew access arm with its white room
  const arms: THREE.Group[] = [];
  for (const [y, room] of [[21, false], [45.5, true]] as [number, boolean][]) {
    const pv = new THREE.Group(); pv.position.set(TOWER_X + W / 2, y, -1.2); group.add(pv);
    const L = -TOWER_X - W / 2 - (room ? 2.0 : 2.3), ag: THREE.BufferGeometry[] = [];
    for (const sz of [0, 1.6]) for (const sy of [-0.6, 0.6]) ag.push(box(L, 0.22, 0.22, L / 2, sy, sz));
    for (let x = 0; x < L; x += 1.4) ag.push(box(0.16, 1.3, 0.16, x, 0, 0), box(0.16, 1.3, 0.16, x, 0, 1.6), box(0.16, 0.16, 1.6, x, -0.6, 0.8));
    const arm = new THREE.Mesh(mergeGeometries(ag), steel); arm.castShadow = true; pv.add(arm);
    if (room) { const wr = new THREE.Mesh(box(2.6, 2.9, 2.8, L - 0.6, 0.6, 0.8), new THREE.MeshStandardMaterial({ color: 0xd8d6d0, roughness: 0.6 })); wr.castShadow = true; pv.add(wr); }
    arms.push(pv);
  }
  // floodlight masts on the blockhouse side and one behind for a rim; each a lamp bank aimed at the vehicle
  const floods: THREE.SpotLight[] = [], glows: THREE.Mesh[] = [], beams: THREE.Mesh[] = [];
  const lampCol = new THREE.Color(1.0, 0.93, 0.82);
  const mastSpots: [number, number, number, boolean][] = [[-46, 58, 28, true], [52, 46, 28, false], [44, -58, 30, false], [-60, -30, 26, false]];
  const mg: THREE.BufferGeometry[] = [];
  const beamMat = new THREE.ShaderMaterial({ uniforms: { uK: { value: 0 }, uC: { value: lampCol } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    vertexShader: 'varying float vV; varying vec3 vN, vP; void main(){ vV = uv.y; vec4 mv = modelViewMatrix * vec4(position, 1.0); vP = mv.xyz; vN = normalize(normalMatrix * normal); gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform float uK; uniform vec3 uC; varying float vV; varying vec3 vN, vP; void main(){ float f = abs(dot(normalize(vN), normalize(-vP))); gl_FragColor = vec4(uC * uK * pow(f, 3.0) * pow(vV, 2.2) * smoothstep(1.0, 0.94, vV), 1.0); }' });
  for (const [x, z, h, shadow] of mastSpots) {
    const gy = 0;   // masts stand on the apron edge region (flattened ground)
    mg.push(box(0.5, h, 0.5, x, gy + h / 2, z), box(4.2, 0.25, 0.25, x, gy + h - 0.2, z));
    const head = new THREE.Vector3(x, gy + h + 0.9, z), aim = new THREE.Vector3(0, 26, 0);
    const bank = new THREE.Mesh(new THREE.BoxGeometry(4.2, 1.8, 0.5), new THREE.MeshStandardMaterial({ color: 0x1c1c1c, roughness: 0.5, metalness: 0.4, emissive: lampCol, emissiveIntensity: 0 }));
    bank.position.copy(head); group.add(bank);
    bank.quaternion.setFromRotationMatrix(new THREE.Matrix4().lookAt(head, aim, new THREE.Vector3(0, 1, 0)));   // -z (lamp face) toward the vehicle
    const sp = new THREE.SpotLight(lampCol, 0, 0, THREE.MathUtils.degToRad(17), 0.55, 2); sp.position.copy(head); sp.target.position.copy(aim);
    group.add(sp, sp.target); if (shadow) { sp.castShadow = true; sp.shadow.mapSize.set(1024, 1024); sp.shadow.bias = -0.0004; sp.shadow.normalBias = 0.05; sp.shadow.camera.near = 20; sp.shadow.camera.far = 160; }
    floods.push(sp);
    for (const dx of [-1.3, 0, 1.3]) for (const dy of [-0.45, 0.45]) { const gl = new THREE.Mesh(quad, glowMaterial(lampCol)); gl.position.set(dx, dy, -0.32); gl.scale.setScalar(2.4); gl.renderOrder = 6; bank.add(gl); glows.push(gl); }
    // a faint beam through the dusk haze from the bank toward the vehicle
    const len = head.distanceTo(aim) * 0.95, bg = new THREE.CylinderGeometry(1.2, 10, len, 24, 1, true); bg.translate(0, -len / 2, 0);
    const beam = new THREE.Mesh(bg, beamMat); beam.position.copy(head); beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), aim.clone().sub(head).normalize()); beam.renderOrder = 2; group.add(beam); beams.push(beam);
  }
  const masts = new THREE.Mesh(mergeGeometries(mg), new THREE.MeshStandardMaterial({ color: 0x55575a, roughness: 0.5, metalness: 0.7 })); masts.castShadow = true; group.add(masts);
  // red beacons on the tower and masts, warm work lamps up the tower
  const red = new THREE.Color(1, 0.08, 0.03), warm = new THREE.Color(1, 0.7, 0.4);
  const beacons: THREE.Mesh[] = [];
  for (const p of [[TOWER_X, H + 15.2, 0], [TOWER_X + 3, H + 1.2, 3], [TOWER_X - 3, H + 1.2, -3], ...mastSpots.map(([x, z, h]) => [x, h + 2.2, z])]) {
    const b = new THREE.Mesh(quad, glowMaterial(red)); b.position.set(p[0], p[1], p[2]); b.scale.setScalar(1.6); group.add(b); beacons.push(b); }
  const work: THREE.Mesh[] = [];
  for (let y = 7; y < H; y += 7) { const b = new THREE.Mesh(quad, glowMaterial(warm)); b.position.set(TOWER_X + W / 2 + 0.35, y + 1, (y % 14 ? 1 : -1) * 1.8); b.scale.setScalar(1.1); group.add(b); work.push(b); }
  for (const m of [...beacons, ...work, ...glows]) m.frustumCulled = false;

  // ---- light on the ground: the apron, the service road and the lamp pools (portrait shows a lot of foreground) ----
  // A grid draped on the levelled ground (above the apron slab inside its rim) that ADDS the light these lamps throw on
  // the ground: E = I cos / d^2 from each lamp, times a concrete / dirt albedo, in scene radiance units (the same units the
  // SpotLights use), so it meters with everything else. Pools fall off physically, with a soft shoulder under each head.
  // Also the service road itself (a concrete strip from the apron to the blockhouse) with its own lamps.
  const inv0 = new THREE.Matrix4().copy(group.matrixWorld).invert();
  const groundLocal = (lx: number, lz: number) => { const w = group.localToWorld(new THREE.Vector3(lx, 0, lz)); const gy = terrain.heightAt(w.x, w.z); return new THREE.Vector3(w.x, gy, w.z).applyMatrix4(inv0).y; };
  const lampsG: number[] = [], lampsCol: number[] = [];   // x, y, z, intensity (cd); colour 0 sodium, 1 white (switched with the floods)
  const roadX = -7, roadW = 7;
  { const rg: number[] = [], ri: number[] = []; const nz = 70, z0 = 76, z1 = 292;
    for (let j = 0; j <= nz; j++) { const z = z0 + (z1 - z0) * j / nz; for (const sx of [-1, 1]) { const x = roadX + sx * roadW / 2; rg.push(x, Math.max(groundLocal(x, z), groundLocal(x + sx * 2, z)) + 0.09, z); } }
    for (let j = 0; j < nz; j++) { const a = j * 2; ri.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(rg, 3)); g.setIndex(ri); g.computeVertexNormals();
    const road = new THREE.Mesh(g, conDark); road.receiveShadow = true; group.add(road); }
  const sodC = new THREE.Color(1, 0.55, 0.18), whiteC = new THREE.Color(1.0, 0.93, 0.82);
  const nearLamps: THREE.Mesh[] = []; const nPole: THREE.BufferGeometry[] = [];
  for (let z = 100; z < 215; z += 36) { const x = roadX - roadW / 2 - 1.2, gy = groundLocal(x, z);
    nPole.push(box(0.2, 8, 0.2, x, gy + 4, z), box(1.8, 0.16, 0.26, x + 0.8, gy + 8, z));
    const l = new THREE.Mesh(quad, glowMaterial(sodC)); l.position.set(x + 1.6, gy + 7.8, z); l.scale.setScalar(1.3); l.renderOrder = 6; l.frustumCulled = false; group.add(l); nearLamps.push(l);
    lampsG.push(x + 1.6, gy + 7.8, z, 700); lampsCol.push(0); }
  // low floods on the apron rim, aimed up at the vehicle; their spill pools the slab in front of it
  const rimLamps: THREE.Mesh[] = [];
  for (const [x, z] of [[-17, 62], [19, 60], [-58, 8], [60, 0]]) { const y = 0.5; const head = new THREE.Vector3(x, y + 1.0, z);
    const b = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.0, 0.6), new THREE.MeshStandardMaterial({ color: 0x232323, roughness: 0.6, metalness: 0.4 })); b.position.copy(head); b.lookAt(group.localToWorld(new THREE.Vector3(0, 30, 0))); b.rotateY(Math.PI); group.add(b);
    nPole.push(box(0.5, 0.5, 0.5, x, y + 0.25, z));
    const gl = new THREE.Mesh(quad, glowMaterial(whiteC)); gl.position.copy(head).add(new THREE.Vector3(-x, 30 - y, -z).normalize().multiplyScalar(0.45)); gl.scale.setScalar(1.6); gl.renderOrder = 6; gl.frustumCulled = false; group.add(gl); rimLamps.push(gl);
    lampsG.push(head.x, head.y + 0.6, head.z, 700); lampsCol.push(1); }
  // the tall masts' banks spill onto the ground around their feet, and the old road lamps out to the left
  for (const [x, z, h] of mastSpots) { lampsG.push(x, h + 0.9, z, 2600); lampsCol.push(1); }
  for (let s2 = 60; s2 < 175; s2 += 28) { lampsG.push(-30 + 1.4, groundLocal(-30, s2) + 8.8, s2, 900); lampsCol.push(0); }
  { const NL = lampsG.length / 4; const gp: number[] = [], gi: number[] = []; const X0 = -95, X1 = 95, Z0 = -95, Z1 = 300, nx = 48, nz = 100;
    for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const x = X0 + (X1 - X0) * i / nx, z = Z0 + (Z1 - Z0) * j / nz; const r = Math.hypot(x, z);
      let y = groundLocal(x, z) + 0.14; if (r < 81.5) y = Math.max(y, 0.62); const onRoad = Math.abs(x - roadX) < roadW / 2 + 0.5 && z > 74; if (onRoad) y = Math.max(y, groundLocal(x, z) + 0.2);
      gp.push(x, y, z); }
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i; gi.push(a, a + nx + 1, a + 1, a + 1, a + nx + 1, a + nx + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(gp, 3)); g.setIndex(gi);
    const L: THREE.Vector4[] = [], C: THREE.Vector3[] = [];
    for (let i = 0; i < NL; i++) { L.push(new THREE.Vector4(lampsG[i * 4], lampsG[i * 4 + 1], lampsG[i * 4 + 2], lampsG[i * 4 + 3])); const c = lampsCol[i] ? whiteC : sodC; C.push(new THREE.Vector3(c.r, c.g, c.b)); }
    groundU.uL.value = L; groundU.uLC.value = C;
    const gm = new THREE.ShaderMaterial({ uniforms: groundU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
      defines: { NL },
      vertexShader: 'varying vec3 vP; varying float vR; void main(){ vP = position; vR = length(position.xz); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform vec4 uL[NL]; uniform vec3 uLC[NL]; uniform float uOn[2]; uniform float uK; uniform float uRoadX, uRoadW; uniform vec3 uFill; varying vec3 vP; varying float vR;
        void main(){ vec3 E = vec3(0.0);
          for (int i = 0; i < NL; i++) { vec3 d = uL[i].xyz - vP; float d2 = dot(d, d); float c = d.y / sqrt(d2);
            float on = uLC[i].b > 0.5 ? uOn[1] : uOn[0]; E += uLC[i] * uL[i].w * on * c / (d2 + 9.0); }
          float alb = vR < 81.0 ? 0.26 : 0.12; if (abs(vP.x - uRoadX) < uRoadW * 0.5 && vP.z > 74.0) alb = 0.22;
          vec3 col = (E * alb / 3.14159 + uFill * smoothstep(80.0, 120.0, vR)) * uK;   // + a little sky bounce on the dark field
          // the edge of the grid fades out so it never shows as a shape
          float edge = smoothstep(95.0, 80.0, abs(vP.x)) * smoothstep(-95.0, -80.0, vP.z) * smoothstep(300.0, 285.0, vP.z);
          gl_FragColor = vec4(col * edge, 1.0); }` });
    groundU.uRoadX.value = roadX; groundU.uRoadW.value = roadW;
    const gmesh = new THREE.Mesh(g, gm); gmesh.renderOrder = 1; gmesh.frustumCulled = false; group.add(gmesh); }
  if (nPole.length) { const np = new THREE.Mesh(mergeGeometries(nPole), new THREE.MeshStandardMaterial({ color: 0x3a3b3d, roughness: 0.6, metalness: 0.6 })); np.castShadow = true; group.add(np); }

  // sodium lamps along the service road to the blockhouse, and a town on the far shore (lights only, kilometres off)
  const far = new THREE.Group(); const sod = new THREE.Color(1, 0.55, 0.18); const roadLamps: THREE.Mesh[] = [];
  const poleG: THREE.BufferGeometry[] = []; const inv = new THREE.Matrix4().copy(group.matrixWorld).invert();
  for (let s = 60; s < 175; s += 28) { const lx = -30, lz = s; const w = group.localToWorld(new THREE.Vector3(lx, 0, lz)); const gy = terrain.heightAt(w.x, w.z);
    const base = new THREE.Vector3(w.x, gy - 0.3, w.z).applyMatrix4(inv); poleG.push(box(0.22, 9, 0.22, base.x, base.y + 4.5, base.z), box(1.6, 0.18, 0.3, base.x + 0.7, base.y + 9, base.z));
    const l = new THREE.Mesh(quad, glowMaterial(sod)); l.position.set(base.x + 1.4, base.y + 8.8, base.z); l.scale.setScalar(1.5); l.renderOrder = 6; l.frustumCulled = false; group.add(l); roadLamps.push(l); }
  const poles = new THREE.Mesh(mergeGeometries(poleG), new THREE.MeshStandardMaterial({ color: 0x3a3b3d, roughness: 0.6, metalness: 0.6 })); group.add(poles);
  // town lights: scattered warm points 2.5-4 km beyond the pad, on the land (heights from the region where inside it)
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const tp: number[] = [], tc: number[] = [];
  for (let i = 0; i < 900; i++) { const a = (rnd() - 0.5) * 1.1, r = 2600 + rnd() * 1800 * (0.4 + rnd());
    const lx = Math.sin(a) * r, lz = -Math.cos(a) * r; const w = group.localToWorld(new THREE.Vector3(lx, 0, lz)); const inside = Math.abs(w.x) < 1990 && Math.abs(w.z) < 1990;
    const y = inside ? terrain.heightAt(w.x, w.z) + 4 : 40 + rnd() * 30; tp.push(w.x, y, w.z); const k = 0.6 + rnd() * 0.8; const c = rnd() < 0.7 ? sod : warm; tc.push(c.r * k, c.g * k, c.b * k); }
  const tg2 = new THREE.BufferGeometry(); tg2.setAttribute('position', new THREE.Float32BufferAttribute(tp, 3)); tg2.setAttribute('color', new THREE.Float32BufferAttribute(tc, 3));
  const townMat = new THREE.ShaderMaterial({ uniforms: { uK: { value: 1 }, uPx: { value: 2 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true, fog: false,
    vertexShader: 'varying vec3 vC; uniform float uPx; void main(){ vC = color; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = uPx; }',
    fragmentShader: 'uniform float uK; varying vec3 vC; void main(){ vec2 d = gl_PointCoord * 2.0 - 1.0; float r = dot(d, d); if (r > 1.0) discard; gl_FragColor = vec4(vC * uK * exp(-r * 3.0), 1.0); }' });
  const town = new THREE.Points(tg2, townMat); town.frustumCulled = false; far.add(town);

  return { fill: groundU.uFill.value, group: Object.assign(group, { userData: { far } }), arms, floods, glows, beams,
    setLights(emit, on, t) {
      for (const sp of floods) sp.intensity = 20000 * on;
      for (const g of glows) (g.material as THREE.ShaderMaterial).uniforms.uK.value = 26 * emit * on;
      beamMat.uniforms.uK.value = 0.035 * emit * on;
      const blink = (Math.sin(t * Math.PI * 1.2) > 0 ? 1 : 0.12);
      for (const b of beacons) (b.material as THREE.ShaderMaterial).uniforms.uK.value = 9 * emit * blink;
      for (const b of work) (b.material as THREE.ShaderMaterial).uniforms.uK.value = 7 * emit;
      for (const b of roadLamps) (b.material as THREE.ShaderMaterial).uniforms.uK.value = 10 * emit;
      for (const b of nearLamps) (b.material as THREE.ShaderMaterial).uniforms.uK.value = 10 * emit;
      for (const b of rimLamps) (b.material as THREE.ShaderMaterial).uniforms.uK.value = 22 * emit * on;
      groundU.uOn.value[0] = 1; groundU.uOn.value[1] = on;
      townMat.uniforms.uK.value = 3.0 * emit; townMat.uniforms.uPx.value = Math.max(1.5, devicePixelRatio * 1.4);
    } };
}

/** flatten the region heights (the Terrain's own grid, before any chunk is built) to a level disc with a soft rim */
export function flatten(t: Terrain, cx: number, cz: number, r0: number, r1: number, level: number) {
  const res = t.info.res, c = t.info.cell_m;
  const i0 = Math.max(0, Math.floor((cx - r1 + t.half) / c)), i1 = Math.min(res - 1, Math.ceil((cx + r1 + t.half) / c));
  const j0 = Math.max(0, Math.floor((cz - r1 + t.half) / c)), j1 = Math.min(res - 1, Math.ceil((cz + r1 + t.half) / c));
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
    const d = Math.hypot(i * c - t.half - cx, j * c - t.half - cz); if (d > r1) continue;
    const k = d <= r0 ? 1 : 1 - THREE.MathUtils.smoothstep(d, r0, r1); const idx = j * res + i; t.h[idx] += (level - t.h[idx]) * k; }
}
