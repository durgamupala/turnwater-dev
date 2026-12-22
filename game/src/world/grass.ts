import * as THREE from 'three';
import type { Terrain } from './terrain';
import { wind } from './scatter';
import { url } from '../assets';
import { aniso, ULTRA_Q } from '../tier';
import { REAL, part, MEADOW_GLSL } from '../realframe';

// Close meadow sward: what a walker sees at their feet in an unmanaged river-valley meadow is a near-closed carpet of
// thousands of fine blades (0.15-0.6 m, green mixed with last year's straw), not separate clumps on bare ground. The scan
// clumps (scatter.ts) give the species and the far texture; this layer adds the individual blades within ~14 m
// (phones ~9 m), one instanced draw. Blades are placed per 1 m world cell from a hash (the same spot always grows the
// same blades), thinned by the region's meadow/dry layers, shrink to nothing toward the edge of the radius (no ring),
// lean and bend in the shared wind field, and are lit with up-bent normals like the scan grass (light passes through).
const hash = (a: number, b: number, c: number) => {
  let h = (Math.imul(a | 0, 0x27d4eb2d) ^ Math.imul(b | 0, 0x165667b1) ^ Math.imul(c | 0, 0x9e3779b1)) >>> 0;
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b) >>> 0; h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35) >>> 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

export class Grass {
  mesh: THREE.Mesh; private geo: THREE.InstancedBufferGeometry; private aPos: THREE.InstancedBufferAttribute; private aShape: THREE.InstancedBufferAttribute;
  private last = new THREE.Vector3(1e9, 0, 0); private cap: number; private R: number; private dens: number;
  clear: { x: number; z: number; r: number }[] = [];
  /** no blades at all inside these (the fire pit: stems poking up through a burning fire read as broken) */
  holes: { x: number; z: number; r: number }[] = [];
  constructor(private terrain: Terrain, quality = 1) {
    this.R = 8 + 6 * Math.min(ULTRA_Q, quality); this.dens = 40 + 60 * Math.min(ULTRA_Q, quality);   // q > 1 only on the desktop 4K tier
    this.cap = Math.ceil(Math.PI * this.R * this.R * this.dens * 0.9);
    // one blade: 5 rows of 2 verts (x = -0.5..0.5 across, y = 0..1 along), tapering to a point
    const S = 5, pos: number[] = [], idx: number[] = [];
    for (let i = 0; i <= S; i++) { const t = i / S; if (i < S) pos.push(-0.5, t, 0, 0.5, t, 0); else pos.push(0, 1, 0); }
    for (let i = 0; i < S; i++) { const a = i * 2; if (i < S - 1) idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); else idx.push(a, a + 1, a + 2); }
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
    g.setAttribute('normal', new THREE.Float32BufferAttribute(new Array(pos.length).fill(0).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
    this.aPos = new THREE.InstancedBufferAttribute(new Float32Array(this.cap * 4), 4); this.aShape = new THREE.InstancedBufferAttribute(new Float32Array(this.cap * 4), 4);
    this.aPos.setUsage(THREE.DynamicDrawUsage); this.aShape.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('aPos', this.aPos); g.setAttribute('aShape', this.aShape); g.instanceCount = 0; this.geo = g;
    const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.82, side: THREE.DoubleSide });
    if (REAL) m.defines = { ...(m.defines ?? {}), REAL_LEAF: 1 };
    const W = wind.dir;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uWindT = wind.t; sh.uniforms.uWindS = wind.strength;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>
        uniform float uWindT; uniform float uWindS; attribute vec4 aPos; attribute vec4 aShape; varying vec3 vGrass; varying float vT;`)
        .replace('#include <beginnormal_vertex>', `vec3 objectNormal = normalize(vec3(sin(aPos.w) * 0.25, 1.0, cos(aPos.w) * 0.25));
          #ifdef USE_TANGENT
          vec3 objectTangent = vec3(1.0, 0.0, 0.0);
          #endif`)
        .replace('#include <begin_vertex>', `
          float t = position.y, H = aShape.x, Wd = aShape.y * (1.0 - t * t * 0.85);
          float cy = cos(aPos.w), sy = sin(aPos.w);
          vec3 across = vec3(cy, 0.0, -sy), fwd = vec3(sy, 0.0, cy);
          float along = dot(aPos.xz, vec2(${W.x.toFixed(4)}, ${W.z.toFixed(4)}));
          float gust = 0.55 + 0.45 * sin(along * 0.045 - uWindT * 0.27);
          float ph = aShape.w * 6.2831;
          vec3 wd = vec3(${W.x.toFixed(4)}, 0.0, ${W.z.toFixed(4)});
          float bend = aShape.z + 0.22 * uWindS * gust * (1.0 + 0.4 * sin(uWindT * 2.3 + ph + along * 0.3));
          vec3 transformed = aPos.xyz + across * position.x * Wd + vec3(0.0, t * H * (1.0 - 0.25 * bend * bend), 0.0)
            + (fwd * aShape.z + wd * (bend - aShape.z)) * H * t * t;
          vGrass = vec3(aShape.w, H, 0.0); vT = t;`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGrass; varying float vT;')
        .replace('#include <color_fragment>', `#include <color_fragment>
          // linear albedo of live meadow grass ~0.04-0.08 green, straw ~0.15; tips paler, bases in shade of the sward
          vec3 live = mix(vec3(0.045, 0.085, 0.020), vec3(0.075, 0.110, 0.030), fract(vGrass.x * 7.13));
          vec3 straw = vec3(0.150, 0.125, 0.060);
          vec3 c = mix(live, straw, step(0.86, fract(vGrass.x * 3.71)) * 0.85 + vT * 0.12);
          c *= mix(0.45, 1.15, smoothstep(0.0, 0.8, vT));
          diffuseColor.rgb *= c;`)
        .replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace(/float faceDirection = gl_FrontFacing \? 1\.0 : - 1\.0;/, 'float faceDirection = 1.0;'));
    };
    if (part('m')) { const prev = m.onBeforeCompile; m.onBeforeCompile = (sh, r) => { prev.call(m, sh, r);   // ?real: the meadow's own patches
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vReal;' + MEADOW_GLSL).replace('vT = t;', 'vT = t; vReal = realTint(realMeadow(aPos.xz));');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vReal;').replace('diffuseColor.rgb *= c;', 'diffuseColor.rgb *= c * vReal * 1.25;'); }; }
    m.customProgramCacheKey = () => 'grass-blades';
    this.mesh = new THREE.Mesh(g, m); this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.castShadow = false; this.mesh.name = 'grass_blades';
  }
  update(cam: THREE.Vector3) {
    if (cam.distanceTo(this.last) < 1.5) return; this.last.copy(cam);
    const T = this.terrain, R = this.R, P = this.aPos.array as Float32Array, S = this.aShape.array as Float32Array; let n = 0;
    const x0 = Math.floor(cam.x - R), x1 = Math.ceil(cam.x + R), z0 = Math.floor(cam.z - R), z1 = Math.ceil(cam.z + R);
    for (let cz = z0; cz < z1; cz++) for (let cx = x0; cx < x1; cx++) {
      const dc = Math.hypot(cx + 0.5 - cam.x, cz + 0.5 - cam.z); if (dc > R + 1) continue;
      const L = T.layersAt(cx + 0.5, cz + 0.5); const Cv = T.coverAt(cx + 0.5, cz + 0.5); const cover = Math.min(1, L.meadow * 1.1 + L.dry * 0.8 + L.soil * 0.25) * (1 - L.rock) * (1 - 0.8 * Math.min(1, Cv.woods * 1.3));   // shade under a closed canopy: sparse grass on a leaf-litter floor
      if (cover < 0.05) continue;
      if (T.waterAt(cx + 0.5, cz + 0.5) > T.heightAt(cx + 0.5, cz + 0.5) - 0.1) continue;
      let k = Math.floor(this.dens * cover + hash(cx, cz, 1)); if (this.clear.some((c) => Math.hypot(cx - c.x, cz - c.z) < c.r)) k = Math.floor(k * 0.15);
      const tall = 0.6 + 0.8 * hash(cx >> 3, cz >> 3, 9);   // sward height varies in patches
      for (let i = 0; i < k && n < this.cap; i++) {
        const x = cx + hash(cx, cz, i * 3 + 11), z = cz + hash(cx, cz, i * 3 + 12); const d = Math.hypot(x - cam.x, z - cam.z); if (d > R) continue;
        if (this.holes.length && this.holes.some((h) => Math.hypot(x - h.x, z - h.z) < h.r)) continue;
        const fade = Math.min(1, (R - d) / (R * 0.35)); const r = hash(cx, cz, i * 3 + 13);
        let H = (0.16 + 0.38 * r * r) * tall * fade; if (r > 0.985) H *= 1.8;   // a few stems stand above the sward
        if (H < 0.03) continue;
        P[n * 4] = x; P[n * 4 + 1] = T.heightAt(x, z) - 0.02; P[n * 4 + 2] = z; P[n * 4 + 3] = hash(cx, cz, i * 7 + 5) * Math.PI * 2;
        S[n * 4] = H; S[n * 4 + 1] = 0.008 + 0.010 * hash(cx, cz, i * 5 + 3); S[n * 4 + 2] = 0.1 + 0.45 * hash(cx, cz, i * 5 + 4); S[n * 4 + 3] = hash(cx, cz, i * 5 + 6);
        n++;
      }
    }
    this.geo.instanceCount = n; this.aPos.needsUpdate = true; this.aShape.needsUpdate = true;
  }
}

// Woodland floor: last autumn's leaves (oak, birch, alder, hazel; drawn atlas public/scatter/litter_atlas.webp) lying
// almost flat under the trees, thickest where the cover map says woods, thinning into the meadow at the wood edge.
// Within ~12 m (phones ~8 m), one instanced draw; farther out the scan ground reads as the floor. Per 1 m world cell
// from a hash, like the blades.
export class Litter {
  holes: { x: number; z: number; r: number }[] = [];
  mesh: THREE.Mesh; private geo: THREE.InstancedBufferGeometry; private aPos: THREE.InstancedBufferAttribute; private aLeaf: THREE.InstancedBufferAttribute;
  private last = new THREE.Vector3(1e9, 0, 0); private cap: number; private R: number; private dens: number;
  constructor(private terrain: Terrain, quality: number, tex: THREE.Texture) {
    this.R = 6 + 6 * Math.min(ULTRA_Q, quality); this.dens = 110 + 150 * Math.min(ULTRA_Q, quality); this.cap = Math.ceil(Math.PI * this.R * this.R * this.dens * 0.8);
    const g = new THREE.InstancedBufferGeometry(); const q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv);
    g.setAttribute('normal', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1], 3));
    this.aPos = new THREE.InstancedBufferAttribute(new Float32Array(this.cap * 4), 4); this.aLeaf = new THREE.InstancedBufferAttribute(new Float32Array(this.cap * 4), 4);
    this.aPos.setUsage(THREE.DynamicDrawUsage); this.aLeaf.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aPos', this.aPos); g.setAttribute('aLeaf', this.aLeaf); g.instanceCount = 0; this.geo = g;
    const m = new THREE.MeshStandardMaterial({ map: tex, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.9 }); m.alphaToCoverage = true;
    m.onBeforeCompile = (sh) => {
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aPos; attribute vec4 aLeaf;')
        .replace('#include <uv_vertex>', '#include <uv_vertex>\nvMapUv = (vec2(mod(aLeaf.x, 4.0), floor(aLeaf.x / 4.0)) + vec2(uv.x, uv.y)) / 4.0; vMapUv.y = 1.0 - vMapUv.y; vMapUv.y = 1.0 - vMapUv.y;')
        .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(sin(aLeaf.z) * 0.3, 1.0, sin(aLeaf.w) * 0.3);\n#ifdef USE_TANGENT\nvec3 objectTangent = vec3(1.0, 0.0, 0.0);\n#endif')
        .replace('#include <begin_vertex>', `
          vec3 p = vec3(position.x, 0.0, -position.y) * aLeaf.y;
          p.y += (p.x * sin(aLeaf.z) + p.z * sin(aLeaf.w)) + 0.02 * aLeaf.y * (1.0 - 4.0 * position.x * position.x);   // tilt + slight curl
          float cy = cos(aPos.w), sy = sin(aPos.w);
          vec3 transformed = aPos.xyz + vec3(cy * p.x + sy * p.z, p.y, -sy * p.x + cy * p.z);`);
    };
    m.customProgramCacheKey = () => 'litter';
    this.mesh = new THREE.Mesh(g, m); this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.castShadow = false; this.mesh.name = 'leaf_litter';
  }
  static async load(terrain: Terrain, quality = 1) {
    const tex = await new THREE.TextureLoader().loadAsync(url('scatter/litter_atlas.webp')); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = aniso(8);
    return new Litter(terrain, quality, tex);
  }
  update(cam: THREE.Vector3) {
    if (cam.distanceTo(this.last) < 1.5) return; this.last.copy(cam);
    const T = this.terrain, R = this.R, P = this.aPos.array as Float32Array, S = this.aLeaf.array as Float32Array; let n = 0;
    for (let cz = Math.floor(cam.z - R); cz < cam.z + R; cz++) for (let cx = Math.floor(cam.x - R); cx < cam.x + R; cx++) {
      if ((cx + 0.5 - cam.x) ** 2 + (cz + 0.5 - cam.z) ** 2 > (R + 1) ** 2) continue;
      const C = T.coverAt(cx + 0.5, cz + 0.5); const w = Math.min(1, C.woods * 1.3 + C.scrub * 0.5); if (w < 0.08) continue;
      if (T.waterAt(cx + 0.5, cz + 0.5) > T.heightAt(cx + 0.5, cz + 0.5) - 0.1) continue;
      const k = Math.floor(this.dens * w * w + hash(cx, cz, 41));
      for (let i = 0; i < k && n < this.cap; i++) {
        const x = cx + hash(cx, cz, i * 3 + 51), z = cz + hash(cx, cz, i * 3 + 52); const d = Math.hypot(x - cam.x, z - cam.z); if (d > R) continue;
        if (this.holes.some((h) => Math.hypot(x - h.x, z - h.z) < h.r)) continue;   // nothing lying in the fire pit
        const r = hash(cx, cz, i * 5 + 53);
        P[n * 4] = x; P[n * 4 + 1] = T.heightAt(x, z) + 0.012 + 0.006 * (i % 3); P[n * 4 + 2] = z; P[n * 4 + 3] = r * 6.2831;
        S[n * 4] = Math.floor(hash(cx, cz, i * 5 + 54) * 16); S[n * 4 + 1] = 0.08 + 0.08 * hash(cx, cz, i * 5 + 55); S[n * 4 + 2] = (hash(cx, cz, i * 5 + 56) - 0.5) * 0.5; S[n * 4 + 3] = (hash(cx, cz, i * 5 + 57) - 0.5) * 0.5;
        n++;
      }
    }
    this.geo.instanceCount = n; this.aPos.needsUpdate = true; this.aLeaf.needsUpdate = true;
  }
}
