import * as THREE from 'three';

// Veyra's own inventions, drawn exactly as the World Clock's peoples built them: every filled cell of a design, in
// its material, at the cell size the engine judged it at. Nothing here is designed by us.
export type Design = { shape: number[]; cell_m: number | null; cells: [number, number, number, string][] };
export type Work = { name: string; said: string; credit: number; generation: number; design: Design };
export type People = { need: string; their_word: string; groups: string[]; works: Work[]; verdict: string | null; best_credit: number };
export type World = { clock: { day: number }; places: { id: string; name: string; peoples: People[] }[] };

const LOOK: Record<string, { color: number; rough: number; metal?: number }> = {
  pine: { color: 0x9a7448, rough: 0.8 }, oak: { color: 0x5e4128, rough: 0.75 }, granite: { color: 0x77736d, rough: 0.9 },
  concrete: { color: 0x8c8a84, rough: 0.95 }, ice: { color: 0xcfe4ee, rough: 0.15 }, rock_salt: { color: 0xd9d2c4, rough: 0.6 },
  wax: { color: 0xd8c38a, rough: 0.45 }, iron: { color: 0x4a4a4c, rough: 0.55, metal: 0.8 }, bronze: { color: 0x8a6232, rough: 0.4, metal: 0.9 },
};
const mats = new Map<string, THREE.MeshStandardMaterial>();
function matFor(id: string) {
  if (!mats.has(id)) { const l = LOOK[id] || { color: 0x888888, rough: 0.8 }; mats.set(id, new THREE.MeshStandardMaterial({ color: l.color, roughness: l.rough, metalness: l.metal || 0 })); }
  return mats.get(id)!;
}

/** A design as a group of instanced cells, standing on its own base, centred on x/z. */
export function buildDesign(d: Design, scale = 1) {
  const c = (d.cell_m || 0.05) * scale;
  const g = new THREE.Group();
  const by = new Map<string, [number, number, number][]>();
  for (const [x, y, z, m] of d.cells) { if (!by.has(m)) by.set(m, []); by.get(m)!.push([x, y, z]); }
  const box = new THREE.BoxGeometry(c * 0.985, c * 0.985, c * 0.985);
  const [nx, ny] = d.shape; const ox = (nx - 1) / 2, oy = (ny - 1) / 2;
  const mtx = new THREE.Matrix4();
  for (const [m, cells] of by) {
    const im = new THREE.InstancedMesh(box, matFor(m), cells.length);
    cells.forEach(([x, y, z], i) => { mtx.makeTranslation((x - ox) * c, (z + 0.5) * c, (y - oy) * c); im.setMatrixAt(i, mtx); });
    im.castShadow = im.receiveShadow = true;
    g.add(im);
  }
  return g;
}

export async function loadWorld(): Promise<World | null> {
  try { const r = await fetch('/world/world.json', { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch { return null; }
}
