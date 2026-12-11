#!/bin/bash
# Calibrate the visual defect gate on the pod: it must FAIL the known-bad outfit sheet (claw hands, helmet hair,
# blobby boots), PASS real photos judged as if they were ours, and report the quern render.
#   bash defects_test.sh OUTDIR
export QD=$(dirname $(readlink -f $0)) O=$1; mkdir -p $O/refs_person $O/refs_quern
pip install -q -U "transformers>=4.51" accelerate 2>&1 | tail -1
export HF_HOME=/workspace/hf
python3 - <<'PY'
import sys, os, shutil, time
sys.path.insert(0, os.environ['QD']); import photo_ref as pr
pr._deadline[0] = time.time() + 240
for d, q in (('refs_person', 'woman in leather clothing outdoors | prehistoric reenactment | reenactor in fur and leather'), ('refs_quern', 'saddle quern')):
  try: ph = pr.commons(q, 10)
  except Exception as e: print('COMMONS_FAIL', e); ph = []
  for i, (t, u) in enumerate(ph[:8]):
    try: shutil.copy(pr.fetch(u), os.path.join(os.environ['O'], d, '%02d.jpg' % i))
    except Exception as e: print('FETCH_FAIL', t[:40], repr(e)[:60])
PY
ls $O/refs_person | wc -l; ls $O/refs_quern | wc -l
python3 $QD/defects.py $O/ama_sheet.json garment "a woman wearing a prehistoric leather outfit (outfit sheet, several poses)" $QD/testdata/ama_era1f_outfit.jpg --refs $O/refs_person
python3 $QD/defects.py $O/real_people.json person "a person outdoors" $O/refs_person/0[0-3].jpg --refs $O/refs_person/0[4-7].jpg
python3 $QD/defects.py $O/quern.json item "a prehistoric saddle quern (grinding stone)" $QD/testdata/quern_cpu.png --refs $O/refs_quern
python3 $QD/defects.py $O/real_quern.json item "a prehistoric saddle quern (grinding stone)" $O/refs_quern/0[0-2].jpg --refs $O/refs_quern/0[3-7].jpg
