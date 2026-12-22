import * as THREE from 'three';
// ?retex=1: models whose albedo was repainted from four views by an image model (tools/game/retex.mjs) and baked back into
// their own UVs. public/tex/retex/index.json: { "<id>": { "<material>": { file, gain:[r,g,b], nrm } } }; `gain` also tints hair cards.
export const retexOn = (new URLSearchParams(location.search).get('retex') ?? '0') !== '0';
interface Entry { file: string; gain: number[]; nrm: number }
let index: Promise<Record<string, Record<string, Entry>>> | null = null; const tl = new THREE.TextureLoader(); const base = import.meta.env.BASE_URL + 'tex/retex/';
export async function applyRetex(id: string, root: THREE.Object3D) {
  index ??= fetch(base + 'index.json').then((r) => r.json()).catch(() => ({})); const e = (await index)[id]; if (!e) return;
  const mats = new Set<THREE.MeshStandardMaterial>(); root.traverse((o) => { const m = (o as THREE.Mesh).material; if (m) (Array.isArray(m) ? m : [m]).forEach((x) => mats.add(x as THREE.MeshStandardMaterial)); });
  // LOD1/2 often carry their own copy of the material on the same picture: they follow it
  const key = (m: THREE.MeshStandardMaterial) => m.name.replace(/\W+/g, '_'), bySrc = new Map<unknown, Entry>(); for (const m of mats) if (m.map && e[key(m)]) bySrc.set(m.map.source, e[key(m)]);
  for (const m of mats) { if (m.userData.retex) continue; const t = e[key(m)] ?? (m.map ? bySrc.get(m.map.source) : undefined);
    if (t && m.map) { m.userData.retex = true; const n = await tl.loadAsync(base + t.file); n.flipY = false; n.colorSpace = THREE.SRGBColorSpace; n.wrapS = m.map.wrapS; n.wrapT = m.map.wrapT; n.anisotropy = 4; n.channel = m.map.channel; m.map = n; m.color.setRGB(1, 1, 1); m.vertexColors = false; m.normalScale?.multiplyScalar(t.nrm); m.needsUpdate = true; }
  }
}
