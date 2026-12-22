import * as THREE from 'three';
import { Impostor } from './impostor';
import { FilmImpostor } from './litimpostor';
import type { Sky } from '../look';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { url } from '../assets';
import type { Terrain } from './terrain';
import { part, MEADOW_GLSL } from '../realframe';

// Ground cover and trees from the scatter pipeline (tools/pipes/scatter: Poly Haven CC0 scans, delit, LOD0/LOD1 per
// variant), placed with the pipeline's own biome rules (public/scatter/biomes.json: density per m2, patch noise
// freq/thresh, which ground layers each grows on, max slope, scale, lean), here on the region's real layer map. Placement
// is deterministic per 8 m tile, so the same ground always grows the same plants. Trees grow where the region's cover
// map says woods/scrub (real canopy from the elevation model), full meshes near and lit billboards far.

interface Rule { a: string; density: number; freq: number; thresh: number; scale: [number, number]; tilt: number; slope: number; on: Record<string, number> }
interface Part { geo: THREE.BufferGeometry; mat: THREE.Material; local: THREE.Matrix4 }
interface Variant { lod0: Part[]; lod1: Part[]; height: number }
interface Inst { m: THREE.Matrix4; v: number; x: number; z: number }

const TILE = 8;
// integer mixing hash (a sin() hash of small integers lines up into visible rows of plants)
const hash = (a: number, b: number, c: number) => {
  let h = (Math.imul(Math.floor(a * 64) | 0, 0x27d4eb2d) ^ Math.imul(Math.floor(b * 64) | 0, 0x165667b1) ^ Math.imul(c | 0, 0x9e3779b1)) >>> 0;
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b) >>> 0; h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35) >>> 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
function vn(x: number, y: number) { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const h = (i: number, j: number) => hash(i, j, 7.1); return THREE.MathUtils.lerp(THREE.MathUtils.lerp(h(xi, yi), h(xi + 1, yi), u), THREE.MathUtils.lerp(h(xi, yi + 1), h(xi + 1, yi + 1), u), v); }
const fbm = (x: number, y: number) => 0.55 * vn(x, y) + 0.3 * vn(x * 2.1 + 5.2, y * 2.1 + 1.3) + 0.15 * vn(x * 4.3 + 9.1, y * 4.3 + 3.7);

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
// Thin foliage (grass, herbs) lit with its own blade normals goes near-black wherever a blade faces away from the sun;
// real blades pass light through. Bending the normals toward up (the usual foliage treatment) shades a clump like the
// sward it stands in, which is how it reads in a photo.
function foliageNormals(g: THREE.BufferGeometry, k: number) {
  const n = g.attributes.normal; if (!n) return g; const out = new Float32Array(n.count * 3); const v = new THREE.Vector3();
  for (let i = 0; i < n.count; i++) { v.fromBufferAttribute(n, i).normalize(); v.x *= 1 - k; v.z *= 1 - k; v.y = Math.abs(v.y) * (1 - k) + k; v.normalize(); out.set([v.x, v.y, v.z], i * 3); }
  const c = g.clone(); c.setAttribute('normal', new THREE.BufferAttribute(out, 3)); return c;
}

// ...and both faces of a blade keep that up-bent normal (three flips it on back faces of double-sided cards, which
// pointed it into the ground and turned every blade seen from behind black)
//
// WIND: every plant sways in one shared wind field. Bend grows with height squared (stems and trunks are stiff at the
// root), the direction is the world wind turned into each instance's own frame (so a meadow leans together, not every
// clump its own way), gusts roll across the valley as slow travelling waves, and leaf cards flutter on top. Heights are
// in the plant's own metres because loadVariants bakes each part's node transform into its geometry.
const foliageMats = new Map<THREE.Material, THREE.Material>();
function foliageMaterial(m: THREE.Material) {
  let f = foliageMats.get(m); if (f) return f;
  f = m.clone(); f.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace(/float faceDirection = gl_FrontFacing \? 1\.0 : - 1\.0;/, 'float faceDirection = 1.0;')); };
  f.customProgramCacheKey = () => 'foliage'; foliageMats.set(m, f); return f;
}
// wind.t is WORLD time: views advance it with the Hold-scaled dt (windTick), so a held world stops swaying with
// everything else. Never drive it from the wall clock.
export const wind = { t: { value: 0 }, dir: new THREE.Vector3(0.94, 0, 0.34).normalize(), strength: { value: 1 } };
export function windTick(dt: number) { wind.t.value += dt; }
export interface Sway { h: number; amp: number; flutter: number }   // h = typical plant height (m), amp = bend at h (m)
const swayMats = new Map<string, THREE.Material>();
export function windMaterial(m: THREE.Material, upNormals: boolean, sw: Sway) {
  const key = m.uuid + (upNormals ? 'n' : '') + sw.h + ':' + sw.amp + ':' + sw.flutter; let f = swayMats.get(key); if (f) return f;
  f = m.clone(); const W = wind.dir; if ((f as any).alphaTest > 0) { f.alphaToCoverage = true; if (sw.h > 5) (f as any).alphaTest = 0.22; }   // tree sprays: mip-averaged alpha of fine twigs/leaves drops under 0.5 past ~30 m and whole crowns vanish (bare white birch skeletons); a lower cut keeps their coverage   // leaf/blade cut edges anti-aliased by MSAA coverage
  f.onBeforeCompile = (sh) => {
    sh.uniforms.uWindT = wind.t; sh.uniforms.uWindS = wind.strength;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nuniform float uWindT; uniform float uWindS;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
      {
        #ifdef USE_INSTANCING
          mat3 R = mat3(instanceMatrix); vec2 ip = instanceMatrix[3].xz;
        #else
          mat3 R = mat3(1.0); vec2 ip = vec2(0.0);
        #endif
        vec3 wd = transpose(R) * vec3(${W.x.toFixed(4)}, 0.0, ${W.z.toFixed(4)}); wd.y = 0.0; wd = normalize(wd + 1e-5);
        vec3 side = vec3(-wd.z, 0.0, wd.x);
        float along = dot(ip, vec2(${W.x.toFixed(4)}, ${W.z.toFixed(4)}));
        // gust front travelling downwind ~6 m/s, plus slow lulls
        float gust = 0.55 + 0.45 * sin(along * 0.045 - uWindT * 0.27) * (0.7 + 0.3 * sin(uWindT * 0.13 + ip.y * 0.01));
        float h = max(transformed.y, 0.0) / ${sw.h.toFixed(3)};
        float ph = fract(sin(dot(ip, vec2(12.9898, 78.233))) * 43758.5453) * 6.2831;
        float sway = (gust + 0.35 * sin(uWindT * ${(1.6 / Math.sqrt(sw.h)).toFixed(3)} + ph) * gust) * uWindS;
        float b = ${sw.amp.toFixed(3)} * h * h * sway;
        transformed += wd * b + side * b * 0.25 * sin(uWindT * 0.9 + ph);
        transformed.y -= 0.5 * b * b / max(${sw.h.toFixed(3)}, 0.01) * h;   // keep length: tips dip as they bend
        ${sw.flutter > 0 ? `transformed += normalize(vec3(sin(transformed.y * 3.1 + ph), 0.6, cos(transformed.x * 2.7 + ph))) * ${sw.flutter.toFixed(3)} * h * uWindS * gust * sin(uWindT * 7.0 + dot(transformed, vec3(2.3, 1.7, 3.1)));` : ''}
      }`);
    if (part('m')) {   // ?real: grass and herbs take the meadow's own patch colour, each tree and bush its own green
      const low = sw.h < 1.2; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vReal;' + (low ? MEADOW_GLSL : ''))
        .replace('#include <begin_vertex>', `#include <begin_vertex>\n#ifdef USE_INSTANCING\n{ vec2 rp = instanceMatrix[3].xz; ${low ? 'vReal = realTint(realMeadow(rp)) * mix(1.15, 1.6, fract(sin(dot(rp, vec2(39.3, 11.1))) * 4758.5));' : 'vReal = mix(vec3(0.85, 0.88, 0.9), vec3(1.3, 1.1, 0.85), fract(sin(dot(rp, vec2(12.9898, 78.233))) * 43758.5453));'} }\n#else\nvReal = vec3(1.0);\n#endif`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vReal;').replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= vReal;');
    }
    if (upNormals) sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace(/float faceDirection = gl_FrontFacing \? 1\.0 : - 1\.0;/, 'float faceDirection = 1.0;'));
  };
  f.customProgramCacheKey = () => 'wind' + key; swayMats.set(key, f); return f;
}

// bake a part's node transform into float positions/normals (meshopt-quantised glbs keep int16 positions + a node
// scale/offset, so the shader would otherwise see quantised units, not metres)
function bake(g: THREE.BufferGeometry, local: THREE.Matrix4) {
  const c = new THREE.BufferGeometry();
  for (const [k, a] of Object.entries(g.attributes)) {
    const src = a as THREE.BufferAttribute; const out = new Float32Array(src.count * src.itemSize);
    for (let i = 0; i < src.count; i++) for (let j = 0; j < src.itemSize; j++) out[i * src.itemSize + j] = src.getComponent(i, j);
    c.setAttribute(k, new THREE.BufferAttribute(out, src.itemSize));
  }
  if (g.index) c.setIndex(g.index.clone()); c.applyMatrix4(local); return c;
}

async function loadVariants(name: string, foliage = 0, sw?: Sway): Promise<Variant[]> {
  const g = await loader.loadAsync(url(`scatter/${name}.glb`)); g.scene.updateMatrixWorld(true);
  const byV = new Map<string, Variant>();
  g.scene.traverse((o) => {
    const m = /_v(\d+)_LOD([01])$/.exec(o.name); if (!m) return;
    const v = byV.get(m[1]) ?? { lod0: [], lod1: [], height: 0 }; byV.set(m[1], v);
    // variants are laid out side by side in the file: move each to the origin, keeping its own scale and turn
    const p = new THREE.Vector3().setFromMatrixPosition(o.matrixWorld); const back = new THREE.Matrix4().makeTranslation(-p.x, -p.y, -p.z);
    o.traverse((c) => { const mesh = c as THREE.Mesh; if (!mesh.isMesh) return;
      const local = new THREE.Matrix4().multiplyMatrices(back, mesh.matrixWorld);
      const mat0 = mesh.material as THREE.Material; const leaf = (mat0 as any).alphaTest > 0 || mat0.side === THREE.DoubleSide;
      let geo = bake(mesh.geometry, local); if (foliage || (sw && leaf)) geo = foliageNormals(geo, foliage || 0.35);
      const mat = sw ? windMaterial(mat0, !!foliage || leaf, { ...sw, flutter: leaf ? sw.flutter : 0 }) : foliage ? foliageMaterial(mat0) : mat0;
      (m[2] === '0' ? v.lod0 : v.lod1).push({ geo, mat, local: new THREE.Matrix4() });
      if (m[2] === '0') { geo.computeBoundingBox(); v.height = Math.max(v.height, geo.boundingBox!.max.y); }
    });
  });
  return [...byV.values()].filter((v) => v.lod0.length);
}

class Layer {
  meshes: { im: THREE.InstancedMesh; v: number; lod: number; part: Part }[] = [];
  imps: (Impostor | FilmImpostor)[] = []; impDist = Infinity;   // trees: beyond impDist each variant is its baked impostor
  tiles = new Map<string, Inst[]>(); tile = TILE; last = new THREE.Vector3(1e9, 0, 0);
  constructor(public name: string, public variants: Variant[], cap: number, public radius: number, public lod0: number, group: THREE.Group, shadow: boolean) {
    variants.forEach((vr, vi) => ([vr.lod0, vr.lod1] as Part[][]).forEach((parts, lod) => parts.forEach((part) => {
      const im = new THREE.InstancedMesh(part.geo, part.mat, cap); im.name = `${name}#${lod}`; im.count = 0; im.castShadow = shadow; im.receiveShadow = true; im.frustumCulled = false;
      im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); group.add(im); this.meshes.push({ im, v: vi, lod, part });
    })));
  }
  fill(cam: THREE.Vector3, list: Inst[]) {
    const tmp = new THREE.Matrix4(); const counts = new Map<THREE.InstancedMesh, number>();
    for (const e of this.meshes) counts.set(e.im, 0);
    for (const p of this.imps) counts.set(p.mesh, 0);
    for (const it of list) {
      const d = Math.hypot(it.x - cam.x, it.z - cam.z); const lod = d < this.lod0 ? 0 : 1;
      if (d > this.impDist && this.imps[it.v]) { const im = this.imps[it.v].mesh, n = counts.get(im) ?? 0; if (n < im.instanceMatrix.count) { im.setMatrixAt(n, it.m); counts.set(im, n + 1); } continue; }
      for (const e of this.meshes) {
        if (e.v !== it.v || e.lod !== lod) continue;
        const n = counts.get(e.im)!; if (n >= e.im.instanceMatrix.count) continue;
        e.im.setMatrixAt(n, tmp.multiplyMatrices(it.m, e.part.local)); counts.set(e.im, n + 1);
      }
    }
    for (const e of this.meshes) { e.im.count = counts.get(e.im)!; e.im.instanceMatrix.needsUpdate = true; }
    for (const p of this.imps) { p.mesh.count = counts.get(p.mesh) ?? 0; p.mesh.instanceMatrix.needsUpdate = true; }
  }
}

export interface ScatterOpts { quality: number; renderer?: THREE.WebGLRenderer; trees?: TreeOpts } // 1 = desktop, 0.35 = phone; renderer = bake far-tree impostors
/** a chapter seen from the air (era V's flight) asks for more: trees out to `reach` m as impostors, `k` x the candidates,
 *  coarse `tile`s for the trees (a 1.4 km disc of 8 m tiles is 120 k tiles a layer) and its own extra `cover` */
export interface TreeOpts { reach: number; k: number; tile: number; cover?: (x: number, z: number, layer: string, kind: 'woods' | 'scrub', base: number) => number }

export class Scatter {
  clear: { x: number; z: number; r: number }[] = []; // trampled ground (camps, paths): only moss, stones and debris stay
  group = new THREE.Group(); imps: (Impostor | FilmImpostor)[] = []; layers: { L: Layer; rule: Rule | null; tree?: boolean }[] = [];
  light(sky: Sky) { for (const p of this.imps) p.light(sky); } private last = new THREE.Vector3(1e9, 0, 0);
  constructor(private terrain: Terrain, private opts: ScatterOpts) {}
  static async load(terrain: Terrain, opts: ScatterOpts = { quality: 1 }) {
    const s = new Scatter(terrain, opts);
    const biomes = await (await fetch(url('scatter/biomes.json'))).json();
    // the pipeline's rules are for the trampled ground of a camp; open river-valley meadow (no grazing yet) grows the
    // same grasses taller and thicker (UK unmanaged grassland ~0.3-0.6 m sward, near-closed cover)
    const MEADOW: Record<string, { dens: number; scale: number }> = { grass_medium_01: { dens: 2.6, scale: 2.4 }, grass_medium_02: { dens: 2.6, scale: 2.2 }, grass_bermuda_01: { dens: 2, scale: 1.6 }, weed_plant_02: { dens: 1.3, scale: 1.5 } };
    const rules: Rule[] = biomes.era1_camp.layers.map((r: Rule) => { const m = MEADOW[r.a]; return m ? { ...r, density: r.density * m.dens, scale: [r.scale[0] * m.scale, r.scale[1] * m.scale] as [number, number] } : r; });
    const q = opts.quality;
    const radiusOf = (r: Rule) => (r.density >= 4 ? 26 : r.density >= 1 ? 32 : r.density >= 0.3 ? 40 : 90) * (0.6 + 0.4 * q);
    // near carpet: a standing walker sees closed sward at their feet, not clumps on bare scan. Extra grass (same pipeline
    // clumps, slightly smaller) only within ~12 m, so the cost stays a few thousand instances
    const CARPET: Rule[] = (['grass_medium_01', 'grass_medium_02', 'grass_bermuda_01'] as const).map((a) => {
      const r = rules.find((x) => x.a === a)!; return { ...r, density: a === 'grass_bermuda_01' ? 5 : 9, thresh: 0, scale: [r.scale[0] * 0.7, r.scale[1] * 0.85] as [number, number], carpet: true } as Rule;
    });
    const all = [...rules, ...CARPET];
    const SOFT: Record<string, Sway> = { grass: { h: 0.5, amp: 0.09, flutter: 0.01 }, weed: { h: 0.5, amp: 0.06, flutter: 0.01 }, dandelion: { h: 0.3, amp: 0.05, flutter: 0 }, celandine: { h: 0.2, amp: 0.03, flutter: 0 },
      nettle: { h: 0.8, amp: 0.07, flutter: 0.01 }, fern: { h: 0.7, amp: 0.06, flutter: 0.015 }, shrub: { h: 1.5, amp: 0.06, flutter: 0.015 } };
    const swayOf = (a: string) => Object.entries(SOFT).find(([k]) => a.startsWith(k))?.[1];
    const loaded = await Promise.all(all.map((r) => loadVariants(r.a, /grass|weed|dandelion|celandine|nettle|fern|moss/.test(r.a) ? 0.75 : 0, swayOf(r.a))));
    all.forEach((r, i) => {   // pushed in rule order so every layer keeps the same hash seed on every load
      const vs = loaded[i]; if (!vs.length) return; const carpet = (r as any).carpet;
      const R = carpet ? 12 * (0.6 + 0.4 * q) : radiusOf(r); const cap = Math.ceil(Math.PI * R * R * r.density * q * 1.3 / vs.length) + 16;
      s.layers.push({ L: new Layer(r.a + (carpet ? '_carpet' : ''), vs, cap, R, (carpet ? 5 : r.density >= 1 ? 10 : 25) * (q > 1 ? 2 : 1), s.group, r.density < 0.3), rule: r });   // q > 1 (desktop 4K tier): LOD0 cover twice as far
    });
    // trees: woods (broadleaf) and scrub (saplings), from the cover map
    for (const [names, key] of [[['oak_tree', 'birch_tree', 'alder_tree'], 'woods'], [['hazel_bush', 'fir_sapling_medium', 'pine_sapling_medium', 'shrub_03'], 'scrub']] as const) {
      for (const n of names) {
        const vs = await loadVariants(n, 0, n.endsWith('_tree') ? { h: 16, amp: 0.22, flutter: 0.035 } : { h: 2.5, amp: 0.05, flutter: 0.015 }).catch((e) => { console.warn('tree', n, e); return [] as Variant[]; }); if (!vs.length) continue;
        // far trees: impostors baked from the LOD0 tree (impostor.ts) past 120 m (phones 90 m), so woods reach 500 m
        // (phones 320 m) for less than the old 260 m of LOD1 trees; phones: far LOD1 casts no shadow. Without a
        // renderer: LOD1 to 260 m (phones 180 m), as before (2,400 LOD1 trees in three cascades were ~100 M tris/frame)
        // desktop 4K tier (q > 1): woods to 700 m, full trees (LOD0) to 120 m, impostors from 200 m
        const low = q < 0.5, hi = q > 1, imp = !!opts.renderer; const TO = opts.trees; const R = imp ? (TO ? TO.reach : low ? 320 : hi ? 700 : 500) : low ? 180 : 260;
        const impD = Number(new URLSearchParams(location.search).get('impd') ?? (low ? 90 : TO ? 80 : hi ? 200 : 120));   // wide reaches (e5's flight, 1.6x trees): full trees nearer, or a laptop drew ~27 M triangles over the woods
        // instance cap: every tree inside the impostor distance at full woods cover (one per ~180 m2 per kind), else
        // trees past the cap dropped out at random (the list is in tile order, not by distance)
        // phones: full trees only within 22 m (in woods ~110 trees stood inside the old 40 m, each drawn again in 3 shadow cascades: ~10 M triangles)
        const L = new Layer(n, vs, imp ? Math.ceil(Math.PI * impD * impD / 180 * 1.3 * (TO ? TO.k : 1)) + 16 : low ? 480 : 900, R, low ? 22 : hi ? 120 : 70, s.group, true); (L as any).coverKey = key; s.layers.push({ L, rule: null, tree: true });
        if (low) for (const e of L.meshes) if (e.lod === 1) e.im.castShadow = false;
        if (TO) L.tile = TO.tile;
        // impostor cap: one tree per 180 m2 everywhere (woods cover ~1/4 of the region); wide reaches: ~45% cover at the
        // chapter's density (the matrices of a 1.4 km disc at full cover would be ~30 MB)
        const capI = TO ? Math.ceil(Math.PI * R * R * 0.45 / (key === 'woods' ? 45 : 70) * TO.k / names.length / vs.length) + 16 : Math.ceil(Math.PI * R * R / 180 * 1.3 / vs.length) + 16;
        if (imp) { L.impDist = impD; const film = /tree/.test(new URLSearchParams(location.search).get('film') ?? '') && n.endsWith('_tree'); for (const v of vs) { const p = film ? await FilmImpostor.load(n.replace('_tree', '_v0'), capI, { shadow: false, steps: 0, exactDepth: false }) : Impostor.bake(opts.renderer!, v.lod0, capI); L.imps.push(p); s.group.add(p.mesh); s.imps.push(p); } }
      }
    }
    return s;
  }

  private tileInsts(ent: { L: Layer; rule: Rule | null; tree?: boolean }, tx: number, tz: number, li: number): Inst[] {
    const T = this.terrain, out: Inst[] = []; const q = this.opts.quality;
    const r = ent.rule; const TL = ent.L.tile; const x0 = tx * TL, z0 = tz * TL;
    if (r) {
      const n = Math.floor(r.density * TL * TL * q + hash(tx, tz, li));
      for (let k = 0; k < n; k++) {
        const x = x0 + hash(tx, tz, li * 97 + k * 2) * TL, z = z0 + hash(tx, tz, li * 97 + k * 2 + 1) * TL;
        if (fbm(x * r.freq, z * r.freq) < 0.5 - (1 - r.thresh) * 0.3) continue; // patchy growth: the rule's thresh on a 0..1 fbm
        const L = T.layersAt(x, z); const on = (r.on.meadow ?? 0) * L.meadow + (r.on.dry ?? 0) * L.dry + (r.on.soil ?? 0) * L.soil + (r.on.rock ?? 0) * L.rock;
        if (hash(x, z, li + 3) > on) continue;
        const nrm = T.normalAt(x, z); if (Math.acos(nrm.y) > THREE.MathUtils.degToRad(r.slope)) continue;
        if (!/moss|stone|branch|root/.test(r.a) && this.trampled(x, z, li)) continue;
        if (T.waterAt(x, z) > T.heightAt(x, z) - 0.05) continue;   // nothing grows under the river
        out.push(this.place(ent.L, x, z, nrm, r.scale, r.tilt, li));
      }
    } else {
      // trees: one candidate per ~45 m2, kept with the cover map's probability; canopy height sets the size
      const key = (ent.L as any).coverKey as 'woods' | 'scrub'; const per = key === 'woods' ? 45 : 70; const kinds = this.layers.filter((e) => e.tree && (e.L as any).coverKey === key).length;
      const TO = this.opts.trees; const n = Math.floor(TL * TL / per / kinds * (TO ? TO.k : 1) + hash(tx, tz, li));
      for (let k = 0; k < n; k++) {
        const x = x0 + hash(tx, tz, li * 31 + k * 2) * TL, z = z0 + hash(tx, tz, li * 31 + k * 2 + 1) * TL;
        const C = T.coverAt(x, z); const cv = TO?.cover ? TO.cover(x, z, ent.L.name, key, C[key]) : C[key]; if (hash(x, z, li + 11) > cv * 1.15) continue;
        const nrm = T.normalAt(x, z); if (nrm.y < 0.8 || T.waterAt(x, z) > -Infinity) continue; if (this.clear.some((c) => Math.hypot(x - c.x, z - c.z) < c.r * 2)) continue;
        const want = key === 'woods' ? THREE.MathUtils.clamp(C.canopy * 25, 12, 24) * (0.8 + 0.4 * hash(x, z, li + 13)) : 2.5; // broadleaf woods stand 12-24 m
        const h = ent.L.variants[0].height || 10; const s = want / h;
        out.push(this.place(ent.L, x, z, new THREE.Vector3(0, 1, 0), [s * 0.8, s * 1.15], 3, li));
      }
    }
    return out;
  }
  private trampled(x: number, z: number, li: number) {
    for (const c of this.clear) { const d = Math.hypot(x - c.x, z - c.z); if (d < c.r + 4 && hash(x, z, li + 21) > (d - c.r) / 4) return true; }
    return false;
  }
  private place(L: Layer, x: number, z: number, nrm: THREE.Vector3, sc: [number, number], tilt: number, li: number): Inst {
    const v = Math.floor(hash(x, z, li + 5) * L.variants.length) % L.variants.length;
    const s = THREE.MathUtils.lerp(sc[0], sc[1], hash(x, z, li + 6));
    const up = new THREE.Vector3(0, 1, 0).lerp(nrm, 0.5).normalize();
    const lean = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), up)
      .multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(THREE.MathUtils.degToRad((hash(x, z, li + 7) - 0.5) * 2 * tilt), hash(x, z, li + 8) * Math.PI * 2, THREE.MathUtils.degToRad((hash(x, z, li + 9) - 0.5) * 2 * tilt))));
    const m = new THREE.Matrix4().compose(new THREE.Vector3(x, this.terrain.heightAt(x, z) - 0.03 * s, z), lean, new THREE.Vector3(s, s, s));
    return { m, v, x, z };
  }

  update(cam: THREE.Vector3) {
    if (cam.distanceTo(this.last) < 2.5) return; this.last.copy(cam);
    this.layers.forEach((ent, li) => {
      const L = ent.L, R = L.radius, TILE = L.tile;
      // wide reaches: the far edge cannot show a few metres of movement, the near full trees can (their own LOD swap)
      if (R > 600 && cam.distanceTo(L.last) < Math.min(L.lod0 * 0.4, 12)) return; L.last.copy(cam);
      const t0x = Math.floor((cam.x - R) / TILE), t1x = Math.floor((cam.x + R) / TILE), t0z = Math.floor((cam.z - R) / TILE), t1z = Math.floor((cam.z + R) / TILE);
      const keep = new Set<string>(); const list: Inst[] = [];
      for (let tz = t0z; tz <= t1z; tz++) for (let tx = t0x; tx <= t1x; tx++) {
        const cx = (tx + 0.5) * TILE - cam.x, cz = (tz + 0.5) * TILE - cam.z; if (cx * cx + cz * cz > (R + TILE) * (R + TILE)) continue;
        const k = tx + ',' + tz; keep.add(k); let ins = L.tiles.get(k); if (!ins) { ins = this.tileInsts(ent, tx, tz, li); L.tiles.set(k, ins); }
        for (const it of ins) if ((it.x - cam.x) ** 2 + (it.z - cam.z) ** 2 < R * R) list.push(it);
      }
      for (const k of L.tiles.keys()) if (!keep.has(k)) L.tiles.delete(k);
      L.fill(cam, list);
    });
  }
}
