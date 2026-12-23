/** the longest text (the game keeps under 4096), phones in one street, texts a second and at once, and how many bad ones before the line is closed */
export const MAX_TEXT = 5000, MAX_PHONES = 8, PER_SECOND = 60, BURST = 90, PATIENCE = 400;
/** letters on their way to one phone that it has not yet said it got. More than that wait, and of what waits only the newest from each friend is kept: a slow line gets fewer pictures of the moment, never old ones. After STUCK ms without a word it is tried again */
export const ON_THE_WAY = 6000, STUCK = 1000;
/** a phone from which nothing came for so long, not even its "p", has gone without a word. It comes back by itself when it wakes */
export const DEAD = 90000;
/** reasons for closing a line. The phone comes back by itself after anything but these */
export const FULL = 4003, AGAIN = 4001, NOISY = 4008;
