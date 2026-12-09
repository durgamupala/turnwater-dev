// Realistic sea, sky and rain for Turnwater. One sky function is shared by the sky dome and the water's reflection,
// so what the sea mirrors is exactly what is overhead. Waves: a storm spectrum of Gerstner waves (analytic normals and
// crest folding), plus the player's simulated water on top. Shading: Schlick Fresnel for water (F0 = 0.02), GGX sun
// highlight, light through thin crests, foam where crests fold and where the player piles water.

const common = /* glsl */ `
uniform float uTime;
uniform float uFlash;
uniform float uRewind;
uniform vec3 uSun;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 6; i++) { s += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; } return s; }
vec3 skyColor(vec3 d) {
  float y = d.y;
  vec3 zenith = vec3(0.045, 0.06, 0.08), horizon = vec3(0.30, 0.31, 0.32);
  vec3 col = mix(horizon, zenith, pow(clamp(y, 0.0, 1.0), 0.45));
  float sunD = max(dot(d, uSun), 0.0);
  col += vec3(0.95, 0.62, 0.32) * exp(-max(y, 0.0) * 10.0) * (0.1 + 0.5 * pow(sunD, 6.0));
  if (y > -0.02) {
    vec2 cp = d.xz / (max(y, 0.0) + 0.12) * 0.9 + vec2(uTime * 0.012, uTime * 0.005);
    float base = fbm(cp), detail = fbm(cp * 3.1 + 7.0);
    float dens = smoothstep(0.32, 0.72, base * 0.75 + detail * 0.35);
    float lit = clamp(fbm(cp + uSun.xz * 0.35) - base + 0.55, 0.0, 1.0);
    vec3 cloud = mix(vec3(0.05, 0.065, 0.085), vec3(0.42, 0.43, 0.44), lit * 0.75);
    cloud += vec3(1.0, 0.66, 0.36) * pow(sunD, 10.0) * 0.6 * lit;
    col = mix(col, cloud, dens * smoothstep(-0.02, 0.12, y));
    col += vec3(1.0, 0.8, 0.55) * pow(sunD, 1200.0) * 0.8 * (1.0 - dens);
  }
  col += vec3(0.55, 0.65, 0.85) * uFlash * (0.3 + 0.7 * smoothstep(0.0, 0.5, y));
  return col;
}
vec3 grade(vec3 col) {
  float grey = dot(col, vec3(0.3, 0.59, 0.11));
  return mix(col, vec3(grey) * vec3(0.82, 0.95, 1.12), uRewind * 0.85);
}
`;

export const waterVert = /* glsl */ `
uniform sampler2D uSim;
uniform float uSize;
uniform float uTime;
uniform float uStorm;
varying vec3 vWorld;
varying vec3 vNormal;
varying float vSim;
varying vec2 vFlow;
varying float vFold;
varying float vSwell;

void wave(vec2 p, vec2 dir, float amp, float wl, float steep, inout vec3 disp, inout vec3 dx, inout vec3 dz) {
  float k = 6.2831853 / wl, c = sqrt(9.81 / k);
  float f = k * (dot(dir, p) - c * uTime);
  float q = steep / (k * amp * 8.0 + 1e-4);
  float s = sin(f), co = cos(f);
  disp += vec3(q * amp * dir.x * co, amp * s, q * amp * dir.y * co);
  dx += vec3(-q * amp * dir.x * dir.x * k * s, amp * dir.x * k * co, -q * amp * dir.x * dir.y * k * s);
  dz += vec3(-q * amp * dir.x * dir.y * k * s, amp * dir.y * k * co, -q * amp * dir.y * dir.y * k * s);
}

float simH(vec2 xz) {
  vec2 uv = xz / uSize + 0.5;
  if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) return 0.0;
  vec2 e = smoothstep(0.0, 0.06, uv) * smoothstep(0.0, 0.06, 1.0 - uv);
  return texture2D(uSim, uv).r * e.x * e.y;
}

void main() {
  vec3 p = (modelMatrix * vec4(position, 1.0)).xyz;
  vec3 disp = vec3(0.0), dx = vec3(1.0, 0.0, 0.0), dz = vec3(0.0, 0.0, 1.0);
  float s = uStorm;
  wave(p.xz, normalize(vec2(1.0, 0.22)),  1.30 * s, 62.0, 0.55, disp, dx, dz);
  wave(p.xz, normalize(vec2(0.86, 0.5)),  0.85 * s, 41.0, 0.6, disp, dx, dz);
  wave(p.xz, normalize(vec2(0.95, -0.3)), 0.60 * s, 29.0, 0.65, disp, dx, dz);
  wave(p.xz, normalize(vec2(0.55, 0.83)), 0.42 * s, 19.0, 0.7, disp, dx, dz);
  wave(p.xz, normalize(vec2(1.0, 0.65)),  0.26 * s, 12.5, 0.7, disp, dx, dz);
  wave(p.xz, normalize(vec2(0.7, -0.7)),  0.17 * s, 8.3, 0.75, disp, dx, dz);
  wave(p.xz, normalize(vec2(0.2, 1.0)),   0.10 * s, 5.4, 0.75, disp, dx, dz);
  wave(p.xz, normalize(vec2(-0.4, 0.9)),  0.06 * s, 3.3, 0.8, disp, dx, dz);
  float h = simH(p.xz), e = 1.25;
  float hx = (simH(p.xz + vec2(e, 0.0)) - simH(p.xz - vec2(e, 0.0))) / (2.0 * e);
  float hz = (simH(p.xz + vec2(0.0, e)) - simH(p.xz - vec2(0.0, e))) / (2.0 * e);
  vec3 n = normalize(cross(dz, dx));
  n = normalize(n + vec3(-hx, 0.0, -hz) * 1.4);
  vFold = dx.x * dz.z - dx.z * dz.x;          // below 1: the surface is bunching up into a crest that may break
  vSwell = disp.y;
  p += disp; p.y += h;
  vec2 uv = p.xz / uSize + 0.5;
  vFlow = (uv.x > 0.0 && uv.y > 0.0 && uv.x < 1.0 && uv.y < 1.0) ? texture2D(uSim, uv).gb : vec2(0.0);
  vSim = h;
  vWorld = p;
  vNormal = n;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
`;

export const waterFrag = /* glsl */ common + `
uniform vec3 uCam;
uniform vec3 uFogColor;
uniform float uFogNear;
uniform float uFogFar;
varying vec3 vWorld;
varying vec3 vNormal;
varying float vSim;
varying vec2 vFlow;
varying float vFold;
varying float vSwell;

vec2 cellD(vec2 p) {
  vec2 i = floor(p), f = fract(p); float d1 = 8.0, d2 = 8.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 g = vec2(float(x), float(y)), o = vec2(hash(i + g), hash(i + g + 31.7));
    o = 0.5 + 0.45 * sin(uTime * 0.6 + 6.2831 * o);
    float d = length(g + o - f);
    if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
  }
  return vec2(d1, d2);
}

void main() {
  float dist = length(uCam - vWorld);
  vec3 n = normalize(vNormal);
  float near = 1.0 - smoothstep(20.0, 140.0, dist);
  vec2 rp = vWorld.xz * 0.55 + uTime * vec2(0.5, 0.21), rq = vWorld.xz * 1.9 - uTime * vec2(0.3, 0.6);
  vec2 rip = (vec2(noise(rp), noise(rp + 17.0)) - 0.5) * 0.22 + (vec2(noise(rq), noise(rq + 9.0)) - 0.5) * 0.12;
  n = normalize(n + vec3(rip.x, 0.0, rip.y) * near);
  vec3 V = normalize(uCam - vWorld);
  float NoV = max(dot(n, V), 0.0);
  float F = 0.02 + 0.98 * pow(1.0 - NoV, 5.0);
  vec3 R = reflect(-V, n); R.y = abs(R.y);
  vec3 refl = skyColor(R);
  float lift = clamp(vSim * 0.35 + vSwell * 0.22 + 0.3, 0.0, 1.0);
  vec3 body = mix(vec3(0.008, 0.035, 0.05), vec3(0.03, 0.15, 0.16), lift);
  float sss = pow(clamp(dot(V, -uSun) * 0.5 + 0.5, 0.0, 1.0), 4.0) * smoothstep(0.1, 1.4, vSwell + vSim);
  body += vec3(0.05, 0.26, 0.22) * sss;
  vec3 col = mix(body, refl, F);
  vec3 H = normalize(uSun + V); float NoH = max(dot(n, H), 0.0), a2 = 0.02;
  float D = a2 / (3.14159 * pow(NoH * NoH * (a2 - 1.0) + 1.0, 2.0));
  col += vec3(1.0, 0.82, 0.6) * D * F * 0.35;
  // Foam: dense where a crest folds or the player piles water, then torn into irregular lace as it spreads.
  vec2 fp = vWorld.xz * 0.6;
  fp += vec2(fbm(fp * 0.7 + uTime * 0.1), fbm(fp * 0.7 + 5.2 - uTime * 0.08)) * 2.2;   // warp: no regular cells
  vec2 cc = cellD(fp);
  float edges = 1.0 - smoothstep(0.02, 0.16, cc.y - cc.x);
  float fold = smoothstep(0.75, 0.3, vFold);
  float piled = smoothstep(0.8, 2.0, vSim);
  float source = clamp(fold * 0.8 + piled, 0.0, 1.0);
  float tear = smoothstep(0.35, 0.75, fbm(vWorld.xz * 0.35 - uTime * 0.05));
  float foam = source * mix(edges * 0.8, 1.0, source * source * 0.6) * (0.4 + 0.6 * tear);
  col = mix(col, vec3(0.74, 0.79, 0.8) * (0.7 + 0.3 * NoV), clamp(foam, 0.0, 0.85));
  float sp = length(vFlow);
  if (sp > 0.08) {
    vec2 d = vFlow / sp;
    vec2 q = vec2(dot(vWorld.xz, d), dot(vWorld.xz, vec2(-d.y, d.x)));
    float streak = smoothstep(0.62, 1.0, noise(vec2(q.x * 0.3 - uTime * sp * 0.8, q.y * 2.6)));
    col += vec3(0.91, 0.62, 0.24) * streak * smoothstep(0.08, 2.0, sp) * 0.55;
  }
  float fogF = 1.0 - exp(-max(dist - uFogNear, 0.0) / (uFogFar - uFogNear) * 2.2);
  col = mix(col, uFogColor, clamp(fogF, 0.0, 1.0));
  gl_FragColor = vec4(grade(col), 1.0);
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

export const skyFrag = /* glsl */ common + `
varying vec3 vDir;
void main() { gl_FragColor = vec4(grade(skyColor(normalize(vDir))), 1.0); }
`;

export const rainVert = /* glsl */ `
attribute float aSeed;
attribute float aTop;
uniform float uTime;
uniform vec3 uCenter;
varying float vA;
void main() {
  vec3 p = position;
  float fall = mod(p.y - uTime * 30.0 * (0.8 + aSeed * 0.4), 60.0);
  p.y = fall + aTop * 1.4;
  p.x += uCenter.x + p.y * 0.22; p.z += uCenter.z;
  vA = (0.07 + 0.13 * aSeed) * (0.4 + 0.6 * aTop);
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
`;
export const rainFrag = /* glsl */ `
varying float vA;
void main() { gl_FragColor = vec4(0.72, 0.78, 0.84, vA); }
`;
