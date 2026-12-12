# Turnwater master asset catalog

Every asset Veyra and beyond needs, by category and era, with the pipeline that owns it and where it stands. `catalog.json` beside this file is the machine-readable copy; `catalog.py` validates it and filters it (`--gaps`, `--owner build`, `--era I`). Updated 2026-12-11; owners and statuses synced with `catalog.json` 2026-12-12, and every made asset is listed in `assets.json` (`assets.py`).

## Rules for every pipeline

- Read this catalog and `LESSONS.md` before starting an asset type. Make only what your category lists, and add items you find missing.
- An item counts as made only when it passes every shared gate: ITEM_CHECKLIST.md (qa/use_gate.py last); qa/photo_ref.py real-photo bar with a real control passing first; qa/colour_gate.py (colour, top_check, sheen); qa/paste_gate.py; qa/patches.py; pipeline use check; no brand names, no number 13; LESSONS.md read first.
- When an item passes, add it to its category's `passing` list in `catalog.json`, move `status` on, and run `python3 tools/pipes/catalog.py` (it fails on unknown owners, bad statuses, brand names and any count of 13).
- Era I and the prologue come first (priority 1). Later eras follow the release order in the design plan.

## Legend

- **passing**: at least one item passes every gate (use_gate PASS) and the owner has not rejected it
- **in_progress**: pipeline code exists and produces output; items still failing a gate or awaiting owner
- **started**: a pipeline thread owns it (started 11 Dec) but no gated output yet
- **no_pipeline**: nothing makes this yet
- **P1**: first release: real planet + Fall of Highward + era I ch1-4
- **P2**: era I complete (ch5-11, settlement, home, raids)
- **P3**: eras II-VIII
- **P4**: beyond era VIII

Eras: **P** Prologue: Highward, **I** The First Spark, **II** The Long Road, **III** Bronze Tide, **IV** Gearwork, **V** Bright Wire, **VI** Jetfall, **VII** Signal, **VIII** Highward Returns, **B** Beyond (Open Sky).

## Summary

| P | Category | Owner thread | Status | Gate-passed so far |
|---|---|---|---|---|
| 1 | Planet globe from orbit (`planet_globe`) | Build realistic asset pipelines | in_progress | - |
| 1 | Terrain and landforms (`terrain`) | Build realistic asset pipelines | in_progress | - |
| 1 | Ground surfaces and biomes (`ground_biomes`) | Build realistic asset pipelines | in_progress | - |
| 1 | Water: sea, shore, rivers, lakes (`water`) | Build realistic asset pipelines | in_progress | - |
| 1 | Sky, light and weather (`sky_weather`) | Build realistic asset pipelines | in_progress | - |
| 1 | Life and behaviour, people and animals (`life_behaviour`) | Build life and behaviour pipeline | in_progress | - |
| 1 | Plants, trees and crops (`plants`) | Build animals and plants pipeline (with Build realistic asset pipelines) | in_progress | - |
| 1 | Animals (`animals`) | Build animals and plants pipeline | in_progress | - |
| 1 | People bodies, faces and hair (`people`) | Build realistic people pipeline (with Build more asset pipelines (game paused)) | in_progress | - |
| 1 | Motion and animation (`motion`) | Build realistic people pipeline (with Build more asset pipelines (game paused)) | in_progress | - |
| 1 | Clothing and wearables (`clothing`) | Build clothing and wearables pipeline | in_progress | - |
| 1 | Enterable buildings and interiors (`buildings`) | Build enterable buildings pipeline (with Build realistic asset pipelines, Build household items pipeline) | in_progress | - |
| 1 | Highward sky-city and future tech (`highward`) | Build Highward sky-city pipeline | in_progress | sky-tram cabin, glass bridge, paper glider: fit + physics + use_gate PASS locally (11 Dec); photo gates on pod hw1 |
| 1 | Household items (`household`) | Build household items pipeline (with Build realistic asset pipelines) | in_progress | tv: photo bar PASS in room shot (hh run, not yet full use_gate) |
| 1 | Small props and trade goods (`small_props`) | Build realistic asset pipelines | in_progress | - |
| 1 | Tools and hand gear (`tools`) | Build electronics and tools pipeline (with Build realistic asset pipelines) | in_progress | - |
| 1 | Land vehicles (`vehicles_land`) | Build more asset pipelines (game paused) | in_progress | era1_sledge: gate PASS (vehicles13) but owner said deck top still white; fix queued |
| 1 | Open inventions from the World Clock (`inventions_open`) | Build more asset pipelines (game paused) (with Build realistic asset pipelines) | in_progress | forest_flats_roller_diri wheel pair: all gates PASS (invent5) |
| 1 | Materials library (`materials`) | Build realistic asset pipelines | in_progress | - |
| 1 | Effects: fire, smoke, dust, time powers (`effects`) | Build effects pipeline | in_progress | - |
| 1 | Sound: ambience, foley, voices (`audio`) | Build sound pipeline | in_progress | - |
| 2 | Infrastructure and settlement works (`infrastructure`) | Build infrastructure and machines pipeline | in_progress | - |
| 2 | Ruins, monuments and wonders (`ruins_wonders`) | Build enterable buildings pipeline | no_pipeline | - |
| 2 | Food and drink (`food_drink`) | Build household items pipeline | in_progress | - |
| 2 | Musical instruments (`instruments`) | Build electronics and tools pipeline (with Sound) | started | - |
| 2 | Electronics and devices (`electronics`) | Build electronics and tools pipeline (with Build household items pipeline) | started | - |
| 2 | Workshop, farm and industrial machines (`industry`) | needs a new pipeline thread | no_pipeline | - |
| 2 | Electronics and devices (`electronics`) | Build electronics and tools pipeline (with Build household items pipeline) | in_progress | - |
| 2 | Workshop, farm and industrial machines (`industry`) | Build infrastructure and machines pipeline | in_progress | - |
| 2 | Water vehicles (`vehicles_water`) | Build more asset pipelines (game paused) | in_progress | - |
| 2 | Air vehicles (`vehicles_air`) | Build more asset pipelines (game paused) | in_progress | - |
| 2 | Moons, planets, stars (`space_objects`) | Build space and planets pipeline | in_progress | - |
| 3 | Space vehicles and stations (`vehicles_space`) | Build space and planets pipeline | in_progress | - |
| 3 | Thinking machines and networks (`minds_networks`) | Build thinking machines and dimensions pipeline (with Build more asset pipelines (game paused)) | in_progress | - |
| 4 | Other dimensions (`dimensions`) | Build thinking machines and dimensions pipeline | in_progress | - |

## Gaps: categories with no pipeline

- **Highward sky-city and future tech** (P1, started 11 Dec: thread Build Highward sky-city pipeline, tools/pipes/highward, see highward/README.md): FIRST RELEASE needs the playable Fall of Highward. Nothing real-photo exists for it: needs its own bar (real architecture/engineering references + engine physics), and an un-invent sequence (newest to oldest material).
- **Effects: fire, smoke, dust, time powers** (P1, owned by Build effects pipeline, branch `claude/project-thread-5p68ll`, code `tools/pipes/effects`): Era I chapter 4 (The Spark) and the prologue depend on fire, lightning and time-power effects.
- **Sound: ambience, foley, voices** (P1, owned by Build sound pipeline, branch `claude/project-thread-3m375p`, code `tools/pipes/sound`): ITEM_CHECKLIST wants working music in cars etc.; every use verb needs a sound. No pipeline or real-recording bar yet.
- **Infrastructure and settlement works** (P2, owned by Build infrastructure and machines pipeline, branch `claude/project-thread-an5ipy`, code `tools/pipes/works`): Modular, tileable, snaps to terrain; drivable/walkable surfaces.
- **Ruins, monuments and wonders** (P2, proposed for Build enterable buildings pipeline): Aged/decayed variants of any building + one-off wonders. Proposed for buildings thread.
- **Workshop, farm and industrial machines** (P2, owned by Build infrastructure and machines pipeline, branch `claude/project-thread-an5ipy`, code `tools/pipes/works`): Moving, working machines that make things; needs engine physics (output, fuel, heat).
- **Moons, planets, stars** (P2, owned by Build space and planets pipeline since 11 Dec): Moons and stars in the sky are needed from era I (sky_weather); full bodies from era VII. Code: space/ (body_maps, gates, render_body with the real Moon as control, stars, giants).
- **Space vehicles and stations** (P3, owned by Build space and planets pipeline since 11 Dec): Physics from engines (gravity, propulsion they discovered). Code: space/rocket.py designs craft from propulsion physics as invention assemblies (invent/assembly.py).

## Owners

- `assets`: Build realistic asset pipelines, branch `claude/project-thread-hukg42`, code `tools/pipes/planet`, `tools/pipes/terrain`, `tools/pipes/scatter`, `tools/pipes/materials`, `tools/pipes/sky`, `tools/pipes/water`, `tools/pipes/props`, `tools/pipes/qa`, `tools/pipes/pod`
- `build`: Build more asset pipelines (game paused), branch `claude/project-thread-hukg42`, code `tools/pipes/vehicles`, `tools/pipes/invent`, `tools/pipes/people/rig.py`
- `household`: Build household items pipeline, branch `claude/project-thread-j3sr4e`, code `tools/pipes/household`
- `buildings`: Build enterable buildings pipeline, branch `claude/project-thread-u3aduz`, code `tools/pipes/buildings`
- `animals_plants`: Build animals and plants pipeline, branch `claude/project-thread-flb540`, code `tools/pipes/nature`
- `clothing`: Build clothing and wearables pipeline, branch `claude/project-thread-8lnc2o`, code `tools/pipes/wear`
- `electronics_tools`: Build electronics and tools pipeline, branch `claude/project-thread-0pmsp1`, code `tools/pipes/devices`
- `people`: Build realistic people pipeline, branch `claude/project-thread-gg932d`, code `tools/pipes/people`, `tools/pipes/humans`
- `NEW`: placeholder for a category that needs a new pipeline thread
- `minds`: Build thinking machines and dimensions pipeline, branch `claude/project-thread-ivk3c9`, code `tools/pipes/minds`
- `space`: Build space and planets pipeline, branch `claude/project-thread-g4lufs`, code `tools/pipes/space`
- `highward`: Build Highward sky-city pipeline, branch `claude/project-thread-4pjhwi`, code `tools/pipes/highward`
- `life`: Build life and behaviour pipeline, branch `agole claude/project-thread-vm8lds`, code `agole tools/turnwater/life`
- `sound`: Build sound pipeline, branch `claude/project-thread-3m375p`, code `tools/pipes/sound`
- `effects`: Build effects pipeline, branch `claude/project-thread-5p68ll`, code `tools/pipes/effects`
- `works`: Build infrastructure and machines pipeline, branch `claude/project-thread-an5ipy`, code `tools/pipes/works`

## World

### Planet globe from orbit (`planet_globe`)

Owner: Build realistic asset pipelines. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| P Prologue: Highward | Highward glow from orbit, sky-city lights at altitude |
| I The First Spark | whole sphere: continents, oceans, ice caps, cloud layer, terminator / dusk band, no night lights yet (stone age) |
| IV Gearwork | first faint city lights |
| VI Jetfall | planet-wide night glow, contrails, shipping lanes |
| VII Signal | orbital debris, satellites seen from orbit |

planet/ (veyra_height seed 1209, Blue Marble-matched surface, Cycles vs Earth, export to public/tex/planet). Night lights must follow World Clock settlements per era.

### Terrain and landforms (`terrain`)

Owner: Build realistic asset pipelines. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | river valley, ridges and cliffs, boulder fields, floodplain, caves and rock shelters, salt shore, reed mere, frost steppe |
| III Bronze Tide | sea cliffs and coves, volcanic islands |
| VI Jetfall | cut terrain: quarries, road cuttings, levelled city ground |
| B Beyond (Open Sky) | moon regolith and craters, sister-planet landforms with other gravity |

terrain/ (Copernicus GLO-30, priority flood). Caves, volcanoes, glaciers and cut/engineered terrain have no recipe yet.

### Ground surfaces and biomes (`ground_biomes`)

Owner: Build realistic asset pipelines. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | grass meadow, forest floor (leaves, needles), river gravel and mud, sand beach, rock and scree, snow and frost, salt crust, reed marsh, burnt ground around hearths |
| II The Long Road | ploughed fields, dirt tracks, trampled paths |
| IV Gearwork | cobbles, packed gravel roads |
| V Bright Wire | tarmac, concrete |
| VI Jetfall | painted road, pavement, kerbs, wet streets |

scatter/ (splat, scatter rules, biomes.json era1_camp), materials/; tiling + visible-cover gates. Only era1_camp biome defined.

### Water: sea, shore, rivers, lakes (`water`)

Owner: Build realistic asset pipelines. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | open sea (calm to storm), shore swash and foam, river (calm, rapids), lake, waterfall, rain puddles, ice and frozen lakes, underwater view |
| III Bronze Tide | harbour water around hulls, ship wakes |
| VI Jetfall | city canals, fountains |
| B Beyond (Open Sky) | oceans on other worlds (other colour, gravity) |

water/ (Blender Ocean FFT, SEA_BP real backplate). Owner rejected calm-sea sheet 11 Dec; ours reads CG next to real sea HDRIs (-6..-8 vs -0.2..-1).

### Sky, light and weather (`sky_weather`)

Owner: Build realistic asset pipelines. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| P Prologue: Highward | clouds below the city (Highward at altitude) |
| I The First Spark | day cycle dawn-noon-dusk-night, starfield + Veyra's moons, overcast, mist, storm front, lightning (chapter 4 The Spark), rain, snow, wind in grass and trees |
| IV Gearwork | night sky with distant town glow |
| VII Signal | aurora at high latitude, smog/haze near industry |

sky/ (Poly Haven puresky day cycle, era night skies, sun yaw). Volumetric storms, lightning, falling rain/snow and moving clouds have no pipeline; weather is driven by engines, visuals are assets.


## Living

### Life and behaviour (people and animals) (`life_behaviour`)

Owner: Build life and behaviour pipeline (with people, animals). Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I | camp daily routines from needs, body clock, light and food; moods, quarrels, friendships, grief; families, births, ageing, deaths over centuries; skills by practice (camp tinkering drives the open invention engine, discoveries credited to people); crowd walking (collision-free speed model); herds (grazing, watch, flight, fission-fusion, seasonal moves) and wolf packs |
| II | villages, markets, trade, work roles |
| IV | towns, crowds, shifts and clocks |
| VII | cities, people traffic, screens and networks in daily life |

agole claude/project-thread-vm8lds tools/turnwater/life (run.sh -> verdict.json). Checked against field data: forager sleep and time use, Gurven & Kaplan mortality, natural fertility, Weidmann crowds, Koster skill ages, red deer/horse/wolf ethology. Clips from people (cmu_motion.json) and nature (species.json extra_clips). Extra gates: life/checks.py behaviour verdict, life/anim.py clip coverage.

### Plants, trees and crops (`plants`)

Owner: Build animals and plants pipeline (with Build realistic asset pipelines). Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | broadleaf and conifer trees, shrubs, wild grasses, reeds, berries, wild grain, kelp and seaweed, fallen logs, branches, ferns, moss, nettles, flax, wild flowers and herbs |
| II The Long Road | wheat-like and root crops (Veyra's own), orchards, hedges |
| VI Jetfall | street trees, lawns, potted plants |
| B Beyond (Open Sky) | flora of other worlds |

Tree billboard cards exist in assets' scatter/cards.py; new thread takes over full plants.

### Animals (`animals`)

Owner: Build animals and plants pipeline. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | herd grazers, predators (chapter 1 needs a real predator), birds, river fish, insects (bees, flies), small mammals |
| II The Long Road | pack animals, livestock, dogs, messenger birds |
| V Bright Wire | pets in homes |
| B Beyond (Open Sky) | life on other worlds |

Must be rigged + animated, usable (ride, pack, milk, herd). Procedural beasts looked bad before (Stampede dropped).

### People bodies, faces and hair (`people`)

Owner: Build realistic people pipeline (with Build more asset pipelines (game paused)). Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| P Prologue: Highward | Highward citizens, crowds, the Walker (player), storm diver (opening fall) |
| I The First Spark | Ama, band members all ages (no fighters under 18), the Unturner, hair: loose, braided, matted |
| VI Jetfall | city crowds, workers, pilots |
| B Beyond (Open Sky) | Veyrans in suits; beings from other dimensions |

Stylised-attractive at launch, realistic later as reveal. people/ (Z-Image -> TRELLIS.2 -> rig.py 65-joint skeleton); ama c1 passes every rig gate; photo bar contrast z ~-1.9.

### Motion and animation (`motion`)

Owner: Build realistic people pipeline (with Build more asset pipelines (game paused)). Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| P Prologue: Highward | fall, catch, freeze-pose holds |
| I The First Spark | walk, run, climb, swim, carry, throw, knap stone, sit, lie, eat, drink, make fire, child and elder gaits, talk, gesture, wave, dance, chores: sweep, wash, groom, stir, crouch, jump, stretch, push, kick, punch |
| II The Long Road | ride, plough, pull cart |
| V Bright Wire | drive, cycle |
| VI Jetfall | pilot, type, use phone |

Quaternius CC0 motion.glb only; every household/vehicle use verb needs a matching motion.

### Clothing and wearables (`clothing`)

Owner: Build clothing and wearables pipeline. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| P Prologue: Highward | Highward fashion, Walker outfit |
| I The First Spark | hide tunic + leggings, fur mantle, bare feet / hide wraps, bead and shell jewellery, carry straps, belts, fur cap |
| II The Long Road | woven cloth, wool, sandals |
| III Bronze Tide | bronze armour-like gear (no gore), sailor wear, leather boots |
| IV Gearwork | tailored coats, hats |
| V Bright Wire | work clothes, helmets, goggles |
| VI Jetfall | modern wear, uniforms, pilot suits, glasses, watches, bags |
| VII Signal | smart wear |
| B Beyond (Open Sky) | pressure suits, space suits |

Long robes fail poke+stretch on one skeleton (LESSONS): garments must be built for the rig.


## Built world

### Enterable buildings and interiors (`buildings`)

Owner: Build enterable buildings pipeline (with Build realistic asset pipelines, Build household items pipeline). Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| P Prologue: Highward | Highward towers and terraces |
| I The First Spark | roundhouse, longhouse, hide tent, rock shelter camp |
| II The Long Road | farmhouse, granary, market stalls, shrine |
| III Bronze Tide | stone houses, harbour warehouse, lighthouse, temple, smithy, timber shophouse |
| IV Gearwork | town houses, printing house, clock tower, castle keep, village shop, stone farmhouse |
| V Bright Wire | factory, station, shop, garage, family house, bungalow |
| VI Jetfall | apartment block, skyscraper, airport terminal, hospital, school, office |
| VII Signal | launch site, control room, office tower, apartment tower, modern house |

buildings/ (hut, longhouse, tent from parts, usable.py walk-in + door gates). Roundhouse stuck -10.5..-11 realness. Every building enterable with rooms that host household items.

### Infrastructure and settlement works (`infrastructure`)

Owner: Build infrastructure and machines pipeline. Status: **in_progress**. Priority P2.

| Era | Items |
|---|---|
| I The First Spark | fire pit areas, drying racks, stepping stones, log bridge |
| II The Long Road | fences, palisade, wells, field walls, footbridges, docks |
| III Bronze Tide | stone bridges, harbour walls, piers, aqueducts |
| IV Gearwork | city walls, gates, cobbled streets, canals and locks, steam rail track |
| V Bright Wire | roads, street lamps, power poles and lines, rail stations, village hand pump |
| VI Jetfall | motorways, interchanges, airport runways, container port, cranes, pipelines |
| VII Signal | launch rails, antennas, cables |

Modular, tileable, snaps to terrain; drivable/walkable surfaces.

### Ruins, monuments and wonders (`ruins_wonders`)

Owner: Build enterable buildings pipeline. Status: **no_pipeline**. Priority P2.

| Era | Items |
|---|---|
| P Prologue: Highward | un-built Highward: towers reverting to scaffold, then stone |
| I The First Spark | standing stones, Highward ghost ruin in the sky (visible every era) |
| III Bronze Tide | ruins of era I-II villages, world wonder per continent |
| VI Jetfall | abandoned factories |

Aged/decayed variants of any building + one-off wonders. Proposed for buildings thread.

### Highward sky-city and future tech (`highward`)

Owner: Build Highward sky-city pipeline. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| P Prologue: Highward | floating city platforms, towers on lift roots, sky-trams, light rail through clouds, sky-skiffs, plazas, bridges between towers, Highward homes (enterable), lift-mineral engines, gliders (escape glider, Ira's paper glider) |
| VIII Highward Returns | Highward rebuilt from the player's inventions |

FIRST RELEASE needs the playable Fall of Highward. Nothing real-photo exists for it: needs its own bar (real architecture/engineering references + engine physics), and an un-invent sequence (newest to oldest material).


## Things

### Household items (`household`)

Owner: Build household items pipeline (with Build realistic asset pipelines). Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | log stool, carved bowl, carved ladle, hide bed, clay pot, woven basket, quern, stone hearth, hide rug, low table |
| II The Long Road | plank chest, loom, table, bench, straw bed, cradle, water jar, oil lamp, bread oven |
| III Bronze Tide | butter churn, spinning wheel |
| IV Gearwork | rug, washstand |
| V Bright Wire | dining chair, dining table, stove, cupboard, coat stand, wall picture, fireplace, shop counter |
| VI Jetfall | fridge freezer (stocked), electric cooker, TV, espresso machine, kitchen sink, sofa, wardrobe, washbasin, toilet, washing machine, table lamp, double and single beds, bath, shower, bathroom cabinet, wall mirror, kitchen counter, bar stool, microwave, dishwasher, armchair, coffee table, side table, TV unit, floor lamp, chest of drawers, laundry hamper, desk, office chair, shelves, filing cabinet, meeting table |

Gate-passed: tv: photo bar PASS in room shot (hh run, not yet full use_gate).

household/ make.py from parts + Poly Haven scans; room_shot; use_check; use_gate. 18 items in household.json; clay pot, basket, quern, hearth stay in assets props.json. Owner rejected the quern sheet 11 Dec.

### Food and drink (`food_drink`)

Owner: Build household items pipeline. Status: **in_progress**. Priority P2.

| Era | Items |
|---|---|
| I The First Spark | raw and roast meat, fish, berries, roots, nuts, honey, water in skins and bowls |
| II The Long Road | bread, porridge, milk, cheese, fruit, vegetables |
| IV Gearwork | market produce, preserved food |
| VI Jetfall | packaged food and drinks (original labels), cooked dishes, coffee |
| B Beyond (Open Sky) | food grown off-world |

household contents.py + labels.py make fridge contents; raw/cooking/cooked states, eat and drink states are not covered.

### Small props and trade goods (`small_props`)

Owner: Build realistic asset pipelines. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | firewood piles, hides drying, flint cores, flakes, shell and bead strings, tally sticks |
| II The Long Road | sacks, jars, barrels, trade tokens |
| III Bronze Tide | coins, nets, ropes, oars |
| IV Gearwork | books, scrolls, maps, signs |
| VI Jetfall | boxes, bins, bottles, cups |

props/ (image-to-3D + assemble.py recipes from real scans).

### Tools and hand gear (`tools`)

Owner: Build electronics and tools pipeline (with Build realistic asset pipelines). Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | hand axe, spear (hunting), digging stick, scraper, awl, fire drill, throwing stick, stone adze and whetstone, fish leister, spear-thrower and darts, sewing kit (bone needles, sinew) |
| I The First Spark | hand axe, spear (hunting), digging stick, scraper, awl, fire drill, throwing stick, fire stones (pyrite, flint) |
| II The Long Road | sickle, hoe, plough, bow (hunting) |
| III Bronze Tide | bronze knives, hammers, tongs, iron hatchet |
| IV Gearwork | saws, chisels, planes, printing tools, pocket compass |
| V Bright Wire | spanners, power drills, hand saw, screwdrivers, pliers |
| VI Jetfall | power tools, medical kit, fire extinguisher, claw hammer, tape measure |

Age 16+, no gore; weapons shown only as hunting/defence tools. hand_axe already an assets recipe. Era I adze, leister, spear-thrower and sewing kit: devices/recipes_era1_kit.py (duet/era1-tools-instruments).

### Musical instruments (`instruments`)

Owner: Build electronics and tools pipeline (with Sound). Status: **started**. Priority P2.

| Era | Items |
|---|---|
| I The First Spark | bone flute (holes placed by physics), frame drum and beater, rawhide rattle |

devices/recipes_era1_kit.py + devices/acoustics.py: flute holes placed by an air-column model to Veyra's own five-step scale, drum pitch from head tension; use_check re-measures the mesh and recomputes the notes. Sound pipeline makes their voices.

### Electronics and devices (`electronics`)

Owner: Build electronics and tools pipeline (with Build household items pipeline). Status: **in_progress**. Priority P2.

| Era | Items |
|---|---|
| P Prologue: Highward | Highward interfaces |
| IV Gearwork | mechanical reckoners, clockwork |
| V Bright Wire | radio, telephone, light bulbs, switches |
| VI Jetfall | phone, laptop, computer, screens, game console (original), cameras, flashlight |
| VII Signal | smart devices, satellite dishes |

Usable: power on/off, screens show content, sound plays (ITEM_CHECKLIST). No brands.

### Workshop, farm and industrial machines (`industry`)

Owner: Build infrastructure and machines pipeline. Status: **in_progress**. Priority P2.

| Era | Items |
|---|---|
| I The First Spark | drying racks, smoking racks |
| II The Long Road | kiln, potter's wheel, loom, mill (water/animal) |
| III Bronze Tide | forge, bellows, anvil, smelter |
| IV Gearwork | steam engine, printing press, windmill, watermill, treadwheel crane |
| V Bright Wire | generator, factory lines, oil derrick |
| VI Jetfall | tower cranes, power station, robots on lines |
| VII Signal | launch tower, reactors (their own physics) |

Moving, working machines that make things; needs engine physics (output, fuel, heat).


## Vehicles

### Land vehicles (`vehicles_land`)

Owner: Build more asset pipelines (game paused). Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | travois, sledge |
| II The Long Road | cart, pack saddle |
| IV Gearwork | coach, steam locomotive |
| V Bright Wire | bicycle, motor car, motorcycle, truck |
| VI Jetfall | hatchback, bus, train, construction vehicles |
| VII Signal | their own ground vehicles |

Gate-passed: era1_sledge: gate PASS (vehicles13) but owner said deck top still white; fix queued.

vehicles/ specs + forms.py + fit_vehicle; features gate (music, cup holders...).

### Water vehicles (`vehicles_water`)

Owner: Build more asset pipelines (game paused). Status: **in_progress**. Priority P2.

| Era | Items |
|---|---|
| P Prologue: Highward | rescue lifeboat (opening storm) |
| I The First Spark | log raft (pine), dugout |
| II The Long Road | plank boat |
| III Bronze Tide | sailing ship |
| IV Gearwork | steamer |
| VI Jetfall | cruise ship, cargo ship, speedboat |
| VII Signal | submersible |

plank boat passed photo/colour/top (vehicles24); WATERLINE shot.

### Air vehicles (`vehicles_air`)

Owner: Build more asset pipelines (game paused). Status: **in_progress**. Priority P2.

| Era | Items |
|---|---|
| P Prologue: Highward | sky-skiffs |
| I The First Spark | (glider glimpse in chapter 4 Echo) |
| IV Gearwork | balloon |
| V Bright Wire | glider, propeller plane |
| VI Jetfall | biplane, light jet, airliner, helicopter |
| VII Signal | suborbital hopper |

Era I chapter 4 needs a flyable future glider for the round-planet glimpse (priority 1).

### Space vehicles and stations (`vehicles_space`)

Owner: Build space and planets pipeline. Status: **in_progress**. Priority P3.

| Era | Items |
|---|---|
| VII Signal | their own rockets / launch-rail craft, capsules, satellites |
| VIII Highward Returns | orbital stations |
| B Beyond (Open Sky) | moon landers, interplanetary ships, dimension-door craft, moon rovers |

Physics from engines (gravity, propulsion they discovered). Code: space/rocket.py designs craft from propulsion physics as invention assemblies (invent/assembly.py).

### Open inventions from the World Clock (`inventions_open`)

Owner: Build more asset pipelines (game paused) (with Build realistic asset pipelines). Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | rollers / wheel pair, carved vessels (tub, basin), towers (log, stone, salt), whatever open_invention.py discovers: stuff + earlier things in a shape |
| II The Long Road | their own tools and devices |
| V Bright Wire | their own machines |
| VI Jetfall | the flight nobody flew (their own jet) |
| B Beyond (Open Sky) | anything with no Earth match |

Gate-passed: forest_flats_roller_diri wheel pair: all gates PASS (invent5).

invent/ (brief, craft.py forms: wheelset, carved vessel, tower). open_invention.py (agole clock) outputs any stuff+shape; craft.py only knows 3 forms, so most open inventions have no 3D path yet.

### Thinking machines and networks (`minds_networks`)

Owner: Build thinking machines and dimensions pipeline (with Build more asset pipelines (game paused)). Status: **in_progress**. Priority P3.

| Era | Items |
|---|---|
| I The First Spark | counting stones, tally knots, drum and fire signals |
| II The Long Road | messenger-bird lofts |
| IV Gearwork | mechanical reckoners, sun-flash heliograph |
| V Bright Wire | wires, relays |
| VI Jetfall | their own minds on light / crystal / living tissue, sky-cables, rock-sound carriers |
| VII Signal | planet-field networks, spark radio station |

minds/ (11 Dec): World Clock inventions (open_invention v2 works[].build) -> from_engine.py layout -> physics_gate.py (complete build + working physics: contact, fasteners fit, joint shear, topple, circuits with electrode-potential cells, electromagnet pull, lenses, gears, logic truth tables, sound/sight reach; every claim recomputed) -> build.py glb with real bolts/pins/lashings and graded scans -> sheen/patches/use_gate. 40-day run: 9 of 19 signal/sound/light/wire works pass physics; pod field shots and material photo bar not run yet. Thinking machines proper appear once a people has metals.


## Materials and effects

### Materials library (`materials`)

Owner: Build realistic asset pipelines. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| I The First Spark | wood (oak, pine, bark), stone (granite, flint, river), hide, fur, leather, clay, ash, reed, rope |
| III Bronze Tide | bronze, copper |
| IV Gearwork | iron, glass, brick |
| V Bright Wire | steel, rubber, paint |
| VI Jetfall | plastics, concrete, glass curtain walls, fabrics |
| B Beyond (Open Sky) | minerals no Earth has |

materials/ (Poly Haven 2k -> webp, roles_era1.json). Low specular, delight, patch gates. Engine-derived materials (alloys the people invent) need recolour/aging rules.

### Effects: fire, smoke, dust, time powers (`effects`)

Owner: Build effects pipeline. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| P Prologue: Highward | Freeze / Rewind / Echo looks, Unmaking dissolve (things un-invent), time-storm edge (Rift Run) |
| I The First Spark | campfire flames, embers, smoke, dust, footprints, water splash, ripples, sparks (flint), lightning strike frozen |
| IV Gearwork | steam |
| V Bright Wire | exhaust, headlights |
| VI Jetfall | jet wash, explosions (no gore), rain on glass |
| B Beyond (Open Sky) | dimension doors |

Era I chapter 4 (The Spark) and the prologue depend on fire, lightning and time-power effects.


## Space and beyond

### Moons, planets, stars (`space_objects`)

Owner: Build space and planets pipeline. Status: **in_progress**. Priority P2.

| Era | Items |
|---|---|
| I The First Spark | Veyra's moons in the night sky, starfield, galaxy band |
| VII Signal | star system map, moons up close |
| B Beyond (Open Sky) | sister planets, asteroids, rings, nebulae, the wider galaxy, giant planets and their moons |

Moons and stars in the sky are needed from era I (sky_weather); full bodies from era VII. Code: space/ (body_maps, gates, render_body with the real Moon as control, stars, giants).

### Other dimensions (`dimensions`)

Owner: Build thinking machines and dimensions pipeline. Status: **in_progress**. Priority P4.

| Era | Items |
|---|---|
| B Beyond (Open Sky) | realities with their own rules, the Unturner's home |

minds/DIMENSIONS.md + dimensions.py: each dimension = Veyra physics with constants changed (g, sun K, air, light speed, space dims, time rate, arrow); walk/jump/fall, tallest pole, waves, rain, sky/sun/sunset colour, lamp reach, Doppler, reverse processes all computed. 6 dimensions incl. the Unturner's home. Plan + rules only; no renders yet.


## Sound

### Sound: ambience, foley, voices (`audio`)

Owner: Build sound pipeline. Status: **in_progress**. Priority P1.

| Era | Items |
|---|---|
| P Prologue: Highward | Highward hum, time-power sounds |
| I The First Spark | river, wind, birds, insects, fire crackle, footsteps per ground, stone knapping, band voices (invented language), rain, thunder, sea, splashes, pouring, doors |
| II The Long Road | animals, carts, markets |
| III Bronze Tide | bells |
| IV Gearwork | ship bell, ship whistle, kettle |
| V Bright Wire | engines, radio music (original), horns, bicycle bells, klaxons |
| VI Jetfall | city bed, jets, devices |

ITEM_CHECKLIST wants working music in cars etc.; every use verb needs a sound. No pipeline or real-recording bar yet.

