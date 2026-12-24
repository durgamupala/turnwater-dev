# The basics: pause, settings, a save that comes back

Three small modules for every version of the game: the joined page (`lab/preview/town_shell.html`) and the 3D world alike.

- `hold.ts` stops a page completely: pictures, timers, `performance.now`, sound, films, CSS animations. Import it **first**, before three.js or any sound. `window.__basics.hold(true)`, then `hold(false)`: the page goes on as if no time had passed. It also carries the player's "Sounds" level, and sets the class `left` on `<html>` for a left-handed player.
- `menu.ts` is the pause menu.
  ```ts
  import './basics/hold';                     // first
  import * as keep from './basics/keep'; import { pauseMenu } from './basics/menu';
  keep.keepAlso('tw.world');                  // only if you keep a save of your own beside tw.town
  await keep.open();                          // a lost save comes back, before you read it
  const menu = pauseMenu({ hold: (on) => window.__basics!.hold(on), look: () => true, links: top === window,
    leave: () => ({ word: 'BACK TO THE TITLE', go }) });
  await menu.arrive(start);                   // a town sent by link; then your start
  ```
  `look: () => true` shows "Camera speed". Put your pause button where the thumb of the free hand reaches it. In the same page the menu keeps working while the page is held, because it uses clicks only. Open it when `document.hidden` turns true in a fight.
- `keep.ts` keeps a second copy in IndexedDB (the newest, and one for each of the last five story days), asks the browser to keep the storage, and turns the town into a link.
- Settings are `src/ui/settings.ts` (`settings()`, event `tw:settings`): `lookSpeed` 1/3 to 5/3 with 1 as normal, `invertY`, `leftHanded`, `textSize` 1 / 1.12 / 1.24, `music` (.7 = full), `effects` (.9 = full).

What it cannot do: Safari deletes everything a site stored, spare copies too, after seven days of browsing without a visit. Only the home screen, or the link the player sent themselves, survives that. A server on turnwater.app would close the gap; `stow` and `keep.open` are where it joins.

Names planned for the save, not made yet (story script, 24 Dec): `shells` (where shells landed today), `prize` {1,2} (cannon or men, and where: guns, hay, yard), `loaf` (who has it), `hands` (what each hand holds tonight), `wick` (his house stands), `broughtIn` (day 7), `rooms` (Tove's, saved).
