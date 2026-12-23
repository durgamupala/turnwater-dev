# Recorded movements for The Street's soldiers

Seven movements recorded from real people (CMU motion capture and the stock clips already in our repository), on the crowd's own 25 bones.
They work on every body you already have (sol_a/b/c.bin and your new uniforms), because only the poses change.

- `army.bin`: your army.bin from 513f1f68 with the seven clips added at the end. All 25 old clips are bit for bit the same. +89 KB. Drop it in.
- `moves.py` + `street_moves.glb`: if your army.bin has changed since, put moves.py beside clips.py and fit.py and run
  `moves.py army.bin street_moves.glb street_moves.glb out.bin` (after clips.py; may be run again on its own output).
- `sheet.png`: eight moments of each, beside your Charge.

| clip | what | seconds | loop | metres a second at rate 1 |
|---|---|---|---|---|
| Sprint | runs with the rifle held across him | 0.71 | yes | 3.02 |
| Dash | runs with one free arm swinging | 0.75 | yes | 2.97 |
| Jog | slower run, rifle across | 0.83 | yes | 2.30 |
| Blown | thrown on his back, ends lying still | 0.96 | no | |
| GetUp | from lying on his back to standing; starts where Blown ends | 1.42 | no | |
| Roll | dives, rolls over the shoulder, stands | 1.29 | no | |
| Reel | staggers back, catches himself, straightens | 0.92 | no | |

Use: add the names to `Pose` in crowd.ts. Give each man his own mix of Sprint, Dash, Jog and Charge, and his own start time, so no two run alike.
Feet hold the ground when time advances by speed / stride, as now. Blown, Roll and Reel play on the spot: move him yourself (Roll about 2.5 m, Blown 1 to 2 m away from the blast).
What helped most in the battle: men NEAR a blast but not hit play Reel; some who are thrown get up again; a man never turns more than about 4 radians a second.
Licence: CMU motion data may be used in products but not resold as raw data; these are fitted clips.
Not checked: in your game or on a phone.
