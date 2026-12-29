// Rosa, 47: broad and strong, burns on both forearms, grey-black plait pinned up, a chipped tooth, overalls over a man's shirt, a rag over the shoulder.
import type { Kit } from '../contract'; import type { Spot, Who } from '../map'; import { human, type Human } from '../moves/human';
export const ROSA = { file: 'foot/rosa.glb', fits: 'inch/rosa_fits.bin', walks: 'woman.bin' };
export const rosa = (kit: Kit, at: Spot, who = 'x_rosa' as Who, file = ROSA.file): Promise<Human> => human(kit, who, at, file, ROSA.fits, ROSA.walks);
