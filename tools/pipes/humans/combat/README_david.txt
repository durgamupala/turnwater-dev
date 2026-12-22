tribe_combat v9 for the player body david (d16i / d16j, same skeleton), 22 Dec. This is the file for the game; it replaces v8_david.
tribe_combat_v9_david.glb + .json   all 14 clips. Every clip's right wrist is matched to this grip, so use these two files together, never with an older grip or an older clip file.
grip_david_v9.json          the axe under hand_r (position, quaternion, scale 1.3317, axe centred on its own bounding box first) and "fingers": 30 finger rotations, both hands. Set them once after loading the body; the clips carry no finger tracks. ("wrist" is only for the build.)
tribe_combat_v9_david_review.glb   david_d16j phone pack with the axe and all clips, root travel on the root node. PRIVATE scan texture, never commit.
Changed from v8_david:
- Grip: a closed fist. Fingers flexed 30 to 45 degrees more at each joint on top of his resting curl, tips hooked on the front face, thumb across the back, butt in the palm. The wrist is bent back up to 36 degrees in every clip so the axe points as before (Chop and Throw wind-ups held at 58 degrees of bend at most).
- Left hand: a tighter curl, all 15 bones.
- Stagger: left arm hangs. Dodge_L, Dodge_R: trailing foot lifts 5 cm instead of 16 and 12.
- GetUp: hips come up sooner by up to 22 cm between 0.42 and 1.24 s, knees point ahead instead of out to the sides, feet where they were.
Depth into his clothes, hands and axe (cm): the axe alone is 0 in Chop, HitReact, Throw, Idle, Fall, Run, Sprint, Ready. Hands and axe: Stagger 0.3, Dodge_B 0, Dodge_R 0.8, Dodge_F 1.6, GetUp 2.1 (left), Dodge_L 7.4 (left hand, about 0.05 s, as the raised thigh sweeps past). Measured on d16i.
Deepest point of the hand in the stone 1.6 mm.
Rebuild: build.py, wrist.py SKELETON grip_david.json combat.glb combat_w.glb, fitbody.py on Stagger, the dodges and GetUp (ONLY=...), pack.mjs, review.mjs.
