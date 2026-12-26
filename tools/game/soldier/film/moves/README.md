# The film soldier's movements

Every one starts from a recording of a real person. `next/film_moves.bin` is laid under the crowd's own clips when the film man is used (`moves` in MEN_FILM, crowd.ts).

    python3 get.py                      the recordings, into e/ (about 120 MB, not kept in the repository)
    python3 moves.py film_moves.bin     half a minute; copy to game/public/next/
    python3 view.py film_moves.bin out.png 'AimA:0:.7,RunB:.2:1.57' 8     quick pictures: clip, seconds, seen from which side
    python3 sheet.py out.png 77_03,90_18:0:1.5                            a recording as stick figures

- rig.py: a recording put onto the 25 bones, floor, bending arms and legs to a point, both fists closed on the rifle.
- moves.py: what is made of them. AimA to AimD (braced, side on, long step, low), FireA to D with the recoil through shoulder, head and hips, RiseA to D (from behind cover; backwards = down), RunA to D, LowA/B, LowLoad and StandLoad (the bolt), HitBack, HitFold, DownBack, DownSit, DownFront, DownTurn (see below), Throw (leaves the hand at 0.7 s), Stab (lands at 0.5 s), IdleA to C.
- fight.ts `act()` picks one for each man, so that neighbours never do the same thing in the same way.

- limp.py, falls.py: the four falls are not recordings. MuJoCo drops a body of 17 parts (80 kg, joint limits, friction) from the aiming pose; `tone` says how fast each group of muscles lets go, `bend` where they draw him first, `rl` / `rr` when each hand opens. The rifle is a body of its own. Needs `pip install mujoco scipy`; two seconds for all four.

- The last step after moves.py and blows.py: **the grips**. `../handflat.py` opens the hands of the workshop's men (Blender), `../grips.py` bends every finger joint until its skin touches this rifle (two holds: A aiming, S carrying and thrusting; result `../grips.npz`), `../regrip.py hands film_X.bin OUT ../grips.npz X` puts them into a man's file (second shape = attribute aHand) and `../regrip.py moves IN OUT ../grips.npz` makes hands, wrists and elbows of every movement follow. IN is always the file as it comes from moves.py / blows.py, never one that was already regripped.
- push.py finds how far the rifle has to come out of his coat in every picture (push.npz, read by regrip.py). Where a free way out looks wrong (Aside, Pulled, Throw, LowLoad) one fixed step for the whole movement was better. pocket.py: where the butt sits against the shoulder.
- Check: `node lab/solid/gate.cjs OUT URL men1` (men2, men3; ONLY='Aim|Raise' for some), look: `node lab/solid/menlook.cjs`.
- `STEEP` and `RISE, LATE` in regrip.py: behind cover he loads with the muzzle held steeper, and when he rises the rifle stays high and only comes down over the bags at the end, or it would swing through them.
- The very last step is **stand.py IN OUT**: every recording stood 2 to 6 cm too low; each picture is lifted until skin and rifle touch the ground. After regrip.py, always.
- In the game foot/feel.ts keeps each man as far from cover as his movement needs, fight.ts `bed` lays the fallen on the drawn stones, crowd.ts `ground` puts each boot on its own stone. The proof is lab/solid (gate.cjs, men1..3 and fight8..12, ONLY=clip names the movement).
- Known and left: man c carries a cloth pack; when he falls on his back it is pressed 3 to 5 cm flat on the stones (lab/solid/known.json). Lifting him instead would leave his legs in the air.
- And after stand.py: **lie.py IN OUT**. The falls left arms, legs and rifle 5 to 15 cm over the stones; every limb sinks from its joint until it touches the street or his own body.
- lie.py lays chest, hips and head too (about 6 minutes, 4 processes). `../elbow.py film_*.bin` spreads the bend of the elbow over 16 cm of sleeve, once, on the finished men.
- After lie.py: **freehand.py MOVES.bin DownBack:r** (half a minute): the smallest turn of an arm that takes the open hand out of his coat, for all three men at once. Print of all falls: covered must stay under .5.
- Hands: `../finehand.py` after `../regrip.py hands` puts 1150 even faces a hand and their own skin picture on the men (`../handuv.py` makes its input from s1a.blend).
