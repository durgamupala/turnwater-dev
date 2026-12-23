/** the longest text (the game keeps under 4096), phones in one street, texts a second and at once, and how many bad ones before the line is closed */
export const MAX_TEXT = 5000, MAX_PHONES = 8, PER_SECOND = 45, BURST = 90, PATIENCE = 400;
/** reasons for closing a line. The phone comes back by itself after anything but these */
export const FULL = 4003, AGAIN = 4001, NOISY = 4008;
