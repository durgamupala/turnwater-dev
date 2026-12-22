# NOONFALL: playable test

You command the sun, not the army. Whoever stands in sunlight gets shot, on both sides. Get 2,000 of 3,600 men into the citadel before sunset (90 s).

**Play:** drag anywhere; the thumb never needs to be near the men. The next tower's shadow tip (brass arc) moves with your drag: down lengthens it, sideways swings it. Men run up any dark road by themselves. Let them gather at a tower's foot, then swing. Swing shade off a crimson battalion and it is shot down. Tap to go again (a win gives a new valley, a loss the same one).

**Run:** `/noonfall/index.html`. `?hold=1` stops the loop, `?seed=n`, `?q=0.5`. `window.__lab = { sim, step(dt,n), render(), bot(name), restart(next), info() }`.

## Files
- `sim.ts` rules. One 144 x 344 height grid, swept once along the light, gives the shade map that is both the rule and the drawn shadow. One Dijkstra flow map moves the army.
- `bots.ts` players. `main.ts`, `glsl.ts`, `models.ts` picture. `audio.ts` synthesised sound.

## Changes from the design
- The sun is always ahead, so shadows fall towards the player and everything is backlit; the light cannot go flat.
- 90 s day, not 4 minutes. No train, lamps, eclipse or flak. The airship is only moving shade.
- The drawn sun disc is placed for the picture (compressed angle), not at its true height.

## Bots
Seeds 1-60, except idle: only seeds 1-5 (longer idle runs were cut off by a time limit).
| Player | Win | Mean alive at end | Median survivors when won | Mean win time |
|---|---|---|---|---|
| idle | 0% | 3,139 | - | - |
| random | 0% | 2,032 | - | - |
| careless | 83% | 2,667 | 2,862 | 63 s |
| skilled | 98% | 2,891 | 2,988 | 58 s |

"Careless" uses the same route finder as skilled, but whips straight there with errors and late. It knows where to go, so it flatters a careless human.

## Cost
18-28 draw calls, 355-385k triangles, about 1 MB of textures. Rules took 1.6 ms a step in an early run on this machine and 2-3 ms in later bot runs on shared cores. No phone has been measured.

## Known faults
- Skill shows in win rate far more than in survivors: the design wanted half the losses, the bots show about a quarter fewer.
- Frame rate, touch feel and sound are untested on a phone; the sound has not been listened to at all.
- Rules cost may pass the 5 ms budget on a mid-range phone. First cuts: flow map every 8 steps, shade every 2.
- Close to the camera the men are plain capes with no real shoulders or arms.
- Towers can hide men from the camera. The queue out of the first wall takes about 12 s.
- Buttes are boxy; far ones look alike. Citadel turrets behind the wall are scenery and do not cast shade.
- Dust is thin. The tower's fall is a rigid tilt behind smoke, not fracture.
