import type { MakeScene } from '../game';
import { save } from '../ui/save';
import type { Step } from './s08/chat';
import { night } from './s08/night';
import { keep, story } from './story';
/* WHO'S THAT? Three evenings, one after each battle. Which one it is stands in the story note. */
export const make: MakeScene = (g) => {
  const n = Math.min(2, story().evening ?? 0), knew = (save().radio?.n ?? 0) >= 3, knocked = !!save().radio?.knock, L = (...x: string[]) => x.map((q) => 'S10.' + q);
  const jokes = ['Tell the joke about the horse', 'Tell the joke about the baker', 'Tell the joke about the carrots'];
  const before: Step[][] = [L('you.1', 'maia.1', 'maia.2', 'maia.3', 'maia.4'), L('maia.5', 'you.7'), L('maia.6', 'maia.7')];
  const her: Step[][] = [
    [knocked ? 'S10.nora.2' : 'S10.nora.1', ...L('you.2', 'nora.3', 'nora.4'), { ask: jokes, then: (i) => { keep({ joke: i }); return L('you.joke' + (i + 1), 'nora.5', 'nora.6'); } }, { ask: ['Why not?', 'Say nothing'], then: (i) => (i ? [{ wait: 1.2 }, 'S10.nora.8'] : L('you.3', 'nora.7', 'nora.8')) }],
    [knew ? 'S10.nora.10' : 'S10.nora.9', ...L('nora.11', 'you.4', 'nora.12'), { ask: ['Of grass', 'Of being small', 'Of nobody riding them'], then: (i) => { keep({ horses: (['grass', 'small', 'free'] as const)[i] }); return L('you.dream' + (i + 1), 'nora.13', 'nora.14'); } }],
    [...L('nora.15', 'you.5', 'nora.16', 'nora.17', 'you.6', 'nora.18'), { do: () => g.sound.play('door_open', undefined, 0.25) }, { wait: 0.8 }, ...L('nora.19', 'nora.20')]];
  const S = night(g, { before: before[n], her: her[n], slips: n === 0, after: () => { keep({ evening: n + 1 }); S.next = n === 2 ? 'S11' : 'S9'; }, end: ['Who is she?', 'What does he want?', 'What is finished?'][n] }); return S;
};
