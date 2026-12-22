Adult man WIP (stopped 21 Dec 08:50 UTC on owner's stop). Scan HSR0040-Body-074 (age 50, grey hair, straight stance, open hands). PRIVATE scan textures: never commit.
Done: cast.json entry 'david' -> /tmp/hs/don2.sh david davidK (fit, D body); fit_nohead.json; scan_rig RIG_NECK_SMOOTH=60 RIG_CUT=3 RIG_HEAD_CONTACT=0 -> r1_bl.glb; garments = Jade v10c json on the D body (garm.sh; wd/); cls_bone (woman/) CB_HC_HEADFREE=1 CB_HAIR_COL=0.2 CB_SKIN_LUM=0.2 CB_COOLCLOTH=0.85 CB_COOL_DROP_CM=20 CB_DARK_DROP_CM=14 CB_DARKCLOTH=0.22 -> cls2.npz, rast2 -> clsmap.png; tone.py TONE_KNEE=0.7 (ratio .75/.83/.87) -> D_toned_bl.glb; dchain.sh d2 (scan_dress + hide_look + pose) then curl2.py SGL=1.4 ADD=-36 X 8,12,8 6 -> d2c.glb.
Open: d1 had dark navy polo-collar shards at the back of the neck + hair-edge flakes at the nape (CB_ rules above aim at the collar; d2 not yet checked: m2_head.jpg). Head looks slightly down at Idle_Talk 0.3: needs a STOOP (start from Jade's). Then fresh reviewer at 6 m -> factory inbox adult_man/ -> pack like Jade (gltf-transform prune, resize 1024, webp 84, meshopt medium).

## 22 Dec: player-man candidate d13h (supervisor inbox man/) - fresh reviewer PASS at 3.6 m OTS + 6 m
- scan_rig RIG_HAIR_LUMA=0 (grey hair: the hair-luma test forced only shadow texels to Head -> holes all over the back of the head).
- cls_bone (woman/): CB_NOTWARM=0.12 CB_HEADZONE_CM=19 CB_HC_HEADFREE=1 CB_HAIR_COL=0.2 CB_SKIN_LUM=0.2 CB_COOLCLOTH=0.85 CB_COOL_DROP_CM=20 CB_DARK_DROP_CM=14 CB_DARKCLOTH=0.22 (polo collar out, low back hair kept).
- Tunic: wear_man_v10c_hi.json (neck_01 in shell bones, neck cut offset .025, front scoop offset .008); skirt SKIRT_EASE_CM 3.2 FLARE 1.2 (2.2 let the legging top poke through = hem notch).
- dchain7.sh (WD=, RIG=, DDB=), then curl2.py, dneck_in.py DN_MM=8 (D neck behind the scan neck; dropping neck_01 left a hole), hair thread jade_scanhair.py, collar_up.py CU_B0=0.01 CU_PULL=0.1 (back collar +2.5 cm to the hairline: wear cuts can't go above 1.60).
- STOOP: Head:x:-8,upperarm_l:y:42,upperarm_r:y:-42,lowerarm_l:x:-12,lowerarm_r:x:-12

## d16i (combat hem fix, 22 Dec ~15:45 UTC) - fresh reviewer PASS at the player camera in Dodge_L/Chop/Dodge_F/HitReact/Run + idle
- underhide.py: D-body faces z .5-1.12 (no hand/forearm) -> plain hide-brown material: hip splits in wide-leg poses read as leggings, never pink.
- cls_bone CB_HZ_WHITE=0.72 + head zone skips b>=r texels (polo collar scraps below the ears); collar_up CU_B0=-0.025 CU_PULL=0.12 wraps the neck sides.
- Hair: hair thread jade_scanhair.py after PR 370 (fan fill had unweighted centre verts = neck spikes in idle).
- Combat clips: tribe_combat_v6_review.glb is meshopt-compressed; decode with unmeshopt.mjs (gltf-transform + meshoptimizer), then run_clip.sh (CLIP, FRAC) on the decoded glb (Blender 4.2 importer can't read meshopt).

## d16j (22 Dec ~16:45 UTC) skirt in wide strides
- skirt_rw.py on the rig glb: RW_FOL=1.0 RW_PW=0.35 RW_T0=0.3 RW_PUSH_MM=12 RW_SM_CM=6 RW_IT=4 (Dodge_F thigh through the back panel). A lower T0 pulls the skirt over the belt at the front.
- destain.py: a dark stain in the hide_look skirt colour read as "a thigh through the skirt" in Sprint. Check with the legs hidden (far_local CU_HIDE) and with a flat colour before changing weights.
- graft.mjs RIG CLIPS OUT: clip glbs with no skin import bones as empties, so copy their rotation tracks onto the rig by node name, then render with no MOTION.
- GetUp .5: the thighs rise above the belt, so a garment can't cover them; that needs the clip to ease the hips.

## david_cloth_c1 (22 Dec ~18:00 UTC) clothing realism round 1
Chain: dchain7 with HL=0 -> HR_NOBACK=1 HR_RBLOT=0.10 HR_SCAN=<dir with Poly Haven CC0 fabric_leather_01 2k Diffuse/Displacement/Rough png> hide_real.py -> shoe_squash.py -> curl2 -> dneck_in -> collar_up -> hair -> underhide -> skirt_rw (RW_BACK_SM_CM 10) -> GF_K=1.2 garment_folds.py -> belt_shape.py -> collar_inner.py.
Scan maps are downloaded at build time (api.polyhaven.com/files/fabric_leather_01), not committed.
Reviewer: all earlier tells improved or fixed; still open: the skirt balloons in wide stances (it needs cloth-like hang), hem edge thickness, leggings look like knit, round moccasin heel.
