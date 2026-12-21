import * as THREE from 'three';

// The booster's break-up at altitude, game-side:
//  - flash: a blinding yellow-white core (camera-facing card) that swells for a few frames and collapses in ~0.5 s
//  - the fireball: a RAY-MARCHED volume (not cards): a few overlapping lobes strung along the broken vehicle's axis,
//    eroded by domain-warped turbulent noise with a sharp density edge, so it has crisp, torn billows rather than a soft
//    blob. Each sample carries a temperature (hot at the heart, cooling with time and toward the rim) mapped through a
//    blackbody-ish ramp (white-yellow > orange > deep red > soot); where it is cool the gas is dark soot lit only by the
//    dusk sky from above and by the fire inside it. The volume expands fast, then slowly, and rises (hot gas, thin air).
//  - debris: the caller hands in chunks cut from the booster mesh; they tumble outward and fall on ballistic arcs,
//    burning for a while (an additive fire card) and drawing smoke streamers behind them (the caller's Smoke system).
// One 3D noise texture (48^3, tileable gradient noise, 4 octaves in RGBA) is built once on construction (~40 ms).

function noise3D(N = 48): THREE.Data3DTexture {
  let seed = 9; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const grads: number[][] = []; for (let i = 0; i < 256; i++) { const z = rnd() * 2 - 1, a = rnd() * Math.PI * 2, r = Math.sqrt(1 - z * z); grads.push([r * Math.cos(a), r * Math.sin(a), z]); }
  const perm: number[] = []; for (let i = 0; i < 256; i++) perm.push(i); for (let i = 255; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [perm[i], perm[j]] = [perm[j], perm[i]]; }
  const hsh = (x: number, y: number, z: number) => perm[(perm[(perm[x & 255] + y) & 255] + z) & 255];
  const fade = (t: number) => t * t * t * (t * (t * 6 - 15) + 10);
  // gradient noise tiling with period P (lattice cells per texture edge)
  const gn = (x: number, y: number, z: number, P: number) => {
    const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z), xf = x - xi, yf = y - yi, zf = z - zi; let out = 0;
    const u = fade(xf), v = fade(yf), w = fade(zf);
    for (let c = 0; c < 8; c++) { const dx = c & 1, dy = (c >> 1) & 1, dz = (c >> 2) & 1;
      const g = grads[hsh(((xi + dx) % P + P) % P, ((yi + dy) % P + P) % P, ((zi + dz) % P + P) % P)];
      const d = g[0] * (xf - dx) + g[1] * (yf - dy) + g[2] * (zf - dz);
      out += d * (dx ? u : 1 - u) * (dy ? v : 1 - v) * (dz ? w : 1 - w); }
    return out; };
  const data = new Uint8Array(N * N * N * 4); const per = [3, 6, 12, 24];
  for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const i = ((z * N + y) * N + x) * 4;
    for (let c = 0; c < 4; c++) { const P = per[c], s = P / N; let n = gn(x * s, y * s, z * s, P);
      if (c === 3) n = 0.5 - Math.abs(n) * 1.6;   // ridged: thin torn filaments
      data[i + c] = Math.max(0, Math.min(255, Math.round((n * 0.9 + 0.5) * 255))); }
  }
  const t = new THREE.Data3DTexture(data, N, N, N); t.format = THREE.RGBAFormat; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping;
  t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}

const VS = /* glsl */ `varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const FS = /* glsl */ `precision highp float; precision highp sampler3D;
uniform sampler3D tN; uniform vec3 uC; uniform float uR, uT, uHeat, uDens, uEmit, uSteps; uniform vec3 uAmb, uSun; uniform vec4 uLobe[5]; uniform vec3 uSeed;
varying vec3 vW;
vec3 ramp(float k){   // temperature 0..1.3 -> emitted colour (relative), a blackbody-like path through deep red to white-yellow
  vec3 c = mix(vec3(0.0), vec3(0.42, 0.05, 0.01), smoothstep(0.18, 0.38, k));
  c = mix(c, vec3(1.0, 0.3, 0.04), smoothstep(0.36, 0.6, k));
  c = mix(c, vec3(1.0, 0.68, 0.22), smoothstep(0.58, 0.85, k));
  c = mix(c, vec3(1.0, 0.84, 0.52), smoothstep(0.85, 1.25, k));
  return c * (0.2 + 1.5 * k * k * k); }
float shape(vec3 p){ float s = -9.0; for (int k = 0; k < 5; k++) s = max(s, 1.0 - length(p - uLobe[k].xyz) / uLobe[k].w); return s; }
void main(){
  vec3 ro = cameraPosition, rd = normalize(vW - ro); vec3 oc = ro - uC; float b = dot(oc, rd), c = dot(oc, oc) - uR * uR, h = b * b - c;
  if (h <= 0.0) discard; h = sqrt(h); float t0 = max(-b - h, 0.0), t1 = -b + h; if (t1 <= t0) discard;
  float n = uSteps, dt = (t1 - t0) / n; float jit = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
  float tt = t0 + dt * jit; vec3 col = vec3(0.0); float T = 1.0; float dtn = dt / uR;
  for (int i = 0; i < 48; i++) { if (float(i) >= n || T < 0.02) break;
    vec3 p = (ro + rd * tt - uC) / uR; tt += dt;
    float s = shape(p); if (s < -0.4) continue;
    vec3 q = p * 0.55 + uSeed + vec3(0.0, -uT * 0.035, 0.0);
    vec3 w = texture(tN, q * 0.7).rgb - 0.5;                                  // domain warp: torn, folded billows
    vec4 nz = texture(tN, q + w * 0.25);
    vec4 nz2 = texture(tN, q * 2.3 + w * 0.35 + 0.37);
    float fb = nz.r * 0.46 + nz.g * 0.32 + nz2.g * 0.14 + nz2.b * 0.08;
    float f = s + (fb - 0.5) * 1.25 + (nz.a - 0.5) * 0.1;
    float d = smoothstep(0.0, 0.07, f);                                        // a sharp edge on the volume
    if (d <= 0.0) continue;
    // billow shading: is there more gas just toward the sky / outward from here? (one extra fetch) -> self-shadowed undersides
    float up = texture(tN, q + w * 0.25 + vec3(0.0, 0.045, 0.0) + normalize(p) * 0.03).r;
    float lit = clamp(0.55 + (nz.r - up) * 7.0, 0.0, 1.0);
    float sig = d * uDens * (0.55 + 0.9 * fb);
    float a = 1.0 - exp(-sig * dtn * 9.0);
    // hot through most of the gas at first (the surface burns too); soot appears in torn patches where the noise is low,
    // and spreads inward from the rim as it cools
    // creases between the lumps (zero-crossings of the mid octave) run cooler: dark sooty seams outlining bright billows
    float crease = smoothstep(0.02, 0.16, abs(nz.g - 0.5));
    float temp = clamp(0.4 + f * 0.9 + (nz2.a - 0.5) * 1.1 + (fb - 0.5) * 1.8, 0.0, 1.4) * uHeat * (0.62 + 0.38 * crease);
    vec3 em = ramp(temp) * uEmit * (0.55 + 0.9 * lit);
    // soot: lit by the dusk sky from above, by the fire under it (warm), darker deep inside
    float glow = clamp(s * 1.4, 0.0, 1.0) * uHeat;
    vec3 soot = vec3(0.075, 0.066, 0.058) * (uAmb * (0.25 + 1.1 * lit) * (0.75 + 0.5 * clamp(p.y + 0.5, 0.0, 1.0)) + uSun * glow * glow);
    col += T * a * (soot + em); T *= 1.0 - a; }
  float A = 1.0 - T; if (A < 0.003) discard;
  gl_FragColor = vec4(col, A); }`;

export interface Chunk { mesh: THREE.Object3D; v: THREE.Vector3; w: THREE.Vector3; burn: number; trail: number; acc: number; last: THREE.Vector3 }

export class Fireball {
  group = new THREE.Group(); t = -1; private vol: THREE.Mesh; private u: Record<string, THREE.IUniform>; private flash: THREE.Mesh; private flashU: Record<string, THREE.IUniform>;
  private fires: THREE.Mesh[] = []; private fireU: Record<string, THREE.IUniform>[] = [];
  /** ray-march samples across the bound: fewer on big drawing buffers (the volume is dense, most rays stop early anyway) */
  steps = 36;
  centre = new THREE.Vector3(); private drift = new THREE.Vector3(); chunks: Chunk[] = []; radius = 0;
  constructor(chunkMeshes: THREE.Object3D[]) {
    this.u = { tN: { value: noise3D() }, uC: { value: new THREE.Vector3() }, uR: { value: 1 }, uT: { value: 0 }, uHeat: { value: 1 }, uDens: { value: 1 }, uEmit: { value: 1 }, uSteps: { value: 40 },
      uAmb: { value: new THREE.Color(0.3, 0.3, 0.4) }, uSun: { value: new THREE.Color(1, 0.45, 0.15) }, uLobe: { value: Array.from({ length: 5 }, () => new THREE.Vector4(0, 0, 0, 0.5)) }, uSeed: { value: new THREE.Vector3(0.3, 0.1, 0.7) } };
    const m = new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: VS, fragmentShader: FS, transparent: true, depthWrite: false, premultipliedAlpha: true,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, side: THREE.BackSide, fog: false });
    // back faces of the bound: the march starts at the camera or the near side, so it also works from inside
    this.vol = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 3), m); this.vol.frustumCulled = false; this.vol.renderOrder = 4; this.group.add(this.vol);
    const card = (k: number) => { const u = { uC: { value: new THREE.Color(1, 0.9, 0.7) }, uK: { value: 0 }, uS: { value: k } };
      const mm = new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, depthTest: true, blending: THREE.AdditiveBlending, fog: false,
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv * 2.0 - 1.0; vec4 mv = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); mv.xy += position.xy * length(modelMatrix[0].xyz); gl_Position = projectionMatrix * mv; }',
        fragmentShader: 'uniform vec3 uC; uniform float uK, uS; varying vec2 vUv; void main(){ float r2 = dot(vUv, vUv); if (r2 > 1.0) discard; gl_FragColor = vec4(uC * uK * (exp(-r2 * uS) + 0.06 * exp(-r2 * 2.5) * (1.0 - r2)), 1.0); }' });
      const c = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mm); c.frustumCulled = false; c.renderOrder = 6; return { c, u }; };
    const f = card(10); this.flash = f.c; this.flashU = f.u; this.group.add(this.flash);
    for (const cm of chunkMeshes) { const fc = card(7); fc.u.uC.value.setRGB(1, 0.55, 0.18); this.group.add(fc.c); this.fires.push(fc.c); this.fireU.push(fc.u);
      this.chunks.push({ mesh: cm, v: new THREE.Vector3(), w: new THREE.Vector3(), burn: 0, trail: 0, acc: 0, last: new THREE.Vector3() }); cm.visible = false; }
    this.group.visible = false;
  }
  /** at: break-up centre, axis: the vehicle's long axis, vel: its velocity (the debris carries part of it) */
  start(at: THREE.Vector3, axis: THREE.Vector3, vel: THREE.Vector3) {
    this.t = 0; this.centre.copy(at); this.drift.copy(vel).multiplyScalar(0.5); this.group.visible = true;
    // lobes along the axis (normalised units of the bound radius)
    const L = this.u.uLobe.value as THREE.Vector4[]; const side = new THREE.Vector3().crossVectors(axis, new THREE.Vector3(0.3, 0.1, 0.9)).normalize();
    const lob: [number, number, number][] = [[0, 0, 0.5], [0.3, 0.12, 0.38], [-0.28, -0.1, 0.4], [0.12, -0.25, 0.33], [-0.1, 0.28, 0.3]];
    lob.forEach(([a, sd, r], k) => { const p = axis.clone().multiplyScalar(a).addScaledVector(side, sd); L[k].set(p.x, p.y, p.z, r); });
    for (const c of this.chunks) { c.mesh.visible = true; c.burn = 1.5 + Math.random() * 3; c.trail = 4 + Math.random() * 3; c.acc = 0; }
  }
  /** emitS: scene radiance per display unit; ambient: sky irradiance (scene units); trail(p, v, heat, size) draws a smoke puff */
  update(dt: number, cam: THREE.Camera, emitS: number, ambient: THREE.Color, trail: (p: THREE.Vector3, v: THREE.Vector3, heat: number, size: number) => void) {
    if (this.t < 0) return; this.t += dt; const t = this.t;
    // the gas co-moves with the vehicle's remains, slows in the air, and rises
    this.drift.multiplyScalar(Math.exp(-dt * 0.9)); this.centre.addScaledVector(this.drift, dt).y += dt * (2 + 4 * Math.exp(-t * 0.4));
    const R = 46 * (0.12 + 0.88 * (1 - Math.exp(-t / 0.55))) + 2.2 * t; this.radius = R;
    const u = this.u; u.uSteps.value = this.steps; u.uC.value.copy(this.centre); u.uR.value = R; u.uT.value = t;
    u.uHeat.value = 0.15 + 0.85 * Math.exp(-t / 1.1) + 0.3 * Math.exp(-t / 4.5);            // cools: white-yellow heart > orange > embers in soot
    u.uDens.value = 0.8 * (1 - THREE.MathUtils.smoothstep(t, 9, 16));
    u.uEmit.value = 1.5 * emitS; (u.uAmb.value as THREE.Color).copy(ambient); (u.uSun.value as THREE.Color).setRGB(1.0, 0.42, 0.12).multiplyScalar(0.9 * emitS * Math.exp(-t / 2.5));
    this.vol.position.copy(this.centre); this.vol.scale.setScalar(R); this.vol.visible = u.uDens.value > 0.01;
    // the flash: swells over 60 ms, collapses by ~0.5 s
    const fk = t < 0.06 ? t / 0.06 : Math.exp(-(t - 0.06) / 0.13); this.flash.position.copy(this.centre); this.flash.scale.setScalar(26 + 60 * Math.min(1, t * 6));
    this.flashU.uK.value = 40 * emitS * fk; this.flash.visible = fk > 0.003;
    // debris: ballistic, tumbling, burning, smoking
    const q = new THREE.Quaternion();
    this.chunks.forEach((c, i) => { const m = c.mesh; c.v.y -= 9.8 * dt; c.v.multiplyScalar(Math.exp(-dt * 0.22)); m.position.addScaledVector(c.v, dt);
      q.setFromEuler(new THREE.Euler(c.w.x * dt, c.w.y * dt, c.w.z * dt)); m.quaternion.premultiply(q);
      const burnK = Math.max(0, 1 - t / c.burn); const f = this.fires[i]; f.position.copy(m.position); f.scale.setScalar(5 * (0.6 + 0.4 * burnK)); this.fireU[i].uK.value = 3.5 * emitS * burnK * (0.8 + 0.4 * Math.random()); f.visible = burnK > 0;
      if (t < c.trail) { c.acc += c.last.distanceTo(m.position); const step = 3.2;
        while (c.acc > step) { c.acc -= step; trail(m.position.clone().lerp(c.last, c.acc / Math.max(1e-3, c.last.distanceTo(m.position))), c.v.clone().multiplyScalar(0.1), 1.6 * burnK, 2.4 + 1.2 * Math.min(1, t)); } }
      c.last.copy(m.position); });
    void cam;
  }
  /** fling the chunks out from the break-up: outward + part of the vehicle's velocity, tumbling */
  fling(vel: THREE.Vector3) {
    for (const c of this.chunks) { const m = c.mesh; const out = m.position.clone().sub(this.centre); out.y *= 0.25; if (out.lengthSq() < 1) out.randomDirection(); out.normalize();
      c.v.copy(out.multiplyScalar(22 + Math.random() * 26)).add(new THREE.Vector3().randomDirection().multiplyScalar(6)).addScaledVector(vel, 0.3); c.v.y += -6 + Math.random() * 10;
      c.w.set((Math.random() - 0.5) * 3, (Math.random() - 0.5) * 3, (Math.random() - 0.5) * 3); c.last.copy(m.position); }
  }
  get active() { return this.t >= 0; }
}
