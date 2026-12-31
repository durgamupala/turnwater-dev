import type { Sim } from '../sim';
import { begin } from './post';
import { trail } from './trail';
import { letters } from './letters';
import { trap } from './trap';
import { Night } from './state';
/** everything of mission 10 that needs no picture */
export function rules(S: Sim, k: { done(t: string, w: string): void }) { const M = new Night(); const y = S.you; S.hooks.push((s) => { if (!s.phase.startsWith('p_10_')) return; /* the lane and the yards behind it end where the town ends; whoever climbs out over the wall is called back */ if (y.x < -10.4 && y.y < 3.5) { y.x = Math.max(y.x, -13); if (y.y < 1.5 && !y.climb) { s.goal = { s: 'Back in through the gate or the small door', at: { x: -9.4, y: 1.3, z: -3 } }; y.x = Math.max(y.x, -12.6); } } if (y.x > 67) y.x = 67; }); Object.assign(S.parts, begin(M), trail(M), letters(M), trap(M, k)); return M; }
