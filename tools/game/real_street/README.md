# Real house fronts and hills for the sample (26 Dec)
From the root of claude/project-thread-z0k7n3 (made on 46417282, applies on 141a67a7):

    git apply --index tools/game/real_street/for_z0k7n3.patch
    mkdir -p game/public/foot/hills && cp tools/game/real_street/hills.ktx2 game/public/foot/hills/ && cp tools/game/real_street/detail.ktx2 game/public/street/

detail.ktx2 and baked.ts belong together: never one without the other. How it works: tools/game/walkstreet/README.md, last section.

# The church, ivy, softer grass (26 Dec, second round)
On top of the above, made on z0k7n3 7619bf23: `git apply --index tools/game/real_street/church_for_z0k7n3.patch` (holds the church's five files too).

## Round three + neutral light (26 Dec, for z0k7n3)
`real_look.bundle` holds the commits after `5a14d880` of claude/project-thread-z0k7n3. In that branch:

    git fetch tools/game/real_street/real_look.bundle HEAD && git merge FETCH_HEAD

(path to a checkout of this branch). It brings: houses with parts of their own, leaves on twigs, washing in the yard, neutral light and materials, own wallpaper and wall boards, ONE film grade at the end (`FINISH` in game/src/foot/filmlook.ts, `?plain` switches it off).
New things must arrive neutral: see tools/game/walkstreet/README.md, "Neutral light, one film grade".
New files are in tests/foot_files.txt; the packed pictures are in game/small.

## Round four: the rooms (26 Dec evening, for z0k7n3 d1f5c519)

    git fetch tools/game/real_street/rooms.bundle HEAD && git merge FETCH_HEAD

Brings: wood, bedding, tiles and gloss paint from our own photographs, shade where things touch the floor and table (`next/contact.ts`, measured from the drawn things 2.5 s after loading), clearer panes, a tap on its pipe, leather boots, neutral ceilings.
- SOLID: all 25 pieces of furniture; each box has the outline of the drawn thing to about 1 cm seen from above (heights are a flat 0.90 or 0.95 m). SOFT: tablecloth, curtains, blind, towel, bedding, hanging clothes.
- Checked: solid gate rooms1 and house1 give exactly the same faults with and without this (2 and 9): none is new. rooms2, rooms3, house2, house3 were not compared. What is left is in his movement: leaning at the radio his left calf goes 7 cm into the wall boards, a foot 4 cm into the oak cabinet, a hand 4 cm into the wall by the coat rail.
- Whole story on dbc676a2 + this: end reached, 0 errors, 889 MB. Not repeated on d1f5c519.
- Opening memory: 632 to 651 MB in some runs, 776 to 855 in others (aim 730). The high ones hold rubbish the browser has not cleared yet and fall back by themselves; without this work 4 of 4 runs were 632 to 639.
- Heaviest view 651k triangles (limit 658k).
- Once, with three test browsers sharing too little memory, he was drawn black in the gate's pictures. It did not come back in two later runs.

## Round five: the yard and its plants (26 Dec night, for z0k7n3 fe81c824)

    git fetch tools/game/real_street/yard.bundle HEAD && git merge FETCH_HEAD

HOLDS THE ROOMS TOO: take this one instead of rooms.bundle. Brings: a seamless lawn from two photographs (grass.py), cabbage, ivy and bean leaves cut out of photographs (leaves.py), sunk flagstones, sawn wood on beds and poles, contact shade in the yard (`measureYard`), `dress.all()`.
- SOLID: beds (up to the cabbage tops, nobody steps in), shed, trunks, washing poles, water butt, barrel, bench, planters; new: every basket and bucket, in the streets too. His shoes stand on the drawn earth and flagstones (`solids.ground` in the yard). SOFT: grass, leaves, ivy, nettles, beans, washing.
- Solid gate `thing`: apple tree, basket, washing pole, cabbage bed, shed: 0 faults. Bucket: 2 to 3 cm of him in the garden wall behind it (not in the bucket; before the last build). Water butt: hands 4 cm at the shed before the shed's box was widened, and legs in nettles; not run again. Bean bed: 12 faults, because the gate puts him ON the 0.62 m bed or bench; walking up to it from outside (ywalk.cjs) he stops at its edge.
- Whole story on this version: end reached, 0 errors, 901 MB (limit 950). Opening 647, 651, 665, 689 MB (aim 730): the 850 MB peak named under round four came from measuring while the game loads; the yard is now measured 15 s after.
- Heaviest view 647k triangles (limit 658k), counted before the last join.
- Fresh reviewer, old and new pictures unmarked: new better in 3 of 3 pairs, 3 to 4, 3.5 to 4.5, 3 to 5. Still named: crowns and ivy read as cards, crates all alike, shed too clean, far hill washed out.

## Round six: tree leaves and ivy (26 December, night)

`leaves.bundle`, branch `leaves-handover` (81abc5bc), on z0k7n3 0ec49c9c. Holds the rooms and the yard too.

    git fetch tools/game/real_street/leaves.bundle leaves-handover && git merge FETCH_HEAD

- Trees carry whole boughs cut from our own generated photographs (`boughs.py`), close to their wood. A bough seen nearly flat fades out.
- Leaves stay separate from a distance (sharper texture choice), bushes behind the wall have leaves, bean and bush greens are calmer.
- Ivy has depth and dark places under it. Shade patches alone, and bright photo patches, both looked worse and are out.
- Solid: trunks, wall, beds, shed, pole, basket. Soft: leaves, ivy, grass.
- Files: `foot/yard.ts`, `foot/grass.ts`, `foot/sprigs.ts`, four new webp in `foot/leaf/`, `tests/foot_files.txt`.

Checked: yard 636k triangles (was 659k), dusk 661k (663k without this work, 3k over the limit of 658k). Opening memory 662 to 675 MB in four runs, one of five reached 783 while other tests ran (aim 730, cause not found). Whole story on this version: end reached, 0 errors, peak 908 MB, last reading 915 MB (limit 950).

Contact gate on this version: tree (8.0,-26.6) and cabbage bed (12.4,-22.2) 0 faults. Garden wall with ivy (8.0,-29.3): 5 faults, none in the ivy. Four are his leg or foot in a nettle (`p_nettle`, 5 to 7 cm). One is his body or coat 3.3 cm in the brick on the lane side (hero at 9.3,-30.6, turned 225), in one look only, at 0.0 s, the moment the test sets him down there; this work does not touch the wall, and I did not check if he can get that close by walking. Nettles are older than this work and are weeds, but the `soft` list in `lab/solid/solid.ts` does not name them. I did not change the list: whoever looks after the gate decides if nettles are soft or he walks round them.

Blind pairs, last round: tree 4 against 3 (new clearly better), garden 3 and 3 (new slightly better), ivy 5 and 5 (old slightly better; an earlier round had the new one ahead 5 to 4).

Left: small leaf clumps at the left edge of the crown, ivy leaves too even and without stems, cabbages all alike, bean vines thinner than before.

## Round seven: the bakery, floors, street stones (26 December, late)

`bakery.bundle`, branch `bakery-handover` (8bc21b40), on z0k7n3 52b82219.

    git fetch tools/game/real_street/bakery.bundle bakery-handover && git merge FETCH_HEAD

- Bakery: the baked light was far too bright, yellow and flat. Now neutral by day and warm at dusk; smoke on the oven, dirt at the foot of the walls, worn flags, shade measured under things (`SHOPPLANS` in `next/contact.ts`, 15 s after loading), folded dough, browner crusts. All of it is in `WEAR` in `foot/bakery.ts`; `litroom.ts` takes it as an optional last argument, the bridge is unchanged.
- The baker's shovel stood upright with nothing holding it: it now leans on the oven's shelf, its outline in `gaps.json` moved with it.
- House: a floor of wide boards cut from three generated photographs (`boards.py`; the two new KTX2 are in game/small), wallpaper aged by lamp smoke, damp and sun.
- Street: stones of many greys, trodden earth, less gloss; crates of different wood.
- Soft and solid: nothing new.

Checked on this version: whole story to the end, 0 errors, peak 913 MB, last reading 916 (limit 950). Opening 657 and 671 MB (aim 730). The version WITHOUT this work gave 661 and 778, so the odd high opening is older than this. Heaviest view: dusk 661k triangles, as before, 3k over the limit of 658k.

Contact gate, same runs with and without this work: `shop` 3 faults (4 without): Bram's hip in the counter 6.4 cm, Pia in the ground 6.1 cm, the hero's hand on the counter 2.2 cm. `thing` at the shovel 6 faults (7 without), none at the shovel: four because the test sets him down inside the oven, two are his foot in the firewood (6.7 cm; 3.5 cm without this work). The house and the street were not run again: no solid changed there.

Fresh reviewer, unmarked pairs, new against old: shop 5 to 4, oven 4 to 3, bakehouse 5 to 4, all clearly; bedroom 6 and 6, slightly better; street 5 and 5 level, 4 and 4 slightly worse (a greenish crate); kitchen 6 and 6, slightly worse (floor too pale). The crate and the floor were mended after that and not shown to a reviewer again.

Left: loaves in even rows of copies, the view through the kitchen window hazy with even rows of vines, sandbag stacks alike, the bedside lamp's glow too wide, sacks like cushions.

## Round eight: loaves and the kitchen window (27 December, night)

`loaves.bundle`, branch `loaves-handover` (cd93bdf9), on z0k7n3 cd84b5ef. HOLDS ROUND SEVEN TOO (bakery, wallpaper, street stones): take this one instead of bakery.bundle.

    git fetch tools/game/real_street/loaves.bundle loaves-handover && git merge FETCH_HEAD

- Loaves on the shelves laid by `shelf.py` (`now` and `sold` in `breads.json`; the old place still cuts the plain loaf out of the room): some touch, some are turned, five are sold, crusts lighter and darker.
- Kitchen window: less glare by day (`GLARE` 1.2 to 0.42) and far less blur in rooms (`LENS.in`), which had made the garden a watercolour; bean poles of different height, lean and growth.
- The wide floorboards of round seven are OUT again: two fresh reviewers preferred the older scanned floor in three of four views. The files in game/small are the old ones.
- The finest grass starts at 3.9 m, not 4.5 m: a camera a few centimetres off could lift the yard to 665k triangles.
- Soft and solid: nothing new.

Checked on this version: whole story to the end, 0 errors, 914 MB (limit 950). Yard 613k, dusk 660k triangles (limit 658k; 661k without this). No loaf crosses another or the wall (`loaves_cross.js`, 59 loaves, columns 3 mm apart). Opening memory 688 and 701 MB (aim 730).

Contact gate `shop`, three runs with and one without this work: Bram's hip 6.4 cm in the counter and Pia 6.1 cm in the ground in all four; the hero up to 3.5 cm in the counter as he takes the loaf in three of four. In ONE of the three runs with this work his right foot went 5.6 cm into the ground at the kerb outside (14.5, 5.6) as he left with the loaf. Not seen in the one run without it; nothing at the kerb was changed.

Fresh reviewer, unmarked pairs, new against old: window 4 and 4 but clearly better; shop 4 and 4, shelves 5 and 5, slightly better; kitchen and front door worse because of the floor, since put back. The loaves were laid once more after that (none on its side) and not shown again.

Left: tin loaves are still one shape, scale pans look flat, contact of chair legs weak, stovepipe collar stops short of the ceiling, boots like cut-outs.

## Round nine: the laid kitchen table and the fire (27 December, morning)

`table.bundle`, branch `table-handover` (0f56aa62), on z0k7n3 4f487fc5 (the newest speed work is in it). For the update AFTER the next one.

    git fetch tools/game/real_street/table.bundle table-handover && git merge FETCH_HEAD

- Table: scanned ware (CC0), our loaf cut open, a cloth that fell by itself, flowers, embers and ash under the filmed flames. The light, one picture for morning and one for evening, was worked out in Blender. Only the picture of the present hour is held. Code: `next/laidtable.ts`; the old table code is out of `cosy.ts` and `contact.ts`.
- Eggs, toast, tea and juice have new places; pan and kettle go back to the stove after serving (`home.ts`).
- `foot/late.ts`: a packed picture that was let go can be fetched again (needed when the hour turns).
- Solid: table, chairs, grate, as before. Soft or only seen: cloth, ware, flowers, embers.

Cost, old against new, same looks, both on 4f487fc5: table 409k to 401k triangles, 178 to 174 calls, 603 to 536 ms; close 376k to 369k, 569 to 466 ms; fire 281k to 276k, 134 to 135 calls, 381 ms both; room 455k to 447k, 210 to 206 calls, 491 to 467 ms (software browser, single runs: take the times as rough). `speed.cjs`: house 17.3 to 14.6 ms at the middle, 95 of 100 38.4 to 32.4; the fight is over the limit with and without it. The packed game is 2 MB bigger to load (144 to 146).

Whole story before joining the newest speed work: peak 934 MB, the old version in the same test 941 MB, end reached. NOT run again on the joined version.

Contact gate: house2 clean; house1, house3, rooms1 give the same faults with and without this work (beam and radio at the radio, fridge at the toast, neighbour's foot, hand at the bedroom); on the joined version only house1 was run. Scene `thing` on the cloth: "hangs 43.8 cm" and "thing in thing 11.1 cm, dining_table". The old cloth gives a report of the same kind (hangs 13.8 cm). I read it as the check measuring a cloth that wraps round a table from its own middle; `cross.py`, which tests triangle against triangle, finds 0 crossings with table and chairs. Look at it if you have a better check.

Fresh reviewer, unmarked, with a real photograph (10): table alone 4 and 4.5, old 2 and 2; fire 3.5, old 1.5; whole picture 3 to 4, old 2. After that three of the reviewer's points were mended (flower on a lost stem, white crumbs on the cloth, glass hardly to be seen) and looked at only by the maker.

Left: the plates are alike, now and then a loose lick of flame above the fire (in the filmed flames), pale halo round the clock, mantel beam smeared, sack like a cushion.

## Street speed (27 Dec, for the morning version of 28 Dec)

`street_speed.bundle`, one commit (tag `street-speed`) on z0k7n3 21bf563b: `git fetch tools/game/real_street/street_speed.bundle street-speed && git cherry-pick FETCH_HEAD`.
Touches baked.ts, town.ts, rooms.ts only; no new files, no shape, nothing solid or soft changes.

What cost most (software browser, standing in the street in the morning, 1 = whole picture): the big recipe of baked.ts 0.79; inside it the relief
(4 extra readings of the photo at every point, each 8 deep along a slant) 0.45; the two lamps of blast and gun, which stand at zero nearly always, 0.05 to 0.10;
moving shadows 0.05; joints one looks into 0.03. Shadow map, finish and number of draws: next to nothing. That is why the cove (one picture, no relief) was 7 times cheaper.

What changed: relief and joints are read at 2 to 1 along a slant (`slant`); a lamp that does not reach a point is not worked out there (rooms.ts, all materials);
sun and its moving shadow are skipped where the baked picture says no sun arrives (`sunlit`); slow noise is read from dice thrown once by the chip itself (`throwDice`), same numbers, so every puddle stays.
Measured by processor work: 7 to 18 percent less by view, by the clock up to 24. NOT measured on a phone. Five views old/new: 0.0 to 1.8 percent of points differ by more than 12 of 255, all in the grain of the far road.
Tried, no gain: reading the photo itself at 4 to 1, reading relief from one size only. Three readings in place of four: 6 percent more, but the grain changes; left out.
Checks on the build: whole story 939 MB, 0 errors; contact fronts1 and fight7 the same list of faults with and without; step time not worse (the machine itself swung by half tonight, compare only runs side by side).
Tools: speed/var.cjs (cost of each part of the recipe), speed/ab.cjs + ab.py (two builds, same places, work and picture), speed/post.cjs (each pass).

## Round ten: the paving he stands on, sandbags, dusk switch (27 December, evening)

`paving_bags_dusk.bundle`, tag `paving-bags-dusk`, on z0k7n3 6bde2b0a (rebased 28 Dec from cc14152d; type check and build clean, whole story not run again on this base), with "Street speed" as its first commit (skip that one if it is in already).

Paving: `foot/paving.ts` takes the road out of the big street mesh and gives it a short recipe of its own. 793 single stones cut out of five scans (Poly Haven, CC0) and laid again
in rows (`pave/pave.py`), one picture of colour (2048) and one of slopes, noise and height (1024), `pave/pack_pave.mjs`, 2.1 MB to load. A tile is 4.7 m; every row of tiles is moved along and turned over, so nothing repeats to the eye.
Sandbags: colours measured on a scanned real sack (ZiggyVanOnacker, CC BY; only looked at, not in the game), dirt from below, darker joints, every wall leans and sinks a little in its own way.
Dusk: `?dusk=1` on and kept, `?dusk=0` off, `__foot.atDusk(true)` while playing. The story's clock does not know of it. Off unless asked for.

Solid and soft: nothing changes. The road is level where it was, the bags' solid boxes are the old ones; bags sink at most 2.5 cm at the top and lean inwards, never out of their box.

TRAP: `ground.userData.parts` holds four ranges of the index per stretch of street. Whoever takes triangles out must sort inside each range, or kerbs of another size appear.

Checks on the joined build (new hero of cc14152d, 27 Dec 23:40 Dubai): whole story to the end, 0 errors, memory peak 949 MB, limit 950 (the same test on the street before: 945). The first packing gave 952: height moved from the colour picture's fourth channel into the small one.
Contact gate: bags1, bags2, bags3, fight7, fronts1. Nothing goes into the new ground or, in the three bag scenes, into a bag; fight7: his hand 2.6 cm into a bag for one look (old 2.8). Everything else in the lists (rifle in calf and hands, a soldier's foot 4.7 cm, Bram at his counter) concerns no part of this work and was in the lists before; NOT compared one by one with the new hero on the old bags.
Triangles 609,000 at most in the two views (limit 658,000). Dusk switch: on, kept, off, stays off.
Fresh blind reviewer, one round, same spot, no hero: day whole 2 to 2.5, ground 2 to 3.5; dusk whole 2.5 to 3, ground 2.5 to 4; sacks 2.5 / 3, no gain (misses weave, ties, spilled sand). With the hero 1.5 (day) and 2 (dusk). Real photographs 9.5.
Drawing, processor work per picture at dpr .7, single runs one after the other (street / back / wall / far / dusk): version on the link 1930 2458 1755 1575 1683; with "Street speed" 1510 2015 1650 1510 1565; with this work 1603 1745 1653 1345 1435 (this one has the new hero in it, the other two the old one).
speed.cjs: NOT PASSED on this machine tonight, neither with nor without this work: house 29.8 (without 28.5), street 14.6 (23.9), fight 20.6 (24.0), drawing the fight 33.4 ms (37.6). The limits were set at 15 to 17 in the house. So it is not slower than before, but run it once more on a quiet machine before it goes out.
