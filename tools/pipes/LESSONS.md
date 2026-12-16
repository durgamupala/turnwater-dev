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
- Hearth charcoal read as black rubber lumps (Wavecairn 15 Dec). Causes: common/ash.py charcoal() was a subdivided cube with 2.5 mm noise on every vertex (soft wobbly blob, no edges) under one flat brick-cell texture; and the joined hearth is decimated to TRIS as ONE mesh, which would melt mm checks on 3-8 cm chunks. Fix: charcoal_chunk() builds blocky split-wood sections (flat-shaded, wedge or rectangle, broken corner) with V-groove checks ACROSS the grain (tilted, part or all the way round, each block between them shrunk its own way), splits along the grain, stepped broken ends mapped to an end-grain ring tile, a third half-burnt with a brown end under a charred rim; one 1024 atlas (char sides, half-burnt sides, char rings, wood rings, near-black crack walls) + a normal map from it; stone_ring budgets the stone scans before settling so LOD0 keeps the chunks. Gates: glb_audit, world_rules (rest, solids) on the hearth.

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

## Inventions: full assemblies, never compared with known objects (owner 11 Dec 12:55)
- invent/assembly.py builds fit.assembly specs (parts by shape + material, joints with real fasteners: bolt+washer+nut, pin+cotter, axle, peg, rivet, lashing, hinge, bearing, weld, glue) and checks BEFORE the bake joins everything: each part touches the build, each fastener reaches both parts and has something to pass through, all parts are one structure, moving joints sweep their range clear (flexible parts like ropes excluded). ASM_DEBUG=1 names the colliding parts.
- run.sh: inventions get no whole-object photo check; photo gate = material crops vs close-up material photos; build gate from the assembly record; theory.py writes the theory page (principle, numbers, BOM, fasteners, assembly order from the ground up).
- First test (kovaru hand lifter) caught real faults: brace bolts outside the post, crank arm hitting the braces as it turned.

## Tools + electronics (devices/, 11 Dec)
- Hinged parts must pivot on the plane they swing clear of. A 10 mm clock bezel hinged at its BACK swings into the case past 90 deg; a laptop lid hinged at the base top dips its back corner 5 mm into the base. Fix: pin on the bezel's front plane; lid axis through the lid mid-plane, raised so the closed screen clears the keys. Gate: devices/use_check sweeps every hinge, knob and slide through its range against all other parts.
- Spline-smoothed cables and plug boxes dipped below the floor, so the item's lowest point dropped 5 mm and EVERY content's rest check failed (controller 0.5 m 'gap'). Fix: clamp lying cable paths to z >= radius and lift end boxes onto the surface.
- Raw veneer scans (american_walnut_veneer) are unfinished grey wood; oiled or lacquered furniture needs a target colour (scan_mat target=).
- household/room_shot USE_STATE=on set every emitter to strength 25 with a warm colour: screens blew out. Lights now carry tw emit_strength, and a linked Emission Color (a screen picture) is kept.
- Small things on a table were framed tiny (FILL 0.42, min distance 0.3 m): room_shot now takes FILL, MIN_DIST and ELEV per item (small flat things from above).
- All recipes_*.py files exec into one namespace: a second _wood() in another file silently replaced the first (TypeError at build). Prefix helpers per file.
- Trunk bark scans at real tile size read as stripes on a 2 cm branch: twigs need fine bark (flat colour with micro detail, or the scan at ~1/8 scale).
- The comment-swallows-code bug hit again: a comment added after an opening bracket hid the rest of the call (SyntaxError at build, caught by smoke.sh py_compile + build).

## Clothing and wearables (wear thread, 11 Dec)
- Problem: garment shell turned to shards (every triangle pushed a different way). Cause: Mesh.vertices[].normal read right after bm.to_mesh() was stale. Fix: wear/make.py push() takes normals from a fresh bmesh normal_update (+ one neighbour average). Gate: look at a clay render of the shell after each stage (STAGE=shell|push) before tuning anything else.
- Problem: a material appended to a garment cut from a copy of the body mesh never showed, and the BODY went black. Cause: the copied mesh kept the body's material in slot 0 and the vertex-colour mottle node was spliced into that shared material. Fix: clear materials on every derived mesh before adding its own. Applies to any pipeline that copies a mesh to derive a new part.
- Problem: signed distance to an image-to-3D body flips sign at random (loose shells, mixed winding), so a "push points out" loop pushed them INTO the body. Fix: test against a watertight voxel envelope skinned like the body (collision proxy), never the raw generated mesh.
- Problem: garments cut from the envelope then skinned by nearest-face weight transfer still poked. Fix: cut the garment FROM the skinned proxy so each garment point carries exactly the weights of the skin under it; it then can only poke where the skin folds into itself.
- Separate what the garment can fix from what it can't: points squeezed between two body parts (enclosed by body in 7 of 8 directions), points over skin that is itself buried in the body (knee pit, armpit: body_fold, reported to the people pipeline), and points no camera around the person can see. Only the rest is a poke (gate <= 0.5% of points, any clip).
- Pushing poking points outward (more ease) made pokes WORSE on every garment tried: at armpits and knee pits the outward direction of one part points into the other. Weight blending toward the other part tore the shell (stretch x7). Both off; a better fix needs the posed separation direction.
- Poke gate passed shoes with all the toes sticking out: the smoothed envelope sat inside the toes. New COVERAGE gate: every body point in the garment's region (1.5 cm inside each hem) must have garment above it along its normal within 6 cm, at rest and in every clip (>= 98%). Footwear is cut from a convex-hull LAST of each foot, as real shoes are built on a last.
- Cloth that is an exact offset of the skin reads as body paint; regular sine folds read as a quilted tube. Use ridged anisotropic noise (creases across the limb, wandering, strongest at knees/elbows/waist) + slow lumps.
- Stretch must be judged against the skin under the garment (crouch belly skin of a clean MakeHuman body stretches 2.42): garment p99 <= 1.1 x skin p99 + 0.05, cap 2.6.
- Image-to-3D people with baked clothes can't be dressed (lumpy envelope, hair and flaps over the shoulders). Dress base-layer bodies (humans pipeline; MakeHuman bodies rig on CPU with people/rig.py SKIRT_BONES=0 GARMENT_BLEND=0.3).
- Hanging things (pouch) collide with the thigh in deep crouches whatever the weights: mark them tw.dangle (the game hangs them on a spring) and gate them on resting clips only.
- Placing things on the body by rays from far outside hits T-pose arms first (necklace beads ran along the arms): cast from the body axis outward.
- (wear, 11 Dec pm) A belt cut at pelvis+4..8 cm sat in the hip crease: every deep crouch drove the thigh through it. Put belts at the natural waist (spine_01, ~pelvis+10..14 cm) weighted to pelvis/spine only, and hang a hip pouch BEHIND the hip (yaw ~125 deg), not at the side where the walking thigh swings into it.
- (wear) The game's leg-capsule push (people/rig.py collide) is right for skirts and hems below the hip but WRONG for a waist belt: pushing radially out of a flexed thigh drives the belt into the belly. make.py applies it only for items with "leg_collide": true.
- (wear) Poke gate excuses must follow what the eye sees: cloth pinched in a crease (<= 4.5 cm from its own skin, <= 15 mm into ANOTHER body part) and points where ray parity says "outside" though the nearest face says "inside" (two body parts already overlap) are counted, not failed. Edges with a pinched/hidden end are left out of the stretch gate: the back of a bent knee had excess stretch 2.9 only in cloth nobody can see.
- (wear) A shell eased off the skin runs on a bigger radius over a bending joint, so it stretches a little more than the skin itself (mantle 2.77 vs skin 2.62): cap = 1.1 x skin, never past 3.0. Trouser hems ride up the shin when the knees tuck: per-item cover_margin (jeans 4 cm) instead of a lower coverage bar for everything.
- (wear) Garments that trace the body read as body paint (bust, belly, nipples through a hide tunic). make.py drape: down the front, cloth may come back toward the body by at most `drape` m per m (coat 0.4, tee 0.7), per 1.2 cm column, sleeves excluded, then a short outward smoothing. Use it for every loose garment in any pipeline that offsets cloth from a body.
- (wear) A smooth scan on a dome reads as a helmet, not fur. Fur = 8-10 alpha-MASK shells of one strand map (alphaCutoff rising per shell; glTF export detects Alpha -> Math LESS_THAN(c) -> 1-x), strands tapered and varied in length, colour per strand. Works for any fur, moss or shag rug.
- (wear) Rigid bag bodies ride the upper spine but their bottom must follow the lower spine (weight ramp), or a roll drives the back into them; straps that end mid-chest get pinched under the arm: end them above the armpit (or run them to the pack).
- (wear) Blender's Sheen Tint defaults to white and the glTF exporter writes it as sheenColorFactor: a "Sheen Weight 0.4" suede came out with sheenColor 1.0, a pale silvery film in any other viewer. Tint sheen with the material's own colour (make.py material()). Check every exported glb's KHR_materials_sheen.
- (wear) Gate cloth against the real skin, not a smoothed voxel envelope: MakeHuman glTF bodies are watertight once UV-seam splits are merged (remove_doubles 0.1 mm), and the envelope's filled creases made a belt read 3x deeper in the thigh.
- (wear) Cuts placed as a fraction along a bone move when the people rig changes: the 11 Dec rig rebuild (MakeHuman joints) moved spine_03 from 0.77 H to 0.66 H, so a mantle hem and pack straps silently grew 8-10 cm and failed. After any body/rig update re-run every item; prefer cuts near the joint they describe.
- (wear) Stretch 'excess' must divide by max(skin stretch, 1): skin that compresses under cloth that keeps its length (hunched shoulders) read as tearing (cape excess 2.1 at cloth stretch 1.3). Two garments on the same layer z-fight where they overlap (tunic over leggings showed in patches): anything worn over another piece needs a higher layer. Socks follow the real foot; a convex last only suits stiff shoes (sock stretch 3.9 over the toe bend).
- Problem: owner saw 'blobby shoes': one convex hull from the ankle band to the toes ran one straight slope over the instep (a wedge), and a 3 cm 'down-facing' band under it was extruded into a 2 cm wall with the upper's UVs (vertical streaks). Fix: last='skin' = the real foot skin cut at the ankle + convex hulls of the TOES only, unioned by a 4 mm voxel remesh; sole band 12 mm, its rim smoothed, walls get the sole material; moccasin details (tie thong laid on the hide surface by BVH nearest point, gathered toe seam). Gate: look at a 3-view close render of every footwear item, not only the pose sheet.
- Problem: a body-cut 'cape' hugs the chest and back and reads as a vest. Fix: kind 'cape' = a flat sector of hide (open front, neck hole) dropped by Blender cloth onto the Idle-posed body, pinned at the neck rows (tw_pin), weights from the skin under it limited to spine/clavicle/upper arm. Skinned, it tore 4.7x when the arms went up: the motion gate simulates tw_cloth parts as cloth instead. Cloth-gate traps, each found by dumping the cloth per frame: (1) a clip started in its first pose takes that skinned, stretched shape as cloth rest -> start every clip from the settled Idle drape and blend 12 frames into the clip; (2) linear blend of quaternions q and -q spins bones 360 deg and flings the cloth -> sign-align before blending; (3) changing a cloth setting does NOT free its cache: the previous clip (same frame numbers) was played back -> new cloth modifier per clip; (4) a vertex group used for pins must stay out of limit/normalise or it eats the bone weights. Coverage for a cape counts only in calm clips and within its own reach (it swings off the back in a throw, as a real one does).
- Problem: comparing a worn figure with the bare body by hit lists blamed socks for a dying body's heel in the ground: the garment adds samples to the region, so a bare contact just under the 0.3% share floor crossed it. Fix: bare-body baseline with PEN_SHARE=0, then compare depth per frame+pair.

## Inventions judged by physics, not looks (minds, 11 Dec)
- Problem: inventions have no real photo to copy and must never be judged by resemblance (owner). Fix: minds/physics_gate.py rebuilds the design as signed distance fields and checks a complete build (parts touch, every fastener fits its grip and edge distance, bonds are physically possible, one assembly, joint shear, topple) and working physics (circuits from electrode potentials, magnet pull, lensmaker focus, gear mesh, logic truth tables, sound/sight reach). Every claim is recomputed; an unbacked claim FAILS. Gate: minds/tests.py (28 broken builds must fail).
- Problem: gear wheels missing from the render, sitting inside the base. Cause: object.matrix_world is stale until the depsgraph updates, so re-pivoting a moving part right after setting its location moved its mesh by the full offset. Fix: bpy.context.view_layer.update() before reading matrix_world. Gate: look at the preview; physics gate positions and glb positions must agree.
- Problem: metal_plate (diamond tread) and metal_plate_02 (tiled plates) print their pattern on hand-worked metal. Fix: greyed rusty_metal_02 at low contrast (0.25-0.45) reads as tarnish/forge mottling; scans graded to the engines' f0_rgb.
- Problem: clear parts (glass, obsidian lens) rendered invisible. Cause: lathe-built shells inside out; transmission refracts the wrong way. Fix: recalc_face_normals on every built shell.
- Problem: an engine's first placement stacks every part at the origin: joints float, siblings pass through each other. Fix: minds/from_engine.py lays parts out by role (contents inside, head over the rim, axle through the bore, pole lashed beside, things on a shaft at its ends, then top/sides) and puts each joint at the real contact; it never resizes engine parts or fasteners.
- Problem: grid-sampled gaps under-read a 1 mm magnet gap as 0.6 mm (pull is 1/g^2: 2.8x too strong). Fix: use gap + grid error (an upper bound) wherever a small gap is a physics input.
## Space (space thread, 11 Dec)
- Problem: a moon rendered with Lambert shading reads as a grey ball (dark limb). Cause: airless regolith follows the Lommel-Seeliger / lunar-Lambert law (full moon is flat-bright to the limb). Fix: space/render_body.py multiplies albedo by 2/(cos i0 + cos e0) on the smooth sphere normal, keeping Cycles' shadows on the true relief. Gate: real Moon (NASA LRO/LOLA) through the same renderer is the photo-bar control.
- Problem: lava seas came out as one continent-sized blob, then as perfect circles. Cause: flooding by height alone joins all lowlands; flooding only inside basin discs traces the disc. Fix: flood basin floors plus a soft basin bonus, keep only regions touching a basin, bisect the level to the clock's maria share. Gate: space/gates.py maria share; look at the full-disk render, not the map.
- Problem: equirect noise pinches into a star at the poles (giants) and spikes the small moon's silhouette. Fix: low-frequency fields from 3D plane-wave noise on the sphere (body_maps.sph_noise); polar rows averaged over true ground distance (giants). Gate: gates.py poles + seam.
- Problem: commons thumbnails (thumb.wikimedia.org) are not reachable from the dev container even when the Commons API is: photo_ref only runs on the pod.
- Assemblies: a moving joint's MOVING side is part b (assembly.py walks from b). Put the frame part as a, or the whole craft "swings" into the part you meant to move.
- Engine clusters: check the swept radius of every bell round its gimbal (exit radius + (bell + chamber) sin 6 deg) before placing; fewer, bigger engines or a flared skirt when the cluster does not fit. The build check (assembly motion sweep) finds every clash.
- Problem: assembly hatch hit the uncut node wall / the berthing bolts on every swing. Fix: hinge the hatch in the module's end neck past the bolt plane, swinging into the module. Axles placed on a rod's end cap read grip 0: put the joint point inside a part. Gate: assembly sweep check.
- Problem: a giant-planet 'bands vs eddies' share was ruined by a few bright high clouds. Fix: measure on 2-98 percentile clipped luma. Rocky worlds with air need a matte (Lambert) law + a dusty shell, not the airless lunar-Lambert law.
- Problem: craft.py "made no glb" in quick local checks. Cause: piping its output into `head`/`grep | head` kills Blender with SIGPIPE right after the ASSEMBLY line. Fix: write the log to a file, then grep it.
- Real-world rules for space things: stations and satellites live in free fall, so world_rules.py has KIND 'orbital' (solids only; rest/stable do not apply). Assembly specs set fit.world_kind; invent/run.sh now runs world_rules on every crafted candidate and feeds gates['world'] to use_gate. Local: launcher, lander, rover PASS as item; station, satellite PASS as orbital.
- Problem: a small rocket 'would topple' (world_rules stable FAIL) while the big one passed. Cause: the aft skirt stopped above the bell, so it stood on its bell exit, and the capsule hatch put the centre of mass outside that small ring. Fix: the first-stage skirt always reaches the pad (rockets stand on their skirt / launch mount ring). Also: when craft.py segfaults before CRAFT_DONE, the glb is the OLD one: check CRAFT_DONE before trusting later gates.
- First pod run (space1-7, p40): the photo bar caught what the physics gates could not. Great moon: maria were a few
  round flat blobs with clean rims (flood stopped at the basin rim circle) and highlands one flat bright plate. Fix:
  warp the sea outline by fractal offsets inside the share search, calibrate the blended share, darker and varied
  mare flow units, faint ejecta halos on old craters (buried by later lava). Check: luma spread p90/p10 vs the real
  Moon through the same renderer (2.2 real vs 1.6 ours).
- Star views: a plain camera curve gives a flat band (contrast z -3). Real wide-field photos are processed: black point
  just under the sky + asinh stretch on luminance. Nearest-neighbour lookups of low-res fields turn into squares once
  stretched: sample bilinear.
- Polar rows: at 4096 a small crater at the pole left the top row varying (poles FAIL). Pull rows whose circle is
  under ~8 px to their mean. Bright ice (albedo 0.8) clips at 1: rescale after clipping until the mean holds.
- invent/theory.py read top-level 'theory' only and crashed on lathe parts (p0 + axis, no p1): designers keep theory
  in fit.assembly.theory. invent/run.sh never wrote uses/features/contents into the glb (use_gate listed every use as
  missing): it now runs qa/tw_meta.py from fit.{item_type,uses,features,contents}; tw_meta merges features.
- Orbital craft (fit.world_kind orbital) were pasted into a grass field and failed contact/light checks: paste
  surface 'air' for them. Material crops need photo.materials per class with a real scan of THAT class
  (space/finish_specs.py: paint -> propane_tank, bare metal -> galvanised duct, cloth -> ottoman); a wooden ladder
  control against 'aluminium panel' photos judges nothing.
- 12 Dec (planted-fault tests, duet): two of my one-line edits APPENDED a comment in the middle of a line, swallowing
  the code after it ('.save(...)' in stars.py, '})' in run.sh): star photos were never written and the moon photo list
  did not parse. My local check read STALE files from an earlier run. When inserting a trailing comment by replace,
  match the whole line; after a change, delete the old outputs before checking. Run space/tests (54 tests, 30 s).
- Gates that read the maker's own numbers pass whatever the maker claims: measure on the output (albedo/maria from
  the maps, giant jets from radius/mass/spin, craft tip/rollover from the built assembly's part masses and bounds).
- Seams: any field upsampled with a plain resize has its own edge at the date line; pad by wrap before resizing.
  A p99 step rule scales with crater walls: also compare the median step.

## Highward (future tech, 11 Dec)
- Problem: booleans on a hollowed (solidified) lofted cabin ate the whole body (only one nose cap survived). Fix: build the skin as one open grid with the openings left out (x stations at every opening edge, section angles solved for the band heights), then solidify; glazing = the openings' own quads set 3 cm in. Gate: look at a preview render after every form change.
- Problem: a multi-material crafted atlas (dark paint + stainless + terrazzo) failed the white-patch gate and delight repainted the stainless as "glare" (20% of texels). Cause: patches.py judges pale against the WHOLE atlas median. Fix: craft bakes a material-ID map (raw_N.matid.png), delight MATID= runs per material region (tram 0.24 -> 0.0005 patches, glare 0.45%). Every crafted car/bike/tram gets this through invent/run.sh.
- Problem: glass can't be baked (opaque dark "glass" hides cabins and glass floors). Fix: tw_clear materials stay out of the bake, ship as KHR transmission glass in a second slot; delight leaves glass roughness alone.
- Problem: a physics ray "missed" the balustrade and the glass floor. Cause: the ray ran exactly down a 12 mm panel joint (x = 0 and quarter span are joints). Fix: probe off the joints. Also: BVH ray_cast returns (loc, normal, index, dist): index is [2], not [3].
- Engineering gate earns its keep: 0.9 m girders on a 24 m glass-floor span looked fine but deflect 70 mm (> span/360) and bounce at 2.9 Hz (< 3 Hz); 1.1 m girders: 45 mm, 3.6 Hz. Future things must pass real limits, not look plausible.
- A bridge photographed standing on flat ground reads as a trough, not a bridge (field shot): spans need a gap/chasm shot (open).
- Tints lost in glTF (buildings, 11 Dec): a MULTIPLY tint node exports as baseColorFactor only when every channel <= 1; brightening tints (thatch 1.4/1.75) were DROPPED, so roundhouse + longhouse thatch shipped as the raw grey scan in every photo-bar run. Fix: buildings/tintbake.py bakes the tint into a packed copy of the sRGB image (kit.tint + hut.tint use it). Check: list the glb's image names / factors after export, never trust the Blender viewport. (props/assemble.py soften/grade already write tints into the pixels, so props are safe.)

## Layout and bounds of engine-made inventions (minds, 11 Dec 14:30 UTC)
- Problem: a 1 x 1 m film stood beside a 23 mm stone (toppled); contents set "against the side" of a sphere floated 3-22 mm off it.
  Cause: one placement rule for every size and shape. Fix: from_engine.py lays a wide thin sheet flat under the rest, then slides
  each top/side part along its axis until the SDF gap closes (double, then halve). Gate: physics_gate contact + topple.
- Problem: a hand-drawn cord (rod_path with absolute points, at = origin) counted as touching the ground and propping the mast above it.
  Cause: rod bounds mirrored about the origin and centre of mass taken at `at`. Fix: shapes.Part bounds rod_paths by their real
  points; mass centre = length-weighted segment midpoints; cords never prop what stands on them. Check any shape whose points are absolute.
- A dimension's colours can be lost in the light path, not the maths: minds/dim_render.py renders each dimension's sun and sky
  and gates sky and 18% grey card chromaticity (0.03). The game renderer must pass the same test.

## Stale code on a long pod pass (11 Dec, build thread)
- Problem: vehicles44 on p37 showed the OLD hatchback (roof slab on bar pillars) although the rebuild was pushed 36 min before the job started.
- Cause: boot.sh fetches src once per PASS of the queue; p37's pass began before the push, so every job in that pass (vehicles43-46) ran the code of the pass start.
- Fix: put reruns of changed code on a pod whose next pass starts after the push (or a fresh pod); check the job log's first lines / a known code marker before judging results.
- Also: a field shot on chapmans_drive washed dark paint to salmon pink and black tyres to white (studio shot of the same glb was right): judge colour on the studio shot too; bike/car moved to derelict_highway_midday.
- colour_gate top_check: achromatic objects (side saturation < 0.12, e.g. white jet paint) skip the saturation ratios (noise), keep the luma check.

## People (from people thread gg932d, 11 Dec)
- Real-person CONTROL now exists: HSRD-100 CC-BY scans through the people field shot pass the photo bar (realness z -2.7 to -4.4) and paste_gate; judge people relative to it, as with props. Two scans (and one hybrid) fail paste_gate because their shade is bluer than the scene's (+0.036 to +0.040): a light/shade issue in the people shot, not the asset.
- MakeHuman CC0 parametric body with plain skin reads as a render (z -6 to -7.4, 2.6-3 below control). Shape and rig are not the gap; skin texture and face are.
- Hybrid (parametric body posed onto a real scan by articulated ICP, scan colour baked into its own UVs) passes the photo bar for the elder (z -4.1 vs control -4.4) with a real face. Failure modes: bake rays too short (cage 0.03 / ray 0.06 left half the torso black), skin reference picked from an all-hair head island, scans with caps or a hand at the face, logos on scanned clothes/shoes. Fixes: cage 0.06 / ray 0.2, skin-plausible chromaticity box, fill unbaked texels from the person's own skin detail on a smooth tone, barefoot rule, pick scans by their cover sheet.
- Heat weights let the thigh reach 0.69 H, so thigh-front skin rose through the belly in a crouch (found by the wear gate). Fade thigh weight out above the hip joint (humans/param/fix_weights.py).
- Bind damage hides from stretch gates (people, 11 Dec): rigged people passed every motion gate, yet in a hand-posed hug the hands sat at face height. Cause: stretch gates compare posed mesh vs BIND mesh, so a damaged bind passes; people/rig.py baked arms with an assumed shoulder height and side-plane-only bend, leaving the hand mesh 20 cm off the wrist bone. Fix: when the source has its own artist rig (MakeHuman game_engine: same joint names as the game skeleton), use its joints and weights (humans/param/mh_rig.py). Gate: in bind pose, distance from each limb's mesh centroid to its bone segment, and arm reach must match the measured fingertips.
- Motion: CMU BVH retarget maps by rest-direction alignment; drop the hands (CMU hand bones flip the palms). Judge foot slide only on frames where both ends are planted, and put the in-place travel back before measuring. Foot lock with two-bone IK took walk slide from 0.115 to 0.03 m/s.
## Sound (sound thread, 11 Dec; code tools/pipes/sound)
- Problem: no real-recording bar could be fetched in the cloud container. Cause: Hugging Face file downloads redirect to cas-server.xethub.hf.co / us.aws.cdn.hf.co (blocked; only the hub API answers), Commons API answered 429. Fix: refs_pod.py runs on the shared pod (FSD50K, per-clip licences, CC0/CC-BY only) and pushes small ogg copies + feature json. Any pipeline that needs HF weights or datasets: run that step on the pod.
- Problem: CLAP picked "wind indoors", kitchen-window whistles, "heavy rain", ultrasound bat recordings as refs for meadow wind / light rain / crickets. Same lesson as photo refs: read the kept titles. Fix: per-cue not_title in cues.json, CLAP prompt must beat every 'not' prompt.
- Problem: per-feature z gates failed most REAL recordings leave-one-out (control 33-55%): real recordings differ in mic, distance and place. Fix: judge the whole feature vector against the real cloud (RMS of robust z within the refs' own LOO p80, single feature hard fail only at |z| 4; first tried p75). Gate: control pass rate reported per cue; bar invalid below 0.5 (needs 4+ refs; 0.6 rejected valid bars with 8-12 refs).
- Problem: loop seam check flagged gusty wind (6 dB level step) and impulsive rain. Cause: compared the seam to fixed limits; any two random seconds of gusty wind differ that much. Fix: compare the seam with the same measure at 1000 random points of the same file (p99.9 jump/flux, p95 level step).
- Problem: hum loops (fridge) dipped 1.3 dB at the wrap. Cause: equal-power crossfade assumes unrelated signals; two copies of the same hum add in phase. Fix: synth.loopify picks the fade law per 20 ms block from the measured correlation.
- Problem: soundfile segfaults writing a long Vorbis file in one call. Fix: write OGG in 4096-frame blocks.
- Problem: refs_pod died at once on the pod. Cause: transformers v5 get_text_features/get_audio_features return an output object, not a tensor; processor kwarg audios -> audio. Fix: _t() / _pa() helpers. Test API changes against the pod's library versions, not memory.
- Era-true sound: every cue carries era + items + use verbs (cues.json); vehicles' feature cues are checked by sound/cue_check.py (every cue an item declares must exist and pass).
- Problem: every one-shot built from real recordings came out 10-25 dB too quiet. Causes: (1) raw clips sat under the loudness meter's -70 LUFS absolute gate (meter returned -inf, normalise gave up); (2) while fixing it, `if not finite: return x; x = x * gain` put the gain after a return on one line (swallowed, compiles fine). Fix: pre-scale to peak 0.3 before metering; one statement per line after any return/continue. Gate: technical loudness check per file.
- Problem: our synthesised sounds pass spectrum/movement gates but CLAP says none reads as a real recording (footsteps worst; fire read as vinyl crackle, steam whistle as flute). Same as image-to-3D props: model-made reads as model-made. Fix: default route = build from real CC0/CC-BY recordings (real_build.py: single events cut at onsets, loops chained with correlation-aware crossfades), judged against a DISJOINT half of the real recordings (refs_pod keeps 2x and splits bar/build). Synthesis stays for things no one has recorded (Veyra inventions) and as fallback; pick.py keeps whichever route passes.
- One-shots can't meet a loop-style LUFS target under a -1 dBTP ceiling (sharp hits have 20+ dB crest). One-shot gate: target -6/+1 LUFS and variations within 3 dB of each other; events with crest > 24 dB (lone clicks) are dropped.
- Problem: the sound round hung a shared pod for 20+ minutes (and refs on long Commons files crawled). Cause: np.convolve with a 1 s box (48000 taps) over 30-60 s clips is direct O(n*w), ~1e10 operations per clip. Fix: scipy.ndimage.uniform_filter1d or reshape-and-sum for moving energy. Grep new code for np.convolve with long kernels before a pod run.
- Problem: sounds passed every gate but the sheet showed faults: a wood step carried the attack of the NEXT step at its end, snow steps were cut to 0.15 s (a crunch has many small onsets), steps started 0.2-0.28 s before the hit (late against the foot landing), and a chained bird loop changed background colour mid-loop. Fix: real_build merges onsets closer than 0.28 s for steps, ends 20 ms before the next onset with a 25-80 ms fade, starts 15 ms before the main hit, and EQ-matches every loop clip to the clips' median spectrum. Gates passing is not enough: look at the sheet (same lesson as the visual pipelines).
- Footsteps are judged as walks (variations in a walking rhythm over a faint floor): real refs are walks, and CLAP called a lone cut step a gunshot.
- Problem: one-shot steps passed every gate but were sliced off: 60 ms before the end they were still only 10-20 dB under their peak, then a 30 ms raised-cosine fade dropped them to silence (sounds chopped). Cause: events ended at the next onset or the window, not where the sound died; a cosine fade spends its last 40 dB in ~20 ms. Fix: end each event where it falls 35 dB under its peak or back to the recording's own floor (capped at -20 dB), drop events still sounding when forced to end or holding a second equal hit, and let the rest die on an exponential tail (dB falls in a straight line). Gate: impacts must take 60 ms or more to fall from -15 to -60 dB.
- Chained loops (several recordings crossfaded) flip pass/fail with small changes (round9 lost wind, crickets, fire). A third route loops ONE whole recording on itself; pick.py keeps the best passing route per cue.
- Problem: real-recording control below 50% (bar not valid) for ship bell, fridge hum, stone steps. Cause: refs picked by class + CLAP were off-topic (school/train bells, microwave and fridge-door clips, wood/carpet walks under a generic 'footsteps' class). Fix: cue.need_title = the title/tags must name the thing; widen not_title. A bar built from the wrong thing judges nothing: read the ref titles before trusting a control score.
- Problem: music (78 rpm, radio) never got a real bar. Cause: every Commons download in the refs job failed and was logged as 'skip <id>' with an EMPTY message (audioread's NoBackendError has no text; error pages/429s and over-long file names). Fix: retry with backoff, check the reply is audio, hashed short cache names, log type(e).__name__ + message. Count skips in every job log: 367 silent skips looked like 'no recordings exist'.
- Planted faults (sound, 12 Dec): no gate caught a mid-file dropout or a lone digital click. Added: loops fail a 5 ms hole > 50 dB under both neighbours (real loops measured <= 35); a click is judged against the cue's OWN real recordings (spike over the louder 10 ms side; real fire/rain crackle reach ~70x, so a fixed number either misses clicks in calm loops or fails every fire). tests.py plants both faults and the real-like look-alikes (cricket pauses, crackle) that must pass. Envelope-ripple and folded-block tests could NOT separate per-block filter artefacts from real sounds: catch those with the sheet + grep, not a gate.
- Problem (sound, 12 Dec): a 75-min pod round never ran for 16 h: 3-6 h pods spend hours on other branches' long jobs and each new pod had to rebuild references (65 min) from scratch. Fix: cache what a job builds under /workspace/results (pushed every 5 min, small formats: Vorbis not flac, npz not npy) keyed on a hash of its inputs; restore from /workspace/out at start. Ask for a tagged line right after setup when a round is overdue. Save it PER UNIT as it finishes, not at the end of the job: on 12 Dec two pods each stopped half-way through refs (1.5 h, ~25 of 64 cues) and the end-of-job cache saved nothing. refs_pod.py now saves and reuses each cue (stamp = hash of that cue's entry), so the next pod only does what is left and editing one cue re-runs only it.

- Problem: the spear-throw's distance filter drew thin vertical lines every 43 ms on the sheet. Cause: a time-varying low-pass done as lp() per 2048-sample block restarts the filter state at every block edge (a click per block). Fix: blend a few fixed low-passes run over the whole signal, weights from the control curve. Gate: look at the sheet; grep for per-block filter calls (sound/synth.py pour_water had the same per-1024-block filter; fixed 12 Dec with the same band blend). (era I sounds, 12 Dec)
- Instrument cues take their pitch from the instrument's design (devices/acoustics.py: bone flute notes, frame drum f01), copied into cues.json `tuning`; tests.py checks synth.py and the cue agree and that the flute phrase lands within 30 cents of those notes. One source of truth per number (life lesson).
## Life and behaviour (life thread, 11 Dec; code agole claude/project-thread-vm8lds tools/turnwater/life)
- Problem: people in poor places did childcare all day while their family starved. Cause: food-getting urgency was scaled by the place's yield, so low yield meant low urgency. Fix: urgency from hunger and stores only; yield only picks which way of getting food. Gate: per-camp time use + 'starving beside food'.
- Problem: everyone woke at the same minute. Cause: one dawn rule for all. Fix: wake time shifted by each person's body clock (chronotype). Gate: look at one day of individual timelines (camp_day.png), not only averages.
- Problem: a hungry person 'ate' for hours at night with no food. Cause: a consuming activity whose source was empty never ended. Fix: every consuming activity ends when its source is empty. Gate: idle/dithering checks + the day chart.
- Problem: sleep that began after midnight read as -17 h after sunset. Fix: count from the previous evening's sunset; any clock-time statistic near midnight needs this.
- Problem: averages passed while the day chart showed nonsense. Always look at real individual timelines before trusting a time-use table (the life version of 'look at the sheet').
- Problem: food returns invented in the life sim disagreed with the invention engine. Fix: tie them to the engine's own food sum (one source of truth per number).

### Spans over a drop are shot standing on a flat patch (highward, 11 Dec)
- Problem: the glass footbridge was photographed on the default ground patch: it read as a trough lying on the ground.
- Cause: prop_shot assumes every subject rests on ground under its whole footprint.
- Fix: spec `photo.gap: "f0:f1"` -> run.sh exports GAP; prop_shot hides the catcher, drops the patch/decal/cover, and puts a real scanned cliff (Poly Haven `GAP_CLIFF`, default namaqualand_cliff_02) under each landing, face turned partly to the lens (an open scan shell is invisible from behind), its rock under the landing footprint at the landing's base. Displaced boxes with a rock texture read as orange clay blocks: use a real scan.
- Gotchas: glTF imports come in QUATERNION rotation mode (setting rotation_euler does nothing); Poly Haven scans hang under a scaled root (parent_clear keep-transform before measuring); prop_shot's SIDE_ON turns the subject after `dims`/`lo` were measured, so measure the subject again (own principal axis) before placing anything relative to it.
- Gate: paste_gate surface `span` judges contact/focus/base edge only at the landings (outer 14% of the width each side); run.sh passes it when photo.gap is set.

### Scanned plants baked into a craft atlas lose their alpha (highward, 11 Dec)
- Problem: planters needed real plants; craft.py bakes every part into one opaque atlas, so alpha leaf cards would bake as solid cards.
- Fix: craft.py KEEP: parts whose materials all carry `tw_keep` stay out of the bake with their own scan materials + UVs (renamed 'bake') and are joined back after it (like tw_clear glass). highward/forms.py `plant(glb, pos, height)` imports LOD0 of an assets/scatter_bl scan and flags it.
- Gotcha: a second import of the same glb names objects `..._LOD0.001`: match LOD0 with a regex, not endswith.

## Rig bind can be wrong while every motion gate passes (11 Dec, humans thread finding, rig.py gate by build thread)
- Problem: on MakeHuman bodies rig.py put the hand mesh 20-27 cm off the wrist bone and gave the whole hand to thumb_03, yet stretch/poke/collapse passed.
- Cause: shoulder taken from the Quaternius reference height and arm bends undone only in the side plane; the motion gates measure stretch against the bind mesh, so a bad bind is invisible to them.
- Gate: rig.py 'hand_bind' — centroid of the hand+finger verts within 0.06 m x k of the hand bone line, and no single joint owning > 85% of them. people_man (MakeHuman) 0.275 m / 97% thumb_03 -> FIX; ama (image-to-3D) 0.041 m / 13% -> PASS.

## Clean CG reads as a render (11 Dec, build thread)
- Problem: crafted vehicles score realness z -6..-10 against a real-scan control at -2.1 on the same backplate.
- Cause (partly): every surface is showroom-clean; real used machines carry road dust low down, blotches and crevice grime.
- Fix: craft.py GRIME pass (vehicles default 0.7, spec 'grime', 'grime_h', 'grime_colour'): one EMIT bake of world height band + object-space noise + pointiness, mixed into the baked albedo as dry dust (linear), roughness raised where dusty. Needs the pod photo bar to confirm the realness gain.

## Top/side luma ratio is shape-sensitive (11 Dec, build thread)
- Problem: every era I vehicle failed COLOUR_TOP "tops brighter vs sides than a real scan (x1.7-2.8 vs x1.1)".
- Cause: reproduced locally (forest_grove field shot + wooden_ladder control, both UPMASK): dugout tops 0.40 luma sat 0.44 vs ladder tops 0.75 sat 0.10 — our tops are LESS washed than the real scan's; the ratio was high only because a dugout's long sides face away from a low sun.
- Fix: qa/colour_gate.py top_check flags the luma ratio only when the tops are also brighter than the control's tops in the same light (TOP_ABS_X). Saturation checks unchanged.
- Local field shots work: BACKPLATE=<polyhaven id> UPMASK=1 prop_shot.py (~1 min CPU at 480 px), control via invent/polyhaven.py + invent/ctl.py.
- Silent build failure judged the OLD model (props, 11 Dec): an edit appended `; lich = grade(...)` inside a trailing comment, assemble.py crashed with NameError, and run.sh's `blender | grep | cut || echo FAIL` never fires (the pipe's status is cut's). The copied era1v5 quern was then photo-gated twice (qlab7/8), wasting two pod runs. Fix: run.sh deletes final/<id> before building, logs each build, and checks for ASSEMBLE_DONE explicitly. Rule: never test a pipeline's success through `| grep`; never put code after a `#` on a line you edit; run the recipe once on CPU before queueing it.

## Real-world rules: every pipeline (owner 11 Dec 17:30 "hands inside thighs", "a person cannot walk through a wall or any solid")
- Shared runner qa/world_rules.py (Blender): `blender -b -P qa/world_rules.py -- OUT.json FILE.glb item|container|figure|building [--motion M.glb]`. Rules: solids (qa/penetrate.py: nothing inside anything in ANY pose/motion frame, ground included), rest (lowest point 0-1 cm above ground, sunk <= 2 cm; bedded stones declare it), stable (centre of mass over the footprint, tip angle >= 4 deg), enclose (buildings: qa/usable.py walls stop a 0.3 m walker, door opens before entry, 1.75 m walk-in), contain (qa/use_props.py container). Verdict FAIL on any rule. Meshopt game files are unpacked automatically (qa/unpack.mjs, gltf-transform in /tmp/gt or set UNPACK).
- penetrate.py: a skinned character = ONE body (modular outfit pieces overlap at seams by design) tested region against region by dominant bone (hand/forearm/upperarm/thigh/calf/head/torso; joint neighbours skipped); separate objects against each other; eyes/teeth (in sockets) and hair skipped. Inside test = 6-ray parity majority, depth > 1 cm, share > 0.3%. Checked both ways before trusting it: a hand moved into the thigh FAILS (38% at 38 mm); quern/pot/fire stones/roundhouse PASS.
- Blender 4.4+ slotted actions: assigning an action without action_slot plays NOTHING (every frame = rest pose, every motion gate passes silently). Set ad.action_slot = ad.action_suitable_slots[0]. First run on the game cast found: ama Idle_FoldArms_Loop puts hands and forearms 3-4 cm through the other arm and the torso; LayToIdle sinks the body into the ground.
- Rigged glbs carry a stray Icosphere helper (2 m, centred at origin): figure checks skip meshes < 200 verts or every figure 'sinks 1 m'.
- Worn clothes (wear thread, 11 Dec): penetrate.py only keeps the worst 60 hits, so a garment-vs-bare-body comparison was noise. PEN_ALL=1 adds 'hits_all' (every hit). Wear run.sh runs the BARE body once, then blames a garment only for hits it ADDS (same clip + region pair), pair hits always count, and rest/stable fail only when the garment makes them worse. A limb pressed on a clothed limb or the ground sinks into the cloth stack the gate counts as solid: added self/ground hits no deeper than 1 cm + 2 x (ease + layer gaps + shell + fur pile), capped 4 cm (+fur), are soft contact. Footwear: the worn figure must stand on its soles; lift = max(declared sole+heel, how far worn soles reach below bare skin in Idle) -> tw.lift_m (game raises the root), else every shoe 'sinks' 2-3 cm.

### Real-world rules on crafted vehicles/structures (highward, 11 Dec)
- Found: a dart lying on its keel, a flex wing level on its base bar, skids curving up to one low point, and an airship whose ventral fin reached below its leg pads all touch the ground at a point or line: they would topple or roll. Fix in the form: pose things as they really rest (dart on tail crease + wing tip + nose crease; hang glider nose-down on base bar; flat skid runs; legs long enough to clear the lowest fin). Contacts must land within world_rules' 1 cm band after lod/fit regrounding: aim 1 cm into the support, not 1-3 cm above it.
- Things that float by a checked cause (vacuum-cell lift) carry tw.held_by='buoyancy' + held_by_checked (fit_vehicle sets it when physics says how=floats_in_air with spare lift); world_rules turns rest/stable into NOTE for them only.
- invent/run.sh now runs qa/world_rules.py per candidate (fit/world.json) and passes gates['world'] to use_gate.
## Inventions under the real-world rules (minds, 11 Dec 18:30 UTC)
- Problem: the physics gate allowed any joined parts to overlap, so bolts, axles and pressed cores sat INSIDE solid meshes (no hole) and tripod legs sank 25 mm into the head they are tied to; world_rules solids caught the legs (meshes over 200 verts) but would miss small bolts by luck of vertex count.
  Fix: physics_gate allows overlap only for joinery that cuts (pin/bolt/rivet/peg/hinge/press/thread/wedge/mortar/fused); tied/glued/soldered/resting parts may sink at most 3 mm. build.py boolean-drills every fastener's bore and every socket (smaller part cut out of the larger) and pushes liquids aside. Rod ends are rounded like the gate's capsule (flat ends floated 16 mm).
- CPU runs of world_rules without a Blender install: minds/bpy_blender.sh gives the `blender -b -P script --` command line on a pip bpy python (BLENDER_CMD=that script, BPY_PYTHON=the python).

## Things set down where gravity would not leave them (11 Dec, inventions)
- Problem: 14 of 97 engine builds failed world_rules stable (balanced on an edge, COM outside the footprint): a pole on its tip, a wheel on an axle end.
- Fix: invent/assembly.py `_rest()` topples the heaviest rigid group quasi-statically about its tipping edge until both the mass-weighted COM and the uniform COM sit inside the footprint with >= 6 deg margin; loose parts are lifted and settled again. fit_vehicle no longer stands an assembly back up to the engine box (axis remap skipped). Result 97/97 world PASS on CPU.
- Gate: qa/world_rules.py stable (unchanged). Any pipeline that re-orients a model after the build must re-run world_rules.

## Material crops judged against the wrong material + black crops on small parts (11 Dec, asm3)
- Problem: one material query per item ('fired clay pottery') was used for every crop, and crops landed on the oak block; all ranked 0 and even the control failed against off-topic photos. Small parts (a 6.5 cm clay block) came out half black.
- Cause: crops aimed at random surface points; the crop camera kept Blender's 0.1 m clip_start, so a camera 5 cm from a small part cut into it and showed unlit insides.
- Fix: spec photo.materials (asm/matkind.py: class -> query + control scan), assembly BOM bbox_rel, asm/crop_targets.py -> crops.py CROP_TARGETS aims crops at each class's biggest part (from above the ground, never its standing face), photo_ref judges each class against its own query and control; clip_start = 5% of the camera distance.
- Gate: invent/run.sh material crop verdict collects crops_<id>__<class> entries. Any close-up renderer: set clip_start from the camera distance.

## Thin bare copper wire reads pale (minds, 11 Dec)
- Problem: hook-up wires (r <= 1 mm) rendered pinkish-white at any distance.
- Cause: copper's f0 is itself pale salmon, and a 1-2 px wide metal cylinder mostly shows the sky's reflection, blended with the background.
- Fix: period hook-up wire was thread-covered. A part `covered: {material, t_m}` builds the wire at r + t in the covering's scanned look and adds the thread's mass. The physics gate no longer counts two covered wires that merely touch as connected: only solder, press and the other conducting joints connect them.
- Gate: close-up CPU crop of the wiring before shipping; the pod colour gate judges it.
## Span shots: rock must be under the landing in the picture, not just in plan (highward, 11 Dec)
- Problem: the glass bridge's lens-side landing sat in front of the valley plate (looked pasted, paste focus x3, base 16% broken).
- Cause: GAP seated the cliff by the rock under the landing's footprint, but the scan's face was turned toward the lens, so the rock at landing level ended behind the landing; the cliff foot far below counted as "in front". 2k cliff textures scaled ~2x read soft.
- Fix: prop_shot GAP shifts each cliff along the cross axis until rock AT LANDING LEVEL reaches GAP_FRONT (3 m) past the lens-side edge; cliff scans load at GAP_RES (4k); GAP_RUBBLE scanned stones (namaqualand_stones_01) dropped on the cliff at the landing feet (ray-cast on the cliff only: the bounce plane sits in the way).
- Still open: paste_gate 'span' focus/base-edge read the dark under-bridge shadow; a real-scan span control is needed before changing that gate.

## Black squares at frame corners, timber joints and wall junctions (11 Dec, buildings)
- Problem: furnished interior renders showed black squares at every window/door frame corner and casement handle line; timber-frame facades had the same at each joint.
- Cause: boxes built to overlap (jamb + head both full length; posts + rails; collinear walls both running over a junction; roof slab bottom in the ceiling plaster plane). Overlapping coplanar faces that face the same way render BLACK in Cycles (a bounce ray leaving one face hits its twin: self-shadowing) and z-fight in the game.
- Fix: parts butt instead of overlap (head/sill between jambs, rails between posts and a few mm less proud, walls stop at a through-wall's face or abut in line, skins butt at corners, slabs sit on the plaster).
- Gate: qa/coincident.py MODEL.glb OUT.json lists visible coplanar same-facing overlaps (hidden/pressed faces ignored). Run it on any kit-built model; buildings report it in the verdict.
## Span paste gate needs its own real-scan control (highward, 11 Dec)
- Problem: the bridge failed paste 'span' on focus and base edge whatever the shot did; base_broken stayed 16% through every change.
- Check: a real Poly Haven scan (dead_tree_trunk) laid over the same GAP cliffs looks real yet read focus x2.24, base 16%, and the 3 m log put the camera inside a 14 m cliff when GAP_FRONT was a fixed 3 m.
- Fix: paste_gate 'span' holds focus to control x1.4 (PASTE_SPAN_FOCUS_MAX 3.1) and reports, not judges, the base edge (over a drop the lowest pixel is the free underside); GAP_FRONT and rubble size scale with span length. Always run a real-scan control through a new shot before trusting a gate on it.

## Coincident-face rule on LOD-packed glbs (highward, 11 Dec)
- Problem: qa/coincident.py (world_rules 'surfaces') failed 8 of 9 crafted items with thousands of pairs.
- Cause: props/lod.py packs _LOD0/_LOD1/_LOD2 on top of each other in one glb; nearly every pair was LOD0 vs LOD1. Real ones left: a part flush with the face of another (bridge end cross-beam top = landing top; dock door lamp lens = header face).
- Fix: coincident.py judges LOD0 only (as world_rules' rest/stable already did); set small parts 5 mm proud or under, never flush.

- Paste gate contact on raised bodies (11 Dec, vehicles): a car body ~15 cm off the ground casts a real sun shadow under it, read as "contact shadow too black 92%"; a ladder's raised rungs read as "no contact". Fix: if the whole-footprint contact fails, retry on touching columns only (base within PASTE_TOUCH 6% of height of the local lowest base, window PASTE_TOUCH_WIN 0.6). Passing shots are never re-judged; on 279 old field shots only the wooden_ladder control changed (FIX -> PASS). JSON shows contact_full + touch_cols when used.

## rusty_metal_02 is white paint with rust spots (minds, 11 Dec)
- Problem: using that Poly Haven scan's raw colour for rusted iron gave white plates with orange flecks. The patches gate passed it because the plates were small in frame.
- Fix: rust = iron oxide-hydroxide, so use the ochre look (graded albedo 0.30/0.09/0.035 on rock_face_03 detail), non-metal, rough 0.9. minds/build.py now gives cell anodes (iron/steel) the 'corroded' finish automatically: anodes dissolve.
- Gate: always look at a close-up crop of small parts; frame-level gates miss them.
- Also: tube/ring rims are now eased (2 mm max), like box and cylinder edges were.
## Material crops landed on the wrong part; ropes read as plastic (11 Dec, asm4)
- Problem: the iron crop of the windlass showed the oak drum (the shaft's bounding box holds the drum); the rope crop was a wide view of a smooth pale tube.
- Fix: craft.py writes raw_N.matid.json (material -> ID colour); crops.py samples the matid map at every hit (aim point and frame corners) so a crop counts only texels of its class; crop_targets.py lists every part of a class (biggest first, 60 tries each) with surface sample points (assembly BOM samples_rel) to aim at, and frames rods/cords at 6x their thickness. Cords r >= 4 mm are built as three twisted strands.
- Gate: material crops per class (invent/run.sh). Any crop/close-up tool: aim by material ID, never by bounding box.
## Small subjects: camera near-clip cut the ground and the subject (nature, 11 Dec)
- Problem: the street_rat real-scan control (15 cm) failed the photo bar: a black blob for a head and a floating ground 'slab' with the backplate showing as a band below it.
- Cause: prop_shot's camera kept Blender's default clip_start 0.1 m; for a 15 cm subject the camera sits ~0.3 m away, so the near ground and the nearest part of the subject were clipped away. Also the rat reference set held a rat SKULL photo.
- Fix: qa/prop_shot.py clip_start = min(0.1, 0.02 x camera distance). Animal refs: not_title skull/bone/specimen/taxiderm + 'not' captions. Gate idea: any shot whose subject mask touches an empty (background) band at the frame bottom is broken framing.
- Applies to every pipeline that photographs things smaller than ~0.5 m (props, seeds, tools, jewellery).
## Hanging things are photographed hanging (highward, 11 Dec)
- Problem: the aerial-tram cabin was shot standing on a ground patch; no real photo of one looks like that (and the paste gate judged a contact that never exists).
- Fix: prop_shot HANG=1 (spec photo.hang, photo.hang_drop = rope centre below the top): ground, patch, contact shadow and cover removed; a galvanised track rope (strand-lay bump, grease grime) runs through the grip along the long axis at 7 deg; camera looks up (HANG_ELEV, spec cam_elev -18) against a mountain backplate. paste_gate surface 'air' = nothing to judge. Seen from below, anything hung under a belly (cells, pans) reads as loose lumps: keep undersides closed.
## Quadruped legs passing through each other (nature, 11 Dec)
- Deer gallop: hind feet flared out only mid-swing, so at touchdown the hind hoof came back inward through the planted foreleg. Fix: gallop hind feet run a wider track (x1.6) the whole cycle; trot hind x1.3; lying hind feet beside the belly (x1.6).
- Boar trot: the cross-side weight cleanup allowed leg weights 15% of half-width past the midline, so left-hind skin rode across into the right thigh. Fix: 4%.
- Boar graze: a 0.15 rad head sweep put a short-necked snout into the foreleg -> 0.08.
- Shared penetrate.py: quadruped inner thighs (leg_h*_upper = haunch_l/r) are NEAR each other, the torso, their own leg and the tail, like human thighs at the crotch; shins/hooves still judged.
- Result: goat, deer, ox, horse, boar pass world_rules (solids, rest, stable) in every clip.
## Clip keys too sparse: limbs pass through things BETWEEN keys (nature, 11 Dec)
- Problem: rig gates passed at every baked frame, yet world_rules found a wolf paw 4.5 cm in the ground: it imports the glb at 24 fps, so it samples between the 30 fps keys, as a game engine does when it interpolates. A 0.5 s gallop had only 16 keys, and touchdown changes a lot in one key.
- Fix: quad_rig bakes at 60 fps (QR_FPS). The glb barely grew (the mesh dominates). Denser keys also exposed in-between contacts: goat beard vs knee (heads now ride 0.08 rad up at walk/trot), horse tail hair vs hocks (tail_low species: 0.4x sideways sway, dock lifted at the walk).
- Shared penetrate.py: upper forelegs (leg_f*_upper = shoulder_l/r) are NEAR the head/neck region, torso and their own leg, like a human upper arm.
- Rule for every animated pipeline: judge clips at a rate the engine will sample (or denser), never only at the keys.
- Result: goat, deer, horse, ox, wolf, boar pass world_rules in every clip.

## Vehicles never moved, so nothing checked their motion (11 Dec, 60 fps motion check)
- Problem: every vehicle shipped as one baked static mesh; wheels never turned, steered or rode the suspension in any check. The first 60 fps run found the hatchback tyres hitting the arches (3.5 cm gap) and the rear bench on bump, the bicycle's spokes cutting the fork blades as the wheel turned, and the motor car's front tyres hitting its chassis rails at 34 deg lock.
- Fix: forms declare moving groups (mover(name, n0, steer, suspended)) while the parts are still apart; vehicles/motion_check.py (in craft, before the bake) rolls each wheel at 30 km/h for 1 s, sweeps steered wheels lock to lock (fit.steer_deg), rides +/- fit.bump_m, all at 60 fps, and fails any part pair that touches only in motion. Arches now R + 0.09, rear bench between the wheel tubs, fork blades clear of the spoke cone, motor car lock 28 deg (period).
- Gate: gates['motion'] in invent/run.sh verdict (raw_N.motion.json). Open: doors/bonnets are drawn shut lines, not separate hinged panels; they need movers too before the game can open them.

## Opening panels (doors, tailgate, bonnet) as real hinged nodes (11 Dec, vehicles)
- Problem: doors were drawn shut lines on one baked mesh; nothing could open, and people must get into every vehicle.
- Fix: forms cut each panel out of the hollow body (EXACT boolean intersect / difference with the outline offset
  +-2 mm = 4 mm shut gap), mover(kind='door', pivot, axis, open_deg); craft.py tags faces (tw_mv) before the join,
  bakes one atlas, then separates each panel into node mv_<name>; lod.py keeps panels as ID_mv_<name>_LOD<i> (every
  LOD0 reader sees the whole vehicle); fit_vehicle.py measures a joined copy, moves the node origin onto the hinge and
  writes tw_hinge {axis_gltf, open_deg} per node + tw.movers on the root. vehicles/open_shot.py renders them open.
- Gotchas: a prism cut leaves the shut faces square, and a tumblehome frame's top corner moves BACK as the door swings
  out (rear doors grazed the C pillar at 3 deg): slant the trailing shut face inboard of the skin by
  1.6 x |dy|/|dx| (radius from the hinge). Hinge just outboard of the skin at the leading edge. A panel across the
  car needs the gap on both side faces. use_self on the boolean lost a door outright: only for panels that need it.
  BVHTree.FromPolygons fans n-gons, and a concave boolean cap fanned across empty space reads as an overlap: ear-clip
  first. Opening the boot/bonnet exposed bare tyres: inner wheel tubs sized for full lock + bump.
- Gate: motion_check swings every panel shut->open->shut at 60 fps against body, wheels, everything; a panel that
  touches the body when shut fails ("no gap").
- (same day) Panels that are parked open (an airstair) are built shut from the skin, then deployed: mover rest='open',
  open_deg swings them shut. Hardware on a door's inner face must clear the cabin when shut (a stringer tip met the
  ceiling curve at the top of the door): taper it toward the far end. A stripe or trim laid across a shut line must be
  cut at the line and the door must carry its own piece. A part whose face ends exactly on another's end cap
  (an exhaust disc on a nacelle) is a coplanar pair: set it 5 mm in.

## Albedo gate on the shipped glb (minds, 12 Dec)
- tools/pipes/minds/albedo_gate.py reads every non-metal base-colour texture inside a .glb. It FAILs when half or more of the texels are brighter than linear 0.3 (wood, clay, stone, rust, cord: 0.05-0.25). Lime, chalk, salt, snow, glass, sand and wax are allowed by name.
- Why: the patches gate reads only graded tex/*_d.png files, so a raw scan used straight as colour never reaches it (the white-paint rust). It caught that glb (57%) and passes all current builds.
- Any pipeline can call `python3 minds/albedo_gate.py item.glb`. minds/run.sh records 'albedo' and makes use_gate FAIL with it.
- (wear, 12 Dec) Skin showing through / poking through clothes in wide poses: hide the skin a garment covers, as shipped games do (people thread's hide_covered). Make it SAFE: the mask is the AND over every gated clip frame (garment over the skin along its normal within 5 cm, or skin through the cloth <= 8 mm) and >= 6 cm inside every hem, so skin a hem uncovers in any move is never hidden; only pokes <= 2 cm deep into hidden skin are excused. Exported as tw.hide_skin (body vertex ranges per base body); sheets render with it. Coat poke 0.19% -> 0.05%, no holes. Gate: wear/make.py HIDE_SKIN (default on).
- (wear, 12 Dec) New motion (people ecec6f2) stretched the shorts seat 2.47x when sitting (limit 2.4); smoother garment weights (weight_smooth 4) spread it to 2.40. Re-run every item after a motion update.

- Things settle like people (owner 12 Dec: "people sticking to ground is applicable to things that look pasted"). Problem: a rigid thing placed with its lowest vertex on the ground touches at a point: round pots, stones, logs read as pasted or balanced. Cause: rest only checked the lowest point. Fix: qa/settle.py finds, from the underside height map, the smallest embed (<= 2 cm + bedded_m) at which the seated cells carry the centre of mass and cover >= 12% of the footprint, or form >= 3 spread feet (legs, tyres, runners). prop_shot embeds every grounded shot by settle + 3 mm (never less than the old 1 cm). Gate: world_rules 'settle' FAILS a thing that can't seat within the cap. Games should use tw settle depth the same way they use people's per-clip ground offsets. 12 Dec, 58 current items: 55 seat, 8 of them deeper than 1 cm (clay pot, hearth ring, dugout, firewood, water skin, lamp, two inventions); travois and one invention tower fail. Judge scatter sets per variant, not stacked.

## Whole-class sweeps: lint every branch, audit every shipped glb (12 Dec, shortcuts thread)
- Problem: the same bugs kept costing pod runs in thread after thread: code swallowed by a trailing comment (6 times), heredocs never closed, `| cut ... || echo FAIL` that can never fail; and material bugs each pipeline fixed only for itself (default specular, white sheen, metal 1.0 on stone, specular above any dielectric).
- Tools (shared, no Blender): `python3 tools/pipes/qa/lint_pipes.py` (E1 code after a trailing comment, E2 unclosed heredoc, E3 py_compile, E4 `| cut/tail/head || FAIL`, W1 duplicate recipe helpers, W2 camera without clip_start); pods now log it per branch each pass (job-lint-<branch>.log). `python3 qa/glb_audit.py *.glb` (spec, sheen, metal, rough, albedo with UV-masked atlas, dark bake, blend, helper; meshopt files are unpacked via GT_DIR=/tmp/gt for UVs). `cp qa/glb_fix.mjs /tmp/gt/ && node /tmp/gt/glb_fix.mjs IN OUT` repairs spec/metal/sheen in place on meshopt/webp game files.
- Found on first run: prop_shot GAP cliff never had its rotation/scale applied (swallowed; the cliff was seated from unscaled vertices: likely the bridge landing that never sat on rock), props delight FAIL and invent WORLD_RULES ERROR could never fire, devices/household/nature/humans run.sh the same E4 pattern. Latest 106 game glbs: 14 with default or too-high specular (hut/longhouse/tent, people ama/elder/walker, hand axe, oiled oak 0.7, fruit skins 0.9, toilet paper 0.6), fire_stones metal 0.97, sledge/drying_rack/hide_tent albedo full of baked glare (mean 0.44-0.50 linear, wood is 0.1-0.25). White-painted aerospace and pale-stone inventions fail albedo by design: mark them (white_ok) rather than lower the bar.
- Rule: run lint_pipes before every push and glb_fix + glb_audit on every glb a pipeline ships.

## GAP re-tuned after the cliff transform fix (highward, 12 Dec)
- The GAP cliff's rotation/scale never applied (lint found it); every earlier GAP tuning (face turned to lens, 14 m floor, front shift) was tuned on an unscaled, unturned scan.
- Now: the face edge is taken at the cliff TOP (upper quarter; an undercut foot set it before and the landing hung past the rock), face turned to the gap only (GAP_FACE_LENS 0), cliff height max(4 m, 0.45 x span), footing GAP_SEAT 0.7 m, back-ground plane opt-in (it showed as a pale floating sheet). Log control re-read focus x1.40 -> span focus limit 2.0 (control x1.4). Bridge: paste span PASS.
- Lesson: when a shot's geometry changes, re-run its real-scan control and re-derive any threshold from it.

- Stacked pieces sit on each other (owner 12 Dec: "things stacking one on one like wood, rock showed gaps"). Problem: piles were laid by a 10 cm height map with a random 0.85-1.0 factor, so sticks hovered up to 33 cm or sank 2 cm into each other; a joined pile is one mesh, so solids/settle never saw it. Fix: assemble.physics_settle lays each piece with Bullet rigid bodies, one at a time, starting 1 cm above the highest skin under it, then closes the solver's last mm with a downward ray. Gotchas: Bullet spins a body about its ORIGIN (a stick built from its end stood upright: origin_set to the geometry first); all-at-once drops from overlapping starts throw pieces; MESH colliders on dense scans take 6-10 min (hull them, accept a few mm). Gate: qa/stack.py (world_rules 'stack', for tw.stack piles or WR_STACK_SRC = pre-join glb): each loose piece <= 4 mm from what carries it, centre of mass over its contacts, <= 1 cm into another closed piece. Old firewood pile: 23/23 pieces flagged; after physics 1. Built things (furniture, bikes, buildings) are NOT judged by it: joints overlap by design.
## Sliding doors are movers too (highward, 12 Dec)
- Problem: the sky-tram's sliding doors were baked into the cabin mesh (a 'feature' only): the game couldn't open them and nothing checked their travel. Declared as movers, they hit the cabin skin in 59 of 61 frames: leaves set inside the opening slide into the skin.
- Fix: vehicles/forms.py mover(..., kind='door', slide=(dx,dy,dz)) = sliding leaf; motion_check moves it along slide at 60 fps; craft.py movers.json, props/lod.py and fit_vehicle carry it (tw.movers[].slide_m, node tw_hinge.slide_gltf). Highward forms now run motion_check too. Tram leaves hang outside the skin on a top track (as real cabins): MOTION PASS.
- (12 Dec, door frame tests from the main chat, merged) A panel that touches anything when shut must fail, not be
  excused as a rest contact: the hatchback's shut doors sat in the dash, screen, belts, tyre tubs and tail lamps and
  the old drive check let it pass. vehicles/door_frames.py sweeps every panel with <= 1 cm steps between looks, alone,
  together and with the wheels at full lock/bump, gap >= 2 mm, above ground; tests/test_door_frames.py plants faults.
  Use Blender 4.5 for vehicles: 5.3 gave false wheel failures and a material error on this code.
- (wear, 12 Dec) Shoe soles made by extruding the upper's down-facing voxel faces looked crumpled and torn (stepped voxel rim, smoothing can't fix it). Fix: build the OUTSOLE as its own clean part: footprint = 2D convex hull of the shoe's lowest 2 cm per foot, Chaikin-rounded, offset by a welt; extrude to sole + heel, toe spring, bevel, cube UVs, weights by nearest upper vertex, joined to the upper (wear make.py add_outsole, sole.mode 'outsole'). Use the real-foot 'skin' last for trainers too (the convex hull last was a blob).
- (shortcuts thread, 12 Dec, from Duet's sound-tests fix) qa/photo_ref.py had the same silent-skip trap as the sound refs: fetch() cached whatever Commons answered (429/HTML pages) as .jpg, every later run then failed on it inside `except Exception: pass`, and NO_REFS looked like "no photos exist". Fix: validate the bytes as an image before caching, ignore bad cached files (REFCACHE_BAD), print FETCH_SKIP counts with the error type, report fetch_failed in NO_REFS, and subjects may set need_title (title must name the thing). Rule for every fetcher: count and log skips.
- (correction, 12 Dec, Duet material-words) KHR_materials_specular specularFactor 1.0 IS the glTF default = IOR 1.5 (F0 0.04) = Blender 'Specular IOR Level' 0.5; the exporter writes level x 2. The first glb_audit/glb_fix said "0.5 = IOR 1.5" and capped every non-metal at 0.5, which halves real glass, glaze, lacquer, plastic and screens. Now one word list (qa/material_words.json: dielectric 1.0 never lowered, natural sheen <= 0.5, dry 0.3) drives low_spec, glb_audit (new 'dulled' WARN < 0.8 on dielectrics), glb_fix.mjs and glb_fix.py. Any exporter that caps 'Specular IOR Level' at 0.25 writes 0.5: check yours.
- (12 Dec, build thread, vehicles sheen) One baked atlas carries clear-coat paint, glass, lenses, rubber and seat cloth, so ONE specular value was wrong somewhere: the motor car had 0 everywhere (dull varnish and paint) and the hatchback 1.0 everywhere (glossy tyres and cloth). invent/craft.py now bakes a per-part sheen map from qa/material_words.json (dielectric 1.0, semi 0.5, dry = craft level 0; a material may set tw_spec, e.g. clear-coat paint = 1.0, since 'paint' alone is semi). glTF reads specularFactor from the texture ALPHA: store alpha = factor with white RGB and wire Alpha x 0.5 -> Specular IOR Level (what Blender's importer builds), else the Blender 4.5 exporter writes an RGB map (alpha 1 = full shine everywhere) or halves it. The material is named baked_lacquer when the map holds lacquer/glass, so low_spec/glb_audit never cap the map. Gate: check KHR_materials_specular.specularTexture alpha per material, not only specularFactor.

## Shared lint reaches shell scripts and .mjs tools (Duet shared-lint, 12 Dec)
- Problem: lint_pipes read only .py files and two shell patterns, so Python inside `python3 - <<'PY'` heredocs, shell syntax, and .mjs tools were never checked. Two real bugs got past it on every branch the pod reads: space/stars.py `...astype(np.uint8))   # ... its bulge.save(path)` (a call glued onto a comment: star images were never written) and space/run.sh `])   # flybys ... })` (the heredoc's closing `})` inside a comment: the moons stage stopped).
- Now (qa/lint_more.py, run by lint_pipes): E1 also catches a side-effect call glued onto a trailing comment's last word; S0 bash -n; S1 heredoc Python compiles (python3, $PY, ${PY:-python3}); S2 heredoc reads sys.argv past what the command passes (ERROR) or is passed an argument it never reads (WARN); S3 NAME=... set for a heredoc or script that never reads it; S4 broken `\` continuations; S5 blender -P x.py ARGS without `--`; S6 rm -rf on a var that can be empty; S7 DONE marker with no set -e (the pod logs rc=0 even when steps failed); shellcheck (SC2086/SC2046 only counted); .mjs: node --check (M1) and eslint with qa/eslint.config.mjs (M2). shellcheck/eslint missing = NOTE, not a failure. Scripts that use agole are skipped by these rules.
- Tests: `python3 tools/pipes/qa/tests/lint_faults.py` plants each fault next to a clean twin (stdlib only).

## Walk-through on a cabin found two real faults (highward, 12 Dec)
- usable.py (buildings' 0.2 m walker + 15 mm door sweep) on the sky-tram: the sliding leaves clipped the belt-line trim at 93% of travel (the 60 fps motion check missed it: the leaf already touched the trim when shut, so the pair was excused), and the belt-line rail ran straight across both doorways, so nobody could board.
- Fix: leaves 40 mm off the skin, trims stop at the door posts. Gate: highward/run.sh brings anything with a 'board' use to platform level (usable_prep.py) and runs usable.py; fit_vehicle writes tw {use: door, slide_axis, travel_m} on sliding leaves.
- Lesson: an exemption for "touching at rest" hides a part that grazes all the way along; sweep in small steps and judge new contact by face, not by part.
- (12 Dec, build thread, duet later-era vehicles review) Motion/door checks passing is not enough: the bus came in with 260 coplanar face pairs and the cargo ship 116 (world_rules surfaces), because hand-placed trim was laid flush: glazing rails vs pillars vs pane-hole edges, risers ending on tread planes, hatch frames on the roof's inner face, deckhouse lips on the next tier's floor, walls lapping walls. coincident.py buckets planes by 1 mm, and LOD0 decimation moves verts by a few mm on big models (the ship): offsets of 4 mm passed on raw and failed after LOD. Rule: trim pieces either clearly inside another part (>= 2 cm on ships) or >= 3 mm proud; walls meet butt-to-face, never lapping. Check: run world_rules on the fit glb (not just raw), and /tmp-style locate (CRAFT_DUMP part boxes vs coincident samples) to name the parts. Also: an image's Alpha wired to anything (the new sheen map) made world_rules/penetrate treat every part as an alpha cut-out (no vertices -> crash): cut-out = alpha reaching a BSDF Alpha input only.
- (12 Dec, build thread) Wheels and steered parts are now their own nodes like doors (craft CRAFT_WHEEL_NODES=1 default): mv_<name> with tw_hinge {kind wheel|steer, axis_gltf = axle (wheel) or steering axis (steer), roll, R_m, steer_axis_gltf, steer_offset_gltf from the node origin, suspended, bump_gltf}; node origin = wheel centre / steering head. open_deg is null for them (open_shot skips them).

## Planted faults in engine-made inventions (minds, 12 Dec)
- Problem: a 4 m reed cord laid straight across a 15 cm pot passed every gate. It counted as "resting on the rim", balanced like a stiff rod.
- Fix: physics_gate cords(): a cord or fibre may not reach more than 10 cm past what holds it (touch or joint) unless it lies on the ground. from_engine coils cords longer than 0.3 m into a 2 cm skein laid beside what it is tied to.
- Side findings: build.py lash wraps hung 23 mm below the ground (the stack was centred on a low joint), so the wraps are now kept within their part's length. Dry reed, straw, thatch and rush are really pale (VIS albedo 0.3-0.4) and are allowed by name in glb_audit's white list.
- Gate: minds/tests.py plants faults (claims inflated, wrong stuff, lifted parts, stiff cord) in the World Clock's own designs as well as the hand fixtures.

## Pod ran jobs before its own setup (12 Dec, p42)
- Problem: p42 ran jobs for about an hour with no Blender, open_clip or scipy. Several jobs built nothing, and some still reported rc=0.
- Cause: boot.sh skipped any job another pod had done, including 'setup'.
- Fix: setup and pod-tagged jobs are never skipped because of another pod, and every queue waits until the pod's own setup has run (0494738).
- Gate: run scripts check their tools (Blender, CLIP) at the start and exit non-zero if any are missing. They never write DONE on a step that did nothing.
## Highward rules under planted faults (duet, 12 Dec)
- Problem: only 30 of 43 planted faults were caught by the Highward physics gate; the rest passed: coefficients any value (cell_share 0.99, a 0.95 rotor,
  900 Wh/kg cells, CD0 0.01), flying things judged at sea level, a battery counted but not weighed, a hull drawn 36 %
  smaller than the formula volume its lift used. The plaza rim-rail probe sat on a 1.1 m post (a missing rail read 1.09 m);
  the paper-glider wing grid was offset twice (it saw 3 % of the wing). Fix: hw_rules.py limits, drawn-envelope volume,
  heavier-of mass for lift, mid-panel rail probes, cross_check.py for pairs. Gate: highward/tests (every fault must go red).

## Typed claims hide behind real checks (Highward review, 12 Dec)
- Problem: four checks "passed" on numbers nobody measured. The escape glider's stall used a typed 14 m2 sail, but the
  wing as drawn has 19.3 m2 (it sat exactly on the 11 m/s limit only because of the typo). The paper dart's balance put
  the hidden fold paper at the nose by rule, so it could not fail. The mast skipped overturning when `anchored` was set.
  The dock's edge gap and boarding step were spec numbers that its own check read back.
- Fix: measure what the claim is about on the build (span and sail by ray grid from above; paper drawn as stacked fold
  layers until it is the whole sheet, balance = drawn paper centroid; dock edge and top by rays, cabin widest point at
  boarding height in the cabin's fit, joined in cross_check.py on the guided line); compute the anchorage (uplift x 1.5
  vs ISO bolt tensile areas and pile pull-out) instead of a flag. Judge flyers on a hot day (ISA+15 C), not standard air.
- Gate: highward/tests/test_highward_rules.py plants a fault for each (sail misstated, wing drawn narrow, dart mirrored
  tail-heavy, folds removed, no anchor, weak bolts, short pile, cabin line off / into the edge, cabin door with no screen
  door). Rule of thumb for every pipeline: if a spec number feeds a gate, a test must change the BUILD and see it fail.

## A sheen map made items invisible to world_rules (12 Dec)
- Problem: world_rules crashed (empty vertex array) on the lift hull and mooring mast. Cause: craft.py's per-part sheen
  map stores the specular factor in a texture's ALPHA (glTF's convention), and world_rules/penetrate treated any linked
  texture alpha as a cut-out card, so every mesh of an item with a sheen map was skipped.
- Fix: a material is a cut-out only when something drives the Principled BSDF's Alpha input (qa/world_rules.py,
  qa/penetrate.py). Gate: a crash with no meshes is an ERROR in run.sh's log, never a quiet skip.

## Contents must be modelled, not just labelled (12 Dec)
- Problem: the era I pot, basket, skin and quern listed their contents only as labels in tw.
- Fix:
  - props/assemble.py CONTENTS/MOVERS build each content as its own node, `<ID>_c_<id>` under LOD0, with a tw entry. Contents are grain (pot), nuts, berries and roots (basket), water with a wooden stopper (skin), and grain, meal and a rubbing stone (quern).
  - seed_tex draws a heap of small things as one albedo image, and loose 3D kernels sit on top of it.
- Gotchas:
  - prop_shot dropped every mesh not named LOD0, which threw away the children too. It now keeps anything under LOD0.
  - use_props now skips contents, so the cavity test measures the vessel and not what is in it.
  - Flat colours are written as sRGB**2.2. A linear factor of 0.42 rendered the tan nuts near-white.
  - world_rules 'contain' tested the sealed water skin by pouring water in from above. It now uses the item's own use (WR_CONTAIN_USE=bag).

## Labels without modelled contents now fail the gate (12 Dec, Duet job 32)
- Problem: use_gate only read the contents list, so a recipe that stopped modelling (or tw_meta adding props.json labels) still passed.
- Fix: use_gate 'modelled': every listed content needs a node (tw content + id, or the listed 'node') with >= 1 triangle and >= 5 mm extent.
  Strict for item_requirements 'contents_modelled' (pot, basket, quern, water_skin); WARN elsewhere until those pipelines model theirs.
- Art fixes in the same pass: quern meal was a flat cream sheet with a hard edge (read as paper) -> thin drift tapering to a film,
  fine ragged edge, bran-flecked wholemeal, dust thinning outward; water-skin thong stood as a stiff arch in mid-air -> lies on the
  hide from neck to a hind-leg stump; leg stumps were capped pegs (read as horns) -> taper, droop, bound tips; basket foods were mixed
  evenly (one brown mass) -> berries in their own heaped drift, one pale wild-parsnip root beside the dark burdock.
- CPU without Poly Haven: ASSEMBLE_OFFLINE=1 gives stand-in textures (listed in the assemble json as offline_stand_ins; never ship).
- Tests: `python3 tools/pipes/qa/tests/contents_faults.py` (label, tw_meta label, empty node, 0 tris, 1 mm speck; clean twins).
## Numbers a design sets for itself (minds, 12 Dec, duet/minds-invention-faults)
- Problem: the physics gate trusted numbers and flags a design writes about itself, so a broken build could talk its way to PASS: a joint's declared load_N replaced the weight that falls (a 0.9 mm bolt "carried" 1 N), cord efficiency had no ceiling (3.0 made a 2 mm guy hold 5 kN), a part's length_m could shorten a coil (8x the current), earth_ohm could be negative, detect_A and the armature lever were taken as given, a 'fused' joint held oak to bronze, gears took 15.5 teeth, negative sizes subtracted mass, loose parts could float in the air, a granite block could be a fire signal, a glaze named "bellows" forced the fire to 1300 C, and a net naming a missing part crashed the gate.
- Fix: physics_gate takes the larger of declared and computed (load, receiver threshold), holds self-set numbers to real limits (cord efficiency <= 0.6, earth >= 5 ohm, lever 0.25-4, teeth whole and >= 6, sizes > 0, length_m never shorter than the wire built), fused = one stuff, loose parts must lie on something that is held, sight sources must burn or shine, forced air needs a bellows that moves and reaches the enclosure, a box mirror gets its face area.
- Gate: minds/tests.py (98 cases: all 30 inventions pass as built; 15 new planted faults, each passed the old gate). Known holes kept as xfail with the owner named: glued/pressed joints carry no load check, mount wall/hang is never checked, site heights (stands_on_m) are unchecked, and built part masses differ from the engine's (fuel balls half, ochre coats 3-22x).
## Glue, hanging, site heights and engine weights (minds, 12 Dec, closing the duet holes)
- Problem: four holes the duet fault run left open. Glued/soldered/fused bonds carried no load; mount hang/wall skipped standing and named nothing to hang from; signal nets stated their own hill height; built parts weighed 0.5x (lumps: the engine's approx_size is a cube side, built as a ball of that diameter) to 22x (paint coats floored at 0.5 mm and wrapped round the host while the engine spread them over flat L x W) what the World Clock said.
- Fix: physics_gate: bond cap = binder shear x SDF contact area, and a binder that softens below 70 C (sun-heated surface) carries nothing outdoors (beeswax 3 MPa, Buchwald 2009); hang/wall need hangs_from {part, fastener} sized at 2 x weight, COM under the hook, two wall fixings; stands_on_m 0 on flat places and <= 300 m on hilly ones, eye <= 2 m, far mast <= own top. from_engine: balls keep the engine's volume, coats get thickness = engine mass / (density x area actually covered), floor 20 um.
- Gate: tests.py engine_mass_matches_build (every engine part within 1.5x, vessel wall + its floor counted together) and the three planted faults now hard FAILs.
- Lesson: when a converter turns one number into a shape, check the shape's mass back against the source's mass; a 'size' field rarely means a diameter.
- (wear, 12 Dec) PLANTED-FAULT TESTS find blind spots no clean run can: wear/fault_test.sh builds items with a known fault (make.py WEAR_FAULT=shrink|hole|onebone|scramble) and expects the matching gate to FAIL, plus clean controls that must pass. First run: a tee sunk 2 cm into the body PASSED, because the 'skin fold' excuse cast its parity ray from the skin TOWARD the garment point, so every skin point under a sunk garment read as buried (28k points excused). Fix: test from 0.5 mm outside the skin along its own normal with 3 fixed rays (2 of 3 odd = inside another part). The stricter gate then caught a real fault the old one hid: the flat backpack top cut 3-4.6 cm into the shoulder blades (fix: conform_rigid pushes a rigid item's points out of the Idle-posed back). Any pipeline with "excused" points should plant a fault inside each excuse and check it still fails.

## Commons 429 storms (12 Dec, p42: household and Highward refs)
- Cause 1: thumbnail requests went out in bursts. Retry-After said 1 s, the code waited 1 s four times, and then the 120 s budget gave up.
- Cause 2: Commons now hands out thumb.wikimedia.org URLs with standard widths and a utm query. Those names missed the pushed refcache, which was filled under upload.wikimedia.org .../640px- names, so every ref was fetched again. A 640 px thumbnail request now gets a 400.
- Fix in qa/photo_ref.py:
  - At most one Commons request per COMMONS_GAP_S (1 s).
  - Exponential backoff, even when Retry-After is short.
  - The cache is looked up under the new and old URL forms. Fetches use 500 px with no query string.
  - A REFS_MISSING line is printed whenever a subject ends up with too few photos.
- Never judge a photo gate with an empty reference set: NO_REFS is not PASS.

## glb_audit judged the sheen map's bare factor (12 Dec)
- Problem: a cradle with one painted part failed "specularFactor 1.00 above the natural-sheen cap" although every part
  on its sheen map is <= 0.5. Cause: glTF multiplies specularFactor by the specularTexture alpha; craft.py writes factor
  1.0 + a per-part map, and the audit read the factor alone. Fix: qa/glb_audit.py judges factor x the map's p99 alpha
  (8-bit tolerance 0.52). Gate: the same audit; all 10 Highward builds PASS.
## Grown tubes come as bound bundles; tall tubes float on their stuff (minds, 12 Dec)
- Problem: the engine built bone vessels 100 mm across with 3 mm walls and a 378 mm reed (Duet day-90 audit). After the engine's fix (agole PR 50), one grown tube can't hold enough, so the engine asks for `count` tubes side by side. The converter built only one of them, and the float check counted the 2 m reeds as sealed upright hulls (37 kg, claim 6).
- Fix: from_engine builds `count` tubes hex-packed, each lashed to a touching neighbour, with the engine's mass shared out. physics_gate floats a tube on its envelope only when it is squat (h <= 2 x width). A tall tube tips, floods at its open end, and floats on its stuff alone.
- Gate: tests.py, with planted faults "bundle claims upright air float" and "bundle loses a reed".
## Sleeves into the armpit (12 Dec, Duet job 44)
- Problem: the Walker's sweatshirt and tunic sleeves went into the armpit in throws, jumps and rolls; smoother weights didn't help, and make.py's clip gate passed them.
- Cause:
  - Shells were shaped in the full Idle pose, where the body rig's own armpit skin folds into the chest. bridge/push on that folded skin tied the underarm cloth into a closed ~4 cm tube; taken back to the bind pose it sat in the crease with mixed arm/torso weights and was dragged ~3 cm into the arm and chest in every move. Weights can't remove a knot.
  - The inner sleeve and the side panel each kept the full ease (19 mm + 3 mm for the sweatshirt), wider than the arm-to-side gap with arms down, so they passed 17-20 mm into each other.
  - The clip gate excused both: "pinched" into another part up to 24 mm, and "body_fold" over the folded skin.
- Fix: `build_pose` `Idle_Loop@0.5*0.8` for the sweatshirt, tunic and hide coat (tee 0.6), and `pit_gap_ease` caps underarm ease at half the free gap less thickness over the arms-down poses.
- Gate: qa/sleeve_pit.py (excuses only what no camera sees, the body's own fold, and cloth between touching skins, whose depth is still held to 10 mm). Walker sweatshirt FAIL (2.6% of underarm cloth visibly in, 22 mm; 32 mm between touching skins) -> PASS (0.1%, 4 mm; 6 mm); tunic FAIL (2.6%, 18 mm; 31 mm) -> PASS (0.2%, 5 mm; 7 mm).
- Any excuse in a gate should be tested with a fault planted inside it: here both excuses hid the same knot.

### Cape through the collarbones in a knockback (Ama, 12 Dec, Wavecairn job 49)
- Problem: Ama's simulated hide cape poked 1.25% in Hit_Knockback (limit 0.5%), at the clavicles and the front of the neck.
- Cause: the cloth was pinned all round the collar, including at the throat ends. When the head pitched forward, the chin and chest sank up to 14 mm into those pinned points and dragged the cloth through. Also, cloth quality 12 let the fast fall step through the collarbones.
- Fix: cloth gate quality 24 steps per frame (CLOTH_Q, exported as solver_steps_per_frame 24); pins over the shoulders and back only (cape pin_span_deg 190 about the back), so the collar ends hang free.
- Gate: make.py `pins` = no pinned (tw_pin) point more than PIN_MM 3 mm inside the body in any frame of any clip, with no excuses. Planted fault WEAR_FAULT=pinsink[:mm] (fault_test.sh case hide_mantle:pinsink:10:pins).
- Note: with the old all-round pins, Walker passed poke but its pins sat 3.3 mm deep in Slide_Start: the pin gate catches it before it shows as a poke.
## Radio planted faults (minds, 12 Dec, job 47)
- Problem: we planted 15 faults in the spark station and 2 passed. A condenser plate slid 20 mm off its twin kept the full plate area, because C was taken from one plate's size. A granite earphone core passed, because nothing checked for a standing magnet.
- Fix: C = eps0 x the overlapping face area / gap. The earphone names `phone.magnet`, which must be lodestone, magnetite, iron or steel and must sit in its coil. An iron-wire primary still sparks: the gate is right, so it stays a PASS case.
- Lesson: when a capacitance or force comes from two parts, take the area they share, not one part's size.

## 12 Dec: Duet vehicle checks merged (wheel fit, seats, door stops)
- Headroom: seats.py SEAT_HEAD is 0.9 m (real compacts); spec fit.seat_head_m overrides. Hatchback and light jet floors/cushions were lowered to pass.
- A U-shaped bottom n-gon on a cut wheel tub got its winding read sideways and its triangles crossed the tyres: build tubs as an open ring plus a separate wall disc that BUTTS the ring (sharing the ring's end plane made 78 coplanar pairs).
- Door stop rule (panel pushed past shut meets its frame within 12 mm): place stop lips from the measured panel bbox, not from the form's numbers (a lip at the nominal spot hit the bulging nose). Cranes/ladders that really swing free go in fit.free_swing.
- Reach for seated uses is measured from the hip or the shoulder (+0.45 m), whichever is nearer: from the hip alone an overhead mirror failed a real cabin.
## Paste, patches and colour checks shown to fail (Duet job 43, 12 Dec, duet/qa-paste-colour-faults)
- Planted one realistic fault per copy, with real Poly Haven textures, next to a clean twin. 13 of the faults passed the shared checks before this:
  - paste_gate grain never ran on any shot: flat areas were picked as `lap < 40th percentile` of PIL FIND_EDGES, which clips negatives to 0, so the selection was empty. Now a float Laplacian of the median image picks them (a grain-free CG stone over a grainy photo: x0.26, clean x0.9).
  - paste_gate base edge counted every curved bottom as 'broken by litter', so a stone sunk with a straight cut and one with no litter both passed (35%). Now only notches against the smoothed base profile or ground showing through the bottom rows count (fault 4%, clean twins 27-35%).
  - paste_gate focus: sensor grain swamped the Laplacian, so a sharp stone over a ground blurred 2.6 px read x0.9. Same measures on a grain-free copy (median 3x3 twice) catch it (x1.6 vs clean x0.7).
  - paste_gate white balance: a midday-sky stone in a golden-hour plate reads shift diff +0.076; the 0.15 limit came from a room chair, so ground shots now use PASTE_SHIFT_D_GROUND 0.05 (rooms keep 0.15).
  - colour_gate only judged paler/greyer/colder: a base colour in the wrong colour space (linear saved as sRGB) renders darker and more saturated and passed. Now darker than 0.55 x the real ones' 15th percentile, or more saturated than their 85th + 0.12, fails.
  - glb_audit had no check for a green-flipped normal map, a metal named as metal but marked non-metal, UV faces stretched across a seam (neighbour outliers, plus faces spanning half the texture for a seam never split), or factor-only colours (WARN). tiling.py had no seam check (`tiling.py --seam`).
  - No check for decals at all: new qa/decal_gap.py (floating > 2 mm, sunk, z-fight, no surface under it), node transforms applied.
- Gate: `python3 tools/pipes/qa/tests/paste_colour_faults.py` (38 planted faults, 26 clean twins, then every real glb, diffuse and normal map in the repo; `--quick` skips the glbs). CPU, numpy + PIL, no network.
- Not proven on real shots: the paste_gate and colour_gate changes were calibrated on synthetic field shots built from real textures. Re-run them on the pod's real field shots before relying on them; prop_shot adds no grain, so the now-working grain check may flag clean renders.

## Calibrate synthetic fault rules on real controls (12 Dec, job 43 merge)
- Problem: three new paste rules (base-edge, grain-free sharpness, ground shade shift) were tuned on synthetic faults. On 125 real pod shots they turned 126 earlier PASS verdicts into FIX, real-scan controls included.
  - Base-edge: controls read a median of 5% (minimum 0%), the same as our items.
  - Grain-free sharpness: controls reach x5.2 energy and x2.2 steepness, sharper than the planted cut-out (x1.59).
  - Shade shift: controls reach +0.10.
- Fix:
  - Base-edge and grain-free sharpness are now report-only, unless PASTE_EDGE_MIN or PASTE_FOCUS_DN is set.
  - Ground shade-shift limit is now 0.11.
  - The fault tests keep the synthetic bars through env defaults.
- Rule: a new photo rule ships only after it passes the real-scan controls on actual pod shots.
## Nothing checked wind; bores had no UVs (minds, 12 Dec)
- Problem 1: masts, beacons and lofts were checked only for standing still, so a 3 m mast on a light footing passed. Fix: physics_gate wind(): drag 1/2 rho V^2 Cd A on every part in 8 directions, overturn and slide at x1.5, applied to things left out in all weather (a 25 m/s gale). Small hand things are taken in, so they are not checked.
- Problem 2: boolean bores take their faces from the cutter, which has no UVs. A 0.74 m pintle hole read in glb_audit as a UV stretch of 1e12. Fix: build.py cut() box-projects the cut mesh again. Any pipeline that drills with booleans must re-UV afterwards.

## 12 Dec: era V truck (vehicles/forms_late.py truck)
- Bottom-hinged drop sides/tailgates: put the hinge line under the deck edge and outside the straps (here 12 mm out, 30 mm down). On the deck corner, the outer straps swing round into the board ends as the panel drops to hang. Hinge knuckles off the deck edge carry it (within DOOR_HINGE_R of the axis).
- A door cut from a bevelled shell must stay clear of the bevel band (front edge 11 cm off a 9 cm corner radius); a cut through the curve left a white sliver.
- Cab seat hip about 0.75 m behind the dash, or dash switches fail reach. Adjacent bearers listed twice (xr+0.62 vs the midpoint) gave coplanar faces.
## Lashings on angled rods were drawn inside other parts (minds, 12 Dec)
- Problem: build.py wrapped a lash round part A's local z axis through A's origin. Rods given in absolute points (braces, guys, thongs) have their origin at 0,0, so the wraps were built at the world origin, hidden inside the post or footing. Every gate passed, because the wraps exist; you only see it up close.
- Fix: for a rod_path, wrap the segment nearest the joint point, along that segment's direction. New minds/closeup.py renders Cycles crops at each joint (walk-up distance) to check small parts by eye.
- Lesson: whole-object shots can't see fasteners. Look at joints up close after any change to how fasteners are drawn.

## 12 Dec: era IV coach (vehicles/forms_late.py coach)
- Turntable (fifth-wheel) steering: both front wheels steer about ONE vertical axis through the centre pin (mover steer=(0,0,1), steer_pivot), and the axle, bolster, lower ring and pole ride along as carries= on one wheel. Upper and lower rings coaxial with a 4 mm gap never touch while turning. Every fixed part below the front wheel tops must sit outside the swept circle (pin to the wheel's far rim, ~1 m).
- Rear wheels go behind the doors: a front-hinged door's trailing edge sweeps outward at the first degrees, into a wheel beside it.
- A holder feature (open_vessel) must not be sunk into another solid (whip socket in the box read "no floor"). A rail on a roof is not a holder: the roof fills the cavity and there are no walls.

## Spotless white steel in field shots (owner gap sheet, 12 Dec)
- Problem: the mooring mast read spotless white beside real masts. Cause: bare galvanised metal (metal 1.0, albedo
  0.42) mirrors a bright sky in the field shot, and nothing broke it up (no bolts, no wear); light concrete feet on a
  darker ground read pasted. Fix: outdoor structures are painted, weathered steel (scanned rusty_painted_metal, dark
  grey ~0.075 linear, rough 0.6, metal 0), site-bolted gusset plates at every panel point, darker dirty footings, and a
  sunlit plate (PLATE_DARK warned on meadow_2). Gate: the owner's OURS/REAL sheet; check the field shot by eye after any
  material change, the photo bar alone did not say "white".
## 12 Dec: renders read "too clean" beside real photos (owner gap sheet)
- Problem: quern, pot, dugout, mast, car and house all looked fresh out of the box: even colour, no grime in crevices, no worn edges, no soot or lichen.
- Cause: no pipeline gave surfaces a history of use. Scans carry micro detail but no object-level wear. Shader-only tricks are lost in glTF.
- Fix: tools/pipes/common/weathering.py bakes a wear layer into each LOD0's colour texture (presets stone/clay/wood/wood_wet/metal/paint/plaster/leather; key=value overrides; lichen_up<1 keeps used tops bare). Tiled scan UVs get their own 'wx' layout, and LOD1/2 inherit it by data transfer. props run.sh applies props.json "weather".
- Gate: none yet. Next: a cleanliness check in photo_ref (colour-variance and crevice-contrast ratio vs the real refs).
- (household room lab hhlab3x, 12 Dec) Indoor scene knobs barely move realness: best WARM 0.06 + 50 mm lens moved 3 real Poly Haven controls by only +0.2 z (-6.25 -> -6.02); meter, cream walls, fill within 0.1. Real scans themselves sit at -4.2..-8.8 in a room, so the fixed no-control bar (-4) fails real things. Rule for every indoor/interior pipeline (household, devices, buildings): give each item a real-scan control of its kind and judge at control - 0.5; don't tune the room to chase the bar.

### Weathering baked into clothes; thin parts baked "black" (wear thread, 12 Dec)
- Problem: after common/weathering.py, glb_audit failed a belt and a backpack strap with "69% texels near black, failed bake?".
- Cause: tiled scans are re-laid out with smart_project. Long thin parts pack into a few strips, so ~70% of the new image is never baked and stays black. Compression and mip-maps would bleed that black into the islands too.
- Fix: weathering.py fills the bake image with a magenta sentinel and bakes with use_clear False (the default clear wipes it to black); unbaked texels are then dilated from the baked colour, then filled with the mean (the asset thread's _fill_empty landed the same fix at the same time).
- Wear: make.py weathers every non-fur part before the idle/photo copies (leather preset for hide/leather/suede, a softer 'fabric' set for cloth; item "weather" overrides; WEATHER=0 off). Geometry is unchanged, so the fit gates still hold.
## Weathering bakes judged as black by the material audit (minds, 12 Dec)
- Problem: common/weathering.py bakes into its own UV layer ('wx', TEXCOORD_1). glb_audit's uv_masks always used TEXCOORD_0, so the empty atlas space around a thin rod's strip counted as 'near black' (58%, FAIL), although the render was right.
- Fix: uv_masks reads the UV set the base-colour texture names (texCoord). minds/build.py now weathers every part over 3 cm by its stuff: wood, stone, clay, metal, leather. Sun-greying and lichen go only on things left out, soot only on builds that hold a fire. WEATHER=0 skips it; on CPU it costs about 5 min per 15 parts.

## Weathering bake turned textures white / moving parts black (12 Dec, Highward)
- Problem: common/weathering.py made the tram and dock colour near-white (glb_audit "100% texels brighter"), and every
  mover (doors, hatch) a 98%-black image ("failed bake?").
- Cause: glass (Transmission / tw_clear) faces were baked into the shared colour image over the paint; and a mover uses
  only a corner of the shared atlas, while Cycles bake clears the rest of the target image to black.
- Fix: glass bakes into a throwaway image and keeps its own colour; the target starts as a copy of the source atlas and
  bakes with use_clear=False. Never re-weather an already weathered glb (names gain _wx twice; seed is the old bake).
- Gate: glb_audit (white/dark rules) on the weathered glb.

## 12 Dec: owner gap sheet, small car "clearly CG" (blobby body, flat paint, black smears, toy wheels, bare dirt)
- Blobby: one superellipse per loft station makes a pillow. Build a half profile instead: flat floor, sill radius, near-flat side with a slight bulge, a crisp shoulder crease at the belt, a straight tumbled-home greenhouse, a small roof-edge radius, a crowned roof. side_y/top_z must read the same profile (above the roof edge the side IS the edge, or glass widths collapse to 0).
- A SOLIDIFY skin thicker than the tightest edge radius folds inside itself, and EXACT booleans then treat the inside as solid (doors cut as solid slabs that hit the floor and dash). Keep the skin under the smallest radius (14 mm here).
- Flat paint: real car paint is a clear coat over a rougher (metallic) base. craft now bakes a coat map when the spec sets fit.clearcoat, giving KHR_materials_clearcoat in the glb (it survives lod.py).
- Smears: the craft grime's crevice term dusts the door shut lines pale or dark. For modern vehicles use fit.grime about 0.1 plus the shared wear layer (spec "weather", common/weathering.py) at low settings.
- Toy wheels: round torus tyres and jittered bar() spokes. Use tyre() (square shoulders, real sidewall height), tread grooves, straight machined sbar spokes, and a brake disc.
- Box lamps and bumpers: lay them on the skin with skin_sheet (housing, then clear lens). Keep sheets on one face; wrapped round a corner they crumple.
- Setting: the GROUND_PATCH fell back to dirt for unknown plate names. Use spec photo.env {GROUND_PATCH_TEX: asphalt_02 / worn_asphalt / cobblestone_01, FIELD_CONTACT: 0} and a street backplate (suburban_parking_area, urban_street_01, wide_street_01, cobblestone_parish_road).
- Door tops must sit below the roof-edge radius. Above it they tore, and once below it, pillar seals are needed for the stop rule.

### Clothes read as body paint: silhouette, folds, weave (wear thread, 12 Dec)
- Problem: after weathering, the clothes still read as CG. A tee traced the bust and navel, jeans hugged the calves, the tee hem wrapped between the legs like a romper, and the denim twill went soft.
- Causes:
  - Shells are offsets of the skin.
  - Fold noise was lost in the 14k-triangle decimation.
  - weathering.apply re-bakes the tiled scan into one smart-projected image (~1-2 mm texels).
- Fixes:
  - make.py convex(): each 2 cm slice of the torso and each leg is pushed OUT toward its 2D convex hull, like sewn panels. The shift is smoothed over the surface, otherwise the slices show as bricks. It fades out over the hips and near the armpits. Without the fades, the hem stood off the lap and tore when sitting (stretch 2.5-2.8, poke 0.9%), and side cloth met the hanging arm (sleeve_pit 0.6%).
  - Item key straight_leg: below the knee the leg keeps that share of the knee girth (jeans, trousers).
  - WEAR_TRIS default is now 28k. Shorts stay at 14k: their sitting stretch p99 rose from 2.40 to 2.6 on the finer mesh.
  - Tee hem raised 4 cm.
  - weathering.apply_vc (shared): bakes only the weathering multiplier into the colour attribute 'Col' (glTF COLOR_0). The wear material multiplies the scan by 'Col', so sheets and the game show it, and the exporter writes COLOR_0.
- Tried and dropped: a Blender cloth settle of the shell on the posed body. It gives real drag folds, but on a decimated mesh it crumples like wet paper. Even tuned, it made sitting fail (pokes, stretch). The code is kept as item key "settle" (off).
## Steam tank locomotive (vehicles, 12 Dec)
- Problem: smokebox door swept the front lamps; fire door swept the regulator handle; crew controls failed reach. Cause: two standing crew shared one 'footplate' use kind, so every control measured from the first point; lamps sat in the door's sweep above the running plate. Fix: distinct 'driver'/'fireman' use kinds (fit VERB maps them), lamps on the buffer-beam face below any door sweep, regulator between the gauges. Gate: motion/doors + fit reach.
- Problem: open_vessel bunker half-size, coal heap floating. Cause: open_vessel takes FULL sizes (cube size 1 scaled), not half. Gate: fit holder floor/walls check.
- Coplanar: frame plates ending flush with buffer-beam faces, a boiler ending exactly where the smokebox starts, a saddle as long as the smokebox: run one part a little INTO the other (frames 3 cm into the beam, boiler 2 cm into the smokebox, saddle 6 mm short each end).

## 12 Dec: "pods hung since 08:00" was a stale pod directory
- Problem: a thread read agole pipes/p44 and pipes/p45. Their status.txt files stopped at 08:33 and 09:47 on their first job, so it reported the shared pods as hung.
- Cause: those pods had been terminated (p44 stuck in Commons 429, p45 CPU-bound). Dead pods' dirs stay on the branch. The live pods were p46/p47, which report every 5 min.
- Fix: agole pipes/LIVE.txt names the live pods; always read that first. A pod is hung only if its OWN status.txt is more than 15 min old while the pod is still listed live (RunPod GraphQL myself.pods). Check with: git show origin/claude/project-thread-hukg42:pipes/<pod>/status.txt | head -2.
- (space, 12 Dec) Problem: the crew launcher was photographed lying on its side (p46 space3), yet its stand gate passed. Cause: a slender stack free-standing tips under 6 deg, so assembly.py's rest settle laid it down (rest_turn 92 deg); the stand gate then measured the lying record. Fix: launchers stand on a concrete launch mount with hold-down clamps (as real ones do); craft_gates adds 'upright' (rest_turn <= 5 deg) and reads flat slabs/pads by their whole base. Gate: any gate measured on a built record must first check the record rests as designed.

## Pack saddle (vehicles, 12 Dec)
- A carried thing with no animal is shown as kept: on its camp rack (rail at a back's height). fit 'packsaddle' checks panniers one each side, even, hung clear of the ground.
- Lid hinged on an outer edge: put the pivot on the box rim's outer corner, keep the lid's strap leaf on the lid edge only and the box leaf >= 1 cm under the rim, open a little past 90 deg (92): a strap leaf hanging below the lid or a 100 deg swing digs the lid edge into the box leaf. Gate: motion/doors.
- Rope loops beside a lid need >= 1 cm clear of the lid's end (the doors check flags a rope touching a shut lid as 'hits ... (shut)').

## Goods van + sliding-door stops (vehicles, 12 Dec)
- door_frames' stop rule now covers sliding leaves too (pushed 12 mm on past shut along the track, the leaf must meet its stop): a van door hung 4 cm off its stop passed every check before. On for vehicles; Highward sliders keep it off unless their spec sets fit.slide_stops true.
- A brake block touching a tyre is invisible to the rolling check (a turning tyre sweeps its own surface); wheel_fit's rest check catches it. Keep blocks >= 4 mm off the tread.
- Big painted plank bodies read as smeared slabs from the wood scan alone: cut 4 mm vee-grooves at the board pitch (one boxes_cut) on the body and on each door leaf.

## Craft on pads / mounts: the fit mass is the whole build (space, 12 Dec)
- Problem: adding a 107 t concrete launch mount under the launcher (to stop the rest settle toppling it) left the spec's fit.mass_kg at the rocket's 38.8 t; the fit check weighs the build's whole bill of materials, so it would fail on the pod. Fix: flag pad/mount/tower parts 'ground': true; space/finish_specs.ground_kg adds their exact mass (mass_craft_kg kept, idempotent). Any pipeline that adds a base, stand or pad to an item must add its mass to the spec the same way.
- Gate design: re-derive the physics from the BUILT parts (fins, grain, case, rail), not from the designer's numbers page: the sounding rocket's grain as first built held 8% less propellant than designed (closures took length), apogee 52 km vs 60; only the built-part gate saw it.

## Compartment carriage (vehicles, 12 Dec)
- A clear coat (spec 1.0 + coat map) on varnished WOOD ghosted the sky and the open doors across the whole body side and washed it pale: varnished wood = spec 0.5, rough ~0.38, no clear coat (keep the coat for car paint).
- Hinged doors cut from a wall (cut_panel) need a stop bead 3 mm inside the latch edge or the stop rule fails; matchboard grooves cut on the body must skip the door outlines and be cut on each door separately.

## Flat-bottomed boxes got no contact shadow along their long edges (12 Dec, Highward dock)
- Problem: paste_gate "no contact shadow under the base" (ground 8% LIGHTER) on the dock platform; raising CONTACT_AO changed nothing.
- Cause: prop_shot's contact decal puts a blob at every low vertex; a box plinth has only its 4 corners down there.
- Fix: prop_shot fills every low edge with points every rr/2 before rasterising (dock contact -8% -> +11%, PASS).
- Gate: paste_gate contact.

## Small indoor things judged on grass read too busy (12 Dec, Highward paper glider)
- Problem: photo detail z +6 vs real paper-aeroplane photos; swapping the ground scan (wood, sand, mud) got graded green by the meadow plate.
- Fix: spec photo.room {"room","place"} -> invent/run.sh field_shot uses household/room_shot.py (real room, table) and shoots that item's control scan in the same room.

## Huge crafted items: thin parts welded away, item clipped out of its own shot, joined scans painted over the atlas (12 Dec, Highward district island, 1.1 km tall)
- props/lod.py welded vertices at SIZE x 1e-4 (10 cm at 1 km): the 28 mm handrail vanished (physics rail 0 m). Crafted parts (no concept) now weld at <= 4 mm.
- prop_shot camera clip_end stayed at Blender's 100 m: a subject 2.5 km away rendered as empty sky. clip_end now covers the subject.
- common/weathering.py baked every material of an object into one image with the object's UVs: scanned shrubs joined in (own textures, UVs over all of 0..1) painted leaf colour over the keel. Materials whose colour image is not the object's main atlas (the image under most faces) now keep their own textures. The plaza's planters had the same fault.
- physics radial checks must scale with the plan size, heights with the height (an island scaled 0.3 % differently in z put the rail probe outside the deck).
## Planet: measure the shape against Earth, not just the look (space thread, 12 Dec)
- The planet passed its seam and land-colour gates while its oceans were 900 m deep (Earth 4.2 km; also broke the engines' ocean volume), 15 % of land stood above 3 km (Earth 5.5 %), land was 38 % by area (pixel quantile, not area), coasts were fBm-smooth (D 1.06 vs Earth 1.2-1.3) and the cloud mosaic was mirrored east-west, so every storm turned backwards. planet/planet_gates.py now checks hypsometry, land share, relief spectrum, coast dimension, tropical ice, cloud bands + storm turn, ocean colour; veyra_height.py remaps heights by rank onto Earth's hypsometric table and uses Hurst ~0.67 continents; cloudsrc.py flips north-south. Rule: any map taken from Earth and moved must keep its physics (a mirror flips rotation).
- Problem (12 Dec, planet rivers): rivers routed on noise relief branched like a comb (Horton ratio 5.8, Hack 0.49), wet noise hollows made 6 % of land lakes, and the first climate was far too dry (land mean 557 mm vs Earth 760; 44 % dry land vs 30 %). Cause: fBm relief has no drainage history; plain D8 routing carves straight 45-degree hatching; rain set by zonal means then dried further inland. Fix: planet/erode.py stream-power steady state at ~40 km cells where rain reaches the sea, Rho8 receivers (no hatching), sediment infill of wet hollows < 150 m (alluvial plains), all BEFORE the hypsometry remap so land/sea shares stay Earth's; climate.py upwind-coast rain x1.3 and 2,500 km moisture e-fold; rivers.py closes a dry basin only if a lake the size of its hollow can evaporate the basin's runoff. Gate: planet/hydro_gates.py (deserts, tropics, treeline, rain shadow, land mean rain, Koppen shares, endorheic 8-30 %, lakes 1-5 %, Hack 0.5-0.65, Horton 3-5.5) + tests/test_hydro_gates.py (14). Rule: a heightmap that will carry rivers must be shaped BY rivers; check the network laws, not only the height statistics.

## Tipper lorry (vehicles, 12 Dec)
- A part carried by another mover (a tail door hung on a tipping body) can't be its own mover yet: the checks move each node alone, so the body "hits" the parked door and its pins. Build carried panels as part of their carrier (here an open scow end with a low lip) until movers can nest.
- A feature point must sit on built geometry (a tipping body's point at the open top's centre is "nothing built"): put it on the rail.

## Steam road roller + wheel spin axis (vehicles, 12 Dec)
- motion_check / wheel_fit took a wheel's axle as its least-spread direction. A drum wider than ~1.4 x its radius (a roller's front roll) has its least spread ACROSS the axle, so the roll was spun about a radius and "hit" the headstock. Fix: keep the least-spread axis unless the rim is clearly not round about it (roundness CV > 0.05 and another axis < half that). A pure "roundest axis" pick broke the motorcar and bus wheels (spokes and hubs): always rerun the full fault suite after touching a shared check.
- A three-roll machine needs its own fit branch (front roll across the middle, a driving roll each side); strakes proud of the rear rims lift the front roll off the ground: raise the rear centre by the strake height.

## 12 Dec: Pillow RGBA resize on premultiplied data (effects)
- Problem: smoke, dust and steam cards showed bright specks and a hard ghost box around each card in context shots.
- Cause: Pillow's resize treats 'RGBA' as STRAIGHT alpha. It premultiplies, filters, then divides by alpha again. Flipbooks whose RGB is already premultiplied (emissive/alpha-weighted) get divided by a tiny alpha, so colour explodes at soft edges.
- Fix: resize premultiplied arrays per channel as 'L' (effects/backplate.resize_premult, with a planted-fault test on 5p68ll). Straight-alpha renders are fine with RGBA resize: Blender PNGs (scatter/cards.py leaf cards, checked) and Poly Haven alpha maps. Know which kind your array is.
- Gate: lint_pipes W3 flags an RGBA Pillow resize in any file that handles premultiplied/'RGBa'/associated-alpha data.
- Problem (sound, 12 Dec): the long-awaited pod refs job crashed in 10 s (KeyError 'ref' on new synth_only cues, plus a check I added that read cue['ref']), and the round jobs after it ran on no references, burning the pod turn. Cause: pod-only scripts (Hugging Face, CLAP) were never run on CPU, only unit-tested piecewise. Fix: tests.py runs refs_pod.py end to end on CPU with stub huggingface_hub/transformers/requests modules on PYTHONPATH (the test fails on the old code). Rule: every pod-only script gets a stubbed CPU dry run in its tests before it is queued.
- Problem (12 Dec, planet night lights): lights were 9,000 random dots weighted by coast distance and |lat - 32|, an even dust with no regions, and a log-free normalisation clipped every big city core (lit clusters then broke the city-size law: Zipf 0.78). Fix: planet/settle.py places 20,000 towns from carrying capacity (Miami-model plant growth, irrigation beside big rivers, coast/river access, density falling with height), Zipf sizes, 45 % satellites near larger towns, faint corridors; light stored log-compressed with no clipping. Gate: planet/lights_gates.py (Zipf of lit clusters, coast 25-60 %, rivers >= 1.5x, lowland, sparse deserts/tundra, lit land 0.5-10 %) + tests/test_lights_gates.py. Rule: measure power laws on LINEAR quantities; a clipped or log-stored map must be inverted first.

## 12 Dec: per-pod jobs skipped as "done by another pod" (setup, then comfy)
- Problem: p48/p49 never started ComfyUI, so nature6c failed with "ComfyUI did not start" (no comfy.log).
- Cause: boot.sh skips untagged lines that any other pod has done. 'setup' had already been made per-pod, but 'comfy' (which starts the server) had not.
- Fix: boot.sh treats setup and comfy as per-pod and runs comfy right after setup, before any job; neither moves the round-robin. Any new line that sets up the pod itself must be added to that list (or tagged @pod).
- Problem (12 Dec, orbital station p48): world gate FAIL, 19 coincident face pairs. Cause: shared fastener geometry in invent/assembly.py: (1) every pin/axle shank started flush with its head's outer face (two coplanar caps facing out); (2) hinge pins ended flush with the parts they pass through; (3) hinge leaves were axis-aligned along x whatever the hinge axis, so on a y hinge both leaves overlapped in one plane, and on tilted hatches they only touched the hatch by luck (a 0.8 m leaf). Fix: shank starts inside the head, pin ends stand 0.15 d proud, leaves are oriented on the axis and reach the nearest surface of each part. Also craft texture size 4096 for anything >= 6 m (station 64 m at 2k: crop detail z -2.3). Gate: qa/coincident.py on every crafted spacecraft locally (all 9: 0 pairs). Rule: run coincident.py on a local craft build before queueing.

## 12 Dec: one 1 km item, one atlas (highward district island)
- Problem: the island's deck baked black, and benches/planters on it baked to mush; WIP renders also showed dark wedges and striped streets.
- Cause 1: highward revolve() with profile points on the axis (r = 0: discs, tips) made n coincident verts + zero-area quads; recalc_face_normals then flipped whole discs (paving faced down, baked from below).
- Cause 2: craft.py packs every part at one texel density; ~250,000 m2 of keel cladding took the atlas, leaving ~1 px per metre on the 7,000 m2 deck.
- Cause 3: a quick Blender scene that imports a pipeline glb gets LOD0, LOD1 and LOD2 on top of each other (wedges, stripes).
- Fix: revolve welds the axis and dissolves degenerate faces before recalculating normals; craft.py scales bake UVs by material tw_texel (keel materials 0.1); every scene/composer drops *_LOD1/_LOD2 on import (highward/district/compose.py).
- Gate: look at a flat top-down render (orthographic, white sky, LOD0 only) of any big deck before judging it in a perspective shot.
- Problem (same day): after planting trees on the island deck, the rail-cut planted fault stopped being caught. Cause: the trees stood taller than the spec size, so lod.py scaled the whole 1.1 km build down to it and the deck sank 1.2 m out of the test's fault box. Fix: anything on a deck stays under the spec's height; check the LOD glb's bbox top equals the spec size before trusting fault boxes.

## Black panels from parts with no material (craft, 12 Dec)
- Problem: carriage doors baked black (red/black blotches at low bake sizes). Cause: cut_panel copied the body BEFORE finish() gave it its material, so the door parts had no material slot and the bake wrote nothing there. Fix: material on the body before cutting panels from it. Gate: craft.py now stops (CRAFT_NO_MATERIAL FAIL) if any part has no material, and prints CRAFT_ATLAS (packed atlas one tile, no stacked islands).
- A low-res CPU bake (256 px) shows margin bleed as coloured patches on small islands: judge texture defects at >= 1024 craft / 2048 lod before chasing them.
## Crossing car + door audit (space, 12 Dec, PR crossing car)
- Problem: solid 'plank' and 'rod' parts weigh as solid metal (a 10 cm alloy floor plank = 1.1 t, a d 0.2 axle = 205 kg each). Cause: assembly.py masses every part as solid volume x density. Fix: give sandwich floors, bottles and instrument boxes their real MEAN density (honeycomb 250, full fibre bottle 850, console 450) and size fasteners to real shafts. Gate: compare assembly.json mass_kg with the design's mass before trusting any range/tip number.
- Problem: lathe wheel with a 0.1 m bore + 50 mm axle = "axle does not reach part". Fix: wheel bore just under the axle radius.
- Problem: item_requirements 'contents' written as a list crashes use_gate (it calls .items()). Fix: {kind: count}.
- Problem: crafted assemblies bake to one material, so glb_audit 'albedo' (>= 50% texels above linear 0.3) sees concrete 0.42 / white hull 0.70 tints as a raw painted scan. Fix: aged concrete ~0.33, painted hulls mid-tone; check qa/glb_audit.py on the local glb before queueing.

## Planet disks vs telescope photos (space, 12 Dec, p49 space6)
- Problem: red planet full view rank 0.09 (gibbous 0.64) though colour/luma z were fine. Cause: disk filled 88% of the frame (planet photos ~60%), seen exactly equator-on so the caps were limb slivers, and half the disk one uniform grey lowland. Fix: render_body TILT_DEG (pole towards the camera) + FILL per body (bodies.json view_tilt_deg/view_fill), patchier dust with warmer dark ground. Gate: photo_ref rank on the full view (re-run space6b).

### More body types (child, teen, tall, heavy, elder; wear thread, 12 Dec)
- Children: the clips carry an adult pelvis height. make.py multiplies the pelvis location track by the armature's tw.pelvis_scale, read from the body glb's extras.
- Silhouette-bridged cloth under the bust kept the lower-spine weights of the skin it was cut from. When the elder woman's torso flexed in Jump_Start, her bust entered it (tee/coat poke 0.54%; 1.5 mm more ease made it worse, 0.62%). Fix: reweight_bridged blends cloth moved >3 mm off its skin toward the weights of the skin now nearest (fully at 1 cm). It applies to tops only: on trousers it made the seat tear when sitting (stretch 2.5).
- Jeans need weight_smooth 3 for child 8 (sitting stretch 2.43 -> 2.20).
- Open: elder woman hide coat sleeve_pit 0.56% (limit 0.5%); pit_frac 0.30 didn't change it.
## Land colour must follow the planet's own climate (planet, 12 Dec)
- Problem: surface.py picked Earth Blue Marble patches by latitude, height, ruggedness and coast distance only, so a rain-shadow desert on Veyra could get rainforest patches. Fix: run climate.py on BOTH planets' heights (same model) and add log aridity + cold-month temperature to the tile match (aridity weighs most). Gate: biome_gates.py, per Koppen zone (A, BW, BS, C, D) luma within 20 % and green excess within 0.02 of the same zone on Earth, deserts brighter and less green than the tropics; surface_gate.json 'biomes'. Smoke-test surface.py on a synthetic Earth at 2048 (tile size now scales with width: 64 px at 8192).
- Problem (sound, 12 Dec): the refs job sat on ONE cue (knap_flint) for over an hour, and two earlier pods ended inside it. Cause: 4 Commons queries x 40 results, files up to 60 MB, 5 retries with up to 60 s waits, all unbounded. Fix: per cue at most COMMONS_MAX (24) files under 15 MB, a COMMONS_S (360 s) budget, stop after 3 failures in a row, 3 retries up to 20 s; the stubbed CPU dry run plants a Commons that refuses every download. Rule: every network fetch inside a pod job needs a count, size and time budget, and a log line when the budget is used.

## Boats must float upright and a lifeboat must right itself (vehicles, 12 Dec)
- Problem: boat fit only checked draft and freeboard; nothing proved a hull floats upright, and a rescue lifeboat's defining feature (self-righting) was unchecked. A boat on land also failed world_rules stable/settle (balanced on its keel).
- Fix: vehicles/stability.py: rasterise every LOD0 surface onto voxels, flood from outside, what water can't reach = buoyant envelope (shut doors with real 3-4 mm gaps seal at the voxel step); heel 5..175 deg both ways about G, GZ from the submerged centroid. G = parts' own volume centroids (fit_vehicle, not the voxel sign test which misses thin walls) + spec extra_kg with 'at' (each must lie inside the envelope). Spec fit.stability {range_deg 30|180, payload_at}. Passing boats get tw.held_by 'water' + tw.draft_m; world_rules treats 'water' like 'buoyancy' (stable/settle NOTE).
- Gate: tests/test_stability.py (boxes: rights / weight high capsizes / open roof floods / sinks), tests/test_stability_real.py (built lifeboat: as built OK, weights raised capsizes at 50 deg, FIT_OPEN=aft_door floods and capsizes at 105 deg). FIT_OPEN=panel,.. measures with panels left open.
- Lifeboat gotchas: hatch wells cut flush with the coaming were coplanar (inset 15 mm); a door stop flange must sit 3 mm behind the door's inner face and be held by a backing strip outside the door's outline (the wall's inner face is the door's plane); a towing post placed on a hatch lid blocks it.
- (sound, 12 Dec) Audio refs follow the photo refs: Openverse audio search (api.openverse.org/v1/audio, license=cc0,by,pdm, Wikimedia-hosted results dropped) is now refs_pod.py's default extra source; REF_SOURCE=commons tries Commons search first. Match need_title against title + tags (Openverse titles are often bare file names).

## Eddy currents in the door crossing + land cover (space/planet, 12 Dec)
- Problem: the crossing car failed minds' eddy gate (6.9 kN drag vs 6 kN push). Cause: solid aluminium saddles and posts plus a hatch disc measured at 2r instead of its thickness. Fix: non-conducting glass-fibre saddles and posts (bolted with bronze), plate thickness from the part's own 't'/'wall'. Gate: craft_gates crossing 'eddy' runs minds physics_gate.door with the BUILT metal list (thickness capped at skin depth by minds) + 'traction' (push <= 0.6 m g). Big solid conductors in a moving field = heat and drag; use thin skins or non-conductors.
- Land cover (planet/landcover.py): Whittaker classes from climate.py, shares gated against MODIS/FAO land cover with ranges for another continent layout (desert share on Earth is half one continent block); 'follows_rain' and 'coherent' catch forest in dry land and salt-and-pepper classes.

## Pod Blender has no Pillow (minds, 12 Dec)
- Problem: minds7a on p48 built nothing: every build.py stopped at `No module named 'PIL'` (CPU runs use a bpy venv that has it).
- Cause: /workspace/blender's bundled python lacks Pillow.
- Fix: run.sh pip-installs pillow into that python when `import PIL` fails (as the scatter jobs do inline).
- Gate: none; read the first pod log of any new Blender script for import errors.
## Rotors are movers that spin; helicopter checks (vehicles, 12 Dec)
- New mover kind 'rotor' (pivot = shaft point, axis = shaft): motion_check spins it one full turn over the second (6 deg a frame) against every part and mover; craft splits it to its own node (movers.json kind rotor + rpm), fit writes tw_hinge {spin: true, rpm}. Propellers on older aircraft are still fixed parts: make them rotors when those forms are next touched.
- Helicopter fit: both skids bear >= 1.5 m, main-rotor tips >= 2.0 m off the ground (walk under the disc), disc loading 15-35 kg/m2 (all-up mass / pi R^2).
- Gotchas: primitive_cone_add turned 90 deg about Y puts radius1 at the -x end (a fat tail boom end); a hinged door's swing sign: hinge on its front edge on the +y side opens out with a NEGATIVE angle about +z; a stop bead behind a door on a rounded section must stay on the flat part (the skin turns in near the roof corner and touches the door).
- Faults added: lifeboat_door_swings_in, lifeboat_hatch_lifted, heli_main_rotor_low, heli_tail_rotor_into_fin, heli_pilot_door_swings_in (52 in all, each caught for its reason).

## Atlas fill 8-12% on crafted items (12 Dec)
- Problem: CRAFT_ATLAS showed most of every baked texture empty; long rope/rail strips and Blender's default SCALED pack margin wasted the space (balloon 0.098).
- Fix: craft `_split_strips` cuts long strips and over-wide islands, PCA-rotates thin diagonal islands; pack_islands margin_method='FRACTION', margin=0.001; material tw_texel shrinks long plain strips (hemp 0.3).
- Gate: craft prints `CRAFT_ATLAS_FILL x OK|LOW` (LOW < 0.35). Balloon 0.48, carriage 0.65, lifeboat 0.70.

## Gas balloon (12 Dec)
- Crown opening: delete the sphere's pole vertex, never boolean-cut a closed sphere (leaves an inner tube wall the valve hits).
- Flat rings need hring (ring() stands in x-z by default).
- Standing crew: reach measured from use point +0.95/+1.4 m (fit STAND_KINDS_, spec stand_kinds).
- Lift gate: envelope voxels x (1.205 - gas density) minus measured mass and payload must be > 0.

## Biplane photo run FIX (vehicles53, 12 Dec)
- Problem: object saturation 0.66 vs real <= 0.47 (warm tan "doped" fabric went orange in the studio); parked pitch 1 deg on a 1.2 m pole tailskid (reads as floating).
- Fix: paler, greyer linen target (0.5,0.45,0.32), near-straight lower longerons + 0.28 m skid -> parks tail-down 7 deg. Local studio sat 0.41.
- Gate: check obj_stats(strict=False) on a local studio shot before queueing any painted/fabric vehicle.

## Speedboat + rotor strikes (12 Dec)
- boxes_cut with OVERLAPPING boxes joined into one cutter emptied the whole hull (EXACT boolean): cut overlapping wells one box_cut at a time.
- Wells under hatch coamings: inset 15 mm (flush walls = coplanar faces). Consoles/boxes standing on a floor start 5 mm inside the sole, never at the floor height.
- motion_check rotors: a prop hub touching its gear case at rest exempted the whole body; now only the body faces touched at rest are the mount, any other face a blade reaches is a strike. Park props with no blade by the skeg.
- bmesh vert .co after bm.free() -> ReferenceError: copy coords first. chain.sh deletes raw_5.glb before craft so a crash can't reuse an old model.

## Fresh-metal copper reads white under the sky (minds, 12 Dec)
- Problem: a large copper earth plate on the ground rendered pink-white in a close-up (sky reflection on f0 copper).
- Cause: copper/bronze drawn with fresh-metal reflectance; real copper in air grows a cuprite skin within weeks.
- Fix: minds build.py default finish 'tarnished' for copper/bronze/brass (f0 x (0.62, 0.48, 0.42), rough >= 0.5); finish 'bright' opts out.
- Gate: closeup.py eye check; whole-object colour gate on the pod.
## Multi-vehicle pod jobs hit JOB_TIMEOUT (12 Dec)
- vehicles51b/52 (4-5 vehicles each) were killed at the 1 h JOB_TIMEOUT mid-run: queue ONE vehicle per job line.
- Photo refs: Commons/Openverse refuse the pods; every vehicle spec's photo query and control_query now ends in Open Images alternatives (' | oi:Boat', ' | oil:Biplane ...').

## Propeller plane (12 Dec)
- Rotor strike rule v2: a rotor may touch its mount only within 0.22 x its radius of the shaft (ROTOR_HUB_FRAC); any blade face farther out touching anything, at rest or turning, is a strike (a loft's end cap is ONE polygon, so "faces touched at rest" exempted the whole cowl front).
- Lay a blade along +y, then rotate it to its angle: offsetting by the angle AND rotating by it doubles the angle.
- Wheeled vehicles with a wide footprint (wings) pass settle only by com margin >= 3% of the extent inside the wheel triangle: mains well behind the centre of mass.
- Lift struts must start outside the door's swing (ahead of the front hinge), not on the door side.
- Long flat stripes on a tapering body stand off the skin: lay short pieces that follow the taper.

## Submersible (12 Dec)
- Pressure-hull gate (fit, form submersible): rays from the sphere centre measure the steel wall (median; rays stopped by crew gear dropped: keep first hits >= 0.93 x the 90th percentile) vs rated depth: yield p r/2t and knocked-down buckling 0.37 E (t/r)^2, SF 1.5. Feature point on the wall + to_centre offset (a feature at an empty centre fails "nothing built").
- Free-flooding fairing = open-bottom skin, so only the sphere, foam and pods count as envelope; dive check = reserve buoyancy 2-15 % (ballast to flood).
- extra_kg 'at' fractions are of the FIT model's bbox (mover nodes excluded), not the craft dump's.
- A '# comment' added in the middle of a one-line statement swallowed the rest of the line (strobe never built): put comments only at line ends.
- Thruster blades must turn INSIDE the duct ring, motor pod behind them.
## Solid blocks weigh like solid metal (space, 12 Dec, p52 space8)
- Problem: moon lander built at 53 t vs 4 t design (descent stage = solid 17.8 m3 lathe); rover x8.9 (solid plank floor, 18 cm axles), relay satellite x2.7 (solid bus), station truss 41 t. Cause: assembly.py masses every part as solid volume x density. Fix: hollow shells get 'wall'; floors, trusses, buses, packs carry their MEAN density (honeycomb 250, lattice truss 140, bus 220, battery 1000); axles sized to real shafts with wheel bores to match. Gate: craft_gates 'mass' (built 0.4-2x design) on every craft.

## Photo queries must name the material, not an object (minds, 13 Dec)
- Problem: pod minds8b judged bone crops against black clarinets and hide crops against drum kits.
- Cause: the 'oi:Flute' and 'oi:Drum' alternatives I added in PR 170 are Open Images object classes, so they return whole modern objects.
- Fix: use 'oil:<label>' image labels that name the stuff itself (Bone 94 photos, Leather 812, Hardwood 584, Rust 98, Granite 47, Bronze 82, Copper 48, Rope 538, Glass 3368). Hide, Wax, Resin and Salt have no label: use the nearest real stuff (Leather, Amber) or text only.
- Gate: none automatic. Look at an OWNER_ sheet once before trusting a new query.

## Weathered copies are named after the part (minds, 13 Dec)
- Problem: common/weathering.py names each copy '<material>_<part>_wx'.
- Effect: a thread-covered wire part called 'wire_back' became 'bast_fibre_wire_back_wx', and glb_audit failed it as bare metal at metalness 0.
- Fix: give a dielectric cover its own material name holding a NONMETAL_OK word ('<stuff>_insul').
## Airliner: plug doors, curved stops, fan tip gap (vehicles, 12 Dec)
- Plug doors: mover(plug=(dx,dy,dz)) pushes the door straight out for the first 25 % of the travel, then swings it (open_deg) about its hinge carried out with it; hinge line on the door's outer face, swing ~170 deg so it lies along the fuselage. motion_check, door_frames, craft movers.json and fit tw_hinge (plug_gltf) all read it.
- Stops inside a CURVED skin: flat strips placed from the analytic circle cut through the door at top/bottom (solidify thickness is along the normal, so the y-offset grows with slope; the loft is a polygon). Place each stop by a ray from the cabin centre line onto the door's own inner face, then 12 mm in, as short straight rods that chord the curve.
- Windows on a sloping skin must be tilted to the skin normal, or the lower half sinks in (half-moon windows).
- Nose realism: a circular nose put the windscreen on the roof. The crown must break steeply at the windscreen (monotone-cubic crown drop), keel low, cabin floor ~1/3 up, pilot eye mid-windscreen; the tip needs a minimum section radius or the loft ends in a flat slit.
- A planted fan-off-centre passed: blade tips had a 16 cm gap (nacelle solidify grew OUTWARD from its 1.0 R face). Measure the casing's real inner face; tips 2 cm inside it. The pylon then poked into the fan disc: keep pylons behind the fan.
## Truck FIX on the pod (vehicles54, 12 Dec): dark and toy-like
- Object luma 0.06 vs real >= 0.10, plus contrast/detail z ~-2: paint (0.03,0.07,0.045) + grime 0.5 crushed it, and the bed's rough_wood at scale 1.0 showed giant cartoon knots. Fix: paint (0.09,0.15,0.10), grime 0.25, timber weathered (0.24,0.19,0.135), wood scan scale 2.2 / contrast 0.45. Local studio luma 0.12. Check obj_stats on a studio shot before queueing.

## Frame-filling material crops vs whole real photos (minds, 13 Dec)
- Problem: every minds material crop scored contrast z -3.6 to -4.3 against real photos of its stuff (Open Images labels Bone, Leather, Glass). Whole-object shots of the same build scored about 0.
- Cause: invent/crops.py fills the frame with surface, but real photos show the thing with its edges and surroundings.
- Measured effect of matching the framing (each ref cut to its centre 35% square): leather moves to within 2 sd, bone to -2.6, glass to -2.4.
- What is left is the build's own flatness. Bone look contrast 0.35 -> 1.0 brought detail from -1.4 to -0.7.
- Proposed for qa/photo_ref.py (asset thread): judge crop items against centre-cropped refs.
## Cruise ship (vehicles, 13 Dec)
- Built from the coaster's hull code (cruiseship() generated from cargoship(): holds/cranes out, three passenger decks + sun-deck house + pool + bridge forward). Boot topping must follow the NEW loaded draft (cargo boot_z 5.6 painted most of a 2.8 m-draft hull red).
- Tall superstructure on a uniform-density envelope put G high: loaded GZ went negative at 5 deg. Real ships carry machinery and ballast low: extra_kg 300 t at z 0.06 with lower density keeps the same mass and gives GZ > 0 to 50 deg.
- Davit arms turning about their own root: the root's cap circle sweeps inward by r*sin(angle); keep the root r + 3 cm off the wall (fixed foot plate fills the gap, made BEFORE the mover's n0 so it doesn't move).
- A wall at |y| > 0.4 x beam inside the middle half is read as the ship's side by the freeboard check: keep the superstructure inset.

### Wearables, 13 Dec: hole filling by side count capped sleeves; colours from scans
- Problem: every long sleeve was closed at the wrist, so cuffs had no edge and hands came out through a lid. Cause: `holes_fill(sides=24)`, meant for pin holes, also matched the coarse envelope's wrist ring, which has fewer than 24 sides. Fix: fill a hole only when its perimeter is small (`fill_perim`, 8 cm). Gate: cuff_gather prints its point count; 0 means the edge is missing. Applies to any pipeline that fills holes after a cut.
- Problem: jeans and tee read as electric-blue felt outdoors. Cause: the denim scan colour was used as-is, and the tee was given a light slate albedo. Fix: grade the scans to measured real garment colours (worn indigo ~0.046,0.058,0.092 linear; navy ~0.032,0.036,0.052). The pod colour_gate is the check.
- Pod jobs: the pod kills any job after 1 h (JOB_TIMEOUT). Wear photo jobs use PHOTO_FAST=1 (2 clips, no world or sleeve gates; those pass on CPU first).
## Colour sweep before pods (vehicles, 13 Dec)
- Studio obj_stats on all 25 local vehicles: tipper had the truck's exact failing colours (paint 0.03/0.07/0.045 + grime 0.5) -> given the truck fix. Grime >= 0.5 on dark paints is what crushed the truck's luma: goods van, roller, coach grime cut to 0.3-0.35; motorcar maroon raised to (0.16,0.045,0.035). Queued jobs pick these up (boot.sh re-fetches src per job). Sweep: /tmp/lv/sweep/one.sh (prop_shot studio + colour_gate.obj_stats).

## 13 Dec: atlas mostly empty on big crafted items; audit judged tiny parts on their texture's empty space (highward)
- Problem: island/plaza atlases used 8-12 % of the image (CRAFT_ATLAS area); the plaza's weathered dock gate failed glb_audit 'dark' (69 %).
- Cause: pack_islands scales all islands by one factor, so the longest island (a 1 km rib, a 96 m paving disc) sets the texel density. Separately, glb_audit fell back to the WHOLE image when a material's UV mask covered < 2 % of it: a weathered mover gets its own copy of the atlas, so its tiny mask was dropped and the copy's empty space was judged.
- Fix: craft.py spec fit.uv_cell (metres) regroups faces into cell-sized islands before packing (island 0.12 -> 0.58, plaza 0.08 -> 0.55); glb_audit keeps any mask with >= 16 texels.
- Gate: CRAFT_ATLAS_FILL LOW in craft.log means set uv_cell (or tw_texel on huge plain surfaces).

## Furnishing big buildings timed out (13 Dec, Highward tower, 712 slots)
- Problem: buildings/furnish.py ran past the pod's 1 h JOB_TIMEOUT on an 8-storey tower; tower physics never ran.
- Cause: one glTF import per slot, plus `view_layer.update()` twice per slot: each update re-evaluates the whole scene, so the loop went quadratic (~1 s a slot at 11k objects).
- Fix: import each item once, place linked copies (`obj.copy()` shares mesh/material/image), take bounds from the import pose, no per-slot depsgraph update: 712 slots in 55 s on CPU (patch handed to the buildings thread). Split the tower job: FURNISH=0 (shell + gates + physics) runs on its own.
- Rule: never call `view_layer.update()` inside a loop over hundreds of objects; compute what you need from stored matrices.
## Orbital craft fell over in their photo (space, 13 Dec)
- Problem: p56 space9 relay satellite shot lying on its side (passed every physics gate); the transfer ship also tipped 103 deg locally.
- Cause: assembly.py's rest settle drops every build on the ground: the relay stood on its thruster bell tip, the ship on its lower radiator edge. Only rockets/landers had an 'upright' gate.
- Fix: relay gets its launch adapter ring (real flight hardware round the bell); ship gets ground=True handling stands. craft_gates now applies 'upright' (rest_turn_deg <= 5) to every craft. Also: finish_specs no longer overwrites the relay's own colour query (gold foil judged against white painted steel), and a big panel's default bevel (0.15 x min size) made a 1.8 m box a soap bar: set bevel per part.
- Gate: craft_gates 'upright' on all crafts.

## A "pass" against the wrong subject (space, 13 Dec)
- Problem: the Milky Way core passed the photo bar (p42), but the owner sheet showed its REAL refs were Andromeda/nebula photos, and ours read as smoke beside real core photos.
- Cause: Commons 'Milky Way' hits include other galaxies; on_topic had no negative captions for them. Our glow was smooth fbm: real wide-field photos resolve most of the glow into faint stars (grainy clouds), with strong dust complexes and a flattened bulge.
- Fix: run_stars.sh 'not' captions (the Andromeda galaxy, spiral galaxy seen from outside, nebula close-up). stars.py: STAR_GRAIN 0.45 of the glow as Poisson-counted faint stars per pixel (flux kept), stronger off-lane dust, boxy bulge 12 x 6.5 deg.
- Gate: always LOOK at the OWNER sheet's REAL panels before reporting a pass; a ref set of the wrong subject makes any verdict meaningless.
## Wrong reference photos (13 Dec, owner: "some times you are comparing with wrong photos")
- Problem: REAL sets held Andromeda for the Milky Way, a 2.27 m throne for a dining chair, a CG armchair, archers for a bow, clarinets for bone.
- Cause: on_topic only asked "photo of <first query alternative>" vs a few generic captions; no outlier check; drops were silent.
- Fix: qa/photo_ref.py relevance() runs before scoring: the item's own name counts as the subject, and renders, scale models, giant monuments, and people using the thing count as off-topic. Refs far outside the rest of the set (robust z < REF_OUTLIER_Z, -2.5) are dropped. Every drop is logged as REF_DROP and saved under refs_dropped in photo_ref.json. REF_RELEVANCE=0 restores the old filter.
- Gate: before tuning anything to a photo score, read photo_titles and refs_dropped. Add item 'not' captions for known look-alikes (e.g. 'the Andromeda galaxy' for sky_band).

## Nebulae read as red cotton wool (space, 13 Dec)
- Problem: by eye our emission nebulae were an even field of pink clumps filling the frame, unlike any H II photo.
- Cause: emission used the cold gas's log-normal density squared (huge clump contrast); the cloud filled the box; dust normalised by a median that included empty sky; 600-direction front gave faceted shadow cones; field stars all similar.
- Fix (nebula.py): ionised gas pressure-smoothed (smooth3, ~1.5 vox) while dust and rims stay sharp; finite cloud (cloud_r 0.85); dust tau scaled on cloud columns only; 2400 directions + 3 deg soft front; box-edge fade; faint-heavy field star brightness.
- Gate: nebula_gates (size, layers, dust on cloud columns) PASS both; photo bar on the pod (space13).
## Steam tug rebuilt against real refs (owner review, 13 Dec)
- Owner: the era VI "steam tug" failed (realness -1.7): it was the plankboat form stretched to a 30 m cargo steamer (thin L/B 4.5+, wooden-looking houses, a funnel whose buff scan read as cloth). Rebuilt as form 'steamtug': short beamy riveted steel hull (28 x 7.6 m), strong bow sheer, rounded counter, solid bulwark with teak capping, rope fenders and bow pudding, painted steel casing with portholes, small teak wheelhouse, tall raked buff funnel with black top on smooth painted metal, cowl vents, boat on davits, towing hook (mover) and two towing arches, pole foremast.
- Refs: spec photo 'subject' + 'not' captions (toy boat, model ship, modern diesel tug, cargo ship, sailing ship, painting...) feed photo_ref's relevance gate; read refs_dropped/photo_titles before tuning to a score.
- Boat lofts: put the gunwale line at the section centre and drop the hull with min(0, sin a); (0.5+0.5 sin a) made a flat raised blob.
## Coach rethink (review: toy-like box body, 13 Dec)
- The cabin was a bevelled cube. Now a loft: sides swell to a waist rail and tuck in below it, the underside sweeps up at both ends, the roof arches across; hollowed by an inner loft (EXACT boolean), windows/doors cut with y ranges deep enough for the curved wall, glass placed at the wall's local y, door stops by ray onto the door's inner face. Waist moulding split at shut lines with 4.5 cm clear of the hinge (the door's piece swings back through the fixed piece otherwise). Front boot is a loft too.
- Muted bright reds read PINK under sky light; a coach green (0.07,0.13,0.09) gave luma 0.105 / sat 0.30. Interiors inside a tucked body must be narrower (benches/floor cloth poked through at the floor line).

## Pod fit used the wrong script for new vehicle forms (13 Dec)
- Problem: steam tug pod run (vehicles81) got FIX "fit: no fit"; refs were right (relevance gate dropped sailing ships, diesel tugs, models).
- Cause: invent/run.sh routes forms to fit_vehicle.py / KEEP_POSE by a hard-coded regex; 'steamtug' and 'cruiseship' were missing, so fit_body.py ran and crashed (KeyError solid_share).
- Fix: added both; vehicles/tests/test_run_forms.py fails when any forms.py dispatch name is missing from run.sh or fit_vehicle.py.
- Also: bpy transform_apply(scale=True) still applies LOCATION (default True): pass location=False, rotation=False or parts land rotated about the origin (cart boards).

## FFT blur rings round point sources (space, 13 Dec)
- Problem: a scipy-free FFT Gaussian (sigma 0.9 px) on comet star fields gave dashed bars round every star after the asinh stretch.
- Cause: at sigma < ~1.5 px the Gaussian is still ~2 % at Nyquist: the cut spectrum rings, and an asinh stretch on a dark sky lifts the 1e-3 lobes into view.
- Fix: separable spatial kernel (3 sigma, edge-padded) for small sigmas; FFT only for wide blurs.
- Gate: look at a full-res crop round bright stars after the display stretch.

## Comment swallowed a material, again (space station, 13 Dec)
- Problem: station solar wings had no 'solar_cells' material (fell back to a default); found while adding hull detail.
- Cause: a dict entry written after a trailing '#' comment on the same line (same class as the 12 Dec stars bug).
- Fix: one material per line. Station also gains blanket seam straps, wing hinge battens and radiator coolant tubes (p48: plain white tubes, detail z -2.3).
- Gate: space tests SpecMaterials (every part/fastener material defined in the spec or assembly MATS).
## Vehicles too dark on pods; colour sweep round 2 (13 Dec)
- Problem: pod colour gate: loco 0.06 < 0.11, pack saddle 0.06 < 0.17 (sat 0.54), goods van 0.05 < 0.13.
- Fix: muted paints (keep R/B <= ~1.7 in linear: R/B 2.2+ still reads sat 0.55-0.6), light weathered roofs (canvas 0.11-0.12, not 0.035-0.05), canopies painted not black, orange 'oak' tint swapped for a grey-brown _mat timber. Local studio obj_stats now: loco 0.121, goods van 0.129, carriage 0.125, pack saddle 0.163, motorcycle 0.120, roller 0.099, motorcar 0.081 (still low).
- Gate bug: colour_gate.sheen_check read specularFactor 1.0 beside craft's per-part sheen map; it now multiplies by the map alpha (p99).
- Use points: a 'stand' point's z is the FEET (ground), not hip height.
- (sound, 13 Dec) The per-cue refs cache looked in results/sound/refs/<cue> but the pod job writes $R/refs/refs/<cue>: the unit test had used the path I THOUGHT the pod used, so it passed while the next pod would have reused nothing. Fix: search both; the test now builds the pushed tree with the real layout. Rule: check a pushed pod result tree (git ls-tree) before trusting a cache path.

## Several ways per car (owner 13 Dec 05:56)
- invent/run.sh BLK_GLB=clay|tex: the image-to-3D concept is painted over a render of our own crafted model (invent/blk_glb.py) instead of the cylinder blockout (vehicles have no diameter_m, so blockout.py never worked for them). tex + DENOISE~0.45 = hybrid (our design, photo surface); clay = image model invents the surface. vehicles/run.sh honours IMG=1.
- boot.sh ONLY is fixed at pod launch; new lines for an ONLY pod must reuse a matching base name with a pod tag (vehicles67@p61).

### Wearables, 13 Dec (photo bar wph2)
- Problem: every garment photo read as a render (realness -5.9..-8.2). Cause: lone garment on a bare mannequin, and cloth with no construction (no waistband, pockets, fly, bands, ribbing). Fix: wear/photo_with.py dresses the item with its era's other clothes (framed on the item); wear/sewn.py adds sewn details as strips copied from the garment's own faces, cut exactly along a field's zero line (_iso_cut: face-selected strips had stair-step edges), lifted and solidified. Gate: photo_ref on pods.
- Problem: details made as separate meshes stayed in rest pose in the idle shot. Cause: not bound to the armature. Fix: adopt() every new trim. Gate: compare z range of trims vs garment in *_idle_posed.glb.
- Problem: qa/sleeve_pit.py passed with 0.0 everywhere. Cause: it took the largest non-garment mesh as the body and a sewn strip had more verts. Fix: body = largest mesh without a tw property. Gate: a known-touching tee must report touch > 0.
## Weathering bake on huge meshes ran past the pod's 1 h cap (13 Dec, Highward islands ~500k faces)
- Problem: common/weathering.py texture bake (4k, AO+bevel nodes) on the islands never finished inside JOB_TIMEOUT, even at samples=4; a capped 2k bake took >10 min on CPU for just part of it.
- Fix: weathering.py CLI key `vc=1` runs apply_vc (wear multiplier baked to vertex colour COLOR_0, exported with export_vertex_color='ACTIVE'): 14 s on CPU for the island. `size_max=N` caps texture bakes for other big items.
- Rule: for very large items use vc=1 (or size_max); check a new weathering mode keeps its output in the exported glb (the default glTF export drops colour attributes no material reads).
## Coach paint (13 Dec)
- Muted coach reds (R ~0.11, G/B ~0.035) read PINK in the sky-lit field shot; muted greens read MINT (vehicles82). Real coaches are black/very dark with lined beading: paint [0.025,0.026,0.03] + gold lining on the waist moulding.
- KHR clearcoat on a low-poly crafted body mirrors the sky over every panel (black went grey-blue) and shows every crease: use spec 1.0 varnish, no clearcoat, unless the surface is smooth.
- More body tuck (0.13 -> 0.19) made the doors strike the body mid-swing (door_frames FAIL): shape changes need the doors gate.

## Delight roughness floor frosted cars (13 Dec)
- Problem: vehicles67 hatchback final glb roughness >= 0.45 everywhere (craft gave glass 0.05, lacquer 0.08).
- Cause: qa/delight.py ROUGH_MIN 0.45 (an era-I "no wet look" rule) ran on every candidate, cars included.
- Fix: invent/run.sh passes ROUGH_MIN=0 when MO=1 (vehicles/Highward: authored per-material roughness). Natural crafted items keep the floor.
- Also seen: under the suburban_parking_area HDRI car windows reflect a flat white overcast sky (no interior, no reflected scene): reads frosted even at roughness 0.05.

## Car hybrid trials (13 Dec, vehicles89)
- Hatchback three ways: image-to-3D (Pixal3D over our clay/tex render) = blobby pale shell, wrong size, floats; procedural = right shape/doors but reads as a render; img2img repaint of our textured render (BLK_GLB=tex, denoise 0.45) = reads REAL, but only 2D.
- invent/photo_skin.py projects that repaint's fine detail (photo / blurred photo) onto our albedo atlas from blk_glb's camera + its mirror: works, but changes only ~9% of texels by x0.8-1.16; the realness of the repaint is its SHAPE (low swept nose, sculpted lamps, creases) and studio reflections, not albedo. Use the repaint as the design target for the procedural body, not as a texture.
- Gotcha: a trailing '; return im' that ended up inside a comment made a helper return None: Blender then samples a missing image as magenta (the whole bake turned purple).

## Nebula "reads as a 3D render" (space, p62 space13, 13 Dec)
- Problem: photo bar realness z -7 against real nebula photos; by eye: flat candy-pink everywhere, dark empty centre, smooth 256^3 blobs upsampled.
- Fix (nebula.py): highlight roll-off to white (WHITE 0.7) and normalise at p98.5 so cores clip like stretched photos; softer asinh (0.06); deeper H-alpha red; cavity 0.5 + O III x2 so the centre glows teal-white; sub-grid turbulence (2D power-law high frequencies past the voxel scale, SUBGRID 0.25); 15 % box-edge fade.
- Gate: re-judge space13b; always compare OWNER sheet by eye.
- Tug afloat too high (13 Dec, vehicles83): problem = field shot showed 0.6 m of red bottom and the propeller breaking the surface; cause = 280 t light ship for a 28 m hull (draft 2.0 m) and boot_z set without looking at the draft; fix = extra_kg boiler/coal/ballast 120 t low (draft 2.77 m, real 27-30 m steam tugs draw ~3 m) and boot_z just above the loaded waterline; gate = vehicles/waterline.py in fit_vehicle: bottom paint (boot_z - keel_z) must end between the light waterline and load waterline + 0.35 m; it caught cruise ship (1.2 m red showing), lifeboat and speedboat (topside paint under water), all fixed.
- Ship field shot "dark disc under the hull" (13 Dec, tug vehicles83/93): problem = a black round shape below the hull in every tug sheet; cause = prop_shot WATER_CUT cuts the waterline's CONVEX hull out of the water sheet (meant for open dugouts), and on a tug with a propeller aperture and counter stern that hole shows the dark underwater hull; fix = band capped at 0.1 m and decked ships set photo.env WATER_CUT=0 (tug, cargo ship, cruise ship); run.sh now unsets WATER_CUT between items.
- Mixed-material tops (13 Dec, minds12a bird loft): problem = colour_gate top FIX "tops sat 0.02 vs sides 0.36"; cause = the grey granite footing's big top is most of the UPMASK red, and grey stone has no colour to lose; also absolute 0.45 ratio is stricter than reality (a RAW real oak scan, same field shot, CPU: tops/sides sat 0.18); fix = prop_shot UPMASK_SKIP=regex writes OUT.upc.png without the achromatic stuffs (minds/top_mask.py picks them from looks), and the top check gets top_control = the main stuff's raw-scan slab field shot; gate = loft wood tops 0.35 vs control 0.18 PASS, footing-only mask FIX kept as the regression. Any pipeline with stone/metal bases under coloured parts can pass UPMASK_SKIP.

## Item 'not' captions that are near-twins of the subject drop true refs (13 Dec)
- Problem: real human footprints dropped as 'animal tracks'; a real Albion press dropped as 'modern offset'.
- Cause: the relevance gate put item 'not' captions in the same softmax as the subject; near-synonyms split the mass ~50/50 so the subject fell under 0.5.
- Fix/gate: qa/photo_ref.py relevance(): generic off-topic captions decide as before; an item 'not' drops a photo only when it wins >= REF_NOT_P (0.75) against the subject alone.

## Pre-check photos on CPU before queueing pods (13 Dec)
- Problem: pod time went on items that were clearly going to fail the photo bar.
- Fix: qa/precheck.sh SUBJECTS.json OUT runs the same photo_ref.py on CPU (CLIP ViT-L/14 loads in ~10 s) with refs from every pod's pushed refcache (sparse agole clone, ~3 GB, 30 s). Queue only PASS (and NO_REFS). Render the CPU shot with the same qa/prop_shot.py/room_shot.py as the pod, or the verdict is about a different picture. First run: hand_axe CPU preview FIX realness z -7.1 (pod not needed to know that).
- Wearables realness lab (13 Dec, CPU qa/precheck.sh, jeans subjects): real scan control (people thread HSRD walker C/scan.glb, legs framed, same prop_shot) -0.15; same scan painted one flat colour -4.8; our jeans -8.3. Within noise (+-0.3): folds x2 / no folds, faded denim, strong grime, scan-luminance detail at vertex resolution, wider/narrower framing. Body removed: -7.7. So the gap is surface detail finer than the mesh (needs texture-space detail) plus shape/pose. Use the scan as the control for worn-garment photo bars.

## Nebula precheck (space, 13 Dec)
- Problem: nebulae kept "reading as a render" (realness z -7) and ranked below every real photo.
- Cause: cold-gas clumps smoothed too little in the ionised gas (pink cauliflower with dark holes), no optics (no glow round the core, no star spikes), pure line colours, no sensor grain.
- Fix: ion_smooth_vox 3-4, Moffat-wing halo (15 %), spikes on the 10 brightest stars only (spikes on every pixel above a percentile drew a starburst of crosses), desaturate 0.55, grain. Rank went 0.07 -> 0.2-0.27, realness -7.4 -> -5.0..-5.6; still FIX (bar -4), so not queued.
- Gate: run qa/precheck.sh on CPU before any pod line; queue only PASS/NO_REFS.
- Wrong material judged (13 Dec, minds CPU pre-check): problem = the tally store (a red clay pot) failed colour as "hide" (sat 0.84) for three pod runs while hide looks were tuned; 12 of 36 minds builds were judged against copper/cord photos; cause = main_stuff.py summed BOUNDING-BOX areas, so a 3 mm thong ring round an 18 cm pot or a wire run across a board counted as a big slab; fix = true surface for rod_path (2 pi r L), tube, cylinder, sphere; gate = look at the studio shot before tuning a look to a colour verdict: is the judged stuff what you see?
- (sound, 13 Dec) CPU pre-check for sound (tools/pipes/sound/precheck.sh): pods push each cue's refs (listening refs, features, build material as Vorbis); cpu_refs.py rebuilds a pod's refs tree from them so the whole round runs on CPU (CLAP stays pod-only, pick.py NO_CLAP=1 prints PRECHECK_PASS). First run found a bug no pod round had shown: real one-shots were faded AFTER padding, so the fade covered only silence and every event cut at the next onset stopped dead (thunder 655x click). Pad after the fade.
- (sound, 13 Dec) Problem: one-shot variations cut off mid-ring passed every gate (ship bell 0.25 s beside 4 s ones, ship whistle 0.17 s, pour 0.15 s): the event cutter stopped each event at the next onset, and per-file gates never compare siblings. Fix: real_build.py drops a ringing event (bell/horn/whistle) the next onset cuts while still within 26 dB of its peak, drops pool events under 0.3x the pool's usual length, and MINLEN per cue (pour 1.2 s, splash 0.4 s) merges onsets that belong to one event. Gate: gates.technical fails a set whose shortest variation is under 0.3x its longest. General rule for every pipeline: gate a SET of variants against itself (size, length, mass), not only each one alone.
- (sound, 13 Dec) Problem: real-recording bars were judged by off-topic refs (train whistle + bicycle bells for a bulb horn, church bell + wind chimes for an airliner chime, cafe noise for a kettle), so controls failed or our sound was pushed toward the wrong thing. Cause: class + keyword search lets neighbours in, and nobody read the ref titles. Fix: eye-check ref TITLES per failing cue (done.json meta), add the wrong words to the fetch filter (not_title) so the next pod refetches only that cue; ref_cache.curate(ref_drop words) can drop refs on CPU without a pod. Tried and rejected: auto-dropping CLAP outliers from the ref set, which removed the only real ship recordings from ship_whistle because most of its refs were trains (the majority is not ground truth).
- Hatchback white roof (13 Dec, vehicles95): problem = roof read grey-white whatever the light (top sat ratio 0.13 vs real 0.42); cause = KHR clearcoat over the baked spec map doubles the sky reflection on flat up-facing panels (reproduced on CPU: removing clearcoat alone turns the roof blue); fix = hatchback fit.clearcoat false. Still open: windows read white (opaque baked glass mirrors the overcast sky with no interior behind it) and black jagged smears round the wheel arches.
- CPU photo pre-check (13 Dec, /tmp/lv/pre.sh pattern: delight -> prop_shot with the spec's photo env -> qa/precheck.sh with the pod's own control field shot): tug -7.9, coach -5.2, hatchback -5.5, motorcar -9.7 realness z = all FIX; matches the pod (hatchback pod -5.6). Do not queue vehicles until the pre-check passes.
- Car wheel-arch smears (13 Dec): problem = dark jagged spikes round the hatchback's arches; cause = the exact-boolean arch cut leaves long thin triangles that craft's 50 deg smooth-by-angle blends into the panel (seen in a close CPU render, not paint); fix tried: WEIGHTED_NORMAL modifier before the bake = craft SEGFAULT later (custom normals + panel split): don't; spec fit.smooth_deg 20 = re-smooth tighter, spikes fainter but facets remain. Real fix still open: clean the body mesh round the cut (remesh/grid-fill the arch band) before the bake.
- Crops judged the framing (13 Dec, minds CPU pre-check): problem = bird loft material crops realness z -5 vs its raw-scan slab control -1.2; cause = invent/crops.py without CROP_TARGETS frames 0.4 x the whole 3 m build and, after 360 misses, renders whatever it hit: all 3 crops were a 7 cm post against grey studio sky; fix = minds/crop_targets.py writes CROP_TARGETS from the design (main stuff's broad parts, biggest first); gate = bird loft crops -1.4/-2.5/-0.6 vs control -1.2 (2 of 3 pass). Look at the crops before tuning a material to a photo verdict.
- Car shading smears fixed (13 Dec): fit_vehicle.py spec fit.weighted_normals = smooth + sharp from 69 deg + WEIGHTED_NORMAL (face area) on every mesh right before export (after the build; inside craft it segfaults). Close render: arch spikes and dented sides gone. On for hatchback, motorcar, coach, truck, bus. Asset-thread split (lab /mnt/project-files/vehicles/lab/split): real cars pasted into our shot score -2.4..-3.2, ours -5.5; glass, paint and clearcoat move it <0.5; the gap is body design + detail parts (plate, wipers, grille, interior = shared vehicles/detail_kit.py by the asset thread).
- (sound, 13 Dec) Invented-language voices from real recordings: CC0/CC-BY speech carries real Earth words, which an era I band must not speak. real_build.garble() cuts a voice at its syllable gaps (energy dips) and replays the syllables in a new order with 12 ms equal-power joins: voice, breath, pitch and room stay real, the words are gone. One-shots keep their onset first and the last loud syllable + die-away last (else the shaped tail moves into the middle). Same idea fits any "real material, invented content" need (signage text, writing on props): keep the real texture, scramble the meaning.

## Split a realness gap with a matted real-photo control (13 Dec, cars + jeans)
- Problem: threads tuned glass/paint/wrinkles that did not move realness.
- Fix: put REAL photos of the subject into our exact shot (qa/matte_control.py: rembg cutout pasted over our render) and score with qa/precheck.sh, then try what-ifs one at a time (2D recolour, dark glass, 3D coat, smooth normals). Hatchback: real cars -2.4..-3.2, ours -5.5; glass/paint/coat ~0; gap = shape + detail parts. Jeans: crop to the legs, or the CG body/hands dominate the score.
- Gotcha: car arch 'smears' were bad shading normals (weighted normals remove them).
- Hatchback body tweaks plateau (13 Dec, CPU pre-check vs a real CC-BY scanned car in the same parking shot, which scores -2.0): rounded nose in plan, lower roof (1.44 m), clean normals all leave ours at -5.5..-5.9. Bigger wheels (R 0.325-0.335) or tighter arches (arch_gap < 0.09) make the rear bumper skin_sheet wrap into the arch (WHEELS FAIL 'sunk into bumper'). Narrower glasshouse (roof_wg 0.24) makes a rear door hit. Parameter edits to the loft don't close the gap: the body needs a new construction (panelled surfaces with real feature lines), not more knobs.
- (sound, 13 Dec) Problem: sounds built from real recordings passed by under 5% because a few BUILD clips were unlike the rest (engine heard from inside the car, -15 dB above 1 kHz; floorboards and dragging feet among leaf steps, +17 dB under 200 Hz). Fix: real_build.typical() drops build clips whose spectrum is an outlier vs the build set's own median (>1.5x median distance and >6 dB; at least 3 stay; loops judge only among their long clips). Never select material by looking at the judging set: that would tune to the test. Also: a fixed "closest 60%" rule starved shots of events and loops of long clips; drop only outliers.
- Motorcar thin parts (13 Dec): wire_wheel() (32 tangent-laced 3.5 mm spokes, beaded tyre, brass hub; spec fit.wire_wheels), round glass lenses, slim horn: all CPU gates pass but pre-check -9.6 vs -9.7. Like the hatchback, parts alone don't move CLIP realness; the body boxes do. Gotcha: hub flanges/caps with shared end planes and a basket resting exactly on the running board = coplanar faces (world_rules surfaces FAIL): stagger ends, sink resting parts 3 mm.
- (sound, 13 Dec) Two traps from one session: (1) a new function argument named `tail` was silently overwritten by an old local `tail = ...` later in the same loop, so from the second event on every step was cut short; caught only because the full pre-check was diffed against the last run (4 footstep cues flipped). Always diff the whole pre-check/gate table against the previous run after any change, not just the cue you were fixing. (2) generic event-cutter limits tuned for footsteps (crest <= 24 dB, 60 ms minimum ring) silently threw away every real flint knap (22-32 dB crest, ~40 ms ring): per-cue CREST/TAIL tables now. A filter that empties a cue's pool should be read as "the filter is wrong for this sound" first.
- (sound, 13 Dec) Chaining several real recordings into one loop works for noise beds (wind, rain, crowds) but not for tonal ones: the crossfade between two sirens or two engines plays two pitches at once (seen as crossed sweeps on the sheet; the gates passed it). Tonal loops (siren, engines, hums, hive) now loop ONE recording (cue loop_single). Also: build-only cue keys (ref_drop, loop_single, garble) are left out of the refs cache stamp, so changing how a sound is built never re-downloads its refs on a pod.
- Material crops of cluttered parts (13 Dec, minds CPU pre-check): problem = relay boards' oak crops realness -1.5..-2 vs raw oak control +1.4, contrast z +5; cause = the board's top is covered by coils and wires, and their hard shadows filled every crop; fix = crops.py target box 'parts' (object-name prefixes): the frame-fill rays see only those parts and the other objects are hidden from the crop render (a material crop is the material, like the slab control); gate = relay crops -0.5..+1.0 vs control +1.4.
- (buildings + asset thread, 13 Dec) Problem: all building weathering (wear/dirt/moss vertex colours) was invisible since 12 Dec. Cause: colour layers made through bmesh have NO active colour attribute; with a second layer present the exporter writes a white COLOR_0 and our colours as COLOR_1, which renderers and the game ignore. Fix: set the intended layer active + render before export (qa/vcol_active.py vcol_active(objs); buildings 041cee24). Gate: qa/glb_audit.py rule 'vcol' FAILs COLOR_1+ beside a white or missing COLOR_0 (use_gate runs glb_audit). Every pipeline that writes vertex colours: audit its exports.
- (asset thread, 13 Dec) Split a failing item into its parts before reworking it: era I props scored on CPU part by part (quern base alone -4.2, base + any handstone -7.6..-8.3; hearth stones alone -3.8, + ash bed -7.2). One fake-looking part can cost 3-4 z points for the whole item.

## Wearables, 13 Dec evening (belt pouch, hide leggings, CPU photo pre-check)
- Problem: era I leggings and belt pouch stuck at realness -5..-6 whatever the cut, colour mottling or framing (looser cut -5.9, stronger hide mottling -6.3, tighter frame -5.8: all noise or worse).
  Cause: the CG mannequin hands/skin in frame. Fix: dress the photo shot on the people thread's scan-skin D body: leggings -5.4 -> -3.98, pouch -5.05 -> -4.28 with nothing else changed. Use the D/G body for every worn shot.
- Problem: a side-hung item (pouch at the hip) was barely in its own photo. Fix: item key photo_side_on turns the wearer (prop_shot SIDE_ON) so the item faces the lens: pouch -4.3 -> -3.1.
- Problem: the pouch read as a flat pale cone with a stick on top. Fix: sack with round belly, sagging middle bottom, drawstring ring at the neck, pleated ruffle above, thong as a loop over the belt, grained smoked hide: -3.1 -> -2.1..-2.5.
- Saturation z +1.6..+1.8 on every era I shot came from orange-tan hide albedos; less saturated smoked tones fixed it without moving realness.
- Typicality for era items with OI refs is judged against modern trousers/belts: a low rank there is a ref gap, not always a model gap.
- G bodies (GNM head) carry face shape keys: envelope copies must shape_key_clear() before modifier_apply.
## Painted craft read as quilted plaster (space, 13 Dec)
- Problem: every white spacecraft hull looked like mottled plaster, toy-like even though the colour gate passed.
- Cause: assembly materials always used the scan's relief (metal_plate tread normal) and ~0.3 of its albedo pattern, and white paint was flagged metallic.
- Fix: assembly.py materials take an optional 6th item {"smooth", "rough", "metal"}; space finish_specs marks paint, enamel and cell/window glass smooth, dielectric, scan contrast <= 0.06. Foil, bare alloy, concrete and fabric keep their scan.
- Gate: by-eye sheet before claiming a look; colour_gate alone passed the plaster.
- BOOLEAN CUT WALLS GET THE CUTTER'S UVs (works 13 Dec, ecc5176c; shared fix by the asset thread). Problem: holes, sockets, notches and doorways cut with a bpy BOOLEAN modifier came out as flat smears. Cause: the new walls take the cutter's UVs, matched by UV layer NAME; a cutter layer named differently from the part's (e.g. a primitive's 'UVMap' vs the part's own name) collapses them to one texel. A cutter with its default primitive UVs under the right name gives tiling ~100x too fine instead. Fix: common/cut_uv.py cut_uv(part, cutter, op, scale_m) box-projects metre UVs onto the cutter under every layer name the part has, then applies the cut. Gate: glb_audit 'uvcollapse' (faces with real area whose UV area is < 1e-4 of the material median; a whole primitive on one texel is a flat colour and skipped), WARN > 0.2 %, FAIL > 0.5 %; planted fault qa/test_uvcollapse.py. Old outputs it flags: hut door_panel faces + log-post end caps, people_man tunic 20 %, log_stool bark 18 %.
- LOD WELD SCRAMBLED SPLIT NORMALS (highward 14 Dec). Problem: big crafted flat plates (island keel cladding) came out of props/lod.py as dark/white sawtooth bands; the raw craft glb was clean. Cause: glTF import keeps the source's split normals as custom normals and lod.py's remove_doubles (4 mm weld) scrambled them. Fix: remove_doubles(use_sharp_edge_from_normals=True) then clear custom split normals, so shading = the source's smooth-by-angle again (props/lod.py). Related: vertex-colour weathering (weathering.py vc=1) is sampled per corner: 20 m plates band too, give them a ~3 m vertex grid. Scatter glbs hold several variants: joined, they stack 4 shrubs per spot (plant(var=, lod=)). Gate: render the raw craft glb and the lod glb side by side whenever a big flat surface looks banded.
- SMALL GROUND ITEMS: SHOOT FROM ABOVE (machines thread, 13 Dec; checked on era I props). Problem: low field camera made small ground objects read as renders (realness flag). Cause: the frame was mostly forest floor and the object a low sliver; real photos of such finds look down on them. Fix: spec/props.json field_elev 40-55 (prop_shot CAM_ELEV). CPU field z: quern 35 -> 55 deg -7.1 -> -3.75 (its real boulder control at 55 deg -5.05), hearth ring -6.6 -> -5.1 at 55 (real fire pit -2.7 at the same angle), hand drill -4.3 -> no flag, fire plough -10.2 -> -7.5. NOT for upright things: clay pot at 40 deg -6.4 -> -11.2 (pots are photographed side-on). Always shoot the real-scan control at the same angle before claiming a gain.
- SHADY BACKPLATE FAILS CONTRAST (wear thread, 13 Dec): forest_grove gives a contrast z ~ -2.2 fail on garments/boots; rolling_hills / meadow_2 clear it, but a green ground patch then shows on dry hills: match the ground patch to the backplate.

## Crafted assemblies failed uvcollapse (space, 13 Dec)
- Problem: the new glb_audit uvcollapse rule failed 8 of 11 crafted space assemblies (launcher 6.9 %), old specs included.
- Cause: thin cone/tube/lathe sides got one-point UVs on the craft 'src'/'bake' layers (no boolean involved).
- Fix: invent/craft.py _uv_repair on both layers before strip split + pack (household make.py uv_repair, reused): collapsed faces are box-projected at their material's median texel density. Opt out with CRAFT_UV_REPAIR=0.
- Gate: glb_audit uvcollapse.
- ONE BUILD IS NOT A SCORE (13 Dec, hearth): identical settings rebuilt five times (physics settle differs per run) gave CPU field z -1.0, -3.8, -2.1, -1.9, -1.7. One run can move a verdict by 2+ points; judge a change on 3+ builds (mean) before keeping or dropping it. Hearth now stones + raw ash + common/ash.py cracked charcoal, no half-burnt sticks (they cost ~3): mean -2.1 vs the real fire pit -2.7 at 55 deg.

## Nebula photo bar: sharp fronts, lens glow, and render size (space, 14 Dec)
- Problem: nebulae read as renders on the CPU precheck (realness z -5.0..-5.6) after many colour/brightness tweaks.
- Cause: soft cotton-ball gas (no sharp ionisation fronts), no optical glow, a cloud filling the frame; and the score moved ~1 sd with output size (1536 vs 1024) because star PSF, spikes and grain were fixed in pixels.
- Fix: unsharp mask on the gas (NEB_SHARP 4, radius scales with size), Moffat halo 0.3, compact blister cloud (cloud_r 0.72, mach 5), per-body display stretch/subgrid in nebulae.json; star PSF/spikes/grain scale with res; photo renders at 1024 (refs are 640 px). Full precheck PASS (rank 0.31/0.33).
- Gate/tool: fast scorer pattern = build the volume once (pickle), vary render globals, score with photo_ref's own refs/CLIP maths (one ref fetch, seconds per variant). Brightness/colour tweaks moved realness little; structure (edges, glow, framing) moved it most.
- CONTROL FAILS IMAGE STATS (devices, 14 Dec): real Poly Haven scans of small objects (pocket watch, cassette player, flashlight) fail contrast/saturation z in room_shot because their refs are product/museum close-ups; the old rule blocked every item with "fix the renderer first". photo_ref now judges a stat the real control also misses against the CONTROL (|z - z_ctl| <= 1.5), and lists renderer_stats_off in the report; realness and CLIP similarity vs the control still apply. PHOTO_CTL_RELATIVE=0 restores the blanket block. Tested with a contrast-boosted control (/tmp only): ours at the control's contrast passes that stat, other off stats still fail.

## Bone (and any smooth material) drawn from a rock scan reads as marble (minds, 14 Dec)
- Problem: bone crops failed the photo check on four day-90 items by one crop each (realness -5.5 vs real control -4.5).
- Cause: the bone look used a cracked rock cliff scan graded pale; close up, dark rock cracks on a pale grey surface read as marble.
- Fix: pick the scan by its surface structure, not its colour: a smooth plaster scan with fine streaks (Poly Haven clay_plaster) graded to bone colour. Fine surface detail (mean |Laplacian|) then fell short (z -1.6); it moved with relief, not albedo contrast: finer tiling + normal strength 2.0 (minds looks key 'normal').
- Gate: shared photo_ref crops vs real bone photos (and its detail/centre_detail stats).
- ONE CAMERA ANGLE IS NOT A SCORE EITHER (14 Dec, clay pot): the same pot turned 0/120/240 deg (prop_shot SIDE_ON) scored -6.4 (the default angle), -8.6, -9.5 in the CPU field pre-check; its real-scan control at the same three angles -2.2, -3.0, -2.8. Shape tweaks judged on the default angle looked chaotic (-6.3..-9.6 with no trend). Judge on the mean of 3 turns (our pot -8.2, smooth profile -9.4, calm rim -9.4, control -2.7). A wide spread on ours but not on the control is itself a sign that some views of the asset read fake.
- FOREST PLATE TONAL RANGE (machines ask, 14 Dec): prop_shot BP_SUN=k adds a hard sun lamp along the plate's own brightest direction (k x the plate's horizontal irradiance; off by default). Real boulder scan at 55 deg vs quern refs, CPU: forest_grove contrast z -0.13 / realness -5.05; BP_SUN 0.7 contrast +1.15 / -6.6; BP_SUN 1.5 +1.75 / -6.0; plates: nature_reserve_forest +0.11 / -4.57 (best realness), forest_slope -0.96 / -5.8, woods +1.5 / -6.6, lush_dirt_path +2.1 / -7.8. A harder sun lifts contrast ~+1 per 0.7 but costs realness on the real control; use it per item only when contrast is the ONLY fail, and re-check the control with the same setting.

## Galaxy photo bar: framing, dust, and a fixed photo seed (space, 14 Dec)
- Problem: first spiral galaxy renders scored rank 0.12-0.27 (bar 0.30); a variant that passed the fast scorer failed the full precheck.
- Cause: the galaxy filled the frame (real telescope shots show it in a star field), the disk was smooth and orange (too little dust structure, beige old-star colour), and the photo noise/stars drew from the shared rng, so the shipped render differed from the scored one.
- Fix: fov 13 Rd with more field stars and faint background galaxies, near-neutral old-star colour, stronger young arms + H II, dust kappa 4.5, softer arms; the photo step draws from its own seed (seed + 7). Full precheck PASS 0.42/0.35.
- Gate/tool: when using a fast scorer, make the shipped script draw the same random numbers as the scored variant, or the scores won't carry over.
- 14 Dec (nature flb540 87f591e6): a rigged goat posed mid-gallop hung ~1 m over its shadow and scored realness -2.5 on the CPU pre-check. Cause: no gate on grounding. Fix: qa/prop_shot.py writes OUT.grounding.json (settle_m, contact_pts, floating = settle None or < CONTACT_MIN 10 contact pts) and prints SHOT_FLOATING; qa/precheck.sh reports INVALID id floating instead of PASS. Gate: tested on a cube hung over a 5 mm speck (INVALID) and a resting cube (valid).

## Top check on an all-metal object judges physics, not a bug (minds, 14 Dec)
- Problem: day-90 fivo (one copper coil) failed the shared top check: tops lose colour in sunlight (sat 0.20 vs sides 0.51).
- Cause: bare metal tops mirror the sky; the top check was made for dielectric sky sheen (owner 11 Dec sledge deck).
- Fix: minds top_mask.metal_only(): builds whose every stuff is a metal (albedo 'f0') get top 'N/A'; their colour is still judged. Tarnished copper/bronze also browner + rougher (f0 x (0.54,0.50,0.51), rough >= 0.6): colour sat 0.67 -> 0.55 vs real max 0.57.
- ONE CONTROL IS NOT A BAR (14 Dec, clay pot): three real Poly Haven pot scans vs the same Neolithic-pot refs, 3-turn CPU field means: planter_pot_clay -2.7, ceramic_pot -7.0, jug_01 -7.3 (ours -8.2). The single control set an outlier bar ~4.5 points above the other real pots. Use 2-3 same-kind controls and their median as the bar. Also on 3 turns, the real-scan texture swapped onto our pot scored -9.1 (its one-angle -3.9 was luck), so check single-shot "wins" before building on them.

- 14 Dec (vehicles, hatchback): windows were opaque baked "glass" laid ON the painted skin, so no cabin could show. Now KHR clear glass (craft keeps tw_clear out of the bake) plus window openings cut 2.5 cm inside each pane before the doors are cut. CPU pre-check is unchanged (-5.8..-6.0, noise): from the raised field camera, side glass mirrors the backplate HDRI's bright sky, as real cars do. The score gap stays centre_detail (flat panels), not glass.
- PRE-CHECK ON 3 VIEWS (14 Dec, shared): photo_ref treats renders named NAME.v1/.v2/.v3.png as one subject and judges it on its MEDIAN view (the other views are kept under other_views); a control named as any view selects its whole group. qa/views.sh GLB OUT.png renders the three (VIEWS=frame: as-is, FILL x0.85, camera +8 deg; VIEWS=turn: turned 0/120/240, for round props). Render the control the same way. Clay pot: median -8.6 vs planter control median -2.8 (single views -6.4..-9.5).

- 14 Dec (vehicles, coach): a deeper lower-panel tuck (cab_tuck 0.2) swings a front-hinged door's trailing bottom corner back into the pillar, by sqrt(L^2+t^2)-L (3.5 cm). Fix (spec arc_shut): cut the shut face as an arc about the hinge axis; the pillar keeps the sliver outside the arc as its own part. Joining that sliver into the cabin broke the next EXACT boolean (the other door came out empty). A tilted chord hinge made it worse: door points outboard of the axis swing forward into the body ahead. Open: fit mass fell 980 -> 785 kg with arc_shut (still PASS); cause not found. CPU pre-check: new body -5.8 vs old -5.6 (noise). Black wheels cost about 0.4 against the pale v94 (-5.2); contrast z -1.6 is the shared gap.

## Crops of a packed bundle need the bundle as one target (minds, 14 Dec)
- Problem: day-90 vuga (16 lashed 4 cm reeds) had no part broad enough for crop_targets, so crops.py framed one reed against sky.
- Fix: crop_targets falls back to the main stuff's bodies as ONE box when they are packed (summed cross-sections >= 0.6 of the box; spaced logs stay excluded, they showed sky gaps). Crops now fill with reed.
- Still open: identical, perfectly straight 4 cm tubes read as a render (realness -8 vs real reed -5.4) whatever the scan (rough_wood or a lengthwise bamboo grain, which read as plastic): needs per-stem variation (bend, nodes, tone), not a texture.

- 15 Dec (vehicles, cart): three-view CPU check, pod contrast z -2.5. Orange oak to weathered grey rough_wood (spec wood "weathered", tone 0.13/0.115/0.095, contrast 1.3), as the brief says: -5.4 -> -4.8. Tried and dropped: dry_hay_field backplate (-5.8, sat +2.5) and FILL 0.97 (-5.5). Wheeled vehicles need ROOTED=1 in the shot: settle returns None on wheels + pole (180 contact points).
## Galaxies pass the three-view check (space, 15 Dec, from duet/step1-galaxies-nebula 35587ac)
- Problem: galaxies scored typicality ~0.26 on the median of three views (as framed, wider field, tilt +8 deg).
- Causes: galaxy photo() clipped at 1.0 (flat white core disc); its FFT Gaussian at sigma ~1 px rang (dashed bars through stars); H II knots were an even string of same-size beads on smooth arms.
- Fix: highlight shoulder ('knee'), separable blur under 2 px, clumped H II complexes, OB-association knots round the crest drifting downstream, arm-parallel dust filaments, knots splatted in the mid-plane behind half the dust (render 150 s -> 12 s). CPU three-view precheck PASS (median 0.51 / 0.36); gates pass on all 6 views.
- Nebula side of that branch NOT merged: seen from x/y/z sides both nebulae read as renders (realness -5.2/-5.7); the blister also fails the line-layer gate side-on, because layers are measured on the projected image.
## Same SEED, same build (batch 3, 15 Dec, duet/b3-repeatable-settle)
- Problem: props/assemble.py hearth_ring built three times with SEED=1 gave three different meshes (CPU field z moved ~1.5 between runs; the 13 Dec "physics settle differs per run" note blamed Bullet).
- Cause: scan() listed the imported scan pieces as `list(set(bpy.data.objects) - b)`. A set of bpy objects iterates by memory address, so the stone pool came back in a different order each run and every rnd.choice(pool) picked different stones; the settle then laid charcoal on a different ring. Bullet itself repeats: with the pool fixed, builds matched with or without the settle hardening.
- Fix: scan() sorts the new objects by name. physics_settle also sorts movers and statics by name and pins fps 24, frames, substeps 20, iterations 30, time_scale 1, split impulse off, a fresh world and point cache per piece (cheap insurance). assemble.py prints ASSEMBLE_HASH (sha1 of every exported mesh's world vertices at 0.01 mm) and stores it as vertex_hash in the assemble json. ASSEMBLE_OFFLINE=1 now also stands in for scan models (8 lumpy stones per asset, seeded by its name, imported through the same glTF path), never shipped.
- Gate: `bash props/repeat.sh stone_ring hearth_ring 1 3` (N builds in separate processes, one hash or FAIL). hearth_ring SEED 1: 3/3 f2d7c3bec4e800e5, SEED 2: 3/3 6ffe96c3823677bb; firewood SEED 1: 3/3; planted fault (unsorted scan pool) -> 3 distinct hashes, REPEAT FAIL. world_rules on the hearth: solids, rest, stable, settle, stack (15 pieces), surfaces PASS.
- Rule: never iterate a set (or dict built from one) of bpy objects, meshes or bmesh elements where order reaches rnd or physics; sort by name. Judge a look change on builds that repeat first, then on several seeds.

## Reference photo standard + eye-check gate (15 Dec, owner: "real photo taken itself is bad ... that bad photo might have made pipeline build bad")
- Problem: the photo bar is only as good as its refs, and threads TUNE toward them. Eye review of the 49 passing sheets (review/passed_15dec) found
  wrong refs inside "passes": all 7 rooms judged against the same few kitchen photos (two greyscale) whatever the room was, and the farmhouse store
  "passed" with an all-black render; tv_unit refs = a bedroom and a monitor on a shelf; wood_chisel and hand_saw refs include knives; hearth_ring
  has logs in a forest; milky_way_core has a false-colour infrared map; sky_skiff a CG render; quern and offering stone refs are mostly plain
  boulders. Pump drill refs were power drills, water pumps and a patent page (works). Clay pot refs are ALL museum plinth shots while we shot the
  pot in a field. Items with good refs (toilet, toaster, desk telephone, pocket watch, extinguisher, paper glider, small moon, galaxies, horse,
  woven basket, camera, frame drum, treadwheel crane) are the ones whose passes also look right by eye.
- STANDARD for a ref (what the good sets share): (1) the SAME kind, era and size of thing (a saddle quern, not a rotary quern or a boulder;
  a hand frame drum, not a drum kit); (2) a real photograph, colour, natural or room light: no drawings, patents, renders, toys, infrared/false
  colour, B/W archive plates unless the item IS archival; (3) the whole thing in frame and filling ~25-70% of it, one main object (no display
  cases of ten pots, no tool sets, no crowds; hands only when the thing still fills the frame); (4) >= 320 px short side, not blurred;
  (5) >= 8 kept after the eye-check, more than one maker/site so one photographer's look does not set the bar; (6) the SHOT matches the
  ref context: museum-plinth refs -> judge a studio shot, in-situ refs -> field/room shot (otherwise the backdrop is what gets scored).
- GATE: qa/ref_audit.py SUBJECTS.json OUT -> OUT/<id>_refs.jpg shows exactly the photos that judge (photo_ref.gather: same search, title
  filters, dedupe, relevance gate) with hints (small, grey, drawing/render/toy/text/hands/display-case, odd one out). Look at every tile, then
  ref_audit.py --record OUT ID --drop 3,7 --note why --by <thread> -> qa/ref_checks.json {seen, drop}. photo_ref never uses dropped titles and
  reports refs_checked; precheck.sh prints UNCHECKED_PASS (not counted, not queued) for a pass judged by unseen refs and tags FIX lines
  '[refs not eye-checked: audit before tuning]'. REF_TOO_FEW (< 8 kept) = fix the query (oi:/oil:/met:/better words), do not tune.
  REF_REQUIRE_CHECKED=0 only for a lab run, never for a verdict.
- Do it BEFORE tuning: an item whose refs are wrong has no gap to close yet.

## Comet: the head 'passed' against Head nebulae (15 Dec, space)
- Problem: comet_head passed at rank 0.5, but 26 of its 37 real photos were Horse/Fish/Monkey/Witch Head nebulae, Hubble false colour and diagrams. The word "head" in the query pulled them in. Against the eye-checked comet photos the same render was rank 0.09.
- Fix: query without "head" + 'not' captions for emission nebula and false-colour telescope images. The renderer had a blown, oversized head, so exposure went to 0.3. Stars now scale their seeing blur and trail with frame size (kr = width/768): fixed 0.9 px stars vanish when a 1536 px frame is shrunk for judging (rank 0.31 at 768 px vs 0.19 at 1536 px for the same comet).
- Gate: ref_audit sheet before tuning; any word in a query that names another kind of object (head, eye, horse...) is a red flag.
## Hand-built pot: shape in geometry, coil steps in a baked normal map (props clay pot, 15 Dec, duet/b3-clay-pot)
- Problem: the coil_pot lathe read as wheel-thrown: dead round, plumb, a thin polygonal rim, a round bottom, a moulded ledge at the shoulder.
- Cause: a lathe gives perfect symmetry for free; and at TRIS 6000 the LOD decimation flattens 0.5-1 mm coil relief built into the wall, so fine relief in geometry either vanishes or (before) survives as faceted lumps.
- Fix (POT_HAND=1, off by default, default build byte-identical): 1.3-1.7 % squeeze (2+3 lobes drifting up the height), ~1 deg lean as a shear about the base, a 14 mm rounded rim crest with fingertip presses every 19-27 mm, a base flattened to a ~60 % footprint (dished 0.8 mm), the smooth POT_SHAPE=2 profile, coil steps (0.3-0.9 mm, smoothed harder in patches) and finger dents only in a 110k-face copy baked to a 2k tangent normal map on the 'bake' UV. Separate rng stream so the shared draws stay put; the grain fill takes the same squeeze and shear.
- Gate: glb_audit PASS (uvstretch 0.000 %, uvcollapse 0.000 % on LOD0 TEXCOORD_0; the 'bake' UV TEXCOORD_1 checked by hand: <= 0.001 %), use_props container holds water (held 0.69-0.72), world_rules PASS (solids, rest, stable, settle, surfaces, contain) on seeds 1-3. Note: glb_audit's uvstretch reads TEXCOORD_0 only, but baked props sample TEXCOORD_1.

## Quern handstone fits the saddle (props, 15 Dec, duet/b3-quern-handstone, QUERN_RUB_SCAN=0)
- Problem: the handstone needed a flat worn grinding face that fits the saddle curve, a pecked back and rounded ends; the first build failed qa/stack ('piece 0 sinks 19 mm') when set in the saddle.
- Cause: clamping the stone's low vertices up onto the face surface curled the ends under, giving 26 folded faces, so stack's nearest-normal inside test called slab points inside the stone; smoothing boolean rim slivers and pecking coarse (10 mm) superellipse triangles folded more.
- Fix: face height sampled from the slab itself (ray-cast, averaged over 9 stroke positions, 3x3 smoothed), cut with an EXACT boolean after a 2.2 mm voxel remesh; arris rounding only on side verts within 6 mm of the face; pits fade near the arris; HANDSTONE_FIT reports p50/p90 gap vs a flat-faced control and counts folded faces (must be 0). qa/stack inside test now also needs 5-ray parity, so a folded face can't fake a sink.
- Gate: HANDSTONE_FIT PASS seeds 1-3 (p90 6.6/4.7/5.1 mm vs tol ~7.5; flat control p90 ~39), WORLD_RULES PASS (solids, rest, stable, settle, stack, surfaces) beside and in the saddle, GLB_AUDIT PASS, qa/tests/stack_faults 3/3, loaf path (QUERN_RUB_SCAN=) byte-identical.
- 15 Dec (works): one item's photo.env (FIELD_INSIDE) carried into the next item's shots in invent/run.sh and photo_ref scored an EMPTY forest
  frame -1.3. Fixes: run.sh unsets the previous item's env keys (PREV_ENV); prop_shot writes RENDER.frame.json (in_frame = share of the
  subject's points the camera sees, frame_cover = their bbox share of the frame) and precheck marks INVALID under FRAME_MIN_IN 0.3 /
  FRAME_MIN_COVER 0.01. Any per-item env in a loop: unset it or use a subshell.
- 15 Dec (Duet b3): hearth builds differed per run because scans imported as a set iterate in memory order; sort by name. props/repeat.sh
  checks the vertex hash repeats. Check a build repeats before scoring a change on it.
- DUET TECHNIQUES TAKEN (15 Dec, batch 2-3, reviewed + merged on hukg42): repeatable settle (sort imported scan objects by name, fixed rigid-body
  fps/substeps/iterations, vertex hash per build, props/repeat.sh); split-wood charcoal chunks in common/ash.py (decimate scans before the
  settle so small cracks survive the tri limit); hand-built pot POT_HAND=1 (shape in the mesh, coil steps + finger dents baked from a dense
  copy into a normal map); quern loaf handstone QUERN_RUB_SCAN=0 (scored worse on checked refs: scan default kept); qa/stack.py folded-face
  fix; assembly.py rev_uv (revolved UVs at build time on rods/tubes/discs/cones, bores re-mapped after booleans; ASM_REV_UV=0 = old box map).
## Nebulae read as renders from the other sides (space, 15 Dec, duet/b3-nebula-rework)
- Problem: seen from three sides (along z, x, y) both nebulae scored realness -5.2/-5.7 (bar -4.0); the blister side-on and the shell along y failed the layers gate. By eye: stepped comb-like shadow rays from the cluster, round cotton-wool blobs, grey smoky centres, an even pink, no dark lanes over the glow, a flat blue haze cut by the box walls.
- Fix, one line each (nebula.py build2, on with "structure": 2 in nebulae.json; structure 1 renders exactly as before):
  - Shock sheets and filaments: density x (1 + sheets at the zero set of a turbulent field + filaments where two meet), intermittent (shock_patch), stretched 1.6 x along a field axis, so edge-on sheets give wisps from any side.
  - Smooth front: front_sphere marches 180 x 360 directions through trilinear density and looks the front up BILINEARLY (sub-sample crossing, 2.5 deg diffuse softening); the nearest-of-2400 lookup tiled it into facets = the comb rays.
  - Front thickness in voxels (front_vox), rims and the S II skin at a voxel distance past the front, >= 2 voxels wide: a 1-voxel Gaussian shell aliased into terraces seen face-on.
  - Parent cloud ('gmc'): a torn shell of large cold sheets round the region (holes where the gas broke out), so from every side some lie in front: dark lanes with bright rims. gmc_beta 3.9: at 3.4 its sheets seen face-on drew a foam of dark cells.
  - Irregular edge (edge_amp), wrinkled density gradient (grad_wrinkle; a planar dense side drew a ruler-straight front edge-on), smoothstep box fade over 25 %.
  - Density normalised so <n^2> inside R_s = n^2 BEFORE the parent cloud is added (normalising after dimmed the whole interior and lost the O III core).
  - Rim brightness follows the incoming flux with a soft density cap (rim_cap): an ionisation-bounded front recombines what reaches it; uncapped n^2 made dense pebbles a speckle of hot dots.
  - O III by distance from the cluster (hard-photon reach) with patchy ionisation; S II/H-alpha rising outward as the ionisation parameter falls (s2_u, s2_pow). The layers now hold in projection from every side (gate unchanged).
  - Dust also mixed into the ionised gas (dust_ion) and blurred 0.8 voxel (dust_smooth_vox): single dense voxels came out as square black pixels.
  - Reflection light only where the cluster's light reaches (1/r^2, dimmed past the front), not every dusty cell.
  - Render: faint gas keeps its line colour and bright gas whitens (sat_faint), bluer O III, per-body sharpen 2.5-3, 9000 faint Milky Way floor stars.
- Views: NEB_VIEWS builds once and renders any of v1 v2 v3 (sides) wide (1.3 x field) tilt (+8 deg); run_nebulae.sh now builds once per nebula. Build 40 s at 256^3, each view 1-4 s on 4 CPUs.
- Gate: nebula_gates PASS on all 10 views (3 sides + wide + tilt, both nebulae); space tests 120/120. Photo median NOT run here (no CLIP/refs): run qa/precheck.sh on the three sides before queueing space13b.

- 15 Dec (vehicles, hatchback, ref audit): the old refs (query "hatchback car parked | oi:Car") were a microcar, a dented minivan, a derelict car and car parks. Open Images image labels oil:Hatchback | oil:Supermini | oil:Hot hatch give real hatchbacks (Commons search is rate-limited from containers); 16 kept after the eye-check. On checked refs the body variants score the same (loft -4.3, panelled -4.38, rounded nose -4.35), so earlier body tuning was noise. What moved it: an eye-level front 3/4 shot like the refs (side_on -30, cam_elev 12) -4.2, and glossy non-metal paint, grime 0.05, darker glass -4.1. Black window surrounds (window_trim) read better by eye, -4.3 (noise). Brighter urban_street_01: -4.3. Still "less typical than 100%": our frames are darker and flatter than the daylight refs. The white roof is real sky reflection at a grazing view, not dust.
## Coach body: curves from an end turn-under, lines laid on the pre-hole skin (coach, 15 Dec)
- A coach reads as a box from its flat ends and straight underside, not its sides. Fix: each loft section maps x per point (ein(z): no turn-under above the waist, full at the swept-up bottom corner) and the belly sweep starts at 0.3 of the half-length; the side elevation becomes a rounded tub under a straight waist. Spec keys end_tuck_rear/front, belly_sweep, roof_crown.
- Gold lines, beads and panel loops are placed by raycasting a BVH of the hollow skin taken BEFORE the window/door holes are cut, so every line sits on the curve 3 mm proud. Interior floor cloth and bench bases are INTERSECTed with an inner shell 5 mm inside the skin, so nothing pokes through the curved belly or ends.
- Parts hung from a curved body (springs, hangers, boot stays, brake boss) take their end from a raycast to the body or boot, never a fixed z/y.
- Road-coach wheels: 14 spokes hind, 12 fore, staggered oval spokes, felloes in n/2 segments with visible joints, iron tyre a little narrower than the felloe (no coincident side faces for world_rules).
- 15 Dec (b3 motorcar detail, duet/b3-motorcar-detail): problem: the motor car's buttoned bench read as plain pillow boxes (button boxes invisible), the lamps as jittered wooden logs, the wire wheels as thick one-way spokes on plain tyres, and fine detail added as geometry blew the triangle budget (83k vs 60k). Cause: bar() jitter and scan normals on parts that are turned or upholstered; an even mesh grid that never hits the button points; detail paid for in triangles. Fix: turned() lathe parts with metre UVs (u round the turn, v along the profile); tufted() shells whose grid lines run through the button lattice at quarter steps (every button, crown and crease is a vertex); pleat creases, button wrinkles, tyre tread, radiator cells and ribbed mats built in the material from those metre UVs (_detail: Bump + colour mix) so the atlas bake carries them in the normal and albedo maps for no triangles; 40/48-spoke cross-3 lacing on two dished flanges. Coachlines as raised beads must stand 1.6 mm proud with the uprights stopping short of the rails: world_rules surfaces bins faces by the millimetre, so a 0.5 mm line read as 12 coplanar pairs. Gate: motion/doors/wheels/seats PASS seeds 1,2; glb_audit PASS; world_rules PASS (surfaces 0 pairs); 57.7k tris.
- 15 Dec (b3 motorcar detail pass 2, duet/b3-motorcar-detail): problem: the dash read as a rough log, the wings as lumpy scan bark, the column as a jittered stick, and the body as factory-new paint. Cause: rough_wood and bar() jitter used for fine joinery and enamel; no wear model. Fix: fine_wood (scan at 4x scale, low contrast, Wave grain, tiny bump); smooth enamel wing material; sbar column; shared vehicles/bakedetail.py with paint_wear (world-position chips low on the body, rain streaks, rubbed edges by Pointiness, dust packed in recesses, panel seams by world-axis period) baked into the atlas for no triangles. Front guards need drop 0.012 and radius R+0.078 or the steered front wheel hits them (MOTION catches it). Gate: motion/doors/wheels/seats PASS seeds 1,2; glb_audit PASS; world_rules PASS.
- 15 Dec (b3 Highward vehicles, duet/b3-highward-vehicles): problem: the sky skiff (-5.2) and sky tram (-5.5) read as clean CG models, with even factory paint and no trim. Cause: Highward forms get no craft grime by default (grime 0 unless the spec sets it), and their paint was one flat value with no wear, breakup or roughness change. Fix: per-item fit settings, each one on its own: wear_trim (skiff: black rubber frame round the windscreen; tram: stainless rain deflector with a turned-down lip over each doorway), wear_paint (vehicles/bakedetail.py paint_wear with two new terms: mottle, a two-scale noise darkening for material breakup, and rough_var, roughness varied ±rough_var around the base value; plus chips, rain streaks held to their band, rubbed edges and recess dust, baked into the atlas for no triangles), and grime/grime_h set in the spec (skiff 0.35/0.6, tram 0.3/1.2). Gate: MOTION and door_frames PASS seeds 1,2; atlas PASS; tram glb_audit PASS; skiff glb_audit fails on baked_lacquer specular 0.52, the same as the base; skiff world_rules PASS; tram world_rules fails rest (hangs 20 mm, it rides a cable) and 1 coplanar pair, the same as the base; vehicles unittests OK; Highward fit build PASS for both; test_highward_rules keel_r_share fails on the base too.
## Audit fixes: cone-tip UV collapse, bare Al-Li as metal, white water wall, stale CATALOG.md (15 Dec, duet/b3-audit-fixes)
- Problem: hw_district_island_tiered failed uvcollapse (0.87 % of its surface; 18,539 m2 of keel backing on one texel). The suborbital hop and crew launcher failed albedo without the white_ok id list, and so did the transfer ship. tests/test_catalog failed on the base branch.
- Cause: the tiered island is the only island with a CONE tip; its 29 backing rows under the tip were collinear, so lod.py's collapse decimation removed them for free and the tip strips became tip-to-shoulder slivers whose UVs collapsed. Bare Al-Li was modelled as metal 0.0 at 0.62 (a pale grey plastic, 42 % of the hop's atlas). The water wall was 'water_tank', a white coat with no white word. catalog.json got a 14 Dec note (7700e75) without catalog.py --md.
- Fix: a cone tip's backing takes only its end rows (same surface; HW_CONE_TIP_ROWS=0 for the old rows); al_li is a metal at 0.78 linear in rocket.py, capsule.py and railcraft.py (SPACE_AL_LI_BARE=0 for the old coat), specs regenerated from the designers (the hop and launcher specs also gain the spec 1.0 on hull_paint/window_glass that a484a48 put in the designer but not in the JSON); 'water_tank' -> 'water_tank_white' in ship.py and finish_specs; CATALOG.md regenerated.
- Gate: rebuilt island (CPU) PASS, collapsed area 218 m2, views within render noise (mean diff 1.2-1.7 of 255); 5 rebuilt space craft PASS on the base audit and on the white_ok audit, item list on and off; space/tests/test_finish_names.py (bright metal-class finishes are metals, bright paints carry a white word, designers regenerate the committed specs) passes and fails on the old files; tests/test_catalog OK; highward suite on full builds gives the same 2 failures and 22 errors as base (keel_r_share limit, tiered_keel_drawn_thin fault message, walk crafts), none new.
- 16 Dec (vehicles, motorcar rethink after ref audit): the eye-checked brass-era refs (19 kept) nearly all stand HOOD UP on varnished wooden artillery wheels with a brass-framed windscreen; our low open wire-wheeled tub matched none of them. motorcar() spec keys hood / artillery / glass_tint / paint_rub / spoke_wood add them (all gates pass, 817 kg). CLIP realness stayed level (-9.65 -> -9.84, noise ~0.3) although by eye it reads like the refs: realness for this car is not shape. Tried, no gain: darker spokes + less rubbed paint (-10.3), car-show tarmac backdrop (-10.7, contrast z -1.8). Clear glass renders as a dark green board in the field shot (no transmission there): keep screens small and dark. Gotcha again: an inline '# comment' added before '; next = ...' on one line swallowed code (NameError yw): comments at line end only.
## white_ok material class in glb_audit (shared qa, 15 Dec, duet/b3-white-ok)
- Problem: the albedo rule (>= 50% texels brighter than linear 0.3) false-failed white-painted aerospace and pale-stone inventions, so whole items went on the qa/white_ok.json id list, which also waves through any unmarked white part on them. The name list let every 'plastic' through, so a stand-in or default plastic that came out near white passed.
- Cause: the white words lived only in glb_audit (not shared), had no paint / pale stone / frost words and did have 'plastic'; crafted atlases are ONE material ('baked_lacquer'), so a name list could never see their parts; bare-metal texels in an atlas (steel truss, foil) were judged by the dielectric bar; uvstretch/uvcollapse read TEXCOORD_0 even when the textures use TEXCOORD_1 (clay pot 'bake' UV).
- Fix: material_words.json 'white_ok' (white, pale, white_ok marks; paint, enamel, powder coat; limestone, marble, chalk, lime, gypsum, alabaster, travertine, quartz, plaster; frost, snow, clear; the old words) without 'plastic' (a real white plastic is named white); WHITE_OK_MAX 0.9 ceiling even for white_ok (blown stand-ins); see-through (transmission) finishes not judged; a crafted atlas that fails is re-judged per source material through craft.py's raw_N.matid.png found beside the glb (or MATID=), leaving out white_ok and bare-metal texels (never stricter than before); UV rules read the material's texCoord. GLB_AUDIT_ITEM_WHITE=0 audits without the id list.
- Gate: qa/tests/mutate_sweeps.py PASS, 34 glb_audit cases (9 miss on the old code: unmarked white plastic FAILs, thermal paint and frost PASS, blown white paint FAILs, see-through tank, matid atlas, bare-steel atlas, two UV-set cases). 113 repo glbs: 0 verdict changes. CPU builds (fit glbs, 128 px, before delight): space 12/12 and highward 14/14 albedo-clean with the id list (highward's one FAIL, uvcollapse on hw_district_island_tiered, is the same before and after). Without the id list: space 4 FAIL -> 3, highward 3 -> 2; what is left is real spec PBR: al_li (bare alloy, metal 0.0) on hop/launcher, white water_tank unmarked on the transfer ship, and hw_paper_glider, one source material so craft writes no matid map.
- DUET TECHNIQUES TAKEN (15 Dec 18:40): glb_audit white_ok class (white paint, pale stone, chalk, frost free of the albedo bar; plastic is
  not; WHITE_OK_MAX 0.9 linear catches blown stand-ins; see-through finishes skipped), crafted atlas re-judged per source material from
  craft's raw_N.matid.png, UV rules read the texCoord the textures use (bakes on TEXCOORD_1). 113 repo glbs: no verdict changes.
- 15 Dec (b3 hatchback detail, duet/b3-hatchback-detail): problem: the hatchback read as a clean CG shell: no window seals, factory paint, dust only in a thin band at the wheels. Cause: no trim parts at the glass; craft's grime pass is the only wear and stops at 0.3 m. Fix: spec flag baked_detail: black rubber seals (loop_tube on the glass border) that ride with each door and the tailgate (added to their mover lists, or they stay behind when it opens); shared vehicles/bakedetail.py paint_wear on car_paint: stone chips on the sills and nose, road-spray streaks 0.15-0.62 m, dust packed in the shut lines; grime 0.2, grime_h 0.35 (on duet/b3-hatchback-combined: Wavecairn's ref-checked grime 0.12 and glossy paint kept, seals ride outside its window_trim). Streaks run up to the window line read as painted stripes on a modern car: keep them to the spray zone. Gate: motion/doors/wheels/seats PASS seeds 1,2; glb_audit PASS; world_rules PASS; 84.2k tris (90k).
- 16 Dec (vehicles, Duet b3 hatchback-combined review): merged as code, spec baked_detail left FALSE. Same build, same checked refs, 3-view median: baked_detail on -4.6 vs off -4.32 (the earlier -4.07 run shows render-to-render noise ~0.3). Baked chips/road spray/shut-line dust did not move CLIP realness; luma z -1.6 and contrast z -1.9 are the standing gaps.
- 15 Dec (b3 coach detail, duet/b3-coach-detail): problem: the coach read as clean new paint with no wear, seams or trim beyond the lining. Fix: spec flag baked_detail: black iron rain drips over each door (above the door top so the swing is clear); shared vehicles/bakedetail.py paint_wear on coach_paint (varnish rubbed to the red-brown ground coat on edges, chips low on the belly, rain run from the cornice to the waist, dust in the beading, roof canvas laps every 0.46 m) and on wheel_paint (rub, dust); grime_h 1.6 so craft's road dirt reaches the belly. Lesson: the first try showed grey blotches over every lower panel; split builds (no wear / chips only / rub only) cleared all three, so it was the streak term, which ran at full strength below its band; fixed in bakedetail.py (streaks stop outside their band). Wear reads lightly on near-black paint. Gate: motion/doors/wheels/seats PASS seeds 1,2; glb_audit PASS; world_rules PASS; 57.4k tris (90k).
- 16 Dec (vehicles, Duet b3 coach-detail review): merged and kept ON. Coach 3-view median on the 12 eye-checked refs -11.4 -> -10.09 (beyond the ~0.3 noise): iron rain drips, rubbed varnish, chips and dust in the beading help a coach-painted wooden body where the same kind of baked wear did nothing for the hatchback's modern paint. Still FIX: the checked refs show horses and drivers; a standing-coach museum set (met: via pod) is needed for a fair verdict. Merge note: bakedetail.paint_wear conflict resolved to hukg42's superset (mottle, rough_var).
- 15 Dec (b3 Highward fixes, duet/b3-highward-fixes): problem: three gates were red on hukg42 before any new work: the sky tram had 1 coplanar face pair (world_rules surfaces), the skiff's white paint was flagged 'dulled' (specular 0.52 on a dielectric finish), and test_highward_rules failed keel_r_share. The tram's 20 mm float reported earlier was not real: it came from judging the raw craft file; the shipped (fit) cabin sits on its dock pads, rest PASS. Cause: (1) the carriage's axle nuts ran 0.21-0.25 m, starting 2.5 mm inside a 25 mm rocker plate next to its inner face, and LOD made the two faces one plane; (2) 'paint' is classed natural sheen (0.5), but a skiff's composite white is a clear-coated gloss like car and jet paint; (3) the keel limit was widened to 2.5 decks on 13 Dec (districts use 2.0) and the test still planted 1.2 as a fault. Fix: nuts on the plate's outer face (0.226-0.265, axle through to them); skiff paint, duct and accent spec=1.0 behind fit gloss_coat (default on, rough 0.25), the check left as it was; the planted fault moved to 3.0 with the reason in the test. Gate: shipped skiff and tram world_rules PASS (surfaces 0 pairs) and glb_audit PASS with no notes; MOTION/door_frames PASS seeds 1,2; keel_r_share test passes; vehicles unittests OK. Judge world_rules on the fit output, not raw craft.
- 15 Dec (b3 Highward vehicles, duet/b3-highward-vehicles): problem: the sky skiff (-5.2) and sky tram (-5.5) read as clean CG models, with even factory paint and no trim. Cause: Highward forms get no craft grime by default (grime 0 unless the spec sets it), and their paint was one flat value with no wear, breakup or roughness change. Fix: per-item fit settings, each one on its own: wear_trim (skiff: black rubber frame round the windscreen; tram: stainless rain deflector with a turned-down lip over each doorway), wear_paint (vehicles/bakedetail.py paint_wear with two new terms: mottle, a two-scale noise darkening for material breakup, and rough_var, roughness varied ±rough_var around the base value; plus chips, rain streaks held to their band, rubbed edges and recess dust, baked into the atlas for no triangles), and grime/grime_h set in the spec (skiff 0.35/0.6, tram 0.3/1.2). Gate: MOTION and door_frames PASS seeds 1,2; atlas PASS; tram glb_audit PASS; skiff glb_audit fails on baked_lacquer specular 0.52, the same as the base; skiff world_rules PASS; tram world_rules fails rest (hangs 20 mm, it rides a cable) and 1 coplanar pair, the same as the base; vehicles unittests OK; Highward fit build PASS for both; test_highward_rules keel_r_share fails on the base too.
- 15 Dec (b3 lift hull + paper glider wear, duet/b3-highward-fixes): problem: the lift hull read as a clean CG envelope, and the paper glider as a flawless sheet. Cause: no wear model on either; paint_wear's rain tracks were car-sized (scale 45: ~2 cm wide), which reads as fine noise on a 57 m hull. Fix: paint_wear gains streak_scale (default 45, unchanged for cars); hull wear_paint: rain runs from the equator down the flanks at streak_scale 4 (tracks a hand wide, metres long), dirt in the cell seams, panel-to-panel mottle and sheen, chips round the keel hardpoint and pads, craft grime 0.2 low on the legs; glider wear_paint kept faint on purpose (mottle 0.06, handled edges, fold creases) because the clean glider already passes. No trim on either: neither has a believable seal or edge to add. Gate: build_items fit PASS (lift hull, dock, skiff, tram, glider); world_rules and glb_audit PASS on all four shipped glbs; cross_check PASS (hull carries 11000 kg, edge gap 0.079 m); test_highward_rules all pass but every-item (districts not built).
- 15 Dec (b3 highward island, duet/b3-highward-island): problem: the island's keel read as a pale, evenly tiled shell with nothing of known size (Wavecairn re-check -9.2 vs steel-tank refs, bar -4). Cause: no paint history (one clean tone per batch, a checkerboard of batch tones), no service kit, a bare roof edge. Fix (all flags default 1, all 0 = the old raw glb byte for byte): HW_KEEL_FADE (big sun-fade mottle, a few touched-up and faded panels per bay/row), HW_KEEL_STREAKS (rust and dirt runs under every cell row, ring, tier and gallery, scupper overflow tracks, rim soil wash), HW_KEEL_GROWTH (damp film on down-facing and north faces, moss on ledges), all world-position shader graphs baked into the albedo like vehicles paint_wear; HW_KEEL_KIT (roof scupper spouts, 4 cable risers with clamps, 2 caged ladders), HW_ROOF_EDGE (soil lip, gravel edge path, grass tufts thinning to the edge), HW_KEEL_SEAMS (cell backing in the skin tone x0.45 instead of near black). Ladders and tufts only on items budgeted >= 400k tris: on the 240k lobed/tiered islands they decimate into coplanar pairs (lobed surfaces 34 -> 61 with them, 33 without). Rock strata/scree deliberately not built: the spec is a ceramic-cell tank keel, refs are steel tanks, and loose rock would have to be lifted. Gate: main 2048 raw tris 389,321 -> 412,626 (budget 480k), CRAFT_ATLAS 0.394 PASS, glb_audit PASS (same dulled-lacquer note as base), world_rules solids/rest PASS, surfaces 20 pairs = base; lobed/tiered BUILT PASS, surfaces 33/20 (base 34/20), cross_check PASS. Note: the spec's stone weather (vc grime) makes the camouflage blotches and dark seam lines in both builds; a paint preset reads cleaner (sheet column 3), Wavecairn's call.
### Duet techniques taken (15 Dec 21:30, via buildings thread u3aduz b3fdc12d)
- qa/use_props.py: slender vessels get a finer voxel step (narrow side >= 24 cells, capped ~300k cells); a lidded 'store' counts its closed cavity as held volume. Clay pot, reed basket and water skin give identical numbers before and after.
- qa/decor_rest.py (buildings only, needs buildings/plan.py): furnished items rest on floor/host within 1 cm, wall items within 3 cm of the wall, no two items overlap.
- NOT taken: b3-room-shell. Its lived-in wall/floor grime layer scored WORSE on checked refs (terrace living -6.13 -> -7.84 with old light) and its light pulled real-scan controls down 0.15-1.2. Lesson: test a room-wide look on 2+ rooms against controls before building more on it.
- (21:50) common/weathering.py from duet/b3-tools-fix-3 (devices thread asked): hold points may set wear_len_m, wear_r_m, wear_k, wear_tint, wear_edge for a harder/darker grip that reads at 2 m. Unset = old grip exactly. Only these hunks taken; the branch's older copy would have dropped size_max, apply_vc and the own-texture skip.
- 15 Dec (b3 work vehicles, duet/b3-work-vehicles): problem: the goods van, tug and cart (no fair photo score yet) read as clean CG: bright silver van wheels, an evenly painted tug, a cart with no road on it. Cause: no wear in their shaders, and craft's grime and weathering.py only add broad dust and greying; a first wear pass at car settings vanished under that later greying (dark mud on grey wood has the same value). Fix: vehicles/bakedetail.paint_wear on every painted, wood and iron part plus forms.py _wear_zone (world-position masks baked into the atlas, no triangles): van oxide rubbed to wood, rain runs, rust bleeding under the strapping, lapped roof canvas, wheels bright on the tread and oxide on the faces (own wheel_steel); tug rust runs (streak_scale 5 on a 28 m hull), fender scrapes, plate butts, boot-top tidemark, sooted and heat-browned funnel, pitched deck seams; cart mud spray, dried mud caked on the rims by radius (stays put as the wheel turns), black shiny axle grease at the naves, yoke polished where the necks bear. Wear colours chosen against the weathered colour, not the scan (dried mud paler than grey wood). Flags VAN_WEAR, TUG_WEAR, CART_WEAR (0 = old build, byte-identical GLB). Gate: motion 33/33 specs seed 1 + the three at seed 2 PASS, vehicle unit tests 41 OK, planted faults, glb_audit unchanged from base, fit PASS x3.

- 16 Dec (vehicles, Duet b3 work-vehicles review): merged, wear flags left on. Cart 3-view median (unchecked bullock-cart refs, same as before) -4.76 -> -4.68 = level; contrast z -2.6 stays the cart's gap. Goods van and tug not scored: their eye-checked sets are too few (4 each) until the Commons fetch (vehrefs16) lands.

- 15 Dec (b3 motor car form, duet/b3-motorcar-form): problem: the owner said the motor car still reads as basic graphics. Cause, from renders: the tub and bonnet were flat bevelled boxes, the wings stopped in the air over a floating board, the radiator was a brass box, the lamp lenses were opaque white discs on black, the wheels were a ring tyre on a ring felloe with a bar hub, the dash was bare, the underside empty, craft grime 0.7 plus paint rub 0.45 read as dirty plastic. Fix: motorcar_form.py behind MC_BODY/PAINT/HOOD/BRASS/LAMPS/WHEELS/INTERIOR/UNDER (on; all 0 = the old glb byte for byte): lofted barrelled tub, crowned bonnet halves (same pivot), swept radiator shell, wings swept onto the board, real artillery wheels, Fresnel glass lenses on parabolic reflectors, tarnished brass, stitched bound hood, dash instruments, engine and drive line. 64k -> 88.8k tris (spec 90k). Lesson: a helper file exec'd into forms.py shares one namespace with every form: name new helpers with a form prefix (my _rrect replaced forms_late's and broke the coach; renamed _mc_rrect).
- 16 Dec (b3 motor car pass 2, duet/b3-motorcar-form): problem: the rebuilt car still read as CG (flat even black paint, no reflections, a flat radiator, smooth hood, tyres sitting on the ground like rings). Cause: no clear coat on the lacquer; the radiator cells were only a texture on a flat face; and the Bump node MULTIPLIES Height by Distance, so _detail heights written in metres with dist 0.002-0.004 (canvas seams, honeycomb, tread, tarnish) bake to a few micrometres, nothing (bake test: 1 mm sine at dist 0.002 gave one 8-bit step of normal; at dist 1.0 it gave the true slope). Fix, motor car only, flags on by default: MC_CORE (tubes and fins 34 mm deep over a dark plate, tw_texel 0.15), MC_COAT (fit.clearcoat + waviness and orange peel in metres at dist 1.0), MC_PULL (hood seams at dist 1.0 + pull wrinkles at the bows and drag wrinkles at the tacked edges), MC_TYRE (car 4 mm lower on a clamped contact patch, lower sidewalls bulged, dust low on the tyre). 89.7k tris. Gate: a new shader height must show in a baked normal; write heights in metres and use dist 1.0. Shared helpers (tread_rubber, honeycomb_core, tufted_leather, ribbed_mat) still use the small dist and are left as they are for their owners.
