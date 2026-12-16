# People realism flags: what to turn on, and how to test it

Branch duet/b3-people-realism, parts 1-11 (Duet, CPU only, 15 Dec). Every flag is off by default; with all of them
off the build is identical to the base (4a444e5). Nothing here has had a photo score yet: these are our
recommendations from CPU stand-ins (Ama, the walker and the elder built here from repo assets), for Wavecairn's pod
run to confirm or drop. Review only; use what helps.

## Recommended set per figure

All three (body, motion, dressing, cloth):

    ANAT_RELIEF=1 SKIN_REAL=1 HAND_RELAX=1 ARM_CLEAR=1
    WEAR_HEM=1 WEAR_SHOULDER=1 FEET_SANDAL=1
    CLOTH_FIT=1 CLOTH_LAYER=1 CLOTH_CHEST_SMOOTH=1 CLOTH_MOTION=1 CLOTH_CLEAN_ENDS=1 CLOTH_HEM_FOLD=1
    CLOTH_FOLDS=1 CLOTH_FOLDS_BIG=1 CLOTH_TORSO_FOLDS=1 CLOTH_TORSO_FIELD=1 CLOTH_BUILD=1 CLOTH_WEAR=1
    CLOTH_SKIRT_FLARE=1

| Figure | Add | Settings | Leave off, and why |
|---|---|---|---|
| Ama | HAIR_BREAK=1, CLOTH_HEM_FOLD_GATHER=1 (16 Dec: turns under her gathered sleeve ends, the dark line at the cuff) | CLOTH_ENDS_SKIP=arm, CLOTH_CHEST_CM=3 | CLOTH_ARMPIT: her puffed sleeve goes into the body (0.85 % with it, 0.29 % without). The belt set and the long tunic: she has no belt, they skip by themselves, so leaving them on is harmless. |
| Walker | CLOTH_ARMPIT=1, CLOTH_BELT_CLEAN=1, CLOTH_BLOUSE=1, CLOTH_BELT_LEATHER=1, CLOTH_BUCKLE=1, CLOTH_BUCKLE_SWAY=1, CLOTH_TUNIC_LONG=1, CLOTH_TUNIC_HEM_LEVEL=1 | defaults | HAIR_BREAK: card hair is left as it is anyway. |
| Elder | same as the walker | defaults | HAIR_BREAK, as for the walker. |

POSE_WEIGHT=1 (weight on one leg) changes only the field pose: try it last, on its own, because it changes the
framing of the photo, not the figure.

Why the long tunic on the walker and elder: their scanned tunics end 12 cm below the belt, so the flare and the
blousing have no cloth to read in at field size. Mid-thigh (25 cm) is a cut that fits Veyra's working clothes and
gives the skirt an outline. If the photo score drops with it, the scan's own short cut is the safe fallback: turn off
CLOTH_TUNIC_LONG and CLOTH_TUNIC_HEM_LEVEL together.

## Order to test them

Turn the groups on one at a time, on top of the groups before, and score after each, so a drop points at one group.

1. Body and motion: ANAT_RELIEF, SKIN_REAL, HAND_RELAX, ARM_CLEAR (ARM_CLEAR changes the walk, not the still: judge
   it on the walk numbers below).
2. Dressing: WEAR_HEM, WEAR_SHOULDER, FEET_SANDAL, and HAIR_BREAK on Ama.
3. Cloth shape: CLOTH_FIT, CLOTH_LAYER, CLOTH_CHEST_SMOOTH, CLOTH_MOTION, CLOTH_CLEAN_ENDS, CLOTH_HEM_FOLD, and
   CLOTH_ARMPIT on the walker and elder.
4. Cloth surface: CLOTH_FOLDS, CLOTH_FOLDS_BIG, CLOTH_TORSO_FOLDS, CLOTH_TORSO_FIELD, CLOTH_BUILD, CLOTH_WEAR.
5. Belt (walker, elder): CLOTH_BELT_CLEAN, CLOTH_BLOUSE, CLOTH_BELT_LEATHER, CLOTH_BUCKLE, CLOTH_BUCKLE_SWAY.
6. Outline: CLOTH_SKIRT_FLARE, then CLOTH_TUNIC_LONG with CLOTH_TUNIC_HEM_LEVEL.
7. POSE_WEIGHT alone.

## One pod-run checklist

On each cast member's real scan and closed body (B, D or G before scan_wear):

1. Run motion/arm_clear.py with every cast body first. Each clip's max angle stays under the 18 deg cap except brief
   frames; self_hit 5/5.
2. After each group: rig_check PASS on the closed body, hand gate PASS, flips (flips2) at most about 10 more than the
   group before, no zero-area faces beyond 1.
3. qa/cloth_walk_check.py, 34 samples, on Walk_Loop_cmu02_01 and Walk_Loop_cmu07_01: mean cloth inside the body under
   0.35 %, within 0.05 % of the group before; arm_crosses_torso_mean under 15. Stand-in numbers with every recommended
   flag: walker 0.23 / 0.17 %, elder 0.15 / 0.10 %, Ama 0.27 / 0.24 %; arm crossings 13, 12, 13.
4. The CLOTH_REAL line in the build log, per figure: belt found at the waist with top_cm_spread under 1 cm, or skipped
   on a costume without one; blouse out_mm_max 15-25; skirt_flare from 'belt' only on tunics; tunic_long only on belted
   tunics, skirt_cm_to about mid-thigh; hem_level hem_rise_cm_p95_to 0 and hem_spread_cm_to under 2.
5. Close-ups before turning a group on for good: sleeve and trouser ends from below (rolled edge, no dark slit);
   the belt (no ghost teeth on its edges, grain and stitching read, no cloth weave on the leather); the buckle at the
   front, on the belt, not cutting the blousing, its strap end swinging a little in the walk; the long hem level from
   the side and back with no flaps.
6. Photo score per group as above, on standing-people photos. Stand-in note: the real scan itself scores about -1.2
   there, so a figure near the scan is the realistic target.
7. Field shot of the final set beside part 8 and beside the scan, for the artist's call.

Per-part details: README.md, Parts 1-11. Sheets: project files turnwater-b3/people/{ama,walker,elder}_part*_before_after.png.

## Duet b4 (16 Dec, duet/b4-ama-body): five new flags, all off by default, for Ama's stance build

| Flag | What it does | Check on the pod |
|---|---|---|
| HAIR_RINGLETS=1 | Ringlet clumps over the scan hair shell (replaces HAIR_BREAK cards); ~65k tris, HAIR_RINGLETS_N / _SIDES to trim | Headband stays clear of curls; curls follow the springs |
| FIT_TORSO_DEPTH=1 | Bust and seat take up to OFFSET_MAX_TORSO (0.06 m) from the scan; narrow ridge cut there only | Side-profile gap to the scan under 1 cm |
| POSE_HAND_RELAX=1 | With POSE_SCAN: relaxed, gathered fingers whose pads rest on the hip, never inside the cloth | Hand close-ups from 3 sides, no splay, no tips through the shorts |
| FACE_TONE=1 | GNM face skin toward the scan face's own tone, warmth and contrast (FACE_TONE_AMT, 1.0) | Face close-up beside the scan face; neck seam |
| STANCE_SCAN="walker elder" | Listed people in their own scan stance; head pitch measured by MediaPipe on side renders (scan/head_pitch.py) | STANCE_SCAN line in the log; side view beside the scan |

Also on this branch: CLOTH_HEM_FOLD_GATHER=1 (Ama's gathered sleeve ends turned under), already in her row above.

Faint horizontal bands across Ama's top (with-flags render): not yet traced. First test: rebuild with CLOTH_TORSO_FIELD= (off);
if the bands go, the torso fold field is the cause.

## Review of b4 on Ama (16 Dec, gg932d)

3-view ama_w scores against the stance build with the Duet set (-4.43): FACE_TONE -5.33, HAIR_RINGLETS -5.48,
POSE_HAND_RELAX -4.84, CLOTH_HEM_FOLD_GATHER -4.56. None on by default. Ringlets read curlier but as flat black paper
ribbons at close range (needs finer tubes + hair shading); relaxed hands sit behind the hips in the stance (no visible change).
ringlets.py and face_tone.py read Blender pixels with pixels[:] (a Python float list): out of memory on 8k maps here;
now foreach_get/foreach_set.
Close-ups showed CLOTH_LAYER puts a torn flap over the shorts waistband and CLOTH_TORSO_FIELD dark side bands on the top:
both (and SKIRT_FLARE, a tunic flag) are off in Ama's default set now. Top bands: TORSO_FIELD is the main cause.
