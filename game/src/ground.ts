import * as THREE from 'three';
import { url } from './assets';

// Scanned ground from the pipelines' material set (public/tex/pbr, Poly Haven CC0, the same maps the passing field
// shots stand things on). A scan covers about 3 m (prop_shot.py tile_ default); _d sRGB colour, _n normal (GL),
// _arm = ambient occlusion / roughness / metal.
const tl = new THREE.TextureLoader();
const cache = new Map<string, THREE.MeshStandardMaterial>();

export async function groundMaterial(name: string, tile = 3): Promise<THREE.MeshStandardMaterial> {
  const key = name + tile; const hit = cache.get(key); if (hit) return hit;
  const load = async (s: string, srgb = false) => {
    const t = await tl.loadAsync(url(`tex/pbr/${name}_${s}.webp`)); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
    if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t;
  };
  const [d, n, arm] = await Promise.all([load('d', true), load('n'), load('arm')]);
  const m = new THREE.MeshStandardMaterial({ map: d, normalMap: n, roughnessMap: arm, aoMap: arm, metalnessMap: arm, metalness: 1, roughness: 1 });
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
