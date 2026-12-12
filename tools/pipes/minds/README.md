# minds: thinking machines, signals, networks and other dimensions

Catalog categories `minds_networks` and `dimensions` (CATALOG.md). Owner thread: "Build thinking machines and
dimensions pipeline", branch `claude/project-thread-ivk3c9` (merged into `claude/project-thread-hukg42`).

Owner rules this pipeline is built on (11 Dec):
- Veyra's people invent their own AI, computing and networks in their own way. Nothing here decides what they invent:
  the World Clock's open invention engine (agole `tools/turnwater/clock/open_invention.py`) designs every device.
- An invention is never judged by resemblance to a real-world thing. It passes on two things only: it is a complete
  build that WORKS under the engines' physics and chemistry, and its materials look real (the shared gates).
- Pins, nuts and bolts: every part and every fastener is real geometry.

## Flow

    world.json (daily World Clock)            hand designs (designs/*.json)
            |  from_engine.py: engine dims -> shapes, re-lay parts so every joint touches,
            v  vessel floors, wire hanks, uses from what its physics does
    build design (DESIGN.md format)
            |  physics_gate.py: complete build + working physics, every claim recomputed
            v
    build.py (Blender): parts, fasteners, scanned materials (looks.json) -> <id>.glb (+ low_spec)
            |  build.py drills real holes and sockets (boolean) where joinery passes through, liquids pushed aside
            |  run.sh: sheen, patches, world (qa/world_rules.py: solids, rest, stable, contain), use_gate (item checklist)
            v  pod (next): field shot, material-vs-real-photo bar, colour, top, paste
    verdict.json

    tools/pipes/minds/run.sh WORLD.json|designs OUT      (BLENDER=blender or a python with bpy; PREVIEW=1)
    python3 tools/pipes/minds/tests.py                  (98 cases: every invention must pass, planted faults must fail; xfail = known hole)
    python3 tools/pipes/minds/dimensions.py --png sw.png (rules and looks of each other dimension)
    BPY_PYTHON tools/pipes/minds/dim_render.py OUT       (each dimension's light rendered at noon and sunset, colours gated)

## What the physics gate checks (physics_gate.py)

| Check | How |
|---|---|
| stuff exists | every material is in the engines' data (matter.json, open_invention.json, engine_data/extra.json with sources) |
| parts touch | signed distance fields of every shape; joined parts must touch; solid-through-solid only where joinery cuts a hole or socket (pin, bolt, rivet, peg, hinge, press, thread, wedge, mortar, fused); tied/glued/soldered/resting parts may not sink > 3 mm into each other (liquids excepted) |
| fasteners fit | pins, bolts, rivets, pegs, hinges: long enough for the stuff they pass through (+ nut), grip >= 1.5 d, do not break out of the edge; lashings are cord/thong/soft wire |
| bonds are real | solder only metal-to-metal and melting well below the parts; welds one metal to itself; glue must bind |
| one assembly | everything held by a joint or resting (touch below its centre); no floating parts |
| joints hold | load = what falls if that joint goes, x2, on Veyra's gravity (9.71 m/s2); shear of the fastener stuff |
| stands | centre of mass inside the footprint; what stands on each ground part has its centre over that contact (topple test) |
| circuits | closed loop, every conductor conducts (conductivity), every link touches or is soldered/bolted; cell EMF from electrode potentials, electrolyte resistance; current solved by the engines' circuits engine (MNA, agole PR 25, vendored in engine_data/engines); earth return needs a conducting plate in the ground |
| magnets | the circuits engine's electromagnet: B = mu0 N I / (l_iron / mu_r + gap), saturating at 1.6 T, pull B^2 A / 2 mu0 across the measured gap vs the armature's weight; iron core |
| lenses | lensmaker focal length from the glass's refractive index and the radii; image lands on the receiving part |
| gears | parallel axes, centre distance within a quarter tooth, equal tooth size, every gear on an axle; ratio |
| logic | each logical element is a physical part that can switch, and every connection is a real conductor from the source's contact spring (or an input terminal) to the element's coil; the truth table is computed with the engines' own gate table (information.py); memory (feedback) is stepped through a write/hold/erase sequence, relays moving one at a time, and must settle |
| signals | fire/light: horizon reach on Veyra's radius; struck skin or blown pipe: sound power and audible reach; sun-flash mirror: beam intensity from the sun's 0.53 deg size, seen while brighter at the eye than Venus at her brightest (1.75e-4 lux) through clean air, and above the horizon; the mirror must be polished metal and turnable |
| radio | spark station: dipole rings at 0.95 c / 2L; Paschen breakdown of the ball gap; iron-cored induction coil (rod demagnetising factor) charges the dipole's capacitance from the cell circuit's current; hammer-spring rate from its cantilever stiffness; radiated share 73 / (73 + arc + skin-effect wire) ohm; receiver coil + plate condenser must tune within 5%; pyrite (rectifies) whisker and iron-diaphragm earphone wired in; Friis reach to 1 nW (20x the best crystal set's 50 pW) and the radio horizon (4/3 R) |
| lines (span) | a strung line's parabolic sag pull H = w S^2 / 8f vs its strength x2; each guy's cord vs its share; dead-man anchors vs sliding (mu 0.5); mast vs Euler buckling x2 |
| capacities | vessel volume, float (Archimedes), cord breaking force (the engine's own law), hottest fire by fuel and enclosure (Rehder 2000, the engine's table) |
| claims | every claim recomputed within 10%; a claim nothing computes is a FAIL ("unbacked") |

## Files

- `DESIGN.md` build-design format (shared with the invention engine, which emits it at `works[].build`).
- `shapes.py` SDFs, volumes, contact; `materials.py` one material table from the engines; `engine_data/` vendored engine data (SOURCE.txt).
- `from_engine.py` engine build -> design; `physics_gate.py`; `tests.py`; `build.py`; `looks.json` stuff -> scan + real albedo; `tex2k/` extra scans.
- Hook-up wire (copper rod_path r <= 1 mm) is thread-covered (`covered`): brown in the build, insulated in the gate (touching is not a connection).
- `designs/make_fixtures.py` eleven test devices across eras (beacon, spark radio station, tally store, sun-flash heliograph, gear reckoner, electromagnet relay, wired relay adder, two-bit relay memory, two-lens light relay, earth-return wire line station, sky-cable end mast). `designs/engine_day60/` the World Clock's own inventions after 60 days (agole vcvk3p 606a06e), converted.
- `dim_tests.py` controls for dimensions.py: Earth values (walk, jump, fall, Airy wave, rain, pure-air range, blackbody colours vs colour-science) and scaling laws (g, air, sun, space dimensions, arrow, slow light); 23 checks.
- `dim_render.py` dimension light test (Cycles CPU): sky and an 18% grey card must keep the computed sky / sun+sky+bounce chromaticity within 0.03; far cards at 5/20/50 km must dim by the dimension's clean-air extinction (transmittance within 0.03); lamp falloff read back from cards must be 1/r^(n-1) within 0.1 (four_fold's 1/r^3 via the light's node tree).
- `dimensions.json`, `dimensions.py`, `DIMENSIONS.md` other dimensions.

## Status (11 Dec)

- 12 Dec 09:50 UTC: wind check (25 m/s gale, drag on every part, overturn x1.5 and slide) for things left out (span, radio, sight, messenger nets or site left_out); era II messenger-bird loft (messenger net: Pennycuick flight power -> cruise 78 km/h, fat range, 12 h day: 933 km); bores re-UV'd after boolean cuts.
- 12 Dec 15:00 UTC: era VI crystal vote board (crystal net: 3 keys, 3 iron-wire pull-ups, 9 pyrite point contacts, 6 cells, a 7000-turn relay; the gate solves all 8 rows as a circuit: 2-of-3 vote, relay on at 2.6 mA, off rows under 0.22 mA); 11 planted faults; all CPU gates PASS without weathering (weathered bake > 30 min on CPU, pod does it).
- 12 Dec 20:00 UTC: era VII ground-current station (ground net: six cells, buzzing relay, 400 m lead to a far plate, 1.2 m plates, earphone across them: 50 mA, a twin station hears it to 0.68 km in 0.01 S/m soil); dimension door rule + door gate (PRs 143-159); pod Blender gets Pillow (PR 164). tests 191.
- 12 Dec 23:10 UTC: era VI rock-knocking station (knock net: a pine beam on iron pins drops a pegged-up oak log head end-on onto a granite anvil on the bedrock; Lysmer half-space anvil, surface wave, rock Q 40, ISO 226 hearing through a clay bowl rim-down on the rock): 2.7 m/s blow, 1.9 J of waves at ~1 kHz, heard to 0.24 km; one hauler (191 N). 10 planted-fault tests. CPU gates all PASS (use_gate waits for the pod).
- 12 Dec 07:20 UTC (duet/world-clock-day90): day-90 world (101 works, 2 of them new after day 60: begu iron wire day 78, medite day 79) through the gate. Four holes closed, each with tests (128/128): grown tubes held to the size bone and reed grow (extra.json grown_max_d_m, grown_max_bore; six identical 10 cm bone pots with 3 mm walls and a 37.8 cm reed now FAIL, kept as named engine findings); a drum skin must lie on the body's rim over its mouth; from_engine no longer lays a drum skin on the ground under its body (hesu, lolige re-converted in day60 and day90); a fire's walls count as an enclosure only if heatproof, and a claimed fire in a wooden or other non-heatproof vessel fails. Minds day 90: 13 of 20 pass.
- 12 Dec (duet job 48, CPU): all 30 designs (11 hand + 19 day-60) run through physics, build, world rules, sheen, patches, albedo, audit and use. Holes closed: windings must be covered wire that fits its pitch (15 bare turn-on-turn copper coils in 6 hand designs were passing); a light from fat or wax needs a wick (the lamp was a bare wax ball); the use list now knows connect/switch/signal/look/listen/tune/climb (10 signal machines read "no way to use it at all"). Hand designs redesigned: covered coils (bast thread), lamp as a wicked candle in a bronze dish, era I beacon as a lashed log crib with a clay-daubed log deck on bare earth (no 2 t dressed granite slab, no 1.5 m fired clay dish). Pod gates (photo, colour, top, paste) still not run.

- 11 Dec 19:30 UTC: first memory: era V two-bit relay store (set/reset latches) passes stepped write/hold/erase; relay machines now carry every logic wire; all pass world rules.

- 11 Dec 17:50 UTC: after the invention thread's fire/float fix (agole PR #33), the 60-day run (vcvk3p 606a06e, 99 works) gives 19 of 19 minds builds passing physics; all build on CPU with sheen and patches passing. Dimension falloff test added (four_fold 1/r^3 PASS).

- 12 Dec 07:00 UTC: duet fault branch merged (98 tests) and its four holes closed: glue bonds carry load (and soften in the sun), hang/wall mounts name their hook and fixing, signal hill heights checked against the place, every engine part's built weight within 1.5x of the World Clock's (balls keep the engine volume, coats spread the engine mass).
- 11 Dec 17:00 UTC: World Clock 60-day run (vcvk3p 1bbd3e3, 96 works): 18 of 19 minds builds pass physics. Converter: vessel height = inside depth (floor below), contents rest on the floor, coatings wrap the host, nets become a cord bundle of their real cord length. The one fail (hapi: fire 1050 C claimed from a wood/forced set-up that the build does not have) is sent to the invention thread.

- 11 Dec 15:30 UTC: circuits engine wired into the gate; era VI wire line station (4 cells, key, sounder, earth return) passes, reaches 36 km; dimension air test (far cards dim by computed extinction) passes for all 4 distinct airs.

- 11 Dec 14:30 UTC: after the invention thread's fixes and layout fixes here (films lie flat under the rest, side and top parts settle until they touch, nets of cord become hanks, fat/oil bind thin paint coats, fire heat backed by the engine's fire table), all 17 day-40 World Clock minds inventions pass physics. New devices: era I tally store, era VI sky-cable end mast. Dimension light test passes for the 4 distinct dimension lights (noon + sunset).

- Physics gate: 28/28 broken-build cases caught; 5 hand designs pass; 40-day World Clock run: 9 of 19 signal/sound/light/wire inventions pass physics and build (the rest failed on real engine-side issues, sent to the invention thread and fixed there in agole PR #23/#24).
- CPU shared gates: sheen PASS, patches PASS on every built item. Not yet run: field shot, real-photo material bar, colour, top, paste (pod). So NOTHING here is owner-ready yet.
- Thinking machines proper (cells, relays, the people's own learned machine `open.places[].thinking_machine`) appear once a people has metals; none in the 40-day run yet beyond drawn wire.
