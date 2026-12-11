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

## Placement and the shot
- Objects looked pasted (owner 11 Dec, on every surface). Causes: in-focus object over DOF-blurred dome ground; no contact shadow; base sitting as a clean line; camera too low vs the HDRI's eye height. Fixes (qa/prop_shot.py): CAM_ELEV 20, in-focus ground patch, contact clumps at touching points, SINK 1 cm, soft contact AO. Gate: qa/paste_gate.py (contact, focus vs ground beside the base, grain, shade cast, base broken).
- A real-scan control must pass the same gate in the same shot first; if the control fails, the shot is wrong, not the asset.
- The added ground patch can itself read as a pale disc: grade it to the backplate's ground colour and saturation, feather it into the photo.
- dry_branches_medium_01 is a metre-plus pile, not a twig: never use it as contact cover.
- An empty frame passed the photo stats once (decal framed as subject). prop_shot now fails empty frames (PROP_SHOT_EMPTY); helpers are tagged tw_aux.
- Things built as used can float in a still photo (travois crossing held up, nobody pulling): photograph them at rest (vehicles/rest_pose.py).
- Boats: opaque water + hull outline cut from the water, camera looking into the hull; cut only when the hull holds water.

## Shape and physics
- Image-to-3D fills gaps and flattens lattices (waist 0.85 vs 0.30): build open structures from parts (invent/craft.py).
- Many-part objects: mass from each closed part's signed volume after merging verts; voxel sign tests read overlaps as solid (4x).
- Round runners read as steel tube; split boards on edge read as wood.
- Blender exits 0 on Python errors: check outputs exist and py_compile scripts before a pod run.
- Removed LOD nodes stay in import lists: guard with ReferenceError (prop_shot UPMASK crash, vehicles20).

## Reference photos
- Commons query decides the bar: 'ox cart'/'bullock cart' give painted spoked modern carts; 'travois' gives sepia snow plates. Check what the refs show before blaming the asset.
- Near/far ground colour ratios vary 0.3-2.7 across real photos: not usable as a gate.

## Pods
- Pods die at 4 h; their disk goes with them (results needed later must be pushed or rebuilt). Never reuse a pod name or a job name (.jobs-done).
- Check queue.txt and live pods before naming a pod; merge queue.txt, never rebase.
