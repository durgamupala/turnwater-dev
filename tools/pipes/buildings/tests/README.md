# Era I buildings: walk-through tests

Owner rule (11 Dec): a person cannot walk through a wall, and a door opens before anyone passes. These tests hold every
era I building to it: the roundhouse (`hut.py`), the longhouse (`longhouse.py`), the hide tent (`tent.py`) and the rock
shelter camp (`rock_shelter.py`), each built from source with the seeds and sizes `run.sh` uses (seeds 1 to 3).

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

The rock shelter camp has its own tests (`RockShelter`): people stand up inside (`qa/usable.py` headroom) and reach every
use point, including a marked place for each camp item from `household/camp.py`; and two faults of its own must be
caught: the windbreak cut 0.45 m short of the rock where a person can stand (`unfit`), and the overhang sagging below
head height (`lowroof`). The cliff is a shell like a cliff scan, open at the back below 2 m where the hillside takes
over, so the inside of the rock mass is never counted as roofed, walled-in floor.

`OFFLINE_SCANS=1` makes `offline.py` use the real scans shipped in `public/tex/pbr` instead of flat stand-ins, for a
look preview on CPU (materials not shipped there still get stand-ins).

## Files

- `offline.py` builds a building with no network. Poly Haven lookups get flat stand-in textures; the geometry is
  exactly what the pipeline builds.
- `walk_check.py` is the independent walker: 8-way flood on a 0.03 m grid with a 0.15 m radius walker sampled at
  0.35, 0.9, 1.5 and 1.6 m, plus a frame-by-frame door sweep against every other mesh. It finds any gap 0.35 m or wider,
  at any angle.
- `mutate.py` makes the broken copies.

## Known gaps (12 Dec)

- Fixed 12 Dec (buildings thread): `qa/usable.py` now walks enclosure with a 0.2 m wide walker (env ENC_RAD, default
  0.1 m radius; the 0.35 m and 0.6 m gaps fail) and sweeps the door against every solid, not only wall/roof.
- Fixed 12 Dec: `public/models/gen` longhouse and hide_tent are now the buildings pipeline's own builds packed with
  `buildings/pack.py` (no mesh joining; it fails if any door/use node or its extras is lost), so the door test runs.
- Fixed 12 Dec: the rock shelter camp (catalog era I) has a builder, `rock_shelter.py`, in `TYPES`. `Coverage` still
  fails when a new era I builder appears without being added to `TYPES` in `test_walkthrough.py`.
- The walkers model a standing adult: a gap under a roof lower than about 1.75 m (the last stretch of the rock
  shelter's windbreak, under the low edge of the overhang) is crawl space and is not counted as a way in.
- Mutants are always made from seed 1: with `TEST_SEEDS` that leaves out 1, the parallel builds of seed 1 race. Keep 1
  in the list.

## Era II plan-built houses (`test_era2.py`, added 12 Dec, duet/era2-buildings)

Every era `II` entry in `buildings.json` (or `ERA2_IDS`) is built offline with `offline_house.py` (stub 8x8
textures, the geometry is exactly `house.py`'s) at `TEST_SEEDS` (default 1,2,3) and must pass:

| check | what it means |
|---|---|
| building gate | `qa/building_gate.py` PASS: enclosure, door swings, reach, stairs, headroom, daylight (3% for eras I-II), slots |
| world rules | `qa/world_rules.py ... building` PASS: solids, rest, stable, surfaces, enclose |
| no black squares | `qa/coincident.py` finds 0 coincident face pairs |

Planted faults on seed 1 (`mutate.py`): a 0.6 m and a 0.35 m hole in an outside wall and a missing inside door must
fail enclosure, and an over-swung door must fail the door-swing check. The 0.35 m hole used to pass: `building_gate`
now floods enclosure with a slim walker (env `ENC_RAD` 0.15 m radius on an `ENC_GRID` 0.03 m grid), like `walk_check`.
`mutate.py` now picks the outside door for `nodoor`-style faults on plan-built houses, so era I results are unchanged.

What this does not cover: furnishing with real household glbs, the photo bar, colour, paste, patches and blotch, which
need a GPU pod and Poly Haven (`run_houses.sh`).

## Rock shelter: the rock stays an open-backed shell (decided 12 Dec, buildings thread)

The cliff is built like a cliff scan: open behind, below 2 m, where the hillside takes over. The tests do not need to
know about rock. A closed rock mass would make the roofed-floor search count the inside of the rock as floor, and
teaching every walker an inside-mesh test costs time on every building to fix one type. In the world the shelter must
be set into a slope (root tw `bedded_m`, back against terrain). World placement must keep the open back
buried. If a free-standing rock ever ships, close it and tag the rock mesh `tw {"solid": true}` so walkers treat its
inside as blocked.
