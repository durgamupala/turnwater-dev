# Works machines: rig tests

`works/rig.py` drives a machine's moving parts together the way the real machine does and writes the motion into the
glb as named clips (`works/rig.json`). These tests build every machine and check that motion on CPU.

    python3 -m unittest tools/pipes/works/tests/test_rig_math.py -v          # seconds, no Blender
    python3 -m unittest tools/pipes/works/tests/test_rig.py -v               # builds all 13 machines (bpy)
    TEST_MACHINES=era4_water_mill,era4_steam_engine python3 -m unittest tools/pipes/works/tests/test_rig.py -v

Environment: `BPY_PYTHON` (a python with `bpy`, default this one) or `BLENDER=/path/to/blender`; `TEST_OUT` keeps the
glbs and reports; `TEST_MACHINES` picks spec ids; `TEST_RES` bake size (256); `TEST_JOBS` machines built at once (2).

## What is checked

rig.py's gates, every step of every clip (the fastest point moves at most 2 cm between checks):

| gate | fails when |
|---|---|
| jam | a part passes into the frame or another part (contacts beyond the rest pose; journals in their bearings, ropes and the flex joints `forms.py` names are allowed) |
| pivot | a turning part has no axle or pin on its axis, or nothing carries it |
| gear | ratio is not cogs/staves, pitches differ > 15 %, or the pitch circles do not meet where they mesh |
| rod | a rigid link (steam engine connecting rod) changes length by > 2 mm |
| range | a part turns past `range_deg` or slides past its path; the pump rod's eye swings > 15 mm sideways |
| rpm | a driven part turns outside its `rpm_work` |
| loop | a looping clip does not end where it starts |
| cord | bow drill: the spindle's rim does not move with the bow (> 2 mm of thong slip) |
| twist | pump drill: a cord's free length is not its rest length + r x the turns unwound (> 2 mm) |
| track | fire plough: the shaft's tip leaves its groove (sideways, off the floor, past an end) |
| palm | hand drill: the spindle's rim does not move with the palms (> 2 mm slip), or the palms leave their run (> 1 mm) |
| socket | hand drill: the spindle's foot leaves its socket (> 1 mm sideways past its clearance, > 2 mm off the floor) |
| momentum | pump drill: at the bottom of the stroke the turning parts (1/2 I w^2, I from the built meshes) carry less than 1.5 x the energy that winds the bar back up |

Then the written clips are read back in plain Python (`test_rig.py`, no rig.py code) and checked against the laws:
lantern = ratio x wheel (water mill), stones and sails ride the post mill's body round, crosshead on the exact
slider-crank law with both rod eyes on their pins (steam engine), pump rod on the handle's eye, crane hook rising by
drum radius x turn with the fall rope's ends on the jib sheave and the hook, the well bucket down the shaft on its rope,
every clip starting at rest, every loop closing, every part moving in some clip. Era I hand machines: the bow drill's
spindle turns r x its angle = the bow's travel, over 2 turns a stroke, with the thong tied to the bow tip; the pump drill's
cords keep rest length + r x turns unwound with their ends on the bar and spindle, the bar lowest when they hang straight
and back up after the flywheel winds them the other way, the wound-cord morph full at the ends and gone at the bottom,
the flywheel carrying most of the energy; the fire plough's tip stays sideways in its groove, on its floor, inside its ends; the hand drill's two palm nodes stay on
the stalk's surface at one height, slide opposite ways by r x the spindle's angle (both ways, over 2 turns a pass), work
down the whole run without going back up, return to the top with the spindle where it began, and the spindle's foot
stays in its socket on its floor. The hand drill's fit is PASS with enough heat at the socket and 25 cm of palm run, and
the works check (`function.hand_drill`, no Blender) flags a 28 cm spindle as too short for two hands.

Broken on purpose (`RIG_MUTATE`): the water mill's lantern turned the wrong way must jam; the steam engine's crank half a
turn out must break the rod; the pump's and bellows' travel tripled must leave their range; the bow drill's thong
slipping on the spindle must fail cord; the pump drill's flywheel loose and still must fail momentum; the fire plough
driven 10 degrees off its groove must fail track; the hand drill's foot tilted out of its socket (`tip_wander`)
must fail socket.

## Clips per machine

| machine | clips |
|---|---|
| kick wheel | spin |
| wattle fence | open, close (gate) |
| well windlass | lower, raise (drum, bucket on its rope) |
| forge bellows | pump (board, leather folds as two morph targets) |
| post mill | work (sails at 12 rpm, lantern and stones), wind_round (body on its post) |
| treadwheel crane | lift, lower (wheel, two sheaves, hook on the fall rope) |
| water mill | work (wheel, lantern and stones) |
| lift pump | pump (handle, rod) |
| steam engine | run (flywheel, crosshead, connecting rod) |
| bow drill (era I) | drill (bow saws the thong's length, spindle at ~670 rpm both ways) |
| pump drill (era I) | drill (spindle 3 turns down and back, bar on its cords, flywheel, wound-cord morph) |
| fire plough (era I) | plough (shaft tip up the groove and back, ~3 strokes a second) |
| hand drill (era I) | drill (12 palm passes down the spindle, ~2.9 turns each way per pass, ~820 rpm; `palm_left`/`palm_right` hand targets; palms back to the top) |

## Works checks with planted faults (plain Python)

Every item's works check (`function.py`) runs on the values `fit_works.py` measured off its built model
(`tests/measured/<id>.json`, regenerate from a CPU fit's `fit.json` `function.measured`). The as-built values must
pass; each line of `tests/planted_faults.json` scales one measured value by 0.3 or 3 and names the words its issue must
contain, so a check that silently stops catching a fault fails the suite. The newer items (canal lock, brick kiln,
stone bridge, street lamp, press, bloomery, palisade, dynamo) have hand-written fault tests in `test_rig.py`.
