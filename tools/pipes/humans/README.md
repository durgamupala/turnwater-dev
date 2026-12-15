# Humans: several people pipelines side by side (thread "Build realistic people pipeline", 11 Dec)

Same test characters (people/people.json: ama, walker, elder) through every approach, judged by the same gates
(people/rig.py motion gates, qa/photo_ref.py photo bar with a REAL scanned person as control, colour/patch gates).
The winner becomes the main path; good parts of the others are folded in. Bodies come out as a BASE LAYER
(fitted underclothes, bare feet, nothing baked on) so tools/pipes/wear (clothing thread) dresses them per era.

| id | approach | licence | status |
|----|----------|---------|--------|
| A  | Z-Image concept -> TRELLIS.2 -> people/rig.py (people/run.sh, owned by the build thread) | Apache-2.0 / MIT | rig PASS (ama, walker); photo bar contrast fails |
| B  | MakeHuman base mesh + macro targets, T-posed with MakeHuman's own weights (param/mh_body.py, param/to_glb.py) -> param/mh_rig.py (MakeHuman joints + artist weights on the game skeleton) | CC0 assets (MPFB2 data) | mh_rig PASS walker/elder (stretch 1.39-1.78, ref 2.16; people/rig.py gave 1.67-1.95 and a hand 20 cm off the wrist); no skin texture yet |
| C  | Real scans HSRD-100 (digitalrealitylab/HSRD-100 on Hugging Face) | CC-BY-4.0 (credit Digital Reality Lab) | control for the photo bar; texture + face source |
| D  | B's clean topology posed onto a C scan, scan colour baked to MakeHuman UVs, head shape shrinkwrapped | CC0 + CC-BY | building |

Motion: Quaternius CC0 clips (people/assets/motion.glb) now; CMU mocap (free for any use) next. MPFB2 ships a CMU rig map.
Not used (licence): SMPL/SMPL-X and everything built on them (LHM, PSHuman...), AMASS, THuman, Bandai Namco motion (NC), Hunyuan3D.
GNM Head (google/gnm-v3, Apache-2.0) is a candidate for the full-realism face track.

Data: MPFB2 data = `git clone --depth 1 https://github.com/makehumancommunity/mpfb2` -> src/mpfb/data. HSRD files are LFS on
us.aws.cdn.hf.co, which this container cannot reach: fetch on the pod.

## Rig note (11 Dec)
people/rig.py is made for image-to-3D meshes. On MakeHuman bodies it assumed the Quaternius shoulder height (0.844 H vs
MakeHuman's 0.795 H) and baked the arms 9 cm up, could not undo the A-pose forearm that hangs forward (hand mesh 20 cm
in front of the wrist bone, arms 6-9 cm short), and heat weights put whole hands on thumb_03. B and D now use
param/mh_rig.py: MakeHuman's own joints and artist weights (its "game_engine" rig has the game's joint names), game
rest directions/rolls kept so the shared clips stay valid, same stretch/squash gates as rig.py.

## Review of the owner's Duet-chat pipeline (branch people-cpu, tools/pipes/people_cpu, 12 Dec)
Owner asked (via coordinator, 12 Dec 01:25 UTC) to take what helps. Taken:
- **Ground contact** (their retarget holds feet/rolls on the floor): our shared clips left bodies hovering up to 7 cm
  (walker crouch). `qa/ground.py` measures every body's lowest skin point per clip at 60 fps and writes
  `motion/ground_offsets.json` ({body: {clip: dz}}), a root height offset the game adds per body and clip. Airborne
  clips get none. One shared clip cannot sit right on all bodies (crouch: walker 72 mm vs elder 9 mm).
- **Grip socket** (their props.py hand_frame) -> `motion/grip.py` on the game's joint names, for held props/bags.
Not taken: their retarget onto the MakeHuman default rig (our bodies already carry the game skeleton via mh_rig, so
the game clips play unchanged); glbanim.py meshopt reader (we read the unoptimised motion.glb; useful if a pipeline
must read the game's packed files); procedural hair/eyes/clothes (owner review: cap-like hair, see-through clothes).
For the clothing thread: drape.py (Blender cloth settle, pinned at shoulders/waist, LEATHER/SOFT_HIDE settings) and
animate.py hide_covered (delete skin fully inside a garment, keep 6 cm near hems) answer see-through/poke-through.

## Hair step: groomed cards for Ama and the Walker (Duet, CPU only, 12 Dec, branch duet/hair-step)
- `hair/groom.py` grooms to the people.json spec: Ama `--style braid` (dark hair pulled back to a cord tie, real-geometry
  three-strand plait down the back, tassel, temple strands, baby hairs); the Walker `--style loose --beard 0.012`
  (swept back, shoulder-length clumped hanks that hang behind the shoulders, short beard and moustache that stop at the
  chin edge). Atlas with 4 strand variants, vertex-colour depth, bent normals so cards don't shine as shingles.
  Same gates as cards.py (cover, loft, hairline, budget) plus `clear` (no hair inside the body at rest).
  `cards.py` is unchanged and still does crop, coils and long; run.sh picks groom.py for braid and loose.
- `hair/solids.py` (new): every frame of every clip in motion/game_motion_fit.glb, hair rebound to the body rig; a
  hair vertex more than 5 mm behind the nearest body face counts as inside. Gate: at most 0.2% of hair vertices and
  p99.9 depth within 5 mm in every frame. penetrate.py and self_hit.py skip hair, so nothing checked this before.
- Results on CPU: both PASS gates; solids PASS on all 43 clips, 1658 frames each (Ama and the Walker). cards.py on the
  same bodies: Ama failed all 43 clips (12 to 14 mm into the collarbones), the Walker failed 6 (head).
- Not run here: qa/defects.py (VLM on CUDA). Run it on the pod before merging.
- Limits: no hair physics; the plait and hanks ride the head, neck and upper spine (never the arms).

Note (12 Dec, asset register): the game still preloads the old placeholders people_man, people_woman, people_elder
(never placed). Retire them when pipeline people replace them; game code is parked until step 1 is done.

## Solids check on all 43 game clips (Duet, CPU only, 12 Dec, branch duet/people-motion-solids)
The solids check (`qa/penetrate.py --ground`, PEN_FPS=60, one body per run) failed 6 of the 43 clips in
`motion/game_motion_fit.glb` on the MakeHuman cast (Ama passed all 43):
Walker: Fixing_Kneeling, Hit_Knockback, Crouch_Fwd_Loop, Farm_Harvest, NinjaJump_Land (upper arm or elbow into the
raised thigh, 16-26 mm); Elder: Fixing_Kneeling, Idle_FoldArms_Loop (right forearm 13 mm into the chest).
`qa/solids_fix.py` repairs them with the check's own regions and inside test (read from `qa/penetrate.py`): for each
failing moment it tries the smallest of three natural corrections that clears ALL bodies at once, keyed over the
moment with 6-frame smoothstep ramps (wrapping round on loops, so loops still close):
- knee turned out about the hip-ankle line, foot planted (kneel 5 deg, harvest 7 deg, crouch walk 12 deg)
- elbow turned out about the shoulder-wrist line, hand and grip kept (folded arms 7 deg)
- shoulder lifted at the clavicle (knockback 12 deg on its first frame, ninja landing 9 deg, crouch walk 3 deg)
Result: 43/43 PASS on Ama, Walker and Elder at 60 fps (and at the default 10 samples per clip); the other 37 clips are
unchanged (largest bone change in them 0 deg). `motion/ground_offsets.json` re-measured: unchanged. The older
`qa/self_hit.py` gate got no worse (STEP=1 SUBF=2: Walker 38 -> 41, Elder 42 -> 43, Ama 40 -> 40; its remaining FIX
clips pass the solids check). Run with Blender 5.3 (bpy module); not re-run on 4.5.
    blender -b -P qa/solids_fix.py -- motion/game_motion_fit.glb OUT.glb motion/solids_fix_spec.json bodies/{ama,walker,elder}_base_bl.glb
Lesson: a channel the import keeps sparse (a clavicle keyed twice for a whole clip) holds its last key, so a repair
that reads the pose from the clip it is keying adds its turn up frame by frame (a 3 deg shrug became 54 deg). Compute
every frame's correction on the source clip and key every frame of each touched bone.

## Rig check with planted faults (Duet, CPU only, 12 Dec, branch duet/people-rig-faults)
`qa/rig_check.py` checks a finished body glb the way the game plays it (three.js: clips set each joint's local
rotation outright, pelvis moved in metres, weights renormalised by GLTFLoader), with numpy only, ~3 s a body:
    python3 qa/rig_check.py bodies/walker_base_bl.glb [--json OUT]      # RIG_CHECK file PASS|FIX {gates}, exit 1 on FIX
Gates: units (node scale 1, height 1.2-2.2 m, feet on the ground at rest and in Idle_Loop), bones (names and parents
match people/assets/skeleton.glb; foot IK chain and grip socket bones present), roll (each joint's rest within 10 deg
of the game skeleton), weights (raw sums 1, no zero, at most 4, valid joints, cross-side leak), far (no vertex follows
a bone more than 0.16 x height away), motion (stretch/squash on all 43 game clips), hinge (knees flex back, elbows
forward), fist (fingertips stay outside the palm in the fist pose and every clip), shoulder (body volume within 1.0%
with each arm forward 90, up 90, down 75). Wired into run.sh after fix_weights for B and D.
`qa/tests/rig_faults.py` plants ten faults in copies of a real body or the clip file and proves each one fails its gate
with a readable reason, while Ama, Walker and Elder pass: 10/10 caught, 3/3 pass. `--legacy BLENDER` adds the old
mh_rig.py gates as a "before" column (`qa/tests/legacy_gates.py`): they passed all ten.
    python3 qa/tests/rig_faults.py [--body walker] [--legacy blender] [--keep DIR]
Why the old gates missed them: Blender plays clips relative to each bone's rest and normalises weights, so a flipped
roll, weights summing to 0.7, a cm rig (ratios do not care about scale) and a renamed bone (its channel is just
dropped) all look fine there; stretch/collapse are body-wide percentiles, so one stray vertex or one backward knee
does not move them; and no test clip makes a fist or lifts an arm to 90 deg.
Fist pose changed in motion/hands.py: the old curl put every fingertip 28-33 mm inside the palm on all three bodies
(no game clip uses it yet). The new angles rest the tips on the palm pad (5-8 mm clear).

## Folded arms on Walker (12 Dec)
Our 60 fps self-hit check still found Walker's left forearm 51 mm into the right upper arm in Idle_FoldArms_Loop
(3 of 97 samples; FIX rounds made it worse). Fix is one constant offset over the whole clip, not per-frame keys:
upperarm_l twisted -5 deg about its own axis. Result: 43/43 clips clean at 60 fps on ama, walker and elder
(self_hit, STEP=1 SUBF=2) and penetrate.py PASS on all three. Lesson: when per-frame repair oscillates on a held
pose, sweep small constant offsets per bone/axis on the worst body, then check every body.

## More body types (12 Dec, CPU)
B bodies for a 4- and 8-year-old, a 14-year-old, a tall woman, a heavy man and a 75-year-old woman all rig with
param/mh_rig.py and pass qa/rig_check.py, with one exception: the 4-year-old's fist puts a fingertip 2 mm into the palm.
Finding: the clips carry adult pelvis heights, so the 8-year-old floated 23 cm in Idle_Loop. mh_rig now writes
`pelvis_scale` (body pelvis height / skeleton pelvis height) into the armature extras `tw`, fix_weights keeps extras,
and rig_check scales the pelvis translation by it. **The game must do the same** (src/cast.ts: multiply the pelvis
position track by tw.pelvis_scale) when it plays shared clips on non-adult bodies. rig_check's height range is now
0.7-2.3 m (toddlers). Still open for these types: skin tone by ancestry + underclothes on B (only D gets them from the
scan bake), a self_hit/ground pass that applies pelvis_scale, and a smaller fist curl for small hands.

### B skin + underclothes for every body type (12 Dec)
run.sh now paints B bodies instead of leaving them flat grey-pink: `param/b_parts.py` (UV part labels) ->
`param/b_albedo.py` (tone from the ancestry mix, mottling, warm cheeks/nose/ears, lips and brows found from the helper eyes)
-> `hybrid/skin_fill.py --mesh` (briefs cut in 3D, `--top` fitted band for women and girls 10+, auto linen when the dye is
too close to the skin) -> `hybrid/skin_detail.py --under` (pores on skin, weave on cloth) -> `hybrid/set_tex.py`
(keeps armature extras, so `tw.pelvis_scale` survives). The textured glb must pass qa/rig_check.py before it replaces
`B/<id>_base_bl.glb`. `bodies/types/` holds the six test types (child4, child8, teen14, tall30f, heavy45m, elder75f).
Bug fixed on the way: texels on a triangle edge clipped their barycentric weights without renormalising, so their 3D
position came out up to 1.8x too far; that left skin specks in the cloth and dark specks on the cheeks.
Fist: index curl eased to (77, 67, 27) so a 4-year-old's short index no longer enters the palm (adults stay 5-7 mm clear).

### Motion per body type (12 Dec)
qa/self_hit.py now plays `tw.pelvis_scale` the way the game does (pelvis = rest + (clip - rest) x scale); before, Blender
played adult pelvis drops on children and the 4-year-old crouched 31 cm into the floor. The adult clip set
(motion/game_motion_fit.glb, 43/43 clean on ama/walker/elder) does NOT fit children: arms pass through their legs (child4
9/43 clean). Repairing the shared set on every body broke the adults (ama 43 -> 35), so each body type gets its own set,
repaired on that body only: motion/types/<type>_motion_fit.glb (+ .json report, 60 fps check).
Clean clips: tall30f 43, teen14 42, heavy45m 41, elder75f 41, child8 40, child4 38. Still failing (limb repair caps out):
Roll, NinjaJump_*, Jump_Land, Slide_Exit, Farm_Harvest, Crouch_Fwd_Loop on some types; the game should use the body's
own set and avoid those clips on those types until fixed. self_hit NOLIFT=1 skips the floor lift (shared-clip chains).
elder75f: Idle_Loop upper arms opened 6 deg, Walk_Loop 4 deg (constant, about the parent z axis): arm-in-torso 8-10 mm -> 0 (qa/armpit.py), so sleeves and side seams have room (wear thread, 12 Dec). OverhandThrow still crosses the torso (54 mm).
elder75f Jump_Land: upperarm_l +6 deg about x (arm off her side, armpit 30 -> 5.5 mm), then self_hit SWIVEL repair so the forearm clears the thigh (wear thread: coat side panel).

## People realism A/B flags (Duet, CPU only, 15 Dec, branch duet/b3-people-realism)

Four flags for the W figure (scanned clothes over G), all off by default, for a photo-score A/B on the pod:

- `WEAR_HEM=1`: clean garment edge and a turned-under hem (hybrid/wear_hem.py, called from scan_wear.py). Knobs HEM_THICK_MM (2), HEM_WIDTH_MM (8), HEM_SMOOTH_M (0.03), HEM_ERODE (6 texels).
- `WEAR_SHOULDER=1`: carry the top over both shoulders as straps when the scan mask left them bare.
- `ANAT_RELIEF=1`: knee, shin, ankle, elbow, wrist, knuckle and collarbone relief (47 landmarks, at most ~2.4 mm) on the bare G body before dressing (hybrid/anat_relief.py, ANAT_GAIN, ANAT_SUBDIV).
- `HAND_RELAX=1`: softer relaxed hand, fingers drawn together, thumb flatter (motion/hands.py).

Example: `ONLY=ama WEAR_HEM=1 WEAR_SHOULDER=1 ANAT_RELIEF=1 HAND_RELAX=1 bash run.sh`. Checked on CPU with a stand-in cloth mask and relief (the scans live on the pod): rig_check PASS, hand gate PASS, 0 flipped and 0 zero-area faces. Photo score not run here.

Part 2 (15 Dec), same branch, also off by default:

- `SKIN_REAL=1`: body-driven skin colour and sheen on the W body's albedo and roughness maps (hybrid/skin_real.py, SKIN_REAL_AMT).
- `FEET_SANDAL=1`: plaited-fibre sandals fitted to each foot, skinned to the rig, foot underside pressed flat (hybrid/sandal.py, SANDAL_SOLE_MM).
- `POSE_WEIGHT=1`: weight on one leg in the field pose, feet held by leg IK, standing foot level (param/weight_shift.py via pose_idle.py; POSE_WEIGHT_SIDE, POSE_WEIGHT_MM, POSE_WEIGHT_DEG).

Part 3 (15 Dec), same branch, also off by default:
- `HAIR_BREAK=1`: strand cards (clumps, strands, flyaways, soft hairline) over the scan's solid hair shell, shell made matte (hair/hair_break.py; HAIR_DENSITY, HAIR_CURL, HAIR_RGB). Card hair is left as it is.
- `FEET_SANDAL=1` now adds a toe cord between the big and second toe, and its straps are rounded and laid on the skin.
- All flags also run on the walker and the elder (bare bodies, cards hair): see the sheets in project files turnwater-b3/people/.
- `FEET_SANDAL=1` (part 4): the sole is stiff, on the foot bone behind the ball and the ball bone ahead, so it stays under a lifted heel; the foot's underside eases onto it.
- rig_check needs a closed body: run it on B, D or G before scan_wear, not on the W figure (scan_wear removes the body faces under the garment, and the shoulder volume gate then reads false changes).

Part 5 (15 Dec), same branch, each off by default, all in hybrid/cloth_real.py (runs right after scan_wear):
- `CLOTH_FIT=1`: cloth hangs from the fullness above it (bust, shoulder blades, seat, thigh tops) and only slowly clings again, bridges hollows, flares a little at free hems, and does not follow bumps under 2 cm (CLOTH_FIT_MM 14, CLOTH_FLARE_MM 8). Any point it would push into the body is eased back or set 1.5 mm off the skin.
- `CLOTH_FOLDS=1`: gravity drape ridges (stronger where the cloth stands off), compression zigzags at elbows, knees and waist, tension fans from the shoulders and hips (CLOTH_FOLDS_MM 5).
- `CLOTH_BUILD=1`: side, shoulder, sleeve, inseam and crotch seams with groove, pucker and stitch; turned hems with their stitch line; yarn slub and heather at world scale, a plain or twill weave where a texel is under 0.9 mm (CLOTH_STITCH hand|machine, CLOTH_WEAVE plain|twill).
- `CLOTH_WEAR=1`: fading on the sun side and edges, pilling where arms and thighs rub, sweat tide marks at armpits, back and collar, earth dirt at hems, seat, knees and lower legs, roughness map, a few loose threads at free hems (CLOTH_WEAR_AMT 1.0).
- Hems are judged by where the cloth lies within 6 cm, and scan_wear's open UV-seam slits (centre front and back, shoulders) are closed, not treated as hems.
- Sheets: project files turnwater-b3/people/{ama,walker,elder}_cloth_real_before_after.png.

Part 6 (15 Dec), same branch, each off by default, all in hybrid/cloth_real.py (same run.sh line):
- `CLOTH_LAYER=1`: a tunic printed onto the trousers becomes its own layer. The shell is cut along a clean hem line (the colour line's height round the body, smoothed; the cut goes through the faces, not round them), the tunic is pushed out 2 mm and up to 6 mm more at the hem (CLOTH_LAYER_MM), the trousers continue 5 cm up under it, and a contact shadow is painted on the trousers below the hem. Skips with a reason if top and legs are one colour or the line is not a tunic hem.
- `CLOTH_FOLDS_BIG=1`: few, broad, deep folds that read at field distance (15 cm wavelength on the torso, 8 cm on limbs, up to 16 mm, CLOTH_FOLDS_BIG_MM), only where the cloth is loose and below its support, plus deeper bend-side folds at elbows and knees; the small drape ripples are halved.
- `CLOTH_CHEST_SMOOTH=1`: the cloth bridges chest relief up to CLOTH_CHEST_CM (7; 3-5 for a figure with a bust) between waist and armpits. Removes the elder's faint chest bump. Skin left under the garment still shows through: the poke-through gate puts cloth back on it.
- `CLOTH_MOTION=1`: in the bend zones (armpit, underside of the upper arm and the torso side it rests on, crotch, inner elbow, back of knee) the cloth lies on the skin; loose cloth below the waist gets smoothed weights.
- `qa/cloth_walk_check.py -- W.glb CLOSED_BODY.glb`: poses the garment and the closed body (before scan_wear) over a walk (Walk_Loop_cmu02_01, 8 samples) and reports the % of garment vertices the motion drives more than 2 mm into the body, by bone. Stand-ins, part 5 -> part 6 flags: walker 0.75 -> 0.53 %, elder 0.60 -> 0.48 %, Ama 1.61 -> 0.48 %.
- rig_check / glbio.Rig now pick the body mesh by a skin material, then by name (not scan_wear, sandal, hair, cloth...), then by how many joints its weights reach, never by size; RIG_BODY_MESH overrides. On an open body (W figures) the shoulder volume gate is skipped with its reason instead of a false FIX; run it on the closed body.

Part 7 (15 Dec), same branch, each off by default, all in hybrid/cloth_real.py (same run.sh line):
- `CLOTH_CLEAN_ENDS=1`: sleeve and trouser ends lose their saw teeth. Per limb end the hem is a smooth curve round the limb (median per 15 deg, smoothed), the cloth is cut along it at the 20th percentile of the teeth (CLOTH_ENDS_PCT), vertices within 1.5 mm snap onto the cut (no slivers), and the cut-off strip goes back to the body as skin (body material, UVs and weights), laid on the body's own radius and welded to its rim. Ends with under 6 mm of spread are left alone (the walker's sleeves). CLOTH_ENDS_SKIP=arm keeps a shaped end such as Ama's puff sleeve, which the cut squares off.
- `CLOTH_ARMPIT=1`: sleeve cloth within 10 cm of the armpit (CLOTH_ARMPIT_CM), underside first, takes 0.7 (CLOTH_ARMPIT_MIX) of the nearby torso cloth's skin weights. Sleeve cloth inside the torso cloth over the walk: walker 674 -> 549, elder 759 -> 631, Ama 573 -> 331 vertices (mean of 8 samples).
- `CLOTH_TORSO_FOLDS=1`: 6 or more vertical folds round the torso, 13 cm apart (CLOTH_TORSO_FOLDS_CM), hanging from the chest, up to 32 mm (CLOTH_TORSO_FOLDS_MM) and kept off the skin, with the valleys darkened in the albedo (CLOTH_TORSO_FOLDS_SHADE 0.32).
- qa/cloth_walk_check.py adds sleeve_in_torso_cloth (the clash you see on a W figure) and body_arm_in_torso (the closed body's own arm inside its torso: 33-48 mm in this walk, a floor no cloth flag can go under).
- Sheets: project files turnwater-b3/people/{ama,walker,elder}_part7_before_after.png.

Part 8 (15 Dec), same branch, each off by default:
- `ARM_CLEAR=1` (motion/arm_clear.py, run.sh before POSE_WEIGHT): the clips' upper arms are turned out per frame, about the chest's forward axis, by the smallest angle that keeps every arm triangle more than 12 cm from the shoulder (ARM_CLEAR_NEAR_CM) clear of the trunk's skin plus 2 mm (ARM_CLEAR_MM), up to 18 deg, widened and smoothed over the frames so it never pops. The CMU subjects are slimmer than the cast, so their arms hang into our bodies: on the three stand-ins, arm triangles through the trunk per frame went 29-134 -> 0.1-5.8 over all five clips, at a mean turn of 4-16 deg. run.sh makes one motion file per figure from its closed body; for the game, run it once with every cast body (motion/mocap_fit_armclear.glb is the three stand-ins). Self-hit 5/5 clips and rig_check pass on all three.
- Shoulder and armpit weight blends were tried first and moved the crossings by 5-17 %: the arm itself was in the wrong place, so the fix is in the motion.
- `CLOTH_ARMPIT_MIX` default is now 0.35 (was 0.7): with ARM_CLEAR, 0.35 keeps most of the sleeve-in-torso gain on fitted sleeves. Leave CLOTH_ARMPIT off for a loose or puffed sleeve (Ama: 0.85 % inside with it, 0.29 % without).
- `CLOTH_HEM_FOLD=1`: sleeve and trouser ends turned under. The edge rolls over (2.2 mm, CLOTH_HEM_FOLD_THICK_MM, thinner where the skin is closer) and a turned-under strip runs 12 mm (CLOTH_HEM_FOLD_MM) back up the inside, with the edge's skin weights and the cloth's own hem band in UV, so the inside shows the weave and the hem stitch. CLOTH_HEM_FOLD_ON=arm,leg; ends in CLOTH_ENDS_SKIP keep their own edge.
- `CLOTH_TORSO_FIELD=1` (with CLOTH_TORSO_FOLDS): the folds also as broad tone, a valley's whole width darker and a crest's lighter (CLOTH_TORSO_FIELD_SHADE 0.30), hanging from the shoulder line. The narrow crease alone vanishes at field size and in the texture's smaller mips.
- qa/cloth_walk_check.py adds arm_crosses_torso (arm skin triangles through trunk skin triangles, rest subtracted): the honest arm-swing number. body_arm_in_torso also counts upper-arm points next to the hole the arm leaves in the trunk mesh, so its depth (30-48 mm) is mostly false.
- Walk cmu02_01, 34 samples, part 7 build with the old motion -> part 8 build with ARM_CLEAR motion: cloth inside the body walker 0.63 -> 0.26 %, elder 0.54 -> 0.16 %, Ama 0.52 -> 0.27 %; arm triangles through the trunk 48 -> 13, 58 -> 12, 83 -> 13; sleeve in torso cloth 635 -> 390, 723 -> 413, 612 -> 313.
- Sheets: project files turnwater-b3/people/{ama,walker,elder}_part8_before_after.png.

Part 9 (15 Dec), same branch, each off by default:
- `CLOTH_BELT_CLEAN=1`: the belt painted in the scan's albedo had saw-tooth edges (the paint followed the scan's faces). Its edges are found as smooth curves round the body (per 22.5 deg sector, the height where half the vertices are belt-coloured), and within 4 cm of each edge every texel is moved to its side of the curve as a share along the cloth-to-belt colour line, so the paint's own soft texels leave no fringe. Off-line paint strokes (the teeth's outline) are capped at 0.015, a burnished edge is drawn (1.2 mm darker, then a light line). Walker: belt 1.03-1.09 m; elder 0.95-1.00 m; Ama has no belt and skips.
- `CLOTH_BLOUSE=1` (needs a belt): the tunic bags out over the belt, up to 22 mm (CLOTH_BLOUSE_MM) just above its top edge, all round (sides 75 %), with puckers about 7 cm apart; the lowest 1.8 cm is drawn down up to 6 mm so it hangs over the belt, the strap stands 1.5 mm proud, and the albedo gets the overhang's shadow on the belt and a crease line above it.
- `CLOTH_SKIRT_FLARE=1`: the tunic's skirt below the belt flares to 30 mm at the hem (CLOTH_SKIRT_FLARE_MM, at most a quarter of the skirt's length) in 8 soft godets; with no belt it starts 10 cm above the hem (Ama's blouse hem: 25 mm). Only CLOTH_LAYER's top layer, never the trousers.
- Checks, part 8 -> part 9 build, walk cmu02_01, 34 samples: cloth inside the body walker 0.26 -> 0.24 %, elder 0.16 -> 0.17 %, Ama 0.27 -> 0.27 %; arm triangles through the trunk unchanged (13, 12, 13); flipped faces 62 -> 71, 101 -> 106, 86 -> 87. rig_check passes on all three, RIG_FAULTS 10/10. With the three flags off the build is identical to part 8 (verts and texture).
- The outline change is small at field size on these stand-ins: their tunic skirts are 12 cm, so 30 mm of flare is all the cloth can hold. The belt edge and the overhang read in every close view.
- Sheets: project files turnwater-b3/people/{ama,walker,elder}_part9_before_after.png.

Part 10 (15 Dec), same branch, each off by default; each needs the part 9 belt and skips without one (Ama skips all three):
- `CLOTH_BELT_LEATHER=1`: the painted belt becomes leather in the albedo and roughness: fine grain and mottle, creases every 3.5 cm (deeper at the sides), rubbed lighter at the edges and the front with scuffs, and a saddle-stitch row 3 mm in from each edge. The cloth weave, fade and sweat are kept off the belt.
- `CLOTH_BUCKLE=1`: our own buckle, the "cairn" frame: a rounded outline like a small stone cairn (wider foot, dip at the top), bronze, with an iron bar and tapered prong, 8 deg off the centre front (CLOTH_BUCKLE_DEG). The belt's tongue end, three holes and a keeper loop are leather pieces. About 54 x 65 mm, 1,400 verts, skinned from the nearest belt vertex.
- `CLOTH_TUNIC_LONG=1`: a belted tunic's skirt is recut to mid-thigh (CLOTH_TUNIC_LONG_FRAC 0.45 of thigh to knee), a level hem 1.5 cm lower at the back, kept 24 mm clear of legs and trousers (CLOTH_TUNIC_LONG_CLEAR_MM). The skirt takes 45 % of the nearest thigh weights (CLOTH_TUNIC_LONG_LEG, CLOTH_TUNIC_LONG_BONES thigh); where the body has no thigh skin (the elder, under long trousers) the trousers' own thigh weights stand in. With it SKIRT_FLARE may reach 60 mm. Walker skirt 11.5 -> 25.7 cm, elder 11.7 -> 23.8 cm.
- Fix: SKIRT_FLARE's tunic mask now takes the skirt's thigh-weighted sides (lay 1 and not arm), so a part 9 build with the new code differs from c350809's by up to 2 cm at the hem sides.
- Checks, part 9 -> part 10 build, walk 34 samples: cloth inside the body cmu02_01 walker 0.24 -> 0.23 %, elder 0.17 -> 0.15 %, Ama 0.27 -> 0.27 %; cmu07_01 walker 0.18 -> 0.18 %, elder 0.13 -> 0.10 %, Ama 0.24 -> 0.24 %. Arm triangles through the trunk unchanged. Flipped faces 71 -> 72, 106 -> 111, 87 -> 85. rig_check passes on all three, RIG_FAULTS 10/10. With every flag off the build is identical to part 8.
- Tuning note: full leg weights (0.85) or thigh plus calf doubled the walk number (0.24 -> 0.52 %), with the skirt pulled into the calf and pelvis; 0.45 of the thigh alone with 24 mm clearance is the best of seven tried.
- Sheets: project files turnwater-b3/people/{ama,walker,elder}_part10_before_after.png.

Part 11 (15 Dec), same branch, each off by default. The last people step before a photo score; PEOPLE_FLAGS.md gives the recommended set per figure, the test order and one pod checklist:
- `CLOTH_TUNIC_HEM_LEVEL=1` (with CLOTH_TUNIC_LONG): the scan cut the tunic from its trousers along faces, so the recut hem wandered 3-4 cm and its steps stood up as notches and flaps. Each column is scaled so its lowest hem point lands on the level line, every hem point is then put on the line with the cloth within 4 cm following by a smooth share, and the bottom band's plan is smoothed (never inside the legs' clearance). SKIRT_FLARE now flares the whole recut skirt (it left the lowest points unflared beside full-flare ones, which made flaps). Hem wander (5-95 % round the skirt) walker 3.4 -> 1.4 cm, elder 3.7 -> 1.3 cm; hem points off the line p95 2.3 -> 0 cm.
- `CLOTH_BUCKLE_SWAY=1` (with CLOTH_BUCKLE): the strap's free end takes up to 25 % (CLOTH_BUCKLE_SWAY_MIX) of the nearest thigh's weights at its tip, nothing at the keeper; the frame's foot a third of that. The keeper and the belt stay put.
- Checks, part 10 -> part 11 build, walk 34 samples: cloth inside the body cmu02_01 walker 0.23 -> 0.23 %, elder 0.15 -> 0.15 %, Ama 0.27 -> 0.27 %; cmu07_01 walker 0.18 -> 0.17 %, elder 0.10 -> 0.10 %, Ama 0.24 -> 0.24 %. Arm crossings unchanged. Flipped faces 72 -> 77, 111 -> 117, 85 -> 84. rig_check passes on all three, RIG_FAULTS 10/10. Flags off: identical to part 8.
- Sheets: project files turnwater-b3/people/{ama,walker,elder}_part11_before_after.png.
