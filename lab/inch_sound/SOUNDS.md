# Talk and sound of An Inch: how to call it
`import { makeSound } from './sound'` gives everything `beeps()` gave, plus `words(line)` (what is said, in the chosen language, for the captions), `loud(who)` (mouth, 0..1), `ready`, `ctx`, `log`. Call `wake()` inside the first tap. Call `listen(cam)` each frame.
Lines: `game/src/inch/lines.ts`. Texts: `lab/inch_talk/text/<code>.txt`. Voices: `game/public/inch/talk/<code>.mp3 + .json`.

| Scene | keep (lasts; volume 0 ends it) | play (once, at a place) |
|---|---|---|
| S1 kitchen | `kettle` (starts by itself with 13 s of coming to the boil), `crowd` (far shouting), `bread` (the knife, while Maia cuts), `hum` (each held thing) | `whistle` (the shell comes), `glass`, `shards` (glass falling after), `send`, `bang` (from the hill), `cup_roll`, `cup_break`, `sweep`, `cloth`, `stove`, `eat`, `dish` |
| S2 street | `bell` (0.4), `town`, `morning` (birds), `hammer` | `door_open`, `door_shut`, `ladder`, `dog`, `step` (other people's feet) |
| S3 yard | `soup`, `hammer` | `throw`, `catch`, `ball`, `ball_head`/`thud`, `ball_floor`/`bounce`, `glass_far` (Mr Brandt's window), `bucket` |
| S4 up | `creak` (house lifting), `wind`, `fiddle` (a neighbour's tune, from below) | `lamp` (swinging), `plate`, `spill`, `shot_far`, `land` |
| S5 lane | `hum`, `breath` (comes by itself with `world(0)`) | `rifles` (three at once) or `shot`, `close` (hand shuts), `rifle_down`, `bucket` |
| S6 carry | | `plank`/`wood`, `sit`, `chair`, `step` |
| S7 bridge | `river`, `fire`, `wind` | `step_bridge`, `envelope`, `paper`, `burn` |
| the radio, after S7 | `radio` (soft crackle, as long as the set is on) | `radio_clear` (2.6 s, the knob finds her: play it, start `R.nora.*` 1.4 s after it) |

`world(0)` leaves nothing but your own breath, `world(1)` brings all back. A sound is as loud as recorded up to the distance in `REF` and falls as 1/d after that, so leave the volume at 1.
Your own steps come from `public/audio/steps` as in the old street.
Checks: `node lab/inch_sound/hear.cjs http://localhost:5199 en ar` (needs `npx vite --port 5199` in game). Sounds: 52 recordings from freesound.org, all CC0, and one fiddle tune, CC BY 4.0, which must be named in the credits (`public/inch/sound/credits.json`).

## Scenes after S7: a second pack, sounds_later.mp3/.json, fetched only then
Lasting (`keep`): `train` (in the cab), `murmur` (about forty people), `sea` (small waves), `airship` (engines far off), `flap` (canvas or kite in the wind).
Once (`play`): `gate_hit`, `train_pass` (10 s), `train_whistle`, `rope`, `set_down` (stone kitchen on boards), `spade`, `belt`, `avalanche` (15 s), `step_snow`, `knock`, `peg`.
