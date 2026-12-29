// Player settings, kept on this device only (localStorage 'tw.settings'). Other code reads settings() and listens for
// the 'tw:settings' window event (detail = the new settings) to apply changes live, e.g. the sound thread's mixer.
export interface Settings {
  graphics: 'auto' | 'low' | 'medium' | 'high' | 'ultra';   // ultra = desktop 4K tier (src/tier.ts), never offered on phones
  master: number; music: number; effects: number; voices: number;   // 0..1
  lookSpeed: number;                                 // 0.4..2, 1 = default
  textSize: number;                                  // 1, 1.12, 1.24: how much bigger words and buttons are
  aimHelp: boolean;                                  // in a gun fight the game aims for whoever only taps SHOOT; his own thumb always wins
  invertY: boolean; leftHanded: boolean; hints: boolean; reduceMotion: boolean;
  captions: boolean;                                 // the words under a speaking scene; off unless the player asks for them
  lang: string;                                      // the language chosen; the choice itself is made in src/ui/lang.ts
  spoken: boolean;                                   // a voice reads the story pages and what to do next
}
const KEY = 'tw.settings';
export const DEFAULTS: Settings = { graphics: 'auto', master: 0.9, music: 0.7, effects: 0.9, voices: 0.9, lookSpeed: 1, textSize: 1, aimHelp: true, invertY: false, leftHanded: false, hints: true, reduceMotion: false, captions: false, lang: 'en', spoken: true };
let cur: Settings | null = null;
export function settings(): Settings {
  if (!cur) { try { cur = { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY) ?? '{}') }; } catch { cur = { ...DEFAULTS }; } }
  return cur!;
}
export function saveSettings(p: Partial<Settings>) {
  cur = { ...settings(), ...p }; try { localStorage.setItem(KEY, JSON.stringify(cur)); } catch { /* private mode: this session only */ }
  dispatchEvent(new CustomEvent('tw:settings', { detail: cur }));
}
// changed in another page of the game (the joined page's menu, src/basics/menu.ts): read it again, and tell this page
if (typeof addEventListener === 'function') addEventListener('storage', (e) => { if (e.key !== KEY) return; cur = null; dispatchEvent(new CustomEvent('tw:settings', { detail: settings() })); });
const phone = () => matchMedia('(pointer: coarse)').matches;
// graphics level -> renderer pixel ratio cap and scatter density (?q). 'auto' leaves the game's own defaults.
export function graphicsParams(): { dpr: number | null; q: number | null } {
  const g = settings().graphics; if (g === 'auto' || g === 'ultra') return { dpr: null, q: null };   // ultra: src/tier.ts sets both
  const p = phone();
  return { low: { dpr: 1, q: p ? 0.2 : 0.4 }, medium: { dpr: 1.5, q: p ? 0.35 : 0.7 }, high: { dpr: 2, q: p ? 0.55 : 1 } }[g];
}
// small per-device flags (seen hints, last chapter)
export const local = {
  get(k: string) { try { return localStorage.getItem('tw.' + k); } catch { return null; } },
  set(k: string, v: string) { try { localStorage.setItem('tw.' + k, v); } catch { /* ignore */ } },
};
