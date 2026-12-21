#!/bin/bash
# People factory: one person through every stage, gated, reviewed by a fresh reviewer.
#   factory.sh PERSON_ENV [FROM_STAGE]
# PERSON_ENV (people/<id>.env) sets ID, VER, SCAN, and one command per stage (S_RIG, S_FACE, S_HAIR, S_DRESS,
# S_COMPOSE, S_PACK). Each stage command reads $IN and writes $OUT; the stage commands are the worker
# threads' committed chains (RECIPE_PEOPLE.md in project files turnwater/people/ says which flags):
#   rig      gg932d hybrid/scan_rig.py (+ scan_neck.py, band/neckw2.py)   gate: neck_01/Head fit twist ~0 (fit_nohead.json)
#   face     ku2jai hybrid face_eyes/face_maps/set_scan_tex                gate: render under game sky
#   hair     gg932d humans/hair/README.md (coil_fibres | elder_scanhair)    gate: no grey flakes, nape covered
#   dress    gg932d hybrid/dress/band/wchain.sh (wear make.py garments)    gate: no Icosphere/Cube, custom normals cleared
#   compose  ku2jai hybrid/ama_full.sh (hands, wrists, neck_resurf, hand_shape)
#   pack     ku2jai hybrid/ama_pack.sh / build_phone2.sh                   gate: LOD1 keeps neck/skirt/hair
# After compose and after pack the REVIEW stage runs (review.sh): 6 m phone sheet + close-up sheet, then a fresh
# reviewer agent with DEFECT_CHECKLIST.md writes verdicts/<id>/<ver>.txt. Pack only runs after a PASS verdict on
# compose; the game handoff only after a PASS on the pack. Any MAJOR: the owning worker fixes, VER bumps, rerun
# from the stage that owns the defect, and the fix is added to RECIPE_PEOPLE.md as a STEP or GATE.
set -euo pipefail
ENVF=$1; FROM=${2:-rig}; . "$ENVF"
F=/mnt/project-files/turnwater/people/factory; W=${WORK:-/tmp/factory/$ID/$VER}; mkdir -p $W $F/verdicts/$ID
H=$(dirname $(readlink -f $0))
stages=(rig face hair dress compose review_compose hide_look pack review_pack)
run=0; IN=${SCAN}
for s in "${stages[@]}"; do
  [ "$s" = "$FROM" ] && run=1
  OUT=$W/$s.glb
  if [ $run = 0 ]; then [ -f $OUT ] && IN=$OUT; continue; fi
  case $s in
    review_*) bash $H/review.sh $IN $ID $VER-${s#review_}
              v=$F/verdicts/$ID/$VER-${s#review_}.txt
              if ! grep -q '^VERDICT: PASS' $v 2>/dev/null; then echo "FACTORY_STOP $ID $VER at $s: run the fresh reviewer on $F/verdicts/$ID/$VER-${s#review_}_*.jpg (reviewer_prompt.md), fix MAJORs, rerun"; exit 2; fi ;;
    hide_look) ${BLENDER:-blender} -b -P $H/hide_look.py -- $IN $OUT | tail -2; IN=$OUT ;;
    *) cmd_var=S_${s^^}; cmd=${!cmd_var:-}
       if [ -z "$cmd" ]; then cp $IN $OUT; echo "STAGE $s: none for $ID (pass-through)"; else IN=$IN OUT=$OUT bash -c "$cmd"; fi
       [ -s $OUT ] || { echo "FACTORY_FAIL stage $s made no glb"; exit 1; }
       IN=$OUT ;;
  esac
done
cp $IN $F/passed/${ID}_${VER}.glb; echo "FACTORY_PASS $ID $VER -> $F/passed/${ID}_${VER}.glb (send to game thread)"
