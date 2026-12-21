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
  group = new THREE.Group(); material!: THREE.MeshPhysicalMaterial; private uTime = { value: 0 };
  // planar reflection (the bank, its trees and reeds mirrored in the river): the scene seen from a camera mirrored in the
  // water level nearest the walker, at reduced resolution; water far from that level falls back to the sky probe/bank
  refl = { rt: null as THREE.WebGLRenderTarget | null, mat: { value: new THREE.Matrix4() }, h: { value: -1e9 }, on: { value: 0 }, tex: { value: null as THREE.Texture | null } };
  private mirror = new THREE.PerspectiveCamera(); private terrain!: Terrain; private lvlAt = new THREE.Vector3(1e9, 0, 0); private lvl = -1e9; private passes = 0; bank = { value: new THREE.Color(0.1, 0.1, 0.06) };
  /** 0 on foot .. 1 from the air (set by the view from camera height): the river then shows the sky it faces, not a dark trench */
  air = { value: 0 };
  static async load(t: Terrain, base: string, opts: { softEdge?: boolean; aerial?: boolean } = {}) {
    const w = new Water(); w.terrain = t; const info = t.info as any; if (!info.water) return w;
    void base; if (!t.water || !t.flow) return w;
    const L = t.water, F = t.flow; const CHUNK = t.CHUNK; const R = info.res, c = info.cell_m, k = (info.height_max_m - info.height_min_m) / 65534;
    const ripple = rippleTexture();
    const m = new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.035, 0.032, 0.022), roughness: 0.04, metalness: 0, ior: 1.33, specularIntensity: 1, transparent: true, vertexColors: true, depthWrite: true });   // depth: SSAO and fog read the depth buffer; without it they saw the carved bed under the water (dark terrace bands across the river)
    m.userData.ripple = ripple;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uTime = w.uTime; sh.uniforms.tRipple = { value: ripple }; sh.uniforms.uBank = w.bank; sh.uniforms.tRefl = w.refl.tex; sh.uniforms.uReflMat = w.refl.mat; sh.uniforms.uReflH = w.refl.h; sh.uniforms.uReflOn = w.refl.on; sh.uniforms.uAir = w.air;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 flow; varying vec2 vFlow; varying vec3 vWPos;' + (opts.aerial ? '\nattribute float shore; varying float vShore;' : ''))
        .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvFlow = flow; vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;' + (opts.aerial ? ' vShore = shore;' : ''));
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uTime; uniform vec3 uBank; uniform sampler2D tRipple; varying vec2 vFlow; varying vec3 vWPos; uniform sampler2D tRefl; uniform mat4 uReflMat; uniform float uReflH; uniform float uReflOn; uniform float uAir; vec2 twRip;' + (opts.aerial ? '\nvarying float vShore; float twSpk;' : ''))
        .replace('#include <color_fragment>', opts.aerial ? `#include <color_fragment>
          // seen from the air (e5): the shallows at the banks show their silty bed (warm olive), the deep middle is dark
          // peat-green water; the band between is where the eye reads "river", not "road"
          diffuseColor.rgb = mix(vec3(0.07, 0.068, 0.042), vec3(0.016, 0.032, 0.036), smoothstep(0.0, 0.8, vShore));` : '#include <color_fragment>')
        .replace('#include <normal_fragment_maps>', `{
          vec2 f = length(vFlow) > 0.01 ? normalize(vFlow) : vec2(1.0, 0.0); mat2 rot = mat2(f.x, f.y, -f.y, f.x);
          vec2 p = rot * vWPos.xz;   // along-flow / across-flow coordinates: ripples stretched across the current, carried by it
          vec3 a = texture2D(tRipple, vec2(p.x * 0.11 - uTime * 0.09, p.y * 0.16)).xyz * 2.0 - 1.0;
          vec3 b = texture2D(tRipple, vec2(p.x * 0.37 - uTime * 0.21, p.y * 0.45 + 0.3)).xyz * 2.0 - 1.0;
          vec2 s = (a.xy * 0.6 + b.xy * 0.4) * ${opts.aerial ? '(0.42 - 0.2 * smoothstep(250.0, 900.0, length(vWPos - cameraPosition)))' : '0.3'};   // a lowland river's surface is nearly flat: strong ripple slopes mirrored the bright zenith everywhere (white sheet)
          vec2 sw = transpose(rot) * s;   // back to world xz
          vec3 wn = normalize(vec3(sw.x, 1.0, sw.y)); twRip = sw;
          normal = normalize((viewMatrix * vec4(wn, 0.0)).xyz);
        }`)
        // a low reflected ray in a channel meets the far bank, its plants and trees, not open sky (no screen-space
        // reflections here): below ~12 deg the sky probe gives way to the lit bank's radiance (set by the world)
        .replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace('radiance += iblRadiance;',
          `vec3 rvw = (vec4(reflect(-geometryViewDir, geometryNormal), 0.0) * viewMatrix).xyz; iblRadiance = mix(uBank, iblRadiance, smoothstep(0.02, ${opts.aerial ? '0.1' : '0.45'}, rvw.y));
          // water at another level than the mirror plane (up/downstream): the world mirrored in ITS level is the plane's
          // mirror shifted by 2 dy, so look the mirror up at the point shifted down by 2 dy (parallax error small at range)
          float dyR = vWPos.y - uReflH; vec4 rc = uReflMat * vec4(vWPos.x, vWPos.y - 2.0 * dyR, vWPos.z, 1.0); vec2 ruv = rc.xy / rc.w + twRip * 0.06;
          float rw = uReflOn * (1.0 - smoothstep(6.0, 14.0, abs(dyR))) * step(0.001, ruv.x) * step(ruv.x, 0.999) * step(0.001, ruv.y) * step(ruv.y, 0.999);
          if (rw > 0.0) iblRadiance = mix(iblRadiance, texture2D(tRefl, ruv).rgb, rw);
          // from the air the wind-roughened surface sends a lot more sky back than a flat 2% Fresnel at this angle (aerial photos: rivers read pale, sky-tinted)
          vec3 vwd = (vec4(geometryViewDir, 0.0) * viewMatrix).xyz;   // steep views only: at grazing range Fresnel already gives the sky (boosting it there burned white)
          iblRadiance *= 1.0 + uAir * 7.0 * smoothstep(0.12, 0.5, vwd.y);
          radiance += iblRadiance;`)
          + (opts.aerial ? `
          // e5 (from the air): the deep middle takes more of the sky (a little more Fresnel than the flat polar gives at
          // these angles), and sparse sun glints wink off the ripple facets on the sun's side (scene-referred, from the
          // sun's own colour, capped so they never blow out)
          #if NUM_DIR_LIGHTS > 0
          { vec3 twR = reflect(-geometryViewDir, normal); float twL = max(dot(twR, directionalLights[0].direction), 0.0);
            vec2 twC = floor(vWPos.xz * 1.7 + vec2(uTime * 0.6, -uTime * 0.45)); float twH = fract(sin(dot(twC, vec2(127.1, 311.7))) * 43758.5453);
            float twTw = 0.5 + 0.5 * sin(uTime * 9.0 + twH * 40.0);
            twSpk = step(0.93, twH) * twTw * pow(twL, 6.0) * (0.35 + 0.65 * vShore);
            radiance += iblRadiance * 0.5 * vShore;
            reflectedLight.directSpecular += min(directionalLights[0].color * twSpk * 0.5, vec3(1.6)); }
          #endif` : ''));
    };
    w.material = m;
    for (let cz = 0; cz < (R - 1) / CHUNK; cz++) for (let cx = 0; cx < (R - 1) / CHUNK; cx++) {
      const pos: number[] = [], col: number[] = [], flow: number[] = [], idx: number[] = [], shore: number[] = []; const map = new Map<number, number>();
      const vtx = (i: number, j: number) => {
        const key = j * R + i; let v = map.get(key); if (v !== undefined) return v;
        const x = i * c - t.half, z = j * c - t.half, gnd = t.heightAt(x, z);
        // level smoothed over the neighbouring wet cells (5x5): the per-cell levels step down the valley in terraces
        let ls = 0, ln = 0; for (let dj = -2; dj <= 2; dj++) for (let di = -2; di <= 2; di++) { const ii = i + di, jj = j + dj; if (ii < 0 || jj < 0 || ii >= R || jj >= R) continue; const q = L[jj * R + ii]; if (q) { const wgt = 1 / (1 + di * di + dj * dj); ls += (q - 1) * k * wgt; ln += wgt; } }
        const lvl = ln ? ls / ln : (L[key] - 1) * k, y = gnd > lvl ? lvl - 0.4 : lvl; const depth = y - gnd; // a vertex on the dry bank dips under it, so the bank cuts the shoreline
        v = pos.length / 3; pos.push(x, y, z); flow.push(F[key * 2] / 127, F[key * 2 + 1] / 127);
        const a = THREE.MathUtils.clamp(1 - Math.exp(-Math.max(depth, 0) / 0.12), opts.aerial ? 0.97 : 0.88, opts.aerial ? 0.99 : 0.98);   // aerial (e5): the widened bed's steps must not streak the surface   // peat-stained river water hides its bed within ~0.3 m (at 0.25 the carved bed terraces showed through as pale blocks)
        // soft shore (opt-in, era V's flight): a vertex shared with dry cells fades out, so the cell-by-cell outline seen from
        // the air blurs into a smooth edge instead of stair steps
        let soft = 1; if (opts.softEdge) { let n = 0; for (const [a0, b0] of [[i - 1, j - 1], [i, j - 1], [i - 1, j], [i, j]]) { if (a0 < 0 || b0 < 0 || a0 >= R - 1 || b0 >= R - 1) continue; const q0 = b0 * R + a0; if (L[q0] && L[q0 + 1] && L[q0 + R] && L[q0 + R + 1]) n++; } soft = Math.pow(n / 4, 1.6); }
        col.push(1, 1, 1, a * soft); map.set(key, v);
        // aerial: how far into the water this vertex lies (0 at the bank .. 1 from ~4 cells in), for the shallows' tint
        if (opts.aerial) { let dmin = 5; for (let dj = -5; dj <= 5; dj++) for (let di = -5; di <= 5; di++) { const ii = i + di, jj = j + dj; if (ii < 0 || jj < 0 || ii >= R || jj >= R) continue; if (!L[jj * R + ii]) dmin = Math.min(dmin, Math.hypot(di, dj)); } shore.push(Math.min(1, Math.max(0, (dmin - 1) / 3.5))); }
        return v;
      };
      for (let j = cz * CHUNK; j < Math.min((cz + 1) * CHUNK, R - 1); j++) for (let i = cx * CHUNK; i < Math.min((cx + 1) * CHUNK, R - 1); i++) {
        const a = j * R + i; if (!L[a] || !L[a + 1] || !L[a + R] || !L[a + R + 1]) continue;
        const v0 = vtx(i, j), v1 = vtx(i + 1, j), v2 = vtx(i, j + 1), v3 = vtx(i + 1, j + 1); idx.push(v0, v2, v1, v1, v2, v3);
      }
      if (!idx.length) continue;
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 4));
      g.setAttribute('flow', new THREE.Float32BufferAttribute(flow, 2)); if (opts.aerial) g.setAttribute('shore', new THREE.Float32BufferAttribute(shore, 1)); g.setIndex(idx); g.computeVertexNormals(); g.computeBoundingSphere();
      const mesh = new THREE.Mesh(g, new URLSearchParams(location.search).has('waterdbg') ? new THREE.MeshBasicMaterial({ color: 0xff0000 }) : m); mesh.receiveShadow = !new URLSearchParams(location.search).has("wnoshadow"); mesh.renderOrder = 2; w.group.add(mesh);
    }
    return w;
  }
  update(dt: number) { this.uTime.value += dt; }
  // water level the mirror uses: the wet cell nearest the walker (searched on rings out to ~120 m when they move >5 m)
  private level(cam: THREE.Vector3) {
    if (cam.distanceToSquared(this.lvlAt) < 25) return this.lvl; this.lvlAt.copy(cam); const T = this.terrain;
    for (let r = 0; r <= 400; r += r < 60 ? 4 : 10) { const n = Math.max(1, Math.round(r * (r < 60 ? 1.6 : 0.7))); let best = -1e9;
      for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, w = T.waterAt(cam.x + Math.cos(a) * r, cam.z + Math.sin(a) * r); if (w > best) best = w; }
      if (best > -1e9) return (this.lvl = best); }
    return (this.lvl = -1e9);
  }
  reflect(renderer: THREE.WebGLRenderer, scene: THREE.Scene, cam: THREE.PerspectiveCamera, hide: (THREE.Object3D | null | undefined)[], scale = 0.5) {
    const h = this.level(cam.position); this.refl.on.value = 0; if (h < -1e8 || cam.position.y < h + 0.05 || !this.group.children.length) return;
    const size = renderer.getDrawingBufferSize(new THREE.Vector2()); const W = Math.max(64, Math.round(size.x * scale)), H = Math.max(64, Math.round(size.y * scale));
    if (!this.refl.rt) { this.refl.rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType }); this.refl.tex.value = this.refl.rt.texture; }
    if (this.refl.rt.width !== W || this.refl.rt.height !== H) this.refl.rt.setSize(W, H);
    const M = this.mirror; cam.updateMatrixWorld();
    M.copy(cam, false); M.position.set(cam.position.x, 2 * h - cam.position.y, cam.position.z);
    const dir = cam.getWorldDirection(new THREE.Vector3()); const tgt = cam.position.clone().add(dir); tgt.y = 2 * h - tgt.y;
    M.up.set(0, -1, 0); M.lookAt(tgt); M.updateMatrixWorld(); M.projectionMatrix.copy(cam.projectionMatrix);
    // oblique near plane at the water surface: nothing under the water ends up in the mirror
    const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -h).applyMatrix4(M.matrixWorldInverse);
    const cp = new THREE.Vector4(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant), P = M.projectionMatrix.elements;
    const qv = new THREE.Vector4((Math.sign(cp.x) + P[8]) / P[0], (Math.sign(cp.y) + P[9]) / P[5], -1, (1 + P[10]) / P[14]);
    cp.multiplyScalar(2 / cp.dot(qv)); P[2] = cp.x; P[6] = cp.y; P[10] = cp.z + 1 - 0.003; P[14] = cp.w; M.projectionMatrixInverse.copy(M.projectionMatrix).invert();
    this.refl.mat.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(M.projectionMatrix).multiply(M.matrixWorldInverse);
    const was = hide.map((o) => (o ? o.visible : false)); hide.forEach((o) => { if (o) o.visible = false; }); this.group.visible = false;
    const prev = renderer.getRenderTarget(), au = renderer.shadowMap.autoUpdate; if (++this.passes > 3) renderer.shadowMap.autoUpdate = false;   // (only once the main pass has made the shadow maps: with none yet, every receiver drew nothing)   // the mirror reuses this frame's shadow maps (re-rendering them per pass doubled the frame on phones)
    renderer.setRenderTarget(this.refl.rt); renderer.clear(); renderer.render(scene, M); renderer.setRenderTarget(prev); renderer.shadowMap.autoUpdate = au;
    hide.forEach((o, i) => { if (o) o.visible = was[i]; }); this.group.visible = true; this.refl.h.value = h; this.refl.on.value = 1;
  }
}
