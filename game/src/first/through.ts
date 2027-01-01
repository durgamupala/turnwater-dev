import type { Sim } from './sim';
/* When the camera has to be in his own eyes whatever he chose: on a horse or a cart, or with something in both hands that is only built for the view from within. Call once, after the mission's parts are made. */
export function through(S: Sim, prefix: string, when: () => boolean) { for (const [k, p] of Object.entries(S.parts)) if (k.startsWith(prefix) && p) Object.defineProperty(p, 'eyes', { configurable: true, get: () => when() }); }
