tribe_combat v1, 22 Dec. Shared UE-named skeleton, root in place, faces +Z, 60 fps, no finger tracks.
Source: CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu (BVH conversion from github.com/una-dinosauria/cmu-mocap).
Licence: free for all uses including commercial products; the raw data may not be resold.

clip      frames    sec  CMU take  what
Chop          37    0.6  124_01    baseball pitch, frames 415-486  {'hit': 0.14, 'active': 0.38}
Dodge_R       29  0.467  83_13     large sidestep right, frames 150-285  {'active': 0.28}
Dodge_L       29  0.467  83_13     the same take mirrored  {'active': 0.28}
HitReact      31    0.5  77_18     ready stance from the get-up take; the blow itself is keyed by hand on top  {'peak': 0.07}
Fall          73    1.2  90_18     rug-pull fall, frames 82-215  
GetUp         91    1.5  111_07    get up from floor, frames 905-1760, the long sit in the middle cut  
Throw         85    1.4  124_02    baseball pitch, frames 912-1112  {'release': 0.9}
Stagger       79    1.3  104_13    stumble walk, frames 62-232  
Run           46   0.75  09_02     run, one stride cycle  {'loop': True, 'speed': 3.59}
Sprint        37  0.608  127_08    run, one stride cycle  {'loop': True, 'speed': 4.58}
Ready          7    0.1  77_18     careful ready pose, frame 640  

Self-check on t_man4 (deepest contact in cm @ second; not a fresh review):
Chop      {"hinge": 0.0, "hit": {"l": [1.3, 0.3], "r": [0.6, 0.17]}, "floor": 0.0, "root": 0.13, "step": [91.7, "upperarm_r", 0.13], "slide": 42.2}
Dodge_R   {"hinge": 0.0, "hit": {"r": [0.4, 0.45], "l": [0.1, 0.17]}, "floor": 0.0, "root": 0.0, "step": [25.7, "ball_r", 0.13], "slide": 28.1}
Dodge_L   {"hinge": 0.0, "hit": {"r": [0.4, 0.03], "l": [0.8, 0.18]}, "floor": 0.0, "root": 0.0, "step": [25.7, "ball_l", 0.13], "slide": 38.6}
HitReact  {"hinge": 0.0, "hit": {"r": [0.3, 0.4]}, "floor": 0.0, "root": 0.13, "step": [30.2, "lowerarm_r", 0.08], "slide": 5.1}
Fall      {"hinge": 0.0, "hit": {"r": [0.6, 0.72], "l": [1.6, 0.58]}, "floor": 0.0, "root": 0.12, "step": [37.3, "lowerarm_l", 0.52], "slide": 12.1}
GetUp     {"hinge": 0.0, "hit": {"r": [0.6, 0.08], "l": [3.8, 0.2]}, "floor": -0.8, "root": 0.06, "step": [27.6, "upperarm_l", 0.53], "slide": 23.5}
Throw     {"hinge": 0.0, "hit": {"r": [0.4, 1.08], "l": [2.6, 0.85]}, "floor": -0.1, "root": 0.27, "step": [92.1, "upperarm_r", 0.9], "slide": 77.8}
Stagger   {"hinge": 0.0, "hit": {"l": [1.6, 0.28], "r": [0.4, 0.77]}, "floor": -0.2, "root": 0.0, "step": [15.3, "foot_r", 0.92], "slide": 88.0}
Run       {"hinge": 0.0, "hit": {"l": [3.6, 0.13], "r": [3.9, 0.67]}, "floor": -0.1, "root": 0.0, "step": [11.6, "foot_l", 0.58], "seam": 0.04}
Sprint    {"hinge": 0.0, "hit": {"l": [3.2, 0.34], "r": [3.7, 0.03]}, "floor": -0.1, "root": 0.0, "step": [19.5, "foot_l", 0.1], "seam": 0.04}

Known: GetUp left forearm sinks up to 3.8 cm into the body at 0.20 s during the roll. Throw's left hand touches the body up to about 2.6 cm at the release.
Run and Sprint: forearms brush the ribs, up to 3.9 and 3.7 cm deep.
Throw and Stagger take steps with the root still, so feet slide unless the game moves the root. The dodges expect the game's own dash to move the root.
HitReact: only the stance is mocap, the blow is keyed by hand. The axe grip is solved for t_man4 only.

Playing them:
- Drop finger tracks from every other clip on fight units (t_man4's hand is already curled at rest).
- Axe under hand_r, with the model centred and sized to 0.2 m as fight.ts does now: position [-0.0729, 0.2416, 0.0458], quaternion (x,y,z,w) [0.6482, -0.2927, 0.6437, 0.2825].
- Chop lands at 0.14 s, active to 0.38, recovery to 0.60. Dodge active to 0.28, recovery to 0.467. Throw lets go at 0.90.
- Run timeScale = speed / 3.59, Sprint = speed / 4.58. Crossfade 0.08 to 0.12 s. GetUp starts from Fall's last frame.

Rebuild: mkdir cmu; bash get.sh 124_01 83_13 77_18 90_18 111_07 124_02 104_13 09_02 127_08
python3 build.py cmu SKELETON.glb BODY_PLAIN.glb AXE_PLAIN.glb grip_man4.json combat.glb   (plain = without meshopt)
python3 qa.py combat.glb BODY_PLAIN.glb AXE_PLAIN.glb grip_man4.json SKELETON.glb
node pack.mjs combat.glb out/tribe_combat.glb
