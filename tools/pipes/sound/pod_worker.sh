#!/bin/bash
# Sound worker on the shared pod. Started once from the pod queue (in the background, so it never blocks other threads'
# jobs). Every minute it pulls this branch and runs new lines of tools/pipes/sound/pod_jobs.txt ("name: cmd", run once,
# cwd = this branch checkout, $R = /workspace/results/sound). Results are pushed by the pod's normal 5-minute report.
# Ends after 40 idle minutes. Reference downloads + CLAP weights stay cached on the pod disk between jobs.
B=claude/project-thread-3m375p; S=/workspace/sndsrc; export R=/workspace/results/sound; mkdir -p $R; touch $R/.done
[ -d $S/.git ] || git clone -q --depth 1 -b $B https://github.com/durgamupala/turnwater-dev $S
which fluidsynth > /dev/null || (apt-get update -qq && apt-get install -y -qq fluidsynth fluid-soundfont-gm ffmpeg) >> $R/apt.log 2>&1
python3 -c "import soundfile, librosa, pyloudnorm, transformers, mido, matplotlib" 2>/dev/null || pip install -q soundfile librosa pyloudnorm transformers huggingface_hub scipy mido matplotlib >> $R/pip.log 2>&1
exec 9> /workspace/.sndworker.lock; flock -n 9 || { echo "worker already running" >> $R/worker.log; exit 0; }
# reuse the real-recording refs another pod built for the same cues.json (saves ~65 min); refs jobs then count as done
if [ ! -s $R/refs/ref_feats.json ] && python3 $S/tools/pipes/sound/ref_cache.py load $S/tools/pipes/sound/cues.json $R ${SHIP:-/workspace/sndship} /workspace/out >> $R/worker.log 2>&1; then
  grep -E '^[^#]*: .*refs_pod.py' $S/tools/pipes/sound/pod_jobs.txt | cut -d: -f1 >> $R/.done
fi
idle=0
while [ $idle -lt 40 ]; do
  ( cd $S && git fetch -q --depth 1 origin $B && git reset -q --hard FETCH_HEAD )
  ran=0
  while IFS= read -r line; do
    n=${line%%:*}; c=${line#*: }
    [ -z "$n" ] || [ "${n:0:1}" = "#" ] && continue
    grep -qx "$n" $R/.done && continue
    grep -qx "$n" $S/tools/pipes/sound/pod_jobs_done.txt 2>/dev/null && continue  # finished on an earlier pod
    echo "$n" >> $R/.done; echo "== $n $(date -u +%T)" >> $R/worker.log
    ( cd $S && bash -c "$c" ) < /dev/null > $R/job-$n.log 2>&1; rc=$?; echo "== $n rc=$rc $(date -u +%T)" >> $R/worker.log; ran=1
    case "$c" in *refs_pod.py*) [ $rc = 0 ] && python3 $S/tools/pipes/sound/ref_cache.py save $S/tools/pipes/sound/cues.json $R ${SHIP:-/workspace/sndship} >> $R/worker.log 2>&1;; esac
  done < $S/tools/pipes/sound/pod_jobs.txt
  [ $ran = 1 ] && idle=0 || idle=$((idle+1)); sleep 60
done
echo "worker idle, exit $(date -u +%T)" >> $R/worker.log
