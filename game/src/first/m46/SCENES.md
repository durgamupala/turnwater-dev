# Mission 46, Both sides of the ring

Open with `first.html?m=46`. In the middle of a battle the storm comes down round a farm with a hundred people of both armies in it. Everybody thinks "last one out". But the ring only moves when somebody shoots, and that takes them (and him) a while to see.

How it differs from 35 (two crowds, a bridge, a table): nobody negotiates here. The wall of rain is the clock, every shot of his own costs ground, and half of the parts are won without shooting at all.

| part | what happens | what he does | what changes each time |
|---|---|---|---|
| p_46_run | trench, full battle; then the sky comes down | holds the trench, runs before the wall, pulls up two who have fallen | who comes from where |
| p_46_last | everybody against everybody, thirty in the ring | empty hands: finds a rifle, cartridges, bread, a stove door to wear | places of the finds, who attacks |
| p_46_two | the last one, Radu, in the barn | fists; then the wall stands still | |
| p_46_stake | a stick at the wall | tries shot, shout, pot, waiting, and says what makes it come | order is his |
| p_46_hush | five pairs who shoot at each other | takes their rifles from behind, throws a pot, or stands between them with his hand up | which pairs |
| p_46_roof | the cook's dinner pot | through fire to the loft, six strokes in time | who shoots from where |
| p_46_late | those the storm took come out of it, deaf to light, not to noise | throws pots to the foot of the wall, hits them off | sides, who coughs |
| p_46_rattle | still somebody shoots: three clockwork guns | finds them by ear, fists with the guards, a sock in the cogs | three of eight places |
| p_46_pale | the pale coats come for their guns | every shot of his own costs half a metre; fists and bullets sent back are free | sides |
| p_46_still | one minute without a sound | sneezes, slipping rifles, hiccups: be there in time | who and what |
| p_46_out | the wall opens; both batteries shoot at what moves | leads them, stops shells, last fight with Lorenz | where shells fall |
| p_46_word | between the two lines | four answers; who speaks for him | |

Prize: `S.tale.ring` { saved, shots, radu, guns }: those who got out with him speak up for him on both sides.

Files: plan.ts the farm as numbers (walls, holes, seats); state.ts the ring and what all parts share; battle, hush, quiet, last the parts; look_place.ts ground, houses, trees, the storm; look_live.ts pots, guns, finds, the sounds made here.

Worth using elsewhere: the storm wall in look_place.ts (any centre and radius; `gate` opens it, `fall` lets it come down; whoever looks from outside takes it with him); `Storm.toss` (a thrown thing in a high arc); doorways without doors here, so doors.cjs has nothing to open.

Tools (lab/first/m46): `build.sh play OUT`, `play.ts` (good, bad, none; SEED PART; ONE= MAX= SAY=), `close.cjs` (free camera), `thumb46.cjs portrait|wide a|b [name]` (real touches), `order.cjs [parts]`, `tri.cjs` (triangles by name).
