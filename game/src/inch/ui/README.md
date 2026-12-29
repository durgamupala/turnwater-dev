# Part I: what lies over the picture
Path, buttons, pause, settings, front page, captions, title. Everything is page text and drawn lines; no picture files, well under 1 MB of the 15 allowed.

## How the page uses it
```ts
import { front, Ui } from './ui';                 // front alone (ui/front.ts) can be loaded first, before three.js
const at = await front.choose();                  // which part. A newcomer: S1 at once. ?scene=S3 and ?manual: at once, no touch needed
front.progress(0.4);                              // 0..1 while things come in; front.fail('memory' | 'net' | 'other') if they don't
const ui = new Ui(scene, { hold, start, send, deed, whistled });   // hold(true) stops the world and must not open a hand
ui.begin(at, solids);                             // each part: keeps the place, says the goal, looks for the way
await front.ready();                              // now a touch has happened: sound may start
ui.step(dt, show, here);                          // each picture
ui.end();                                         // the part was played to its end: its line never shows by itself again
front.between(true) … front.between(false)        // black between two parts; the thin loading line comes only after 2.6 s
ui.talk.say('Theo', words, seconds);              // caption, words already in his language
ui.title.start(); … ui.title.over; ui.title.stop(); const next = await front.end();   // end of S7. TITLE.steps = when the two footsteps sound
```
`show` (buttons.ts): for each hand `{ glow: hands.glow(side), held, send, pull, at }`, then `deed`, `deed2`, `stick: thumbs.stick`, `walk` (he may walk now), `turned`.
`here` (way.ts): `you`, `eye`, `floor(x, z)`, `yaw` of the camera, `half` of its angle from side to side, `busy` (talking, holding: standing about does not count), `light`.
Settings that others obey: `ui.oneTap` (give it to `hands.oneTap`), `ui.shake`, and `settings()` in `src/ui/settings.ts` as before.

### On the lead's page: `glass.ts`
`PlayGlass` has the methods of `GreyGlass` (`draw`, `say`, `title`, `onSend`, `onDeed`) and wraps all of the above. New: `begin(scene, solids)`, `end()`, `onWhistle`, `onPause(on)`, `onStart(part)`, a third argument of `draw` (`here`, plus `walk` and `turned`), and `words`, the function that turns a line's id into his language (now the grey English).

## Rules
- **Places** stand only in `spots.ts`. Whoever wants a button elsewhere changes the number there.
- **The line** (`way.ts`): about 5 pixels wide, after 8 s of standing about, gone after 3.5 m on the way. `save.ts` remembers which parts were played to their end; those never show it by themselves. Then WHISTLE is offered after 8 s and brings it for 7 s. "Show the way" in the settings turns it on or off for good. If the way starts outside the picture, a small arrow stands at that side.
- **A new deed**: a word in `deeds.ts` (lead), a picture in `icons.ts`, one line in `words.ts`.
- **A new word**: one line in `words.ts`, twelve languages. `tr('English')`, or `w('English')` in a page, so that it changes with the language.
- **Captions** stand at the lower middle, but in S2, S3, S5 and S6 (upright phone) at the top below goal and score, off the player and what he holds. `check.cjs` also reads every `g.goal =` in the scenes and fails when one is missing in `words.ts`.
- **The name of the game** stands only in `words.ts` (`NAME`). A newcomer does not see it before the end of the letter.

## Checks
`cd game && npx vite --port 5199`, then `node lab/inch_ui/check.cjs` (3,000 screens in twelve languages on six glasses, the line, the calls; about ten seconds) and `node lab/inch_ui/look.cjs URL OUT ar` for pictures. `node lab/inch_ui/page.cjs` plays all seven scenes on the real page with their robots, then a newcomer's first minute. `inch_ui.html` is only a page to try this part with grey boxes.
