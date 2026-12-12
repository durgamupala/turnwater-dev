# Era I buildings: walk-through tests

Owner rule (11 Dec): a person cannot walk through a wall, and a door opens before anyone passes. These tests hold every
era I building to it: the roundhouse (`hut.py`), the longhouse (`longhouse.py`) and the hide tent (`tent.py`), each built
from source with the seeds and sizes `run.sh` uses (seeds 1 to 3).

    python3 -m unittest discover -s tools/pipes/buildings/tests -v        # Blender's Python module (pip install bpy==5.3.1)
    BLENDER=/workspace/blender/blender python3 -m unittest discover -s tools/pipes/buildings/tests -v   # a pod's Blender

About a minute on 4 CPU cores. CI runs it on every push or pull request that touches `buildings/` or `qa/usable.py`
(`.github/workflows/era1-buildings.yml`).

## What is checked

For each building and seed:

| test | passes when |
| --- | --- |
| one door | the building is era I, of its type, with exactly one door node that has a leaf |
| walls stop a walker | door shut: a slim walker (0.3 m wide, up to 1.75 m tall) gets inside nowhere |
| the doorway is the way in | door leaf taken away: the walker gets in (so the door is what keeps people out) |
| the door opens clear | the leaf swings shut to open, every in-between frame (15 mm steps), touching no other solid: walls, roof, posts, lintel, stones, furniture, floor |
| in once the door is open | the walker reaches at least 60% of the inside floor |
| usable gate agrees | the pipeline's own `qa/usable.py` passes enclosure, door swing and entry |

Then each type is broken on purpose (`mutate.py`): a 0.6 m and a 0.35 m gap cut through the wall, the door leaf
removed, the door swung 200 degrees. The checks must fail on every one, so a green run means something.

## Files

- `offline.py` builds a building with no network. Poly Haven lookups get flat stand-in textures; the geometry is
  exactly what the pipeline builds.
- `walk_check.py` is the independent walker: 8-way flood on a 0.03 m grid with a 0.15 m radius walker sampled at
  0.35, 0.9, 1.5 and 1.6 m, plus a frame-by-frame door sweep against every other mesh. It finds any gap 0.35 m or wider,
  at any angle.
- `mutate.py` makes the broken copies.

## Known gaps (12 Dec)

- `qa/usable.py` uses a 0.5 m wide walker on a 0.1 m grid and only sweeps the door against meshes named wall/roof.
  It passed a 0.6 m gap cut in the roundhouse and tent walls, and it missed the door leaf running 10 mm into its post.
  `walk_check.py` catches both. The tests still run `usable.py` so the two agree on real buildings.
- The packed game copies in `public/models/gen` (longhouse, hide_tent) have no door node: packing merges each LOD into
  one mesh, so in the game the door cannot open. The test reports this as a skip until the door survives packing.
- The rock shelter camp (catalog era I) has no builder yet. `Coverage` fails when a new era I builder appears without
  being added to `TYPES` in `test_walkthrough.py`.
