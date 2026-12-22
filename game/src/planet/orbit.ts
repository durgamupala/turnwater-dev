import * as THREE from 'three';
import { url as asset } from '../assets';
import { aniso } from '../tier';

// Veyra from orbit, drawn the way tools/pipes/planet/render.py renders it (ported from fresh-build aee462e, which
// matched the Cycles render within 2% mean colour in all three views). Also the opening timelapse: the lights of its
// peoples spread along coasts and rivers, then go out in a widening ring (the Unmaking).
const NOISE = /* glsl */ `
vec3 h33(vec3 p) { p = vec3(dot(p, vec3(127.1, 311.7, 74.7)), dot(p, vec3(269.5, 183.3, 246.1)), dot(p, vec3(113.5, 271.9, 124.6))); return fract(sin(p) * 43758.5453) * 2.0 - 1.0; }
float n3(vec3 p) { vec3 i = floor(p), f = fract(p); vec3 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(dot(h33(i), f), dot(h33(i + vec3(1, 0, 0)), f - vec3(1, 0, 0)), u.x), mix(dot(h33(i + vec3(0, 1, 0)), f - vec3(0, 1, 0)), dot(h33(i + vec3(1, 1, 0)), f - vec3(1, 1, 0)), u.x), u.y),
             mix(mix(dot(h33(i + vec3(0, 0, 1)), f - vec3(0, 0, 1)), dot(h33(i + vec3(1, 0, 1)), f - vec3(1, 0, 1)), u.x), mix(dot(h33(i + vec3(0, 1, 1)), f - vec3(0, 1, 1)), dot(h33(i + vec3(1, 1, 1)), f - vec3(1, 1, 1)), u.x), u.y), u.z); }
float fbm3(vec3 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 7; i++) { s += a * n3(p); p = p * 2.03 + vec3(1.7, 9.2, 3.1); a *= 0.5; } return s; }
float land(vec3 d) { return fbm3(d * 1.6 + vec3(0.3, 1.1, 2.0)) + 0.12 * fbm3(d * 7.0); }
`;

export function makeOrbit() {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 200);
  const SUN = new THREE.Vector3(0.8, 0.3, 0.5).normalize();
  const u = { uTime: { value: 0 }, uCiv: { value: 0 }, uOut: { value: 0 }, uOutAt: { value: new THREE.Vector3(-0.3, 0.35, 0.88).normalize() }, uSun: { value: SUN.clone() }, uMoon: { value: 0 }, uSeaEdge: { value: 0 } };   // uMoon: faint light on the night side, uSeaEdge: the wave drawn over sea too (timeline screen)
  // the title is lit by day; as the timelapse starts the sun swings round and night falls where the people live
  const DAY = new THREE.Vector3(-0.15, 0.3, 1.0).normalize();
  // stars
  const sp = new Float32Array(3000 * 3); for (let i = 0; i < 3000; i++) { const v = new THREE.Vector3().randomDirection().multiplyScalar(90); sp.set([v.x, v.y, v.z], i * 3); }
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3));
  scene.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xcfd8ff, size: 0.18, sizeAttenuation: true, transparent: true, opacity: 0.8 })));
  // Veyra itself: the land, sea and ice maps of the planet (the same maps the game's world is cut from), with relief,
  // ocean glint, real cloud cover that casts shadows, scattering in the air, and the lights of its peoples at night.
  const tl = new THREE.TextureLoader();
  const T = (n: string, srgb = false) => { const t = tl.load(asset(`tex/planet/${n}.webp`)); t.wrapS = THREE.RepeatWrapping; t.anisotropy = aniso(8); if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
  Object.assign(u, { tAlb: { value: T('albedo', true) }, tNor: { value: T('normal') }, tCl: { value: T('clouds') }, tLi: { value: T('lights') }, tMask: { value: T('mask') }, uSpin: { value: 0 }, uRotP: { value: 0 }, uRotC: { value: 0 } });
  const LATLON = /* glsl */ `
vec3 toObj(vec3 v, float a) { float c = cos(a), s = sin(a); return vec3(v.x * c - v.z * s, v.y, v.x * s + v.z * c); }
vec2 uvOf(vec3 d) { return vec2(0.5 - atan(d.x, -d.z) / 6.2831853, 0.5 + asin(clamp(d.y, -1.0, 1.0)) / 3.1415927); } // east is +u, as the maps are drawn
// sample across the date line without a seam: take the screen derivatives the short way round
vec4 smp(sampler2D t, vec2 uv) { vec2 dx = dFdx(uv), dy = dFdy(uv); dx.x -= floor(dx.x + 0.5); dy.x -= floor(dy.x + 0.5); return textureGrad(t, uv, dx, dy); }`;
  // The same physical set-up as the planet pipeline's Cycles render (tools/pipes/planet/render.py), so the game shows
  // what the pipeline shows: a sun of irradiance 5, Lambert land, GGX seas (roughness 0.48, land 0.85), a white cloud
  // shell that shades the ground, and a scattering shell of air (radius 1.035, density 22 * (1 - h/H)^3, colour
  // 0.18/0.42/1.0, isotropic) marched per pixel: it hazes the whole disc blue, thickens on the limb and reddens the
  // light at the terminator. Tone mapped with AgX like the render.
  const ATMO = /* glsl */ `
const float RA = 1.035; const float HA = 0.035; const float DEN = 22.0; const vec3 SC = vec3(0.18, 0.42, 1.0); const float E = 5.0;
float dens(vec3 p) { float h = clamp((length(p) - 1.0) / HA, 0.0, 1.0); float k = 1.0 - h; return DEN * k * k * k; }
vec2 hitS(vec3 o, vec3 v, float r) { float b = dot(o, v); float c = dot(o, o) - r * r; float q = b * b - c; if (q < 0.0) return vec2(1e9, -1e9); q = sqrt(q); return vec2(-b - q, -b + q); }
// optical depth from p toward the sun, out of the air (0 light if the planet is in the way)
vec3 sunT(vec3 p, vec3 L) {
  vec2 pl = hitS(p, L, 0.999); if (pl.x > 0.0 && pl.x < 1e8) return vec3(0.0);
  float tE = hitS(p, L, RA).y; float ds = tE / 4.0; float od = 0.0;
  for (int i = 0; i < 4; i++) od += dens(p + L * ds * (float(i) + 0.5)) * ds;
  return exp(-SC * od);
}
// scattered sunlight and transmittance along the view ray from o, distance t0..t1
void air(vec3 o, vec3 v, float t0, float t1, vec3 L, out vec3 inS, out vec3 tr) {
  inS = vec3(0.0); tr = vec3(1.0); float ds = (t1 - t0) / 10.0; if (ds <= 0.0) return;
  for (int i = 0; i < 10; i++) {
    vec3 p = o + v * (t0 + ds * (float(i) + 0.5)); vec3 sg = SC * dens(p) * ds;
    vec3 stepT = exp(-sg);
    inS += tr * (1.0 - stepT) * sunT(p, L) * E / 12.566 * 0.8; // isotropic phase (tuned against the Cycles render)
    tr *= stepT;
  }
}`;
  const VS = 'varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(position); vW = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }';
  const planet = new THREE.Mesh(new THREE.SphereGeometry(1, 192, 128), new THREE.ShaderMaterial({ uniforms: u, vertexShader: VS,
    fragmentShader: /* glsl */ `
uniform float uTime, uCiv, uOut, uSpin, uRotP, uRotC, uMoon, uSeaEdge; uniform vec3 uOutAt, uSun; uniform sampler2D tAlb, tNor, tCl, tLi, tMask;
varying vec3 vN; varying vec3 vW;
${LATLON}
${ATMO}
${NOISE}
float ggx(float nh, float nv, float nl, float r) { float a = r * r, a2 = a * a; float dd = nh * nh * (a2 - 1.0) + 1.0; float D = a2 / (3.14159 * dd * dd);
  float k = a / 2.0; float G = nv / (nv * (1.0 - k) + k) * nl / (nl * (1.0 - k) + k); return D * G / max(4.0 * nv * nl, 1e-3); }
void main() {
  vec3 d = normalize(vN); vec2 uv = uvOf(d);
  vec3 alb = smp(tAlb, uv).rgb;
  vec2 m = smp(tMask, uv).rg; float sea = m.r;
  vec3 nm = smp(tNor, uv).xyz * 2.0 - 1.0;
  vec3 east = normalize(vec3(-d.z, 0.0, d.x) + 1e-5), north = normalize(cross(d, east));
  vec3 n = normalize(d * max(nm.z, 0.2) + (east * nm.x + north * nm.y) * (1.0 - sea));
  vec3 L = normalize(toObj(uSun, uRotP));
  vec3 O = toObj(cameraPosition, uRotP); vec3 V = normalize(O - d);
  float nl = max(dot(n, L), 0.0), nv = max(dot(n, V), 1e-3), ndl0 = dot(d, L);
  // the cloud shell shades the ground under it (the cloud along the sun ray from here)
  vec3 dc = toObj(toObj(d, -uRotP), uRotC); vec3 Lc = normalize(toObj(uSun, uRotC));
  float clS = pow(smp(tCl, uvOf(normalize(dc + Lc * 0.006)) + vec2(uTime * 0.0012, 0.0)).r, 2.2); // cover is stored sRGB-encoded, as Cycles reads it
  vec3 Ts = sunT(d * 1.0005, L) * (1.0 - clS * 0.92);
  float rough = mix(0.85, 0.48, sea);
  vec3 H = normalize(L + V); float F = 0.04 + 0.96 * pow(1.0 - max(dot(H, V), 0.0), 5.0);
  vec3 col = (alb / 3.14159 * (1.0 - F) + F * ggx(max(dot(n, H), 0.0), nv, nl, rough)) * nl * E * Ts;
  // night: the lights of its peoples, appearing as civilisation grows (coasts first), then the unmaking
  vec2 li = smp(tLi, uv).rg;
  float on = smoothstep(li.g, li.g + 0.06, uCiv);
  float a = acos(clamp(dot(d, uOutAt), -1.0, 1.0));
  float dark = smoothstep(uOut * 3.3 - 0.08, uOut * 3.3, a);
  float edge = exp(-pow((a - uOut * 3.3) * 18.0, 2.0)) * step(0.001, uOut) * (1.0 - step(0.999, uOut));
  float night = clamp((0.05 - ndl0) / 0.2, 0.0, 1.0);
  col += vec3(1.0, 0.62, 0.3) * li.r * on * dark * night * 1.3 * (1.0 - clS * 0.7);
  if (uSeaEdge > 0.0) {   // the raid on the timeline screen: a ragged burning front with a cold wake behind it (what he has already unmade)
    vec3 q = d * 13.0 + vec3(0.0, uTime * 0.05, 0.0); float rag = n3(q) + 0.6 * n3(q * 2.3 - uTime * 0.09) + 0.35 * n3(q * 5.1);
    float x = a - uOut * 3.3 + rag * 0.11; float front = exp(-x * x * 5200.0) + 0.35 * exp(-x * x * 500.0), wake = step(0.0, x) * exp(-x * 5.0);
    col *= 1.0 - 0.55 * smoothstep(-0.02, 0.05, x) * uSeaEdge;
    col += (vec3(0.62, 0.34, 1.0) * front * 1.5 + vec3(0.16, 0.06, 0.42) * wake * (0.35 + 0.9 * max(rag + 0.3, 0.0))) * uSeaEdge;
  } else col += vec3(0.55, 0.35, 1.0) * edge * (1.0 - sea) * 0.9;
  col += alb * vec3(0.5, 0.7, 1.0) * uMoon * night * (0.35 + 0.65 * nv);              // the wave of unmaking, violet
  // the air between the eye and the ground
  vec3 vv = normalize(d - O); vec2 ta = hitS(O, vv, RA); float tg = length(d - O);
  vec3 inS, tr; air(O, vv, max(ta.x, 0.0), tg, normalize(toObj(uSun, uRotP)), inS, tr);
  gl_FragColor = vec4(col * tr + inS, 1.0);
}` }));
  scene.add(planet);
  const clouds = new THREE.Mesh(new THREE.SphereGeometry(1.006, 160, 112), new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, vertexShader: VS,
    fragmentShader: `uniform float uTime, uRotC; uniform vec3 uSun; uniform sampler2D tCl; varying vec3 vN; varying vec3 vW;
${LATLON}
${ATMO}
void main(){ vec3 d = normalize(vN); float c = pow(smp(tCl, uvOf(d) + vec2(uTime * 0.0012, 0.0)).r, 2.2);
  if (c < 0.01) discard;
  vec3 L = normalize(toObj(uSun, uRotC)); vec3 O = toObj(cameraPosition, uRotC); vec3 p = d * 1.006;
  vec3 lit = vec3(0.95) / 3.14159 * max(dot(d, L), 0.0) * E * sunT(p, L);
  vec3 vv = normalize(p - O); vec2 ta = hitS(O, vv, RA);
  vec3 inS, tr; air(O, vv, max(ta.x, 0.0), length(p - O), L, inS, tr);
  gl_FragColor = vec4(lit * tr + inS, c); }` }));
  scene.add(clouds);
  // the air seen past the edge of the planet (rays that miss the ground)
  const atm = new THREE.Mesh(new THREE.SphereGeometry(1.035, 128, 96), new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, side: THREE.BackSide, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec3 vW; void main(){ vW = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }',
    fragmentShader: `uniform vec3 uSun; varying vec3 vW;
${ATMO}
void main(){ vec3 O = cameraPosition; vec3 V = normalize(vW - O);
  vec2 g = hitS(O, V, 1.0); if (g.x > 0.0 && g.x < 1e8) discard;
  vec2 ta = hitS(O, V, RA); vec3 inS, tr; air(O, V, max(ta.x, 0.0), ta.y, normalize(uSun), inS, tr);
  gl_FragColor = vec4(inS, 1.0); }` }));
  scene.add(atm);
  const DUR = 11;
  let t = 0, spin = 0, lift = 1.0;
  // hold = the title screen: the planet turns slowly in daylight, sitting low so the logo floats above it. When the
  // player taps, the same shot rises into the timelapse (no cut).
  // ?pshot=full|crescent|limb: the pipeline render's own camera and sun, for a like-for-like check
  const PS = new URLSearchParams(location.search).get('pshot');
  const B = (x: number, y: number, z: number) => new THREE.Vector3(x, z, -y);
  const SHOTS: Record<string, [THREE.Vector3, THREE.Vector3, number, number]> = { full: [B(3.2, -2.4, 1.0), B(0, 0, 0), 50, 150], crescent: [B(-1.2, -3.8, 0.6), B(0, 0, 0), 50, 40], limb: [B(1.55, -0.65, 0.45), B(0.3, 0.4, 0.55), 35, 100] };
  const SPIN0 = Number(new URLSearchParams(location.search).get('spin0') ?? 4.7124); // Blender's sphere UV starts a quarter turn round
  function update(dt: number, hold = false) {
    if (PS && SHOTS[PS]) {
      const [pos, look, lens, spin] = SHOTS[PS]; u.uSun.value.copy(B(1.0, -0.55, 0.25)).normalize();
      planet.rotation.y = clouds.rotation.y = THREE.MathUtils.degToRad(spin) + SPIN0; (u as any).uRotP.value = (u as any).uRotC.value = planet.rotation.y;
      camera.fov = 2 * THREE.MathUtils.radToDeg(Math.atan(18 / lens)); camera.aspect = 1; camera.updateProjectionMatrix(); camera.position.copy(pos); camera.lookAt(look);
      u.uCiv.value = 1; u.uOut.value = 0; return 0;
    }
    if (hold) { spin += dt * 0.02; u.uTime.value += dt; } else { t += dt; u.uTime.value += dt; lift = Math.max(0, lift - dt * 0.6); }
    u.uSun.value.copy(DAY).lerp(SUN, THREE.MathUtils.smoothstep(t, 0.2, 2.6)).normalize();
    planet.rotation.y = 0.6 + t * 0.035 + spin; clouds.rotation.y = planet.rotation.y * 1.1; (u as any).uRotP.value = planet.rotation.y; (u as any).uRotC.value = clouds.rotation.y;
    // civilisation spreads 0.8 -> 6.5 s, the blackout 7 -> 9.8 s
    u.uCiv.value = THREE.MathUtils.smoothstep(t, 0.6, 6.4);
    u.uOut.value = THREE.MathUtils.smoothstep(t, 7.0, 9.8);
    // uOutAt is in planet space: keep it facing the camera side as the planet turns
    const tf = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const fit = Math.max(1 / (0.9 * tf * camera.aspect), 1 / (0.62 * tf));
    let r = fit * (1.12 - t * 0.012) * (1 + 0.2 * lift);
    // the end: fall through the atmosphere toward the valley (the white of the clouds hands over to the arrival)
    const dive = THREE.MathUtils.smoothstep(t, 9.8, DUR); r = THREE.MathUtils.lerp(r, 1.03, dive * dive);
    camera.position.set(Math.sin(-0.5 + t * 0.02) * r, 0.55 - t * 0.02, Math.cos(-0.5 + t * 0.02) * r); camera.lookAt(0, lift * (1 - dive), 0);
    if (t < 7) { planet.updateMatrixWorld(); const dir = camera.position.clone().normalize().add(new THREE.Vector3(-0.25, 0.1, 0)).normalize(); u.uOutAt.value.copy(planet.worldToLocal(dir)).normalize(); }
    return t;
  }
  return { scene, camera, update, DUR, planet, clouds, u: u as typeof u & Record<'uRotP' | 'uRotC', { value: number }>, years: () => Math.round(u.uCiv.value * 6000 / 10) * 10, out: () => u.uOut.value };
}
