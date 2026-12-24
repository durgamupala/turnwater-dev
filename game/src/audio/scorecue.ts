/* For pages: tell the score (src/audio/score.ts, played by the outer page) what is happening. One import, one-line calls:
     import { cue, duck, sting } from '../audio/scorecue';
     cue('battle', 0.6);  cue('tension');  sting('win');  duck(-9, 500);
   Moods: calm, mystery, kitchen, tension, battle (danger 0..1), win, loss, evening. cue(mood) alone keeps the danger; cue(undefined, d) moves only
   the danger. Outside the shell (a page opened alone) these do nothing. */
import type { Mood, ScoreMessage } from './score';
const post = (m: ScoreMessage) => { try { if (window.parent !== window) window.parent.postMessage(m, '*'); } catch { /* alone */ } };
/** what is happening: a mood, and in a battle how dangerous it is now (0..1; send it as often as it changes) */
export const cue = (mood?: Mood, danger?: number) => post({ town: 'score', ...(mood ? { mood } : {}), ...(typeof danger === 'number' ? { danger } : {}) });
/** the music steps back by dB (negative) for ms: speech, a shot, the bell */
export const duck = (dB: number, ms = 400) => post({ town: 'score', duck: dB, ms });
/** a fight is over: the stinger lands on the war's next beat (after a win the town's music comes back) */
export const sting = (k: 'win' | 'loss') => post({ town: 'score', mood: k });
/** the player's sound setting (kept in localStorage 'tw.sound') */
export const sound = (on: boolean) => post({ town: 'score', sound: on });
