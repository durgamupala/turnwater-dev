import * as THREE from 'three';
import { asset } from './loader';
import { timberFrame, smoothSolid, finish } from './craft';

// Veyra's own inventions, drawn exactly as the World Clock's peoples built them: every filled cell of a design, in
// its material, at the cell size the engine judged it at. Nothing here is designed by us.
export type Design = { shape: number[]; cell_m: number | null; cells: [number, number, number, string][] };
export type Work = { name: string; said: string; credit: number; generation: number; design: Design };
export type People = { need: string; their_word: string; groups: string[]; works: Work[]; verdict: string | null; best_credit: number };
export type World = { clock: { day: number }; places: { id: string; name: string; peoples: People[] }[] };

const LOOK: Record<string, { color: number; rough: number; metal?: number }> = {
  pine: { color: 0x6e5a44, rough: 0.88 }, oak: { color: 0x4e3b2a, rough: 0.85 }, granite: { color: 0x77736d, rough: 0.9 },
  concrete: { color: 0x8c8a84, rough: 0.95 }, ice: { color: 0xcfe4ee, rough: 0.15 }, rock_salt: { color: 0xd9d2c4, rough: 0.6 },
  wax: { color: 0xd8c38a, rough: 0.45 }, iron: { color: 0x4a4a4c, rough: 0.55, metal: 0.8 }, bronze: { color: 0x8a6232, rough: 0.4, metal: 0.9 },
};
const mats = new Map<string, THREE.MeshStandardMaterial>();
const GRAIN: Record<string, [number, number, number]> = { // [scale per metre, strength, streak (wood grain along the log)]
  pine: [9, 0.35, 1], oak: [12, 0.4, 1], granite: [26, 0.3, 0], concrete: [30, 0.18, 0], ice: [4, 0.12, 0],
  rock_salt: [18, 0.22, 0], wax: [6, 0.1, 0], iron: [20, 0.25, 0], bronze: [14, 0.2, 0],
};
export function matFor(id: string) {
  if (!mats.has(id)) {
    const l = LOOK[id] || { color: 0x888888, rough: 0.8 }; const gr = GRAIN[id] || [10, 0.2, 0];
    const m = new THREE.MeshStandardMaterial({ color: l.color, roughness: l.rough, metalness: l.metal || 0 });
    if (id === 'ice') { m.transparent = true; m.opacity = 0.82; }
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uGrain = { value: new THREE.Vector3(...gr) };
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vObj;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvObj = position;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vObj; uniform vec3 uGrain;
float h3(vec3 p){ p = fract(p*0.3183099+.1); p*=17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float n3(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f);
  return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fb(vec3 p){ return n3(p)*0.5+n3(p*2.1)*0.25+n3(p*4.3)*0.125+n3(p*8.7)*0.0625; }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
{ vec3 q = vObj*uGrain.x; float g;
  if (uGrain.z > 0.5) { g = sin(length(q.xz)*3.0 + fb(q*vec3(1.0,0.15,1.0))*7.0)*0.5+0.5; g = mix(g, fb(q*vec3(4.0,0.3,4.0)), 0.5); }
  else g = fb(q);
  diffuseColor.rgb *= 1.0 + (g-0.5)*2.0*uGrain.y;
  float grime = smoothstep(0.35, 0.0, vObj.y) * 0.25; diffuseColor.rgb *= 1.0 - grime; }`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = clamp(roughnessFactor + (fb(vObj*uGrain.x*1.7)-0.5)*0.3, 0.04, 1.0);`);
    };
    mats.set(id, m);
  }
  return mats.get(id)!;
}

/** A design made solid: timber frames at building scale, smooth crafted solids otherwise. Centred on x/z, base at 0. */
export function buildDesign(d: Design, scale = 1) {
  const c = (d.cell_m || 0.05) * scale;
  const g = new THREE.Group();
  const by = new Map<string, [number, number, number][]>();
  for (const [x, y, z, m] of d.cells) { if (!by.has(m)) by.set(m, []); by.get(m)!.push([x, y, z]); }
  const [nx, ny] = d.shape; const ox = (nx - 1) / 2, oy = (ny - 1) / 2;
  const place = (mesh: THREE.Mesh) => { mesh.position.set(-ox * c, 0.5 * c, -oy * c); mesh.castShadow = mesh.receiveShadow = true; g.add(mesh); };
  if (c >= 0.3) { // building scale: timber stands as posts and beams, the rest as moulded/stacked solids per material
    let seed = 1;
    // one standing piece: nothing floats (the largest connected part of what they built)
    const whole = new Map<string, [number, number, number][]>();
    for (const [x, y, z, m] of finish(d.cells, nx, ny, false)) { if (!whole.has(m)) whole.set(m, []); whole.get(m)!.push([x, y, z]); }
    for (const [m, cells] of whole) {
      const geo = (m === 'pine' || m === 'oak') ? timberFrame(cells, c, seed++) : smoothSolid(cells, c);
      if (geo) place(new THREE.Mesh(geo, matFor(m)));
    }
    return g;
  }
  // hand scale: one carved / moulded object, each part tinted by the material it is made of
  const cellsF = finish(d.cells, nx, ny);
  const geo = smoothSolid(cellsF.map(([x, y, z]) => [x, y, z] as [number, number, number]), c);
  if (!geo) return g;
  const at = new Map<string, string>(); for (const [x, y, z, m] of cellsF) at.set(x + ',' + y + ',' + z, m);
  const p = geo.attributes.position as THREE.BufferAttribute; const col = new Float32Array(p.count * 3); const tmp = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) / c, y = p.getZ(i) / c, z = p.getY(i) / c; // back to engine cells
    let best = '', bd = 1e9;
    for (let dz = -1; dz <= 1; dz++) for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const k = Math.round(x) + dx + ',' + (Math.round(y) + dy) + ',' + (Math.round(z) + dz); const m = at.get(k); if (!m) continue;
      const dd = (Math.round(x) + dx - x) ** 2 + (Math.round(y) + dy - y) ** 2 + (Math.round(z) + dz - z) ** 2; if (dd < bd) { bd = dd; best = m; }
    }
    tmp.setHex((LOOK[best] || LOOK.oak).color).convertSRGBToLinear(); col.set([tmp.r, tmp.g, tmp.b], i * 3);
  }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  let main = '', most = 0; for (const [m, cells] of by) if (cells.length > most) { most = cells.length; main = m; }
  const mat = matFor(main).clone(); mat.color.set(0xffffff); mat.vertexColors = true; mat.onBeforeCompile = matFor(main).onBeforeCompile;
  place(new THREE.Mesh(geo, mat));
  return g;
}

export async function loadWorld(): Promise<World | null> {
  try { const r = await fetch(asset('world/world.json'), { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch { return null; }
}

const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
/** The engines' terse record ("pode moves a load for 2 tenths of the toil of dragging") said plainly for a player. */
export function plain(said: string): string {
  let m = said.match(/moves a load for ([\d.]+) tenths of the toil/);
  if (m) { const n = +m[1]; if (n >= 10) return 'Still as hard as dragging, for now'; const k = Math.round(10 / Math.max(1, n)); return k >= 2 ? `One person now pulls what took ${WORDS[k] || k} to drag` : 'A little easier than dragging'; }
  m = said.match(/stands ([\d.]+) (\w+) high/);
  if (m) return `Stands ${m[1]} ${m[2]} tall (${m[2]} is their own measure)`.replace(/\b13\b/g, '12.9');
  m = said.match(/keeps ([\d.]+) ([\w-]+)-cubes of water/);
  if (m) return `Holds ${m[1]} ${m[2]}-cubes of water (their own measure)`.replace(/\b13\b/g, '12.9');
  return said;
}
