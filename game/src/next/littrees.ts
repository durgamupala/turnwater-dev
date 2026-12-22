import * as THREE from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { hookAir } from './cine';

/* FILM TREES (behind ?film): the field's oaks and poplars as path-traced trees, one quad each, one draw. Leaves let the low
   sun through because the path tracer did it. It reads where fields.ts planted them and hides the leaf-card crowns and trunks. */
interface Meta { k: number; gain: number; pitch: [number, number]; trees: { scale: number; cy: number; h: number }[] }
export async function filmTrees(land: THREE.Group, scene: THREE.Scene, sun: THREE.Vector3, renderer: THREE.WebGLRenderer, extra: { at: number[]; y: (x: number, z: number) => number } | null = null) {
  const m = await (await fetch('film/trees.json')).json() as Meta, kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(renderer), [tA, tB, tC] = await Promise.all(['A', 'B', 'C'].map((c) => kt.loadAsync(`film/trees_${c}.ktx2`))); kt.dispose();
  for (const t of [tA, tB, tC]) { t.minFilter = THREE.LinearMipmapLinearFilter; t.colorSpace = t === tA ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.needsUpdate = true; }
  const kids = land.children as THREE.InstancedMesh[], cards = (o: THREE.InstancedMesh) => (o.isInstancedMesh ? o.geometry.getAttribute('position').count : 0), P: number[] = [], S: number[] = [], C: number[] = [], M = new THREE.Matrix4(), p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(), col = new THREE.Color(); let oaks = 0; const gone: THREE.Object3D[] = [];
  kids.forEach((o, n) => { const c = cards(o), oak = c === 256, pop = c === 184; if (!oak && !pop) return; gone.push(o); if (oak && ++oaks === 2) gone.push(kids[n + 1]);   // the trunks are planted right after the second oak
    for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, M); M.decompose(p, q, s); if (o.instanceColor) o.getColorAt(i, col); else col.set(1, 1, 1); const h = (k: number) => { const v = Math.sin(p.x * 12.99 + p.z * 78.23 + k * 37.7) * 43758.5; return v - Math.floor(v); };
      const t = pop ? 2 : h(1) < 0.42 ? 0 : h(1) < 0.8 ? 1 : 3, tall = (pop ? 11.5 : 9.8) * s.y * (0.8 + 0.5 * h(2)), l = Math.max(col.r, col.g, col.b); P.push(p.x, p.y - 0.15, p.z, tall / m.trees[t].h); S.push(t, h(3) * 6.283, h(4) < 0.5 ? -1 : 1, h(5)); const v = (pop ? 0.62 : 0.8) + 0.35 * h(6); C.push((0.55 + 0.75 * col.r / l) * v, (0.55 + 0.5 * col.g / l) * v, (0.5 + 0.5 * col.b / l) * v); } });
  // trees and hedge bushes from the survey (photoground.ts), at the height the lidar measured
  if (extra) for (let i = 0; i < extra.at.length; i += 3) { const [x, z, tall] = extra.at.slice(i, i + 3), h = (k: number) => { const v = Math.sin(x * 12.99 + z * 78.23 + k * 37.7) * 43758.5; return v - Math.floor(v); }, t = h(1) < 0.4 ? 0 : h(1) < 0.75 ? 1 : 3, low = tall < 5, v = (low ? 0.55 : 0.7) + 0.4 * h(6); P.push(x, extra.y(x, z) - (low ? tall * 0.22 : 0.15), z, tall * (low ? 1.25 : 1) / m.trees[t].h); S.push(t, h(3) * 6.283, h(4) < 0.5 ? -1 : 1, h(5)); C.push((0.95 + 0.3 * h(7)) * v, 0.95 * v, (0.7 + 0.2 * h(8)) * v); }
  for (let i = P.length - 4, j = i / 4; i >= 0; i -= 4, j--) if (!(P[i + 3] > 0.01)) { P.splice(i, 4); S.splice(j * 4, 4); C.splice(j * 3, 3); }
  // the land's mist is a few flat sheets: a crown that straddles one is half in haze, half out, so it steps behind the sheet
  for (const o of land.children as THREE.Mesh[]) { const w = (o.geometry as THREE.PlaneGeometry | undefined)?.parameters?.width, sm = o.material as THREE.ShaderMaterial; if (!w || !sm.isShaderMaterial || !sm.transparent) continue;
    for (let i = 0; i < P.length; i += 4) { const r = m.trees[S[i]].scale * P[i + 3] * 0.55, d = P[i + 2] - o.position.z; if (Math.abs(P[i] - o.position.x) < w / 2 + r && Math.abs(d) < r) P[i + 2] = o.position.z + r; } }
  const n = P.length / 4, geo = new THREE.InstancedBufferGeometry(), g = new THREE.PlaneGeometry(1, 1); geo.setIndex(g.index); for (const a of ['position', 'normal', 'uv']) geo.setAttribute(a, g.getAttribute(a)); geo.setAttribute('iP', new THREE.InstancedBufferAttribute(new Float32Array(P), 4)); geo.setAttribute('iS', new THREE.InstancedBufferAttribute(new Float32Array(S), 4)); geo.setAttribute('iC', new THREE.InstancedBufferAttribute(new Float32Array(C), 3)); geo.instanceCount = n;
  const u = { tA: { value: tA }, tB: { value: tB }, tC: { value: tC }, uT: { value: m.trees.map((t) => new THREE.Vector2(t.scale, t.cy)) }, uK: { value: m.k * m.gain }, uSunW: { value: sun } }, NT = m.trees.length;
  const QUAD = `uniform vec2 uT[${NT}]; attribute vec4 iP, iS; varying vec2 vQ; varying vec4 vC; varying float vM;
    vec3 quad(vec3 to){ vec2 T = uT[int(iS.x + 0.5)]; vec3 c = iP.xyz + vec3(0.0, T.y * iP.w, 0.0), rt = normalize(vec3(to.z, 0.0, -to.x)), up = cross(to, rt); float hi = step(0.40 + 0.08 * (iS.w - 0.5), to.y), az = mod((atan(to.x, to.z) - iS.y) * iS.z, 6.2831853) / 6.2831853 * 12.0, k = min(floor(az), 11.0); vM = iS.z; vQ = vec2(position.x * iS.z, -position.y) * 0.985 + 0.5; vC = vec4(k, mod(k + 1.0, 12.0), az - k, iS.x * 2.0 + hi); return c + (rt * position.x + up * position.y) * T.x * iP.w; }\n`;
  const SAMP = `varying vec2 vQ; varying vec4 vC; varying float vM; vec2 at(float k){ return (vec2(k, vC.w) + vQ) / vec2(12.0, ${(NT * 2).toFixed(1)}); }\n`;
  const mat = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }); mat.alphaToCoverage = true; mat.shadowSide = THREE.DoubleSide;
  mat.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, u);
    sh.vertexShader = QUAD + 'uniform vec3 uSunW; attribute vec3 iC; varying vec3 vT, vUp; varying float vS;\n' + sh.vertexShader.replace('#include <beginnormal_vertex>', 'vec3 to = normalize(cameraPosition - iP.xyz - vec3(0.0, uT[int(iS.x + 0.5)].y * iP.w, 0.0)), wp = quad(to); vT = iC; vS = uT[int(iS.x + 0.5)].x * iP.w; vUp = (viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz; vec3 objectNormal = vec3(0.0, 1.0, 0.0);').replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal = (viewMatrix * vec4(to, 0.0)).xyz;').replace('#include <begin_vertex>', 'vec3 transformed = wp;').replace('#include <worldpos_vertex>', 'vec4 worldPosition = vec4(wp + uSunW * uT[int(iS.x + 0.5)].x * iP.w * 0.6, 1.0);');
    sh.fragmentShader = SAMP + 'uniform sampler2D tA, tB, tC; uniform float uK; uniform mat4 projectionMatrix; varying vec3 vT, vUp; varying float vS; vec4 gB, gC; vec3 gCol;\n' + sh.fragmentShader
      .replace('#include <map_fragment>', `vec2 gx = dFdx(vQ) / vec2(12.0, ${(NT * 2).toFixed(1)}) * 0.6, gy = dFdy(vQ) / vec2(12.0, ${(NT * 2).toFixed(1)}) * 0.6, q0 = at(vC.x), q1 = at(vC.y); float w = smoothstep(0.35, 0.65, vC.z); vec4 c0 = textureGrad(tA, q0, gx, gy), c1 = textureGrad(tA, q1, gx, gy); float a = mix(c0.a, c1.a, w), wa = clamp(w * c1.a / max(a, 1e-3), 0.0, 1.0), cov = clamp((a - 0.38) / max(fwidth(a), 0.3) + 0.5, 0.0, 1.0); if (cov < 0.08) discard;
        gB = mix(textureGrad(tB, q0, gx, gy), textureGrad(tB, q1, gx, gy), wa); gC = mix(textureGrad(tC, q0, gx, gy), textureGrad(tC, q1, gx, gy), wa); gB *= gB; gC.xyz *= gC.xyz; { float sm = gB.x + gB.y + gB.z + gB.w + gC.y + gC.z; gB /= sm; gC.yz /= sm; gC.x *= 4.0; } if (vM < 0.0) gB.xy = gB.yx; gCol = mix(c0.rgb, c1.rgb, wa) * uK * vT; diffuseColor = vec4(gCol, cov);`)
      .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
        void RE_Direct_Film(const in IncidentLight dl, const in vec3 gp, const in vec3 gn, const in vec3 gv, const in vec3 gcn, const in PhysicalMaterial material, inout ReflectedLight rl){ vec3 U = normalize(vUp), Z = normalize(gv - U * dot(gv, U)), X = cross(U, Z), l = vec3(dot(dl.direction, X), dot(dl.direction, U), dot(dl.direction, Z)), w = l * l; rl.directDiffuse += dl.color * gCol * (w.x * (l.x > 0.0 ? gB.x : gB.y) + w.y * (l.y > 0.0 ? gB.z : 0.0) + w.z * (l.z > 0.0 ? gB.w : gC.x)) * RECIPROCAL_PI; }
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
      .replace('#include <dithering_fragment>', '#include <dithering_fragment>\n{ float z = -vViewPosition.z + (gC.a - 0.5) * vS; gl_FragDepth = clamp((projectionMatrix[2][2] * z + projectionMatrix[3][2]) / -z * 0.5 + 0.5, 0.0, 1.0); }'); };   // crowns grow into each other instead of cutting like cards
  mat.customProgramCacheKey = () => 'filmtrees'; hookAir(mat);
  const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true;
  mesh.customDepthMaterial = new THREE.ShaderMaterial({ uniforms: u, side: THREE.DoubleSide, vertexShader: QUAD + 'void main(){ vec3 to = normalize(vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2])); gl_Position = projectionMatrix * viewMatrix * vec4(quad(to), 1.0); }', fragmentShader: 'uniform sampler2D tA; ' + SAMP + 'void main(){ if (texture2D(tA, at(vC.x)).a < 0.4) discard; gl_FragColor = vec4(1.0); }' });
  for (const o of gone) o.visible = false; scene.add(mesh); return mesh;
}
