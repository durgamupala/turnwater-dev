# How a mission is added

Start: `git fetch origin claude/project-thread-bnpx1h`, then merge it into your own branch. Merge it again every hour or two. Push only to your own branch; the lead merges finished missions.

## Your own files, change them freely
- `src/first/mN/` (N = the mission's number). Copy `m0/`, the smallest whole mission. Keep rules (no three.js scene, no pictures) and looks (`look_*.ts`) in separate files.
- `lab/first/mN/`: your test players and checks. `public/first/mN/`: your own pictures and models, few and small.
- One line in `MISSIONS` in `src/first/missions.ts`. Open yours with `first.html?m=N`.

## Shared, only the lead changes these
`sim.ts part.ts missions.ts main.ts hud.ts hands.ts view.ts world.ts things.ts mood.ts worn.ts fire.ts open.ts wall.ts town*.ts m1/ foot/ next/ inch/ first.html lab/first/*.cjs pack.sh files.txt`.
Need something there? Send the lead one message: which file, what you need, why. A small addition that changes nothing for others (a new optional field) you may make on your branch as a commit of its own that touches only shared files, and say so when you hand over.

## What you get
- `Sim` (S): walking, shooting, ducking, zoom and auto target, hand to hand, stopping and sending back bullets and shells, falling and going on. `S.foe('part', x, y, z, 'run' | 'aim' | 'yield', {...})` makes a man (side 0 = yours), `f.spots` where he takes cover, `f.mind` your own rules for him, `S.go` walks him, `S.offers` buttons, `S.goal` the line above, `S.hint` what the thumb should do, `S.say` a spoken line, `S.lead` a film camera, `S.blast`, `S.shots`, `S.unseen`, `S.R()` chance (never Math.random in rules).
- `Part`: start (puts EVERYTHING back, because who falls begins the part again), step, end, ui, hurt, still, bare.
- `kit.view`: crowd up to 460 people, puffs, `fire`, `looks`; `kit.world.stuff`: real wood, stone, iron, grass; `things.ts`: block, rod, put, tone, mesh; `foot/sandbags.ts`; `foot/fight.ts` pile; `mood.ts`: setMood (is called for you) and Haze.
- Your place stands round x = 2000, z = 0 (`AT`). Give every drawn solid thing an edge in `S.solids`. Hills: `Stage.ground`. Own sky: `Mission.sky`.
- `kit.done(title, words)` ends the mission.

## Look
Film light, not flat: one low sun or one strong lamp, cool shade, something in the air. No plain coloured surfaces: use stuff, worn(), photos. Nothing red except Aisulu's kite. Look at stills beside mission 1 at 393x671 and 844x340 before you say it is done.

## Limits (one iPhone)
At most 850 thousand triangles and about 200 drawing calls in a picture, 14 detailed people close by, 12 MB of new files for one mission. Everything loads before the start, the page is never loaded again, no picture is made in the middle of a fight. Shaders that unpack packed bits round first. Two materials with onBeforeCompile need their own customProgramCacheKey.

## Checks before you hand over
1. `npx tsc --noEmit -p .` is clean.
2. A test player plays it well, badly, and doing nothing, with three seeds: nobody gets stuck, every way to win works, falling goes on. `lab/first/badluz.cjs` and `badunder.cjs` are patterns.
3. Every button by real touch both ways up: pattern `thumbunder.cjs`.
4. Nobody and nothing stands in anything: `contact.cjs` pattern, in your place.
5. Stills of every moment (`see.cjs` with `Q='&m=N'`), looked at, no console errors.
Then send the lead: branch, commit, minutes a test player needed, ways to win, what could not be checked.
