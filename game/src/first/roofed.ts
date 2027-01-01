import type { Sim } from './sim';
/* A HOUSE IS SAFE (Raju, 1 Jan, 21:44 Dubai). Whoever aims a shell asks this first. */
/** does he stand under a roof, a ceiling, an awning of stone? */
export const roofed = (S: Sim) => { const y = S.you; return S.solids.ray({ x: y.x, y: y.y + 1.9, z: y.z }, { x: 0, y: 1, z: 0 }, 14).hit; };
