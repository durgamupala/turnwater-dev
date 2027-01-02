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

## New in version 7 (31 Dec, after Raju's long list): use these, don't build your own
- **The changing button** (`#stop`): push `{ s: 'OPEN', go: () => ... }` into `S.offers` every step while it can be done (from a hook in `S.hooks` or a part's `step`). The first offer becomes the big changing button, the others stand beside it. When a shell comes, it is STOP again by itself. Two short words; `\n` makes a second line. Never add a button of your own on the right side: fast tapping on SHOOT reaches 46 px around it.
- **Something coming at him** (`warn.ts`): put it into `S.shots` (or wrap `S.danger()`); whistle from its side, shout, ring or arrow, STOP lighting up, the world slowing at the end and the one-tap hand come by themselves. `kind` set = "Watch out!" instead of "Shell!". Nothing may hurt him much that wasn't announced so.
- **Feet** (`leap.ts`): jump, pull himself up to 2.35 m, ladder, falling and being hurt by it. It asks the solids only. Whatever must not be climbed needs an id with door, leaf, gate, counter ... (MOVING).
- **Edge of the map** (`ends.ts`): something built at every way out, and something to see behind it. `lab/first/gaps.cjs` searches every way on foot and must say "closed".
- **Shops** (`shop.ts`, `shop_look.ts`): `S.coins` come from his own hits. `new Shops(list)`, `step()` from a hook, `new ShopLook(...)`. New goods: a line in GOODS, a shape in `good()`, and what it does. No alcohol, nothing like a drug.
- **Eyes** (main.ts `eyes`): dark places are lighter after a second by themselves, by how much sky the solids leave free. In a part (`S.part`) it's off: light your own place.
- **Nobody walks into him**: `S.room()` keeps everyone 0.74 m away. Bodies are only taken away when nobody looks.
- **Checks**: `rapid.cjs` (fast tapping, and someone who shoots all the time must still stop the shells), `flick.cjs`, `gaps.cjs`, `thumb*.cjs` (`#stop.word, #use button`).

## One place at a time (31 Dec, found by mission 3)
All missions stand round the same spot. `Open` (missions.ts) takes the edges, the ground and the changed functions of `Sim` and `Solids` of every other mission out while one is played, and puts them back when it returns. Whatever else a mission borrows (hands, guns, crowd) goes back in `Stage.leave()`. Check: `lab/first/m3/switch.cjs 2,3,5,3,1` must show the same numbers each time a mission comes back.

## Before handing over (1 Jan)
- `node lab/first/void.cjs N part,part,...` walks over everything he can reach and paints the sky below the horizon pink. Any pink = nothing is built there (Raju: "not like nothing is built after that"). `STEPS=30` for a big place; a small number can miss a doorway. Halls that are switched off to save drawing must stay on wherever an open door shows them.
- `node lab/first/needs.cjs N` names every file the mission asks for: `lab/first/mN/files.txt` must hold them all, or it doesn't open on the packed page.
- `REC=/tmp/x.png EVERY=10 MOST=40 node -r ./lab/first/rec.cjs lab/first/mN/run.cjs ...` films a test player's run. `node lab/first/face.cjs OUT.png steps.json` (`Q='&m=N'`) takes close pictures.
- After a merge with new files in `public/`, restart vite: until then it answers with a web page instead of the file and the mission "didn't arrive".
- Only the coordinator gives out mission numbers.
- `shells.cjs N parts`: is every shell announced in time beside a man standing still. `back.cjs N parts`: is there always a way back from wherever he can walk or climb.
- Walk straight on for half a minute from every open gate or edge, in EVERY part: mission 1 let you out into empty grey ground in four parts, because only one part had the rule (now `tooFar` in leap.ts).
- His own hands are drawn over the world: whatever they hold needs an occluder (`hide()` in hands.ts), or fingers show through it.
- Fine grain on skin and cloth must fade where it is smaller than a dot of the screen (`fwidth`), or faces look gritty.
- `edge.cjs N parts`: walks straight on for 45 s in 8 directions from where each part begins and photographs where he ends (`/tmp/edge_N.png`). Look at those pictures: grey ground isn't named as a hole. Also look BACK in the first seconds of a part: rules that hide what lies far away must know how deep or high he is (mission 15).

## Shooting (1 Jan, for every mission: aim.ts, and point/bend/seenAt in sim.ts)
Where we differed from the leading shooters on phones, and what ours does now:
- The thumb turned the view by the picture, so it felt different at 13 and at 30 pictures a second. Now by the clock: slow thumb fine, quick thumb round.
- No slowing over a man. Now down to half speed over him, less for a quick thumb or one that leads away.
- The view let a walking man slip out. Now it goes along with him and with one's own steps.
- A thumb that only slipped on SHOOT counted as aiming and switched the help off, and the shot went before the view had turned. Now SHOOT turns him onto the man first (up to 0.45 s, mostly one or two pictures).
- Only an exact ray hit. Now a shot within about 13 cm + 1.25 cm a metre of a man one can see strikes him (less in the sights).
- One tap could fire twice; a low thing before a man swallowed the shot; men behind shutters were marked. All gone.
- A hit: white cross that jumps open, warm and larger when he falls or it was the head, a short dry tick (`tick()` in view.ts); the cross turns warm when a shot would hit.
For a mission: use `S.lock(cone, far)` as before; set `f.tall` and `f.wide` for anything that isn't a man's size, `f.side = 0` for whoever mustn't be helped onto.
Check: `node lab/first/hits.cjs 2` with FPS, PLACE, WAY, HOW, AUTO. 1 Jan, help on, 1,296 tries: the first shot hit 19 of 100 before, 97 now; one man at a time in the open, nobody shooting back.

## Soldiers now that shots hit (1 Jan): what changes in your fights, and what to check
- `S.level` (0 in mission 1, about 0.14 in mission 2, 0.5 in 10, 1 from 29 on; set by itself when a mission opens). With it they aim sooner and better and hit a little harder (10 to 13).
- A shot that goes by close, or a comrade falling beside them: they duck, about half change place (`scare`, also in mission 1). Who stands under the cross for 0.9 to 1.6 s steps aside once (`dodge`, from mission 2). Some choose a place well to the side of where the player looks (`aside`, uses `f.spots`).
- All this is only for men who think with the shared rules: `side: 1`, zone 'street' or 'part', no `mind`, no `takes`, not 'rush'. Whoever has a `mind` of his own, and every horse, Late one or machine, is as before: make them harder yourselves if your fight got too easy.
- Give at least three `f.spots` with cover, to both sides of the player's way, or nobody can come from two sides. Every spot must be reachable on foot from every other.
- Help with aiming: near by it always finds the man. From mission 2 on SHOOT turns him less far to men who are far off, running, or show only their head. A shot that's on the man always hits.
- Check: play your mission with a person's thumb, `node -r ./lab/first/thumbed.cjs lab/first/mN/play.cjs good 1` (works with players that run in the page), and look at life lost and falls for each part. Aim for: no part without any danger, no part lost more than about twice. `LEVEL=1 node lab/first/hits.cjs 2` = hit rates in the last missions.

## Walls, doors, lines (Raju, 1 Jan 2027, 09:25): for every mission
- "got stuck could travel through wall see through walls": run, for each part, `squeeze.cjs N parts 1 12,60` (plays badly, pushes into every corner), `through.cjs N parts` (walls drawn that nothing holds), `doors.cjs`, `stairs.cjs`, `back.cjs`, `inwall.cjs`. A place squeeze.cjs put him in that the part never lets him reach is the tool's fault.
- Shared and already working everywhere: `sane.ts` (his way is looked at again after everything that pushes him; freed after half a second when wedged), the near plane close to walls, half a step back when there's no room for the barrel, clouds that fade right before his eyes, the mark that leads to the nearest enemy when nobody has been in sight for a second. `part.ts` `perch`: no jumping or climbing off in a part that plays on a ledge.
- Every step has ONE plain line that says what to do ("Fetch wood for: Gate", not "Dark in 2:10") and `at:` a place one can reach. `goals.cjs` shows for mission 1 how long he stood without either.
- Use W(), H(), seenW(), seenH() from `src/next/size.ts`, never innerWidth or innerHeight.
- The picture is never under 1.2 dots per point (`speed.ts`): a mission that's too slow must draw less, it won't be made softer.

## Walls, doors, lines: three more tools (1 Jan, team A)
- `through.cjs` names things that are drawn but are no solid. Wagons, engines and animals push him out by themselves and are named too: `into.cjs N part "x,z;x,z"` walks at each place from sixteen sides with the real rules and says whether he ever gets in. FAR=9 for long things.
- `throughdoors.cjs N part,part "names"` stands before each door outside the town on both sides, presses what is offered and walks through. Sliding doors are named where they are parked when open: shut them first.
- Ground drawn as a coarse net over a fine height (mission 2's cliffs) lies over the floor at the foot of every slope, and rock that is pushed about after that can hang far over it: `m2/rock.cjs` walks out from the middle every half metre and compares. Found: 2,245 places up to 12 m deep; since the floor is the drawn net itself, none.

## Feet on what is drawn
`netted.ts` gives the height of the drawn net; use it as the floor of any land drawn with points a metre or more apart (missions 2, 17, 24, 29 do). `lab/first/feet.cjs N part,part` compares floor and picture everywhere one can walk. People in beds: clip `Abed` (`first/m29/bed.bin`), he lies on y = 0, head towards -z. `tools/game/folk/shirt.py` takes out shirt that came through the old man's jumper; run it again whenever `folk_senior.bin` is made anew.
Pale coats on the townspeople's figures look blotched: keep `coat` and `gear` dark (`worn()` in `m29/house.ts`).

**Fewer shells, none into houses (Raju, 1 Jan 17:44Z).** `src/first/spare.ts`: one line in a mission's rules, `spare(S, 'p_N_', { inside: /parts where a house is fought for/ })`. Enemy shells and rockets never land in, fly through or are aimed at anything with a roof, also when he stands in it; attackers turn back at the doorstep. Test: `lab/first/spare_house.ts` (900 shells at a house: none gets in). In use in 7, 11, 16, 22, 28, 32, 35, 39, 46, 49.

## No picture that stands still (2 Jan)
- Every change in how many lamps are lit, or whether the sun throws shadows (`sun.castShadow`), makes the chip build all surfaces anew: the picture stops. lamps.ts keeps the number of point lamps the same while a mission lasts (up to 6 lit together). Dim a lamp to 0 rather than add or remove one; never more than 6 at once; switch `castShadow` only at the change of a part, behind black.
- cine.ts `warm()` shows one thing of each look to the chip while the loading words are up. Things made later in a mission (new materials) still cost a stop: make them in `make()`.
- Checks, on a packed folder: `block.cjs URL N` (longest stop while a mission opens, should stay under 3 s), `lamps.cjs URL N`, `prof.cjs URL N`.
- Sounds: every name has a voice now, view.ts calls voices() for all. Look over `hang.cjs N` and `sounds.cjs` before handing over.

## He runs with the rifle at his shoulder (2 Jan, version 47)
- New clips `AimRun` and `AimWalk` (tools/game/soldier/film/runaim.py): recorded legs, and from the waist up the man who aims. Use them for anyone who shoots while he moves; `Jog` and `Advance` hold the gun low, and bending them up to the line of the shot made a hunchback.
- me.ts `point()` measures the barrel AFTER he has bent. Before, each step of a run counted as a miss and the shot didn't come (35 of 100 near walls).
- No leg stretches: crowd.ts plant() keeps each boot within reach of its hip.
- Beard, moustache and hair of the soldiers are single hairs in the shader (crowd.ts REAL). Faces no longer get the extra light that dark cloth needs in the shade.
- Checks: `M=N SHORT=1 alongwall.cjs part,part` (does every shot come beside a wall), `legs.cjs` (no leg too long), `pose.cjs` (him from any side), `facebench.cjs` (faces close up), `people.cjs` with `DPR=3` and step 3.

## Houses he has to clear (Raju, 2 Jan, 07:22)
Soldiers may be in, and may run into, a building he has to clear. They stay out of every other house, and shells never come into any house. Parts like that belong in `task` (calmer.ts), `inside` (spare.ts) or `search` (fewer.ts). Check: `node lab/first/clearing.cjs MISSION [parts]` prints, for every part, men under a roof, men sent back to the doorstep, shells under a roof. Example of men who run in while he clears: `nest.more` in sim.ts (the bakery of mission 1). No 'stop' in a part's `ui` where no shell ever comes.

## People in every mission (2 January 2027, after Raju: "where is his hand", "dancing turning like that", "stand in floor", "climbing wall with no proper legs")
- CLIMBING: only with `climbers.ts` (`rail` or `against`, then `start`, `climb`). Never place a man near a ladder yourself. Look with `lab/first/rungs.cjs MISSION PARTS OUT`.
- NOTHING IN HIS HANDS: `f.bare = true`. view.ts `truly()` then draws resting, walking and running with empty hands, whatever rifle movement the mission names.
- TURNING: view.ts `turned()`: nobody faces another way from one picture to the next. Set `f.yaw` freely.
- SITTING: a seat must be drawn under everybody. `lab/first/seats.cjs MISSION` finds who sits on air; either build a bench or add a line to `stools.ts`.
- A HOST of hundreds: `front_rows.ts` takes the nearest over into the real soldiers; example `m48/look_mass.ts`.
- FLASHES: never faster than three a second. Lightning only through `flashes.ts` (`Lightning`, `swell`). Check `lab/first/flashes.cjs MISSION`.
- WATER: `ripple.ts`, never a stone's normal map.
- BEFORE HANDOVER: `JSON=dir/N.json node lab/first/bodies.cjs N`, then `python3 lab/first/known.py dir`. Look at each NEW one with `lab/first/feet.cjs OUT N:part:who:seconds`; mend it, or, if it is right (somebody in water, on a moving deck), `--keep` it. Then `closeup.cjs N all OUT` and look at every picture.
- A host of simple soldiers (`first/m17/host.bin`): one line, `lively(crowd, () => view.crowd, { most, far })` from front_rows.ts, and whoever stands near is drawn by the real crowd in the same movement. Used in 17, 21, 37. Keep `most` so that the whole picture stays under 500 thousand triangles at 393x671.
- Words on the screen: a place's name (`spots`) is left out where the goal's sign stands, and the goal's words go over the sign when they would cover his aim. Both in hud.ts for every mission.

## Eating, drinking, and a word on what to do (2 Jan, Raju at the bell of mission 2)
- `sip(S, { what: 'coffee' | 'tea' | 'milk' | 'water' | 'lemon' | 'soup' | 'bread' | 'pie' | 'apple' | 'plum', done: () => { … } })` from `sips.ts`. His hand brings it up, two sips or bites, 4 to 5 seconds; `done` comes with the first swallow: put the healing there, not at the tap. Returns false when he's eating already. Look: `node lab/first/meal.cjs OUT.png coffee,soup`.
- `S.goal = { s: 'Ring back', how: 'Go to the bell. First the left dots, a pause, then the right dots', at, name }`. `how` stays under the order as long as the goal does. Whoever stands still for 8 seconds without a fight is told again, large (`howto.ts`), by itself: `how`, or the button that's there, or where the sign is. Nothing to call.
- Who has a stick always has the sign over the place to go to, whatever the part's `ui` says.
- `answers.ts`: things standing about that answer. Check: `node lab/first/answers.cjs N`.
- He aims with AimB now (upright, right elbow out; `tools/game/soldier/film/elbowout.py`), AimRun and AimWalk are made from it.
- THE MAP (`map.ts`): small and round under the life bar, a tap makes it large and stops the game. It reads the solids, the goal, `spots`, pals and foes by itself: nothing to supply. The dotted way goes through solids whose id has door, gate, leaf, postern or hatch in it, so name doors that way. `map: false` in a part hides it. Check: `ALL=1 node lab/first/map.cjs N` says for every part whether a way to the goal is found.
- AUTO button: on, SHOOT finds the nearest one itself; off, the player taps the one he means and shoots.

### More than walking and fetching (Raju, 2 Jan: "Also tasks make interesting")
Between two fights he never only walks or picks things up. Example: mission 1, `m1/daylight.ts`. Three tasks, each another kind of play: a raid with a choice (take more, or run?), three careful shots at a chimney, a knocking he has to find. Rules: each pays at once (wood, a man more tonight), each has an order, a how-line and a mark, none can be lost for good, no two of a kind in a row, and no task hides the next step of the mission. Nobody stands under or before anything heavy, no ropes, no hands on shells.
