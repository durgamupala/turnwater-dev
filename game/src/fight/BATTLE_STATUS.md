# Battalion battle (?s=b1): paused 22 Dec 2026, 16:30 UTC

Work in progress, not reviewed, not in ORDER. Paused by the coordinator while three new game concepts are tested.

- `battleSim.ts`: rules with no drawing (lines, orders, pulses, morale, army Freeze, line Rewind, reserves).
- `battleArena.ts`: the Arena for FightChapter. Draws the armies, hands the nearest Hollow to the ordinary fight, HUD, opening shot, four phases, end card.
- `crowdStandin.ts`: slow one-body-per-fighter stand-in with the agreed crowd API. The real `crowd.ts` is on the big-battles thread's branch; swap it in at `loadBattle()` in `views/world.ts`.
- `torches.ts`: planted torches using the campfire film.
- Try it: `?s=b1&echoes=3` (0 to 6 of our own practice Echoes; without `echoes` it uses the saved ones). `&noopen` skips the opening shot, `&from=1..4` starts at a phase.
- Bot: `node tools/game/sim_fight.mjs URL b1:<echoes> "seed:skill"`.

Bot results so far (one or two seeds each): 3 Echoes at 0.9 won in 229 s with 2 loops; 0 Echoes at 0.9 won in 142 s and 151 s; mash-only lost; **0.15 won, and it must lose**.

Open: balance (0.15 has to lose, 0 Echoes is too short), sounds b_charge / b_roar / b_slam / b_cheer have no files, art_b1 and th_b1 images, sling, unlock after f1, phone frame time, review of the look, daily and highward regression runs.
Changes from the brief: the three orders are direct buttons, not one cycling button; a broken line costs one of the three lives and loops time; the stars are win / no loops / under 4 min.

First phone-size stills (stand-in crowd, 390x844, no plants): both lines, torches and the frost lane draw. Faults seen: standing people of ours hold their arms straight out (idle pose), the frost lane is too white and solid, Echoes read as dotted outlines at a distance, and the scene is too dark. Only the opening and the first army Freeze have been looked at; clash, slam, shards, champion ring and end card have not.
Regression: tsc passes; f1 at 1:0.9 won, no loops, 97.7 s. Not compared with the base commit.
