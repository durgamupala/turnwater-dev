import * as THREE from 'three';
import { url } from '../assets';
import { groundMaterial } from '../ground';
import { part, MEADOW_GLSL } from '../realframe';

// A playable region of Veyra: real landform from the terrain pipeline (Copernicus GLO-30, tools/game/region.py), drawn
// as chunks whose detail follows the camera, and dressed with the pipelines' scanned ground materials mixed by the
// region's own layer map (meadow / dry grass / mud & riverbank / rock) plus rock on steep faces.
// World space: x east, z south, y up, metres, region centred on the origin.

export interface RegionInfo { res: number; size_m: number; cell_m: number; height_min_m: number; height_max_m: number; layers: string; attribution: string }

const CHUNK0 = 64;              // cells per chunk side on a 3.9 m grid (~250 m); finer grids (rivers.py --up) scale it
const LEVELS0 = [0.25, 1, 2, 4, 8]; // vertex step in 3.9 m cells: 0.25 = ~1 m (detail added), 8 = ~31 m
const RANGES = [140, 420, 900, 1700, Infinity];

// small-scale relief the 30 m DEM cannot hold (hummocks, ruts), deterministic so every system agrees on the ground
function hash(x: number, y: number) { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); }
function vnoise(x: number, y: number) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi; const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  return THREE.MathUtils.lerp(THREE.MathUtils.lerp(hash(xi, yi), hash(xi + 1, yi), u), THREE.MathUtils.lerp(hash(xi, yi + 1), hash(xi + 1, yi + 1), u), v) * 2 - 1;
}
function detail(x: number, z: number) { let s = 0, a = 0.22, f = 0.09; for (let i = 0; i < 4; i++) { s += a * vnoise(x * f, z * f); a *= 0.5; f *= 2.1; } return s; }

export class Terrain {
  group = new THREE.Group();
  h!: Float32Array; info!: RegionInfo; half = 0;
  private chunks: { mesh: THREE.Mesh; level: number; cx: number; cz: number; geos: (THREE.BufferGeometry | null)[] }[] = [];
  material!: THREE.MeshPhysicalMaterial; CHUNK = CHUNK0; LEVELS = LEVELS0; private fields = false;
  water: Uint16Array | null = null; flow: Int8Array | null = null;
  maps!: { lay: ImageData; rock: ImageData; cover: ImageData; rivers: ImageData };
  // region maps at (x, z): ground layers {meadow, dry, soil, rock} and cover {woods, scrub, canopy 0..1 of 25 m}, 0..1
  private px(img: ImageData, x: number, z: number, c: number) {
    const i = Math.max(0, Math.min(img.width - 1, Math.round((x + this.half) / this.info.size_m * (img.width - 1))));
    const j = Math.max(0, Math.min(img.height - 1, Math.round((z + this.half) / this.info.size_m * (img.height - 1))));
    return img.data[(j * img.width + i) * 4 + c] / 255;
  }
  layersAt(x: number, z: number) { const L = this.maps.lay; return { meadow: this.px(L, x, z, 0), dry: this.px(L, x, z, 1), soil: this.px(L, x, z, 2), rock: this.px(this.maps.rock, x, z, 0) }; }
  riverAt(x: number, z: number) { return this.px(this.maps.rivers, x, z, 0); }
  // river water surface height at (x, z) (nearest source cell), or -Infinity where dry
  waterAt(x: number, z: number) {
    if (!this.water) return -Infinity; const r = this.info.res, c = this.info.cell_m;
    const i = Math.round((x + this.half) / c), j = Math.round((z + this.half) / c); if (i < 0 || j < 0 || i >= r || j >= r) return -Infinity;
    const v = this.water[j * r + i]; return v ? (v - 1) * (this.info.height_max_m - this.info.height_min_m) / 65534 : -Infinity;
  }
  coverAt(x: number, z: number) { const C = this.maps.cover; return { woods: this.px(C, x, z, 0), scrub: this.px(C, x, z, 1), canopy: this.px(C, x, z, 2) }; }

  // packed grids (tools/game/pack_region.py) when the browser can gunzip, else the raw .bin
  private static async grid(base: string, name: string): Promise<ArrayBuffer> {
    const gz = name === 'height' ? 'height.d16.pack' : name + '.pack';
    if ('DecompressionStream' in window) { const r = await fetch(base + gz); if (r.ok && r.body) {
      const buf = await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
      if (name !== 'height') return buf;
      const b = new Uint8Array(buf), n = b.length / 2, out = new Uint16Array(n), res = Math.round(Math.sqrt(n));
      for (let j = 0; j < res; j++) { let v = 0; for (let i = 0; i < res; i++) { const k = j * res + i; v = (v + (b[k] | (b[n + k] << 8))) & 0xffff; out[k] = v; } }
      return out.buffer; } }
    return (await fetch(base + name + '.bin')).arrayBuffer();
  }

  /** opts.fields (era V, ?ch=e5): the floor is farmed, see src/era5/valley.ts (field tones, hedge lines, soil toned down) */
  static async load(name: string, opts: { fields?: boolean } = {}) {
    const t = new Terrain();
    const base = url(`regions/${name}/`);
    t.info = await (await fetch(base + 'region.json')).json();
    const raw = new Uint16Array(await Terrain.grid(base, 'height'));
    const k = (t.info.height_max_m - t.info.height_min_m) / 65535; t.h = new Float32Array(raw.length);
    // centre the heights on the valley floor so y=0 is near the river
    for (let i = 0; i < raw.length; i++) t.h[i] = raw[i] * k;
    t.half = t.info.size_m / 2;
    const f = Math.max(1, Math.round(3.90625 / t.info.cell_m)); t.CHUNK = CHUNK0 * f; t.LEVELS = LEVELS0.map((l) => l * f);
    if ((t.info as any).water) {
      const [w, fl] = await Promise.all(['water', 'flow'].map((n) => Terrain.grid(base, n)));
      t.water = new Uint16Array(w); t.flow = new Int8Array(fl);
    }
    t.material = await makeGroundMaterial(base, t.info, !!opts.fields); t.fields = !!opts.fields;
    const [lay, rock, cover, rivers] = await Promise.all(['layers', 'rock', 'cover', 'rivers'].map((n) => readImage(base + n + '.webp')));
    t.maps = { lay, rock, cover, rivers };
    const n = (t.info.res - 1) / t.CHUNK;
    for (let cz = 0; cz < n; cz++) for (let cx = 0; cx < n; cx++) {
      const mesh = new THREE.Mesh(undefined, t.material); mesh.receiveShadow = true; mesh.castShadow = false; mesh.frustumCulled = true;
      t.group.add(mesh); t.chunks.push({ mesh, level: -1, cx, cz, geos: [] });
    }
    return t;
  }

  // source grid height, bicubic (Catmull-Rom) so ~1 m vertices don't show the 4 m grid
  private src(i: number, j: number) { const r = this.info.res; i = Math.max(0, Math.min(r - 1, i)); j = Math.max(0, Math.min(r - 1, j)); return this.h[j * r + i]; }
  heightAtGrid(gx: number, gz: number) {
    const i = Math.floor(gx), j = Math.floor(gz), fx = gx - i, fz = gz - j;
    const cr = (p0: number, p1: number, p2: number, p3: number, t: number) => p1 + 0.5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)));
    const row = (jj: number) => cr(this.src(i - 1, jj), this.src(i, jj), this.src(i + 1, jj), this.src(i + 2, jj), fx);
    return cr(row(j - 1), row(j), row(j + 1), row(j + 2), fz);
  }
  // world height at (x, z) metres, including the fine relief
  heightAt(x: number, z: number) { const c = this.info.cell_m; return this.heightAtGrid((x + this.half) / c, (z + this.half) / c) + detail(x, z) * (this.waterAt(x, z) > -Infinity ? 0.25 : 1); } // river beds stay smooth: hummocks would poke through the water
  normalAt(x: number, z: number, out = new THREE.Vector3()) { const e = 0.5; return out.set(this.heightAt(x - e, z) - this.heightAt(x + e, z), 2 * e, this.heightAt(x, z - e) - this.heightAt(x, z + e)).normalize(); }

  private build(cx: number, cz: number, level: number) {
    const CHUNK = this.CHUNK, step = this.LEVELS[level], cells = Math.round(CHUNK / step), c = this.info.cell_m;
    const n = cells + 1, skirt = 4 * n; const wet = new Float32Array(n * n + skirt), wood = new Float32Array(n * n + skirt), bank = this.fields ? new Float32Array(n * n + skirt) : null; const pos = new Float32Array((n * n + skirt) * 3), nor = new Float32Array((n * n + skirt) * 3), uv = new Float32Array((n * n + skirt) * 2);
    const x0 = cx * CHUNK, z0 = cz * CHUNK; const S = this.info.res - 1;
    const v = new THREE.Vector3();
    const put = (k: number, gx: number, gz: number, drop: number) => {
      const wx = gx * c - this.half, wz = gz * c - this.half;
      const y = (step < 1 ? this.heightAt(wx, wz) : this.heightAtGrid(gx, gz) + (step <= 1 ? detail(wx, wz) : 0)) - drop;
      pos[k * 3] = wx; pos[k * 3 + 1] = y; pos[k * 3 + 2] = wz;
      // wet margin: ground within ~0.7 m above the nearest river level is dark, wet and glossy (capillary rise + splash)
      let wl = -Infinity; if (this.water) for (const [dx, dz] of [[0, 0], [c, 0], [-c, 0], [0, c], [0, -c]]) wl = Math.max(wl, this.waterAt(wx + dx, wz + dz));
      wood[k] = Math.min(1, this.coverAt(wx, wz).woods * 1.3);
      // e5: the lush bank (reed, sedge and rank grass in a band 3-12 m wide along the water)
      if (bank) { let b = 0; for (const [r, wgt] of [[4, 1], [8, 0.75], [13, 0.4]] as const) { for (const [dx, dz] of [[r, 0], [-r, 0], [0, r], [0, -r], [r * 0.7, r * 0.7], [-r * 0.7, -r * 0.7], [r * 0.7, -r * 0.7], [-r * 0.7, r * 0.7]]) if (this.waterAt(wx + dx, wz + dz) > -Infinity) { b = wgt; break; } if (b) break; } bank[k] = b; }
      wet[k] = wl > -Infinity ? Math.min(1, Math.max(0, 1 - (y - wl) / 0.7)) : 0;
      this.normalAt(wx, wz, v); nor[k * 3] = v.x; nor[k * 3 + 1] = v.y; nor[k * 3 + 2] = v.z;
      uv[k * 2] = gx / S; uv[k * 2 + 1] = 1 - gz / S;
    };
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) put(j * n + i, x0 + i * step, z0 + j * step, 0);
    const idx: number[] = [];
    for (let j = 0; j < cells; j++) for (let i = 0; i < cells; i++) { const a = j * n + i, b = a + 1, d = a + n, e = d + 1; idx.push(a, d, b, b, d, e); }
    // skirts: a curtain hanging under every edge hides cracks between chunks at different detail
    let k = n * n; const edge = (list: number[]) => { const s0 = k; for (const vi of list) { const gx = x0 + (vi % n) * step, gz = z0 + Math.floor(vi / n) * step; put(k++, gx, gz, 2 + step * 3); } for (let t = 0; t < list.length - 1; t++) { idx.push(list[t], s0 + t, list[t + 1], list[t + 1], s0 + t, s0 + t + 1); } };
    const top = [...Array(n).keys()], bottom = top.map((i) => (n - 1) * n + i).reverse(), left = top.map((j) => j * n).reverse(), right = top.map((j) => j * n + n - 1);
    edge(top.slice().reverse()); edge(bottom.slice().reverse()); edge(left.slice().reverse()); edge(right.slice().reverse());
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos.subarray(0, k * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor.subarray(0, k * 3), 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv.subarray(0, k * 2), 2)); g.setAttribute('wet', new THREE.BufferAttribute(wet.subarray(0, k), 1)); g.setAttribute('wood', new THREE.BufferAttribute(wood.subarray(0, k), 1)); if (bank) g.setAttribute('bank', new THREE.BufferAttribute(bank.subarray(0, k), 1));
    g.setIndex(idx); g.computeBoundingSphere(); g.computeBoundingBox();
    return g;
  }

  update(cam: THREE.Vector3) {
    const c = this.info.cell_m * this.CHUNK;
    for (const ch of this.chunks) {
      const mx = (ch.cx + 0.5) * c - this.half, mz = (ch.cz + 0.5) * c - this.half;
      const d = Math.max(0, Math.hypot(cam.x - mx, cam.z - mz) - c * 0.71);
      let lv = RANGES.findIndex((r) => d < r);
      if (lv !== ch.level) { ch.geos[lv] ??= this.build(ch.cx, ch.cz, lv); ch.mesh.geometry = ch.geos[lv]!; ch.level = lv; if (lv >= 3) ch.geos[0] = null; }
    }
  }
}

async function readImage(u: string) {
  const bmp = await createImageBitmap(await (await fetch(u)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const c = new OffscreenCanvas(bmp.width, bmp.height); const g = c.getContext('2d')!; g.drawImage(bmp, 0, 0);
  return g.getImageData(0, 0, bmp.width, bmp.height);
}

// Ground material: the scans mixed by the layer map. Each scan is sampled at two scales blended by a noise field so a
// 3 m tile never repeats visibly; rock comes in on slopes past ~32 deg whatever the layer map says.
async function makeGroundMaterial(base: string, info: RegionInfo, fields = false) {
  const names = ['leafy_grass', 'sparse_grass', 'brown_mud_02', 'rocky_terrain_02'];
  const mats = await Promise.all(names.map((n) => groundMaterial(n)));
  const layers = await new THREE.TextureLoader().loadAsync(base + 'layers.webp'); layers.colorSpace = THREE.NoColorSpace;
  const rockT = await new THREE.TextureLoader().loadAsync(base + 'rock.webp'); rockT.colorSpace = THREE.NoColorSpace;
  const m = new THREE.MeshPhysicalMaterial({ map: mats[0].map, normalMap: mats[0].normalMap, roughnessMap: mats[0].roughnessMap, roughness: 1, metalness: 0, specularIntensity: 0.3 }); // dry ground: KHR_materials_specular 0.3 as the pipelines export it (GAME_FREEZE render.materials). A scan is a flat photo of a ground that grass blades really shade and mask: at 1.0 (the hall plane match, steep view) a meadow seen at a walker's grazing angle turns into a white sky-sheen
  const U: Record<string, THREE.IUniform> = { tLayers: { value: layers }, tRock: { value: rockT }, uTile: { value: 3.0 }, uSnow: { value: 0 } };   // uSnow: ch6's first snow settling (0 = none)
  names.forEach((_, i) => { U['tD' + i] = { value: mats[i].map }; U['tN' + i] = { value: mats[i].normalMap }; U['tA' + i] = { value: mats[i].roughnessMap }; });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWorldP; varying vec3 vWorldN; attribute float wet; varying float vWet; attribute float wood; varying float vWood;' + (fields ? '\nattribute float bank; varying float vBank;' : ''))
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWorldP = (modelMatrix * vec4(transformed, 1.0)).xyz; vWorldN = normalize(mat3(modelMatrix) * objectNormal); vWet = wet; vWood = wood;' + (fields ? ' vBank = bank;' : ''));
    const decl = names.map((_, i) => `uniform sampler2D tD${i}, tN${i}, tA${i};`).join('\n');
    sh.fragmentShader = sh.fragmentShader.replace('#include <uv_pars_fragment>', `#include <uv_pars_fragment>
varying vec3 vWorldP; varying vec3 vWorldN; varying float vWet; varying float vWood; uniform sampler2D tLayers, tRock; uniform float uTile, uSnow;
${decl}
${part('m') ? 'vec4 w1;\n' + MEADOW_GLSL : ''}float gh(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float gn(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f); return mix(mix(gh(i), gh(i + vec2(1, 0)), u.x), mix(gh(i + vec2(0, 1)), gh(i + vec2(1, 1)), u.x), u.y); }
vec4 gW; vec3 gN; float gR; vec3 gC;
#ifdef E5
${E5_GLSL}
#endif
void groundMix() {
  vec4 L = vec4(texture2D(tLayers, vMapUv).rgb, texture2D(tRock, vMapUv).r);
  float slope = 1.0 - clamp(vWorldN.y, 0.0, 1.0);
  float rock = max(L.a, smoothstep(0.13, 0.25, slope));
  vec4 w = vec4(L.r, L.g, L.b, 0.0); w.rgb *= (1.0 - rock); w.a = rock;
  // break up hard layer edges the way real ground mixes (patches of each other)
  float bn = gn(vWorldP.xz * 0.18) * 0.6 + gn(vWorldP.xz * 0.9) * 0.4;
  w = max(w + (bn - 0.5) * 0.35 * (w.r + w.g), 0.0); w /= max(w.r + w.g + w.b + w.a, 1e-4);
#ifdef E5
  e5Weights(w);
#endif
  ${part('m') ? 'w1 = w;' : ''}
  vec2 wp = vec2(vWorldP.x, -vWorldP.z); vec2 p1 = wp / uTile, p2 = wp / (uTile * 3.7) + 0.31; float mixS = smoothstep(0.35, 0.65, gn(vWorldP.xz * 0.05));
  gC = vec3(0.0); gN = vec3(0.0); gR = 0.0;
  ${names.map((_, i) => `{ vec3 c = mix(texture2D(tD${i}, p1).rgb, texture2D(tD${i}, p2).rgb, mixS); vec3 nn = mix(texture2D(tN${i}, p1).xyz, texture2D(tN${i}, p2).xyz, mixS); float r = mix(texture2D(tA${i}, p1).g, texture2D(tA${i}, p2).g, mixS);
    float wi = w[${i}]; gC += c * wi; gN += nn * wi; gR += r * wi; }`).join('\n  ')}
}`)
      .replace('#include <map_fragment>', 'groundMix();\n#ifdef E5\ne5Tone();\n#endif\n { float lk = smoothstep(0.15, 0.7, vWood) * (0.55 + 0.45 * smoothstep(0.25, 0.7, gn(vWorldP.xz * 0.12))) * (0.75 + 0.25 * gn(vWorldP.xz * 1.3)); vec3 lit = vec3(0.115, 0.075, 0.042) * (0.7 + 0.6 * gn(vWorldP.xz * 6.0 + 3.1)); gC = mix(gC, lit, lk * 0.8); }   /* woodland floor: leaf litter browns the ground under a closed canopy */ ' + REAL_SWARD + ' float wetK = vWet * vWet * (0.75 + 0.25 * gn(vWorldP.xz * 0.7)); diffuseColor.rgb *= gC * mix(1.0, 0.45, wetK); if (uSnow > 0.0) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.68, 0.7, 0.74), uSnow * smoothstep(0.35, 0.75, gn(vWorldP.xz * 0.45) * 0.5 + gn(vWorldP.xz * 3.1) * 0.5 + uSnow * 0.5) * clamp(vWorldN.y * 2.0 - 1.0, 0.0, 1.0));')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * gR * mix(1.0, 0.6, wetK);')
      .replace('#include <normal_fragment_maps>', `vec3 mapN = gN * 2.0 - 1.0; mapN.xy *= normalScale; normal = normalize( tbn * mapN );`);
  };
  if (fields) { m.defines = { ...(m.defines ?? {}), E5: 1 }; m.customProgramCacheKey = () => 'groundE5'; }
  // the map/normal/roughness on the base material only switch on the right shader paths (uv, tangent frame)
  m.map!.colorSpace = THREE.SRGBColorSpace;
  m.userData.attribution = info.attribution; m.userData.U = U;
  return m;
}

// ?real: the ground past the drawn blades is still a sward. Patches (dry / lush), tussocks with shade between them, and
// the deep colour of blades seen edge-on: a scan photographed from above is paler and bluer than grass seen from 1.6 m
const REAL_SWARD = part('m') ? `{ vec3 rm = realMeadow(vWorldP.xz); float gr = (w1.r + w1.g) * (1.0 - vWood * 0.8);
  vec3 V3 = cameraPosition - vWorldP; float dist = length(V3), graz = 1.0 - clamp(V3.y / dist * 1.6, 0.0, 1.0);
  float fp = fwidth(vWorldP.x) + fwidth(vWorldP.z);   // detail finer than a pixel fades out instead of shimmering
  float t1 = rmN(vWorldP.xz * vec2(3.1, 3.7)), t2 = rmN(vWorldP.xz * 9.0 + 4.0), t3 = rmN(vWorldP.xz * 24.0);
  float k1 = 1.0 - smoothstep(0.1, 0.5, fp), k2 = 1.0 - smoothstep(0.035, 0.16, fp), k3 = 1.0 - smoothstep(0.012, 0.06, fp);
  float tus = 1.0 + (rm.z - 0.5) * 0.5 + (t1 - 0.5) * 0.75 * k1 + (t2 - 0.5) * 0.6 * k2 + (t3 - 0.5) * 0.5 * k3;
  vec3 sward = gC * realTint(rm) * vec3(1.05, 1.06, 0.62) * mix(1.0, max(tus, 0.15), 0.6 + 0.4 * graz);
  gC = mix(gC, sward, clamp(gr, 0.0, 1.0)); }` : '';

// era V's farmed floor (src/era5/valley.ts fieldAt / fieldHash, the same layout in GLSL): each field its own crop tone
// (hay meadow, grazed pasture, fresh-mown aftermath), the hedged edges a dark shrub line, the bare-mud layer kept to the
// wet margins (from the air the era I bank-mud patches on the open slopes read as brown blotches)
const E5_M = '10.0, -870.0', E5_C = '-601.0, -648.0';   // the landing meadow and the launch crest (glider.ts E5_SITE)
const E5_GLSL = `
float e5h(int i, int j, int s) { uint h = uint(i) * 747796405u + uint(j) * 1663525u + uint(s) * 2891336453u; h = (h ^ (h >> 16u)) * 0x45d9f3bu; h = (h ^ (h >> 16u)) * 0x45d9f3bu; h ^= h >> 16u; return float(h) / 4294967296.0; }
varying float vBank; float e5Field, e5Hedge, e5K;
void e5Fields() {
  float c = cos(0.42), s = sin(0.42); vec2 p = vWorldP.xz; float u = p.x * c + p.y * s, v = -p.x * s + p.y * c;
  u += 26.0 * sin(v / 260.0) + 8.0 * sin(v / 73.0 + 1.7); v += 19.0 * sin(u / 310.0) + 6.0 * sin(u / 91.0 + 0.4);
  float row = floor(v / 92.0); float us = u + e5h(int(row), 0, 5) * 128.0; float col = floor(us / 128.0);
  float fu = us / 128.0 - col, fv = v / 92.0 - row; float du = min(fu, 1.0 - fu) * 128.0, dv = min(fv, 1.0 - fv) * 92.0;
  bool hu = e5h(int(fu < 0.5 ? col : col + 1.0), int(row), 1) > 0.22, hv = e5h(int(col), int(fv < 0.5 ? row : row + 1.0), 2) > 0.3;
  e5Field = e5h(int(col), int(row), 3);
  float aa = max(fwidth(du), 0.4);   // far away the strip goes under a pixel: fade it instead of shimmering
  // the shrub line wanders a little and has gaps (gates, dead stretches); none round the landing meadow (valley.ts keeps it open)
  float wob = (gn(vec2(us, v) * 0.045) - 0.5) * 2.2, gapU = smoothstep(0.25, 0.4, gn(vec2(v / 22.0, col * 3.1))), gapV = smoothstep(0.25, 0.4, gn(vec2(us / 22.0, row * 3.1)));
  e5Hedge = max(hu ? (1.0 - smoothstep(1.7, 1.7 + aa * 1.5, abs((fu < 0.5 ? fu : fu - 1.0) * 128.0 + wob))) * gapU : 0.0, hv ? (1.0 - smoothstep(1.7, 1.7 + aa * 1.5, abs((fv < 0.5 ? fv : fv - 1.0) * 92.0 + wob))) * gapV : 0.0) * min(1.0, 4.0 / aa);
  e5Hedge *= smoothstep(300.0, 330.0, length(p - vec2(${E5_M}))) * smoothstep(100.0, 130.0, length(p - vec2(${E5_C})));
  e5K = smoothstep(0.955, 0.975, vWorldN.y) * (1.0 - smoothstep(0.1, 0.4, vWood)) * (1.0 - vWet) * (0.25 + 0.75 * smoothstep(280.0, 340.0, length(p - vec2(${E5_M}))));   // the landing meadow is one sward
}
void e5Weights(inout vec4 w) {
  e5Fields();
  // bare mud only where it is wet; elsewhere it grows over (meadow)
  float mud = w.b * (1.0 - mix(0.15, 1.0, vWet)); w.b -= mud; w.r += mud;
  // hay meadows run to the paler, sparser sward
  float hay = step(e5Field, 0.32) * e5K; float g = w.r * 0.3 * hay; w.r -= g; w.g += g;
}
void e5Tone() {
  vec3 tint = e5Field < 0.32 ? vec3(1.04, 1.03, 0.86) : e5Field < 0.58 ? vec3(0.88, 0.98, 0.86) : e5Field < 0.72 ? vec3(1.08, 1.1, 0.97) : vec3(0.97, 1.0, 0.94);
  tint *= 0.94 + 0.12 * e5h(int(e5Field * 977.0), 1, 7);
  gC *= mix(vec3(1.0), tint, e5K);
  gC *= 0.9 + 0.2 * gn(vWorldP.xz * 0.0045);   // slow light and dark over the hills (soil depth, aspect)
  gC = mix(gC, vec3(0.03, 0.045, 0.02) * (0.7 + 0.6 * gn(vWorldP.xz * 0.7)), e5Hedge * e5K * 0.9);
  gC = mix(gC, vec3(0.05, 0.06, 0.025) * (0.75 + 0.5 * gn(vWorldP.xz * 0.35)), smoothstep(0.0, 0.8, vBank) * 0.85 * (1.0 - vWet * 0.5));
}`;
