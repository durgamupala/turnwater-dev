// Water, sky and rain shaders for Turnwater (stylised, water-first look).

export const waterVert = /* glsl */ `
uniform sampler2D uSim;      // R = height from the simulation (m), G,B = current x,z
uniform float uSize;
uniform float uTime;
uniform float uStorm;        // 0 calm .. 1 full storm
varying vec3 vWorld;
varying vec3 vNormal;
varying float vSim;
varying vec2 vFlow;
varying float vCrest;

vec3 gerstner(vec2 p, vec2 dir, float amp, float wl, float speed, inout vec3 tangent, inout vec3 binormal) {
  float k = 6.2831853 / wl;
  float f = k * (dot(dir, p) - speed * uTime);
  float q = 0.55;
  tangent += vec3(-q * dir.x * dir.x * amp * k * sin(f), dir.x * amp * k * cos(f), -q * dir.x * dir.y * amp * k * sin(f));
  binormal += vec3(-q * dir.x * dir.y * amp * k * sin(f), dir.y * amp * k * cos(f), -q * dir.y * dir.y * amp * k * sin(f));
  return vec3(q * dir.x * amp * cos(f), amp * sin(f), q * dir.y * amp * cos(f));
}

float simH(vec2 xz) {
  vec2 uv = xz / uSize + 0.5;
  if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) return 0.0;
  return texture2D(uSim, uv).r;
}

void main() {
  vec3 p = (modelMatrix * vec4(position, 1.0)).xyz;
  vec3 t = vec3(1.0, 0.0, 0.0), b = vec3(0.0, 0.0, 1.0);
  float s = 0.35 + 0.65 * uStorm;
  vec3 g = vec3(0.0);
  g += gerstner(p.xz, normalize(vec2(1.0, 0.35)), 0.9 * s, 38.0, 6.0, t, b);
  g += gerstner(p.xz, normalize(vec2(0.6, 1.0)), 0.55 * s, 21.0, 4.6, t, b);
  g += gerstner(p.xz, normalize(vec2(-0.7, 0.4)), 0.28 * s, 11.0, 3.2, t, b);
  g += gerstner(p.xz, normalize(vec2(0.2, -1.0)), 0.14 * s, 5.5, 2.3, t, b);
  float h = simH(p.xz);
  float e = 1.25;
  float hx = (simH(p.xz + vec2(e, 0.0)) - simH(p.xz - vec2(e, 0.0))) / (2.0 * e);
  float hz = (simH(p.xz + vec2(0.0, e)) - simH(p.xz - vec2(0.0, e))) / (2.0 * e);
  vec3 n = normalize(cross(b, t));
  n = normalize(n + vec3(-hx, 0.0, -hz) * 1.6);
  p += g; p.y += h;
  vec2 uv = p.xz / uSize + 0.5;
  vFlow = (uv.x > 0.0 && uv.y > 0.0 && uv.x < 1.0 && uv.y < 1.0) ? texture2D(uSim, uv).gb : vec2(0.0);
  vSim = h;
  vCrest = g.y / (1.9 * s);
  vWorld = p;
  vNormal = n;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
`;

export const waterFrag = /* glsl */ `
uniform vec3 uSun;
uniform vec3 uCam;
uniform float uTime;
uniform float uFlash;
uniform float uRewind;
uniform vec3 uFogColor;
uniform float uFogNear;
uniform float uFogFar;
varying vec3 vWorld;
varying vec3 vNormal;
varying float vSim;
varying vec2 vFlow;
varying float vCrest;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void main() {
  vec3 n = normalize(vNormal);
  // Small ripples so the surface never looks plastic.
  vec2 rp = vWorld.xz * 0.9 + uTime * vec2(0.6, 0.3);
  n = normalize(n + vec3(noise(rp) - 0.5, 0.0, noise(rp + 17.0) - 0.5) * 0.08);
  vec3 V = normalize(uCam - vWorld);
  float fres = pow(1.0 - max(dot(n, V), 0.0), 4.0);
  vec3 deep = vec3(0.02, 0.09, 0.13);
  vec3 shallow = vec3(0.12, 0.52, 0.50);     // sea glass
  float lift = clamp(vSim * 0.45 + vCrest * 0.35, 0.0, 1.0);
  vec3 col = mix(deep, shallow, lift * 0.85 + 0.08);
  // Light passing through raised water (subsurface glow on crests).
  float sss = pow(max(dot(V, -uSun), 0.0), 3.0) * lift;
  col += vec3(0.12, 0.45, 0.38) * sss * 1.4;
  vec3 sky = mix(vec3(0.14, 0.18, 0.22), vec3(0.46, 0.5, 0.53), clamp(reflect(-V, n).y, 0.0, 1.0));
  col = mix(col, sky, fres * 0.85);
  vec3 H = normalize(uSun + V);
  col += vec3(1.0, 0.78, 0.48) * pow(max(dot(n, H), 0.0), 900.0) * 0.9;
  // Foam where the player raised water or swell breaks.
  vec2 fp = vWorld.xz * vec2(0.9, 3.2) + uTime * vec2(0.3, 0.9);
  float foamN = noise(fp) * 0.6 + noise(fp * 2.7) * 0.4;
  float foam = smoothstep(0.85, 1.8, vSim + foamN * 0.9) * (0.35 + 0.65 * foamN) + smoothstep(0.82, 1.05, vCrest + foamN * 0.3) * 0.35 * foamN;
  col = mix(col, vec3(0.80, 0.88, 0.90), clamp(foam, 0.0, 0.8));
  // The current the player leads glows warm amber in streaks that run along the flow.
  float sp = length(vFlow);
  if (sp > 0.05) {
    vec2 d = vFlow / sp;
    vec2 q = vec2(dot(vWorld.xz, d), dot(vWorld.xz, vec2(-d.y, d.x)));
    float streak = smoothstep(0.55, 1.0, noise(vec2(q.x * 0.35 - uTime * sp * 0.9, q.y * 2.2)));
    col += vec3(0.91, 0.64, 0.24) * streak * smoothstep(0.05, 1.6, sp) * 0.9;
  }
  col += vec3(0.55, 0.65, 0.8) * uFlash * 0.35;
  float fogF = smoothstep(uFogNear, uFogFar, length(uCam - vWorld));
  col = mix(col, uFogColor, fogF);
  float grey = dot(col, vec3(0.3, 0.59, 0.11));
  col = mix(col, vec3(grey) * vec3(0.85, 0.95, 1.1), uRewind * 0.8);
  gl_FragColor = vec4(col, 1.0);
}
`;

export const skyVert = /* glsl */ `
varying vec3 vDir;
void main() {
  vDir = normalize(position);
  vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  gl_Position = p.xyww;
}
`;

export const skyFrag = /* glsl */ `
uniform float uTime;
uniform float uFlash;
uniform float uRewind;
uniform vec3 uSun;
varying vec3 vDir;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { s += a * noise(p); p *= 2.03; a *= 0.5; } return s; }
void main() {
  vec3 d = normalize(vDir);
  float y = max(d.y, 0.0);
  vec3 col = mix(vec3(0.16, 0.2, 0.24), vec3(0.03, 0.05, 0.08), pow(y, 0.6));
  // Low warm band at the horizon: the storm's far edge, where the light gets through.
  col += vec3(0.91, 0.64, 0.24) * exp(-abs(d.y) * 14.0) * 0.38;
  vec2 cp = d.xz / (d.y + 0.18) * 1.4 + vec2(uTime * 0.03, uTime * 0.012);
  float c = fbm(cp);
  float c2 = fbm(cp * 2.3 + 4.0);
  vec3 cloud = mix(vec3(0.05, 0.07, 0.1), vec3(0.3, 0.33, 0.37), c2);
  float dens = smoothstep(0.25, 0.65, c) * smoothstep(-0.05, 0.25, d.y);
  col = mix(col, cloud, dens * 0.9);
  // A break in the cloud where the low sun shows.
  float sunD = max(dot(d, uSun), 0.0);
  col += vec3(1.0, 0.74, 0.42) * pow(sunD, 900.0) * 1.1 * (1.0 - dens);
  col += vec3(0.91, 0.6, 0.3) * pow(sunD, 40.0) * 0.12 * (1.0 - dens * 0.7);
  col += vec3(0.6, 0.7, 0.9) * uFlash * (0.4 + dens);
  float grey = dot(col, vec3(0.3, 0.59, 0.11));
  col = mix(col, vec3(grey) * vec3(0.85, 0.95, 1.1), uRewind * 0.8);
  gl_FragColor = vec4(col, 1.0);
}
`;

export const rainVert = /* glsl */ `
attribute float aSeed;
attribute float aTop;
uniform float uTime;
uniform vec3 uCenter;
varying float vA;
void main() {
  vec3 p = position;
  float fall = mod(p.y - uTime * 34.0 * (0.8 + aSeed * 0.4), 60.0);
  p.y = fall + aTop * 1.6;
  p.x += uCenter.x + p.y * 0.22; p.z += uCenter.z;
  vA = 0.1 + 0.2 * aSeed;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
`;
export const rainFrag = /* glsl */ `
varying float vA;
void main() { gl_FragColor = vec4(0.75, 0.82, 0.88, vA); }
`;
