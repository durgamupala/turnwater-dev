import type * as THREE from 'three';
import type { MakePerson } from '../contract';
import type { Who } from '../map';
import { human } from '../moves/human';
import { boy } from '../town/jonas';
/* Finished figures that stand in until the people of An Inch have their own: the same skeleton and the same recorded movement. */
const WEAR: Partial<Record<Who, { file: string | ((gl: THREE.WebGLRenderer) => Promise<THREE.Object3D>); fits: string; walks: string; /** a skirt that is not a child's (hem.ts) */ skirt?: Parameters<typeof human>[6] }>> = {
  theo: { file: 'foot/senior.glb', fits: 'inch/theo_fits.bin', walks: 'man.bin' }, jonas: { file: boy, fits: 'inch/jonas_fits.bin', walks: 'man.bin' },
  lina: { file: 'foot/tove.glb', fits: 'inch/lina_fits.bin', walks: 'woman.bin', skirt: { out: 0.13, long: 0.84, thigh: 0.074, knee: 0.068, calf: 0.06, ankle: 0.062, hip: 0.35, tone: [1, 1, 1, 0.62, 1.04] } }, maia: { file: 'foot/pia.glb', fits: 'inch/maia_fits.bin', walks: 'woman.bin' },
};
/** has this person a finished figure? */ export const dressed = (who: Who) => who in WEAR;
export const make: MakePerson = async (kit, who, at) => { const w = WEAR[who]; if (!w) throw new Error('no figure for ' + who); return human(kit, who, at, typeof w.file === 'string' ? w.file : await w.file(kit.renderer), w.fits, w.walks, w.skirt); };
