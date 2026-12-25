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
