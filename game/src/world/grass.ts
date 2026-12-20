import * as THREE from 'three';
import type { Terrain } from './terrain';
import { wind } from './scatter';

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
  constructor(private terrain: Terrain, quality = 1) {
    this.R = 8 + 6 * Math.min(1, quality); this.dens = 40 + 60 * Math.min(1, quality);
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
    m.customProgramCacheKey = () => 'grass-blades';
    this.mesh = new THREE.Mesh(g, m); this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.castShadow = false; this.mesh.name = 'grass_blades';
  }
  update(cam: THREE.Vector3) {
    if (cam.distanceTo(this.last) < 1.5) return; this.last.copy(cam);
    const T = this.terrain, R = this.R, P = this.aPos.array as Float32Array, S = this.aShape.array as Float32Array; let n = 0;
    const x0 = Math.floor(cam.x - R), x1 = Math.ceil(cam.x + R), z0 = Math.floor(cam.z - R), z1 = Math.ceil(cam.z + R);
    for (let cz = z0; cz < z1; cz++) for (let cx = x0; cx < x1; cx++) {
      const dc = Math.hypot(cx + 0.5 - cam.x, cz + 0.5 - cam.z); if (dc > R + 1) continue;
      const L = T.layersAt(cx + 0.5, cz + 0.5); const cover = Math.min(1, L.meadow * 1.1 + L.dry * 0.8 + L.soil * 0.25) * (1 - L.rock);
      if (cover < 0.05) continue;
      if (T.waterAt(cx + 0.5, cz + 0.5) > T.heightAt(cx + 0.5, cz + 0.5) - 0.1) continue;
      let k = Math.floor(this.dens * cover + hash(cx, cz, 1)); if (this.clear.some((c) => Math.hypot(cx - c.x, cz - c.z) < c.r)) k = Math.floor(k * 0.15);
      const tall = 0.6 + 0.8 * hash(cx >> 3, cz >> 3, 9);   // sward height varies in patches
      for (let i = 0; i < k && n < this.cap; i++) {
        const x = cx + hash(cx, cz, i * 3 + 11), z = cz + hash(cx, cz, i * 3 + 12); const d = Math.hypot(x - cam.x, z - cam.z); if (d > R) continue;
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
