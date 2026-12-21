import * as THREE from 'three';

// A real 3D flame for the camp fire: a ray-marched emissive volume in a box over the coals, so it is seated in its fuel
// from every side and keeps crisp tongues at any distance (no filmed card to blur or show an edge). The field is a few
// buoyant plumes rooted at the log crossings, torn into tongues by upward-scrolling, domain-warped 3D noise; emission
// follows a blackbody ramp (dull red edges -> orange -> yellow-white core low down). Plus soft drifting smoke puffs.

const NOISE = `
  float h3(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n3(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f);
    return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }
  float fbm3(vec3 p){ float s = 0., a = .5; for (int i = 0; i < 4; i++){ s += a * n3(p); p = p * 2.07 + vec3(3.1, 1.7, 5.3); a *= .5; } return s / .9375; }`;

const FLAME_VS = `varying vec3 vObj; void main(){ vObj = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`;
const FLAME_FS = `
  uniform float uT, uLight, uLevel, uOcc, uH, uEm; uniform vec3 uCam; uniform vec4 uRoots[4]; uniform vec3 uBox; uniform vec4 uCapA[8]; uniform vec3 uCapB[8]; uniform vec3 uMound; varying vec3 vObj;
  ${NOISE}
  // flame "fuel" field: > 0 inside the burning gas
  float field(vec3 p, out float heat){
    float y = p.y / uH; float t = uT;
    // cheap reject first (most samples in the box are nowhere near the flame): saves the noise on a phone GPU
    float dmin = 9.; for (int i = 0; i < 4; i++){ vec4 r = uRoots[i]; if (r.w > 0.) dmin = min(dmin, length(p.xz - r.xz)); }
    if (dmin > .19 + .015 + .12 + .3 * y || y > 1.25) { heat = 0.; return -1.; }
    // buoyant turbulence: big slow sway low down, fast small tearing higher up
    vec3 q = p * vec3(13., 3.8, 13.) - vec3(0., t * 3.8, 0.);
    vec2 w = vec2(fbm3(q * .55 + vec3(0., 0., t * .3)), fbm3(q * .55 + vec3(4.2, 1.3, -t * .3))) - .5;
    vec3 pp = p; pp.xz += w * (.06 + .22 * y);
    float best = -9.;
    for (int i = 0; i < 4; i++){ vec4 r = uRoots[i]; if (r.w <= 0.) continue;
      vec2 d = pp.xz - r.xz; float hh = r.w * uH * uLevel; float yy = (p.y - r.y) / max(hh, .01);
      float rad = .19 * r.w * pow(clamp(1. - yy, 0., 1.), .65) * smoothstep(-.12, .12, yy) + .015;
      best = max(best, 1. - length(d) / rad - max(0., yy - 1.) * 4.); }
    float n = fbm3(q * 1.25 + w.xyx * 1.8); float n2 = n3(q * 3.1 + vec3(0., -t * 1.5, 0.));
    float f = best * .95 + (n - .5) * 2.4 * (.7 + y) + (n2 - .5) * .22 - y * .7;
    heat = clamp(best * .9 + .25 - y * .75 + (n - .5) * .6 - .25 * max(0., 1. - y * 6.), 0., 1.);   /* white-hot just above the coals */
    return min(f, best + .55); }   /* no tongue may tear free of the body: nothing floats above the fire */
  vec3 bb(float k){   // blackbody-ish ramp, k 0..1 ~ 900..1500 K as seen by a camera
    vec3 c = mix(vec3(.35, .03, .0), vec3(1., .22, .02), smoothstep(.0, .35, k));
    c = mix(c, vec3(1., .55, .12), smoothstep(.3, .65, k)); c = mix(c, vec3(1., .86, .55), smoothstep(.65, 1., k)); return c; }
  // the logs and the coal mound are solid: the march stops where the ray enters them (flame behind a log is hidden,
  // flame in front of it is not, with no depth texture)
  bool solid(vec3 p){
    for (int i = 0; i < 8; i++){ vec3 a = uCapA[i].xyz, b = uCapB[i]; float r = uCapA[i].w; if (r <= 0.) continue;
      vec3 ab = b - a; float h = clamp(dot(p - a, ab) / dot(ab, ab), 0., 1.); if (length(p - a - ab * h) < r) return true; }
    vec2 d = p.xz - uMound.xy; float rr = length(d) / uMound.z; return p.y < .03 + .05 * max(0., 1. - rr); }
  void main(){
    vec3 ro = uCam, rd = normalize(vObj - uCam);
    vec3 inv = 1. / rd, t0 = (-uBox * vec3(1., 0., 1.) - ro) * inv, t1 = (vec3(uBox.x, uBox.y, uBox.z) - ro) * inv;
    vec3 tmin = min(t0, t1), tmax = max(t0, t1); float a = max(max(tmin.x, tmin.y), max(tmin.z, 0.)), b = min(min(tmax.x, tmax.y), tmax.z);
    if (b <= a) discard;
    const int N = 60; float dt = (b - a) / float(N); float jit = .5; vec3 col = vec3(0.); float tr = 1.;
    for (int i = 0; i < N; i++){ vec3 p = ro + rd * (a + (float(i) + jit) * dt); if (solid(p)) break; float heat; float f = field(p, heat);
      if (f > 0.){ float d = clamp(f * 9., 0., 1.) * smoothstep(.03, .1, p.y); float s = d * dt * 38.; col += tr * bb(heat) * (.04 + heat * heat * 1.2) * s * uEm; tr *= exp(-s * .35); if (tr < .02) break; } }
    float lum = max(col.r, max(col.g, col.b));
    gl_FragColor = vec4(col * uLight, clamp(lum * 2.5, 0., 1.) * uOcc * (1. - tr)); }`;

const SMOKE_VS = `attribute vec4 iPos; attribute vec2 iA; uniform float uT; varying vec2 vUv; varying vec2 vA; varying float vSeed;
  void main(){ vUv = uv; vA = iA; vSeed = iA.y; vec4 mv = modelViewMatrix * vec4(iPos.xyz, 1.); float r = iA.y * 6.283 + uT * .15 * (fract(iA.y * 7.) - .5);
    vec2 c = position.xy * iPos.w; mv.xy += vec2(c.x * cos(r) - c.y * sin(r), c.x * sin(r) + c.y * cos(r)); gl_Position = projectionMatrix * mv; }`;
const SMOKE_FS = `uniform float uT, uA; uniform vec3 uCol; varying vec2 vUv; varying vec2 vA; varying float vSeed;
  ${NOISE}
  void main(){ vec2 d = vUv - .5; float r = length(d) * 2.; if (r > 1.) discard;
    float n = fbm3(vec3(vUv * 2.6 + vSeed * 9., uT * .12 + vSeed)); float m = smoothstep(1., .25, r + (n - .5) * .9);
    float a = m * smoothstep(.15, .8, n + .2 * (1. - r)) * vA.x * uA; if (a < .003) discard;
    gl_FragColor = vec4(uCol * (.8 + .4 * n), a); }`;

export class FireVolume {
  group = new THREE.Group(); private flameU: Record<string, THREE.IUniform>; private smokeU: Record<string, THREE.IUniform>;
  private box: THREE.Mesh; private smoke: THREE.InstancedMesh; private puffs: { p: THREE.Vector3; v: THREE.Vector3; age: number; life: number; s0: number; seed: number }[] = [];
  private iPos: THREE.InstancedBufferAttribute; private iA: THREE.InstancedBufferAttribute; private emitAcc = 0;
  constructor(roots: THREE.Vector4[], logs: { a: THREE.Vector3; b: THREE.Vector3; r: number }[], mound: THREE.Vector3, public H = 0.85) {
    const bx = 0.42, by = H * 1.25; const geo = new THREE.BoxGeometry(bx * 2, by, bx * 2); geo.translate(0, by / 2, 0);
    const R = [...roots, ...Array(4).fill(new THREE.Vector4(0, 0, 0, 0))].slice(0, 4);
    this.flameU = { uT: { value: 0 }, uLight: { value: 1 }, uLevel: { value: 1 }, uOcc: { value: 0 }, uH: { value: H }, uEm: { value: 2.4 }, uCam: { value: new THREE.Vector3() }, uRoots: { value: R }, uCapA: { value: [...Array(8)].map((_, i) => logs[i] ? new THREE.Vector4(logs[i].a.x, logs[i].a.y, logs[i].a.z, logs[i].r) : new THREE.Vector4()) }, uCapB: { value: [...Array(8)].map((_, i) => logs[i] ? logs[i].b.clone() : new THREE.Vector3()) }, uMound: { value: mound }, uBox: { value: new THREE.Vector3(bx, by, bx) } };
    const m = new THREE.ShaderMaterial({ uniforms: this.flameU, vertexShader: FLAME_VS, fragmentShader: FLAME_FS, transparent: true, depthWrite: false, side: THREE.FrontSide, fog: false,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor });
    this.box = new THREE.Mesh(geo, m); this.box.renderOrder = 2; this.box.frustumCulled = false; this.group.add(this.box);
    // smoke: soft noise puffs that rise, slow, swell, lean downwind and thin out
    const N = 240, pg = new THREE.PlaneGeometry(1, 1); this.iPos = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); this.iA = new THREE.InstancedBufferAttribute(new Float32Array(N * 2), 2);
    pg.setAttribute('iPos', this.iPos); pg.setAttribute('iA', this.iA);
    this.smokeU = { uT: { value: 0 }, uA: { value: 0 }, uCol: { value: new THREE.Color() } };
    const sm = new THREE.ShaderMaterial({ uniforms: this.smokeU, vertexShader: SMOKE_VS, fragmentShader: SMOKE_FS, transparent: true, depthWrite: false, fog: false });
    this.smoke = new THREE.InstancedMesh(pg, sm, N); this.smoke.frustumCulled = false; this.smoke.renderOrder = 3; this.group.add(this.smoke);
    for (let i = 0; i < N; i++) this.puffs.push({ p: new THREE.Vector3(), v: new THREE.Vector3(), age: 1e9, life: 1, s0: 0.2, seed: Math.random() });
    // pre-age the column so it is already up when the fire is first seen
    for (let k = 0; k < 400; k++) this.stepSmoke(1 / 30, 1, k / 30);
  }
  private stepSmoke(dt: number, lv: number, t: number) {
    this.emitAcc += dt * 42 * lv;
    const wind = new THREE.Vector3(1.0 + 0.4 * Math.sin(t * 0.21), 0, 0.45 * Math.sin(t * 0.13 + 1));
    for (const s of this.puffs) {
      if (s.age >= s.life) { if (this.emitAcc < 1) continue; this.emitAcc -= 1; s.age = 0; s.life = 4 + Math.random() * 2.5; s.seed = Math.random(); s.s0 = 0.12 + Math.random() * 0.08;
        s.p.set((Math.random() - 0.5) * 0.1, this.H * 0.5 + Math.random() * 0.2, (Math.random() - 0.5) * 0.12); s.v.set((Math.random() - 0.5) * 0.15, 0.9 + Math.random() * 0.3, (Math.random() - 0.5) * 0.15); }
      s.age += dt; const u = s.age / s.life;
      s.v.y += (0.12 - s.v.y * 0.35) * dt; s.v.x += (wind.x - s.v.x) * 0.45 * dt + Math.sin(t * 1.3 + s.seed * 20) * 0.6 * dt; s.v.z += (wind.z - s.v.z) * 0.45 * dt + Math.cos(t * 1.1 + s.seed * 30) * 0.6 * dt;
      s.p.addScaledVector(s.v, dt); void u;
    }
  }
  update(dt: number, t: number, lv: number, light: number, occ: number, dark: number, ev: number, camera: THREE.Camera) {
    this.box.updateMatrixWorld(); camera.updateMatrixWorld(); this.flameU.uCam.value.setFromMatrixPosition(camera.matrixWorld).applyMatrix4(new THREE.Matrix4().copy(this.box.matrixWorld).invert());
    this.flameU.uT.value = t; this.flameU.uLight.value = light; this.flameU.uLevel.value = Math.max(0.05, Math.min(1, lv * 1.1)); this.flameU.uOcc.value = occ;
    this.box.visible = lv > 0.02;
    this.stepSmoke(dt, lv, t);
    this.puffs.forEach((s, i) => { const u = s.age / s.life, on = s.age < s.life;
      this.iPos.setXYZW(i, s.p.x, s.p.y, s.p.z, s.s0 * (1 + u * 6.5));
      this.iA.setXY(i, on ? Math.min(1, u * 7) * Math.pow(1 - u, 1.6) * (1 / (1 + u * 3)) * (0.09 + 0.06 * ((s.seed * 7.3) % 1)) : 0, s.seed); });
    this.iPos.needsUpdate = this.iA.needsUpdate = true;
    this.smokeU.uT.value = t; this.smokeU.uA.value = (0.3 + 0.35 * (1 - dark)) * Math.min(1, lv * 1.5);
    // smoke is lit by the sky by day (light grey), by the fire from below at night (dim warm grey)
    const k = Math.pow(2, -ev) * (0.35 + 0.65 * Math.pow(1 - dark, 3));   /* dim grey smoke at dusk/night, light grey only in full day */ this.smokeU.uCol.value.setRGB(0.55 * k * (1 - dark) + 0.16 * k * dark, 0.55 * k * (1 - dark) + 0.12 * k * dark, 0.56 * k * (1 - dark) + 0.1 * k * dark);
  }
}
