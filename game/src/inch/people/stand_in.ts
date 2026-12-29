import type { MakePerson } from '../contract';
import type { Who } from '../map';
import { human } from '../moves/human';
/* Finished figures that stand in until the people of An Inch have their own: the same skeleton and the same recorded movement. */
const WEAR: Partial<Record<Who, { file: string; fits: string; walks: string }>> = {
  theo: { file: 'foot/senior.glb', fits: 'inch/theo_fits.bin', walks: 'man.bin' }, jonas: { file: 'foot/bram3.glb', fits: 'inch/jonas_fits.bin', walks: 'man.bin' },
  lina: { file: 'foot/tove.glb', fits: 'inch/lina_fits.bin', walks: 'woman.bin' }, maia: { file: 'foot/pia.glb', fits: 'inch/maia_fits.bin', walks: 'woman.bin' },
};
/** has this person a finished figure? */ export const dressed = (who: Who) => who in WEAR;
export const make: MakePerson = async (kit, who, at) => { const w = WEAR[who]; if (!w) throw new Error('no figure for ' + who); return human(kit, who, at, w.file, w.fits, w.walks); };
