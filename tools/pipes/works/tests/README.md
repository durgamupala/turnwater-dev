# Works machines: rig tests

`works/rig.py` drives a machine's moving parts together the way the real machine does and writes the motion into the
glb as named clips (`works/rig.json`). These tests build every machine and check that motion on CPU.

    python3 -m unittest tools/pipes/works/tests/test_rig_math.py -v          # seconds, no Blender
    python3 -m unittest tools/pipes/works/tests/test_rig.py -v               # builds all 10 machines (bpy)
    TEST_MACHINES=era4_water_mill,era6_steam_engine python3 -m unittest tools/pipes/works/tests/test_rig.py -v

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

Then the written clips are read back in plain Python (`test_rig.py`, no rig.py code) and checked against the laws:
lantern = ratio x wheel (water mill), stones and sails ride the post mill's body round, crosshead on the exact
slider-crank law with both rod eyes on their pins (steam engine), pump rod on the handle's eye, crane hook rising by
drum radius x turn with the fall rope's ends on the jib sheave and the hook, the well bucket down the shaft on its rope,
every clip starting at rest, every loop closing, every part moving in some clip.

Broken on purpose (`RIG_MUTATE`): the water mill's lantern turned the wrong way must jam; the steam engine's crank half a
turn out must break the rod; the pump's and bellows' travel tripled must leave their range.

## Clips per machine

| machine | clips |
|---|---|
| kick wheel | spin |
| warp loom | shed (heddle rod), roll (cloth beam) |
| wattle fence | open, close (gate) |
| well windlass | lower, raise (drum, bucket on its rope) |
| forge bellows | pump (board, leather folds as two morph targets) |
| post mill | work (sails at 12 rpm, lantern and stones), wind_round (body on its post) |
| treadwheel crane | lift, lower (wheel, two sheaves, hook on the fall rope) |
| water mill | work (wheel, lantern and stones) |
| lift pump | pump (handle, rod) |
| steam engine | run (flywheel, crosshead, connecting rod) |
