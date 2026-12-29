import type { MakeScene } from '../game';
import { night } from './s08/night';
import { keep, story } from './story';
/* THE RADIO AGAIN, in two halves: before the story about the broom, and after it. The story itself is S13. */
export const make: MakeScene = (g) => {
  const second = !!story().tale, L = (...x: string[]) => x.map((q) => 'S14.' + q);
  const S = !second ? night(g, { before: L('maia.1'), her: L('nora.1', 'nora.2', 'you.1', 'nora.3', 'nora.4', 'you.9', 'nora.14', 'you.10', 'nora.15', 'you.2'), after: () => { S.next = 'S13'; }, end: 'A week ago' })
    : night(g, { before: [], found: true, her: [...L('nora.5', 'you.3', 'nora.6', 'you.4', 'nora.7', 'you.5'), { wait: 0.2 }, { deed: 'ASK', or: 8 }, ...L('you.6', 'nora.8'), { ask: ['Do you know the one about the horse?', 'Say nothing'], then: (i) => (i ? [{ wait: 1.5 }, ...L('nora.16', 'nora.10', 'you.8', 'nora.13')] : L('you.7', 'nora.16', 'nora.10', 'you.8', 'nora.13')) }, ...L('nora.11', 'nora.12')], after: () => { keep({ tale: false }); S.next = 'S15'; }, end: 'Where is she going?' });
  return S;
};
