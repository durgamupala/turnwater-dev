import * as THREE from 'three';

// Year 0: the river mouth where Veyra's first people live. A heightfield valley: hills inland, a river winding down to
// the sea, a low gravel bank at the bend where the camp sits, a beach and the open sea to the south (+z).
export const RIVER = (z: number) => Math.sin(z * 0.018) * 26 - 8;          // river centre x for a given z
export function groundHeight(x: number, z: number) {
  const n = (a: number, b: number) => Math.sin(a) * Math.cos(b);
  const dx = x - RIVER(z);
  const valley = Math.min(1, Math.abs(dx) / 70);
  let h = -2.2 + 2.6 * Math.min(1, Math.abs(dx) / 18) + 14 * valley * valley;           // bed, banks, valley sides
  h += 3.2 * n(x * 0.031, z * 0.027) + 1.4 * n(x * 0.083 + 1.7, z * 0.071) + 0.5 * n(x * 0.21, z * 0.19 + 2.1);
  const sea = THREE.MathUtils.smoothstep(z, 40, 110);                                        // land falls into the sea
  h = h * (1 - sea) + (-4 - (z - 110) * 0.05) * sea;
  const camp = Math.exp(-((x - CAMP.x) ** 2 + (z - CAMP.z) ** 2) / 900);                      // the camp's flat terrace
  h = h * (1 - camp) + 1.6 * camp;
  return h;
}
export const CAMP = new THREE.Vector3(18, 1.6, -6);

const groundVert = /* glsl */ `
varying vec3 vW; varying vec3 vN;
void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }
`;
const groundFrag = /* glsl */ `
uniform vec3 uSun; uniform vec3 uSunCol; uniform vec3 uSky; uniform vec3 uFog; uniform vec3 uCam; uniform float uFogFar; uniform float uWet;
varying vec3 vW; varying vec3 vN;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { s += a * noise(p); p *= 2.07; a *= 0.5; } return s; }
void main() {
  vec3 n = normalize(vN);
  float slope = 1.0 - n.y, h = vW.y;
  float detail = fbm(vW.xz * 0.35), fine = fbm(vW.xz * 2.3);
  // Wet sand and mud near the water, grass on the banks, bare rock where it is steep, darker scrub higher up.
  vec3 sand = mix(vec3(0.42, 0.37, 0.29), vec3(0.55, 0.49, 0.38), fine);
  vec3 mud = mix(vec3(0.17, 0.14, 0.11), vec3(0.25, 0.21, 0.16), fine);
  vec3 grass = mix(vec3(0.16, 0.22, 0.09), vec3(0.27, 0.32, 0.13), detail) * (0.8 + 0.4 * fine);
  vec3 scrub = mix(vec3(0.12, 0.15, 0.08), vec3(0.2, 0.2, 0.12), detail);
  vec3 rock = mix(vec3(0.31, 0.3, 0.29), vec3(0.44, 0.42, 0.39), fbm(vW.xz * 0.9 + vW.y));
  vec3 c = mix(mud, sand, smoothstep(-0.5, 0.6, h) * (1.0 - smoothstep(0.6, 1.4, h)));
  c = mix(c, grass, smoothstep(0.9, 1.8, h + detail * 0.8));
  c = mix(c, scrub, smoothstep(7.0, 12.0, h + detail * 3.0));
  c = mix(c, rock, smoothstep(0.32, 0.5, slope + detail * 0.15));
  float wet = (1.0 - smoothstep(0.0, 1.2, h)) * 0.6 + uWet * 0.35;
  c *= 1.0 - wet * 0.45;
  float diff = max(dot(n, uSun), 0.0);
  vec3 lit = c * (uSunCol * diff * 0.9 + uSky * (0.55 + 0.45 * n.y));
  vec3 V = normalize(uCam - vW), H = normalize(uSun + V);
  lit += uSunCol * pow(max(dot(n, H), 0.0), 60.0) * wet * 0.5;
  float fogF = 1.0 - exp(-length(uCam - vW) / uFogFar * 2.0);
  gl_FragColor = vec4(mix(lit, uFog, clamp(fogF, 0.0, 1.0)), 1.0);
}
`;

export function makeGround(sun: THREE.Vector3, fog: THREE.Color, cam: THREE.Vector3) {
  const S = 420, R = 300;
  const g = new THREE.PlaneGeometry(S, S, R, R).rotateX(-Math.PI / 2);
  const p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) p.setY(i, groundHeight(p.getX(i), p.getZ(i)));
  g.computeVertexNormals();
  const m = new THREE.ShaderMaterial({ vertexShader: groundVert, fragmentShader: groundFrag, uniforms: {
    uSun: { value: sun }, uSunCol: { value: new THREE.Color(1.25, 0.92, 0.66) }, uSky: { value: new THREE.Color(0.46, 0.5, 0.56) },
    uFog: { value: fog }, uCam: { value: cam }, uFogFar: { value: 380 }, uWet: { value: 1 } } });
  return new THREE.Mesh(g, m);
}

// Trees on the valley sides: a trunk and layered crowns, instanced; placed away from the river and the camp.
export function makeTrees(count = 420) {
  const trunkG = new THREE.CylinderGeometry(0.12, 0.22, 3, 6).translate(0, 1.5, 0);
  const crownG = new THREE.ConeGeometry(1.6, 5.5, 7).translate(0, 5.2, 0);
  const trunks = new THREE.InstancedMesh(trunkG, new THREE.MeshStandardMaterial({ color: 0x3b2c20, roughness: 0.95 }), count);
  const crowns = new THREE.InstancedMesh(crownG, new THREE.MeshStandardMaterial({ color: 0x1d2a17, roughness: 0.9 }), count);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), pos = new THREE.Vector3();
  let n = 0, tries = 0;
  const rnd = mulberry(7);
  while (n < count && tries++ < count * 20) {
    const x = (rnd() - 0.5) * 380, z = -200 + rnd() * 250;
    const h = groundHeight(x, z);
    if (h < 2.5 || Math.abs(x - RIVER(z)) < 22 || Math.hypot(x - CAMP.x, z - CAMP.z) < 30) continue;
    const k = 0.7 + rnd() * 0.8;
    q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rnd() * 6.28); s.set(k, k * (0.85 + rnd() * 0.4), k);
    m.compose(pos.set(x, h - 0.2, z), q, s); trunks.setMatrixAt(n, m); crowns.setMatrixAt(n, m);
    crowns.setColorAt(n, new THREE.Color().setHSL(0.27 + rnd() * 0.06, 0.35, 0.1 + rnd() * 0.06));
    n++;
  }
  trunks.count = crowns.count = n;
  const g = new THREE.Group(); g.add(trunks, crowns); return g;
}

export function mulberry(a: number) {
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
