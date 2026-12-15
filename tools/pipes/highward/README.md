# Highward sky-city and future tech (catalog `highward`, P1)

Owner thread: **Build Highward sky-city pipeline** (branch `claude/project-thread-4pjhwi`, code `tools/pipes/highward`).
Prologue "The Unmaking of Highward": a sky-city 2 km above the clouds that un-invents itself, newest things first.

## The rule: future, but real
Highward is Veyra's peak era, so nothing in it has a real photo. It still has to read as a photograph, so every item is
built from materials and engineering that exist and is judged three ways:
1. **Real-photo bar on its nearest real cousin** (spec `photo.query`): sky-tram cabin vs aerial-tram/cable-car cabins,
   glass bridge vs glass skywalks, paper glider vs paper aeroplanes. Same shot, same real-scan control, same gates as
   every other pipeline (photo, colour, top, sheen, paste, patches, use_gate).
2. **Real physics** (`physics.py`, run inside `vehicles/fit_vehicle.py`): ISA air at altitude, real steel/aluminium/glass,
   design limits (deflection <= span/360, first vertical frequency >= 3 Hz, handrail >= 1.10 m, clear width >= 2.4 m,
   headroom >= 2.10 m, payload >= people x 80 kg, balance ahead of the wing centre). With `ENGINES=<veyra-engines-1128
   tools/veyra>` the same numbers also come from the 68 engines (physics.isa/air_density, structures.beam_deflection).
3. **The one invented thing is named and bounded**: Highward lifts on vacuum cells of a Veyra *lift mineral* (strong and
   stiff enough to hold vacuum; real_basis = needs_research). Lift = air density x cell volume, nothing else, so every
   lifted thing must show enough cell volume for its mass (`hull_volume_needed_m3` in fit.json: the sky-tram's hull must
   displace ~10,700 m3 at 2,000 m).

## Items (specs/)
| id | what | status |
|---|---|---|
| hw_skytram_cabin | 9.6 m gondola, wrap-round tinted glazing, sliding doors both sides, benches, poles, screens, intercom, rope brake, lift-cell belly, roof carriage + hull coupling | fit + physics + use_gate PASS locally; pod gates hw1 |
| hw_glass_bridge | 24 m span, two 1.1 m steel box girders, laminated glass floor + balustrades, lit stainless handrail, cast-stone landings | fit + physics PASS (45 mm, 3.6 Hz) after the gate failed the 0.9 m girders; pod gates hw1 |
| hw_paper_glider | Ira's paper glider, one 80 gsm A4 sheet | fit + physics PASS; pod gates hw1 |

Next (catalog order): lift hull for the sky-tram, district island (lift-cell keel + deck), tower with un-invent states
(glass curtain wall -> steel frame -> timber -> stone), plazas, sky-skiff, Highward flat (enterable, with household's
un-invent chains: wall screen -> radio -> drum, fridge -> icebox -> clay jar, lights -> oil lamp -> dark).

## Run
    bash tools/pipes/highward/run.sh RESULTS_DIR [id ...]        # on a pipeline pod (queue: pod/queue.d/project-thread-4pjhwi.txt)
Local CPU check of build + fit (bpy 4.5 venv): `python invent/craft.py -- ITEM.json public/tex/pbr raw.glb 1 1024`, then
props/lod.py (KEEP_POSE=1) and vehicles/fit_vehicle.py with USE_JSON=raw.use.json.

## Doors, gates, hatches and lids (walk-through test, 12 Dec)
Every opening panel is a mover (`mover(..., kind='door')`, hinged or sliding) and is checked three times:
- `vehicles/door_frames.py` inside craft.py (pre-bake, every 10 mm of travel): hinge or track line on the panel, shut
  gap, no part hit; sliding panels are swept along their track (`slide`), with its own planted-fault tests in
  `vehicles/tests/test_door_frames.py`.
- `walk.py` on the crafted glb (what the game ships), per opening (panels that close edge to edge make one): the swing
  in steps of 15 mm (SWING_MM) against every solid and the other panels; shut, a person squeezing sideways (0.1 m ball,
  ENC_RAD) finds no way through; open, a body fits through (0.8 x 1.95 m person for a door or gate, 0.45 x 0.5 m
  climber for a hatch, a hand for a small lid). Places from `fit.walk`: `enclosed` (sky-tram: shut, nobody gets in;
  open, >= 60 % of the floor reached, headroom), `barrier` (dock, plaza, mast head: a walker from that use point never
  stands at a drop beyond the doors, or anywhere with `"edges": "all"`, with them shut, and reaches the board points
  with them open), `openings` (how many there must be; every openable feature must have a panel).
- `tests/test_walk.py` (+ `tests/mutate.py`): the five builds pass clean and fail with a planted fault (a leaf or lid
  taken away, a hole cut in a wall or balustrade, a panel that over-swings or over-slides, jams, or hinges the wrong way).

    python walk.py -- RAW.glb specs/ID.json OUT.json                      # bpy 4.5 python, or blender -b -P
    HW_BUILT=DIR BPY=python3.11 python3 tests/test_walk.py                # DIR holds ID_raw_1.glb + sidecars (else crafts)

| opening | build | was | now |
|---|---|---|---|
| sky-tram doors (2 pairs) | bi-parting leaves on a track rail outside the skin | belt-line trim crossed both doorways at 0.72 m; leaves 5 cm apart, 4 cm under their rail, slab steel | trim stops at the jambs; glazed leaves meet at 6 mm on rubber nosings, hang on rollers 3 mm over the rail, end stops |
| dock screen doors (2 pairs) | frameless glass on a header rail | leaves floated under the header with a 2 cm slot; screen line stopped 10 cm short of the platform ends (walk round it to the edge) | rollers on a rail, seal edges meet; line runs to end posts |
| plaza dock gate | pair of framed glass leaves | two posts with the balustrade running on behind them: no way through | gate in a straight bay, leaves swing in 90 deg, panes stop at the posts |
| mooring-mast head hatch | grating lid on an outer hinge | ladder ran into a solid deck and the turntable; cage 0.36 m deep (too tight); winch stand point inside the drum | ladder beside a 0.55 m turntable, 0.8 m cage, hatch with grab posts and guard rail, stand point moved |
| sky-skiff locker lid | carbon lid, piano hinge aft | open box | lid lifts 100 deg |

## Shared changes this pipeline made (used by everyone)
- `invent/craft.py`: materials flagged `tw_clear` (real glass) stay out of the bake and ship as real glass (KHR
  transmission, IOR 1.52) in a second material slot; a material-ID map `raw_N.matid.png` is baked beside every
  multi-material craft.
- `qa/delight.py`: `MATID=` judges white patches per material region (stainless next to dark paint is not a patch);
  real clear glass is never roughness-floored.
- `vehicles/fit_vehicle.py`: runs `highward/physics.py` for `fit.forms == "highward"`; sound cue `intercom`.
- `qa/item_requirements.json`: types skytram, footbridge, paper_glider.

Scans (Poly Haven, CC0 1.0, white-patch gate PASS): blue_metal_plate, metal_plate_02, smooth_concrete_floor,
terrazzo_tiles, concrete_panels, anti_slip_concrete, rubber_tiles (`materials.json`, `tex2k/`).

## Added 11 Dec afternoon
| item | real cousin (photo bar) | physics gate |
|---|---|---|
| hw_lift_hull | rigid airship | vacuum-cell lift at 2,000 m ISA vs hull + carried load (18,865 m3 drawn, carries the 11 t cabin, spare 1,368 kg) |
| hw_sky_skiff | eVTOL / ducted-fan aircraft | momentum-theory hover power, disk loading <= 1500 N/m2, hover >= 20 min (25.6) |
| hw_mooring_mast | airship mooring mast | hull broadside gust pull (142 kN at 25 m/s), leg stress/buckling, head sway <= H/200 (30 mm), rail, rungs every 0.3 m |

| hw_lift_cell | strapped crate / module on a cradle | one vacuum cell: lift 6.95 kg at 2,000 m vs cell 6.0 kg (16 % spare); cradle 67 kg vs a 2.5 kg pull at sea level (>= 1.5x); wall holds 79.5 kPa (needs_research) |
| hw_rope_tower | aerial tramway tower | track ropes catch the 11 t cabin at midspan if its hull fails (rope safety 9.5 >= 3.5); column measured, base stress, buckling, sway <= H/200, bolts + piles 1.5x; ring rail, rungs |

Shots: bridges and other spans set `photo.gap` (prop_shot GAP): the span is photographed between real scanned cliffs.

## Rule checks and their tests (duet/highward-rule-faults, 12 Dec)
- `hw_rules.py` (no Blender, run inside physics.py): spec coefficients must sit inside real limits (cell_share <= 0.95,
  figure of merit <= 0.8, duct gain <= 1.41, cells <= 500 Wh/kg, flex-wing CLmax <= 1.5, Oswald <= 1, CD0 >= 0.025,
  paper 35-300 gsm, footbridge crowd >= 5 kPa); anything that flies or floats is judged at >= 2,000 m; a battery
  counted for endurance must also be weighed.
- Lift mineral in physics.py: lift is judged at the heavier of built and spec mass, and on the envelope actually drawn
  (hull: its closed envelope; plaza keel: axis-ray slices), never on a formula volume the mesh does not have.
- `cross_check.py RESULTS` (run.sh runs it): the lift hull carries the cabin as built and at the same height; the dock
  platform top (measured) is level with the built cabin floor, the edge gap (measured platform edge vs the cabin's
  measured widest point at boarding height on the dock's guided line `track_y`) is 0.03-0.10 m, and screen doors and
  cabin doorways pair up both ways.
- Review fixes (12 Dec, after job 24): nothing a check judges is a typed claim any more. The escape glider's span and
  sail are measured on the build (ray grid from above) and its stall is judged on a hot day (ISA+15 C) at 2,000 m;
  the paper dart draws its nose folds as stacked layers until the drawn paper is the A4 sheet, and its balance is the
  drawn paper's centroid; the mooring mast's anchorage is computed (uplift x 1.5 vs ISO bolt tensile areas and the
  pile's pull-out) instead of skipping overturning when `anchored` was set; the dock's edge gap and boarding step are
  measured, not read from its spec. Older `tests/plant_faults.py` (11 cases) is folded into this suite.
- Tests: `tools/pipes/highward/tests/test_highward_rules.py` (part 1 no Blender; part 2 runs the fit gate on every
  built item plus planted faults: `tests/build_items.sh DIR`, then `HW_BUILDS=DIR python3 -m unittest discover -s
  tools/pipes/highward/tests -p 'test_*.py' -v`).

## Towers (12 Dec)
Highward homes are buildings, so `towers/` builds them with the buildings pipeline (branch u3aduz: plan.py, house.py,
building_gate, furnish.py with household items from branch j3sr4e). `towers.json` holds our specs in its format;
`merge.py` puts them into its buildings.json; `run.sh` clones both branches on the pod, runs its run_houses.sh, then
`tower_physics.py` weighs the BUILT model (solid volume of each drawn group x what the spec says it is made of: CLT
slabs, timber-frame walls, aluminium/glass skin), adds EN 1991 imposed load, and reports the lift-cell volume its
district island must give at 2,000 m, wind overturning/sliding at a 40 m/s gust, and bearing on the island deck.
e8_highward_tower: 8 storeys, 24 x 18 m, shop floor + 28 flats; ~900 t dead, needs ~1.75 million m3 of cells.
Tests: HW_TOWER_GLB=... BPY=/tmp/bpy45/bin/python python3 tests/test_towers.py (5 planted faults).

## District island (12 Dec)
hw_district_island: the deck a block of towers stands on (towers can't carry their own keels: ~1.75 million m3 of cells
each). 96 m deck, two e8_highward_tower pads with anchor plates, ring + cross street, trees, benches, lamps, glass
balustrade; keel = drum + paraboloid tip, ~1.1 km deep. physics.py 'districtisland': lift (keel measured by slices) vs
island + towers (towers/<id>.physics.json, the tower's own weighed result: dead + imposed) + 600 people, towers inside
the ring street, pad bearing <= deck_kpa, edge rail over the built deck. Shot: HANG with HANG_ROPE_R=0 (sky, no rope).

## District (12 Dec)
`district/compose.py` lays gated Highward items out into a whole district from `district/district.json`: district islands with their towers on the pads, sky plazas, glass bridges across 24 m gaps (landings on both decks, sliding bearings; islands hold station on each other through tension struts in the deck trusses), sky-tram lines with docks at both ends and cabins on the rope, skiffs in the air. It only places items; each keeps its own build, physics and gates. LOD0 only. `EXPORT=1` also writes the scene as a glb for the game layout.

    blender -b -P district/compose.py -- district/district.json ITEMS_DIR TOWER_GLB SKY_HDRI OUT_PREFIX [wide,bridge,tram] [SAMPLES]

The island keel is now clad: flat panels per cell bay in three batch tones with open joints, 32 frame ribs, ring girders every 60 m, two service galleries, hatches and red obstruction lights. Keel materials carry `tw_texel` 0.1 so the deck gets the atlas. Tower bases are landscaped: a granite apron, raised beds with seat kerbs, scanned shrubs and small trees.

### Keel styles (12 Dec)
One shape rule, `hw_rules.keel_r` / `keel_volume`, serves both the build and the lift physics. Spec fields: `keel_tip` (para, cone or bowl), `keel_tiers` ([[height share, radius share], ...]), `keel_lobes` with `keel_lobe_depth`, `keel_bands` (panel-row tones counted down from the deck), `keel_frame` and `keel_ring_m`. A keel can only look different by being a different, weighed envelope. Variants:
- `hw_district_island_lobed`: one tower, 820 m fluted bronze keel with a rounded end.
- `hw_district_island_tiered`: two towers, 1,500 m stepped terracotta keel with dark bands and a cone tip.

Planted faults check that a spec claiming a rounder or fuller keel than the one drawn fails the lift check.

## Photo refs: subject and 'not' captions
Each spec's `photo.not` lists look-alikes that must not count as reference photos (phone masts and pylons for the
mooring mast, hot-air balloons for the lift hull, chairlifts for the tram). invent/run.sh passes `photo.subject`,
`photo.not` and `photo.control_not` to qa/photo_ref.py's shared ref-relevance gate; read `photo_titles` and
`refs_dropped` (REF_DROP lines) in the report before tuning anything to a score.

## CPU photo pre-check (13 Dec)
`BLENDER_CMD=... BUILT=/tmp/hw/run bash tools/pipes/highward/precheck.sh OUT id ...` weathers the local CPU build, shoots the
same field/room shot the pod shoots (env from the spec's photo block) and runs the shared qa/precheck.sh (cached refs).
Queue only PASS / NO_REFS items. CLIP realness swings +-3 with framing: a pass at the bar is weak, the pod still decides.
