import * as THREE from 'three';
import { url } from '../assets';
import { groundMaterial } from '../ground';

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
  material!: THREE.MeshPhysicalMaterial; CHUNK = CHUNK0; LEVELS = LEVELS0;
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

  static async load(name: string) {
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
    t.material = await makeGroundMaterial(base, t.info);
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
    const n = cells + 1, skirt = 4 * n; const wet = new Float32Array(n * n + skirt), wood = new Float32Array(n * n + skirt); const pos = new Float32Array((n * n + skirt) * 3), nor = new Float32Array((n * n + skirt) * 3), uv = new Float32Array((n * n + skirt) * 2);
    const x0 = cx * CHUNK, z0 = cz * CHUNK; const S = this.info.res - 1;
    const v = new THREE.Vector3();
    const put = (k: number, gx: number, gz: number, drop: number) => {
      const wx = gx * c - this.half, wz = gz * c - this.half;
      const y = (step < 1 ? this.heightAt(wx, wz) : this.heightAtGrid(gx, gz) + (step <= 1 ? detail(wx, wz) : 0)) - drop;
      pos[k * 3] = wx; pos[k * 3 + 1] = y; pos[k * 3 + 2] = wz;
      // wet margin: ground within ~0.7 m above the nearest river level is dark, wet and glossy (capillary rise + splash)
      let wl = -Infinity; if (this.water) for (const [dx, dz] of [[0, 0], [c, 0], [-c, 0], [0, c], [0, -c]]) wl = Math.max(wl, this.waterAt(wx + dx, wz + dz));
      wood[k] = Math.min(1, this.coverAt(wx, wz).woods * 1.3);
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
    g.setAttribute('position', new THREE.BufferAttribute(pos.subarray(0, k * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor.subarray(0, k * 3), 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv.subarray(0, k * 2), 2)); g.setAttribute('wet', new THREE.BufferAttribute(wet.subarray(0, k), 1)); g.setAttribute('wood', new THREE.BufferAttribute(wood.subarray(0, k), 1));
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
async function makeGroundMaterial(base: string, info: RegionInfo) {
  const names = ['leafy_grass', 'sparse_grass', 'brown_mud_02', 'rocky_terrain_02'];
  const mats = await Promise.all(names.map((n) => groundMaterial(n)));
  const layers = await new THREE.TextureLoader().loadAsync(base + 'layers.webp'); layers.colorSpace = THREE.NoColorSpace;
  const rockT = await new THREE.TextureLoader().loadAsync(base + 'rock.webp'); rockT.colorSpace = THREE.NoColorSpace;
  const m = new THREE.MeshPhysicalMaterial({ map: mats[0].map, normalMap: mats[0].normalMap, roughnessMap: mats[0].roughnessMap, roughness: 1, metalness: 0, specularIntensity: 0.3 }); // dry ground: KHR_materials_specular 0.3 as the pipelines export it (GAME_FREEZE render.materials). A scan is a flat photo of a ground that grass blades really shade and mask: at 1.0 (the hall plane match, steep view) a meadow seen at a walker's grazing angle turns into a white sky-sheen
  const U: Record<string, THREE.IUniform> = { tLayers: { value: layers }, tRock: { value: rockT }, uTile: { value: 3.0 }, uSnow: { value: 0 } };   // uSnow: ch6's first snow settling (0 = none)
  names.forEach((_, i) => { U['tD' + i] = { value: mats[i].map }; U['tN' + i] = { value: mats[i].normalMap }; U['tA' + i] = { value: mats[i].roughnessMap }; });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWorldP; varying vec3 vWorldN; attribute float wet; varying float vWet; attribute float wood; varying float vWood;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWorldP = (modelMatrix * vec4(transformed, 1.0)).xyz; vWorldN = normalize(mat3(modelMatrix) * objectNormal); vWet = wet; vWood = wood;');
    const decl = names.map((_, i) => `uniform sampler2D tD${i}, tN${i}, tA${i};`).join('\n');
    sh.fragmentShader = sh.fragmentShader.replace('#include <uv_pars_fragment>', `#include <uv_pars_fragment>
varying vec3 vWorldP; varying vec3 vWorldN; varying float vWet; varying float vWood; uniform sampler2D tLayers, tRock; uniform float uTile, uSnow;
${decl}
float gh(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float gn(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f); return mix(mix(gh(i), gh(i + vec2(1, 0)), u.x), mix(gh(i + vec2(0, 1)), gh(i + vec2(1, 1)), u.x), u.y); }
vec4 gW; vec3 gN; float gR; vec3 gC;
void groundMix() {
  vec4 L = vec4(texture2D(tLayers, vMapUv).rgb, texture2D(tRock, vMapUv).r);
  float slope = 1.0 - clamp(vWorldN.y, 0.0, 1.0);
  float rock = max(L.a, smoothstep(0.13, 0.25, slope));
  vec4 w = vec4(L.r, L.g, L.b, 0.0); w.rgb *= (1.0 - rock); w.a = rock;
  // break up hard layer edges the way real ground mixes (patches of each other)
  float bn = gn(vWorldP.xz * 0.18) * 0.6 + gn(vWorldP.xz * 0.9) * 0.4;
  w = max(w + (bn - 0.5) * 0.35 * (w.r + w.g), 0.0); w /= max(w.r + w.g + w.b + w.a, 1e-4);
  vec2 wp = vec2(vWorldP.x, -vWorldP.z); vec2 p1 = wp / uTile, p2 = wp / (uTile * 3.7) + 0.31; float mixS = smoothstep(0.35, 0.65, gn(vWorldP.xz * 0.05));
  gC = vec3(0.0); gN = vec3(0.0); gR = 0.0;
  ${names.map((_, i) => `{ vec3 c = mix(texture2D(tD${i}, p1).rgb, texture2D(tD${i}, p2).rgb, mixS); vec3 nn = mix(texture2D(tN${i}, p1).xyz, texture2D(tN${i}, p2).xyz, mixS); float r = mix(texture2D(tA${i}, p1).g, texture2D(tA${i}, p2).g, mixS);
    float wi = w[${i}]; gC += c * wi; gN += nn * wi; gR += r * wi; }`).join('\n  ')}
}`)
      .replace('#include <map_fragment>', 'groundMix(); { float lk = smoothstep(0.15, 0.7, vWood) * (0.55 + 0.45 * smoothstep(0.25, 0.7, gn(vWorldP.xz * 0.12))) * (0.75 + 0.25 * gn(vWorldP.xz * 1.3)); vec3 lit = vec3(0.115, 0.075, 0.042) * (0.7 + 0.6 * gn(vWorldP.xz * 6.0 + 3.1)); gC = mix(gC, lit, lk * 0.8); }   /* woodland floor: leaf litter browns the ground under a closed canopy */ float wetK = vWet * vWet * (0.75 + 0.25 * gn(vWorldP.xz * 0.7)); diffuseColor.rgb *= gC * mix(1.0, 0.45, wetK); if (uSnow > 0.0) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.68, 0.7, 0.74), uSnow * smoothstep(0.35, 0.75, gn(vWorldP.xz * 0.45) * 0.5 + gn(vWorldP.xz * 3.1) * 0.5 + uSnow * 0.5) * clamp(vWorldN.y * 2.0 - 1.0, 0.0, 1.0));')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * gR * mix(1.0, 0.6, wetK);')
      .replace('#include <normal_fragment_maps>', `vec3 mapN = gN * 2.0 - 1.0; mapN.xy *= normalScale; normal = normalize( tbn * mapN );`);
  };
  // the map/normal/roughness on the base material only switch on the right shader paths (uv, tangent frame)
  m.map!.colorSpace = THREE.SRGBColorSpace;
  m.userData.attribution = info.attribution; m.userData.U = U;
  return m;
}
