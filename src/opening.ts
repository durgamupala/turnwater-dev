import * as THREE from 'three';

// The opening, ten seconds: Veyra from orbit. Six thousand years pass in a breath, and the night side fills with the
// lights of its peoples, spreading along coasts and rivers and joining up. Then, from one point, the lights go out in
// a widening ring, until the planet is dark. "Someone turned it back."
const NOISE = /* glsl */ `
vec3 h33(vec3 p) { p = vec3(dot(p, vec3(127.1, 311.7, 74.7)), dot(p, vec3(269.5, 183.3, 246.1)), dot(p, vec3(113.5, 271.9, 124.6))); return fract(sin(p) * 43758.5453) * 2.0 - 1.0; }
float n3(vec3 p) { vec3 i = floor(p), f = fract(p); vec3 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(dot(h33(i), f), dot(h33(i + vec3(1, 0, 0)), f - vec3(1, 0, 0)), u.x), mix(dot(h33(i + vec3(0, 1, 0)), f - vec3(0, 1, 0)), dot(h33(i + vec3(1, 1, 0)), f - vec3(1, 1, 0)), u.x), u.y),
             mix(mix(dot(h33(i + vec3(0, 0, 1)), f - vec3(0, 0, 1)), dot(h33(i + vec3(1, 0, 1)), f - vec3(1, 0, 1)), u.x), mix(dot(h33(i + vec3(0, 1, 1)), f - vec3(0, 1, 1)), dot(h33(i + vec3(1, 1, 1)), f - vec3(1, 1, 1)), u.x), u.y), u.z); }
float fbm3(vec3 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 7; i++) { s += a * n3(p); p = p * 2.03 + vec3(1.7, 9.2, 3.1); a *= 0.5; } return s; }
float land(vec3 d) { return fbm3(d * 1.6 + vec3(0.3, 1.1, 2.0)) + 0.12 * fbm3(d * 7.0); }
`;

export function makeOpening() {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 200);
  const SUN = new THREE.Vector3(0.8, 0.3, 0.5).normalize();
  const u = { uTime: { value: 0 }, uCiv: { value: 0 }, uOut: { value: 0 }, uOutAt: { value: new THREE.Vector3(-0.3, 0.35, 0.88).normalize() }, uSun: { value: SUN.clone() } };
  // the title is lit by day; as the timelapse starts the sun swings round and night falls where the people live
  const DAY = new THREE.Vector3(-0.15, 0.3, 1.0).normalize();
  // stars
  const sp = new Float32Array(3000 * 3); for (let i = 0; i < 3000; i++) { const v = new THREE.Vector3().randomDirection().multiplyScalar(90); sp.set([v.x, v.y, v.z], i * 3); }
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3));
  scene.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xcfd8ff, size: 0.18, sizeAttenuation: true, transparent: true, opacity: 0.8 })));
  const planet = new THREE.Mesh(new THREE.SphereGeometry(1, 160, 120), new THREE.ShaderMaterial({ uniforms: u,
    vertexShader: 'varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(position); vW = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }',
    fragmentShader: /* glsl */ `
uniform float uTime, uCiv, uOut; uniform vec3 uOutAt, uSun; varying vec3 vN; varying vec3 vW;
${NOISE}
void main() {
  vec3 d = normalize(vN);
  float h = land(d);
  float lat = abs(d.y);
  float isLand = smoothstep(0.02, 0.05, h);
  // oceans: deep to shallow
  vec3 ocean = mix(vec3(0.004, 0.02, 0.05), vec3(0.02, 0.09, 0.14), smoothstep(-0.25, 0.03, h));
  // land: desert belts, forests, mountains, ice caps
  float dry = smoothstep(0.1, 0.4, fbm3(d * 3.0 + 5.0) + (0.35 - abs(lat - 0.3)) * 0.8);
  vec3 green = mix(vec3(0.05, 0.09, 0.03), vec3(0.11, 0.12, 0.05), fbm3(d * 9.0) + 0.5);
  vec3 desert = vec3(0.32, 0.24, 0.14);
  vec3 ground = mix(green, desert, dry);
  ground = mix(ground, vec3(0.22, 0.2, 0.18), smoothstep(0.22, 0.32, h));
  float ice = smoothstep(0.72, 0.8, lat + fbm3(d * 5.0) * 0.1);
  vec3 col = mix(ocean, ground, isLand); col = mix(col, vec3(0.75, 0.8, 0.85), ice);
  // lighting: soft terminator, modest sea glint (no blinding highlight)
  vec3 n = d; float ndl = dot(n, uSun);
  float day = smoothstep(-0.08, 0.25, ndl);
  vec3 V = normalize(cameraPosition - vW); vec3 H = normalize(uSun + V);
  float spec = pow(max(dot(n, H), 0.0), 90.0) * (1.0 - isLand) * (1.0 - ice) * 0.35;
  vec3 lit = col * (0.04 + 1.4 * max(ndl, 0.0)) + vec3(1.0, 0.9, 0.75) * spec * day;
  // city lights: clusters on low coastal land and rivers, appearing as civilisation grows, joined by faint roads
  float coast = 1.0 - smoothstep(0.03, 0.16, h);
  float seedv = n3(d * 38.0) * 0.5 + 0.5;
  float when = seedv * 0.7 + (1.0 - coast) * 0.35;                     // coasts light first
  float on = smoothstep(when, when + 0.08, uCiv) * isLand * (1.0 - ice);
  float region = smoothstep(0.05, 0.25, n3(d * 7.0) + coast * 0.15);                     // where people gather
  float towns = smoothstep(0.22, 0.34, n3(d * 110.0)) * 1.8 + smoothstep(0.3, 0.42, n3(d * 260.0)) * 0.7;
  float metro = smoothstep(0.3, 0.4, n3(d * 26.0)) * smoothstep(0.1, 0.35, n3(d * 300.0)) * 1.2;
  float cities = (towns + metro) * region;
  float roads = (1.0 - smoothstep(0.0, 0.012, abs(n3(d * 40.0)))) * 0.18 * smoothstep(0.6, 1.0, uCiv) * region;
  // the blackout: a ring spreading from one point
  float a = acos(clamp(dot(d, uOutAt), -1.0, 1.0));
  float dark = smoothstep(uOut * 3.3 - 0.08, uOut * 3.3, a);          // 1 = still lit
  float edge = exp(-pow((a - uOut * 3.3) * 18.0, 2.0)) * step(0.001, uOut) * (1.0 - step(0.999, uOut));
  float night = 1.0 - day;
  vec3 lights = vec3(1.0, 0.68, 0.32) * (cities + roads) * on * dark * (0.25 + 0.75 * night);
  lit += lights * 1.4;
  lit += vec3(0.5, 0.35, 1.0) * edge * isLand * 0.9;                   // the wave of unmaking, violet
  gl_FragColor = vec4(lit, 1.0);
}` }));
  scene.add(planet);
  const clouds = new THREE.Mesh(new THREE.SphereGeometry(1.012, 128, 96), new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false,
    vertexShader: 'varying vec3 vN; void main(){ vN = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform float uTime; uniform vec3 uSun; varying vec3 vN;
${NOISE}
void main(){ vec3 d = normalize(vN); float c = smoothstep(0.08, 0.45, fbm3(d * 4.0 + vec3(uTime * 0.01, 0.0, 0.0)) + 0.1 * fbm3(d * 18.0));
  float ndl = dot(d, uSun); gl_FragColor = vec4(vec3(0.95) * (0.03 + 1.2 * max(ndl, 0.0)), c * 0.75); }` }));
  scene.add(clouds);
  // atmosphere: a thin blue rim, brighter on the day side
  const atm = new THREE.Mesh(new THREE.SphereGeometry(1.06, 96, 64), new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, side: THREE.BackSide, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(normalMatrix * normal); vW = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }',
    fragmentShader: `uniform vec3 uSun; varying vec3 vN; varying vec3 vW;
void main(){ vec3 V = normalize(cameraPosition - vW); float rim = pow(1.0 - abs(dot(normalize(vN), V)), 3.0); float day = smoothstep(-0.3, 0.5, dot(normalize(vW), uSun));
  gl_FragColor = vec4(vec3(0.3, 0.55, 1.0) * rim * (0.15 + 1.2 * day), 1.0); }` }));
  scene.add(atm);
  const DUR = 11;
  let t = 0, spin = 0, lift = 1.7;
  // hold = the title screen: the planet turns slowly in daylight, sitting low so the logo floats above it. When the
  // player taps, the same shot rises into the timelapse (no cut).
  function update(dt: number, hold = false) {
    if (hold) { spin += dt * 0.02; u.uTime.value += dt; } else { t += dt; u.uTime.value += dt; lift = Math.max(0, lift - dt * 0.9); }
    u.uSun.value.copy(DAY).lerp(SUN, THREE.MathUtils.smoothstep(t, 0.2, 2.6)).normalize();
    planet.rotation.y = 0.6 + t * 0.035 + spin; clouds.rotation.y = planet.rotation.y * 1.1;
    // civilisation spreads 0.8 -> 6.5 s, the blackout 7 -> 9.8 s
    u.uCiv.value = THREE.MathUtils.smoothstep(t, 0.6, 6.4);
    u.uOut.value = THREE.MathUtils.smoothstep(t, 7.0, 9.8);
    // uOutAt is in planet space: keep it facing the camera side as the planet turns
    const tf = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const fit = Math.max(1 / (0.78 * tf * camera.aspect), 1 / (0.62 * tf));
    let r = fit * (1.12 - t * 0.012);
    // the end: fall through the atmosphere toward the valley (the white of the clouds hands over to the arrival)
    const dive = THREE.MathUtils.smoothstep(t, 9.8, DUR); r = THREE.MathUtils.lerp(r, 1.03, dive * dive);
    camera.position.set(Math.sin(-0.5 + t * 0.02) * r, 0.55 - t * 0.02, Math.cos(-0.5 + t * 0.02) * r); camera.lookAt(0, lift * (1 - dive), 0);
    if (t < 7) { planet.updateMatrixWorld(); const dir = camera.position.clone().normalize().add(new THREE.Vector3(-0.25, 0.1, 0)).normalize(); u.uOutAt.value.copy(planet.worldToLocal(dir)).normalize(); }
    return t;
  }
  return { scene, camera, update, DUR, years: () => Math.round(u.uCiv.value * 6000 / 10) * 10, out: () => u.uOut.value };
}
