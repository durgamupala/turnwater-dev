import * as THREE from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { hookAir } from './cine';
import type { Crowd } from './crowd';

/* FILM ARMY (behind ?film): soldiers path-traced offline in thick wool (tools/pipes/impostor/soldier.py), drawn as one quad each.
   It takes over the soldiers of a Crowd without touching its rules: it reads where each stands and what he does, and draws one
   of four men (build, coat, hat, kit) with his own size, cloth shade, mirrored or not, pose, step and place in the rank.
   One draw for all of them, one for their shadows, one for the trodden ground. The sheet holds, per texel, how much of each
   light reaches the cloth, so the game's own sun, fill and sky light them.
     filmArmy(crowd, scene, { ground: on, sun: st.lightDir, renderer, skip: riders.ids }) */
interface Meta { k: number; scale: number; cy: number; pitch: [number, number]; tile: number; gain: number; lift: number[]; back: number[] }
export interface FilmOpts { ground: (x: number, z: number) => number; sun: THREE.Vector3; renderer: THREE.WebGLRenderer; /** crowd ids left as meshes (riders) */ skip?: number[]; max?: number }
const NA = 12, NF = 24, STEP = 1.2;   // metres walked in one turn of the march clip
const hash = (i: number, n: number) => { const s = Math.sin(i * 12.9898 + n * 78.233) * 43758.5453; return s - Math.floor(s); };

const HEAD = /* glsl */ `
  uniform vec4 uCE; uniform float uS, uCY; attribute vec4 iPos, iAct, iTint; varying vec3 vO0, vD0, vO1, vD1; varying vec4 vK; varying vec3 vUp; varying vec4 vTint; varying float vMir;
  vec3 fF(float a, vec2 e){ return vec3(sin(a) * e.x, e.y, cos(a) * e.x); } vec3 fR(float a){ return vec3(cos(a), 0.0, -sin(a)); } vec3 fU(float a, vec2 e){ return vec3(-e.y * sin(a), e.x, -e.y * cos(a)); }
  // iPos: feet, height scale.  iAct: yaw, man, frame, mirrored (sign) and girth
  vec3 filmQuad(vec3 to, vec3 eyeRay, float grow) {
    float s = iPos.w, cy = cos(iAct.x), sy = sin(iAct.x), g = abs(iAct.w); vMir = sign(iAct.w); vec3 cW = iPos.xyz + vec3(0.0, uCY * s, 0.0), rt = normalize(vec3(to.z, 0.0, -to.x)), up = cross(to, rt), off = (rt * position.x + up * position.y) * uS * s * grow, wp = cW + off;
    mat3 M = mat3(cy, 0.0, sy, 0.0, 1.0, 0.0, -sy, 0.0, cy); vec3 G = vec3(vMir / g, 1.0, 1.0 / g), o = M * off / s * G, d = M * (eyeRay.y > 90.0 ? wp - cameraPosition : -to) / s * G, l = M * to * G;
    float hi = step(0.515 + 0.10 * (iTint.w - 0.5), to.y); vec2 e = mix(uCE.xy, uCE.zw, hi);   // each man changes to the high view at his own angle
    float az = mod(atan(l.x, l.z), 6.2831853) / 6.2831853 * ${NA}.0, k0 = min(floor(az), ${NA - 1}.0), a0 = k0 / ${NA}.0 * 6.2831853, a1 = (k0 + 1.0) / ${NA}.0 * 6.2831853;
    vO0 = vec3(dot(o, fR(a0)), dot(o, fU(a0, e)), dot(o, fF(a0, e))); vD0 = vec3(dot(d, fR(a0)), dot(d, fU(a0, e)), dot(d, fF(a0, e))); vO1 = vec3(dot(o, fR(a1)), dot(o, fU(a1, e)), dot(o, fF(a1, e))); vD1 = vec3(dot(d, fR(a1)), dot(d, fU(a1, e)), dot(d, fF(a1, e)));
    float c = iAct.y * ${NA}.0; vK = vec4(c + k0, c + mod(k0 + 1.0, ${NA}.0), az - k0, iAct.z + hi * ${NF}.0); vTint = iTint; return wp; }`;
const TAPS = /* glsl */ `
  uniform sampler2D tA, tB, tC; uniform float uS, uK, uT; varying vec3 vO0, vD0, vO1, vD1; varying vec4 vK; varying vec3 vUp; varying vec4 vTint; varying float vMir;
  vec2 cell(vec2 p, float k, float f){ return (vec2(k, f) + clamp(vec2(p.x, -p.y) / uS + 0.5, 0.7 / uT, 1.0 - 0.7 / uT)) / 48.0; }
  float err(vec3 O, vec3 D, float h, float k, float f){ return h - (textureLod(tC, cell(O.xy + D.xy * ((O.z - h) / -D.z), k, f), 0.0).a - 0.5) * uS; }
  // walk the view ray into the stored depth, near to far; a crossing that lands on nothing is passed through
  bool march(vec3 O, vec3 D, float k, float f, out float t){
    float h = 0.55 * uS * 0.8, st = h * 2.0 / 7.0, h1 = h, e1 = 1.0; for (int i = 0; i <= 7; i++) { float e = err(O, D, h, k, f); if (e <= 0.0 && e1 > 0.0) { float m = mix(h1, h, clamp(e1 / max(e1 - e, 1e-4), 0.0, 1.0)), em = err(O, D, m, k, f); m = em > 0.0 ? mix(m, h, clamp(em / max(em - e, 1e-4), 0.0, 1.0)) : mix(h1, m, clamp(e1 / max(e1 - em, 1e-4), 0.0, 1.0)); t = (O.z - m) / -D.z; if (textureLod(tA, cell(O.xy + D.xy * t, k, f), 0.0).a > 0.2) return true; } h1 = h; e1 = e; h -= st; }
    t = O.z / -D.z; return false; }`;

export async function filmArmy(crowd: Crowd, scene: THREE.Scene, o: FilmOpts) {
  const name = 'film/army'; const m = await (await fetch(name + '.json')).json() as Meta;
  const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(o.renderer), [tA, tB, tC] = await Promise.all(['A', 'B', 'C'].map((c) => kt.loadAsync(`${name}_${c}.ktx2`))); kt.dispose();
  for (const t of [tA, tB, tC]) { t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.colorSpace = t === tA ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.needsUpdate = true; }
  const c = crowd as unknown as { max: number; top: number; P: Float32Array; Q: Float32Array; kind: Uint8Array; clip: Uint8Array; size: Float32Array; col: Float32Array; fxv: Float32Array; ids: Record<string, number>; rim: { value: THREE.Vector3 } };
  const max = o.max ?? c.max, geo = new THREE.InstancedBufferGeometry(); { const g = new THREE.PlaneGeometry(1, 1); geo.setIndex(g.index); geo.setAttribute('position', g.getAttribute('position')); geo.setAttribute('normal', g.getAttribute('normal')); geo.setAttribute('uv', g.getAttribute('uv')); }
  const attr = (n: string) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); a.setUsage(THREE.DynamicDrawUsage); geo.setAttribute(n, a); return a; }, aPos = attr('iPos'), aAct = attr('iAct'), aTint = attr('iTint'); geo.instanceCount = 0;
  const r0 = THREE.MathUtils.degToRad(m.pitch[0]), r1 = THREE.MathUtils.degToRad(m.pitch[1]), u = { tA: { value: tA }, tB: { value: tB }, tC: { value: tC }, uS: { value: m.scale }, uCY: { value: m.cy }, uK: { value: m.k * m.gain }, uT: { value: m.tile }, uCE: { value: new THREE.Vector4(Math.cos(r0), Math.sin(r0), Math.cos(r1), Math.sin(r1)) }, uSunW: { value: o.sun } };

  const mat = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }); mat.alphaToCoverage = true; mat.shadowSide = THREE.DoubleSide; mat.name = 'filmarmy';
  mat.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, u);
    sh.vertexShader = 'uniform vec3 uSunW;\n' + HEAD + '\n' + sh.vertexShader
      .replace('#include <beginnormal_vertex>', 'vec3 to = normalize(cameraPosition - iPos.xyz - vec3(0.0, uCY * iPos.w, 0.0)), wp = filmQuad(to, vec3(0.0, 100.0, 0.0), 1.02); vUp = (viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz; vec3 objectNormal = vec3(0.0, 1.0, 0.0);')
      .replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal = (viewMatrix * vec4(to, 0.0)).xyz;').replace('#include <begin_vertex>', 'vec3 transformed = wp;')
      .replace('#include <worldpos_vertex>', 'vec4 worldPosition = vec4(iPos.xyz + vec3(0.0, 1.35 * iPos.w, 0.0) + uSunW * 0.55 + (wp - iPos.xyz) * 0.35, 1.0);');   // shaded by a neighbour or a wall between him and the sun, never by his own card
    sh.fragmentShader = TAPS + 'uniform mat4 projectionMatrix; vec4 gB, gC; vec3 gCol; float gT;\n' + sh.fragmentShader
      .replace('#include <map_fragment>', /* glsl */ `
        vec2 g0 = vec2(vO0.x, -vO0.y) / uS / 48.0, gx = dFdx(g0) * 0.5, gy = dFdy(g0) * 0.5; float t0, t1, m1 = smoothstep(0.25, 0.75, vK.z); bool h0 = m1 < 0.995 && march(vO0, vD0, vK.x, vK.w, t0), h1 = m1 > 0.005 && march(vO1, vD1, vK.y, vK.w, t1); if (!h0) t0 = vO0.z / -vD0.z; if (!h1) t1 = vO1.z / -vD1.z;
        vec2 p0 = vO0.xy + vD0.xy * t0, p1 = vO1.xy + vD1.xy * t1, q0 = cell(p0, vK.x, vK.w), q1 = cell(p1, vK.y, vK.w); vec4 c0 = textureGrad(tA, q0, gx, gy), c1 = textureGrad(tA, q1, gx, gy); c0.a *= step(max(abs(p0.x), abs(p0.y)), uS * 0.49); c1.a *= step(max(abs(p1.x), abs(p1.y)), uS * 0.49);
        float al = max(c0.a * smoothstep(0.0, 0.5, 1.0 - m1), c1.a * smoothstep(0.0, 0.5, m1)), wa = clamp(m1 * c1.a / max(m1 * c1.a + (1.0 - m1) * c0.a, 1e-3), 0.0, 1.0), cov = clamp((al - 0.42) / max(fwidth(al), 0.3) + 0.5, 0.0, 1.0); if (cov < 0.08) discard;
        gB = mix(textureGrad(tB, q0, gx, gy), textureGrad(tB, q1, gx, gy), wa); gC = mix(textureGrad(tC, q0, gx, gy), textureGrad(tC, q1, gx, gy), wa); gB *= gB; gC.xyz *= gC.xyz; { float sm = gB.x + gB.y + gB.z + gB.w + gC.y + gC.z; gB /= sm; gC.yz /= sm; gC.x *= 4.0; } if (vMir < 0.0) gB.xy = gB.yx; gT = wa < 0.5 ? t0 : t1;
        // the coat was filmed in a key green: take the green out, put this man's cloth in
        vec3 k = mix(c0.rgb, c1.rgb, wa); float w = max(k.g - max(k.r * 0.85, k.b), 0.0); k.g -= w; k = max(k - w * 0.099, 0.0); gCol = (k * (0.55 + 0.7 * vTint.w) + w * 2.1 * vTint.rgb) * uK; diffuseColor = vec4(gCol, cov);`)
      .replace('#include <lights_physical_pars_fragment>', /* glsl */ `#include <lights_physical_pars_fragment>
        void RE_Direct_Film(const in IncidentLight dl, const in vec3 gp, const in vec3 gn, const in vec3 gv, const in vec3 gcn, const in PhysicalMaterial material, inout ReflectedLight rl){
          vec3 U = normalize(vUp), Z = normalize(gv - U * dot(gv, U)), X = cross(U, Z), l = vec3(dot(dl.direction, X), dot(dl.direction, U), dot(dl.direction, Z)), w = l * l; rl.directDiffuse += dl.color * gCol * (w.x * (l.x > 0.0 ? gB.x : gB.y) + w.y * (l.y > 0.0 ? gB.z : 0.0) + w.z * (l.z > 0.0 ? gB.w : gC.x)) * RECIPROCAL_PI; }
        void RE_IndirectDiffuse_Film(const in vec3 irr, const in vec3 gp, const in vec3 gn, const in vec3 gv, const in vec3 gcn, const in PhysicalMaterial material, inout ReflectedLight rl){
          #ifdef USE_ENVMAP
          vec3 U = normalize(vUp), Z = normalize(gv - U * dot(gv, U)); rl.indirectDiffuse += gCol * (gC.y * getIBLIrradiance(normalize(U + Z)) + gC.z * getIBLIrradiance(normalize(Z - U))) * RECIPROCAL_PI;
          #endif
          rl.indirectDiffuse += gCol * irr * (gC.y + gC.z) * RECIPROCAL_PI; }
        #undef RE_Direct
        #undef RE_IndirectDiffuse
        #undef RE_IndirectSpecular
        #define RE_Direct RE_Direct_Film
        #define RE_IndirectDiffuse RE_IndirectDiffuse_Film`)
      .replace('#include <dithering_fragment>', '#include <dithering_fragment>\n{ float z = -vViewPosition.z * (1.0 + gT); gl_FragDepth = clamp((projectionMatrix[2][2] * z + projectionMatrix[3][2]) / -z * 0.5 + 0.5, 0.0, 1.0); }'); };
  mat.customProgramCacheKey = () => 'filmarmy'; hookAir(mat);
  const depth = new THREE.ShaderMaterial({ uniforms: u, side: THREE.DoubleSide, vertexShader: HEAD + 'varying float vZ; void main(){ vec3 to = normalize(vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2])), wp = filmQuad(to, vec3(0.0), 1.08); if (vK.z > 0.5) { vO0 = vO1; vD0 = vD1; vK.x = vK.y; } vec4 mv = viewMatrix * vec4(wp, 1.0); vZ = mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: TAPS + 'uniform mat4 projectionMatrix; varying float vZ; void main(){ float t; if (!march(vO0, vD0, floor(vK.x + 0.5), floor(vK.w + 0.5), t)) discard; gl_FragDepth = clamp((projectionMatrix[2][2] * (vZ - t) + projectionMatrix[3][2]) * 0.5 + 0.5, 0.0, 1.0); gl_FragColor = vec4(1.0); }' });
  const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true; mesh.customDepthMaterial = depth; mesh.name = 'filmarmy';

  // where they stand the grass is trodden to mud, darkest right under the boots
  const tm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3, vertexShader: 'attribute vec4 iT; varying vec2 vU; varying vec3 vW; varying float vA; void main(){ vU = position.xz * 2.0; vA = iT.w; vec4 w = instanceMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `varying vec2 vU; varying vec3 vW; varying float vA; float h(vec2 p){ p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
      void main(){ float r = length(vU), a = n(vW.xz * 2.1 + 40.0), b = n(vW.xz * 7.0), s = n(vW.xz * 19.0); float mud = smoothstep(1.0, 0.35, r + (a - 0.5) * 0.7) * smoothstep(0.25, 0.65, a * 0.45 + b * 0.35 + s * 0.2) * vA * 0.7, foot = 0.5 * smoothstep(0.40, 0.02, r); vec3 c = mix(vec3(0.060, 0.044, 0.030), vec3(0.13, 0.098, 0.066), b * 0.6 + s * 0.4); float al = 1.0 - (1.0 - mud) * (1.0 - foot); gl_FragColor = vec4(mix(c, vec3(0.010, 0.010, 0.015), foot / max(al, 1e-3)), al); }` });
  const tg = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), iT = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); iT.setUsage(THREE.DynamicDrawUsage); tg.setAttribute('iT', iT); const trod = new THREE.InstancedMesh(tg, tm, max); trod.frustumCulled = false; trod.count = 0; trod.renderOrder = 1; scene.add(trod, mesh);

  // what each man remembers between frames
  const f = (n = 1) => new Float32Array(c.max * n), lx = f(), lz = f(), ly = f(), ph = f(), still = f(), going = f(), nrm = f(3), seen = new Uint8Array(c.max); const skip = new Set(o.skip ?? []), C = c.ids, LOAD = [17, 17, 14, 15, 14, 15, 14, 16, 16]; let t = 0; const M4 = new THREE.Matrix4(), N = new THREE.Vector3(), X = new THREE.Vector3(), Z = new THREE.Vector3();
  const loading = (i: number, w: number) => LOAD[Math.floor(((t / w + hash(i, 21)) % 1) * LOAD.length)];
  // the ground is dear to ask: each man asks where he stands every tenth frame and walks on that slope in between
  const gx = f(), gz = f(), gh = f(), asked = new Uint8Array(c.max); let tick = 0;
  const level = (i: number, x: number, z: number) => { const p = i * 3; if (!asked[i] || ((i + tick) % 10 === 0 && Math.abs(x - gx[i]) + Math.abs(z - gz[i]) > 0.15) || Math.abs(x - gx[i]) + Math.abs(z - gz[i]) > 2) { const h = o.ground(x, z); N.set(h - o.ground(x + 0.5, z), 0.5, h - o.ground(x, z + 0.5)).normalize(); nrm[p] = N.x; nrm[p + 1] = N.y; nrm[p + 2] = N.z; gx[i] = x; gz[i] = z; gh[i] = h; asked[i] = 1; } return gh[i] - ((x - gx[i]) * nrm[p] + (z - gz[i]) * nrm[p + 2]) / nrm[p + 1]; };
  const put = (dt: number) => { t += dt; tick++; let n = 0; const { P, Q } = c;
    for (let i = 0; i < c.top; i++) { if (c.kind[i] !== 0 || skip.has(i) || c.fxv[i] >= 254 * 65536) continue; const p = i * 3, qi = i * 4, k = c.clip[i], sz = c.size[i] * (0.96 + 0.09 * hash(i, 1)), man = Math.floor(hash(i, 2) * 4) % 4; let x = P[p], y = P[p + 1], z = P[p + 2], yaw: number, fr: number; if (y < -900) continue;
      if (k === C.Tumble) { // thrown: arms out going up, going over on the way down, then he lies there
        const a = Q[qi], b = Q[qi + 1], cc = Q[qi + 2], d = Q[qi + 3], h = 0.95 * c.size[i]; x += 2 * (a * b - d * cc) * h; y += (1 - 2 * (a * a + cc * cc)) * h; z += 2 * (b * cc + d * a) * h; const g = level(i, x, z), v = seen[i] ? y - ly[i] : 1; ly[i] = y; yaw = hash(i, 5) * 6.283 + (y > g + 0.4 ? t * (2 + 3 * hash(i, 6)) : 0);
        if (y < g + 0.4) { fr = hash(i, 7) < 0.55 ? 22 : 23; y = g; } else { fr = v > 0.02 ? 18 : y > g + 2.2 ? 20 : 21; y -= 0.75; } lx[i] = x; lz[i] = z; still[i] = 0; }
      else { yaw = 2 * Math.atan2(Q[qi + 1], Q[qi + 3]); const mv = seen[i] ? Math.hypot(x - lx[i], z - lz[i]) : 0, sp = dt > 1e-4 ? mv / dt : 0; lx[i] = x; lz[i] = z; ly[i] = y; ph[i] += mv > 3 ? 0 : mv / (STEP * sz); if (dt > 1e-4) going[i] += ((sp > 0.3 ? 1 : 0) - going[i]) * Math.min(1, dt * 8); still[i] = Math.min(1, Math.max(0, still[i] + (going[i] > 0.5 ? -dt : dt * 0.5))); if (!seen[i]) still[i] = 1;
        // no rank is ruled with a ruler
        const j = 0.31; x += (hash(i, 3) - 0.5) * 2 * j; z += (hash(i, 4) - 0.5) * 2 * j; y = level(i, x, z); yaw += (hash(i, 8) - 0.5) * (going[i] > 0.5 ? 0.16 : 0.5);
        const role = hash(i, 9), w = 7 + 5 * hash(i, 10);
        if (going[i] > 0.5) fr = Math.floor(((ph[i] + hash(i, 11)) % 1) * 8) % 8;
        else if (k === C.Aim || k === C.Fire) fr = role < 0.52 ? (k === C.Fire ? 12 : 11) : role < 0.70 ? 13 : role < 0.92 ? loading(i, w) : 10;
        else { const turn = Math.floor(t / w + role * 7), r = hash(i + turn * 57, 12); fr = r < 0.40 ? 10 : r < 0.60 ? 8 : r < 0.76 ? 9 : loading(i, w); } }
      if (k === C.Tumble && !seen[i]) level(i, x, z); seen[i] = 1;
      const g = (hash(i, 13) < 0.5 ? -1 : 1) * (0.95 + 0.12 * hash(i, 14)), fwd = m.back[fr] * sz; aPos.setXYZW(n, x + Math.sin(yaw) * fwd, y - 0.03 - m.lift[fr] * sz, z + Math.cos(yaw) * fwd, sz); aAct.setXYZW(n, yaw, man, fr, g);
      // cloth from one mill, faded by different weather
      const col = c.col[i * 2], R = Math.floor(col / 65536) / 255, G = (Math.floor(col / 256) % 256) / 255, B = (col % 256) / 255, v = 0.62 + 0.62 * hash(i, 15), fade = 0.12 * hash(i, 16) * hash(i, 17), l = (R * R + G * G + B * B) / 3 + 0.05; aTint.setXYZW(n, (R * R + (l - R * R) * fade * 2) * v, (G * G + (l - G * G) * fade * 2) * v, (B * B + (l - B * B) * fade * 2) * v, hash(i, 18));
      const air = k === C.Tumble && fr < 22, s = air ? 0.01 : 2.5; N.set(nrm[p], nrm[p + 1], nrm[p + 2]); X.set(N.y, -N.x, 0).normalize().multiplyScalar(s); Z.crossVectors(X, N).normalize().multiplyScalar(s); M4.makeBasis(X, N, Z); M4.setPosition(x, y + 0.05, z); trod.setMatrixAt(n, M4); iT.setW(n, still[i]); n++; }
    geo.instanceCount = n; trod.count = n; for (const a of [aPos, aAct, aTint, iT, trod.instanceMatrix]) { a.clearUpdateRanges(); a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; } mesh.visible = trod.visible = n > 0; };
  // the crowd keeps doing its sums; the men drawn here are only hidden from it while it fills its buffers
  const was = crowd.update.bind(crowd), held = new Uint8Array(c.max); crowd.update = (cam, dt, h) => { put(dt); held.set(c.kind); for (let i = 0; i < c.top; i++) if (c.kind[i] === 0 && !skip.has(i)) c.kind[i] = 255; was(cam, dt, h); c.kind.set(held); };
  return { mesh, trod };
}
