# Voice for An Inch

The player says it instead of pressing it, in his own language. All of it runs on the phone: no server, no cost per use, nothing sent.

**What the game needs** is the folder `web/` without `index.html` and the `.mjs` files, plus `ear/ear.bin` and `ear/bank.bin` beside them (8.4 MB, loaded once, only when he turns voice on).

```js
import { makeVoice } from './voice/voice.js';
const v = makeVoice('./voice/'); await v.ready(lang);            // lang = tw.lang
const a = await v.ask({ can: usesNow.map((u) => u.deed), loud }); // from a touch; loud(0..1) for a ring that moves
if (a.is === 'do') …  else if (a.is === 'ask') show a and a.second as two buttons;  else say it once more
```
`a.deed` is a name of `deeds.ts` that can be done now, `a.act` is what he meant (also things without a button: go, left, home, pause, adam …), `a.words` is the saying it fitted.

## Rules
- **Always pass `can`** (everything possible in this scene, not only the nearest thing). The fewer things are possible, the better it understands.
- **Voice is slow for reflexes.** It hears the end of a word 0.65 s after it, then thinks 0.1 s. A shell cannot be caught by a word said when the ring lights. So "hold it" said while something is coming should ARM the hand: it closes by itself when the thing arrives and stays closed until "send it back" or "put it down". Same rule for everybody: the armed hand closes no harder than a pressed one.
- **iPhone**: the microphone opens only after a touch, and not inside the Claude app (Safari is fine). While it is open, iPhones turn game sound down or send it to the ear speaker: open it for one saying, not all the time.
- `is: 'refused'` = microphone not allowed: hide the voice button and go on with the thumbs. Voice is never the only way.
- Leaving a language: `ready(newLang)`. Leaving the game: `free()`.

## Changing what is understood
`say/<lang>.txt`, one line an act: `open: open it | open the door | …`. Then `python book.py` (prints sayings that sound the same in two acts). No teaching needed. A new act also needs a line in `DEED` (web/voice.js) and in `DOES` (web/index.html).

## Making the ear again
`get.sh` (FLEURS), `prep.py`, `train.py`, `cut.py`, `train.py` again on short pieces, `pack.py x.pt web/ear.bin`, `calib.py`. Tests: `speak.py` + `web/try.mjs` (machine voices, `HERE=1` = as in the game), `real.py` + `web/real.mjs` (unseen real people), `page.cjs` (the page with a pretend microphone), `parity.py`.

## Must stand in the credits
Taught with FLEURS (Google, CC BY 4.0). Listening part from Whisper tiny (OpenAI, Apache 2.0).
