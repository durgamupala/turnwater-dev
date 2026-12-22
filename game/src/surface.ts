import * as THREE from 'three';
// Universal surface layer (?surf=1, &surfk=<strength>): one automatic pass over every frozen model at load.
//  - class of each material from its name (item id for the unnamed "Material_0"/"baked" ones), metal texels from the metalness map
//  - photo-scanned CC0 micro-detail (Poly Haven, 8 scans in one 512 px array) at its true size, triplanar in model metres
//  - worn edges / dirty hollows from mesh curvature, ground dirt from the height above the model's base
const Q = new URLSearchParams(location.search);
export const surfOn = Q.has('surf') && Q.get('surf') !== '0';
const K = Number(Q.get('surfk') ?? 1), DBG = Q.get('surfdbg') ?? '';
export type SClass = 'wood' | 'hide' | 'stone' | 'metal' | 'fabric' | 'clay' | 'painted';
const LAYER: Record<SClass, number> = { wood: 0, hide: 1, stone: 2, metal: 3, fabric: 4, clay: 5, painted: 6 };
// scan width in metres; albedo (log), roughness and normal strengths, edge wear, dirt
const SPEC: Record<SClass, [number, number, number, number, number, number]> = {
  wood: [0.5, 0.30, 0.10, 0.22, 0.25, 0.8], hide: [0.4, 0.18, 0.12, 0.20, 0.2, 0.8], stone: [2.0, 0.28, 0.10, 0.30, 0.25, 0.8], metal: [1.0, 0.16, 0.14, 0.05, 0.35, 0.5],
  fabric: [0.27, 0.16, 0.06, 0.22, 0.1, 0.6], clay: [1.0, 0.18, 0.12, 0.16, 0.2, 0.7], painted: [2.5, 0.10, 0.12, 0.05, 0.3, 0.5] };
const SKIP = /glass|eye|lid|locks|leaf|leaves|ice|water|milk|light|emissive|screen|display|coat|hair|skin_|moss|foliage|grass|gauge|dial|card/i;
const BY_NAME: [RegExp, SClass][] = [[/steel|metal|chrome|nickel|brass|alu|iron|copper|tin\b/i, 'metal'], [/plastic|bakelite|enamel|paint|lacquer|silicone|rubber|housing|bezel|handle|coating/i, 'painted'],
  [/wood|oak|bark|plank|hazel|willow|rod|twig|grain|end_g|shaving|bamboo/i, 'wood'], [/hide|leather|rawhide|thong|skin/i, 'hide'], [/stone|flint|rock|chert|bone|antler|shell/i, 'stone'],
  [/cloth|linen|cord|fabric|canvas|wool|felt|seat/i, 'fabric'], [/clay|pot|ceramic|earth|soil|plaster/i, 'clay']];
const BY_ITEM: [RegExp, SClass][] = [[/tent|skin|windbreak_hide/, 'hide'], [/axe|quern|stone|knap|pit/, 'stone'], [/dugout|cart|chest|rack|wood|ladle|plane/, 'wood'], [/glider|biplane/, 'fabric'], [/loco|jet|tram|hw_|highward/, 'painted']];
export function classify(id: string, name: string, metal: number): SClass | null {
  if (SKIP.test(name)) return null;
  if (!/^(Material_|baked)/.test(name)) for (const [r, c] of BY_NAME) if (r.test(name)) return c;
  for (const [r, c] of BY_ITEM) if (r.test(id)) return c;
  return metal >= 0.5 ? 'metal' : 'painted';
}
let tex: THREE.DataArrayTexture | null = null;
async function array() {   // surf.bin is not in git: tools/game/surf_fetch.py + surf_pack.py make it
  if (tex) return tex; const N = 512;
  const d = new Uint8Array(await (await fetch(import.meta.env.BASE_URL + 'tex/surf/surf.bin')).arrayBuffer());
  if (d.length !== N * N * 32) { console.warn('surf.bin missing'); return null; }
  const t = new THREE.DataArrayTexture(d, N, N, 8); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true;
  return tex = t;
}
// per vertex: x height above the model's base (m), y curvature (-1 hollow .. 1 edge); vertices welded by position
function bake(m: THREE.Mesh, rootInv: THREE.Matrix4, baseY: number, H: number) {
  const g = m.geometry; if (g.getAttribute('aSurf')) return;
  const P = g.getAttribute('position'), n = P.count, nr = g.getAttribute('normal'); if (!nr) return;
  const M = new THREE.Matrix4().multiplyMatrices(rootInv, m.matrixWorld), NM = new THREE.Matrix3().getNormalMatrix(M), v = new THREE.Vector3();
  const p = new Float32Array(n * 3), nn = new Float32Array(n * 3); const weld = new Uint32Array(n), map = new Map<string, number>(); const q = 1e4 / Math.max(H, 0.05); let c = 0;
  for (let i = 0; i < n; i++) { v.fromBufferAttribute(P, i).applyMatrix4(M); v.toArray(p, i * 3); const k = `${Math.round(v.x * q)},${Math.round(v.y * q)},${Math.round(v.z * q)}`;
    let w = map.get(k); if (w === undefined) { w = c++; map.set(k, w); } weld[i] = w; }
  const sn = new Float32Array(c * 3), acc = new Float32Array(c), cnt = new Float32Array(c), wp = new Float32Array(c * 3);
  for (let i = 0; i < n; i++) { v.fromBufferAttribute(nr as THREE.BufferAttribute, i).applyMatrix3(NM).normalize(); const w = weld[i] * 3; for (let k = 0; k < 3; k++) { sn[w + k] += v.getComponent(k); wp[w + k] = p[i * 3 + k]; } }
  for (let w = 0; w < c; w++) { const L = Math.hypot(sn[w * 3], sn[w * 3 + 1], sn[w * 3 + 2]) || 1; for (let k = 0; k < 3; k++) sn[w * 3 + k] /= L; }
  const I = g.index, tri = I ? I.count : n; const edge = (a: number, b: number) => { const A = a * 3, B = b * 3; const dx = wp[B] - wp[A], dy = wp[B + 1] - wp[A + 1], dz = wp[B + 2] - wp[A + 2], L = Math.hypot(dx, dy, dz); if (L < 1e-7) return;
    acc[a] -= (dx * sn[A] + dy * sn[A + 1] + dz * sn[A + 2]) / L; cnt[a]++; acc[b] += (dx * sn[B] + dy * sn[B + 1] + dz * sn[B + 2]) / L; cnt[b]++; };
  for (let t = 0; t < tri; t += 3) { const a = weld[I ? I.getX(t) : t], b = weld[I ? I.getX(t + 1) : t + 1], d = weld[I ? I.getX(t + 2) : t + 2]; edge(a, b); edge(b, d); edge(d, a); }
  const out = new Float32Array(n * 2); for (let i = 0; i < n; i++) { const w = weld[i]; out[i * 2] = p[i * 3 + 1] - baseY; out[i * 2 + 1] = Math.max(-1, Math.min(1, (cnt[w] ? acc[w] / cnt[w] : 0) * 2.2)); }
  g.setAttribute('aSurf', new THREE.BufferAttribute(out, 2)); void nn;
}
const f = (x: number) => x.toFixed(4);
function patch(mt: THREE.MeshStandardMaterial, cl: SClass, H: number) {
  if (mt.userData.surf) return; mt.userData.surf = cl; const [w, ka, kr, kn, ke, kd] = SPEC[cl], m = SPEC.metal;
  const prev = mt.onBeforeCompile; const hasM = !!mt.metalnessMap && cl !== 'metal';
  mt.onBeforeCompile = (s, r) => { prev?.call(mt, s, r); s.uniforms.tSurf = { value: tex };
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
      attribute vec2 aSurf; varying vec2 vSurf; varying vec3 vSP, vSN;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
      { vec3 ms = vec3(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz), length(modelMatrix[2].xyz)); vSP = position * ms; vSN = normal / ms; vSurf = aSurf; }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      precision highp sampler2DArray; uniform mat3 normalMatrix; uniform sampler2DArray tSurf; varying vec2 vSurf; varying vec3 vSP, vSN; vec4 gS; vec3 gSN; float gDirt, gWear;
      vec4 sTri(vec3 p, vec3 w, float l, out vec3 n){
        vec4 x = texture(tSurf, vec3(p.zy, l)) * 2.0 - 1.0, y = texture(tSurf, vec3(p.xz, l)) * 2.0 - 1.0, z = texture(tSurf, vec3(p.xy, l)) * 2.0 - 1.0;
        n = vec3(0.0, x.w, x.z) * w.x + vec3(y.z, 0.0, y.w) * w.y + vec3(z.z, z.w, 0.0) * w.z; return x * w.x + y * w.y + z * w.z; }`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
      {
        vec3 bw = pow(abs(normalize(vSN)), vec3(4.0)); bw /= bw.x + bw.y + bw.z;
        float isM = ${hasM ? 'texture2D(metalnessMap, vMetalnessMapUv).b' : (cl === 'metal' ? '1.0' : '0.0')};
        vec3 n1, n2; gS = sTri(vSP / ${f(w)}, bw, ${f(LAYER[cl])}, n1); vec4 g = sTri(vSP / 1.1, bw, 7.0, n2);
        float ka = mix(${f(ka)}, ${f(m[1])}, isM), kr = mix(${f(kr)}, ${f(m[2])}, isM), kn = mix(${f(kn)}, ${f(m[3])}, isM);
        // never below what the frame can resolve: detail is the array's own mips, so it fades with distance by itself
        float h = vSurf.x, cv = vSurf.y;
        gWear = smoothstep(0.12, 0.5, cv + g.r * 0.12) * ${f(ke)};
        float hollow = smoothstep(0.05, 0.45, -cv + g.r * 0.08);
        float foot = exp(-max(h, 0.0) / ${f(Math.max(0.02, Math.min(0.35, H * 0.12)))}) * (0.7 + 0.6 * g.r);
        gDirt = clamp((hollow * 0.7 + foot * 0.8 + max(0.0, g.r) * 0.25), 0.0, 1.0) * ${f(kd)} * ${f(K)};
        diffuseColor.rgb *= exp(gS.r * ka * 3.2 * ${f(K)} + g.r * 0.16 * ${f(K)});
        vec3 worn = mix(diffuseColor.rgb * 1.5 + 0.02, vec3(dot(diffuseColor.rgb, vec3(0.33))) * 1.7 + 0.03, 0.5); diffuseColor.rgb = mix(diffuseColor.rgb, worn, gWear * ${f(K)});
        diffuseColor.rgb = mix(diffuseColor.rgb, mix(diffuseColor.rgb * 0.45, vec3(0.105, 0.080, 0.056), 0.45), gDirt * 0.75);
        roughnessFactor = clamp(roughnessFactor + ((gS.g * kr + g.g * 0.10) * 2.0) * ${f(K)} + gDirt * (0.92 - roughnessFactor) * 0.8, 0.04, 1.0);
        gSN = n1 * kn * ${f(K)} * 2.0;
        ${DBG === 'cls' ? `diffuseColor.rgb = vec3(${[[.5, .25, .05], [.9, .5, .2], [.5, .5, .5], [.1, .4, .9], [.9, .9, .3], [.8, .2, .1], [.1, .7, .3]][LAYER[cl]].join(',').replace(/\b(\d)\b(?!\.)/g, '$1')});` : DBG === 'wear' ? 'diffuseColor.rgb = vec3(gWear * 3.0, 0.0, gDirt);' : ''}
      }`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
      metalnessFactor *= 1.0 - gDirt * 0.8;`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 dn = normalize(normalMatrix * gSN + vec3(1e-6)) * length(gSN); normal = normalize(normal + dn - normal * dot(dn, normal)); }`); };
  mt.customProgramCacheKey = () => `surf-${cl}-${hasM}-${K}-${DBG}-${f(H)}`; mt.needsUpdate = true;
}
/** call after the root's matrices are current; H = model height */
export async function applySurface(id: string, root: THREE.Object3D) {
  if (!surfOn || !await array()) return; root.updateMatrixWorld(true); const t0 = performance.now();
  const box = new THREE.Box3().setFromObject(root), H = box.max.y - box.min.y, inv = root.matrixWorld.clone().invert(); const log: string[] = [];
  root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh || (m as unknown as THREE.SkinnedMesh).isSkinnedMesh || m.morphTargetInfluences?.length) return;
    const mats = (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]; let any = false;
    for (const mt of mats) { if (!mt?.isMeshStandardMaterial || mt.transparent || mt.alphaTest > 0) continue; const cl = classify(id, mt.name, mt.metalness); if (!cl) continue; patch(mt, cl, H); any = true; log.push(mt.name + '>' + cl); }
    if (any) bake(m, inv, box.min.y, H); });
  console.log('SKY surf', id, Math.round(performance.now() - t0) + 'ms', [...new Set(log)].slice(0, 12).join(' | '));
}
