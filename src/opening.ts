import * as THREE from 'three';
import { asset } from './loader';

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
  // Veyra itself: the land, sea and ice maps of the planet (the same maps the game's world is cut from), with relief,
  // ocean glint, real cloud cover that casts shadows, scattering in the air, and the lights of its peoples at night.
  const tl = new THREE.TextureLoader();
  const T = (n: string, srgb = false) => { const t = tl.load(asset(`tex/planet/${n}.webp`)); t.wrapS = THREE.RepeatWrapping; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
  Object.assign(u, { tAlb: { value: T('albedo', true) }, tNor: { value: T('normal') }, tCl: { value: T('clouds') }, tLi: { value: T('lights') }, tMask: { value: T('mask') }, uSpin: { value: 0 }, uRotP: { value: 0 }, uRotC: { value: 0 } });
  const LATLON = /* glsl */ `
vec3 toObj(vec3 v, float a) { float c = cos(a), s = sin(a); return vec3(v.x * c - v.z * s, v.y, v.x * s + v.z * c); }
vec2 uvOf(vec3 d) { return vec2(0.5 + atan(d.x, -d.z) / 6.2831853, 0.5 + asin(clamp(d.y, -1.0, 1.0)) / 3.1415927); }`;
  const planet = new THREE.Mesh(new THREE.SphereGeometry(1, 192, 128), new THREE.ShaderMaterial({ uniforms: u,
    vertexShader: 'varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(position); vW = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }',
    fragmentShader: /* glsl */ `
uniform float uTime, uCiv, uOut, uSpin, uRotP; uniform vec3 uOutAt, uSun; uniform sampler2D tAlb, tNor, tCl, tLi, tMask;
varying vec3 vN; varying vec3 vW;
${NOISE}
${LATLON}
void main() {
  vec3 d = normalize(vN); vec2 uv = uvOf(d);
  vec3 alb = texture2D(tAlb, uv).rgb;
  vec2 m = texture2D(tMask, uv).rg; float sea = m.r, ice = m.g;
  // fine detail the map cannot hold: small-scale colour breakup on land
  float det = n3(d * 160.0) * 0.5 + n3(d * 420.0) * 0.25;
  alb *= 1.0 + det * 0.35 * (1.0 - sea);
  // relief: tangent-space normal from the map, around the sphere
  vec3 nm = texture2D(tNor, uv).xyz * 2.0 - 1.0;
  vec3 east = normalize(vec3(-d.z, 0.0, d.x) + 1e-5), north = normalize(cross(d, east));
  vec3 n = normalize(d + (east * nm.x + north * nm.y) * 0.9 * (1.0 - sea));
  vec3 L = normalize(toObj(uSun, uRotP)); // sun in planet space
  float ndl = dot(n, L), ndl0 = dot(d, L);
  float day = smoothstep(-0.12, 0.2, ndl0);
  // cloud shadow: the cloud a little toward the sun from here
  float clS = texture2D(tCl, uvOf(normalize(d + L * 0.012)) + vec2(uTime * 0.0012, 0.0)).r;
  vec3 V = normalize(toObj(cameraPosition - vW, uRotP));
  vec3 H = normalize(L + V);
  float fres = pow(1.0 - max(dot(d, V), 0.0), 5.0);
  float glint = pow(max(dot(d, H), 0.0), 220.0) * 2.2 + pow(max(dot(d, H), 0.0), 18.0) * 0.08;
  vec3 col = alb * max(ndl, 0.0) * 1.9 * (1.0 - clS * 0.55);
  col += vec3(1.0, 0.92, 0.8) * glint * sea * (1.0 - ice) * day * (1.0 - clS * 0.8);
  col += vec3(0.25, 0.45, 0.85) * fres * 0.35 * day;                      // the air over the limb
  col = mix(col, col * vec3(1.15, 0.85, 0.65), smoothstep(0.25, 0.0, ndl0) * day);  // warm dusk at the terminator
  // night: the lights of its peoples, appearing as civilisation grows (coasts first)
  vec2 li = texture2D(tLi, uv).rg;
  float on = smoothstep(li.g, li.g + 0.06, uCiv);
  float a = acos(clamp(dot(d, uOutAt), -1.0, 1.0));
  float dark = smoothstep(uOut * 3.3 - 0.08, uOut * 3.3, a);
  float edge = exp(-pow((a - uOut * 3.3) * 18.0, 2.0)) * step(0.001, uOut) * (1.0 - step(0.999, uOut));
  float night = 1.0 - smoothstep(-0.05, 0.25, ndl0);
  col += vec3(1.0, 0.66, 0.3) * li.r * on * dark * night * 2.4 * (1.0 - clS * 0.6);
  col += vec3(0.55, 0.35, 1.0) * edge * (1.0 - sea) * 0.9;              // the wave of unmaking, violet
  gl_FragColor = vec4(col, 1.0);
}` }));
  scene.add(planet);
  const clouds = new THREE.Mesh(new THREE.SphereGeometry(1.008, 160, 112), new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false,
    vertexShader: 'varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(position); vW = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }',
    fragmentShader: `uniform float uTime, uRotC; uniform vec3 uSun; uniform sampler2D tCl; varying vec3 vN; varying vec3 vW;
${LATLON}
void main(){ vec3 d = normalize(vN); float c = texture2D(tCl, uvOf(d) + vec2(uTime * 0.0012, 0.0)).r;
  vec3 L = normalize(toObj(uSun, uRotC)); float ndl = dot(d, L);
  vec3 lit = vec3(1.0, 0.98, 0.95) * (0.02 + 1.35 * max(ndl, 0.0)); lit = mix(lit, lit * vec3(1.1, 0.75, 0.55), smoothstep(0.25, 0.0, ndl) * step(0.0, ndl));
  gl_FragColor = vec4(lit, c * 0.92); }` }));
  scene.add(clouds);
  // atmosphere: Rayleigh-like glow, thick on the limb, blue by day, red at the terminator
  const atm = new THREE.Mesh(new THREE.SphereGeometry(1.045, 128, 96), new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, side: THREE.BackSide, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec3 vW; void main(){ vW = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }',
    fragmentShader: `uniform vec3 uSun; varying vec3 vW;
void main(){ vec3 V = normalize(vW - cameraPosition); vec3 O = cameraPosition;
  // closest approach of the view ray to the planet centre: how much air the ray crosses
  float t = -dot(O, V); float r = length(O + V * t);
  float thick = smoothstep(1.045, 1.0, r) * smoothstep(0.82, 1.0, r); float glow = pow(thick, 1.4);
  vec3 P = normalize(O + V * t); float day = smoothstep(-0.25, 0.4, dot(P, uSun));
  float dusk = smoothstep(0.35, 0.0, abs(dot(P, uSun)));
  vec3 c = mix(vec3(0.28, 0.52, 1.0), vec3(1.0, 0.5, 0.25), dusk * 0.6) * glow * (0.08 + 1.3 * day);
  gl_FragColor = vec4(c, 1.0); }` }));
  scene.add(atm);
  const DUR = 11;
  let t = 0, spin = 0, lift = 1.0;
  // hold = the title screen: the planet turns slowly in daylight, sitting low so the logo floats above it. When the
  // player taps, the same shot rises into the timelapse (no cut).
  function update(dt: number, hold = false) {
    if (hold) { spin += dt * 0.02; u.uTime.value += dt; } else { t += dt; u.uTime.value += dt; lift = Math.max(0, lift - dt * 0.6); }
    u.uSun.value.copy(DAY).lerp(SUN, THREE.MathUtils.smoothstep(t, 0.2, 2.6)).normalize();
    planet.rotation.y = 0.6 + t * 0.035 + spin; clouds.rotation.y = planet.rotation.y * 1.1; (u as any).uRotP.value = planet.rotation.y; (u as any).uRotC.value = clouds.rotation.y;
    // civilisation spreads 0.8 -> 6.5 s, the blackout 7 -> 9.8 s
    u.uCiv.value = THREE.MathUtils.smoothstep(t, 0.6, 6.4);
    u.uOut.value = THREE.MathUtils.smoothstep(t, 7.0, 9.8);
    // uOutAt is in planet space: keep it facing the camera side as the planet turns
    const tf = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const fit = Math.max(1 / (0.78 * tf * camera.aspect), 1 / (0.62 * tf));
    let r = fit * (1.12 - t * 0.012) * (1 + 0.45 * lift);
    // the end: fall through the atmosphere toward the valley (the white of the clouds hands over to the arrival)
    const dive = THREE.MathUtils.smoothstep(t, 9.8, DUR); r = THREE.MathUtils.lerp(r, 1.03, dive * dive);
    camera.position.set(Math.sin(-0.5 + t * 0.02) * r, 0.55 - t * 0.02, Math.cos(-0.5 + t * 0.02) * r); camera.lookAt(0, lift * (1 - dive), 0);
    if (t < 7) { planet.updateMatrixWorld(); const dir = camera.position.clone().normalize().add(new THREE.Vector3(-0.25, 0.1, 0)).normalize(); u.uOutAt.value.copy(planet.worldToLocal(dir)).normalize(); }
    return t;
  }
  return { scene, camera, update, DUR, years: () => Math.round(u.uCiv.value * 6000 / 10) * 10, out: () => u.uOut.value };
}
