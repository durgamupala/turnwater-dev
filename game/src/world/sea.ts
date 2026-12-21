import * as THREE from 'three';
import type { Terrain } from './terrain';
import type { Water } from './water';

// Open sea for a coastal region (tools/game/coast.py writes region.json 'sea'). One flat surface at sea level: a fine
// grid over the region (vertex alpha from the depth to the carved bed, so the rocky shelf shows through in the
// shallows) and a frame out to the horizon. It uses the river's water shader (Fresnel mirror, ripples, planar
// reflection) with its own colour: a cold green-grey sea loch, and a reflected low ray meets sky, not a bank.
export function makeSea(t: Terrain, water: Water, opts: { seg?: number; far?: number } = {}) {
  const info = t.info as any; if (!info.sea || !water.material) return null;
  const y = info.sea.level_m as number, H = t.half + 100, seg = opts.seg ?? 192, far = opts.far ?? 40000;
  const pos: number[] = [], col: number[] = [], flow: number[] = [], idx: number[] = [];
  const v = (x: number, z: number, a: number) => { pos.push(x, y, z); col.push(1, 1, 1, a); flow.push(0.8, 0.6); return pos.length / 3 - 1; };
  const A = (x: number, z: number) => { const d = y - t.heightAt(THREE.MathUtils.clamp(x, -t.half, t.half), THREE.MathUtils.clamp(z, -t.half, t.half));
    return Number.isFinite(d) ? 0.93 : 0.93; };   // one alpha: a per-vertex shallows fade on this coarse grid drew the coast as 22 m stair-steps; the shore line is where the plane meets the land   // sea water is clearer than peat river water: the bed shows to ~3 m
  for (let j = 0; j <= seg; j++) for (let i = 0; i <= seg; i++) { const x = -H + 2 * H * i / seg, z = -H + 2 * H * j / seg; v(x, z, A(x, z)); }
  for (let j = 0; j < seg; j++) for (let i = 0; i < seg; i++) { const a = j * (seg + 1) + i; idx.push(a, a + seg + 1, a + 1, a + 1, a + seg + 1, a + seg + 2); }
  // the frame: 4 trapezoids from the grid's edge to `far` (all at one height, so T-junctions leave no cracks)
  const c = [[-H, -H], [H, -H], [H, H], [-H, H]], C = [[-far, -far], [far, -far], [far, far], [-far, far]];
  for (let k = 0; k < 4; k++) { const n = (k + 1) % 4; const a = v(c[k][0], c[k][1], 0.97), b = v(c[n][0], c[n][1], 0.97), d = v(C[k][0], C[k][1], 0.97), e = v(C[n][0], C[n][1], 0.97); idx.push(a, d, b, b, d, e); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 4));
  g.setAttribute('flow', new THREE.Float32BufferAttribute(flow, 2)); g.setIndex(idx); g.computeVertexNormals(); g.computeBoundingSphere();
  const base = water.material, m = base.clone(); m.color.setRGB(0.018, 0.03, 0.032);
  const horizon = { value: new THREE.Color(0.3, 0.32, 0.34) };
  m.onBeforeCompile = (sh, r) => { base.onBeforeCompile(sh, r); sh.uniforms.uBank = horizon; };
  m.customProgramCacheKey = () => 'tw-sea';
  const mesh = new THREE.Mesh(g, m); mesh.receiveShadow = true; mesh.renderOrder = 2; mesh.frustumCulled = false; mesh.name = 'sea';
  water.group.add(mesh);
  return { mesh, level: y, horizon };
}
