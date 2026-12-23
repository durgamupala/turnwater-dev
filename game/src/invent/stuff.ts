import * as THREE from 'three';

/* What every stuff of Veyra looks like. An invention's model names its stuffs and carries no pictures: all of them share the
   nine photo scans in public/invent/scans, tinted to each stuff's measured colour (made by tools/invent_game/stuff_looks.py). */
export interface Look { scan?: string; rgb: [number, number, number]; contrast?: number; rough: number; metal?: number; tile?: number; clear?: boolean }
const base = 'invent/'; let looks: Promise<Record<string, Look>> | null = null; const made = new Map<string, THREE.Material>(), tex = new Map<string, Promise<THREE.Texture>>();
const load = (f: string) => { if (!tex.has(f)) tex.set(f, new THREE.TextureLoader().loadAsync(base + 'scans/' + f + '.webp').then((t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; })); return tex.get(f)!; };
/** the table of looks, asked for once; asked again if the first try failed */
export const stuffs = () => (looks ??= fetch(base + 'stuff.json').then(async (r) => { if (!r.ok) throw new Error('stuff.json ' + r.status); return (await r.json() as { stuff: Record<string, Look> }).stuff; }).catch((e) => { looks = null; throw e; }));

/** the material for one stuff, or an error when Veyra has a stuff this game has never seen: it is never drawn as something else */
export async function dress(stuff: string): Promise<THREE.Material> {
  const was = made.get(stuff); if (was) return was; const k = (await stuffs())[stuff]; if (!k) throw new Error('no look for ' + stuff);
  const c = new THREE.Color(...k.rgb); let m: THREE.MeshStandardMaterial;
  if (k.clear) m = new THREE.MeshStandardMaterial({ color: c, roughness: k.rough, transparent: true, opacity: 0.82, side: THREE.DoubleSide });   // no bending glass: it would draw the whole view twice
  else {
    const [g, n] = await Promise.all([load(k.scan + '_g'), load(k.scan + '_n')]), rep = 1 / (k.tile ?? 0.5), map = g.clone(), nor = n.clone(); map.repeat.setScalar(rep); nor.repeat.setScalar(rep);
    m = new THREE.MeshStandardMaterial({ color: c, map, normalMap: nor, roughness: k.rough, metalness: k.metal ?? 0, side: THREE.DoubleSide });
    const K = { value: k.contrast ?? 1 };   // the scan is grey with its middle at one half: more or less of its light and dark, around the stuff's own colour
    m.onBeforeCompile = (s) => { s.uniforms.uK = K; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uK;').replace('#include <map_fragment>', 'diffuseColor.rgb *= max(0.05, 1.0 + (texture2D(map, vMapUv).r * 2.0 - 1.0) * uK);'); };
    m.customProgramCacheKey = () => 'stuff';
  }
  m.name = 'stuff:' + stuff; made.set(stuff, m); return m;
}
