import { blind, deeds, heal } from '../deeds';
import type { Sim } from '../sim';
import type { Mend } from './mend';
/* Mission 1: small jobs in the middle of the night fight (deeds.ts). Everything they need stands there already: the fire basket at the post, and his own people behind the sandbags. */
const V = (x: number, y: number, z: number) => ({ x, y, z });
export function jobs(S: Sim, M: () => Mend) { const fight = () => ['siege', 'two'].includes(M().st) && M().goes > 2 && !S.foeNear(7), FIRE = V(18.4, 0.7, -5.3);
  deeds(S, [
    { part: 'p_night', id: 'fire', when: fight, after: 9, ask: 'Sami: “The fire’s dying! Fan it, and they’ll have the light in their eyes!”', s: 'Fan the fire at the sandbags', how: 'Go to the fire. Tap FAN IT again and again', steps: [{ k: 'crank', at: FIRE, name: 'Fire', s: 'FAN IT', n: 8, r: 2.3, snd: 'whoosh' }], win: (s) => { blind(s, 6); for (let i = 0; i < 3; i++) s.ev.push({ k: 'dust', p: V(FIRE.x, 0.9 + i * 0.3, FIRE.z), n: 3 }); }, done: 'It blazes up. They’re shooting at nothing!', left: 'The fire’s gone down to a glow.' },
    { part: 'p_night', id: 'hurt', when: fight, after: 9, ask: 'Somebody behind the sandbags: “I’m hit! Over here!”', s: 'Find the one who’s calling', how: 'Three men kneel there. Go to one and tap LOOK AFTER HIM', steps: [{ k: 'hear', at: V(0, 0, 0), name: 'Who called?', s: 'LOOK AFTER HIM', snd: 'grunt', spots: [V(18.8, 1, -3.8), V(19.2, 1, 4.9), V(19.8, 1, 1.2)], r: 2 }, { k: 'stay', at: () => V(S.you.x, S.you.y + 1, S.you.z), name: 'Here', T: 2.5, order: 'Tie it up', how: 'Stay with him, two breaths long', snd: 'cloth' }], win: (s) => heal(s, 35), done: '“Only the arm. Give me that rifle back.” Everybody breathes again.' },
  ], { p_night: 2 }); }
