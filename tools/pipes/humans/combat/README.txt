tribe_combat v6, 22 Dec. Shared UE-named skeleton, faces +Z, 60 fps, no finger tracks. Every one-shot starts and ends in the same stance (Ready); GetUp starts on Fall's last frame.
Files: tribe_combat_v6.glb = clips for the game, root still. tribe_combat_v6.json = timing, sources and root paths. tribe_combat_v6_review.glb = t_man4 skinned, axe in hand, all clips on his armature, WITH root travel on the root node for the dodges and Stagger.

Sources: Chop, Dodge_L, Dodge_R, Dodge_F, Dodge_B, HitReact, Throw, Stagger and Ready are keyed by hand, our own work. Fall, GetUp and the legs and trunk of Run and Sprint are CMU motion capture.
CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu (BVH conversion from github.com/una-dinosauria/cmu-mocap): free for all uses including commercial products; the raw data may not be resold.

clip      frames    sec  CMU take  what
Chop          37    0.6  none      keyed by hand on the skeleton, no motion capture  {'hit': 0.14, 'active': 0.38}
HitReact      25    0.4  none      keyed by hand on the skeleton, no motion capture  {'peak': 0.08}
Stagger       61    1.0  none      keyed by hand on the skeleton, no motion capture  
Throw         79    1.3  none      keyed by hand on the skeleton, no motion capture  {'release': 0.9}
Dodge_L       29  0.467  none      keyed by hand on the skeleton, no motion capture  {'active': 0.28}
Dodge_R       29  0.467  none      keyed by hand on the skeleton, no motion capture  {'active': 0.28}
Dodge_F       29  0.467  none      keyed by hand on the skeleton, no motion capture  {'active': 0.28}
Dodge_B       29  0.467  none      keyed by hand on the skeleton, no motion capture  {'active': 0.28}
Fall          73    1.2  90_18     rug-pull fall, frames 82-215  
GetUp         91    1.5  111_07    get up from floor, frames 905-1760, the long sit in the middle cut  
Run           46   0.75  09_02     run, one stride cycle; arms keyed  {'loop': True, 'speed': 3.59}
Sprint        37  0.608  127_08    run, one stride cycle; arms keyed  {'loop': True, 'speed': 4.58}
Ready          7    0.1  none      keyed by hand on the skeleton, no motion capture  

Self-check on t_man4, not a fresh review. hit = deepest contact in cm @ second; slide = cm of planted-foot drift, with the root moving on its path:
Chop      {"hinge": 0.0, "hit": {"l": [1.3, 0.32], "r": [3.0, 0.03]}, "floor": -0.5, "root": 0.06, "step": [118.5, "upperarm_r", 0.02], "slide": 1.1}
HitReact  {"hinge": 0.0, "hit": {"l": [1.7, 0.13], "r": [1.8, 0.05]}, "floor": -1.0, "root": 0.2, "step": [32.2, "lowerarm_l", 0.05], "slide": 0.6}
Stagger   {"hinge": 0.0, "hit": {"l": [3.3, 0.1], "r": [1.5, 0.23], "stone": [0.1, 0.48]}, "floor": -2.8, "root": 0.14, "step": [18.4, "upperarm_l", 0.03], "slide": 2.2}
Throw     {"hinge": 0.0, "hit": {"l": [1.4, 1.17], "r": [3.2, 0.38]}, "floor": 0.0, "root": 0.11, "step": [20.7, "upperarm_r", 0.87], "slide": 0.0}
Dodge_L   {"hinge": 0.0, "hit": {"l": [1.3, 0.27], "r": [2.2, 0.02]}, "floor": 0.0, "root": 0.2, "step": [36.9, "calf_r", 0.05], "slide": 0.2}
Dodge_R   {"hinge": 0.0, "hit": {"l": [1.4, 0.12], "r": [2.6, 0.02]}, "floor": 0.0, "root": 0.2, "step": [33.5, "calf_l", 0.05], "slide": 0.2}
Dodge_F   {"hinge": 0.0, "hit": {"l": [1.4, 0.13], "r": [1.4, 0.13], "stone": [1.3, 0.03]}, "floor": -0.4, "root": 0.22, "step": [37.5, "calf_r", 0.05], "slide": 0.2}
Dodge_B   {"hinge": 0.0, "hit": {"l": [1.2, 0.13], "r": [1.5, 0.03]}, "floor": 0.0, "root": 0.18, "step": [33.6, "foot_l", 0.03], "slide": 0.2}
Fall      {"hinge": 0.0, "hit": {"l": [2.4, 0.62], "r": [1.4, 0.02]}, "floor": -0.2, "root": 0.12, "step": [38.2, "lowerarm_l", 0.52], "slide": 25.0}
GetUp     {"hinge": 0.0, "hit": {"r": [1.5, 1.4], "l": [2.3, 1.0]}, "floor": -0.7, "root": 0.06, "step": [22.6, "hand_l", 0.1], "slide": 25.0, "start_vs_fall_end_deg": 0.04}
Run       {"hinge": 0.0, "hit": {"l": [1.9, 0.33], "r": [2.4, 0.72], "stone": [2.6, 0.73]}, "floor": -0.1, "root": 0.0, "step": [11.6, "foot_l", 0.58], "seam": 0.04}
Sprint    {"hinge": 0.0, "hit": {"r": [2.0, 0.17], "stone": [1.8, 0.03], "l": [2.0, 0.46]}, "floor": -0.1, "root": 0.0, "step": [19.5, "foot_l", 0.1], "seam": 0.04}

Root paths ([x left, z forward] in metres per frame, in the json):
- Dodges follow fight.ts exactly: 13 m/s fading to zero over 0.28 s, 1.82 m in all. If the dash length changes, the feet will slip until I re-key the steps.
- Stagger follows the 1.8 m/s shove that dies away at 7/s, 0.26 m backwards.
- Everything else keeps the root still.

Playing them in the game:
- Do NOT pass these clips through fitClip(). It removes each clip's average heading and ground drift, which moves hands and feet 1 to 32 cm, unplants the feet and breaks Fall into GetUp. Clone the clip and multiply the pelvis.position values by k instead.
- Checked in three.js on t_man4 with GLTFLoader, SkeletonUtils.clone and AnimationMixer: all six arm tracks bind, and hands, feet and head land where they were authored.
- Axe under hand_r, model centred and sized to 0.2 m: position [-0.0729, 0.2416, 0.0458], quaternion (x,y,z,w) [0.6482, -0.2927, 0.6437, 0.2825]. Solved for t_man4 only.
- Chop lands at 0.14 s, active to 0.38, recovered by 0.60. Dodge active to 0.28, recovered by 0.467. Throw lets go at 0.90, recovered by 1.30.
- Run timeScale = speed / 3.59, Sprint = speed / 4.58. Crossfade about 0.05 s into Chop and the dodges, 0.1 s elsewhere.

Changed from v5: Chop lands sooner with the elbow bent, axe head at 0.84 m by 0.133 s and 0.79 m at 0.15 s, held low, left arm hanging in a low guard. HitReact: struck shoulder goes back, axe arm trails behind the hip, left arm down, less neck turn. Dodge_R: axe carried in front of the belly, clear of hip and thigh. The other nine clips are bit-identical to v5. Review file no longer leaves spare axe copies on the ground.
Throw: the axe is only in the hand of the review copy. In the fight this clip belongs to the Hollow thrower, whose stone shard the game spawns at the 0.90 s release.

Known: Chop raises the axe in 3 frames to land by 0.14 s, and the upper arm brushes the chest for one or two of them (3.0 cm at 0.03 s). Fall's feet drift 25 cm as they kick out, GetUp's 25 cm as he gathers them.

Rebuild: mkdir cmu; bash get.sh 90_18 111_07 09_02 127_08
python3 build.py cmu SKELETON.glb BODY_PLAIN.glb AXE_PLAIN.glb grip_man4.json combat.glb   (plain = without meshopt; keys.py holds the hand-keyed moves)
python3 qa.py combat.glb BODY_PLAIN.glb AXE_PLAIN.glb grip_man4.json SKELETON.glb
node pack.mjs combat.glb out/tribe_combat.glb; node review.mjs BODY.glb AXE.glb grip_man4.json combat.glb combat.json review.glb
