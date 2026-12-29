import * as THREE from 'three';
import type { Game } from '../../game';
import type { Grey } from '../../grey';
import { human, type Human } from '../../moves/human';
import { coarseShadow } from '../../people/shade';
import type { Stage } from './stage';
/* THE GENERAL until his own figure is made: an older drawing of a man in a long coat, his coat a worn brown and his hair grey. Same bones as "you", so your fitted movements fit him too. */
let kept: Promise<Human> | null = null;
export async function oldman(g: Game, s: Stage, x: number, z: number, yaw: number) {
  if (new URLSearchParams(location.search).has('grey') || g.people.has('x_general')) return;
  try {
    kept ??= human({ THREE, renderer: g.gl, scene: g.id, now: () => 0 }, 'x_general', { x, z, yaw }, 'foot/hero11.glb', 'inch/you_fits.bin', 'man.bin').then((h) => { h.stays = true; h.root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; if (/lod1/.test(m.name) || /lod1/.test(m.parent?.name ?? '')) { m.visible = false; return; } m.castShadow = m.receiveShadow = true; const n = (m.material as THREE.Material).name; if (/coat2|button/.test(n)) { m.material = (m.material as THREE.MeshStandardMaterial).clone(); const q = m.material as THREE.MeshStandardMaterial; q.name = n; q.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n{ float l = dot(diffuseColor.rgb, vec3(0.3, 0.4, 0.3)); diffuseColor.rgb = l * vec3(1.75, 1.42, 1.08); }'); }; q.customProgramCacheKey = () => 'old coat'; } if (/hair/.test(n)) { m.material = (m.material as THREE.MeshStandardMaterial).clone(); const q = m.material as THREE.MeshStandardMaterial; q.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n{ float l = dot(diffuseColor.rgb, vec3(0.3, 0.5, 0.2)); diffuseColor.rgb = vec3(0.30, 0.29, 0.28) + l * 1.6; }'); }; q.customProgramCacheKey = () => 'grey hair'; } }); h.root.updateMatrixWorld(true); coarseShadow(h.root); return h; });
    const h = await kept; h.root.visible = true; h.floor = 0; h.enter({ x, z, yaw }, g.solids); h.pos.y = 0; for (let i = 0; i < 4; i++) h.step(1 / 30); s.adopt('x_general', h as unknown as Grey, 0.24);
  } catch (e) { console.warn('the General, in grey', e); kept = null; }
}
