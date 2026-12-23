# New inventions into the game

The World Clock invents things every day. This folder turns each new one into something a player can walk up to and use, with no
hand work. Off by default: the game reads the shelf only when the page is opened with `?inventions` (live.html).

## Every day (about 15 s for 40 new things, instant when there are none)
    python3 tools/invent_game/pack.py WORLD.json game/public/invent/now --pipes DIR --python BPY_PYTHON --stuff open_invention.json
- `WORLD.json`: the clock's world.json, or a forecast or test copy with the same `open` part. It is only read, never written.
- `DIR`: a checkout of `claude/project-thread-hukg42` (needs `tools/pipes`: invent, vehicles, common, minds, qa).
- `BPY_PYTHON`: a Python 3.11 with `pip install bpy==5.0.1`. No graphics card.
- `open_invention.json`: agole `tools/turnwater/clock/open_invention.json`.
- Once: `npm ci` in this folder. `game/public/tex/pbr` must be there.
- Nothing calls this yet: joining it to the daily run waits for the owner.

## What it does
1. The engine's own design is built and checked by `assembly.py` (joints reach, nothing floats, wheels turn), shapes only.
2. `slim.mjs` packs it (10 to 40 KB each). Looks are shared: `stuff.json` has one entry per stuff, `scans/` nine CC0 scans.
3. `index.json` gets a card: what it does, its numbers, parts, turning parts. The list is swapped in whole, never half written.

Refused, with the reason in `refused.json`: a build that fails its checks, an unknown stuff or ability, over 60,000 triangles or
700 KB, over 90 s to build, a name on the `REAL_NAMES` list. Use `--retry` after the builder changes.

## In the game (`game/src/invent/`)
- `shelf.ts` reads and checks the cards, `stuff.ts` dresses them, `yard.ts` stands them in a place's free spots, `acts.ts` is what you can do.
- A bad card, a missing file or no connection leaves that thing out; the day goes on.
- New ability: add it to `ability_map.json`, a line in `SAY` (yard.ts) and, if it does something, one entry in `ACTS`.
- New stuff: `stuff_looks.py` makes its look from the engine's data.
- The cell's metals are stood inside its vessel (`wet()` in pack.py), since the engine lists parts one above another.

## Tests (vite running in game/ on PORT; restart it after adding files under public)
    node tools/invent_game/test_shelf.mjs PORT invent/now/
    node tools/invent_game/try.mjs PORT OUT invent/now/        # photos of every step: look at them

## Not done
- About half of the inventions only have "Look at it". Next actions: cut, sew, net, wash, dress a wound, send a message by wire.
- Things wider than 1.6 m need their own place; the garden has three spots.
- Not tried on a real phone.
