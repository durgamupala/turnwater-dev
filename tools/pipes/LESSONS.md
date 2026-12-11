# Pipeline lessons (shared by every asset pipeline)

Read this before starting a new asset type. Add a line whenever you find something: problem, cause, fix, and the
gate that now catches it. One line each, newest at the bottom of its section. Threads: build (invent, vehicles, people),
realistic assets (props, buildings, materials, water, scatter, qa), household.

## Use and contents (owner rule, 11 Dec, applies to EVERY pipeline)
- Every item is usable in its OWN real way, worked out per item without being told: a bottle unscrews and pours, a carton opens and pours, fruit peels or is cut, bread is sliced, a pan heats, a drawer slides, a tap turns, a door hinges. Write the verbs and their parts (cap, lid, flap, peel) into the glb's tw extras as use points/moving nodes, and check them (household/use_check.py).
- Every item comes with what naturally belongs in or with it: a fridge holds drinks and food, a stove has pans and a kettle, a sink has soap and a sponge, a table has plates and cups, era I bowls hold food, a hearth has its tools. Contents are their own usable items (eat, drink, pour), placed in the host's slots (tw contents list), original packaging, never brand names.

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
- Indoor items (household): an indoor HDRI backplate + ground patch put a fridge visually on a bed and floors at the wrong scale (the HDRI floor is at infinity). household/room_shot.py builds a real room (scanned floor, plaster/daub walls, skirting, window with portal light, daylight HDRI outside, optional table) so contact, bounce and occlusion are physical; opt-in, prop_shot unchanged. Era I uses ROOM=hut (earth floor, daub desaturated, weak hearth glow): undesaturated clay scans + auto-exposure turned the whole hut orange.

## Shape and physics
- Image-to-3D fills gaps and flattens lattices (waist 0.85 vs 0.30): build open structures from parts (invent/craft.py).
- Many-part objects: mass from each closed part's signed volume after merging verts; voxel sign tests read overlaps as solid (4x).
- Round runners read as steel tube; split boards on edge read as wood.
- Blender exits 0 on Python errors: check outputs exist and py_compile scripts before a pod run.
- Removed LOD nodes stay in import lists: guard with ReferenceError (prop_shot UPMASK crash, vehicles20).
- Sheets laid over a lumpy base (hides on a bracken-filled bed) showed black holes: the base's noise was not in the support heightfield the sheet relaxed over, so lumps poked into the solidified sheet's interior (dark, unlit). Build the support from the SAME noise as the base mesh, + a few mm. Seen first in a flat-colour top-down diag render, not in the beauty shot. (household hide_bed)
- Hinged doors must be checked swinging, not just closed (household/use_check.py, 10 deg steps, per-part BVH overlap with the static parts): fridge door bins and gasket went through the cabinet side at 10-50 deg. Real fixes: hinge pin on the door's FRONT outer corner, door bins narrower than the opening on both sides, interior fittings start behind the bins' swing, top bin clear of the ceiling.
- A box liner with reversed normals kept its own front face and sealed the compartment, and the first 'inside visible' test passed because the ray hit that face. Remove faces by normal + position, and require rays to travel INTO the cavity (past the opening plane) to count.
- Open-ended tubes (a log stool's bark side with no bottom) give no volume to parity voxel tests: close every part's underside so mass, centre of mass and tip-over checks work.

## Reference photos
- Commons query decides the bar: 'ox cart'/'bullock cart' give painted spoked modern carts; 'travois' gives sepia snow plates. Check what the refs show before blaming the asset.
- Near/far ground colour ratios vary 0.3-2.7 across real photos: not usable as a gate.
- Read photo_titles in photo_ref.json BEFORE tuning to stats. 'open sea surface' gave SST anomaly maps and frozen Sea of Azov ice; 'iron age roundhouse' was 9/29 interiors. photo_ref now takes 'a | b' query unions, per-item CLIP negatives ('not') and title negatives ('not_title'); buildings drop interiors/models.
- Commons repeats one museum shot 3-4 times: dedupe at cosine 0.95; keep only on-topic photos (CLIP vs drawing/map/building/text/people captions).
- Realness z (CLIP photo vs render prompts) rewards an EMPTY backplate frame (+1..+2.5): never trust realness without the subject-in-frame check.
- Commons 'wooden dining chair' returned 38 shots of ONE museum Windsor chair (DPLA, many angles; dedupe keeps them): every render incl. the real-scan control ranked 0.00. 'carved wooden bowl' gave ritual/divination bowls, benches, pipes. Use 'a | b | c' unions of plain names (dining chair | wooden chair | kitchen chair) and not_title DPLA/ritual/etc. (household hh1)
- Real photos of home appliances are bright, tight and front-on (fridge fills the frame, white kitchen): a dim room with the item small read luma z -1.6 and 'less typical'. Household room_shot meters modern rooms to 0.48 and fills 0.72 for tall things against a wall.

## Pods
- Pods die at 4 h; their disk goes with them (results needed later must be pushed or rebuilt). Never reuse a pod name or a job name (.jobs-done).
- Check queue.txt and live pods before naming a pod; merge queue.txt, never rebase.
- A pod refreshes its src only once per queue pass: jobs queued in the same pass run the OLD code. Queue a fix-dependent job after the running pass ends, and check the job log for the new code's markers.
- RunPod pod name reuse picked up another thread's old queue lines (p27). Kill duplicates at once.
- Keep the local results clone sparse (git sparse-checkout per pod); a full clone hit 53 GB.

## Water
- Open sea: opaque body colour (path tracing can't carry the sun through glass into a volume); far plane below troughs; apply the Ocean modifier at render resolution; HDRI suns are smeared, so add a sharp 0.53 deg sun lamp for glints; capillary ripple bump layer for close water. A finer 40 m grid made it worse.
- Shore: depth-mixed body (turquoise opaque past ~1.5 m, glass+volume shallower); lacy swash foam; Poly Haven dense_sand reads as pale beach sand (coast_sand_01 grey-brown). Check mid-line code comments: one swallowed the foam link.

## Contents and the one checklist (household, 11 Dec)
- Problem: items were usable but empty (fridge with nothing in it). Fix: household/contents.py builders (bottle, carton, eggs, cheese, butter, yoghurt, fruit, pan, kettle, soap, sponge, remote, cups, bean jar, plate, glass, cutlery, berries); each is its own node ID_c_<name> with tw {content, kind, uses} and its own moving parts (cap twist, lid hinge/lift/peel). Root tw lists them in `contents`. Prints from labels.py (generic words, made-up barcode). Gate: qa/use_gate.py (tools/pipes/ITEM_CHECKLIST.md).
- use_gate bug: it took the first node with a `kind` as the root; content nodes carry kind too. Root = kind and not content. Brand check skips words that are a food's own name (an apple is a fruit).
- Door contents ride on the hinge node and must stay inside the door's swing envelope (fridge: in-door items end before the shelves' FC line). Door bins must be open trays, not solid boxes, or nothing can stand in them.
- A thick solid glass shell + liquid inside rendered BLACK at max_bounces 8 (light ran out of transmission hops). Fix: drinking glasses as one thin surface, liquid slightly inside; room_shot max/transmission bounces 12. Liquid surfaces must not poke through the container wall.
- glTF drops hide_render: a tap's water stream showed in every shot. Shots hide *_stream meshes unless USE_STATE=on.
- room_shot USE_STATE=open must not swing content lids (they keep their own state); open-state views look from the side away from the hinge (VIEW_AZ negative for right-hinged doors).
- (11 Dec) Hut room shot of the REAL bowl scan (control) was saturation z +3.1 vs real photos: the warm room cast, not the object. room_shot now applies partial camera auto white balance (AWB=0.6, grey world) before camera_post, as a real camera would. The bowl in its hut shot was already realness -0.9 vs control +0.1, the closest any household item has come.
- (11 Dec, owner previews) Stool top: a dark heartwood disc with a sharp edge read as a HOLE. end_grain now fades heartwood over many rings and weathers the top grey-tan. Bed hides and bark logs read pale/papery in sun: hide targets darker, bark graded like the stool's. Lamp shade stayed dark when on: light nodes carry tw glow [shade meshes] + glow_transmit (linen ~0.3); room_shot USE_STATE=on mixes a translucent BSDF into those materials (the game should do the same).
- (11 Dec) New: sofa, wardrobe, plank_chest. Gotchas: coplanar overlapping boxes (sofa base under the arms) render as BLACK patches: never let parts share a face plane. Hinge sign: for a door hinged at x=side*W/2 whose slab runs toward the centre, open_deg = +110*side opens outward. use_check: contents with tw hangs=True (garments on a rail, a throw on an arm) must touch their holder at the top (<=12 mm); low containers use look='down' for the inside-visible test. Forged iron straps: metal 0, dark, rough (metal 0.6 read as bright chrome in sun).
- (11 Dec, hh4) TV passed the photo bar in its room shot: first household pass. Every room shot failed paste: (a) fill light right behind the camera flattened contact shadows (-3% -> 33% with the fill overhead, FILL_Y), (b) the 2k wood_floor_worn read soft beside the subject (focus x1.6-1.8): 4k herringbone_parquet gives x1.1, (c) the "bluer shade" cast went away with (a). Chair room shot paste PASS locally. Household colour gate now judges the home (room) shot, not the studio shot. Ladle lay on its bowl's pole and tipped: baked rest tilt so bowl + handle end touch; lying utensils declare stable_margin_m.
- (11 Dec) Bathroom: washbasin + toilet (ROOM=bath: tiled floor). Toilet foot must run back to the floor under the cistern (stable margin -0.08 without it). Lids/seats hinged at the back open to about -90 deg (they rest on the cistern). use_check look_at aims the inside-visible test at small cavities.
- (11 Dec, devices batch 4) Grip check measured the OUTER hull through whatever sat above/below the grip (extinguisher carry handle read 89 mm through lever + valve). devices/use_check.py now measures from inside the grip part outwards first, and flat grips declare grip_across + grip_min_mm (spanner shank 5 x 17 mm). Cached printed faces (labels, dials) were reused after faces.py changed: make.py redraws a face older than faces.py. Separate head + shank parts left a visible 12 mm gap that every gate missed (all are per-use): look at one quick CPU room shot of each new item before queueing it.
- (11 Dec, devices) Anything under clear glass (compass card, watch dial) rendered BLACK in room shots: Cycles without caustics blocks light through transmission glass. household/room_shot.py now sets visible_shadow=False on meshes with Transmission > 0.5. Any other shot script with glass needs the same.

## paste_gate balance blamed albedo, not light (household + devices, 11 Dec)
- Problem: neutral grey/white objects (and real Poly Haven scans: hammer, camera, laptop, wooden chair/table/stove/stump in room shots) failed "subject shade is bluer than the scene shade".
- Cause: the rule compared raw shade chromaticity of the subject with shade on orange oak / soil, so any object less orange than the floor read "bluer".
- Fix/gate: qa/paste_gate.py now also measures each surface's own lit->shade blue shift (albedo cancels) and flags only when BOTH the raw cast (> PASTE_BLUE_MAX 0.03) and the shift difference (> PASTE_SHIFT_MAX 0.15, after the devices hammer control at +0.13) say the light is colder. All room controls of hh1/hh2 pass the balance part.
- Also (11 Dec): room_shot writes OUT.png.meta.json {surface: hard}; paste_gate then (a) takes the contact reference beside the base at the same rows (below a small thing on a table is the table edge or floor: radio read -76%), and (b) does not require a broken base line (clean contact is right on tables/polished floors). Hut floor scan now 4k (2k read soft: focus x1.6-4.1 on era I tools).
- paste_gate size rules (11 Dec, devices shots): subject_frame_h = subject height / frame. Flat things (< 0.12) only fail contact when > 95% black (a shaft's occluded strip is near black; a phone's 1-2 px band is its own edge). Focus limit grows as the subject shrinks: 1.4 x sqrt(0.3 / frame_h), capped at x2.2 (small things are mostly outline).
- paste_gate focus (11 Dec): 8k vs 2k hut floor did not move a ladle's edge-energy ratio (x3.9): smooth floors have little edge energy even when sharp. Added a contrast-normalised steepness ratio (95th pct Laplacian / region contrast); FIX only when both exceed the size-aware limit. Old soft-floor shots (hh2 controls x2.7-4.4) still fail both; room_shot also uses 8k scans under small subjects (NEAR_RES).
