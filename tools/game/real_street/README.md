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
