tribe_combat v10 for the player body david (d16i / d16j, same skeleton), 22 Dec. This is the file for the game; it replaces v9_david.
tribe_combat_v10_david.glb + .json   all 14 clips. Every clip's right wrist is matched to this grip, so use these two files together, never with an older grip or an older clip file.
grip_david_v10.json         the same as grip_david_v9.json: the axe under hand_r (position, quaternion, scale 1.3317, axe centred on its own bounding box first) and "fingers": 30 finger rotations, both hands. Set them once after loading the body; the clips carry no finger tracks. ("wrist" is only for the build.)
tribe_combat_v10_david_review.glb   david_d16j phone pack with the axe and all clips, root travel on the root node. PRIVATE scan texture, never commit.
Changed from v9_david:
- Chop: the wind-up (0.017 to 0.10 s) is a hammer lift. Forearm upright beside the head, palm ahead, back of the hand to the camera. The strike from 0.12 s is as it was.
- Throw: the same for the cock (0.35 to 0.82 s). The trunk turns less and the left arm points ahead, not to the side.
- GetUp: from 0.42 s it is new and hand-keyed. He sits up, the right shin sweeps under, he kneels on the right knee with the left foot planted, the left hand pushes off the ground and then off the front knee, and he stands into Ready. The start is still Fall's last frame.
- Dodge_L, Dodge_R: the trailing knee stays bent and the ball of the foot drags on the ground. The left hand in Dodge_L goes over the thigh.
- The stone keeps 2 cm of clear air to his clothes in Stagger, HitReact, the dodges, GetUp, Run and Sprint.
Measured on d16j, hands and axe into his clothes (cm; for the stone it is the shortfall against that 2 cm): Stagger 0.7, HitReact 0, Dodge_L 0.5, Dodge_R 1.0, Dodge_F 1.5, Dodge_B 0, GetUp 0.6, Run 0, Sprint 0. Chop, Throw, Idle and Fall were not run through this measure again; Chop and Throw were checked by eye.
Rebuild: build.py, wrist.py SKELETON grip_david.json combat.glb combat_w.glb, fitbody.py on Stagger, HitReact, the dodges, GetUp, Run and Sprint (ONLY=..., on an uncompressed copy of the phone pack), pack.mjs, review.mjs.
