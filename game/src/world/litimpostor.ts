import * as THREE from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { url } from '../assets';

// FILM IMPOSTORS: a subject path-traced once offline (tools/pipes/impostor: real strands, translucent leaves) from A
// azimuths x F frames, drawn as one quad per instance. Three atlases:
//   A colour (sum of six light responses / k) + coverage;  B, C = the share of that colour that came from each light (sun
//   right / left / above / front, white sky, white ground) and, as a ratio, the sun from behind; C.a = depth.
// The game's own sun, moon and fire lights pick from those shares (ambient-cube weights: squared cosines, sum = 1), so the
// fur's own scatter, rim light and self-shadow are the path tracer's, at any time of day. The view ray is marched into
// the stored depth (10 steps) so two neighbouring views line up, and the true depth is written, so grass and people cut in
// front of and behind it correctly. It throws a real moving shadow (the silhouette the sun sees).
// Built on MeshStandardMaterial so fog, cascaded shadows (shadows.ts register) and every light come from the same code.
export interface FilmMeta { A: number; F: number; scale: number; cy: number; elev: number; k: number; tile: number; gain?: number }
const MARCH = /* glsl */`float st = uS / float(FSTEP), h = 0.5 * uS, h1 = h, e1 = 1.0; vec2 p; bool hit = false;
          // relief march, near to far; the stored depth carries on past the outline, so thin legs and horns are met too, and
          // a crossing that lands on nothing (coverage 0) is passed through to what stands behind it
          for (int i = 0; i <= FSTEP; i++) { float e = ERR(h);
            if (e <= 0.0 && e1 > 0.0) { float a = h1, ea = e1, b = h, eb = e, m = h; for (int j = 0; j < 2; j++) { m = mix(a, b, clamp(ea / max(ea - eb, 1e-4), 0.05, 0.95)); float em = ERR(m); if (em > 0.0) { a = m; ea = em; } else { b = m; eb = em; } }
              m = mix(a, b, clamp(ea / max(ea - eb, 1e-4), 0.0, 1.0)); t = (O.z - m) / -D.z; p = O.xy + D.xy * t;
              if (textureLod(tA, cell(p, k, f), 0.0).a > 0.12) { h = m; hit = true; break; } }
            h1 = h; e1 = e; h -= st; }
          if (!hit) h = 0.0;`;
const HEAD = /* glsl */`
        vec2 cell(vec2 p, float k, float f){ return (vec2(k, f) + clamp(vec2(p.x, -p.y) / uS + 0.5, 0.5 / FT, 1.0 - 0.5 / FT)) / vec2(FA, FF); }
        #define ERR(H) ((H) - (textureLod(tC, cell(O.xy + D.xy * ((O.z - (H)) / -D.z), k, f), 0.0).a - 0.5) * uS)
`;
const VIEW = /* glsl */`
  vec3 fF(float a){ return vec3(sin(a) * uCE.x, uCE.y, cos(a) * uCE.x); } vec3 fR(float a){ return vec3(cos(a), 0.0, -sin(a)); }
  vec3 fU(float a){ return vec3(-uCE.y * sin(a), uCE.x, -uCE.y * cos(a)); }\n`;
export class FilmImpostor {
  mesh: THREE.InstancedMesh; frame: THREE.InstancedBufferAttribute; u: Record<string, THREE.IUniform>;
  /** call once before loading .ktx2 atlases (the transcoder lives under public/basis) */
  static ktx: KTX2Loader | null = null; static useKtx(r: THREE.WebGLRenderer) { FilmImpostor.ktx ??= new KTX2Loader().setTranscoderPath(url('basis/')).detectSupport(r); }
  static async load(name: string, cap: number, opt: { shadow?: boolean; exactDepth?: boolean; blend?: boolean; steps?: number; ext?: string } = {}) {
    const m = await (await fetch(url(`film/${name}.json`))).json() as FilmMeta; const ext = opt.ext ?? (FilmImpostor.ktx ? 'ktx2' : 'png');
    const kt = ext === 'ktx2' ? FilmImpostor.ktx! : null, L = new THREE.TextureLoader(); const [a, b, c] = await Promise.all(['A', 'B', 'C'].map((n) => (kt ?? L).loadAsync(url(`film/${name}_${n}.${ext}`)) as Promise<THREE.Texture>));
    for (const t of [a, b, c]) { t.flipY = false; t.generateMipmaps = !kt; t.minFilter = THREE.LinearMipmapLinearFilter; t.colorSpace = THREE.NoColorSpace; t.anisotropy = 1; t.needsUpdate = true; } a.colorSpace = THREE.SRGBColorSpace;
    return new FilmImpostor(m, a, b, c, cap, opt);
  }
  constructor(public m: FilmMeta, a: THREE.Texture, b: THREE.Texture, c: THREE.Texture, cap: number, opt: { shadow?: boolean; exactDepth?: boolean; blend?: boolean; steps?: number } = {}) {
    const g = new THREE.PlaneGeometry(1, 1); this.frame = new THREE.InstancedBufferAttribute(new Float32Array(cap), 1); this.frame.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aFrame', this.frame);
    const e = THREE.MathUtils.degToRad(m.elev), dbg = Number(new URLSearchParams(location.search).get('fdbg') ?? 0);
    const u = this.u = { tA: { value: a }, tB: { value: b }, tC: { value: c }, uS: { value: m.scale }, uCY: { value: m.cy }, uK: { value: m.k }, uCE: { value: new THREE.Vector2(Math.cos(e), Math.sin(e)) }, uSunW: { value: new THREE.Vector3(0, 1, 0) }, uGain: { value: m.gain ?? 1 } };
    const defs = { FA: m.A.toFixed(1), FF: m.F.toFixed(1), FT: m.tile.toFixed(1), FSTEP: String(opt.steps ?? 10) };
    const mat = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }); mat.alphaToCoverage = true; mat.shadowSide = THREE.DoubleSide; mat.name = 'film';
    mat.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, u); sh.defines = { ...(sh.defines ?? {}) };
      const D = Object.entries(defs).map(([k, v]) => `#define ${k} ${v}\n`).join('') + (opt.exactDepth === false ? '' : '#define FDEPTH\n') + (opt.blend ? '#define FBLEND\n' : '');
      const V = 'varying vec3 vO0, vD0, vO1, vD1; varying vec4 vK; varying vec2 vFr; varying vec3 vUp;\n';
      sh.vertexShader = D + V + 'attribute float aFrame; uniform float uS, uCY; uniform vec2 uCE; uniform vec3 uSunW;\n' + VIEW + sh.vertexShader
        .replace('#include <beginnormal_vertex>', `
          vec3 iP = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz, iX = mat3(modelMatrix) * instanceMatrix[0].xyz; float iS = length(iX), yaw = atan(-iX.z, iX.x), cy = cos(yaw), sy = sin(yaw);
          vec3 cW = iP + vec3(0.0, uCY * iS, 0.0); vec3 to = normalize(cameraPosition - cW); vec3 rt = normalize(vec3(to.z, 0.0, -to.x)), up = cross(to, rt);
          vec3 wp = cW + (rt * position.x + up * position.y) * uS * iS * 1.04;
          float az = mod(atan(to.x, to.z) - yaw, 6.2831853) / 6.2831853 * FA; float k0 = floor(az);
          mat3 toM = mat3(cy, 0.0, sy, 0.0, 1.0, 0.0, -sy, 0.0, cy);   // world -> model turn (inverse yaw), columns
          vec3 o = toM * (wp - cW) / iS, d = toM * (wp - cameraPosition) / iS; float a0 = k0 / FA * 6.2831853, a1 = (k0 + 1.0) / FA * 6.2831853;
          vO0 = vec3(dot(o, fR(a0)), dot(o, fU(a0)), dot(o, fF(a0))); vD0 = vec3(dot(d, fR(a0)), dot(d, fU(a0)), dot(d, fF(a0)));
          vO1 = vec3(dot(o, fR(a1)), dot(o, fU(a1)), dot(o, fF(a1))); vD1 = vec3(dot(d, fR(a1)), dot(d, fU(a1)), dot(d, fF(a1)));
          vK = vec4(k0, mod(k0 + 1.0, FA), az - k0, 0.0); vFr = vec2(floor(aFrame), fract(aFrame)); vUp = (viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
          vec3 objectNormal = vec3(0.0, 1.0, 0.0);`)
        .replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal = (viewMatrix * vec4(to, 0.0)).xyz;')
        .replace('#include <project_vertex>', 'vec4 mvPosition = viewMatrix * vec4(wp, 1.0); gl_Position = projectionMatrix * mvPosition;')
        .replace('#include <worldpos_vertex>', 'vec4 worldPosition = vec4(wp + uSunW * uS * iS * 0.62, 1.0);');   // shadows are looked up a body's width nearer the sun: what others throw on it, never its own card's shadow
      sh.fragmentShader = D + V + `uniform sampler2D tA, tB, tC; uniform float uS, uK, uGain; uniform mat4 projectionMatrix;
        vec4 gB, gC; float gT;${HEAD}        void one(vec3 O, vec3 D, float k, float f, vec2 gx, vec2 gy, out vec4 c, out vec4 b, out vec4 cc, out float t){
          #if FSTEP > 0
          ${MARCH}
          #else
          float h = 0.0; vec2 p; bool hit = true;   // leafy crowns: the depth is too broken to march; the middle plane
          #endif
          t = (O.z - h) / -D.z; p = O.xy + D.xy * t; vec2 q = cell(p, k, f); c = textureGrad(tA, q, gx, gy); b = textureGrad(tB, q, gx, gy); cc = textureGrad(tC, q, gx, gy);
          vec2 inb = step(abs(p), vec2(uS * 0.5)); c.a *= inb.x * inb.y * (hit ? 1.0 : 0.0); }
        ` + sh.fragmentShader
        .replace('#include <map_fragment>', `
          vec2 g0 = vO0.xy / uS / vec2(FA, -FF); vec2 gx = dFdx(g0) * 0.7, gy = dFdy(g0) * 0.7;   // 0.7: a touch sharper than plain trilinear
          vec4 c0, b0, e0, c1, b1, e1; float t0, t1; float m1 = smoothstep(FSTEP > 0 ? 0.2 : 0.35, FSTEP > 0 ? 0.8 : 0.65, vK.z);
          one(vO0, vD0, vK.x, vFr.x, gx, gy, c0, b0, e0, t0); one(vO1, vD1, vK.y, vFr.x, gx, gy, c1, b1, e1, t1);
          #ifdef FBLEND
          { vec4 c2, b2, e2; float t2, f2 = mod(vFr.x + 1.0, FF); one(vO0, vD0, vK.x, f2, gx, gy, c2, b2, e2, t2); c0 = mix(c0, c2, vFr.y); b0 = mix(b0, b2, vFr.y); one(vO1, vD1, vK.y, f2, gx, gy, c2, b2, e2, t2); c1 = mix(c1, c2, vFr.y); b1 = mix(b1, b2, vFr.y); }
          #endif
          float a = max(c0.a * smoothstep(0.0, 0.5, 1.0 - m1), c1.a * smoothstep(0.0, 0.5, m1)), wa = clamp(m1 * c1.a / max(m1 * c1.a + (1.0 - m1) * c0.a, 1e-3), 0.0, 1.0);   // colour from whichever view has the surface here
          float cov = clamp((a - 0.5) / max(fwidth(a), 0.25) + 0.5, 0.0, 1.0); if (cov < 0.06) discard;
          diffuseColor = vec4(mix(c0.rgb, c1.rgb, wa) * uK * uGain, cov); gB = mix(b0, b1, wa); gC = mix(e0, e1, wa); gB *= gB; gC.xyz *= gC.xyz; gT = c0.a * (1.0 - m1) > c1.a * m1 ? t0 : t1;
          { float sm = gB.x + gB.y + gB.z + gB.w + gC.y + gC.z; gB /= sm; gC.yz /= sm; gC.x *= 4.0; }   // light from behind: a ratio to the colour (up to 4x), not a share of it`)
        .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
          void RE_Direct_Film(const in IncidentLight directLight, const in vec3 gp, const in vec3 gn, const in vec3 gv, const in vec3 gcn, const in PhysicalMaterial material, inout ReflectedLight reflectedLight){
            vec3 U = normalize(vUp), Z = normalize(gv - U * dot(gv, U)), X = cross(U, Z); vec3 l = vec3(dot(directLight.direction, X), dot(directLight.direction, U), dot(directLight.direction, Z)); vec3 w = l * l;
            float s = w.x * (l.x > 0.0 ? gB.x : gB.y) + w.y * (l.y > 0.0 ? gB.z : 0.0) + w.z * (l.z > 0.0 ? gB.w : gC.x / uGain);
            reflectedLight.directDiffuse += directLight.color * diffuseColor0 * s * RECIPROCAL_PI; }
          void RE_IndirectDiffuse_Film(const in vec3 irr, const in vec3 gp, const in vec3 gn, const in vec3 gv, const in vec3 gcn, const in PhysicalMaterial material, inout ReflectedLight reflectedLight){
            #ifdef USE_ENVMAP
            vec3 U = normalize(vUp), Z = normalize(gv - U * dot(gv, U));   // the half of the sky / ground on the side we see
            reflectedLight.indirectDiffuse += diffuseColor0 * (gC.y * getIBLIrradiance(normalize(U + Z)) + gC.z * getIBLIrradiance(normalize(Z - U))) * RECIPROCAL_PI;
            #endif
            reflectedLight.indirectDiffuse += diffuseColor0 * irr * (gC.y + gC.z) * RECIPROCAL_PI; }
          #undef RE_Direct
          #undef RE_IndirectDiffuse
          #undef RE_IndirectSpecular
          #define RE_Direct RE_Direct_Film
          #define RE_IndirectDiffuse RE_IndirectDiffuse_Film`)
        .replace('#include <lights_physical_fragment>', 'diffuseColor0 = diffuseColor.rgb;\n#include <lights_physical_fragment>')
        .replace('#include <logdepthbuf_fragment>', `#include <logdepthbuf_fragment>`)
        .replace('#include <dithering_fragment>', `#include <dithering_fragment>
          ${dbg === 1 ? 'gl_FragColor.rgb = vec3(fract(vK.x * 0.31), m1, 0.0);' : ''}
          #ifdef FDEPTH
          { float z = -vViewPosition.z * (1.0 + gT); gl_FragDepth = clamp((projectionMatrix[2][2] * z + projectionMatrix[3][2]) / -z * 0.5 + 0.5, 0.0, 1.0); }
          #endif`);
      sh.fragmentShader = sh.fragmentShader.replace('vec4 gB, gC;', 'vec3 diffuseColor0; vec4 gB, gC;');
    };
    mat.customProgramCacheKey = () => 'film' + JSON.stringify(defs) + JSON.stringify(opt) + dbg;
    this.mesh = new THREE.InstancedMesh(g, mat, cap); this.mesh.count = 0; this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.castShadow = opt.shadow !== false; this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.mesh.name = 'film';
    // the sun's shadow map sees the baked silhouette from the sun's own side (same march, so the shadow starts at the feet)
    const DV = Object.entries(defs).map(([k, v]) => `#define ${k} ${v}\n`).join('') + 'varying vec3 vO, vD; varying vec2 vKF; varying float vZ;\n';
    const dm = new THREE.ShaderMaterial({ uniforms: u, side: THREE.DoubleSide, vertexShader: DV + `attribute float aFrame; uniform float uS, uCY; uniform vec2 uCE;` + VIEW + `
        void main(){ vec3 iP = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz, iX = mat3(modelMatrix) * instanceMatrix[0].xyz; float iS = length(iX), yaw = atan(-iX.z, iX.x), cy = cos(yaw), sy = sin(yaw);
          vec3 to = normalize(vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2])), rt = normalize(vec3(to.z, 0.0, -to.x)), up = cross(to, rt); vec3 o = (rt * position.x + up * position.y) * uS * iS * 1.1, w = iP + vec3(0.0, uCY * iS, 0.0) + o;
          float k = mod(floor((atan(to.x, to.z) - yaw) / 6.2831853 * FA + 0.5), FA), a = k / FA * 6.2831853; mat3 toM = mat3(cy, 0.0, sy, 0.0, 1.0, 0.0, -sy, 0.0, cy); vec3 om = toM * o / iS, d = -(toM * to);
          vO = vec3(dot(om, fR(a)), dot(om, fU(a)), dot(om, fF(a))); vD = vec3(dot(d, fR(a)), dot(d, fU(a)), dot(d, fF(a))); vKF = vec2(k, floor(aFrame)); vec4 mv = viewMatrix * vec4(w, 1.0); vZ = mv.z; vD *= 1.0; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: DV + `uniform sampler2D tA, tC; uniform float uS; uniform mat4 projectionMatrix;` + HEAD + `void main(){ vec3 O = vO, D = vD; float k = floor(vKF.x + 0.5), f = floor(vKF.y + 0.5), t;
          #if FSTEP > 0
          ` + MARCH + `
          #else
          t = O.z / -D.z; vec2 p = O.xy + D.xy * t; bool hit = true;
          #endif

          if (!hit || texture2D(tA, cell(p, k, f)).a < 0.35) discard; gl_FragDepth = clamp((projectionMatrix[2][2] * (vZ - t) + projectionMatrix[3][2]) * 0.5 + 0.5, 0.0, 1.0); gl_FragColor = vec4(1.0); }` });
    this.mesh.customDepthMaterial = dm;
  }
  sun(dir: THREE.Vector3) { this.u.uSunW.value.copy(dir); }
  light(sky: { sunDir: THREE.Vector3 }) { this.sun(sky.sunDir); }
}
