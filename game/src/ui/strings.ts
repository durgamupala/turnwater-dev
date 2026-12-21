// Every piece of menu text, keyed, so a language is one more table. settings().lang picks the table; missing keys fall
// back to English.
import { settings } from './settings';
const en = {
  play: 'Play', continue: 'Continue', chapters: 'Chapters', settings: 'Settings', credits: 'Credits', install: 'Add to Home Screen',
  back: 'Back', close: 'Close', resume: 'Resume', restart: 'Restart chapter', quit: 'Quit to title', paused: 'Paused',
  loading: 'Loading', building: 'Building the world', cancel: 'Cancel', left: 'left',
  graphics: 'Graphics', g_auto: 'Auto', g_low: 'Low', g_medium: 'Medium', g_high: 'High', g_ultra: 'Ultra (4K)',
  g_note: 'Lower settings load faster and keep phones cool. Applies from the next scene start.',
  audio: 'Audio', master: 'Master', music: 'Music', effects: 'Effects',
  controls: 'Controls', lookSpeed: 'Look speed', invertY: 'Invert look up/down', hints: 'Show tips on first play', resetHints: 'Show all tips again',
  access: 'Accessibility', reduceMotion: 'Reduce motion in menus', language: 'Language',
  err_title: 'Something went wrong', err_retry: 'Try again', err_title_btn: 'Back to title', err_details: 'Details',
  err_load: 'Part of this scene didn\u2019t arrive. Your connection may have dropped for a moment.',
  err_gpu: 'Your device ran out of graphics memory. Close other apps or tabs, pick Low graphics in Settings, and try again.',
  err_webgl: 'This browser can\u2019t run Turnwater. It needs WebGL 2: use the latest Safari, Chrome, Edge or Firefox.',
  err_boot: 'The scene couldn\u2019t start. Trying again usually fixes it.',
  off_title: 'You\u2019re offline', off_body: 'Turnwater needs a connection the first time each scene loads. Reconnect and try again.',
  hint_move: 'Drag here to walk', hint_look: 'Drag here to look around', hint_hold: 'Press and hold to stop time',
  hint_echo: 'Echo: see what this place becomes', hint_drag: 'Keep HOLD pressed. Drag with your other thumb', hint_tap: 'Tap where it should land',
  hint_ok: 'Got it',
  ios_title: 'Play full screen on iPhone', ios_1: 'Tap the Share button', ios_2: 'Choose \u201cAdd to Home Screen\u201d', ios_3: 'Open Turnwater from your Home Screen',
  early: 'Early access', privacy: 'Privacy', licences: 'Licences',
};
export type Key = keyof typeof en;
const tables: Record<string, Partial<Record<Key, string>>> = { en };
export const LANGS: [string, string][] = [['en', 'English']];
export function t(k: Key): string { return tables[settings().lang]?.[k] ?? en[k]; }
