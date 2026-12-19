import * as THREE from 'three';
import type { Terrain } from './terrain';

// Rivers: the water surface tools/game/rivers.py wrote over the carved channels (water.bin level per cell, flow.bin
// downstream direction). One mesh per 64-cell chunk that holds water, at source-cell spacing; the carved banks hide the
// edges. The surface is a dielectric mirror of the sky with Fresnel (MeshPhysical, IOR 1.33), peat-dark body colour,
// see-through where shallow (vertex alpha from the depth to the carved bed), and ripples (two tileable normal fields)
// drifting downstream at each vertex's own flow direction.

function rippleTexture(n = 256) {
  // tileable height field: a few dozen sine waves with integer wave numbers, steeper short waves (wind/current ripples)
  const rnd = (() => { let s = 7; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })();
  const W: [number, number, number, number][] = [];
  for (let i = 0; i < 40; i++) { const k = 2 + Math.floor(rnd() * 22), a = rnd() * Math.PI * 2; const kx = Math.round(Math.cos(a) * k), ky = Math.round(Math.sin(a) * k * 0.6); if (kx || ky) W.push([kx, ky, 1 / Math.pow(Math.hypot(kx, ky), 1.1), rnd() * 6.283]); }
  const d = new Uint8Array(n * n * 4);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    let dx = 0, dy = 0; const u = x / n, v = y / n;
    for (const [kx, ky, a, p] of W) { const c = Math.cos(6.283 * (kx * u + ky * v) + p) * a * 6.283; dx += c * kx; dy += c * ky; }
    const s = 0.012; const nx = -dx * s, ny = -dy * s, l = Math.hypot(nx, ny, 1); const i = (y * n + x) * 4;
    d[i] = (nx / l * 0.5 + 0.5) * 255; d[i + 1] = (ny / l * 0.5 + 0.5) * 255; d[i + 2] = (1 / l * 0.5 + 0.5) * 255; d[i + 3] = 255;
  }
  const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  return t;
}

export class Water {
  group = new THREE.Group(); material!: THREE.MeshPhysicalMaterial; private uTime = { value: 0 }; bank = { value: new THREE.Color(0.1, 0.1, 0.06) };
  static async load(t: Terrain, base: string) {
    const w = new Water(); const info = t.info as any; if (!info.water) return w;
    void base; if (!t.water || !t.flow) return w;
    const L = t.water, F = t.flow; const CHUNK = t.CHUNK; const R = info.res, c = info.cell_m, k = (info.height_max_m - info.height_min_m) / 65534;
    const ripple = rippleTexture();
    const m = new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.035, 0.032, 0.022), roughness: 0.04, metalness: 0, ior: 1.33, specularIntensity: 1, transparent: true, vertexColors: true, depthWrite: false });
    m.userData.ripple = ripple;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uTime = w.uTime; sh.uniforms.tRipple = { value: ripple }; sh.uniforms.uBank = w.bank;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 flow; varying vec2 vFlow; varying vec3 vWPos;')
        .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvFlow = flow; vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uTime; uniform vec3 uBank; uniform sampler2D tRipple; varying vec2 vFlow; varying vec3 vWPos;')
        .replace('#include <normal_fragment_maps>', `{
          vec2 f = length(vFlow) > 0.01 ? normalize(vFlow) : vec2(1.0, 0.0); mat2 rot = mat2(f.x, f.y, -f.y, f.x);
          vec2 p = rot * vWPos.xz;   // along-flow / across-flow coordinates: ripples stretched across the current, carried by it
          vec3 a = texture2D(tRipple, vec2(p.x * 0.11 - uTime * 0.09, p.y * 0.16)).xyz * 2.0 - 1.0;
          vec3 b = texture2D(tRipple, vec2(p.x * 0.37 - uTime * 0.21, p.y * 0.45 + 0.3)).xyz * 2.0 - 1.0;
          vec2 s = (a.xy * 0.6 + b.xy * 0.4);
          vec2 sw = transpose(rot) * s;   // back to world xz
          vec3 wn = normalize(vec3(sw.x, 1.0, sw.y));
          normal = normalize((viewMatrix * vec4(wn, 0.0)).xyz);
        }`)
        // a low reflected ray in a channel meets the far bank, its plants and trees, not open sky (no screen-space
        // reflections here): below ~12 deg the sky probe gives way to the lit bank's radiance (set by the world)
        .replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace('radiance += iblRadiance;',
          'vec3 rvw = (vec4(reflect(-geometryViewDir, geometryNormal), 0.0) * viewMatrix).xyz; iblRadiance = mix(uBank, iblRadiance, smoothstep(0.0, 0.21, rvw.y)); radiance += iblRadiance;'));
    };
    w.material = m;
    for (let cz = 0; cz < (R - 1) / CHUNK; cz++) for (let cx = 0; cx < (R - 1) / CHUNK; cx++) {
      const pos: number[] = [], col: number[] = [], flow: number[] = [], idx: number[] = []; const map = new Map<number, number>();
      const vtx = (i: number, j: number) => {
        const key = j * R + i; let v = map.get(key); if (v !== undefined) return v;
        const x = i * c - t.half, z = j * c - t.half, gnd = t.heightAt(x, z), lvl = (L[key] - 1) * k, y = gnd > lvl ? lvl - 0.4 : lvl; const depth = y - gnd; // a vertex on the dry bank dips under it, so the bank cuts the shoreline
        v = pos.length / 3; pos.push(x, y, z); flow.push(F[key * 2] / 127, F[key * 2 + 1] / 127);
        const a = THREE.MathUtils.clamp(1 - Math.exp(-Math.max(depth, 0) / 0.45), 0.25, 0.97); col.push(1, 1, 1, a); map.set(key, v); return v;
      };
      for (let j = cz * CHUNK; j < Math.min((cz + 1) * CHUNK, R - 1); j++) for (let i = cx * CHUNK; i < Math.min((cx + 1) * CHUNK, R - 1); i++) {
        const a = j * R + i; if (!L[a] || !L[a + 1] || !L[a + R] || !L[a + R + 1]) continue;
        const v0 = vtx(i, j), v1 = vtx(i + 1, j), v2 = vtx(i, j + 1), v3 = vtx(i + 1, j + 1); idx.push(v0, v2, v1, v1, v2, v3);
      }
      if (!idx.length) continue;
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 4));
      g.setAttribute('flow', new THREE.Float32BufferAttribute(flow, 2)); g.setIndex(idx); g.computeVertexNormals(); g.computeBoundingSphere();
      const mesh = new THREE.Mesh(g, new URLSearchParams(location.search).has('waterdbg') ? new THREE.MeshBasicMaterial({ color: 0xff0000 }) : m); mesh.receiveShadow = true; mesh.renderOrder = 2; w.group.add(mesh);
    }
    return w;
  }
  update(dt: number) { this.uTime.value += dt; }
}
