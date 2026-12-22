tribe_combat v8 for the player body david_d16i, 22 Dec. This is the file for the game; it replaces v7 and v7_david.
tribe_combat_v8_david.glb   all clips, arms eased clear of his clothes, plus a new loop, Idle (3.2 s). Timing and root paths: tribe_combat_v8_david.json.
grip_david_d16i_v8.json     the axe under hand_r (position, quaternion, scale 1.3317, axe centred on its own bounding box first) and "fingers": 30 finger rotations, both hands. Set them once after loading the body; the clips carry no finger tracks.
tribe_combat_v8_david_review.glb   his phone pack with the axe and all clips, root travel on the root node. PRIVATE scan texture, never commit.
Changed from v7_david: axe tip turned outward, away from the thigh; left hand has a relaxed curl; Stagger's left arm hangs low instead of straight out; Idle is the Ready stance breathing (own work, keyed), not the talking idle. Play Idle as is: no STOOP on the arms.
Identical to v7: Chop, HitReact, Throw, Fall, GetUp, Run, Sprint, Ready. Changed by the clothes fit only: Dodge_L, Dodge_R, Dodge_F, Dodge_B. Stagger is re-keyed and fitted.
Depth into his clothes, hands and axe (cm): 0 in Idle, HitReact, Run, Dodge_B; Stagger 0.1; Sprint 0.3; Dodge_R 1.9, Dodge_F 1.9; Dodge_L 7.4 (left hand, about 0.05 s, as the raised thigh sweeps past). Chop, Throw, Fall, GetUp and Ready were 0 to 0.6 with the previous grip and were not measured again.
Grip: deepest point of the hand in the stone 2.0 mm; palm, fingers and thumb touch it.
Rebuild: tryg.py-style sweep with fitgrip.fit (tilt 30, butt -.035, -.045, -.012), then fitbody.py BODY.glb AXE_PLAIN.glb grip_david.json combat.glb combat_david.glb; review.mjs as in README.
