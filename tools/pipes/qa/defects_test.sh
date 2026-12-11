#!/bin/bash
# Calibrate the visual defect gate on the pod: it must FAIL the known-bad outfit sheet (claw hands, helmet hair,
# blobby boots), PASS real photos judged as if they were ours, and report the quern render.
#   bash defects_test.sh OUTDIR
export QD=$(dirname $(readlink -f $0)) O=$1; mkdir -p $O/refs_person $O/refs_quern
pip install -q -U "transformers>=4.51" accelerate 2>&1 | tail -1
export HF_HOME=/workspace/hf
pip uninstall -y -q kernels 2>/dev/null   # transformers pulls hub kernels at load: extra HF API calls that hit the 429 limit
# fetch the model once, then run offline (anonymous HF API limit is 500 calls / 5 min, shared by every job on the pod)
python3 -c "from huggingface_hub import snapshot_download as s; s('Qwen/Qwen2.5-VL-7B-Instruct')" 2>&1 | tail -1 && export HF_HUB_OFFLINE=1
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
shopt -s nullglob
echo REFS person $(ls $O/refs_person | wc -l) quern $(ls $O/refs_quern | wc -l)
P=($O/refs_person/*.jpg); Q=($O/refs_quern/*.jpg)
python3 $QD/defects.py $O/ama_sheet.json garment "a woman wearing a prehistoric leather outfit (outfit sheet, several poses)" $QD/testdata/ama_era1f_outfit.jpg --refs ${P[@]:0:6}
[ ${#P[@]} -ge 6 ] && python3 $QD/defects.py $O/real_people.json person "a person outdoors" ${P[@]:0:3} --refs ${P[@]:3}
python3 $QD/defects.py $O/quern.json item "a prehistoric saddle quern (grinding stone)" $QD/testdata/quern_cpu.png --refs ${Q[@]:0:6}
[ ${#Q[@]} -ge 5 ] && python3 $QD/defects.py $O/real_quern.json item "a prehistoric saddle quern (grinding stone)" ${Q[@]:0:2} --refs ${Q[@]:2}
true
