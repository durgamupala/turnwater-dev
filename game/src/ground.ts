import * as THREE from 'three';
import { url } from './assets';
import { aniso } from './tier';

// Scanned ground from the pipelines' material set (public/tex/pbr, Poly Haven CC0, the same maps the passing field
// shots stand things on). A scan covers about 3 m (prop_shot.py tile_ default); _d sRGB colour, _n normal (GL),
// _arm = ambient occlusion / roughness / metal.
const tl = new THREE.TextureLoader();
const cache = new Map<string, THREE.MeshPhysicalMaterial>();

export async function groundMaterial(name: string, tile = 3): Promise<THREE.MeshPhysicalMaterial> {
  const key = name + tile; const hit = cache.get(key); if (hit) return hit;
  const load = async (s: string, srgb = false) => {
    const t = await tl.loadAsync(url(`tex/pbr/${name}_${s}.webp`)); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso(8);
    if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t;
  };
  const [d, n, arm] = await Promise.all([load('d', true), load('n'), load('arm')]);
  const exp = new URLSearchParams(location.search);
  const m = new THREE.MeshPhysicalMaterial({ map: d, normalMap: exp.get('gnrm') === '0' ? null : n, roughnessMap: arm, aoMap: exp.get('gao') === '1' ? arm : null, metalnessMap: arm, metalness: 1, roughness: 1, specularIntensity: Number(exp.get('gspec') ?? 1) });
  // render-match vs Cycles (hide_tent on leafy_grass, with the camera post): the ground plane matches at three's default
  // specular 1.0 and no AO map (Cycles ignores the scan's AO): ground ratio 1.01/1.08/1.06, subject within 1%
  m.userData.tile = tile; cache.set(key, m); return m;
}

export async function makeGround(name: string, size: number, tile = 3) {
  const m = await groundMaterial(name, tile);
  const g = new THREE.PlaneGeometry(size, size, 1, 1);
  const uv = g.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * size / tile, uv.getY(i) * size / tile);
  g.setAttribute('uv1', uv.clone());
  const mesh = new THREE.Mesh(g, m); mesh.rotation.x = -Math.PI / 2; mesh.receiveShadow = true; mesh.name = 'ground_' + name;
  return mesh;
}

// mean linear albedo of each ground scan's diffuse map (tools: PIL mean of <name>_d.webp, sRGB -> linear); the light
// probe's lower hemisphere is lit ground of this colour (look.ts loadSky)
export const GROUND_ALBEDO: Record<string, [number, number, number]> = {
  leafy_grass: [0.05, 0.085, 0.035], sparse_grass: [0.17, 0.131, 0.078], forest_ground_04: [0.13, 0.09, 0.059],
  brown_mud_02: [0.109, 0.08, 0.059], rocky_terrain_02: [0.14, 0.12, 0.091], coast_sand_01: [0.227, 0.174, 0.11],
};
export function groundAlbedo(name: string) { const a = GROUND_ALBEDO[name] ?? [0.12, 0.1, 0.07]; return new THREE.Color(a[0], a[1], a[2]); }
