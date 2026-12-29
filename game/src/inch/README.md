# An Inch: what every builder shares
Branch: turnwater-dev `claude/project-thread-tivl77`, folder `game/src/inch/`. Lead: thread "Build the first ten minutes". Only the lead changes the page (`inch.html`, `page.ts`, `parts.ts`), `map.ts`, `deeds.ts`, `scenes.ts`, `limits.ts` and `contract.ts`. Want one of them different? Ask the lead, with the number you need.

| File | What it settles |
|---|---|
| `map.ts` | Metres and directions, where each place lies, where people stand in S1 to S7, the ways |
| `things/<place>.ts` | The one list of solid things: size, place, what can be done with it. **Whoever builds the place owns its file** and adds to it |
| `deeds.ts` | The one set of buttons |
| `scenes.ts` | S1 to S7: which places are loaded, how each begins and ends |
| `limits.ts` | Megabytes, triangles, milliseconds for each part |
| `contract.ts` | What a place, a person and the sound hand to the page |

The same as data and pictures: project files `turnwater/an_inch/shared/` (`an_inch_map.json`, `plan_*.svg`, seen from above).

## How a part comes in
1. Build on your own branch, started from this one. Your code goes in **one place of your own**: `places/<place>.ts`, `people/<name>.ts`, `sound/index.ts`, `moves/`. Not in anybody else's.
2. Fulfil the type in `contract.ts` (`MakePlace`, `MakePerson`, `Sound`). Until you hand in, the page shows grey boxes and grey people of the same size, so everybody can play at any time.
3. Each thing you draw carries its id from the list as its `.name`. The hard edge comes from the list, so **draw the thing as big as the list says, or change the list**. After a change: `bash lab/inch_lead/map.sh` must end with "nothing stands in anything".
4. Part J checks it. Then tell the lead: branch, commit, file. The lead joins it that evening.

## Rules that save trouble
- Time: only `kit.now()` and `step(dt)`. Slow time in S5 and the checks turn that clock.
- No words in pictures. Every word on the screen is page text, in twelve languages.
- Colours arrive neutral; light and film grade are the page's, once for all. Nothing is red but Nora's kite.
- A scene loads only what its line in `scenes.ts` says, and `free()` gives everything back.
- In S4 the kitchen **stays where it is** and the world outside goes down. So nothing in the kitchen has to move but the lamp and the soup.

## Settled here, because the story pages left it open
- The bakery stands straight across from your door (as built), not halfway down the street; the lane behind it runs 40 metres to the brothers' workshop door.
- The workshop is at the church end, so that S2 is a real walk (about 60 metres) with Theo's voice growing.
- In S5 you walk away from the workshop, towards the town wall. The six come round the corner at x = 10. The carry in S6 is about 23 metres, at two seconds a metre.
- The kitchen window looks over the yard to the gorge, the hill and Halden. The shell comes and goes in one straight line: eye, hole, gun.
- The kitchen is a low wing of its own on the house, or it could not fly.

## Two thumbs, two hands
Being tried in grey now (`hands.ts`); the numbers there are the ones that count.
- Left half of the glass = left hand, right half = right hand. Empty: left walks, right looks.
- Something comes: a ring lights on its side. A **new** press on that half within reach (3 m) closes that hand. A thumb that was already down does not catch: lift and press. A press up to 0.35 s too early still counts.
- While holding, sliding that thumb walks (left) or looks (right). The thing stays in the air where it was caught.
- Lift: the hand opens and it flies on, the way it was going. Lift with a quick flick upwards, or press SEND: it goes where you look.
- "Hold with one tap": a tap closes, another opens; sliding never opens.
- A call or a closed page stops time. It never opens a hand.
- The one deed button sits where the right ring appears. A ring always comes first.
