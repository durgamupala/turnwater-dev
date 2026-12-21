# One recipe for real people (Ama method, generalised)

Owner, 21 Dec: once Ama is perfect, the same tech makes the elder, men, women, children, then many people.
This file is that recipe. Every fix found on Ama or the band man is a STEP (always do it) or a GATE
(a check that must pass before the next step). Add to it whenever a new fault is found and fixed.

Scope: one real body scan (CC-BY, HSRD) -> rigged, era-dressed, phone-ready glb.
Scripts live in this folder (hybrid/, hybrid/dress/, hair/, param/, gpu/); the face thread's chain is
turnwater-dev ku2jai tools/pipes/humans/hybrid/ (ama_full.sh, build_phone2.sh).
Scan and donor textures are of real people: never commit glbs or images that carry them.

## 0. Pick the scan
- STEP: choose by age, sex and build. Prefer a scan with the head facing straight, mouth closed,
  arms clear of the body, hands open. Clasped hands, hair over the neck and dark clothing are known pain.
- GATE: licence allows commercial use; no visible brand or text that can't be painted out.
- Children and babies: no HSRD scans exist. Use the parametric child bodies (bodies/types) with the
  same dressing steps below. This part of the recipe is still open.

## 1. Fit and rig the scan (scan_rig.py)
- STEP: fit the D body (our rigged base) to the scan by keypoints.
- GATE (band man root cause): print the fit's scan_pose for neck_01 and Head. If the person looks
  straight ahead, any big twist or pitch there is a fit error. Set both to identity (fit_nohead.json),
  or the neck tears when unposed.
- STEP: straighten a turned head in the scan itself (scan_neck.py, smooth twist field, no radial fade),
  then rig with RIG_HEAD_YAW=0 RIG_NECK_SWAP=0 RIG_NECK_SMOOTH=60 RIG_CUT=3.
- STEP: scan neck weights blend neck_01 -> Head by height through the chin band (band/neckw2.py).
  Without it, under-chin skin rides the torso and juts out as a flap once posed.
- GATE: judge the neck only in the POSED blend, never in a rest-pose render.

## 2. Face, eyes, skin (face thread)
- STEP: repaint baked reflections out of the irises (face_texels.py + face_eyes.py; dark flat iris,
  lid shadow). Roughness map: cornea .06, sclera .22, lips .4, T-zone .5, base .6.
- STEP: keep the scan's own face texture; skip donor-skin mixing and smoothing (they go waxy).
- STEP: rebuild a torn throat with neck_resurf.py. GATE: bake miss well under 1.0. On very dark skin
  the skin-texel thresholds reject everything (band man: miss 1.0): tune NR_HUE / NR_DARK first.
- STEP: hands: drop the scan hand and wrist, use the D hand (hand_swap.py), WELD it (HS_WELD_MM 3),
  gain-match its skin to the scan hand. Curl fingers in the idle pose (POSE_FINGERS_CURL 12).
- GATE: judge skin under the game sky (env_late_afternoon.hdr), not grey studio light.

## 3. Hair
- STEP: hair as real fibres on the scan (hair/scan_fibres.py), coils or curls per person, then cards or
  shells baked from the strands for the phone.
- STEP: put hair-shell faces on the throat, hairline and temples back to skin (prep rules).
- STEP: weld the hair shell at 0.5 mm before decimating; lock hair weights to the head.
- GATE: no grey flakes. Scan highlights fail the luma test: tune --luma / --shell-in, don't pull the shell harder.

## 4. Dress for the era (scan_dress.py + wear pipeline make.py)
- STEP: drop scan cloth and foot faces, put the D body under, add wear-pipeline garments built on the D body.
- STEP: class map. On dark or black clothing, colour classes fail: class by bone weights (band/cls_bone.py).
- STEP: tone the D body skin to the scan skin by median ratio (band/tone.py).
- Garment rules learned the hard way:
  - Tunic: convex 1.0 makes shoulder pads (mascot look). Use convex <= .5. Colour about 80-122 red
    (above 140 reads as nude skin).
  - Skirt: one tube (hide_skirt.py), smoothed weights, no slits.
  - Sleeves end at the wrist with a built cuff band. Clamp the sleeve; never delete it (deleting leaves a saw edge).
  - Under-layers: cut the faces the outer layer covers. Pushing verts makes spikes.
  - Never push vertices one by one on a solidified garment: both shells flatten into saw-teeth. Move per
    (angle x height) cell, smoothed wide, same delta for every vert in the cell.
  - Moccasins: wear_ama_moc_v9w.json (no 7 mm sole-line seam: it cut a saw-tooth round the sole),
    footwear_v9w.patch (heel_round, smooth_bottom), v9w_moc_env.sh (snug shaft, rolled cuff, U seam,
    leggings taper in but held 3 mm outside the leg).
- GATE: clear glTF custom (split) normals before judging garment geometry. They hide faceting and
  saw-teeth that appear in game once the pack clears them.
- GATE: drop the importer's Icosphere/Cube helper meshes (orange specks).

## 5. Pose
- STEP: pose_idle.py with a mocap idle clip. Per-person fixes are env flags: HEAD_LIFT_DEG,
  HEAD_YAW_DEG, HEAD_ROLL_DEG, HEAD_UP_CM, CLAV_DOWN_DEG, POSE_ARM_OUT_DEG, POSE_FINGERS_REST.
- GATE: the face looks ahead, relaxed (not up, aside or dazed), feet planted, the neck shows.

## 6. Review (the owner never finds defects)
- GATE: full-res close-ups of hands/wrists, neck/collar, every seam and hem, legs and feet from 8 sides,
  plus 8 full-body views. A FRESH reviewer subagent with no stake, given this checklist, hunts defects.
  Fix and repeat until zero majors. Judge at the distance the person will be seen
  (6 m+ for band members, close-up for hero characters).
- Render tools: gpu/shot.py (SHOT_HIDE regex isolates the mesh making a defect), region_shot.py IDPASS=1
  (flat colour per mesh), feet8 view set.

## 7. Phone pack (face thread)
- STEP: build_phone2.sh: lock_weights, pad_tex, swap_tex, split_head, weld + meshopt simplify (never
  Blender collapse decimate on UV-split meshes), join_cards, game_pack. LOD0 about 60k, LOD1 about 18k.
- GATE: the LOD1 neck, skirt and hair don't vanish (THIN_MIN per mesh).

## Status by person (21 Dec)
- Ama: launch v7b at 6 m+. Open close-up items: jaw underside, headwrap, finger shape, moccasin shape.
- Band man HSR0042-018: 4 majors at 6 m (torn jaw edge, tight tunic, tights-like leggings, short neck).
  He needs the neck rebuild from step 2 working on dark skin. Held for after launch.
- Elder (tribe thread), children, crowds: next, once the steps above are proven on Ama.
