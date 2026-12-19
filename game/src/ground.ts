import * as THREE from 'three';
import { url } from './assets';

// Scanned ground from the pipelines' material set (public/tex/pbr, Poly Haven CC0, the same maps the passing field
// shots stand things on). A scan covers about 3 m (prop_shot.py tile_ default); _d sRGB colour, _n normal (GL),
// _arm = ambient occlusion / roughness / metal.
const tl = new THREE.TextureLoader();
const cache = new Map<string, THREE.MeshPhysicalMaterial>();

export async function groundMaterial(name: string, tile = 3): Promise<THREE.MeshPhysicalMaterial> {
  const key = name + tile; const hit = cache.get(key); if (hit) return hit;
  const load = async (s: string, srgb = false) => {
    const t = await tl.loadAsync(url(`tex/pbr/${name}_${s}.webp`)); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
    if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t;
  };
  const [d, n, arm] = await Promise.all([load('d', true), load('n'), load('arm')]);
  const exp = new URLSearchParams(location.search);
  const m = new THREE.MeshPhysicalMaterial({ map: d, normalMap: exp.get('gnrm') === '0' ? null : n, roughnessMap: arm, aoMap: exp.get('gao') === '0' ? null : arm, metalnessMap: arm, metalness: 1, roughness: 1, specularIntensity: Number(exp.get('gspec') ?? 0.15) });
  // 0.15: render-match vs Cycles on leafy_grass (hide_tent shot): three's image-based specular on dark rough ground at a
  // low view angle came out ~2x Cycles' (ground 1.8x brighter at 1.0, 1.3x at 0.15 with the rest a hue shift)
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
