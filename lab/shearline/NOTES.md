# Shearline: playable test
Run `npm run dev` in lab, open `/shearline/`. `?seed=4`, `?bot=skilled`, `?hold=1`, `?q=0.6`.

**Play, one thumb.** Hold: blades down. Slide sideways: steer. Push the thumb up the screen: blades lift, faster, still steering. Pull back: they bite again. Letting go rides straight, blades up. Keys: arrows/A D, Shift or Up lifts the blades.
Touch a rock with blades down to start a crack, reach another rock to drop everything below the line. The second rock starts the next cut. Releases within 5 s of each other join (1.3x to 1.9x weight).
**Win:** topple the walking fortress. **Lose:** shot, or more than 135 get past you, or the fortress does. About 70 seconds.

**Changed from the design.** Cuts last 9 s, not 5 (a 110 m cut takes about 7). Slides run mostly down gullies, and the army climbs the gullies, so what falls hits something. No storm, ski-hunters, village-loss rule, friends' runs or snowfall.

| bot, 200 seeds | wins | buried | median | length | cuts |
|---|---|---|---|---|---|
| idle | 0% | 0% | 0 | 13 s | 0 |
| random | 0% | 1% | 0 | 19 s | 0.1 |
| careless (always cutting, any rock) | 37% | 59% | 350 | 57 s | 14.9 |
| skilled (picks rocks by who is below) | 71% | 78% | 439 | 70 s | 15.2 |

**Cost, measured on the test machine:** 31-58 draw calls, 190k-372k triangles in sampled frames (shadows included), 1 shadow map, no full-screen passes, powder capped at 340 sprites. In a full bot run, rules plus picture-side script averaged 0.9 ms a frame there, worst spikes about 6 ms each. Textures about 0.3 MB. No real phone or GPU has been tested, so frame rate and overdraw are unproven.

**Known faults**
- Careless wins 37%: choosing the right rocks matters, but not yet enough.
- A big cut lands about 2.4 s after release on average, against the design's 1.2 s target.
- Rider passes through soldiers and trees. Near rocks and trees can hide the rider for a moment.
- Slab plates still look a little like cut tiles in the first half second.
- Soldiers are blocky silhouettes if the camera gets close.
- On phones sound starts when the first touch lifts, a browser rule.
- Sound and vibration were written but not listened to or felt.
Spruce sprites were baked with /tmp/rt/shearline/src/_bake.html. Rock textures come from game/public/tex/pbr.
