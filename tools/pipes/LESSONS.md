# Pipeline lessons (shared by every asset pipeline)

Read this before starting a new asset type. Add a line whenever you find something: problem, cause, fix, and the
gate that now catches it. One line each, newest at the bottom of its section. Threads: build (invent, vehicles, people),
realistic assets (props, buildings, materials, water, scatter, qa), household.

## Colour and surface
- Crafted wood came out grey-white (sledge, owner 11 Dec). Cause: props/lod.py colour-matched the real scan albedo to the item's own pale preview render. Fix: no concept colour-match for crafted/scan-built items. Gate: qa/colour_gate.py object colour vs real objects (studio shot).
- Sun-bleach tint (0.40, 0.35, 0.29) was paler than the oak itself. Fix: weathering tints may desaturate but never brighten past the base material. Gate: colour_gate.
- Deck tops read white in the forest shot (owner 11 Dec, twice). Cause: glTF default specular (Blender IOR level 0.5) mirrors the bright sky on every upward face at a low camera; a REAL scanned ladder went white the same way. Fix: dry natural materials export with low specular (crafted 0, qa/low_spec.py 0.3). Gates: colour_gate top_check (UPMASK field shot), sheen_check (glb KHR_materials_specular <= 0.4).
- 55 of 58 old game glbs had default specular. Every exporter must write low specular itself; a shot-side cap hides it only in shots, not in the game.
- Whole-image photo stats can't see the object's colour (forest dominates). Always score the subject's own pixels, and tops separately from sides.
- Image-to-3D albedo carries baked light (pale streaks); delight with care: full shading compression (G 0.55) flattened people (contrast z -2). People use G 0.8.
- Shader-only tricks (noise breakup) are lost in glTF export: bake or use vertex colour.
- UV overlap in a baked atlas shows as black specks: shift inner-shell UVs.
- White patches on pots/wood (owner 10 Dec). Causes: image-to-3D albedo glare 7-20% texels; roughness < 0.3; metallic 1.0 on stone. Fix: qa/delight.py (metal 0, ROUGH_MIN 0.45, glare recolour); some Poly Haven scans have real pale blotches that repeat when tiled (bark_brown_02, lichen_rock). Gate: qa/patches.py <= 0.5% clumped blotch.
- Low sheen must live in the glb: qa/low_spec.py (KHR specular 0.3 on dry non-metal materials) runs right after every export (assemble, lod, hut, longhouse, tent, scatter prep/cards). Gate: colour_gate --sheen.
- Quern read pale, smooth and blobby (owner 11 Dec). Fix: granite scan graded warmer, lichen only off the worn face, split faces + pitting; gate now scores centre_luma/centre_saturation/detail/centre_detail vs real (photo_ref stats).
- Upward faces of a REAL scan control (boulder) also fail top_check in forest_grove: tops take blue skylight. Judge top_check against the control before changing the asset.
- Image-to-3D props read as renders (blobby, faceted) whatever the shot: build natural things from real scans (props/assemble.py recipes: stone_ring, branch_pile, woven_basket, quern, hand_axe).
- Clay pot came out mouth-down from image-to-3D: props/hollow.py finds the open end by rays and flips/cuts. Gate: qa/use_props.py (holds water, grip, carry).

## Placement and the shot
- Objects looked pasted (owner 11 Dec, on every surface). Causes: in-focus object over DOF-blurred dome ground; no contact shadow; base sitting as a clean line; camera too low vs the HDRI's eye height. Fixes (qa/prop_shot.py): CAM_ELEV 20, in-focus ground patch, contact clumps at touching points, SINK 1 cm, soft contact AO. Gate: qa/paste_gate.py (contact, focus vs ground beside the base, grain, shade cast, base broken).
- A real-scan control must pass the same gate in the same shot first; if the control fails, the shot is wrong, not the asset.
- The added ground patch can itself read as a pale disc: grade it to the backplate's ground colour and saturation, feather it into the photo.
- dry_branches_medium_01 is a metre-plus pile, not a twig: never use it as contact cover.
- An empty frame passed the photo stats once (decal framed as subject). prop_shot now fails empty frames (PROP_SHOT_EMPTY); helpers are tagged tw_aux.
- Things built as used can float in a still photo (travois crossing held up, nobody pulling): photograph them at rest (vehicles/rest_pose.py).
- Boats: opaque water + hull outline cut from the water, camera looking into the hull; cut only when the hull holds water.
- Backplate choice moves realness more than the model: meadow_2 itself reads as a render; forest_grove lifts real-scan controls to -1..-1.7; epping_forest_01 best for buildings (roundhouse -10.8 -> -7.0).
- Backlit field shots (camera az = sun+150) read flat: keep the sun over the photographer's shoulder in the field; studio keeps its rim key.
- Real photos have more contrast than our renders (luma std 0.21 vs 0.14): camera_post S-curve (TONE 1.7) + grain; meter the frame to mean luma 0.44.
- Ground patch (prop_shot GROUND_PATCH): pick the scan by backplate (forest -> forest_leaves_02, epping -> forest_floor, meadow -> sparse_grass), 4k for things < 1.2 m, then a closed loop of small preview renders matches the patch to the photographed ground just outside it (rays skip samples hidden by the subject). Grading by HDRI-implied albedo alone gave pale or grey discs.
- Contact clumps must sit at the OUTERMOST touching points (a flat base touches everywhere underneath) and must not form a continuous line (reads as a hedge). The 1 m 'no clump in the lens' rule silently dropped every clump for small things.
- Contact AO decal: never read the shadow catcher as a touching point (its corners are the lowest vertices): the decal then spans the ground and the framing zooms out to nothing.
- Small flat things (axes, blades) are photographed from above (55 deg); ground-lying things ~20-35 deg; buildings from eye height 1.65 m with a 35 mm lens and the door open.

## Shape and physics
- Image-to-3D fills gaps and flattens lattices (waist 0.85 vs 0.30): build open structures from parts (invent/craft.py).
- Many-part objects: mass from each closed part's signed volume after merging verts; voxel sign tests read overlaps as solid (4x).
- Round runners read as steel tube; split boards on edge read as wood.
- Blender exits 0 on Python errors: check outputs exist and py_compile scripts before a pod run.
- Removed LOD nodes stay in import lists: guard with ReferenceError (prop_shot UPMASK crash, vehicles20).

## Reference photos
- Commons query decides the bar: 'ox cart'/'bullock cart' give painted spoked modern carts; 'travois' gives sepia snow plates. Check what the refs show before blaming the asset.
- Near/far ground colour ratios vary 0.3-2.7 across real photos: not usable as a gate.
- Read photo_titles in photo_ref.json BEFORE tuning to stats. 'open sea surface' gave SST anomaly maps and frozen Sea of Azov ice; 'iron age roundhouse' was 9/29 interiors. photo_ref now takes 'a | b' query unions, per-item CLIP negatives ('not') and title negatives ('not_title'); buildings drop interiors/models.
- Commons repeats one museum shot 3-4 times: dedupe at cosine 0.95; keep only on-topic photos (CLIP vs drawing/map/building/text/people captions).
- Realness z (CLIP photo vs render prompts) rewards an EMPTY backplate frame (+1..+2.5): never trust realness without the subject-in-frame check.

## Pods
- Pods die at 4 h; their disk goes with them (results needed later must be pushed or rebuilt). Never reuse a pod name or a job name (.jobs-done).
- Check queue.txt and live pods before naming a pod; merge queue.txt, never rebase.
- A pod refreshes its src only once per queue pass: jobs queued in the same pass run the OLD code. Queue a fix-dependent job after the running pass ends, and check the job log for the new code's markers.
- RunPod pod name reuse picked up another thread's old queue lines (p27). Kill duplicates at once.
- Keep the local results clone sparse (git sparse-checkout per pod); a full clone hit 53 GB.

## Water
- Open sea: opaque body colour (path tracing can't carry the sun through glass into a volume); far plane below troughs; apply the Ocean modifier at render resolution; HDRI suns are smeared, so add a sharp 0.53 deg sun lamp for glints; capillary ripple bump layer for close water. A finer 40 m grid made it worse.
- Shore: depth-mixed body (turquoise opaque past ~1.5 m, glass+volume shallower); lacy swash foam; Poly Haven dense_sand reads as pale beach sand (coast_sand_01 grey-brown). Check mid-line code comments: one swallowed the foam link.
- (build, 11 Dec) Thin-plank hulls (2 cm) leak through the voxel inside test at size/220 steps: the clinker boat read 1.7 L held and was flipped upside down. Fix: ray-cast columns for thin-shell hulls (fit_vehicle ray_columns). Also never weld end loops of a lofted shell before solidify (non-manifold, mass not counted).
- (build, 11 Dec) Oars rowing-out make the bbox 6 m wide: photograph and size a boat with oars shipped inboard.
- (build, 11 Dec) Real scans' tops lose colour under forest skylight too (boulder sat 0.12 vs sides 0.47): judge tops RELATIVE to a real-scan control in the same shot (top_control), with an absolute floor (sat ratio >= 0.2) so grey-white tops still fail.
- (build, 11 Dec) Boats on calm water: a sharp hull over smooth water and a clean waterline are normal; paste_gate surface='water' skips focus and base-edge rules.
- (build, 11 Dec) A part whose UV layer isn't named 'src' (craft.py) gets no atlas space and bakes black (sail, oar blades): always name it 'src' or use log_uv.

## 11 Dec (build thread, bicycle)
- Problem: craft roughness floor (0.65) never applied. Cause: its statements sat on a line after a `#` comment (swallowed). Fix: restored; Gate: run.sh py_compiles, but swallowed code still compiles: read diffs of one-line `;` chains.
- Problem: metal parts would bake black or lose metalness. Cause: a Metallic node bakes a black diffuse; delight.py forces metallic 0. Fix: craft bakes tw_metal as EMIT into its own map; run.sh passes METAL_OK=1 only for forms with real metal.
- Problem: scanned metal/paint scans (metal_plate, green_metal_rust) average 0.03-0.07 linear: a plain tint painted the frame black; per-channel gains (x40 blue) turned scan noise purple. Fix: forms._mat(target=mean linear albedo, contrast=) greys the scan, scales it to the target, optionally flattens its pattern.
- Problem: a bicycle bolt upright on two tyres is physically impossible and reads as placed. Fix: lean 8 deg onto a side stand; fit gate allows 2-3 contacts. Shot: prop_shot SIDE_ON=deg (spec photo.side_on) turns profile subjects (bikes, cars) to the lens as real photos show them.
- Problem: vehicles23-25 wrote no paste.json and NO verdict. Cause: a heredoc terminator written as `PY; grep ...` is not a terminator, so the rest of run.sh was fed to python as stdin (SyntaxError, swallowed by `|| true`); `bash -n` passes. Fix: terminator alone on its line. Gate: count `<<'PY'` vs `^PY$` per script before pushing (`for f in tools/pipes/*/run.sh ...`).
- Problem: fit_vehicle laid the motor car on its side. Cause: axis remap by sorted extents when width ~ height (1.68 vs 1.70). Fix: keep the build frame when the length axis already matches and height/width is within 25% of the spec's.
- Problem: sailing ship photo bar z -10 vs harbour photos. Cause: shot on the forest_grove backplate (water mirrored trees) and an orange sail (centre saturation z +3.4). Fix: spec photo.backplate (run.sh exports BACKPLATE per item; bell_park_pier = open water from a jetty) and a paler wool sail. Pick the backplate where the real thing is photographed.
- Problem: glider weighed 7.5 t. Cause: two wing panels sharing one root cap merge into an open shell (fit falls back to voxels), and a covered wing is hollow anyway. Fix: keep part caps apart; fit spec shell_kg_m2 weighs big closed covered parts by skin area (doped linen + ribs ~1.8 kg/m2). Any hollow covered thing (wings, tents, kites, boat canvas) needs shell mass, not solid volume.
- Problem: bicycle tyres silver-white in the field shot. Cause: glTF has one metallicRoughness texture; separate rough and metal images made the exporter reuse the rough map (0.65+) as metalness for everything. Fix: craft packs rough (G) + metal (B) into one image behind a Separate Color node. Gate idea: sheen/colour check should read B of the MR map on non-metal parts.
- Problem: motor car read as a toy (realness z -10, colourfulness +2.4). Cause: bright red lacquer and pale bare-wood wheels, on a mossy forest floor while real photos show cars on roads. Fix: deep maroon paint (0.05, 0.013, 0.012 linear), painted spokes, spec photo.backplate farm_road (bikes too; glider on dry_hay_field). Real painted vehicles are darker and less saturated than they look in memory: check centre saturation against refs.
- OWNER 11 Dec: every thing comes with its own real features, used its own way ("music, cup holder etc", no spelling out). Vehicles: forms.py feat(name, kind, pos, ...) declares each feature next to the geometry that makes it (horn, lamps with lenses, holders as open vessels, levers, crank, gramophone, whistle, bell, nav lights, wheel, telegraph, anchor, belts, stick); fit_vehicle checks each is really built (part at its point), works (lamp lens faces its beam; holder floor + 7 of 8 walls + empty cavity; sound cue known) and is within reach of who uses it (0.85 m from the use point). Root tw extras carry uses/features/contents for qa/use_gate.py (ITEM_CHECKLIST.md). Era-true: a 1900s car gets a wind-up gramophone, not a radio; required lists per era type in item_requirements.json (car_veteran, aircraft_early, ship_steam...).
- Problem: features placed "where they look right" failed reach (horn and cup holder on the dash, 1.3 m from the seat; ship telegraph 0.88 m). The reach check found all of them: always declare a reach_from.
- Modern car (era7_hatchback): finished surfaces need _mat(rough=, smooth=True): scan normals made car paint look corrugated and glass/alloy speckled. Glossy paint: spec spec_level 0.5 + rough_min 0.05 in craft (baked material named baked_lacquer so the sheen gate allows it). Cup holders must be recessed (boolean the console) or the holder test finds solid plastic. Body skins cut open by booleans: fit weighs skins > 4 m2 by area (shell_kg_m2), not voxels. Mirrors widen the bbox: hull_m carries the body size.
- Problem: crafted items read as 3D renders (realness z -4.3..-4.8) while a real scan passes in the same shot. Likely cause: scans carry cavity shade/grime in their albedo; crafted parts are clean tiled scans. Fix (testing, vehicles38): craft bakes AO (64 samples, 0.25 m) and multiplies it into the albedo (spec 'ao' strength, default 0.6). Watch top_check: AO darkens sides more than tops.
- Problem: a paddle and a bailer placed inside the dugout made fit read it as upside down (held 4.5 L, FLIPPED), so every feature point then missed. Objects lying in a hull confuse the water-held test: lay loose gear along a gunwale, coil ropes on decks (a trailing rope also stretched the sledge bbox 2.4 -> 3.1 m).

## Spec bbox must name the real longest axis (jet, 11 Dec)
- Problem: light jet features all "nothing built at its point", gear "no nose wheel".
- Cause: spec bbox said span (13.6) > length (13.0) but the model's length was longer; fit_vehicle sorted axes and swapped x/y, so every feature point landed off the model.
- Fix: spec bbox_m = the built model's real extents (13.7 x 13.4 x 4.0). Gate: if fit prints AXES for a hand-built form, the spec is wrong.

## Glass on a curved skin (jet, 11 Dec)
- Flat windscreen boxes either sink under a tapering nose or stick out of it. Build glass as a patch that follows the fuselage section function (skin_patch) and lift it 8 mm.

## Realness is relative to the real-scan control (11 Dec)
- Problem: plank boat -4.47 failed the absolute realness bar -4.0 while the REAL scanned ladder through the same renderer sat at -4.05.
- Fix: invent/run.sh verdict judges realness against the passing control (fail only if > 0.5 below it), as photo_ref already does for controls.
- AO baked into crafted albedo (CRAFT_AO 0.6) did not move realness (sledge -4.3/-4.8 -> -4.5/-5.1): the gap is the renderer/shot, not the texture.
- Gates passing is not enough: v38 plank boat passed every gate but its field shot has a hard black shadow wedge on the water. Always look at the sheet before showing anyone.

## A trailing comment swallowed modifier_apply again (sail ship, 11 Dec)
- Inserting a comment mid-line ("thickness = 0.02   # ..." before "; bpy.ops.object.modifier_apply") left the sail an open sheet: fit fell back to voxels (170 t). fit_vehicle FIT_DEBUG=1 now prints each open part's bounds: use it when PARTS reports open parts.

## 11 Dec midday (asset thread)
- Backplate "controls" must show the subject: 3 of 5 "sea" HDRIs we used looked at sand at the yaws tested; a real photo of anything reads real, so control realness says nothing about the subject. Look at the control views (contact sheet) before trusting them. Water-facing Poly Haven HDRIs: lake_pier (yaw 180-225), simons_town_rocks.
- A transparent-fade near field over a backplate must be one surface: solidify walls on ocean tiles stacked transparent hits and rendered a black band under the horizon.
- Blender ocean wave_scale is not physical: 1.0 at 3.5 m/s still made 0.85 m spikes; calm photos need ~0.2.
- Knife-sharp planar splits make stones read as cut boxes (quern qlab4 -4.6 / -7.6): smooth the body (bmesh smooth_vert x6) after splitting.
- Pale albedo (linear > 0.45) on stone blows out in field shots after metering on a dark forest floor: real flint cortex/quern ~0.25-0.35.
- Tiny objects (< 12 cm): contact grass clumps shrink to dark specks that read as insects; skip them.
- Shared pod etiquette: one pod for all threads, IDLE auto-remove (boot.sh), A6000 first in launch.py.

## Cars: one body loft, glass on the skin (hatchback, 11 Dec)
- A roof slab on bar pillars with flat glass boxes read as a toy. Loft the whole body (bonnet, raked screen, roof, hatch) as one section function with tumblehome above the beltline, hollow it (solidify), cut arches, and lay glass as sheets evaluated on the same surface function (+6-8 mm). Solid alloy discs read as hubcaps: dark hub well, spokes and rim lip in alloy.

## Sound (sound thread, 11 Dec; code tools/pipes/sound)
- Problem: no real-recording bar could be fetched in the cloud container. Cause: Hugging Face file downloads redirect to cas-server.xethub.hf.co / us.aws.cdn.hf.co (blocked; only the hub API answers), Commons API answered 429. Fix: refs_pod.py runs on the shared pod (FSD50K, per-clip licences, CC0/CC-BY only) and pushes small ogg copies + feature json. Any pipeline that needs HF weights or datasets: run that step on the pod.
- Problem: CLAP picked "wind indoors", kitchen-window whistles, "heavy rain", ultrasound bat recordings as refs for meadow wind / light rain / crickets. Same lesson as photo refs: read the kept titles. Fix: per-cue not_title in cues.json, CLAP prompt must beat every 'not' prompt.
- Problem: per-feature z gates failed most REAL recordings leave-one-out (control 33-55%): real recordings differ in mic, distance and place. Fix: judge the whole feature vector against the real cloud (RMS of robust z within the refs' own LOO p75, single feature hard fail only at |z| 4). Gate: control pass rate reported per cue; bar invalid below 0.6.
- Problem: loop seam check flagged gusty wind (6 dB level step) and impulsive rain. Cause: compared the seam to fixed limits; any two random seconds of gusty wind differ that much. Fix: compare the seam with the same measure at 1000 random points of the same file (p99.9 jump/flux, p95 level step).
- Problem: hum loops (fridge) dipped 1.3 dB at the wrap. Cause: equal-power crossfade assumes unrelated signals; two copies of the same hum add in phase. Fix: synth.loopify picks the fade law per 20 ms block from the measured correlation.
- Problem: soundfile segfaults writing a long Vorbis file in one call. Fix: write OGG in 4096-frame blocks.
- Problem: refs_pod died at once on the pod. Cause: transformers v5 get_text_features/get_audio_features return an output object, not a tensor; processor kwarg audios -> audio. Fix: _t() / _pa() helpers. Test API changes against the pod's library versions, not memory.
- Era-true sound: every cue carries era + items + use verbs (cues.json); vehicles' feature cues are checked by sound/cue_check.py (every cue an item declares must exist and pass).
- Problem: every one-shot built from real recordings came out 10-25 dB too quiet. Causes: (1) raw clips sat under the loudness meter's -70 LUFS absolute gate (meter returned -inf, normalise gave up); (2) while fixing it, `if not finite: return x; x = x * gain` put the gain after a return on one line (swallowed, compiles fine). Fix: pre-scale to peak 0.3 before metering; one statement per line after any return/continue. Gate: technical loudness check per file.
- Problem: our synthesised sounds pass spectrum/movement gates but CLAP says none reads as a real recording (footsteps worst; fire read as vinyl crackle, steam whistle as flute). Same as image-to-3D props: model-made reads as model-made. Fix: default route = build from real CC0/CC-BY recordings (real_build.py: single events cut at onsets, loops chained with correlation-aware crossfades), judged against a DISJOINT half of the real recordings (refs_pod keeps 2x and splits bar/build). Synthesis stays for things no one has recorded (Veyra inventions) and as fallback; pick.py keeps whichever route passes.
- One-shots can't meet a loop-style LUFS target under a -1 dBTP ceiling (sharp hits have 20+ dB crest). One-shot gate: target -6/+1 LUFS and variations within 3 dB of each other; events with crest > 24 dB (lone clicks) are dropped.
